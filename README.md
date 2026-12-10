# 4n6Schema

**One Schema. Every Evidence Workflow.**

4n6Schema is an **open, vendor-neutral draft data contract** for digital forensic evidence
collection, custody, case management, examination, findings, and reporting.
It is designed to let independent applications share the same record model instead of
copying and translating one another's private database formats.

**Status:** Early public draft · **Data contract:** `0.4.0` (also accepts `0.1.0`, `0.2.0`, and `0.3.0`) · **Repository release:** `v0.4.0` · **License:** Apache-2.0

> [!IMPORTANT]
> This is a community-oriented *proposal*, **not** an official, accredited, court-certified,
> or CASE/UCO-conformant standard. It provides structural validation, not proof of provenance,
> hash correctness, chain-of-custody completeness, or forensic method validity.

## Intended use

- **Shadow Matrix:** case inventory, authority, custody, assignments, receipt, and processing lifecycle.
- **Artifact Matrix:** examination, observations, analytical findings, citations, and report lifecycle.
- **Other tools:** evidence collectors, acquisition utilities, custom scripts, SIEM and eDiscovery
  integrations, SharePoint lists, SQL databases, and reporting tools.

No specific vendor or application is required to implement 4n6Schema.

## Design principles

1. **One record, one identity.** UUID `id` values uniquely identify records across systems.
2. **Separate inventory from data.** Evidence items, acquisitions, and byte-level data objects
   are different entities. A device does not inherit its image's checksum.
3. **Provenance over convenience.** Artifact source locators and processing references are durable.
4. **History over overwrites.** Custody, workflow, and audit records are append-only by policy.
5. **Unambiguous authority.** Warrant/consent type is not the same as collection method.
6. **Small, verifiable contracts.** JSON Schema validates individual records and bundles.
7. **Storage independence.** JSON, JSONL, SQL, CSV, and SharePoint are representations of a
   logical contract, not interchangeable storage engines.
8. **Interoperability without false equivalence.** CASE/UCO adapters are future work, not claimed conformance.

## Quick start

Requires **Python 3.10+** for the included validation scripts.

```bash
git clone https://github.com/<your-username>/4n6-schema.git
cd 4n6-schema
python -m pip install -r requirements-dev.txt

# Validate structure and verify that local record references resolve
python tools/validate.py examples/demo-bundle.json --check-references
python tools/validate.py examples/demo-records.jsonl --check-references

# Run regression tests
python -m unittest discover -s tests -v

# Check ECS-inspired field types and the normalized artifact taxonomy
python tools/field_types.py check
python tools/artifact_taxonomy.py check
python tools/reference_docs.py check
python tools/artifact_taxonomy.py list
python tools/field_types.py explain artifact.file.hash.sha256
python tools/validate.py examples/artifact-taxonomy-bundle.json --check-references
python tools/validate.py examples/shadowmatrix-v0.3-bundle.json --check-references

# Export exchange bundle into one CSV per record type
python tools/export_csv.py examples/demo-bundle.json --out exported-csv
```

If working from the ZIP, extract it and start at `cd 4n6-schema`; `git clone` is optional.

### Minimal JSON record

```json
{
  "schemaVersion": "0.2.0",
  "recordType": "case",
  "id": "f3fcca06-2c56-565a-9edb-81102b225872",
  "caseId": "f3fcca06-2c56-565a-9edb-81102b225872",
  "createdAt": "2026-11-08T15:00:00Z",
  "caseNumber": "DEMO-2026-001",
  "title": "Fictional interoperability example",
  "status": "open"
}
```

> The demo case number, identities, timestamps, and all demo records are fictional.
> Schema validation accepts a document's *structure*, not whether its claims are true.

## Record model — 22 types

| Group | Records | Common purposes |
| --- | --- | --- |
| **Case & personnel** | `case`, `actor`, `authority`, `organization_unit` | Case agent, office/lab directory, assigned personnel, legal basis |
| **Evidence & integrity** | `collection_session`, `evidence`, `custody_event`, `acquisition`, `data_object`, `hash_verification` | Collection through verified copies |
| **Operational workflow** | `processing_run`, `work_item`, `workflow_event` | Processing, requests, assignments, milestones |
| **Examination & reporting** | `artifact`, `finding`, `report`, `citation`, `examination_activity`, `timeline_event` | Observations, interpretations, activities, timeline, report provenance |
| **Cross-cutting** | `note`, `audit_event`, `tombstone` | Authored annotations, auditable changes and historical identity |

