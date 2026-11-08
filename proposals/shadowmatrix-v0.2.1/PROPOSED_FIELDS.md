# Candidate additions for 4n6Schema v0.3+ (proposal only)

Date: 2026-11-08  •  Source use case: Shadow Matrix forensic evidence collection, workflow monitoring, and cross-office reporting  •  Target: independent 4n6Schema repository

**Do not modify the published v0.2.0 schema.** Each suggestion below requires review, collision assessment, fixture updates, JSON Schema conditional rules, typed field-catalog updates, and versioned compatibility tests.

| ID | Priority | Proposed concept / field | Suggested 4n6 type | Reason / semantics | Interim mapping |
|---|---|---|---|---|---|
| SM-01 | P0 | New `collection_session` record type | `object` / record | One collection event groups many evidence items, collector(s), location, collection timestamp, authorities, methods, and notes. Separate from evidence and custody. `id`, `caseId`, `createdAt`, `collectionNumber`, `collectedAt`, `collectorIds`, `authorityIds`, `evidenceIds` and location. Consider optional record-to-record rather than arrays for very large sessions. | `shadowmatrix.collectionId`, `.collectionRecordId` |
| SM-02 | P1 | `evidence.receivedAt` | `date`, UTC | Receipt time differs from collection time and starts queue-aging statistics. Do not reuse `collectedAt`. | `shadowmatrix.receivedAt` |
| SM-03 | P1 | `evidence.nominalCapacityBytes` | `long` | Device's advertised/nominal capacity. Distinct from acquired `data_object.sizeBytes` and forensic image size. | `shadowmatrix.capacityBytes`, `.capacityGb` |
| SM-04 | P1 | `work_item.phase` | `keyword` | Controlled processing phase such as pending / examination / reporting / completed. Phase is separate from task state/status; preserves triage dashboard across tools. | `shadowmatrix.examinationStatus` |
| SM-05 | P1 | `case.caseAgentId` | `keyword` UUID actor ref | Separate investigative case agent from assigned examiner and audit actor; avoid name-only mapping. | `shadowmatrix.caseAgentId` on evidence |
| SM-06 | P1 | Organization unit directory (`organization_unit`) and `case.officeId`, `case.laboratoryId` or assignment relations | record + keyword UUID | Filter across offices/labs consistently, support hierarchies and changes over time. Determine global vs case-scoped identity model before adding this type. | `shadowmatrix.office`, `.lab` |
| SM-07 | P2 | `evidence.device.deviceType` | `keyword` controlled vocabulary | Smartphone, tablet, desktop, laptop, server, wearable, etc., separate from broad `evidence.category`. | `shadowmatrix.evidenceType` |
| SM-08 | P2 | `data_object.documentationCategory`, `data_object.capturedAt` | `keyword`, `date` | Documentation photo role/category (front/back/identifier/condition), capture time vs import time. Avoid confusing collection photos with forensic artifacts. | `shadowmatrix.photoCategory`, `.photoCapturedAt` |
| SM-09 | P2 | `evidence.currentStorageReference` / storage event relation | `keyword` / record reference | Track where an item is housed without changing historical custody events. Preserve movement history. Avoid exporting secret local paths by default. | `shadowmatrix.storageReference` |
| SM-10 | P2 | `custody_event.acknowledgment` | signed record reference / structured object | Custody receiver acknowledgment, seal observation and digitally signed documentary reference; separate cryptographic attestation spec required. | Not implemented; current custody is basic event tracking |
| SM-11 | P2 | `work_item.stageEnteredAt` / stage history relation | `date` / UUID record link | Fast standardized aging metrics even after reopen/hold cycles; prefer canonical workflow events as source of truth. | `shadowmatrix.startedProcessingAt`, `.startedReportingAt`, `.finishedReportingAt` |

## Review priorities

**First:** SM-01 collection-session entity, SM-02 receipt time, SM-03 capacity, SM-04 examination phase. They reduce the most application-specific mapping.

**Second:** SM-05 and SM-06 for multi-agency and team-mode identities. A first-class organization/unit model is better than strings copied into every evidence record.

**Third:** photo documentation, device subtypes, custody acknowledgments, and denormalized performance fields.

## Suggested schema-design rules

1. Preserve all 17 v0.2.0 record definitions unless an explicitly versioned migration is approved.
2. For new record types, require the standard envelope (`schemaVersion`, `recordType`, `id`, `caseId`, `createdAt`) unless a separate global-directory scope is formally specified.
3. Specify `x-4n6-type`, semantic type, units, UTC timestamps, controlled vocabularies, and cross-reference rules for every new field.
4. Distinguish physical evidence, derived acquisition data, collection documentation photos, custody, and work tracking.
5. Do not use person names as permanent identity keys; require stable actor references for team operations.
6. Provide synthetic examples and tests that also validate older 0.1 and 0.2 records unchanged.
7. Define permissions, privacy classification, and retention semantics separately; JSON Schema alone cannot enforce them.
