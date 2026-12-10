# Examination, reporting and exchange — 4n6Schema v0.4.0

Status: draft. The normative structural definitions are `schema/4n6-record.schema.json`, `schema/4n6-bundle.schema.json`, and the optional `schema/4n6-package.schema.json`. The Python reference validator implements additional semantic checks. These additions are application-neutral; Artifact Matrix is an example consumer, not a required dependency.

## AM-01: stable UUIDs and editable display IDs

All v0.4 record types allow optional `displayId`, a nonblank human-readable label of at most 256 characters. It is unique among **active** records of the same case and type (case-insensitive comparison by the reference validator), not globally unique. It is not a foreign key, and the standard does not prescribe a prefix, sequence, padding, sort order or automatic renumbering. `id` is immutable; `externalIds` retains identifiers assigned by other systems. For compatibility, v0.1–v0.3 records omit `displayId`. A renumber operation changes the label and adds an audit event, not a UUID or an evidence hash. A tombstone may retain a historical label even if a new record now uses it. Consumers should use canonical lowercase UUID strings consistently throughout exchanges.

## AM-02/03: findings and relationships

The existing `summary`, `analysis`, `conclusion`, `limitations`, `evidenceIds`, and `artifactIds` retain their original meanings. New optional fields:

| Field | Meaning |
| --- | --- |
| `findingType` | `observation`, `analytical_finding`, `summary` |
| `observedFacts` | Distinct documented observations; do not imply verification beyond the source |
| `interpretation` | Examiner's interpretation, distinct from facts |
| `significance` | Relevance to the examination question |
| `confidence` | `low`, `moderate`, `high`, `undetermined`; subjective assessment, not a probability |
| `methodology` | Method used to reach the finding |
| `tags` | Search labels, not a controlled artifact taxonomy |
| `relationships` | Directed, typed links to other findings by UUID |
| `attachmentIds` | Related `data_object` UUIDs |
| `examinationActivityIds` | Related `examination_activity` UUIDs |

Relationship types: `supports`, `contradicts`, `corroborates`, `summarizes`, `relates_to`, `supersedes`. A relationship points from the containing finding to `findingId`. Reciprocity is not required; a consumer may compute a reverse view. The validator prohibits self-links and repeated type/target pairs and requires a finding in the same case (or an explicitly declared partial reference). No automatic inference of evidentiary weight or causal relationships is implied. Do not infer that an existing `analysis` field is an observed fact when migrating.

```json
{
  "type": "corroborates",
  "findingId": "550e8400-e29b-41d4-a716-446655440000",
  "description": "Independent observation relevant to the referenced finding."
}
```

## AM-04: case-level data objects

`data_object.scope` is optional in v0.4 and defaults to the legacy **evidence** interpretation. If omitted or `evidence`, `evidenceId` remains required. If `case`, neither `evidenceId` nor `acquisitionId` may be present. Case scope is permitted for roles `case_document`, `exhibit`, `report_attachment`, `documentation_photo`, `tool_log`, `other`; forensic images, source files, extractions and exports remain evidence-scoped. `case_document` requires explicit case scope. `exhibit` may be evidence- or case-scoped. `documentation_photo` still requires the v0.3 category. Parent objects must share the same evidence lineage (or both be case-scoped). A case-level attachment is still a byte object, not a substitute for an evidence item or acquisition. An exhibit's hash covers those actual bytes with the indicated hash scope. Finding and report links are UUIDs. If an object's evidence lineage is unknown, do not manufacture an evidence record or reclassify forensic source data as administrative material.

## AM-05: examination activity

`examination_activity` is a documented examiner action with required `title`, `activityType`, `examinerId`, `startedAt`, and standard envelope. Optional fields include `completedAt`, `actionsTaken`, `results`, `tools`, `limitations`, and evidence, artifact, finding and attachment UUID arrays. `activityType` is `examination`, `review`, `documentation`, `analysis`, `communication`, or `other`. The reference validator checks that the completion instant is not earlier than the start. An examination activity documents what an examiner did; it is not an automated `processing_run`, an operational `workflow_event`, a custody movement, or an application `audit_event`. Keep those types distinct. If the original log has no known start time or examiner, retain it in a note or an application extension until it can be accurately classified; never manufacture required values.

## AM-06/07: packaging and partial exchange

See [Optional package specification](package-v0.4.md) for the manifest, ZIP and byte-verification rules. Bundles and JSONL remain independent of packaging.

