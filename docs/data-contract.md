# Data contract and interoperability rules (v0.4.0)

This document explains semantics for the normative JSON Schemas in `schema/`.
In a conflict, the published machine-readable JSON Schema determines **structural**
validity; this document provides additional **application-level** requirements.

## 1. Envelope and identity

Every record declares a supported `schemaVersion` (`0.1.0`, `0.2.0`, `0.3.0`, or `0.4.0`), discriminator `recordType`, stable UUID
`id`, UUID `caseId`, and RFC 3339 UTC `createdAt`. These records are case-scoped by design.
The `case` record's `id` MUST equal its `caseId`. Identifiers must remain stable across
imports and exports; maintain tool-specific identifiers in `externalIds`.

`sourceSystem` identifies the producing system and MUST NOT be treated as an authenticated
signature. Consumers should retain origin metadata and independently authenticate inputs.

`extensions` is provided for **namespaced** optional properties (for example,
`"lab.example.examinationQueue": "priority"`). Extension producers should document their
namespace and meaning. Other applications may preserve but ignore unrecognized extensions.
Avoid embedding access tokens, credentials, or actual evidence bytes.

`createdById` refers to an `actor` record when included in a self-contained export.

## 2. Schema documents

- Individual record: `schema/4n6-record.schema.json`.
- Exchange bundle: `schema/4n6-bundle.schema.json`.
- JSONL: one individual record per nonempty line, UTF-8.
- Record type is defined by the constant `recordType` discriminator.
- Unknown top-level fields fail schema validation unless put under the optional `extensions` object.
- Current schema IDs use `urn:4n6schema:schema:record:0.4.0` and `urn:4n6schema:schema:bundle:0.4.0`.
  These are identities, not HTTP endpoints. Consumers should resolve packaged schemas locally.

The `--check-references` CLI flag verifies internal links for full exports or explicitly declared partial references in v0.4 bundles. Because
JSON Schema alone cannot check that a UUID points to an existing record, applications MUST
implement referential checks or enforce database foreign keys separately.

## 3. Record ownership and data lifecycle

| Area | Record types | Suggested primary owner |
| --- | --- | --- |
| Case identity, people, authority | `case`, `actor`, `authority` | Shadow Matrix / shared service |
| Inventory, custody | `evidence`, `custody_event` | Shadow Matrix |
| Acquisition and bytes | `acquisition`, `data_object`, `hash_verification` | Collector / shared evidence service |
| Processing and work assignments | `processing_run`, `work_item`, `workflow_event` | Shadow Matrix / processor |
| Examination, reporting | `artifact`, `finding`, `report`, `citation`, `examination_activity`, `timeline_event` | Artifact Matrix |
| Cross-cutting | `note`, `audit_event`, `tombstone` | Producer of each event |

Ownership above is a **deployment recommendation** and not a requirement of the schema.
Third parties may produce any record type with appropriate authorization and provenance.

## 4. Evidence, acquisition, data, and hash semantics

`evidence` is an inventory identity (a phone, drive, cloud account export, received media,
physical container, or another defined item). Its `category` is NOT legal authority.
`authority.authorityType` describes warrant, consent, or other authorization; collection
method and possession are separate facts.

`acquisition` identifies a collection/imaging/extraction **operation**: its operator, tools,
method, timestamps, limitations, and source evidence. There may be multiple acquisitions
for one evidence item. Each `data_object` describes a **specific hashable byte sequence**
(or a recordable output object), potentially tied to an acquisition and parent data object.

Hashes on a data object describe bytes within a defined scope; they are not evidence-item
hashes by implication. Independent `hash_verification` records capture expected versus
computed values, timing, verifier, and match result. A schema cannot recalculate hashes.

Never assume that hashes of distinct, dynamic mobile-device extractions must match.
A failed integrity check should remain part of history, not be overwritten.

## 5. Processing, workflow, and custody

`processing_run` identifies one actual processing attempt with input/output objects,
tool details, status, and warnings. Reprocessing should create another run, not
replace the first attempt's details.

`workflow_event` records work milestones such as `requested`, `received`,
`processing_started`, `processing_completed`, `reporting_started`, and
`reporting_completed`; each occurrence is a separate record. Do not confuse the
workflow `received` event with a custody transfer event. `work_item` identifies
an assignment or request and may have its own status and dates.

`custody_event` documents movement or possession of an evidence item. `audit_event`
documents metadata activity. Their histories should be append-only and protected by
application permissions. The schema does **not** prevent someone from overwriting
or deleting JSON records in insecure storage.

