# Governance and version policy

**Project phase:** early draft. No independent standards organization is claimed.

## Who maintains the schema?

The GitHub repository maintainers review changes. Before declaring v1 stable, define
maintainer roles, issue/vote process, adoption criteria, and release signing policies.
This document is a proposed governance baseline, not a claim of formal consensus.

## Change procedure

1. Open a schema proposal using `.github/ISSUE_TEMPLATE/schema_proposal.yml`.
2. Explain the forensic use case, meaning, privacy impact, affected applications,
   compatibility expectations, and CASE/UCO implications if relevant.
3. Include JSON Schema changes plus an example and at least one regression test.
4. Confirm that existing records have not silently changed meaning.
5. Merge after review and document in `CHANGELOG.md`.
6. Publish releases with git tags (`v0.1.0`, `v0.2.0`, etc.) and corresponding artifacts.

## Versioning

- The project follows semantic versions for tagged releases (`MAJOR.MINOR.PATCH`).
- During the `0.x` draft period, **minor versions may introduce breaking changes**.
- After `1.0.0`, additive optional fields should normally be MINOR and breaking meaning,
  requiredness, or removal should normally be MAJOR changes.
- PATCH releases should correct documentation/tooling without breaking existing payloads.
- Every JSON payload declares `schemaVersion`, and validators should select an exact contract.
- Schema document `$id` URNs include the contract version and must not be reassigned to
  different meanings after a stable release.

## Controlled vocabularies

Define who can add new `eventType`, `category`, `authorityType`, and `artifactType` values.
Reserve `extensions` for nonstandard organization-specific properties. Use the [extension registry](extension-registry.md) for documented namespace ownership and explicit deprecation rules.

## Compatibility testing

- Validate example records and JSONL using the published schema.
- Validate local references, record types, and case boundaries for complete bundles.
- Test sample ingestion by Shadow Matrix and Artifact Matrix independently.
- Do not advertise CASE/UCO conformance without a tested schema mapping and validator.
- Avoid publishing production data in the test fixtures or CI logs.
