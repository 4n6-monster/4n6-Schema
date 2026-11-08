# 4n6Schema v0.2.0 — Normalized digital forensic artifact taxonomy

**Release designation:** pre-release. **Schema contract:** `0.2.0` (accepts legacy `0.1.0`).

## Added

- 10 forensic artifact categories and 27 registered subtypes with a JSON registry.
- Canonical typed artifact facets: `file`, `email`, `message`, `browser`, `location`,
  `call`, `contact`, `media`, `system`, and `network`.
- Example file hash, email address, message body, URL, WGS84 coordinates,
  IP address, OS event, call, media and contact semantics.
- Typed field registry, CSV catalog, and per-record Elasticsearch mappings regenerated.
- 32-record synthetic v0.2 example bundle + matching JSONL stream.
- Category/subtype/facet conditional validation; CLI checks for consistent GPS coordinates
  and processing-run evidence lineage; regression tests and GitHub Actions CI.
- Taxonomy documentation and source-to-canonical adapter guidance.

## Compatibility

- v0.1.0 examples validate **without modification** under the new 0.2.0 validator.
- v0.2.0 artifact records require `artifactCategory`, `artifactSubtype`, and the
  corresponding category facet; all 17 original record types remain.
- Older validators are **not** automatically forward compatible with v0.2.0 payloads.
- This is a draft schema project, **not** proof of forensic method integrity,
  evidentiary authenticity, ECS compliance, or CASE/UCO conformance.
- Full CASE JSON-LD adapters are out of scope and remain a future milestone.

## Verify

```bash
python -m pip install -r requirements-dev.txt
python tools/field_types.py check
python tools/artifact_taxonomy.py check
python tools/validate.py examples/artifact-taxonomy-bundle.json --check-references
python -m unittest discover -s tests -v
```

Suggested release tag: `v0.2.0` (mark as **pre-release**).
