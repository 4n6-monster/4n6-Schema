using FourN6Schema.Core;
using System.Text.Json;
using System.Text.Json.Nodes;

if (args.Length != 2) throw new ArgumentException("Usage: <input bundle> <roundtrip output>");
var original = File.ReadAllText(args[0]);
var bundle = SchemaJson.ReadBundle(original);
if (bundle.Records.Count == 0 || bundle.Records.OfType<FindingRecord>().Count() == 0) throw new Exception("Missing findings");
foreach (var record in bundle.Records)
{
    var errors = SchemaJson.CheckEnvelope(record);
    if (errors.Count != 0) throw new Exception(string.Join("; ", errors));
}
var roundtrip = SchemaJson.WriteBundle(bundle);
if (!JsonNode.DeepEquals(JsonNode.Parse(original), JsonNode.Parse(roundtrip))) throw new Exception("JSON value round-trip drift");
var nullAudit = bundle.Records.OfType<AuditEventRecord>().FirstOrDefault(a => a.Changes?.Count > 0);
if (nullAudit is not null)
{
    var obj = JsonNode.Parse(SchemaJson.WriteRecord(nullAudit))!;
    obj["changes"]![0]!["newValue"] = null;
    var reread = SchemaJson.WriteRecord(SchemaJson.ReadRecord(obj.ToJsonString()));
    using var json = JsonDocument.Parse(reread);
    if (!json.RootElement.GetProperty("changes")[0].TryGetProperty("newValue", out var v) || v.ValueKind != JsonValueKind.Null)
        throw new Exception("Explicit audit null lost");
}
using var schema = SchemaJson.OpenSchema("record");
using var schemaJson = JsonDocument.Parse(schema);
if (!schemaJson.RootElement.GetProperty("$id").GetString()!.EndsWith(SchemaJson.CurrentVersion)) throw new Exception("Schema mismatch");
File.WriteAllText(args[1],roundtrip);
Console.WriteLine($"OK: {bundle.Records.Count} records round-tripped");
