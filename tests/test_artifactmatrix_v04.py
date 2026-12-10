"""v0.4.0 positive and negative fixtures; original v0.1–v0.3 fixtures remain unchanged."""
from __future__ import annotations
import copy
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from tools.validate import ROOT, validate_file, validate_schema, validate_semantics, validate_references
from tools.validate_package import validate_package, safe_path
from tools.field_types import load_schema, make_catalog, make_elastic_mapping
from tools.generate_dotnet import render, OUT

class TestArtifactMatrixV04(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema=load_schema();cls.validator=Draft202012Validator(cls.schema,format_checker=FormatChecker())
        cls.bundle=json.loads((ROOT/'examples/artifactmatrix-v0.4-bundle.json').read_text());cls.records=cls.bundle['records']
        cls.partial=json.loads((ROOT/'examples/artifactmatrix-v0.4-partial.json').read_text());cls.path=ROOT/'examples/artifactmatrix-v0.4-example.4n6'
    def record(self,rt):return copy.deepcopy(next(r for r in self.records if r['recordType']==rt and r['schemaVersion']=='0.4.0'))
    def test_full_and_jsonl(self):
        for fn in ('artifactmatrix-v0.4-bundle.json','artifactmatrix-v0.4-records.jsonl'):
            self.assertEqual(validate_file(ROOT/'examples'/fn,check_references=True),(45,[]))
        self.assertEqual(self.records,[json.loads(x) for x in (ROOT/'examples/artifactmatrix-v0.4-records.jsonl').read_text().splitlines()])
        self.assertEqual({r['recordType'] for r in self.records},{x['$ref'].split('/')[-1] for x in self.schema['oneOf']})
    def test_legacy(self):
        for fn in ('demo-bundle.json','demo-records.jsonl','artifact-taxonomy-bundle.json','artifact-taxonomy-records.jsonl','shadowmatrix-v0.3-bundle.json','shadowmatrix-v0.3-records.jsonl'):
            self.assertFalse(validate_file(ROOT/'examples'/fn,check_references=True)[1],fn)
    def test_new_types_and_fields_version_gated(self):
        for rt in ('examination_activity','timeline_event','tombstone','finding','report','data_object','audit_event'):
            r=self.record(rt)
            for v in ('0.1.0','0.2.0','0.3.0'):
                r['schemaVersion']=v;self.assertFalse(self.validator.is_valid(r),(rt,v))
    def test_v03_features_remain_valid_when_upgraded(self):
        for r in self.records:
            upgraded=copy.deepcopy(r);upgraded['schemaVersion']='0.4.0'
            self.assertTrue(self.validator.is_valid(upgraded),upgraded)
    def test_display_renumber_no_uuid_change(self):
        rs=copy.deepcopy(self.records); f=next(r for r in rs if r.get('displayId')=='f0001'); old=f['id'];f['displayId']='f0003'
        self.assertEqual(f['id'],old);self.assertFalse(validate_references(rs))
        f['displayId']='F0002';self.assertTrue(any('duplicate displayId' in e for e in validate_references(rs)))
    def test_relationship_target_and_self(self):
        rs=copy.deepcopy(self.records);f=next(r for r in rs if r.get('relationships'));f['relationships'][0]['findingId']=f['id']
        self.assertTrue(any('itself' in e for e in validate_references(rs)))
        f['relationships'][0]['findingId']=rs[0]['id'];self.assertTrue(any('expected finding' in e for e in validate_references(rs)))
    def test_duplicate_relationship(self):
        rs=copy.deepcopy(self.records);f=next(r for r in rs if r.get('relationships'));f['relationships']*=2
        self.assertTrue(any('duplicate finding relationship' in e for e in validate_references(rs)))
    def test_case_attachment_and_lineage(self):
        r=self.record('data_object');self.assertTrue(self.validator.is_valid(r));r['role']='forensic_image';self.assertFalse(self.validator.is_valid(r))
        r['role']='exhibit';r['evidenceId']=self.records[0]['id'];self.assertFalse(self.validator.is_valid(r));r.pop('evidenceId');r.pop('scope');self.assertFalse(self.validator.is_valid(r))
    def test_case_document_requires_case_scope(self):
        r=self.record('data_object');r['scope']='evidence';r['role']='case_document';r['evidenceId']=next(x['id'] for x in self.records if x['recordType']=='evidence');self.assertFalse(self.validator.is_valid(r))
    def test_nested_report_references(self):
        rs=copy.deepcopy(self.records);report=next(r for r in rs if r.get('sections'));report['sections'][0]['findingIds']=[rs[0]['id']]
        self.assertTrue(any('sections.findingIds expected finding' in e for e in validate_references(rs)))
    def test_exam_activity_order(self):
        r=self.record('examination_activity');r['completedAt']='2000-01-01T00:00:00Z';self.assertTrue(validate_semantics([r]))
    def test_day_precision_no_invented_instant(self):
        r=self.record('timeline_event');self.assertTrue(self.validator.is_valid(r));r['time']['startUtc']='2026-11-08T00:00:00Z';self.assertFalse(self.validator.is_valid(r))
    def test_range_precision(self):
        r=self.record('timeline_event');r['time']={'precision':'range','startUtc':'2026-11-08T00:00:00.123456789Z','endUtc':'2026-11-08T00:00:00.123456788Z'}
        self.assertTrue(self.validator.is_valid(r));self.assertTrue(validate_semantics([r]));r['time']['endUtc']='2026-11-08T00:00:00.123456789Z';self.assertFalse(validate_semantics([r]));r['time'].pop('endUtc');self.assertFalse(self.validator.is_valid(r))
    def test_unknown_precision(self):
        r=self.record('timeline_event');r['time']={'precision':'unknown','originalValue':'undated note'};self.assertTrue(self.validator.is_valid(r));r['time']['localDate']='2026-01-01';self.assertFalse(self.validator.is_valid(r))
    def test_audit_explicit_null_and_absence(self):
        r=self.record('audit_event');r['changes']=[{'field':'/displayId','newValue':None}];self.assertTrue(self.validator.is_valid(r));r['changes']=[{'field':'/displayId'}];self.assertFalse(self.validator.is_valid(r));r['changes']=[{'field':'invalid~pointer','newValue':3}];self.assertFalse(self.validator.is_valid(r))
    def test_audit_historical_tombstone_only(self):
        rs=copy.deepcopy(self.records); tomb=next(r for r in rs if r['recordType']=='tombstone'); self.assertFalse(validate_references(rs));f=next(r for r in rs if r.get('relationships'));f['relationships'][0]['findingId']=tomb['id'];self.assertTrue(any('tombstone as an active record' in e for e in validate_references(rs)))
    def test_tombstone_wrong_type(self):
        rs=copy.deepcopy(self.records);t=next(r for r in rs if r['recordType']=='tombstone');t['originalRecordType']='evidence';self.assertTrue(any('tombstone' in e for e in validate_references(rs)))
    def test_partial(self):
        self.assertEqual(validate_file(ROOT/'examples/artifactmatrix-v0.4-partial.json',check_references=True),(1,[]));self.assertTrue(validate_references(self.partial['records']))
    def test_partial_missing_wrong_type_cross_case_duplicate(self):
        for mode in ('missing','type','case','duplicate'):
            b=copy.deepcopy(self.partial);refs=b['externalReferences']
            if mode=='missing':refs.pop()
            if mode=='type':refs[1]['recordType']='actor'
            if mode=='case':refs[1]['caseId']='11111111-1111-4111-8111-111111111111'
            if mode=='duplicate':refs.append(copy.deepcopy(refs[0]))
            self.assertTrue(validate_references(b['records'],refs),mode)
    def test_external_declared_only_for_partial(self):
        b=copy.deepcopy(self.partial);b['completeness']='full';self.assertTrue(validate_schema('bundle',b,b['records']))
    def test_old_bundle_rejects_v04(self):
        b=copy.deepcopy(self.bundle);b['schemaVersion']='0.3.0';b.pop('profile');b.pop('completeness');self.assertTrue(validate_schema('bundle',b,b['records']))
    def test_taxonomy_still_required(self):
        r=copy.deepcopy(next(r for r in self.records if r['recordType']=='artifact'));r['schemaVersion']='0.4.0';r.pop('artifactCategory');self.assertFalse(self.validator.is_valid(r))
    def test_package_meta_schema_and_valid_fixture(self):
        Draft202012Validator.check_schema(json.loads((ROOT/'schema/4n6-package.schema.json').read_text()));self.assertFalse(validate_package(self.path));self.assertTrue(validate_package(self.path,max_bytes=10))
    def repack(self,fn,mutator):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'test.4n6'
            with zipfile.ZipFile(self.path) as z: files={i.filename:z.read(i) for i in z.infolist()}
            mutator(files)
            with zipfile.ZipFile(path,'w') as z:
                for name,content in files.items():z.writestr(name,content)
            errors=validate_package(path);self.assertTrue(any(fn in e for e in errors),errors)
    def test_tampered_attachment(self):self.repack('SHA-256',lambda files:files.__setitem__('attachments/synthetic.txt',b'X'*len(files['attachments/synthetic.txt'])))
    def test_unlisted_attachment(self):self.repack('exactly match',lambda files:files.__setitem__('hidden.txt',b'hidden'))
    def test_zip_traversal(self):self.repack('Unsafe',lambda files:files.__setitem__('../outside',b'oops'))
    def test_zip_alias(self):self.repack('aliased',lambda files:files.__setitem__('BUNDLE.JSON',b'oops'))
    def test_record_hash_consistency(self):
        def mutate(files):
            path='attachments/synthetic.txt'; files[path]=b'X'*len(files[path]);m=json.loads(files['manifest.json']);next(e for e in m['entries'] if e['path']==path)['sha256']=hashlib.sha256(files[path]).hexdigest();files['manifest.json']=json.dumps(m).encode()
        self.repack('data_object SHA-256 mismatch',mutate)
    def test_signature_needs_external_verifier(self):
        def mutate(files):
            m=json.loads(files['manifest.json']);m['signature']={'path':'manifest.sig','algorithm':'ed25519','keyId':'test-key'};files['manifest.json']=json.dumps(m).encode();files['manifest.sig']=b'not an actual signature'
        self.repack('not cryptographically verified',mutate)
    def test_path_rules(self):
        for path in ('/abs','C:/file','a/../b','a\\b','a/NUL.txt','a.','a//b','a/ x '):self.assertFalse(safe_path(path),path)
        self.assertTrue(safe_path('attachments/a.txt'))
    def test_duplicate_json_keys_and_nonfinite_constants(self):
        from tools.validate import strict_json_loads
        for text in ('{"id":"a","id":"b"}', '{"value":NaN}', '{"value":Infinity}'):
            with self.assertRaises(ValueError):strict_json_loads(text)
    def test_uuid_aliases_rejected(self):
        rs=copy.deepcopy(self.records);r=copy.deepcopy(next(r for r in rs if any(c in r['id'] for c in 'abcdef')));r['id']=r['id'].upper();rs.append(r)
        self.assertTrue(any('Duplicate id' in e for e in validate_references(rs)))
    def test_file_directory_conflict(self):self.repack('file and directory',lambda files:files.__setitem__('attachments',b'oops'))
    def test_extension_registry(self):
        from tools.check_extension_registry import check
        self.assertFalse(check());reg=json.loads((ROOT/'schema/4n6-extension-registry.json').read_text());base={'namespace':'org.synthetic','owner':'Synthetic owner','description':'Test','documentation':'docs/example.md','version':'1.0'};reg['namespaces']=[base,dict(base,namespace='org.synthetic.overlap')];self.assertTrue(any('Overlapping' in e for e in check(reg)))
    def test_generated_dotnet_and_catalogs(self):
        self.assertEqual(OUT.read_text(),render());fields={f['fieldPath']:f for f in make_catalog(self.schema)['fields']};self.assertEqual(fields['finding.relationships[].findingId']['semanticType'],'uuid');self.assertFalse(fields['audit_event.changes[].newValue']['indexed']);self.assertEqual(fields['timeline_event.time.localDate']['semanticType'],'calendar_date');self.assertEqual(make_elastic_mapping(self.schema,'audit_event')['properties']['changes']['properties']['newValue'],{'type':'object','enabled':False})

if __name__=='__main__':unittest.main()
