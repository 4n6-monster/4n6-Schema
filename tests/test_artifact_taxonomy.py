"""Regression tests for v0.2.0 artifact category fields, schema constraints and provenance."""
import copy
import json
import unittest
from jsonschema import Draft202012Validator, FormatChecker
from tools.field_types import ROOT, load_schema, make_catalog, make_elastic_mapping
from tools.artifact_taxonomy import validate_registry, validate_taxonomy_records, render_csv
from tools.validate import validate_file, validate_references
from tools.reference_docs import render_outputs as render_reference_docs

class TestArtifactTaxonomy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema=load_schema()
        cls.validator=Draft202012Validator(cls.schema,format_checker=FormatChecker())
        cls.bundle=json.loads((ROOT/'examples/artifact-taxonomy-bundle.json').read_text())
        cls.artifacts=[r for r in cls.bundle['records'] if r['recordType']=='artifact']
        cls.typed=[r for r in cls.artifacts if r.get('artifactCategory')]
        cls.fields={f['fieldPath']:f for f in make_catalog(cls.schema)['fields']}

    def test_taxonomy_registry(self):self.assertEqual(validate_registry(),[])
    def test_example_coverage(self):
        self.assertEqual(len(set(r['artifactCategory'] for r in self.typed)),10)
        self.assertGreaterEqual(len(self.typed),10)
        self.assertEqual(validate_file(ROOT/'examples/artifact-taxonomy-bundle.json',check_references=True)[1],[])
        self.assertEqual(validate_file(ROOT/'examples/artifact-taxonomy-records.jsonl',check_references=True)[1],[])

    def test_old_records_remain_valid(self):
        self.assertEqual(validate_file(ROOT/'examples/demo-bundle.json',check_references=True)[1],[])

    def test_version_02_requires_category_subtype(self):
        r=copy.deepcopy(self.typed[0]);r.pop('artifactCategory')
        self.assertTrue(list(self.validator.iter_errors(r)))

    def test_v02_requires_matching_category_facet(self):
        r=copy.deepcopy(next(x for x in self.typed if x['artifactCategory']=='file'));r.pop('file')
        self.assertTrue(list(self.validator.iter_errors(r)))

    def test_wrong_subtype_rejected(self):
        r=copy.deepcopy(self.typed[0]);r['artifactSubtype']='email.message'
        self.assertTrue(list(self.validator.iter_errors(r)))

    def test_bad_hash_length_rejected(self):
        r=copy.deepcopy(next(x for x in self.typed if x['artifactCategory']=='file'));r['file']['hash']['sha256']='1234'
        self.assertTrue(list(self.validator.iter_errors(r)))

    def test_bad_geo_coordinates_rejected(self):
        r=copy.deepcopy(next(x for x in self.typed if x['artifactCategory']=='location'))
        r['location']['latitude']=95
        self.assertTrue(list(self.validator.iter_errors(r)))

    def test_geo_duplicated_coordinate_disagreement_rejected(self):
        r=copy.deepcopy(next(x for x in self.typed if x['artifactCategory']=='location'))
        r['location']['geo']['lat']=31
        self.assertFalse(list(self.validator.iter_errors(r)))
        self.assertTrue(any('does not match' in v for v in validate_taxonomy_records([r])))

    def test_index_mapping(self):
        mapping=make_elastic_mapping(self.schema,'artifact')['properties']
        self.assertEqual(mapping['file']['properties']['hash']['properties']['sha256']['type'],'keyword')
        self.assertEqual(mapping['email']['properties']['body']['type'],'text')
        self.assertEqual(mapping['location']['properties']['geo']['type'],'geo_point')
        self.assertEqual(mapping['location']['properties']['latitude']['type'],'double')
        self.assertEqual(mapping['network']['properties']['sourceIp']['type'],'ip')

    def test_catalog_semantics(self):
        checks={
            'artifact.file.hash.sha256':'keyword',
            'artifact.email.sender':'keyword',
            'artifact.message.body':'text',
            'artifact.browser.visitedAt':'date',
            'artifact.location.latitude':'double',
            'artifact.location.geo':'geo_point',
            'artifact.network.sourceIp':'ip',
        }
        for key,typ in checks.items():self.assertEqual(self.fields[key]['dataType'],typ)

    def test_catalog_generation(self):
        self.assertEqual(render_csv(),(ROOT/'docs/artifact-field-catalog.csv').read_text())

    def test_structural_document_drift(self):
        for path,content in render_reference_docs().items():
            self.assertEqual(path.read_text(),content,path.name)

    def test_bad_run_evidence_lineage(self):
        records=copy.deepcopy(self.bundle['records'])
        a=next(x for x in records if x['recordType']=='artifact')
        run=next(x for x in records if x['recordType']=='processing_run')
        run['evidenceId']=next(x for x in records if x['recordType']=='case')['id']
        self.assertTrue(any('processingRunId belongs' in err for err in validate_references(records)))

if __name__=='__main__':unittest.main()
