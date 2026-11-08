# 4n6Schema v0.3.0 — Shadow Matrix interoperability proposal integration

**Status:** Draft prerelease. **Contract version:** `0.3.0`. **Date:** 2026-11-08.

This release reviews and adopts the 11 candidate changes in the supplied
`4n6Schema-ShadowMatrix-Proposals-v0.2.1.zip` without modifying the historical
v0.2.0 release archive. Original proposals and the application’s existing mappings are
preserved in `proposals/shadowmatrix-v0.2.1/` for audit and design traceability.

## Reviewed proposal disposition

| Proposal | Disposition | Implemented in v0.3.0 |
| --- | --- | --- |
| SM-01 | Accepted | New `collection_session` entity, collector/evidence/authority IDs, `evidence.collectionSessionId` reverse link. |
| SM-02 | Accepted | `evidence.receivedAt` in UTC. Distinct from collectedAt and custody history. |
| SM-03 | Accepted | `evidence.nominalCapacityBytes` signed 64-bit, unit bytes. |
| SM-04 | Accepted | `work_item.phase` controlled enum; separate from status. |
| SM-05 | Accepted | `case.caseAgentId` linking an `actor` record. |
| SM-06 | Accepted with case-scope decision | `organization_unit` record with case-local IDs, hierarchy; case office/laboratory and optional actor/assignment affiliations. |
| SM-07 | Accepted | `evidence.device.deviceType` controlled device classification. |
| SM-08 | Accepted | `data_object.role=documentation_photo`, classification, optional capture time and caption. |
| SM-09 | Accepted as read model | `evidence.currentStorageReference` opaque location identifier; custody remains source of historical movement. |
| SM-10 | Accepted as documentary assertion | `custody_event.acknowledgment` actor, time, seal observation and referenced supporting document; **no cryptographic signature verification claim**. |
| SM-11 | Accepted as read model | `work_item.stageEnteredAt`, `phaseEnteredEventId`, and `workflow_event.phase`; workflow events remain authoritative. |

## Compatibility

- Existing `0.1.0` and `0.2.0` records and bundles validate unchanged with the **v0.3 validator**.
- New fields on existing records and the two new record types require `schemaVersion: "0.3.0"`.
- Old validators may reject `0.3.0` records; deploy a v0.3-capable consumer before exporting upgraded records.
- Artifacts in `0.2.0` **and** `0.3.0` retain mandatory category/subtype/facet requirements.
- Mixed-version records are permitted in a v0.3 bundle; the bundle version identifies the exchange contract, not an instruction to coerce underlying records.
- Core record count increases from 17 to **19**. Typed field paths increase from 527 to **590**, with 19 per-record Elasticsearch mapping files.

## Verification

```bash
python -m pip install -r requirements-dev.txt
python tools/validate.py examples/demo-bundle.json examples/artifact-taxonomy-bundle.json --check-references
python tools/validate.py examples/shadowmatrix-v0.3-bundle.json examples/shadowmatrix-v0.3-records.jsonl --check-references
python tools/field_types.py check
python tools/artifact_taxonomy.py check
python tools/reference_docs.py check
python -m unittest discover -s tests -v
```

The 38-record example is synthetic, with both new entity types, case office/lab hierarchy,
collection session, receipt, nominal capacity, device type, documentary photograph,
acknowledgment, current-storage reference, and an event-derived reporting phase.
See `docs/shadowmatrix-v0.3.md` and `docs/shadowmatrix-migration-v0.3.csv`.

**Validation limitations:** These checks are structural and case-local semantic checks.
They do not verify actual device capacities, forensic hashes, signatures, legal authority,
chain-of-custody completeness, archive integrity, privacy controls, or evidence provenance.