In a v0.4 bundle, `profile` describes selection (`full`, `inventory`, `findings`, `report`, `timeline`, `custom`) and `completeness` describes reference closure (`full`, `partial`). Missing completeness means full/local. A partial bundle MUST declare a profile and an `externalReferences` array (possibly empty). Each external reference has `id`, `caseId`, `recordType`, and optionally `sourceSystem` and `reason`. Declarations may not duplicate local or declared IDs. A declared case's `id` equals its `caseId`. The validator requires all known missing references to be explicitly declared, type-correct and case-scoped. It does not contact remote systems, authenticate declarations, or verify semantic properties of unavailable records (e.g. evidence lineage). Partial bundles must not be presented as complete case exports. The receiving application must resolve and verify references before relying on their content. Profiles are informational, not access-control or disclosure policies.

The original standalone JSONL/record transport can contain references not in the file when validated structurally; `--check-references` on JSONL still requires local closure. Use a partial JSON bundle when explicit external references are needed. Old v0.1–v0.3 bundle envelopes must not carry v0.4 records. A v0.4 envelope can carry records of all four supported versions.

## AM-08: timeline events and precision

`timeline_event` requires `title` and `time`. Link associated evidence, artifacts, findings, activities and attachments by UUID. The event time is not the record creation time. Time shapes are mutually exclusive:

| `precision` | Required time field(s) |
| --- | --- |
| `instant`, `second`, `minute`, `hour` | `startUtc` (normalized UTC instant at the stated source precision) |
| `day` | `localDate` (`YYYY-MM-DD`) |
| `month` | `localMonth` (`YYYY-MM`) |
| `year` | `localYear` (`YYYY`) |
| `range` | `startUtc` and `endUtc`, inclusive and nondecreasing |
| `unknown` | No normalized time fields |

Optional `originalValue`, `originalTimezone` and `uncertainty` preserve source representation and ambiguity. `originalTimezone` is a source string, not a validated zone conversion. Calendar-only precision does not imply UTC or midnight. If a precise source value cannot be converted to UTC unambiguously, retain the original value and use `unknown` (or known calendar precision); do not invent an offset. For a normalized minute/hour, the `startUtc` instant should reflect the source precision; do not claim exact seconds. Range order is checked without truncating fractional seconds. Existing `artifact.timestamps` remains unchanged and may be linked through an artifact UUID.

## AM-09: structured audit and deletion history

`audit_event.changes` is an ordered array of JSON Pointer (`field`) plus at least one of `previousValue` and `newValue`. Values may contain any JSON, including explicit null. Omission means absent; null is a value. Do not place credentials, sensitive content or entire evidence objects into changes merely because the schema allows arbitrary JSON. `revisionId` and `previousRevisionId` identify application revisions (UUIDs, not record foreign keys); they must differ when both supplied. This does not define a distributed merge or conflict-resolution protocol. `action=restored` is v0.4-only. Example of renumbering:

```json
{"field":"/displayId","previousValue":"f0003","newValue":"f0002"}
```

A `tombstone` is a minimal case-scoped replacement for a deleted record, carrying **the original UUID**, `originalRecordType`, `deletedAt`, optionally `deletedById`, historical `displayId`, and `reason`. A tombstone cannot replace the case root. A live record and its tombstone cannot coexist with the same UUID in one bundle. Historical audit subject references resolve only when `subjectType` matches `originalRecordType`; ordinary active links must not resolve to tombstones. When authorized restoration occurs, replace the tombstone with the original live identity and append a `restored` audit event. Do not silently reconnect records on the basis of a reused label. If a partial export omits a tombstone, declare the historical subject using its original type; the receiver must verify its lifecycle. Neither deletion nor a tombstone is authorization to destroy underlying evidence, files or legal-hold data. The validator is not a retention policy or tamper-proof log.

## AM-10: reports

`report.sections` is an ordered array of section objects (`title`, optional `content`, `findingIds`, `attachmentIds`, `examinationActivityIds`). Order is the array order. Report-level attachment and activity arrays are also optional. The existing report-level `findingIds` remains supported; applications should use it as a summary view when appropriate and avoid silently discarding section-specific links. `citation` retains its original role. Layout, HTML styling, fonts, rendering settings, page numbers and templates are application-specific unless represented by a generated report byte object. Do not substitute report composition for the immutable issued report bytes or its approval and amendment history.

## AM-11/12: integration and extensions

See [typed .NET transport](../integrations/dotnet/README.md) and [extension registry](extension-registry.md). The .NET preview is schema-generated and keeps the full validator separate. Its source can be packed after CI succeeds. The extension registry intentionally starts empty; unknown namespaced properties remain valid and must be preserved, even when not understood.

## Migration and release notes

See [migration field map](artifactmatrix-migration-v0.4.csv) and [release notes](RELEASE_NOTES_v0.4.0.md). Prior valid 4n6 records do not require conversion simply to be read by the new validator. Application-specific legacy formats are not supported by the schema itself. A separate ArtifactMatrix converter should retain source packages, UUID mapping, source timestamps, attachment hashes, counts, and unresolved fields. No legacy ArtifactMatrix conversion executable is included in this standard.
