# 4n6Schema field data types — v0.4.0

**Status:** Proposed field-typing metadata for the v0.4.0 data contract. The metadata is inspired by **Elastic Common Schema (ECS)** conventions, but is **not ECS conformance** and does not introduce ECS field names.

## Why fields have two kinds of type

The wire-format JSON Schema says whether a value is a JSON `string`, `integer`, `boolean`, `array`, or `object`, and validates format/required rules. The `x-4n6-type` keyword expresses its **logical search/indexing type**. These are separate dimensions.

For example, a timestamp is exchanged as an RFC 3339 UTC *string* but has logical type `date`. A checksum is also a JSON *string*, but has logical type `keyword` so it is never tokenized as prose.

| `x-4n6-type` | Example | Why / storage guidance |
| --- | --- | --- |
| `keyword` | `evidence.evidenceNumber`, `data_object.hashes[].value` | Exact match, identifiers, enums, hashes, original values; preserve characters and leading zeroes |
| `text` | `note.content`, `finding.analysis` | Full-text/narrative; optional `.keyword` subfield for sorting some labels |
| `date` | `evidence.collectedAt`, `artifact.timestamps[].valueUtc` | Absolute instant; wire representation is RFC 3339 UTC string (ending `Z`) |
| `long` | `data_object.sizeBytes`, `artifact.sourceLocator.offsetBytes` | Non-fractional values; for sizes and offsets, never use floats |
| `double` | Coordinates and numeric measurements | Approximate floating-point; not for checksums/byte counts/monetary values |
| `boolean` | `hash_verification.matched` | `true` / `false` |
| `object` | `evidence.device`, `artifact.properties` | Structured JSON; unknown-structure payloads may be stored but **not indexed** |
| `nested` | `data_object.hashes`, `artifact.timestamps` | Arrays of objects whose elements must retain field correlations in Elasticsearch |
| `ip`, `geo_point` | IPv4/IPv6 and WGS84 locations | Now used in typed `artifact.network` and `artifact.location` facets |

**Time-of-day or unparsed time strings are not assumed to be instants.** For example, `evidence.device.observedTime` remains `keyword` until a precise temporal model is agreed. Artifact `originalValue` strings are retained separately from normalized `valueUtc`.

## Normative and derived files

- **Authoritative record fields:** `schema/4n6-record.schema.json` (`x-4n6-*` annotations on each field).
- **Authoritative bundle fields:** `schema/4n6-bundle.schema.json`; record `$defs` are copied verbatim from the individual record schema.
- **Generated machine-readable registry:** `schema/4n6-field-types.json` (715 full paths across all 22 record types; includes nested paths).
- **Generated CSV registry:** `docs/field-types.csv` (same paths, useful for SQL, SharePoint, and spreadsheets).
- **Generated Elasticsearch mappings:** `integrations/elasticsearch/record-types/*.mapping.json`, one per record type.

A field registry entry includes its `fieldPath`, `dataType`, `semanticType`, `jsonType`, `cardinality`, `required`, `indexed`, `keywordSubfield`, `jsonFormat`, `sqlServerType`, `sharePointType`, and `description`.

The `recordType.field` prefix is used *only* for catalog navigation. In the actual JSON record, `collectedAt` is a top-level key on an `evidence` record. Within an array, `hashes[].value` means the `value` of each hash entry.

```json
{
  "recordType": "evidence",
  "field": "collectedAt",
  "fieldPath": "evidence.collectedAt",
  "dataType": "date",
  "semanticType": "utc_datetime",
  "jsonType": "string",
  "cardinality": "one",
  "required": false,
  "indexed": true,
  "keywordSubfield": false,
  "jsonFormat": "date-time",
  "sqlServerType": "DATETIMEOFFSET(7)",
  "sharePointType": "Date and Time (UTC)"
}
```

The corresponding normative schema field is:

```json
"collectedAt": {
  "type": "string",
  "format": "date-time",
  "pattern": "Z$",
  "description": "UTC RFC 3339 timestamp ending in Z",
  "x-4n6-type": "date",
  "x-4n6-semantic-type": "utc_datetime"
}
```

The `x-4n6-*` entries are **custom JSON Schema annotations**, not validation keywords. Existing Draft 2020-12 validators ignore them. They are used by type-aware tools, catalog generators, or mapping adapters.

## Commands

```bash
# Regenerate catalog (JSON + CSV) and search engine mappings
python tools/field_types.py generate

# Fail if generated outputs do not match normative JSON Schemas
python tools/field_types.py check

# View one exact type definition
python tools/field_types.py explain data_object.hashes[].value

# See the available logical types
python tools/field_types.py list-types
```

