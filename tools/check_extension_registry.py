#!/usr/bin/env python3
"""Check informational extension namespace registry; does not impose registration on records."""
from __future__ import annotations
import json
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
ROOT=Path(__file__).resolve().parents[1]
def check(registry=None):
    if registry is None:registry=json.loads((ROOT/'schema/4n6-extension-registry.json').read_text())
    schema=json.loads((ROOT/'schema/4n6-extension-registry.schema.json').read_text())
    Draft202012Validator.check_schema(schema)
    errors=[e.message for e in Draft202012Validator(schema,format_checker=FormatChecker()).iter_errors(registry)]
    if errors:return errors
    record_schema=json.loads((ROOT/'schema/4n6-record.schema.json').read_text());types={x['$ref'].split('/')[-1] for x in record_schema['oneOf']}
    seen=set()
    for entry in registry['namespaces']:
        ns=entry['namespace'].casefold()
        if any(ns==n or ns.startswith(n+'.') or n.startswith(ns+'.') for n in seen):errors.append(f'Overlapping namespace registration: {ns}')
        seen.add(ns)
        for rt in entry.get('recordTypes',[]):
            if rt not in types:errors.append(f'Unknown record type: {rt}')
    return errors
if __name__=='__main__':
    errors=check()
    for error in errors:print('FAIL',error)
    if not errors:print('OK extension registry')
    raise SystemExit(bool(errors))
