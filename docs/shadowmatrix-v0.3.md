# Shadow Matrix interoperability — 4n6Schema v0.3.0

This document is the adopted, vendor-neutral interpretation of the submitted Shadow Matrix
proposals; the original draft is preserved under `proposals/shadowmatrix-v0.2.1/`.
It defines record meanings, identity scope, conversions, and validation boundaries.

## Model and ownership

```text
case --------------> caseAgentId (actor)
  |  \--> officeId, laboratoryId (organization_unit)
  +-- organization_unit <-- actor.organizationUnitId
  +-- collection_session ---- collectorIds (actor[])
  |          | \----------- authorityIds (authority[])
  |          +-------------- evidenceIds (evidence[])
  |                                ^
  +-- evidence --------------------+ collectionSessionId
       | collectedAt / receivedAt (different instants)
       | nominalCapacityBytes (source label; not image file size)
       | currentStorageReference (sensitive current projection)
       +-- custody_event -> optional acknowledgment -> signed-document data_object
       +-- data_object (role=documentation_photo for collection photos)
       +-- work_item: status != phase
             +-- stageEnteredAt + phaseEnteredEventId -> workflow_event (append only)
```

### SM-01: Collection sessions

`collection_session` is a case-scoped first-class record that groups evidence collected
in one operation. Required fields: the common envelope plus `collectionNumber`,
`collectedAt`, nonempty `collectorIds`, and nonempty `evidenceIds`. Optional:
`authorityIds`, `location`, `methods`, and `notes`. `collectionNumber` is human-readable
and should be unique per case. `id` is the stable case-local UUID. Large collections
may use JSONL partitioning; exports of self-contained bundles must include all references
for `--check-references`.

Evidence retains its own `collectedAt`, `collectedById`, `collectionMethod`, and
`authorityIds`; the session does not override individual item provenance.
If evidence has a `collectionSessionId`, its ID must occur in that session's
`evidenceIds`. A session may list legacy evidence that has not yet adopted the reverse
link; if the reverse link is provided, disagreement fails semantic validation.

### SM-02 and SM-03: Receipt and capacity

- `evidence.collectedAt`: when item was collected.
- `evidence.receivedAt`: when item was received/accepted for inventory. Confirm
  correspondence to `custody_event.eventType=received` in applicable workflow.
- `evidence.nominalCapacityBytes`: declared device/media capacity; convert only
  with documented original units. Decimal GB is **1,000,000,000** bytes; binary GiB
  is **1,073,741,824** bytes. Do not infer one from an ambiguous `CapacityGb` label.
- `data_object.sizeBytes`: size of the particular acquired/output bytes. This is
  not a synonym for nominal device capacity.

### SM-04 and SM-11: Workflow state versus phase

`work_item.status` maintains task state (`pending`, `in_progress`, `blocked`, etc.).
`work_item.phase` is a *different* controlled value: `pending`, `examination`,
`reporting`, `completed`. Blocked reporting can therefore be represented as
`status=blocked` with `phase=reporting`.

`workflow_event` is append-only and should declare `phase` when it establishes a new
phase for a work item. `work_item.stageEnteredAt` is a **projection** of that event's
`occurredAt`; `phaseEnteredEventId` identifies the source event. If that event ID is
present, the validator checks that it references the same work item, case, phase,
and entry instant. Reopened work should generate a new event, not overwrite history.

Existing eventType values remain unchanged and `workflow_event.phase` is optional
for historical records. Without a source event, standalone timestamps can be stored
but should not be represented as validated workflow history.

### SM-05 and SM-06: Personnel and organization hierarchy

`case.caseAgentId` points to a case-local `actor`, separately from `case.leadExaminerId`.
An `actor.displayName` is not an identity. Reconcile provisional names and case-local
UUIDs against the agency roster before claiming a persistent identity mapping.

`organization_unit` has required `unitCode`, `name`, `unitType` and a case-scoped UUID.
`unitType` is `organization`, `office`, `laboratory`, `division`, `section`, `team`, or `other`.
A `parentUnitId` references a unit in the same case; cycles are rejected.
`case.officeId` must refer to `unitType=office`, while `case.laboratoryId` must refer
to `unitType=laboratory`. `actor.organizationUnitId` and `work_item.assignedUnitId`
are optional current affiliations. The schema does **not** claim a global directory
or resolve identity across different cases or agencies; use `externalIds` for
separately reconciled external identifiers.

### SM-07 and SM-08: Device subtypes and documentation photographs

`evidence.category` remains the broad evidence category. The optional
`evidence.device.deviceType` classifies an actual device (`smartphone`, `tablet`,
`laptop`, etc.); do not use it to rename file/dataset evidence.

Collection photographs are `data_object` records with `role=documentation_photo`.
They must carry a `documentationCategory` (`front`, `back`, `identifier`, `condition`,
`packaging`, `seal`, `scene`, `other`), may include a `documentationCaption` and
`capturedAt`, and must point to the relevant `evidenceId`. This role represents
*documentation metadata*, not a primary forensic image, parsed artifact, or
source-device hash. Original image bytes remain external to JSON exports.

### SM-09 and SM-10: Storage and custody acknowledgments

`evidence.currentStorageReference` is an opaque lookup label to aid inventory UIs.
Prefer non-sensitive identifiers like `VAULT-SHELF-4` over filesystem paths,
secrets, cage combinations, or full security-sensitive storage details. Omit/redact
it from exports without authorization. The sequence of `custody_event` records remains
the historical custody source; the current reference is a mutable read model.

The optional `custody_event.acknowledgment` object requires `acknowledgedById` and
`acknowledgedAt`. It can include `attestationType`, observed `sealCondition`,
`documentDataObjectId`, `reference`, and `remarks`. A supporting document is preserved
as a **data_object reference**, not embedded bytes or a validated digital signature.
If `toActorId` is present, the acknowledgment actor must match. Cryptographic signature
verification, attestation trust, authentication and privacy enforcement are outside
this initial contract.

## Export and migration policies

1. Keep v0.2 source records and the source schema snapshot available; do not mutate
   or republish the historic v0.2 release. Upgrade transformed *copies* to v0.3.
2. Map by **meaning**, not by identical names. Use
   [the mapping CSV](shadowmatrix-migration-v0.3.csv) to handle each proposed field.
3. Keep legal authority (`authority.authorityType`) separate from collection
   method (`evidence.collectionMethod`, `collection_session.methods`).
4. Do not fabricate missing actor identities, photographs, signed documents,
   evidentiary hashes, collected timestamps, or custody events.
5. Use a case-scoped `organization_unit` now. A future cross-case personnel/unit
   directory requires an explicitly separate identity governance specification.
6. Support partial JSONL references for streaming, or complete self-contained
   bundle validation with `--check-references`. Structural validation alone cannot
   validate external identity or storage systems.

## Data sensitivity

Location descriptions, storage references, personal names, agent IDs, legal authority,
photo captions, and acknowledgment documents may contain nonpublic investigative data.
Apply local authorization and redaction policies **before** export. No JSON Schema
keyword, ECS mapping, or `--check-references` option enforces authorization or retention.
