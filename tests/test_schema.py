"""Offline regression tests for the 4n6Schema v0.1.0 contract."""
import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from tools.export_csv import export
from tools.validate import validate_file, validate_references, validate_schema

ROOT = Path(__file__).resolve().parents[1]


class Test4n6Schema(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = json.loads((ROOT / "examples/demo-bundle.json").read_text(encoding="utf-8"))

    def test_schema_meta_validation(self):
        for name in ("4n6-record.schema.json", "4n6-bundle.schema.json"):
            schema = json.loads((ROOT / "schema" / name).read_text(encoding="utf-8"))
            Draft202012Validator.check_schema(schema)
            self.assertTrue(schema["$id"].startswith("urn:4n6schema:schema:"))

    def test_bundle_validates(self):
        n, errors = validate_file(ROOT / "examples/demo-bundle.json", check_references=True)
        self.assertEqual(n, 22)
        self.assertEqual(errors, [])

    def test_jsonl_validates(self):
        n, errors = validate_file(ROOT / "examples/demo-records.jsonl", check_references=True)
        self.assertEqual(n, 22)
        self.assertEqual(errors, [])

    def test_jsonl_matches_bundle(self):
        rows = [json.loads(line) for line in (ROOT / "examples/demo-records.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
        self.assertEqual(rows, self.bundle["records"])

    def test_all_types_are_demonstrated(self):
        schema = json.loads((ROOT / "schema/4n6-record.schema.json").read_text(encoding="utf-8"))
        # The v0.1 demo intentionally covers only the original 17 types.
        defined = {x["$ref"].split("/")[-1] for x in schema["oneOf"] if "0.1.0" in schema["$defs"][x["$ref"].split("/")[-1]]["properties"]["schemaVersion"]["enum"]}
        present = {record["recordType"] for record in self.bundle["records"]}
        self.assertEqual(defined, present)
        self.assertEqual(len(present), 17)

    def test_no_duplicate_records(self):
        broken = copy.deepcopy(self.bundle["records"])
        broken.append(copy.deepcopy(broken[0]))
        self.assertTrue(any("Duplicate id" in e for e in validate_references(broken)))

    def test_missing_reference_rejected(self):
        broken = copy.deepcopy(self.bundle["records"])
        next(r for r in broken if r["recordType"] == "evidence")["authorityIds"] = ["11111111-1111-4111-8111-111111111111"]
        self.assertTrue(any("authorityIds -> missing" in e for e in validate_references(broken)))

    def test_wrong_reference_type_rejected(self):
        broken = copy.deepcopy(self.bundle["records"])
        evidence_id = next(r["id"] for r in broken if r["recordType"] == "evidence")
        next(r for r in broken if r["recordType"] == "finding")["authorId"] = evidence_id
        self.assertTrue(any("expected actor, got evidence" in e for e in validate_references(broken)))

    def test_artifact_byte_lineage_mismatch_rejected(self):
        broken = copy.deepcopy(self.bundle["records"])
        artifact = next(r for r in broken if r["recordType"] == "artifact")
        artifact["evidenceId"] = "11111111-1111-4111-8111-111111111111"
        errors = validate_references(broken)
        self.assertTrue(any("sourceDataObjectId belongs to another evidence item" in e for e in errors))

    def test_invalid_record_type_rejected(self):
        broken = copy.deepcopy(self.bundle["records"][:1])
        broken[0]["recordType"] = "nonexistent"
        self.assertTrue(validate_schema("jsonl", broken, broken))

    def test_invalid_uuid_rejected(self):
        broken = copy.deepcopy(self.bundle["records"][:1])
        broken[0]["id"] = "not-a-uuid"
        self.assertTrue(validate_schema("jsonl", broken, broken))

    def test_case_identifier_must_match(self):
        broken = copy.deepcopy(self.bundle["records"])
        case = next(r for r in broken if r["recordType"] == "case")
        case["caseId"] = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        errors = validate_references(broken)
        self.assertTrue(any("case.id must equal" in e for e in errors))

    def test_csv_filename_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "attack.json"
            broken = copy.deepcopy(self.bundle)
            broken["records"][0]["recordType"] = "../../attack"
            path.write_text(json.dumps(broken), encoding="utf-8")
            with self.assertRaises(ValueError):
                export(path, Path(tmp) / "output")

    def test_bundle_and_record_defs_in_sync(self):
        record = json.loads((ROOT / "schema/4n6-record.schema.json").read_text(encoding="utf-8"))
        bundle = json.loads((ROOT / "schema/4n6-bundle.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(record["$defs"], bundle["$defs"])

    def test_invalid_json_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "corrupt.json"
            path.write_text("{broken", encoding="utf-8")
            _, errors = validate_file(path)
            self.assertTrue(errors)

    def test_csv_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            stats = export(ROOT / "examples/demo-bundle.json", Path(tmp))
            self.assertEqual(sum(stats.values()), 22)
            self.assertEqual(len(stats), 17)
            path = Path(tmp) / "evidence.csv"
            with path.open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["recordType"], "evidence")


if __name__ == "__main__":
    unittest.main()
