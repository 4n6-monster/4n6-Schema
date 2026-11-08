"""Validate 4n6Schema field typing and generated index/catalog artifacts."""
import copy
import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator
from tools.field_types import (ROOT, RECORD_TYPES, load_schema, make_catalog,
                               make_elastic_mapping, run_check)


class TestFieldTypes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = load_schema()
        cls.fields = {f['fieldPath']:f for f in make_catalog(cls.schema)['fields']}

    def test_schema_documents_validate(self):
        for fn in ('4n6-record.schema.json','4n6-bundle.schema.json'):
            Draft202012Validator.check_schema(json.loads((ROOT/'schema'/fn).read_text()))

    def test_all_properties_have_types(self):
        for _,definition in self.schema['$defs'].items():
            for _,prop in definition['properties'].items():
                self.assertIn('x-4n6-type',prop)
                self.assertIn('x-4n6-semantic-type',prop)

    def test_every_record_type_has_definitions(self):
        self.assertEqual(set(RECORD_TYPES),set(f['recordType'] for f in self.fields.values()))
        self.assertGreaterEqual(len(self.fields),400)

    def test_date_is_date_not_full_text(self):
        field=self.fields['evidence.collectedAt']
        self.assertEqual((field['dataType'],field['jsonType'],field['jsonFormat']),('date','string','date-time'))

    def test_ids_and_checksums_are_exact_match(self):
        for name in ('evidence.id','evidence.evidenceNumber','data_object.hashes[].value','finding.artifactIds'):
            self.assertEqual(self.fields[name]['dataType'],'keyword',name)

    def test_narrative_is_analyzed(self):
        for name in ('note.content','report.methodology','finding.analysis'):
            self.assertEqual(self.fields[name]['dataType'],'text',name)

    def test_bytes_are_integer(self):
        f=self.fields['data_object.sizeBytes']
        self.assertEqual((f['dataType'],f['jsonType'],f['semanticType']),('long','integer','byte_count'))
        self.assertEqual(f['sqlServerType'],'BIGINT')
        self.assertIn('exact',f['sharePointType'])

    def test_nested_objects_have_children(self):
        self.assertEqual(self.fields['data_object.hashes']['dataType'],'nested')
        self.assertEqual(self.fields['data_object.hashes[].algorithm']['dataType'],'keyword')
        self.assertEqual(self.fields['artifact.timestamps[].valueUtc']['dataType'],'date')

    def test_unstructured_objects_not_indexed(self):
        for name in ('artifact.properties','workflow_event.details','evidence.extensions'):
            field=self.fields[name]
            self.assertEqual(field['dataType'],'object')
            self.assertFalse(field['indexed'])

    def test_raw_source_time_not_coerced(self):
        self.assertEqual(self.fields['evidence.device.observedTime']['dataType'],'keyword')

    def test_elastic_mappings_are_per_type(self):
        self.assertEqual(make_elastic_mapping(self.schema,'report')['properties']['scope']['type'],'text')
        self.assertEqual(make_elastic_mapping(self.schema,'authority')['properties']['scope']['type'],'keyword')
        self.assertEqual(make_elastic_mapping(self.schema,'data_object')['properties']['hashes']['type'],'nested')
        self.assertFalse(make_elastic_mapping(self.schema,'artifact')['properties']['properties']['enabled'])

    def test_bundle_shared_definitions_in_sync(self):
        bundle=json.loads((ROOT/'schema/4n6-bundle.schema.json').read_text())
        self.assertEqual(bundle['$defs'],self.schema['$defs'])

    def test_no_generated_file_drift(self):
        self.assertEqual(run_check(),[])


if __name__ == '__main__':
    unittest.main()
