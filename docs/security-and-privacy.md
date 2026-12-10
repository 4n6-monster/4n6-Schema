# Security, privacy, and evidence integrity

4n6Schema describes *what data looks like*, not *who can access it* or whether it is true.

## Mandatory implementation controls

1. **Least privilege and scoped access** for case records, evidence, reports, and notes.
2. **Secure transport and storage**, including encryption, secret management, backups,
   and access logs under the host organization's approved policy.
3. **Preserved source originals** and documented access to immutable acquisition data.
4. **Append-only custody/workflow/audit history**, with protected retention and correction
   events rather than untracked edits.
5. **Hash verification** over clearly defined byte scopes, with verification failures retained.
6. **Privacy / minimization** for exports, artifacts containing PII, protected work product,
   and potentially privileged communications.
7. **Authority and scope enforcement** in the application workflow; a `warrant` string
   alone does not determine what a user may lawfully search or disclose.
8. **Export audit and disclosure profiles** so recipients receive only authorized data.
9. **Input size and depth limits** when consuming records from untrusted sources.
10. **Signed or otherwise authenticated transport manifests** when required by policy.

## Model-specific caveats

- `sourceSystem` is an unauthenticated label unless the integration authenticates it.
- `hashes` are supplied claims; validate against actual byte objects where appropriate.
- CSV is not inherently safe for spreadsheet rendering: protect against formula execution.
- `extensions` and `artifact.properties` may contain sensitive data; apply the same controls.
- An open GitHub issue is public. Do not paste true evidence IDs, case numbers,
  warrants, witness details, or extraction output into public issues/PRs.
- The included staging SQL has no row-level-security or production retention policies.

## Future protocol features

Versioned signed exchange manifests, classification / disclosure labels, pseudonymization,
stronger case-level isolation profiles, and formal audit semantics are planned for consideration.


## v0.3.0 data protections

- `evidence.currentStorageReference` is a restricted, mutable lookup label. Do not export physical evidence locations, vault/cage details, network paths or credentials by default.
- `collection_session.location`, case office/laboratory names, actor memberships and authority references may expose sensitive investigative metadata; redact by policy.
- `custody_event.acknowledgment` is an assertion supported by referenced documents. No built-in signature verification, receipt authentication or nonrepudiation is provided.
- `work_item.stageEnteredAt` and `phaseEnteredEventId` are projections of `workflow_event`. Protect original workflow histories from destructive edits.
- Evidence-photo document metadata can contain serial numbers and other personal identifiers. Restrict access to both referenced objects and associated descriptions.

## v0.4.0 protections

The package validator does not extract entries and enforces path/inventory/size/hash checks, but does not authenticate detached signatures or authorize disclosure. External-reference declarations may disclose identifiers and case relationships; review them for data minimization. Structured audit change values and tombstone history may include sensitive metadata; apply access and retention policy independently. Never expose credentials or actual evidence in schema examples, registry submissions or CI logs.
