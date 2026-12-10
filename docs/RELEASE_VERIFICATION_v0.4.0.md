# Local release verification — v0.4.0

Prepared from the supplied v0.3.0 repository snapshot, commit identified in the ZIP as `f1683fd5497c5f1d4a4fc47fd3a89e4b6871df18`.

| Check | Result |
| --- | --- |
| Baseline v0.3 Python suite | 67/67 passed before changes |
| Updated Python suite | 102/102 passed (35 additional tests) |
| Legacy v0.1/v0.2/v0.3 JSON bundles and JSONL | All passed structural, reference and taxonomy checks |
| Original example files | 42 byte-identical to the supplied ZIP |
| v0.4 full JSON bundle and JSONL | 45 records each, passed |
| v0.4 partial bundle | 1 record and declared references, passed |
| Optional `.4n6` example | Declared size, SHA-256, record and reference checks passed |
| Record/bundle schema definitions | Identical shared definitions; JSON Schema metaschema checks passed |
| Generated field registry, catalog, SharePoint and Elasticsearch projections | Drift checks passed (715 typed paths, 22 record types) |
| Artifact taxonomy | 10 categories and 27 subtypes unchanged; generated catalog check passed |
| Generated C# source | Reproducibility check passed |
| Extension registry | Schema and namespace checks passed |
| .NET build, smoke tests and NuGet pack | **Not executed locally** — .NET SDK unavailable; CI required before publication of the .NET preview |
| Detached signature authentication | Not implemented by reference validator; independent verifier required |
| Live Elasticsearch, SharePoint, application integration and CASE/UCO conformance | Not tested or claimed |

These checks are offline structural, semantic, and example-integrity tests; they do not establish forensic authenticity or production readiness. Review and merge using the release gate in `.github/workflows/validate.yml`.
