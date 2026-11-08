# Roadmap (proposals, not commitments)

## v0.1 — Present

- 17 core record types, JSON/JSONL and bundle validation
- Reference checking for self-contained exports
- Sample SQL Server staging table, SharePoint mapping, and CSV examples
- GitHub Actions validation, tests, contributing and security guidance

## v0.2 — Artifact taxonomy (shipped as v0.2.0)

- Canonical fields for 10 common digital forensic artifact categories and 27 subtypes
- Machine-readable artifact registry, typed mapping catalog, synthetic examples and CI
- Source-to-canonical mapping documentation and additional semantic checks

## Future — Exchange and lifecycle precision (proposed)

- Define bundle export profiles (minimal inventory / operational / analysis / authorized full)
- Allow explicit *partial export* references without accidentally treating them as missing data
- Define conflict resolution, revision and ETag/change-token semantics
- Standardize event vocabularies and lifecycle projection algorithms
- Formal provenance and hash-scope representations
- Signed manifest design and export integrity validation

## v0.3 — Typed adapters and integration samples

- Versioned C#/.NET consumer package or source generation
- Schema-based PowerShell module, SQL relational model, and SharePoint example deployment
- Non-normative HTTP API examples and import/export contract tests
- Extension of artifact taxonomy and parser-specific mapping profiles

## Future — External interoperability and stabilization

- Version-pinned CASE/UCO bidirectional adapter with official validation
- Privacy/classification/export access profiles
- Community interoperability fixtures for multiple forensic software products
- Independent review and version 1.0 stabilization criteria


## v0.3 — Shadow Matrix operational proposals (shipped as v0.3.0)

- Two new case-scoped record types: `collection_session`, `organization_unit`.
- Evidence intake/nominal capacity, device subtype, documentation photos, receipt acknowledgments, unit assignments and phase history.
- Future work: global organizational directory federation, cryptographic custody attestations, access control/retention policy schema, cross-case correlation adapters, verified CASE/UCO export.
