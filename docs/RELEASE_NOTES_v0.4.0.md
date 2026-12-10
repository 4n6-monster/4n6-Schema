# 4n6Schema v0.4.0 — examination, findings, reporting and exchange

**Status:** draft prerelease. **Contract version:** `0.4.0`. **Date:** 2026-12-10.

This release implements the Artifact Matrix-oriented proposals in the vendor-neutral standard, without embedding Artifact Matrix, its private storage model, or a legacy converter.

| Proposal | Disposition |
| --- | --- |
| AM-01 | Optional editable `displayId`; UUID identity retained |
| AM-02 | Directed typed `finding.relationships`; reference checks |
| AM-03 | Structured facts, interpretation, significance, confidence, methodology, tags, finding type |
| AM-04 | Case/evidence byte-object scopes, exhibits and documents, finding/report attachments |
| AM-05 | New `examination_activity` record |
| AM-06 | Optional package manifest and `.4n6` ZIP checker; detached signature descriptor, independent authentication required |
| AM-07 | Bundle profiles, completeness and typed external reference declarations |
| AM-08 | New `timeline_event` with date-only, range and uncertain timestamps |
| AM-09 | Structured JSON Pointer audit changes, revision IDs, restoration and new `tombstone` record |
| AM-10 | Ordered report sections and attachments/activity links |
| AM-11 | Generated typed .NET 8+ `4n6Schema.Core` source preview and CI build/pack/round-trip gate; full validation remains separate |
| AM-12 | Informational extension registry and submission governance (no unapproved namespaces seeded) |

## Compatibility

The validator supports v0.1.0, v0.2.0, v0.3.0 and v0.4.0 records. Legacy fixtures remain byte-for-byte unchanged. New v0.4 fields/record types require v0.4, while prior v0.3-only features remain available in v0.4. The existing artifact taxonomy continues to be mandatory for v0.2 and later artifacts. The new data-object conditional preserves the legacy evidence association requirement unless an explicit v0.4 case scope is valid. Older validators may reject v0.4 payloads. No private legacy application case format is automatically converted by this standard.

## Repository additions

- 22 record types and 715 fully qualified typed field paths; regenerated field catalog, SharePoint and Elasticsearch projections.
- Full 45-record synthetic bundle, matching JSONL, per-type CSV, partial bundle, and a synthetic `.4n6` package with manifest and verified attachment.
- Package validation, expanded reference/semantic checks and new regression tests.
- Source-generated .NET models, transport helpers, smoke-test project, embedded schemas, build/pack CI.
- [Detailed specification](artifactmatrix-v0.4.md), [package profile](package-v0.4.md), [migration table](artifactmatrix-migration-v0.4.csv), [extension registry](extension-registry.md), and [publishing instructions](publishing-v0.4.md).

## Release gates and limitations

Local Python tests (102/102) and generated-document checks passed; see [verification report](RELEASE_VERIFICATION_v0.4.0.md). The .NET SDK was not available in the release preparation environment; GitHub CI must build, execute smoke tests and pack the source preview before NuGet publication. The Python validator is the reference structural and semantic checker; .NET transport is not an independent full JSON Schema validator. Signature trust, external-reference resolution, application policy and actual forensic correctness remain responsibilities of consumers. No official, accredited, CASE/UCO or ECS conformance is claimed. Publish as a prerelease, not a stable standard.
