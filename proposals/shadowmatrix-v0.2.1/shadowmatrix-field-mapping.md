# Shadow Matrix → 4n6Schema field mappings (application v0.2.1)

**Contract**: standalone 4n6Schema **v0.2.0**, unmodified, in `schema/4n6-record.schema.json`.
**Scope**: Shadow Matrix records are application storage and UI projections; exports are **canonical 4n6Schema record objects** inside a Shadow Matrix-specific envelope or JSONL stream.

## Non-negotiable boundaries

- **Case IDs** are UUIDs. Each exported `case.id` equals its `caseId`. Every case-scoped record points to an exported case.
- **Evidence identity**, **acquisition operation**, **data object**, **work item**, and **workflow event** are separate concepts. Do not attach an image hash to the physical device.
- **Legal authority** (`authority.authorityType`) and **collection method** (`evidence.collectionMethod`) must remain independent.
- UI examination phases (`Pending`, `InProgress`, `Reporting`, `Completed`) are more detailed than `work_item.status`; phase is preserved in `extensions.shadowmatrix.examinationStatus`, not presented as a new canonical enum.
- `scope` and `restrictions` in the canonical authority are **arrays of strings**, not scalar text fields. The UI currently collects a single text entry into a one-element array.
- An evidence **collection session** is not a canonical v0.2 record type; its stable UUID and human collection number are namespaced extensions on linked records. This is a known interoperability limitation, documented as a schema proposal.
- **Notes** are emitted as `note` records. Acquisition metadata is mapped to `acquisition`; only output file metadata is mapped to `data_object`.
- `data_object` records for collection photos refer to **documentation photos**, not primary forensic acquisitions. Original image bytes remain local to the demo and are *not* included in the export.
- `createdAt`, `collectedAt`, `eventAt`, `occurredAt`, and other times use RFC3339 UTC (`Z`); device-display time (`device.observedTime`) is deliberately unparsed source text.
- Schema structural validation and application reference checks are not proof of authenticity, legal authorization, successful hashing, or a complete custody history.

## Canonical types currently produced

| Canonical record | When produced | Related ID(s) |
|---|---|---|
| `case` | Every case | `id == caseId` |
| `actor` | Case-scoped named examiners, agents and collectors | Actor UUIDs; provisional demo identities derived from role/name/case |
| `authority` | Collection authority metadata | Evidence `authorityIds` |
| `evidence` | Every evidence item | Stable evidence UUID, case UUID |
| `custody_event` | Initial collection/receipt | `evidenceId` |
| `work_item` | Examination tracking | `subjectType=evidence`, `subjectId=evidence UUID` |
| `workflow_event` | Every recorded stage transition | `subjectType=work_item`, `subjectId=work item UUID` |
| `note` | Evidence / collection notes | `subjectId` to evidence or case |
| `acquisition` | Recorded extraction/image metadata | `evidenceId` |
| `data_object` | Photograph and optional acquisition output metadata | `evidenceId`, optional `acquisitionId` |
| `audit_event` | Application audit entries | Case-scoped audited subject |

Other 4n6Schema types (e.g. `artifact`, `finding`, `report`) remain available for other tools; Shadow Matrix does not fabricate them.

## API formats

- `GET /api/4n6/records.jsonl`: **canonical record stream** (one 4n6Schema JSON record per line), suitable for downstream record-level validation and merging.
- `GET /api/4n6/export`: **Shadow Matrix-specific record-set envelope**, containing canonical `records`; it is **not** advertised as the canonical standalone 4n6Schema bundle format.
- `GET /api/4n6/schema`: bundled, unmodified 4n6Schema record JSON Schema v0.2.0.
- The API is **unauthenticated and demo-only**. Never deploy externally or use real case records in this build.

## Field-by-field mapping

The machine-readable companion `Docs/4N6SCHEMA_FIELD_MAP.csv` contains the mapped fields, types, normalizations, and extension/proposal identifiers. The primary mapping is implemented in `src/ShadowMatrix.Core/FourN6Exporter.cs` and `FourN6Mappings.cs`.

## Extension governance

`schema/shadowmatrix-extensions.schema.json` contains a **separate local extension registry**. It is not part of the standalone standard. `shadowmatrix.*` fields are placed **only** under the record's `extensions` object and must be typed and documented. Proposed standard fields are separately recorded in `Docs/schema-proposals/` for review in the **4n6Schema repository**, not silently merged into the pinned published contract.

## Validation

```powershell
dotnet build ShadowMatrix.sln -c Debug
dotnet run --project tests/ShadowMatrix.SmokeTests --no-launch-profile
python -m pip install "jsonschema>=4.18" "referencing>=0.30"
python schema/validate_record_set.py schema/example-record-set.json
dotnet run --project tests/ShadowMatrix.SmokeTests -- --export > export.json
python schema/validate_record_set.py export.json
```

The `--export` code path prints only JSON. Do not submit real records to third-party validators; use the local supplied tool.