Each record requires `schemaVersion`, `recordType`, `id`, `caseId`, and `createdAt`
plus fields specific to its type. A `case` record has `id == caseId`.

```text
case
 ├── authority ── evidence ── custody_event
 │                  ├── acquisition ── data_object ── hash_verification
 │                  │                    └── artifact ── finding
 │                  └── processing_run ───────────────┘      │
 ├── work_item / workflow_event                             │
 └── report ────────────────────────────────────────────────┘
       └── citation ── artifact / data_object / evidence / finding

note / audit_event reference supported subjects; historical audit subjects may resolve to tombstones.
```

The graph is illustrative; read the relationship rules in [Data contract](docs/data-contract.md).

## Repository layout

```text
4n6-schema/
├── .github/
│   ├── workflows/validate.yml        # CI: schema + examples + tests
│   ├── ISSUE_TEMPLATE/              # Public bug/schema proposals
│   └── PULL_REQUEST_TEMPLATE.md
├── schema/
│   ├── 4n6-record.schema.json       # Normative single record schema (+ field typing annotations)
│   ├── 4n6-bundle.schema.json       # Full and partial bundle schema
│   ├── 4n6-package.schema.json      # Optional ZIP package manifest
│   ├── 4n6-extension-registry.json  # Informational extension registry
│   ├── 4n6-extension-registry.schema.json # Registry format
│   ├── 4n6-field-types.json        # Generated typed field registry
│   └── 4n6-artifact-taxonomy.json  # Controlled artifact classification
├── examples/
│   ├── demo-bundle.json             # 22 fictional linked records
│   ├── demo-records.jsonl           # Legacy streaming example
│   ├── artifact-taxonomy-bundle.json # v0.2 normalized sample (32 records)
│   ├── artifact-taxonomy-records.jsonl # v0.2 streaming records
│   ├── shadowmatrix-v0.3-bundle.json # v0.3 synthetic example (38 records)
│   ├── shadowmatrix-v0.3-records.jsonl # v0.3 JSONL
│   ├── artifactmatrix-v0.4-bundle.json # v0.4 synthetic example (45 records)
│   ├── artifactmatrix-v0.4-partial.json # declared external references
│   ├── artifactmatrix-v0.4-example.4n6 # optional ZIP exchange example
│   └── csv/                         # Flat example exports
├── docs/
│   ├── data-contract.md             # Normative application rules
│   ├── schema-reference.md          # Generated field/type quick reference
│   ├── integration.md               # .NET, SQL, PowerShell, SharePoint patterns
│   ├── field-catalog.csv            # Original structural field catalog
│   ├── field-types.md              # ECS-inspired field type specification
│   ├── field-types.csv             # Generated typed field catalog
│   ├── artifactmatrix-v0.4.md      # v0.4 examination and exchange
│   ├── package-v0.4.md            # Optional package manifest profile
│   ├── shadowmatrix-v0.3.md      # v0.3 collection/custody/workflow specification
│   ├── shadowmatrix-migration-v0.3.csv # Shadow Matrix field migrations
│   ├── artifact-taxonomy.md       # Categories, subtypes, migration instructions
│   ├── artifact-field-catalog.csv # Generated artifact-only field catalog
│   ├── sharepoint-field-mapping.csv # SharePoint staging guidance
│   ├── governance.md
│   ├── security-and-privacy.md
│   ├── case-uco-interop.md
│   ├── publishing.md
│   └── roadmap.md
├── integrations/dotnet/           # Generated typed transport preview
├── integrations/elasticsearch/     # Generated per-record-type search mappings
├── sql/sqlserver_staging.sql        # Example JSON ingestion table
├── tools/field_types.py            # Generate typed catalog and search mappings
├── tools/artifact_taxonomy.py     # Check taxonomy & generate artifact catalog
├── tools/reference_docs.py        # Generate/check SharePoint and schema docs
├── tools/validate.py               # Schema and local reference validation
├── tools/validate_package.py       # ZIP manifest and SHA-256 validation
├── tools/generate_dotnet.py        # Generate/check typed C# source
├── tools/check_extension_registry.py # Check informational registry
├── tools/export_csv.py             # Per-record-type CSV export
├── tests/test_artifactmatrix_v04.py # v0.4 tests
├── tests/test_shadowmatrix_v03.py   # v0.3 semantics and compatibility tests
├── proposals/shadowmatrix-v0.2.1/ # Original submitted proposals
├── tests/test_schema.py            # Offline record tests
├── tests/test_field_types.py       # Field type metadata tests
├── tests/test_artifact_taxonomy.py # v0.2 taxonomy and facet tests
├── CHANGELOG.md
├── CONTRIBUTING.md
├── SECURITY.md
├── CODE_OF_CONDUCT.md
├── LICENSE                         # Apache 2.0
└── requirements-dev.txt
```

