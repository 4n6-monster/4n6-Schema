# 4n6Schema v0.2.0 — Canonical forensic artifact taxonomy

**Status:** Early interoperability draft. The canonical definitions are the JSON Schema at
`schema/4n6-record.schema.json`, and the machine-readable controlled vocabulary at
`schema/4n6-artifact-taxonomy.json`. This project is not ECS-compatible by default and
**does not claim conformance to CASE/UCO**. The catalogue uses ECS-inspired field type semantics.

## Purpose

Artifact parsers from different products tend to call the same concept by different names.
4n6Schema defines optional *typed facets* that normalize important concepts without removing
original parser values, an artifact's forensic source locator, or tool provenance.

Each `artifact` still has `artifactType` (original source/parser nomenclature) and
`properties` (unmodified, opaque source-specific data). For records declaring
`schemaVersion: "0.2.0"`, `"0.3.0"`, or `"0.4.0"`, `artifactCategory` and `artifactSubtype` become **required**, as does
the corresponding category facet. Other category facets may coexist; `artifactCategory`
selects the *primary* concept, not an exclusive representation.

| Category | Registered subtypes | Representative canonical fields |
| --- | --- | --- |
| `file` | `file.regular`, `file.directory`, `file.deleted` | `artifact.file.name`, `.path`, `.sizeBytes`, `.hash.sha256`, `.hash.md5` |
| `email` | `email.message`, `email.attachment` | `artifact.email.sender`, `.to`, `.subject`, `.body`, `.sentAt` |
| `message` | `message.chat`, `message.sms`, `message.mms` | `artifact.message.sender`, `.recipients`, `.body`, `.conversationId` |
| `browser` | `browser.visit`, `browser.bookmark`, `browser.download`, `browser.search` | `artifact.browser.url`, `.visitedAt`, `.searchQuery` |
| `location` | `location.coordinate`, `location.route_point` | `artifact.location.latitude`, `.longitude`, `.geo`, `.accuracyMeters` |
| `call` | `call.record`, `call.voicemail` | `artifact.call.caller`, `.callee`, `.durationMilliseconds` |
| `contact` | `contact.person`, `contact.organization` | `artifact.contact.displayName`, `.phoneNumbers`, `.emailAddresses` |
| `media` | `media.image`, `media.video`, `media.audio` | `artifact.media.filename`, `.mediaType`, `.capturedAt` |
| `system` | `system.event`, `system.application`, `system.user` | `artifact.system.eventId`, `.provider`, `.occurredAt` |
| `network` | `network.connection`, `network.dns`, `network.wifi` | `artifact.network.sourceIp`, `.destinationIp`, `.domain`, `.observedAt` |

There are **10 primary categories and 27 subtypes** in v0.2.0. Categories and subtypes are
controlled vocabularies, not free-form strings. Propose additional standard values through
repository issues and CI-backed changes; vendor-specific types remain in `artifactType`,
`externalIds` and `extensions`. Do **not** invent unregistered canonical subtype names.

## Canonical JSON representation

The displayed *field path* is `recordType.<nested field>`, like `artifact.file.hash.sha256`.
The JSON record does **not** have an outer `artifact` property (that prefix denotes the record type).

```json
{
  "schemaVersion": "0.2.0",
  "recordType": "artifact",
  "id": "24ae8794-3971-53b6-acf4-59afc40cad9b",
  "caseId": "f3fcca06-2c56-565a-9edb-81102b225872",
  "createdAt": "2026-11-08T15:00:00Z",
  "evidenceId": "1204717c-02ce-55fb-bfec-065cc524898b",
  "sourceDataObjectId": "36026d85-e5c5-53af-be2f-c35e02fb54cc",
  "artifactType": "original_parser:filesystem_entry",
  "artifactCategory": "file",
  "artifactSubtype": "file.regular",
  "sourceLocator": {
    "kind": "path",
    "path": "/Users/demo/Documents/example.txt"
  },
  "file": {
    "name": "example.txt",
    "path": "/Users/demo/Documents/example.txt",
    "sizeBytes": 16384,
    "hash": {"sha256": "abababababababababababababababababababababababababababababababab"}
  }
}
```

The IDs and hashes above are synthetic. Use
[`examples/artifact-taxonomy-bundle.json`](../examples/artifact-taxonomy-bundle.json)
for a full, locally linked 32-record example that includes all 10 categories.

## Type, time, and semantics

- `keyword`: exact-match identifiers, hashes, URLs, email addresses, phone numbers.
- `text`: analyzed prose (message bodies, file descriptions, email subjects).
- `date`: normalized UTC instant (`2026-10-29T08:00:00Z`); store unparsed/original
  timezone, precision and interpretation in the existing `artifact.timestamps[]` collection.
