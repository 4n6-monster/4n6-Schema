"""Synthetic v0.3 migration and semantic-regression tests (offline)."""
from __future__ import annotations
import copy
import json
import unittest
from pathlib import Path
from jsonschema import Draft202012Validator, FormatChecker
from tools.field_types import ROOT, load_schema, make_catalog, make_elastic_mapping
from tools.validate import validate_file, validate_references, validate_schema

class TestShadowMatrixV03(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema=load_schema()
        cls.validator=Draft202012Validator(cls.schema,format_checker=FormatChecker())
        cls.bundle=json.loads((ROOT/'examples/shadowmatrix-v0.3-bundle.json').read_text())
        cls.records=cls.bundle['records']
        cls.fields={f['fieldPath']:f for f in make_catalog(cls.schema)['fields']}

    def record(self,rt):return copy.deepcopy(next(r for r in self.records if r['recordType']==rt))
    def test_structural_v03(self):
        for file in ('shadowmatrix-v0.3-bundle.json','shadowmatrix-v0.3-records.jsonl'):
            self.assertEqual(validate_file(ROOT/'examples'/file,check_references=True),(38,[]))
    def test_new_types_supported(self):
        self.assertEqual({r['recordType'] for r in self.records},set(x['$ref'].removeprefix('#/$defs/') for x in self.schema['oneOf'] if '0.3.0' in self.schema['$defs'][x['$ref'].split('/')[-1]]['properties']['schemaVersion']['enum']))
    def test_old_01_and_02_still_validate(self):
        for fn in ('demo-bundle.json','artifact-taxonomy-bundle.json'):
            self.assertFalse(validate_file(ROOT/'examples'/fn,check_references=True)[1])
    def test_new_types_reject_old_version(self):
        for kind in ('collection_session','organization_unit'):
            r=self.record(kind);r['schemaVersion']='0.2.0'
            self.assertTrue(list(self.validator.iter_errors(r)))
    def test_fields_reject_old_version(self):
        checks={'case':'officeId','actor':'organizationUnitId','evidence':'receivedAt','custody_event':'acknowledgment','work_item':'phase','workflow_event':'phase','data_object':'capturedAt'}
        for rt,field in checks.items():
            r=copy.deepcopy(next(x for x in self.records if x['recordType']==rt and field in x));r['schemaVersion']='0.2.0'
            self.assertTrue(list(self.validator.iter_errors(r)),(rt,field))
    def test_device_type_rejects_legacy(self):
        r=self.record('evidence');r['schemaVersion']='0.2.0'
        for new in ('collectionSessionId','receivedAt','nominalCapacityBytes','currentStorageReference'):r.pop(new)
        self.assertTrue(list(self.validator.iter_errors(r)))
    def test_doc_photo_requires_category(self):
        r=next(copy.deepcopy(x) for x in self.records if x['recordType']=='data_object' and x['role']=='documentation_photo')
        r.pop('documentationCategory')
        self.assertTrue(list(self.validator.iter_errors(r)))
    def test_doc_fields_only_with_photo(self):
        r=next(copy.deepcopy(x) for x in self.records if x['recordType']=='data_object' and x['role']=='documentation_photo')
        r['role']='forensic_image'
        self.assertTrue(list(self.validator.iter_errors(r)))
    def test_bad_capacity_rejected(self):
        r=self.record('evidence');r['nominalCapacityBytes']=-1
        self.assertTrue(list(self.validator.iter_errors(r)))
        r['nominalCapacityBytes']=9223372036854775808
        self.assertTrue(list(self.validator.iter_errors(r)))
    def test_missing_session_evidence_rejected(self):
        records=copy.deepcopy(self.records)
        s=next(r for r in records if r['recordType']=='collection_session')
        s['evidenceIds']=['11111111-1111-4111-8111-111111111111']
        self.assertTrue(any('evidenceIds -> missing' in x for x in validate_references(records)))
    def test_session_reverse_link_rejected(self):
        records=copy.deepcopy(self.records)
        s=next(r for r in records if r['recordType']=='collection_session');s['evidenceIds']=[]
        self.assertTrue(any('does not list this evidence' in x for x in validate_references(records)))
    def test_custody_acknowledgment_wrong_actor_rejected(self):
        records=copy.deepcopy(self.records)
        c=next(r for r in records if r['recordType']=='custody_event' and r.get('acknowledgment'))
        c['acknowledgment']['acknowledgedById']=next(r['id'] for r in records if r['recordType']=='case')
        errors=validate_references(records)
        self.assertTrue(any('acknowledgment.acknowledgedById expected actor' in x for x in errors))
    def test_custody_acknowledgment_receipt_conflict(self):
        records=copy.deepcopy(self.records)
        c=next(r for r in records if r['recordType']=='custody_event' and r.get('acknowledgment'))
        c['acknowledgment']['acknowledgedById']=next(r['id'] for r in records if r['recordType']=='actor' and r['role']=='investigator')
        self.assertTrue(any('must match custody_event.toActorId' in x for x in validate_references(records)))
    def test_custody_acknowledgment_document_wrong_type(self):
        records=copy.deepcopy(self.records)
        c=next(r for r in records if r['recordType']=='custody_event' and r.get('acknowledgment'))
        c['acknowledgment']['documentDataObjectId']=next(r['id'] for r in records if r['recordType']=='case')
        self.assertTrue(any('acknowledgment.documentDataObjectId expected data_object' in x for x in validate_references(records)))
    def test_phase_read_model_requires_snapshot(self):
        r=self.record('work_item');r.pop('phase')
        self.assertTrue(list(self.validator.iter_errors(r)))
        r=self.record('work_item');r.pop('stageEnteredAt')
        self.assertTrue(list(self.validator.iter_errors(r)))
    def test_phase_read_model_rejects_mismatched_event(self):
        records=copy.deepcopy(self.records)
        w=next(r for r in records if r['recordType']=='work_item');w['phase']='examination'
        self.assertTrue(any('must match referenced workflow_event.phase' in e for e in validate_references(records)))
    def test_phase_event_wrong_subject_rejected(self):
        records=copy.deepcopy(self.records)
        evt=next(r for r in records if r['recordType']=='workflow_event' and r.get('phase'))
        evt['subjectId']=next(r['id'] for r in records if r['recordType']=='evidence')
        self.assertTrue(any('for this work_item' in e for e in validate_references(records)))
    def test_phase_entry_time_rejected(self):
        records=copy.deepcopy(self.records)
        w=next(r for r in records if r['recordType']=='work_item');w['stageEnteredAt']='2026-11-05T00:00:00Z'
        self.assertTrue(any('stageEnteredAt must match' in e for e in validate_references(records)))
    def test_office_and_lab_distinct(self):
        records=copy.deepcopy(self.records)
        c=next(r for r in records if r['recordType']=='case')
        c['officeId']=c['laboratoryId']
        self.assertTrue(any('officeId must reference organization_unit.unitType office' in e for e in validate_references(records)))
    def test_organization_parent_cycle_rejected(self):
        records=copy.deepcopy(self.records)
        office=next(r for r in records if r['recordType']=='organization_unit' and r['unitType']=='office')
        lab=next(r for r in records if r['recordType']=='organization_unit' and r['unitType']=='laboratory')
        office['parentUnitId']=lab['id']
        self.assertTrue(any('contains a cycle' in e for e in validate_references(records)))
    def test_field_catalog_and_search_mappings(self):
        expected={'evidence.receivedAt':'date','evidence.nominalCapacityBytes':'long','work_item.phase':'keyword','work_item.stageEnteredAt':'date','collection_session.collectorIds':'keyword','organization_unit.unitType':'keyword','custody_event.acknowledgment.acknowledgedAt':'date','data_object.documentationCategory':'keyword'}
        for key,val in expected.items():self.assertEqual(self.fields[key]['dataType'],val)
        self.assertEqual(make_elastic_mapping(self.schema,'custody_event')['properties']['acknowledgment']['properties']['acknowledgedAt']['type'],'date')
        self.assertEqual(make_elastic_mapping(self.schema,'organization_unit')['properties']['unitType']['type'],'keyword')
    def test_csv_exports_cover_19_types(self):
        from tools.export_csv import export
        import tempfile
        import csv
        with tempfile.TemporaryDirectory() as tmp:
            stats=export(ROOT/'examples/shadowmatrix-v0.3-bundle.json',Path(tmp))
            self.assertEqual(len(stats),19)
            self.assertEqual(sum(stats.values()),38)
            self.assertTrue((Path(tmp)/'organization_unit.csv').exists())
            self.assertTrue((Path(tmp)/'collection_session.csv').exists())

    def test_mixed_bundle_versions_supported(self):
        bundle=copy.deepcopy(self.bundle)
        case=next(r for r in bundle['records'] if r['recordType']=='case')
        for field in ('caseAgentId','officeId','laboratoryId'):
            case.pop(field,None)
        case['schemaVersion']='0.2.0'
        bundle['schemaVersion']='0.3.0'
        self.assertEqual(validate_schema('bundle',bundle,bundle['records']),[])
        self.assertEqual(validate_references(bundle['records']),[])

    def test_v03_artifact_maintains_taxonomy_requirement(self):
        r=self.record('artifact');r.pop('artifactCategory',None)
        self.assertTrue(list(self.validator.iter_errors(r)))

if __name__=='__main__':unittest.main()
