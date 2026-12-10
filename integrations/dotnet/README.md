# 4n6Schema.Core (.NET 8+, preview)

The source project `4n6Schema.Core/` is dependency-free and can be referenced by .NET 8, 9 and 10 applications. It generates typed transport models for every record, nested defined object, bundle and package manifest. UUIDs use `Guid`, timestamps remain strings to preserve fractional precision and uncertainty, controlled vocabularies remain strings, and opaque JSON uses `JsonElement` (including explicit null in audit changes). Schema files are embedded as resources. The library does not incorporate a legacy converter, database or UI framework.

```csharp
using FourN6Schema.Core;
var bundle = SchemaJson.ReadBundle(File.ReadAllText("case.json"));
foreach (var finding in bundle.Records.OfType<FindingRecord>())
    Console.WriteLine($"{finding.DisplayId}: {finding.Title}");
```

**Validate untrusted data first.** The library is a transport codec, not a full JSON Schema implementation. `CheckEnvelope` is a basic helper only; use the normative JSON schemas with a Draft 2020-12 validator and the Python semantic/reference checker, or implement equivalent validation. GUIDs are serialized in canonical lowercase; UUID spelling is not a meaningful difference, but compare source bytes separately when they are evidence. Preserve source files and hashes; the typed codec is not a byte-preserving archive. Use `SchemaJson.OpenSchema("record")`, `"bundle"`, or `"package"` to access the pinned definitions. The codec rejects duplicate JSON property names and unexpected model properties; it does not validate version-specific conditionals, enum vocabularies or cross-record integrity.

From the repository root:

```bash
python tools/generate_dotnet.py check
dotnet build integrations/dotnet/4n6Schema.Core/4n6Schema.Core.csproj -c Release
dotnet run --project integrations/dotnet/4n6Schema.Core.SmokeTests -- examples/artifactmatrix-v0.4-bundle.json /tmp/4n6-roundtrip.json
python tools/validate.py /tmp/4n6-roundtrip.json --check-references
dotnet pack integrations/dotnet/4n6Schema.Core/4n6Schema.Core.csproj -c Release
```

The package version is `0.4.0-preview.1`, independent of the data-contract version. No NuGet publication is implied. The release workflow builds and packs it, and verifies JSON round trips against all sample bundles. Do not publish the package before CI succeeds. Any full .NET-native semantic/schema validator is future work; the Python implementation is the reference validator for this release.
