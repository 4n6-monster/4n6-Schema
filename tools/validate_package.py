#!/usr/bin/env python3
"""Verify an optional 4n6 ZIP package without extracting any entries.

Signature verification is intentionally delegated to a trusted verifier.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import stat
import sys
import unicodedata
import zipfile
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
try:
    from tools.validate import ROOT, validate_schema, validate_semantics, validate_references, strict_json_loads
    from tools.artifact_taxonomy import validate_taxonomy_records
except ModuleNotFoundError:
    from validate import ROOT, validate_schema, validate_semantics, validate_references, strict_json_loads
    from artifact_taxonomy import validate_taxonomy_records

METADATA_LIMIT = 64 * 1024**2
DEFAULT_LIMIT = 10 * 1024**3

def safe_path(path: str) -> bool:
    # Portable relative POSIX files only. Disallow Windows aliases and alternate streams.
    if not path or '\\' in path or any(ord(c) < 32 or ord(c) == 127 or c in ':*?"<>|' for c in path):
        return False
    for part in path.split('/'):
        if part in ('', '.', '..') or part.endswith((' ', '.')):
            return False
        if re.fullmatch(r'(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])', part.split('.')[0], re.I):
            return False
    return True

def _key(path):
    return unicodedata.normalize('NFC', path).casefold()


def validate_package(path: Path, max_bytes: int = DEFAULT_LIMIT, allow_unverified_signature: bool = False) -> list[str]:
    errors = []
    try:
        with zipfile.ZipFile(path) as z:
            infos = z.infolist()
            if len(infos)>100000 or sum(i.file_size for i in infos)>max_bytes:
                return ['Package exceeds configured entry count or uncompressed byte limit']
            entries = {}; aliases = set()
            for i in infos:
                name = i.orig_filename
                mode = stat.S_IFMT(i.external_attr >> 16)
                if i.filename != name or not safe_path(name) or i.is_dir() or mode not in (0, stat.S_IFREG) or i.flag_bits & 1:
                    return [f'Unsafe, nonregular, directory or encrypted ZIP entry: {name!r}']
                if _key(name) in aliases:
                    return [f'Duplicate or aliased ZIP path: {name!r}']
                aliases.add(_key(name)); entries[name] = i
            for alias in aliases:
                parts = alias.split('/')
                if any('/'.join(parts[:n]) in aliases for n in range(1, len(parts))):
                    return ['ZIP paths conflict as both file and directory']
            def read_json(name):
                i = entries[name]
                if i.file_size > METADATA_LIMIT:
                    raise ValueError(f'{name} exceeds metadata size limit')
                return strict_json_loads(z.read(i).decode("utf-8"))
            manifest = read_json('manifest.json')
            schema = json.loads((ROOT/'schema/4n6-package.schema.json').read_text())
            errors = [f'manifest: {e.message}' for e in Draft202012Validator(schema,format_checker=FormatChecker()).iter_errors(manifest)]
            if errors:return errors
            listed = {'manifest.json'}
            if 'signature' in manifest:
                listed.add('manifest.sig')
                if not allow_unverified_signature:
                    errors.append('Detached signature present but not cryptographically verified; use an independent trusted verifier or --allow-unverified-signature for integrity-only validation')
                if 'manifest.sig' not in entries or not 0 < entries['manifest.sig'].file_size <= METADATA_LIMIT:
                    errors.append('Missing or invalid detached signature file')
            record_entry = next(e for e in manifest['entries'] if e['role']=='records')
            for e in manifest['entries']:
                name=e['path']
                if name in listed or name in ('manifest.json','manifest.sig') or not safe_path(name):
                    errors.append(f'Duplicate, reserved or unsafe manifest path: {name!r}');continue
                listed.add(name)
                if name not in entries:
                    errors.append(f'Missing ZIP entry: {name}');continue
                info=entries[name]
                if info.file_size != e['sizeBytes']:
                    errors.append(f'Size mismatch: {name}');continue
                h=hashlib.sha256(); n=0
                with z.open(info) as f:
                    while chunk:=f.read(1024*1024):
                        n+=len(chunk)
                        if n > e['sizeBytes']:
                            raise ValueError(f'Expanded size mismatch: {name}')
                        h.update(chunk)
                if n != e['sizeBytes'] or h.hexdigest()!=e['sha256'].lower():
                    errors.append(f'SHA-256 or size mismatch: {name}')
            if set(entries)!=listed:
                errors.append('ZIP entries do not exactly match manifest inventory')
            if errors:return errors
            if record_entry['path']!='bundle.json':
                return ['Records entry must be bundle.json']
            bundle=read_json('bundle.json')
            if not isinstance(bundle,dict) or not isinstance(bundle.get('records'),list) or bundle.get('schemaVersion')!='0.4.0':
                return ['Package must contain a v0.4.0 exchange bundle']
            records=bundle['records']
            errors=validate_schema('bundle',bundle,records)
            if errors:return errors
            errors=validate_semantics(records)+validate_references(records,bundle.get('externalReferences',[]))+validate_taxonomy_records(records)
            if errors:return errors
            by_id={r['id']:r for r in records}; objects=set()
            for e in manifest['entries']:
                if e['role']!='attachment':continue
                oid=e['dataObjectId']; obj=by_id.get(oid)
                if oid in objects:errors.append(f'Duplicate attachment dataObjectId: {oid}')
                objects.add(oid)
                if not obj or obj['recordType']!='data_object':
                    errors.append(f'{e["path"]}: attachment requires a local data_object');continue
                if 'sizeBytes' in obj and obj['sizeBytes']!=e['sizeBytes']:
                    errors.append(f'{e["path"]}: data_object size mismatch')
                for h in obj.get('hashes',[]):
                    if h['algorithm']=='sha256' and h['scope']=='whole_object' and h['value'].lower()!=e['sha256'].lower():
                        errors.append(f'{e["path"]}: data_object SHA-256 mismatch')
                for related in e.get('relatedRecordIds',[]):
                    r=by_id.get(related)
                    if not r or r['caseId']!=obj['caseId'] or r['recordType']=='tombstone':
                        errors.append(f'{e["path"]}: invalid relatedRecordId {related}')
    except (OSError, ValueError, KeyError, zipfile.BadZipFile, RuntimeError, NotImplementedError, UnicodeError) as exc:
        errors.append(f'Could not verify package: {exc}')
    return errors

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('files',nargs='+',type=Path);p.add_argument('--max-bytes',type=int,default=DEFAULT_LIMIT)
    p.add_argument('--allow-unverified-signature',action='store_true',help='Check structural and hash integrity only, not signer authenticity')
    args=p.parse_args(argv);failed=False
    if args.max_bytes<=0:p.error('--max-bytes must be positive')
    for path in args.files:
        errors=validate_package(path,args.max_bytes,args.allow_unverified_signature)
        if errors:
            failed=True
            for e in errors:print(f'FAIL {path}: {e}',file=sys.stderr)
        else:print(f'OK {path}: declared bytes, records and references verified; no signature authentication performed')
    return int(failed)

if __name__=='__main__':raise SystemExit(main())