## ECS-inspired field types (new in v0.1.1)

Each field has both a **wire-format JSON Schema type** and an **ECS-like logical data type**:

| Logical type | Example fields | Intended use |
| --- | --- | --- |
| `keyword` | `evidence.evidenceNumber`, `data_object.hashes[].value` | Exact matches, hashes, UUIDs, codes |
| `text` | `note.content`, `finding.analysis` | Full-text narrative |
| `date` | `evidence.collectedAt`, `artifact.timestamps[].valueUtc` | Normalized UTC timestamps (JSON string) |
| `long` | `data_object.sizeBytes` | Exact integral byte counts and offsets |
| `boolean` | `hash_verification.matched` | True/false |
| `object` / `nested` | `evidence.device`, `data_object.hashes` | Structured objects and repeated objects |

The v0.2+ artifact taxonomy now uses `double`, `ip`, and `geo_point`. The annotations are `x-4n6-type` and `x-4n6-semantic-type` on every defined schema property. They are informational mapping metadata; JSON Schema continues to control payload validation. **ECS-inspired does not mean ECS-compliant.**

See [Field data type reference](docs/field-types.md), the [machine-readable field registry](schema/4n6-field-types.json), and [CSV export](docs/field-types.csv). The field registry contains **715 fully qualified paths** including nested subfields. One Elasticsearch mapping is generated per record type to avoid field name/type conflicts. Run `python tools/field_types.py check` in CI.

## Canonical artifact taxonomy — NEW in v0.2.0

In addition to the original 17 record types, `artifact` now offers **10 common forensic
categories** with **27 controlled subtypes**, consistent typed fields, and preserved tool
provenance. Categories: `file`, `email`, `message`, `browser`, `location`, `call`, `contact`,
`media`, `system`, and `network`.

| Field path | Logical type | Meaning |
| --- | --- | --- |
| `artifact.file.hash.sha256` | `keyword` | Hash of the specific file's bytes |
| `artifact.email.sender` | `keyword` | Email sender address from source |
| `artifact.message.body` | `text` | Full-text message content |
| `artifact.browser.visitedAt` | `date` | UTC visited timestamp |
| `artifact.location.latitude` | `double` | Decimal degrees, WGS84 |
| `artifact.location.geo` | `geo_point` | Geographic search coordinate |
| `artifact.network.sourceIp` | `ip` | IPv4 or IPv6 address |

When `schemaVersion` is `0.2.0`, `0.3.0`, or `0.4.0`, an artifact must include `artifactCategory`,
`artifactSubtype`, and a matching category facet. Original parser names stay in
`artifactType`; `properties` retains opaque vendor-specific values. Both existing v0.1
and new v0.2 records validate under the current schema.

See the [taxonomy reference](docs/artifact-taxonomy.md),
[machine-readable registry](schema/4n6-artifact-taxonomy.json),
[artifact typed CSV](docs/artifact-field-catalog.csv),
[32-record example](examples/artifact-taxonomy-bundle.json), and
[v0.2.0 release notes](docs/RELEASE_NOTES_v0.2.0.md).

## Shadow Matrix operational interoperability — NEW in v0.3.0

The submitted Shadow Matrix proposals are incorporated through **two additional record
classes**, `collection_session` and `organization_unit`, plus canonical receipt,
capacity, case agent, office/lab, device type, collection-photo, current storage,
custody acknowledgment, and phase-history fields. These remain vendor-neutral and
are explicitly typed using the existing `x-4n6-*` metadata convention.