CI runs the field type and taxonomy catalog checks, schema/reference validation, and unit tests. A pull request that edits field annotations without regenerating derived files fails CI.

## Elasticsearch / OpenSearch mapping strategy

The generated mappings deliberately use **one index per record type**, such as `4n6-evidence` and `4n6-authority`. A single shared index cannot safely unify every field: e.g. `authority.scope` is narrative `text`, whereas `hash.scope` is an exact enum `keyword` embedded in `data_object.hashes`. Nested arrays must also retain per-item correlations.

Mappings are *mapping objects*, not complete index creation requests: when creating an index, place the appropriate file under the request's `mappings` key. For example:

```json
{
  "mappings": {
    "dynamic": false,
    "properties": {
      "evidenceNumber": { "type": "keyword", "ignore_above": 2048 },
      "collectedAt": { "type": "date" }
    }
  }
}
```

This abbreviated illustration is **not** the full generated file. The generated per-type mapping is authoritative for the optional Elasticsearch projection. Neither these mappings nor the annotations implement ECS field naming and categorization.

Large `properties`, `details`, and `extensions` objects remain in `_source` but are indexed with `enabled: false`, preventing arbitrary parser-generated keys from causing uncontrolled mapping growth. Applications needing indexed artifact properties should declare separately versioned field definitions and mappings.

**Hash and identifier preservation:** `keyword` is case-preserving by default, but Elasticsearch mapping here has `ignore_above: 2048`. Values longer than that remain in `_source` but cannot be queried by indexed exact match unless an application selects a suitable mapping. Distinguish canonicalized hash algorithms from source-original values in future schema versions.

## SQL and SharePoint projection guidance

`sqlServerType` and `sharePointType` are **recommendations, not generated DDL**. SQL Server `UNIQUEIDENTIFIER`, `DATETIMEOFFSET(7)`, and `BIGINT` are recommended for UUIDs, timestamps, and byte counts. String fields use `NVARCHAR(MAX)` by default to avoid silent truncation. Restrict and index only fields where a domain limit has been validated. Arrays and objects are projected as JSON text in the simple mapping; a normalized SQL implementation should use child tables and typed columns.

In SharePoint, prefer Date and Time columns for normalized timestamps, text columns for UUIDs and hashes, and a separate list for repeated relationships. A **Single line of text** field has size limits; long paths should use multiline text. SharePoint Number columns can lose exact precision for large byte counters, so use **text** if you must transport exact large integers through SharePoint. The main evidence and artifact source of truth should remain a system designed for accurate typed storage, validation, and audited writes.

## Compatibility

`v0.2.0` added canonical fields to `artifact` and introduces new schema URNs. The validator accepts both old `0.1.0` records (unchanged) and new `0.2.0` records; the latter require classification fields for artifacts. Older validators cannot be assumed to accept `0.2.0` records. See [Artifact taxonomy](artifact-taxonomy.md). Field type annotations do not prove evidence authenticity, cryptographic correctness, custody completeness, or report sufficiency.

## References

- Elastic Common Schema: https://www.elastic.co/docs/reference/ecs/ecs-guidelines
- ECS data-type conventions: https://www.elastic.co/docs/reference/ecs/ecs-conventions
- ECS fields.csv format: https://github.com/elastic/ecs/blob/main/generated/csv/fields.csv
- JSON Schema 2020-12: https://json-schema.org/draft/2020-12/json-schema-core


## v0.3.0 new semantics

`collection_session.collectorIds` and `organization_unit.parentUnitId` are UUID references (`keyword`); `evidence.receivedAt` and `work_item.stageEnteredAt` are UTC `date`; `evidence.nominalCapacityBytes` is nonnegative `long` in bytes; `custody_event.acknowledgment` is typed `object` with individually typed members. The physical storage reference is an **opaque sensitive keyword** and should be redacted where necessary. See [Shadow Matrix interoperability](shadowmatrix-v0.3.md).

## v0.4.0 new semantics

`displayId` is a keyword, never a foreign key. `timeline_event.time.localDate` is a calendar-date keyword (not an invented UTC instant); normalized times retain UTC date mappings. `audit_event.changes[].previousValue` and `newValue` are arbitrary JSON values and are deliberately unindexed, including scalar and null values. Report sections and finding relationships are nested arrays. Conditional requiredness remains in the normative schema, not the flat catalog.
