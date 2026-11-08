# 4n6Schema v0.1.1 — ECS-inspired typed field registry

Adds explicit logical data types to 4n6Schema while leaving existing v0.1.0 JSON records unchanged.

- 373 annotated properties in the 17 record and six supporting definitions.
- 422 expanded, fully qualified field paths in the machine-readable JSON catalog and CSV.
- Logical types: keyword, text, date, long, boolean, object, nested, with double, ip, geo_point reserved for later.
- Search index definitions: 17 per-record-type Elasticsearch mappings.
- SQL Server and SharePoint type projection suggestions, with precision and truncation cautions.
- Offline generation, drift detection, and test coverage.

Contract compatibility: `schemaVersion` remains `0.1.0` and existing payloads continue to validate. This is not Elastic Common Schema (ECS) compliance. No live Elasticsearch, Microsoft SQL Server, or SharePoint deployment test is claimed.

Suggested release tag: `v0.1.1` (pre-release).