- [Complete v0.3 specification](docs/shadowmatrix-v0.3.md)
- [Migration mapping table](docs/shadowmatrix-migration-v0.3.csv)
- [Proposal-by-proposal decisions and release notes](docs/RELEASE_NOTES_v0.3.0.md)
- [38-record synthetic bundle](examples/shadowmatrix-v0.3-bundle.json)
- [Original input proposals](proposals/shadowmatrix-v0.2.1/)

**Important:** current storage and work-item phase/timestamps are mutable
projections. Custody events and workflow events preserve history; validation does
not authenticate a signature, source device, hash, or agent identity.

## File formats and validation guarantees

| Format | Role | Restrictions |
| --- | --- | --- |
| **JSON** | Portable individual records | Validate with `schema/4n6-record.schema.json` |
| **JSON bundle** | Multi-record export | Validate with `schema/4n6-bundle.schema.json` |
| **JSONL** | High-volume streams | One record per line; validate each line separately |
| **CSV** | Flat interchange / import | Separate CSV per record type; nested values encoded as JSON strings |
| **SQL** | Structured storage | Example SQL script is a **staging table only** |
| **SharePoint** | Operational view / low-volume lists | Map GUIDs as text; not a million-artifact evidence datastore |

`--check-references` additionally requires local UUID references, referenced record types,
and case boundaries to be correct. Full bundles require local closure; v0.4 partial bundles may declare typed external references. The validator does not resolve or authenticate remote records.

## Examination and exchange — NEW in v0.4.0

- Editable `displayId` distinct from stable UUIDs, structured findings and typed finding relationships.
- Case-level exhibits, `examination_activity`, `timeline_event`, `tombstone`, ordered report sections and structured audit changes.
- Explicit partial export profiles and typed external references; optional `.4n6` ZIP manifest with SHA-256 validation.
- Generated typed .NET 8+ transport library source preview and an informational extension registry.

Read the [v0.4 specification](docs/artifactmatrix-v0.4.md), [release notes](docs/RELEASE_NOTES_v0.4.0.md), [package profile](docs/package-v0.4.md), [migration field map](docs/artifactmatrix-migration-v0.4.csv), [.NET integration](integrations/dotnet/README.md), and [publishing instructions](docs/publishing-v0.4.md).

```bash
python tools/validate.py examples/artifactmatrix-v0.4-bundle.json examples/artifactmatrix-v0.4-partial.json --check-references
python tools/validate_package.py examples/artifactmatrix-v0.4-example.4n6
python tools/generate_dotnet.py check
python tools/check_extension_registry.py
```

The optional package checker verifies declared byte integrity, not signer authenticity. The .NET source preview is subject to the build/round-trip CI gate; full validation remains separate.

## Compatibility and external standards

- **CASE / UCO:** established forensic/inter-investigation interchange ontology; a tested
  adapter may be added in a future release. This project does *not* claim CASE compliance.
- **SWGDE:** collection, integrity, and reporting guidance informs the model, but use
  of this schema alone does not establish conformance with any laboratory's policies.
- **JSON Schema 2020-12:** normative structural validation language.

See [CASE/UCO interoperability plan](docs/case-uco-interop.md).

## Versioning

The v0.4.0 JSON Schema accepts `schemaVersion` values `0.1.0`, `0.2.0`, `0.3.0`, and `0.4.0`.
Old records validate unchanged; v0.4 additions require v0.4.0.
Artifacts in v0.2 and later must include taxonomy fields. Old validators may reject new versions.
The `$id` values are intentionally **non-network URNs** (`urn:4n6schema:...`): they name
schema documents without implying that an unpublished website or GitHub repository
exists. Consumers should load the packaged schemas locally.

No guarantee of backward compatibility is made before `1.0.0`. See
[Governance and version policy](docs/governance.md) and [CHANGELOG](CHANGELOG.md).

## Security and evidentiary limitations

**Never commit real evidence or case information.** Example files are synthetic.
Application implementers must enforce authorization, audit retention, tamper resistance,
cryptographic integrity checks, legal hold, and export redaction in their own systems.
JSON Schema alone cannot enforce those policies. See [Security & privacy](docs/security-and-privacy.md).

## Contribute

Issues, compatibility discussions, fictional interoperability samples, and pull requests
are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md). Please do not upload
sensitive source data, personal information, real warrants, or real evidence metadata.

**License:** [Apache License, Version 2.0](LICENSE).
