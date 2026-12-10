# Integration guide: .NET, PowerShell, SQL Server, and SharePoint

4n6Schema is language-independent. The **wire format** (not the application's DB layout)
should be the common source of meaning.

## 1. Recommended integration pattern

```text
Collectors / Parsers ──┐
Shadow Matrix ─────────┤
Artifact Matrix ───────┼── JSON / JSONL / versioned API ── validated ingestion ── SQL / services
Other forensic tools ──┘                                       │
                                                                └── SharePoint/CSV views
```

Validate input, preserve the original JSON, resolve authoritative record IDs, check
application permissions, and then project records into database tables or API models.
Do not silently discard unrecognized `extensions` during round trips.

## 2. C# / .NET example — reading a bundle

.NET 8+ includes `System.Text.Json`. The code below **parses** JSON only; it does not
implement full JSON Schema Draft 2020-12 validation. Perform schema validation with a
compatible validator before trusting or storing the records.

```csharp
using System;
using System.IO;
using System.Text.Json;

using var file = File.OpenRead("examples/demo-bundle.json");
using var doc = JsonDocument.Parse(file);
foreach (var record in doc.RootElement.GetProperty("records").EnumerateArray())
{
    string recordType = record.GetProperty("recordType").GetString()!;
    string id = record.GetProperty("id").GetString()!;
    string caseId = record.GetProperty("caseId").GetString()!;
    Console.WriteLine($"{recordType} {id} -> case {caseId}");
}
```

To support Windows services, Blazor, APIs, and background processing tools, put the
contract in a separate library / NuGet package only *after* deciding on the code-generation
and schema-validation strategy. Use records from the shared schema rather than copy/pasting
Shadow Matrix entity classes into Artifact Matrix.

## 3. PowerShell example — reading a bundle

```powershell
$bundle = Get-Content './examples/demo-bundle.json' -Raw | ConvertFrom-Json
$bundle.records | Group-Object recordType | Sort-Object Name |
    Select-Object Name, Count
```

PowerShell's `ConvertFrom-Json` is a JSON parser, not a schema/reference validator.

## 4. SQL Server staging

Run `sql/sqlserver_staging.sql` on an authorized database to create `[f6s].Records`.
The script is a **non-destructive initial CREATE script**, not a migration or full
production schema. It is meant to store validated JSON payloads losslessly.

```sql
SELECT
    RecordType,
    COUNT(*) AS Total
FROM [f6s].Records
GROUP BY RecordType;
```

Validate schema, record permissions, and UUID references **before** inserting.
For production, use typed relational tables, foreign keys, idempotent import policies,
audited writes, retention controls, and provenance-aware event models.

## 5. SharePoint Lists and Power Automate

See `sharepoint-field-mapping.csv` for proposed column names and types.
A practical setup is to keep small operational entities (`case`, `evidence`, `work_item`,
`workflow_event`) in lists and link back to SQL-held artifact records or generated reports.

- Use a dedicated **Single line of text** field for canonical UUIDs. Do not treat a list item ID
  as the global evidence ID.
- Store UTC timestamp fields as Date and Time columns and account for SharePoint localization.
- Prefer a separate list or JSON payload for repeating relationships.
- Apply explicit list/library permissions and appropriate retention, not merely security by obscurity.
- Plan for indexing, throttling, pagination, and the SharePoint list view threshold.
- Do not send case details to unapproved cloud tenants or unreviewed Power Automate flows.

## 6. CSV and Excel formula risk

The `tools/export_csv.py` script produces **faithful CSV staging values** and JSON-encodes
nested values. It does not escape spreadsheet formulas, because rewriting cells would
change the transported data. CSVs containing untrusted strings must not be opened in
Excel or similar tools without an appropriate formula-injection mitigation in the
*display/export layer*. Consider producing a separate spreadsheet-safe view.

## 7. Shared typed field catalog

The normative record schema includes `x-4n6-type` (e.g., `keyword`, `text`, `date`, `long`, `nested`) and `x-4n6-semantic-type` annotations. Use the [typed field catalog](field-types.md) and generated `docs/field-types.csv` or `schema/4n6-field-types.json` to build adapters without guessing field types. `data_object.sizeBytes` is `long` / `BIGINT` / SharePoint exact-integer text; `evidence.collectedAt` is `date` / `DATETIMEOFFSET(7)` / SharePoint Date and Time.

Generate derived files with `python tools/field_types.py generate`, verify with `python tools/field_types.py check`. For search adapters, use per-record-type Elasticsearch mappings in `integrations/elasticsearch/record-types`. These are optional projections and are not ECS field naming mappings.

## 8. Contract compatibility

`schemaVersion` is an explicit field. Reject unsupported versions rather than guessing.
Never reinterpret `authorityType` as collection type or merge a device record with a
forensic image solely because both have an evidence number.

## 9. Normalized artifact taxonomy v0.2.0

A parser should preserve `artifactType`, `sourceLocator`, `sourceDataObjectId`,
`processingRunId`, and raw `properties`, then additionally populate the
registered category/subtype and its typed facet. For example, a smartphone
chat item can publish `artifactCategory: "message"`, `artifactSubtype: "message.chat"`,
`message.body`, and `message.sentAt`. The evidence tracking application can
consume classifications without understanding the original parser's table schema.

Canonical paths such as `artifact.file.name` are *registry* paths. Their wire
JSON keys are nested under a top-level `file` field on an `artifact` record.
Use `schema/4n6-artifact-taxonomy.json` for categories and `docs/artifact-field-catalog.csv`
for field types. Do not treat validation as proof of evidentiary authenticity.

For SharePoint, store low-volume artifact metadata (IDs, category, subtype) as
individual list fields and keep large full-text content/search indices in an
authorized database/search service. The generated SQL/SharePoint types are
recommendations for projections, not deployable complete table definitions.


## v0.3.0 Shadow Matrix adapter

Use [the v0.3 design guide](shadowmatrix-v0.3.md) and [CSV mapping](shadowmatrix-migration-v0.3.csv). `case.caseAgentId` and `case.officeId` require stable UUID resolution; don't use display-name keys. `evidence.receivedAt` is separate from collection and custody, and nominal device capacity never substitutes for acquired byte count. Migrate `evidence.extensions.shadowmatrix.*` **only** after verifying source semantics and timestamps. Legacy JSONL streams remain accepted. For importers, `organization_unit` and `collection_session` are case-scoped records; source records keep their own local identities.

## v0.4.0 examination and reporting

Use [the v0.4 specification](artifactmatrix-v0.4.md), [migration field map](artifactmatrix-migration-v0.4.csv), [optional package profile](package-v0.4.md), and [generated .NET integration](../integrations/dotnet/README.md). Keep stable UUIDs and editable `displayId` separate. Validate partial-reference declarations and resolve them before relying on remote records. Keep app-specific layout, configuration, and converters outside the standard.