- `long`: exact whole-number byte counts, dimensions, counts, durations and ports.
- `double`: numerical coordinates and approximations, never file-byte counts.
- `ip`: IPv4 or IPv6 (Elasticsearch mapping) — validate syntax in an application if necessary.
- `geo_point`: `{ "lat": 32.75, "lon": -97.33 }` WGS84 point for geo search.
  If both `location.geo` and scalar `latitude`/`longitude` are present, their values
  must agree. The optional CLI taxonomy check enforces this.
- `object` and `nested`: correlated structured fields, with opaque original
  parser data stored under `properties` rather than creating unbounded search fields.

**Hash scope warning:** `artifact.file.hash.sha256` refers to the bytes of the
*particular logical file* represented by the artifact. It is not interchangeable with
`data_object.hashes[]` (forensic extraction/image/container bytes). Neither is a verified
hash until supported by appropriate processing and verification provenance.

**Identity warning:** a contact name, email address, or location sample is an observation
from a source record, not independent evidence of the human sender, owner, or presence.

## Existing artifact records and migration

- `v0.1.0` artifacts continue to validate unchanged under the v0.2.0 validator.
- Preserve the artifact's original stable `id`, `caseId`, `evidenceId`, `sourceDataObjectId`,
  `sourceLocator`, `processingRunId`, `artifactType`, `timestamps`, and `properties`.
- Map source fields to a matching canonical facet; do not fabricate missing values.
- When publishing a record as `schemaVersion: "0.2.0"`, provide a registered
  `artifactCategory`, `artifactSubtype`, and category facet.
- Test both JSON Schema **and** cross-reference / semantic checks before ingesting.
- Keep an unmodified source record when migration is applied in production;
  record adapter/version and migration in a separately audited application log.
- The v0.2 validator accepts both 0.1 and 0.2 records but a v0.1 validator will reject
  new 0.2 records. Consumers should negotiate/inspect versions; do not just relabel.

### Adapter mapping examples

| Source/parser label (illustrative) | Canonical destination | Transformation considerations |
| --- | --- | --- |
| `FileName` | `artifact.file.name` | Exact original basename; do not infer full path |
| `SHA256` | `artifact.file.hash.sha256` | Only if digest covers the represented logical file |
| `From` | `artifact.email.sender` | Preserve source value; no verified identity inference |
| `To[]` | `artifact.email.to[]` | Keep original order and addresses |
| `ChatText` | `artifact.message.body` | Preserve original raw parser property as well |
| `VisitedUTC` | `artifact.browser.visitedAt` | Only if source timestamp is unambiguously UTC |
| `GPS.Lat/GPS.Lon` | `artifact.location.latitude/.longitude` | Confirm WGS84 datum before normalization |
| `SrcAddress` | `artifact.network.sourceIp` | IPv4/IPv6; don't use for arbitrary device IDs |

## CLI and generated artifacts

```bash
python -m pip install -r requirements-dev.txt
python tools/artifact_taxonomy.py list
python tools/artifact_taxonomy.py explain message.sms
python tools/field_types.py explain artifact.file.hash.sha256
python tools/validate.py examples/artifact-taxonomy-bundle.json --check-references
python tools/validate.py examples/artifact-taxonomy-records.jsonl --check-references
python tools/validate.py individual-artifact.json --check-taxonomy
python tools/field_types.py check
python tools/artifact_taxonomy.py check
python -m unittest discover -s tests -v
```

`--check-references` is for **complete** locally linked bundles and also checks taxonomy
semantics. `--check-taxonomy` does not require records referenced by UUID to be present;
use it for individual records or partial exports. JSON Schema validation is always applied.
The validators do not inspect actual evidence bytes, authenticate sources, or recompute hashes.

The field catalogue `docs/artifact-field-catalog.csv` is machine-generated from the same
annotated JSON Schema as `docs/field-types.csv`. See
[`docs/case-uco-interop.md`](case-uco-interop.md) for **proposed**, unimplemented CASE/UCO
mapping approaches.


## v0.3.0 compatibility

The original 10 categories and 27 subtypes remain unchanged (taxonomy registry version `0.2.0`). The v0.3.0 record contract retains mandatory taxonomy facets on new v0.3 artifact records. New operational `data_object.role=documentation_photo` is **collection documentation**, not an additional parsed `artifact` category.

The v0.4.0 record contract retains the same taxonomy and mandatory facets for v0.2+ artifacts.