### Shadow Matrix milestone projection

| Dashboard field | Source | Important edge case |
| --- | --- | --- |
| Requested | `work_item.requestedAt` or request workflow event | Multiple requests may exist |
| Received | Evidence `received` workflow event | Custody receipt tracked separately |
| StartedProcessing | Earliest valid processing-start event/run | Multiple processing attempts |
| FinishedProcessing | Latest completed run/event per policy | Reopened and aborted runs |
| StartedReporting | Reporting-start event | Multiple report versions |
| FinishedReporting | Reporting-completed event | Report issued/approved is distinct |
| Notes | Linked `note` records | Retain author and history |

Implementations must publish projection rules so users interpret the dashboard consistently.

## 6. Forensic artifacts and findings

`artifact` is a tool- or examiner-observed source data item. Keep `sourceLocator`,
source data-object identity, extraction/processing provenance, and raw timestamp
semantics where available. `artifact.properties` is extensible and should not be
mistaken for a governed universal artifact taxonomy in v0.1.

`finding` represents examiner analysis. Link to supporting artifacts and evidence.
`report` is a versioned report; `citation` connects the narrative to findings,
artifacts, byte objects, and original evidence. A citation may be more specific than
a finding-level link. Implementers must preserve report revision/approval history.

## 7. Timestamp and missing-data policy

- Newly generated timestamps MUST be UTC with an explicit `Z` suffix as the schema requires.
- Preserve original device timestamps and source-zone context using `artifact.timestamps`.
- Do not invent a UTC offset for ambiguous source data.
- Omit missing optional fields rather than generating plausible-looking values.
- Distinguish observation time, acquisition time, ingestion time, and reporting time.

## 8. Relationship and export rules

**Self-contained** bundles must resolve IDs locally. **Partial** exports may use external
references, but their completeness needs to be declared by the sending protocol. The v0.4 bundle defines `profile`, `completeness`, and `externalReferences`; prior bundle versions do not. See the v0.4 specification for validation and limitations.

Keep two records with the same content hash but different inventory identities distinct
unless the application explicitly models a deduplication relationship. Never merge by
hash alone. For system synchronization, implement idempotency, conflict detection,
source attribution, and authorization separately; the current schema does not define a
standard update/merge protocol.

## 9. Storage and scalability

The SQL Server example stages raw JSON. It does not implement production foreign keys,
transactional history, authorization, a reporting schema, or performance indexes for
millions of artifacts. SharePoint Lists can model operational case/evidence records but
should not be the canonical high-volume artifact store. CSV exports are intended for
import/staging and do not preserve relational constraints on their own.

## 10. Security

Data validity is not authenticity. Digitally sign manifests when applicable, verify bytes
against validated hash scopes, and enforce immutable history, access controls, retention,
and legal requirements in the host application. See `security-and-privacy.md`.

## 10. v0.2.0 artifact taxonomy

The artifact taxonomy introduces `artifactCategory` and `artifactSubtype` with a matching
canonical category facet (`file`, `email`, `message`, `browser`, `location`, `call`, `contact`,
`media`, `system`, or `network`). These fields are required for artifacts declaring
`schemaVersion: "0.2.0"`. Existing `0.1.0` records remain accepted and do not require
migration just to be read. Original source values and timestamps should be preserved.

See [Artifact taxonomy](artifact-taxonomy.md) for the controlled vocabulary, time and
hash meanings, migration examples, and per-field indexing types. The bundled CLI
`--check-references` includes cross-record and taxonomy consistency validation; the
standalone `--check-taxonomy` flag supports partial exports.


## 11. v0.3.0 collection, organizations, receipt, custody, and workflow

See [the complete operational interoperability specification](shadowmatrix-v0.3.md) and the [proposal migration map](shadowmatrix-migration-v0.3.csv). The v0.3 validator accepts v0.1 and v0.2 records unchanged. New fields and the two new record types are gated to `schemaVersion=0.3.0`. Collection and organizational IDs remain case-local; custody and phase history are append-only events, while current-state references are derived projections.


## 12. v0.4.0 examination, reporting and exchange

See [the v0.4 specification](artifactmatrix-v0.4.md). The optional package manifest is `schema/4n6-package.schema.json` and the [package profile](package-v0.4.md) defines byte integrity checking. Existing records remain supported; new fields and record types require v0.4.0.
