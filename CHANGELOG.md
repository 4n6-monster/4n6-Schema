# Changelog

All noteworthy changes to the 4n6Schema project are documented here.

## [0.2.0] — 2026-11-08

### Added
- Canonical taxonomy for 10 forensic artifact categories and 27 subtypes.
- Strongly typed fields for files, email, messages, browser, locations, calls, contacts,
  media, operating-system artifacts and network records.
- Conditional JSON Schema validation for v0.2.0 artifacts, with legacy v0.1.0 validation retained.
- Taxonomy registry, generated artifact-only CSV, new full example bundle and JSONL fixture.
- Artifact taxonomy CLI, location consistency check, improved processing-run evidence lineage,
  regression tests and CI checks.

### Compatibility
- 17 existing record types retained and old v0.1.0 examples continue to validate.
- New v0.2 records require new artifact classification rules; v0.1 validators are not forward compatible.
- No CASE/UCO adapter or official conformance is claimed.

## [0.1.1] — 2026-11-08

### Added
- ECS-inspired `x-4n6-type` and `x-4n6-semantic-type` annotations across 373 JSON Schema properties.
- Typed registry of 422 fully qualified fields including referenced nested child objects.
- Machine-readable registry, CSV field catalog, datatype guide, and 17 optional Elasticsearch record-type mappings.
- Reproducible `tools/field_types.py generate`, `check`, `explain`, and `list-types` commands.
- CI drift detection and field typing regression tests.

### Compatibility
- Metadata/tooling-only update. Exchanged records and schema URNs remain at `0.1.0`.
- No added payload fields or removed field definitions; annotations do not alter JSON Schema validation.
- SQL and SharePoint type mappings are suggested projections, not production migrations.

## [0.1.0] — 2026-11-08

### Added
- Initial publicly shareable draft of the cross-application forensic record contract.
- 17 record types, JSON Schema Draft 2020-12 single-record and bundle validators.
- 22 fictional records linked across inventory, examination, and reporting.
- JSONL and CSV examples, field catalog, SharePoint mapping, SQL Server staging script.
- Cross-record consistency validator, CSV staging exporter, tests, and GitHub Actions CI.
- Governance, interoperability, security, contribution, and publishing documentation.

### Notes
- Builds on the earlier *Matrix Forensic Schema* draft; no claim of CASE/UCO compliance.
- Naming update: canonical schema filenames now use `4n6-` rather than `mfs-`.
- SQL staging schema is `[f6s]`; migrate manually if using an earlier `mfs.Records` staging table.
- Existing record payload field names and `schemaVersion` stay at `0.1.0`.
- Schema document `$id` values use non-network URNs instead of example.org placeholders.

### Known limitations
- No complete CASE/UCO converter, normalized production SQL model, network API,
  field-level security layer, signed export manifest, or formal artifact taxonomy.
