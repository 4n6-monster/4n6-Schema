#!/usr/bin/env python3
"""Validate 4n6Schema v0.4.0 JSON record, JSON bundle, or JSONL files.

External foreign keys are valid for single-record transport. Optional
--check-references checks local or explicitly declared partial-bundle references.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError as exc:
    raise SystemExit("Dependency missing: run 'python -m pip install -r requirements-dev.txt'") from exc

ROOT = Path(__file__).resolve().parents[1]
RECORD_SCHEMA = ROOT / "schema" / "4n6-record.schema.json"
BUNDLE_SCHEMA = ROOT / "schema" / "4n6-bundle.schema.json"

# Relationship policy lives here rather than relying on suffix heuristics.
# A field not listed below might be an external identifier, not a GUID reference.
REFERENCE_FIELDS: dict[str, dict[str, str]] = {
    "case": {"leadExaminerId": "actor", "caseAgentId": "actor", "officeId": "organization_unit", "laboratoryId": "organization_unit"},
    "actor": {"organizationUnitId": "organization_unit"},
    "authority": {"documentDataObjectId": "data_object"},
    "evidence": {"collectedById": "actor", "assignedExaminerId": "actor", "authorityIds": "authority", "collectionSessionId": "collection_session"},
    "custody_event": {"evidenceId": "evidence", "fromActorId": "actor", "toActorId": "actor", "documentedById": "actor"},
    "acquisition": {"evidenceId": "evidence", "authorityId": "authority", "operatorId": "actor"},
    "data_object": {"evidenceId": "evidence", "acquisitionId": "acquisition", "parentDataObjectId": "data_object"},
    "hash_verification": {"dataObjectId": "data_object", "verifiedById": "actor"},
    "processing_run": {"evidenceId": "evidence", "acquisitionId": "acquisition", "operatorId": "actor", "inputDataObjectIds": "data_object", "outputDataObjectIds": "data_object", "logDataObjectId": "data_object"},
    "work_item": {"requestedById": "actor", "assignedToId": "actor", "assignedUnitId": "organization_unit", "phaseEnteredEventId": "workflow_event"},
    "workflow_event": {"actorId": "actor"},
    "artifact": {"evidenceId": "evidence", "sourceDataObjectId": "data_object", "processingRunId": "processing_run", "parentArtifactId": "artifact"},
    "finding": {"evidenceIds": "evidence", "artifactIds": "artifact", "authorId": "actor", "attachmentIds": "data_object", "examinationActivityIds": "examination_activity"},
    "report": {"requestorId": "actor", "authorId": "actor", "approverId": "actor", "findingIds": "finding", "sourceReportId": "report", "finalDocumentObjectId": "data_object", "attachmentIds": "data_object", "examinationActivityIds": "examination_activity"},
    "citation": {"reportId": "report", "findingId": "finding", "artifactId": "artifact", "evidenceId": "evidence", "dataObjectId": "data_object"},
    "note": {"authorId": "actor"},
    "audit_event": {"actorId": "actor"},
    "collection_session": {"collectorIds": "actor", "authorityIds": "authority", "evidenceIds": "evidence"},
    "organization_unit": {"parentUnitId": "organization_unit"},
    "examination_activity": {"examinerId": "actor", "evidenceIds": "evidence", "artifactIds": "artifact", "findingIds": "finding", "attachmentIds": "data_object"},
    "timeline_event": {"evidenceIds": "evidence", "artifactIds": "artifact", "findingIds": "finding", "examinationActivityIds": "examination_activity", "attachmentIds": "data_object"},
    "tombstone": {"deletedById": "actor"},
}
DYNAMIC_SUBJECT_TYPES = ("work_item", "workflow_event", "note", "audit_event")


def strict_json_loads(text: str) -> Any:
    """Reject ambiguous duplicate object keys and non-JSON numeric constants."""
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result
    def invalid(value):
        raise ValueError(f"Invalid JSON constant: {value}")
    return json.loads(text, object_pairs_hook=unique, parse_constant=invalid)


def read_data(path: Path, kind: str) -> tuple[str, Any, list[dict[str, Any]]]:
    """Return format, parsed payload, list of records."""
    if kind == "jsonl" or (kind == "auto" and path.suffix.lower() == ".jsonl"):
        records: list[dict[str, Any]] = []
        for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
            if not line.strip():
                continue
            try:
                value = strict_json_loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"JSONL line {n}: {exc.msg}") from exc
            except ValueError as exc:
                raise ValueError(f"JSONL line {n}: {exc}") from exc
            records.append(value)
        if not records:
            raise ValueError("No records in JSONL input")
        return "jsonl", records, records
    payload = strict_json_loads(path.read_text(encoding="utf-8-sig"))
    detected = ("bundle" if isinstance(payload, dict) and "records" in payload else "record") if kind == "auto" else kind
    if detected == "bundle":
        if not isinstance(payload, dict) or not isinstance(payload.get("records"), list):
            raise ValueError("Expected a JSON bundle containing a records array")
        return detected, payload, payload["records"]
    if detected == "record":
        return detected, payload, [payload]
    raise ValueError(f"Unsupported input kind: {detected}")


def validate_schema(kind: str, payload: Any, records: list[Any]) -> list[str]:
    errors: list[str] = []
    checker = FormatChecker()
    if kind == "bundle":
        validator = Draft202012Validator(json.loads(BUNDLE_SCHEMA.read_text(encoding="utf-8")), format_checker=checker)
        for error in sorted(validator.iter_errors(payload), key=lambda e: str(list(e.path))):
            # jsonschema oneOf errors have detailed nested context, but keep CLI readable.
            location = ".".join(map(str, error.absolute_path)) or "$"
            errors.append(f"{location}: {error.message}")
    else:
        validator = Draft202012Validator(json.loads(RECORD_SCHEMA.read_text(encoding="utf-8")), format_checker=checker)
        for n, record in enumerate(records, start=1):
            for error in validator.iter_errors(record):
                location = ".".join(map(str, error.absolute_path)) or "$"
                errors.append(f"record {n} {location}: {error.message}")
    return errors


def validate_references(records: list[dict[str, Any]], external_references: list[dict[str, Any]] | None = None) -> list[str]:
    """Validate in-bundle references and case isolation; does not access the network."""
    errors: list[str] = []
    by_id: dict[str, dict[str, Any]] = {}
    canonical_ids: set[str] = set()
    for n, record in enumerate(records, start=1):
        rid = record["id"]
        if rid.casefold() in canonical_ids:
            errors.append(f"Duplicate id {rid} (record {n})")
        canonical_ids.add(rid.casefold())
        by_id[rid] = record

    ref_lookup = dict(by_id)
    for declaration in external_references or []:
        rid = declaration["id"]
        if rid.casefold() in canonical_ids:
            errors.append(f"Duplicate or local external reference {rid}")
            continue
        if declaration["recordType"] == "case" and declaration["caseId"] != rid:
            errors.append(f"{rid}: external case.id must equal caseId")
        canonical_ids.add(rid.casefold())
        ref_lookup[rid] = {**declaration, "_external": True}
    display_ids: set[tuple[str, str, str]] = set()
    for record in records:
        rid = record["id"]
        record_type = record["recordType"]
        case_id = record["caseId"]
        if record_type == "case" and case_id != rid:
            errors.append(f"{rid}: case.id must equal case.caseId")
        if case_id not in ref_lookup or ref_lookup[case_id]["recordType"] != "case" or ref_lookup[case_id]["caseId"] != case_id:
            errors.append(f"{rid}: caseId {case_id} has no local or declared case record")
        if "createdById" in record:
            _ref(errors, ref_lookup, record, "createdById", record["createdById"], "actor")
        for field, target_type in REFERENCE_FIELDS.get(record_type, {}).items():
            if field not in record:
                continue
            values = record[field] if isinstance(record[field], list) else [record[field]]
            for target in values:
                _ref(errors, ref_lookup, record, field, target, target_type)
        if record_type in DYNAMIC_SUBJECT_TYPES and "subjectId" in record:
            _ref(errors, ref_lookup, record, "subjectId", record["subjectId"], record.get("subjectType"))
        if record_type != "tombstone" and record.get("displayId") is not None:
            key = (case_id.casefold(), record_type, record["displayId"].casefold())
            if key in display_ids:
                errors.append(f"{rid}: duplicate displayId within case and record type")
            display_ids.add(key)
        if record_type == "finding":
            seen_links = set()
            for link in record.get("relationships", []):
                target = link["findingId"]
                if target == rid:
                    errors.append(f"{rid}: finding cannot relate to itself")
                key = (link["type"], target)
                if key in seen_links:
                    errors.append(f"{rid}: duplicate finding relationship")
                seen_links.add(key)
                _ref(errors, ref_lookup, record, "relationships.findingId", target, "finding")
        if record_type == "report":
            for section in record.get("sections", []):
                for field, target_type in (("findingIds", "finding"), ("attachmentIds", "data_object"), ("examinationActivityIds", "examination_activity")):
                    for target in section.get(field, []):
                        _ref(errors, ref_lookup, record, f"sections.{field}", target, target_type)
        # Nested custody acknowledgments refer to preserved actors and documents.
        if record_type == "custody_event" and record.get("acknowledgment"):
            ack = record["acknowledgment"]
            _ref(errors, ref_lookup, record, "acknowledgment.acknowledgedById", ack["acknowledgedById"], "actor")
            if ack.get("documentDataObjectId"):
                _ref(errors, ref_lookup, record, "acknowledgment.documentDataObjectId", ack["documentDataObjectId"], "data_object")
            if record.get("toActorId") and record["toActorId"] != ack["acknowledgedById"]:
                errors.append(f"{rid}: acknowledgment.acknowledgedById must match custody_event.toActorId when supplied")
        # Read-model phase snapshots refer to the transition that established them.
        if record_type == "work_item" and record.get("phaseEnteredEventId"):
            event = by_id.get(record["phaseEnteredEventId"])
            if event and event.get("recordType") == "workflow_event":
                if event.get("subjectType") != "work_item" or event.get("subjectId") != rid:
                    errors.append(f"{rid}: phaseEnteredEventId must identify a workflow_event for this work_item")
                if event.get("phase") != record.get("phase"):
                    errors.append(f"{rid}: work_item.phase must match referenced workflow_event.phase")
                if event.get("occurredAt") != record.get("stageEnteredAt"):
                    errors.append(f"{rid}: stageEnteredAt must match referenced workflow_event.occurredAt")
        if record_type == "collection_session":
            for evidence_id in record["evidenceIds"]:
                target = by_id.get(evidence_id)
                if target and target.get("recordType") == "evidence":
                    other_session = target.get("collectionSessionId")
                    if other_session is not None and other_session != rid:
                        errors.append(f"{rid}: evidence {evidence_id} points to a different collectionSessionId")
        if record_type == "evidence" and record.get("collectionSessionId"):
            session = by_id.get(record["collectionSessionId"])
            if session and session.get("recordType") == "collection_session" and rid not in session.get("evidenceIds", []):
                errors.append(f"{rid}: collectionSessionId does not list this evidence in evidenceIds")
        if record_type == "case":
            for field, unit_type in (("officeId", "office"), ("laboratoryId", "laboratory")):
                unit = by_id.get(record.get(field))
                if unit and unit.get("recordType") == "organization_unit" and unit.get("unitType") != unit_type:
                    errors.append(f"{rid}: {field} must reference organization_unit.unitType {unit_type}")
        # Evidence lineage checks prevent a structurally valid record from
        # accidentally attributing bytes/artifacts to the wrong evidence item.
        expected_evidence = record.get("evidenceId")
        if expected_evidence and record_type in ("data_object", "processing_run") and record.get("acquisitionId"):
            acquisition = by_id.get(record["acquisitionId"])
            if acquisition and acquisition["recordType"] == "acquisition" and acquisition.get("evidenceId") != expected_evidence:
                errors.append(f"{rid}: acquisitionId belongs to another evidence item")
        if record_type == "artifact" and record.get("processingRunId"):
            run = by_id.get(record["processingRunId"])
            if run and run["recordType"] == "processing_run" and run.get("evidenceId") != expected_evidence:
                errors.append(f"{rid}: processingRunId belongs to another evidence item")
        if record_type == "artifact" and record.get("sourceDataObjectId"):
            data_object = by_id.get(record["sourceDataObjectId"])
            if data_object and data_object["recordType"] == "data_object" and data_object.get("evidenceId") != expected_evidence:
                errors.append(f"{rid}: sourceDataObjectId belongs to another evidence item")
        if record_type == "data_object" and record.get("parentDataObjectId"):
            parent = by_id.get(record["parentDataObjectId"])
            if parent and parent["recordType"] == "data_object" and parent.get("evidenceId") != expected_evidence:
                errors.append(f"{rid}: parentDataObjectId belongs to another evidence item")
        if record_type == "citation" and record.get("evidenceId"):
            for field, target_type in (("artifactId", "artifact"), ("dataObjectId", "data_object")):
                target = by_id.get(record.get(field))
                if target and target["recordType"] == target_type and target.get("evidenceId") != record["evidenceId"]:
                    errors.append(f"{rid}: {field} belongs to another evidence item")
    # Parent organizational hierarchy must be acyclic and case-scoped.
    for record in records:
        if record["recordType"] != "organization_unit":
            continue
        seen: set[str] = set()
        current = record
        while current and current.get("recordType") == "organization_unit":
            cid = current["id"]
            if cid in seen:
                errors.append(f"{record['id']}: organization_unit parent hierarchy contains a cycle")
                break
            seen.add(cid)
            current = by_id.get(current.get("parentUnitId"))
    return errors


def _ref(errors: list[str], lookup: dict[str, dict[str, Any]], source: dict[str, Any], field: str, target_id: str, expected_type: str | None) -> None:
    rid = source["id"]
    target = lookup.get(target_id)
    if target is None:
        errors.append(f"{rid}: {field} -> missing {target_id}")
        return
    historical = (source["recordType"] == "audit_event" and field == "subjectId" and target["recordType"] == "tombstone" and target.get("originalRecordType") == expected_type)
    if target["recordType"] == "tombstone" and not historical:
        errors.append(f"{rid}: {field} cannot reference a tombstone as an active record")
    elif not historical and expected_type is not None and target["recordType"] != expected_type:
        errors.append(f"{rid}: {field} expected {expected_type}, got {target['recordType']}")
    if source["caseId"] != target["caseId"]:
        errors.append(f"{rid}: {field} points outside case {source['caseId']}")


def validate_semantics(records: list[dict[str, Any]]) -> list[str]:
    """Validate new v0.4 chronological and audit constraints without requiring a bundle."""
    from decimal import Decimal
    from datetime import date
    import re
    errors = []
    # Preserve fractional precision (datetime would truncate beyond microseconds).
    def utc_key(value):
        m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})T(\d{2}):(\d{2}):(\d{2})(\.\d+)?Z", value, re.I)
        if not m:
            raise ValueError("Not a supported UTC timestamp")
        day, hour, minute, second, fraction = m.groups()
        return (date.fromisoformat(day).toordinal(), int(hour), int(minute), int(second), Decimal(fraction or "0"))
    for r in records:
        if r.get("schemaVersion") != "0.4.0":
            continue
        kind, rid = r["recordType"], r["id"]
        pairs = []
        if kind == "timeline_event" and r["time"]["precision"] == "range":
            pairs.append((r["time"]["startUtc"], r["time"]["endUtc"], "timeline range"))
        if kind == "examination_activity" and "completedAt" in r:
            pairs.append((r["startedAt"], r["completedAt"], "examination activity"))
        for start, end, label in pairs:
            try:
                if utc_key(end) < utc_key(start):
                    errors.append(f"{rid}: {label} ends before it starts")
            except ValueError as exc:
                errors.append(f"{rid}: {label}: {exc}")
        if kind == "audit_event":
            paths = [c["field"] for c in r.get("changes", [])]
            if len(paths) != len(set(paths)):
                errors.append(f"{rid}: duplicate audit change field")
            if r.get("revisionId") and r.get("revisionId") == r.get("previousRevisionId"):
                errors.append(f"{rid}: revisionId must differ from previousRevisionId")
    return errors


def validate_file(path: Path, kind: str = "auto", check_references: bool = False, check_taxonomy: bool = False) -> tuple[int, list[str]]:
    try:
        detected, payload, records = read_data(path, kind)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        return 0, [f"Could not read {path}: {exc}"]
    errors = validate_schema(detected, payload, records)
    # Only check cross-document references after structural validation succeeds.
    if not errors:
        errors += validate_semantics(records)
    if check_references and not errors:
        external = payload.get("externalReferences", []) if detected == "bundle" else []
        errors += validate_references(records, external)
    if (check_references or check_taxonomy) and not errors:
        if __package__:
            from tools.artifact_taxonomy import validate_taxonomy_records
        else:
            from artifact_taxonomy import validate_taxonomy_records
        errors += validate_taxonomy_records(records)
    return len(records), errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate 4n6Schema records and exchange bundles")
    parser.add_argument("files", nargs="+", type=Path, help="JSON record/bundle or JSONL file")
    parser.add_argument("--format", choices=("auto", "record", "bundle", "jsonl"), default="auto", help="Input format (default: detect)")
    parser.add_argument("--check-references", action="store_true", help="Require all references to resolve locally or via explicit partial-bundle declarations")
    parser.add_argument("--check-taxonomy", action="store_true", help="Check artifact taxonomy semantic consistency; also enabled by --check-references")
    args = parser.parse_args(argv)
    failed = False
    for path in args.files:
        count, errors = validate_file(path, args.format, args.check_references, args.check_taxonomy)
        if errors:
            failed = True
            print(f"FAIL {path} ({len(errors)} error(s))", file=sys.stderr)
            for error in errors[:30]:
                print(f"  - {error}", file=sys.stderr)
            if len(errors) > 30:
                print(f"  ... plus {len(errors) - 30} more", file=sys.stderr)
        else:
            print(f"OK   {path}: {count} record(s)")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
