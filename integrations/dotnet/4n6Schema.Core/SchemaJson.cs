using System.Text.Json;
using System.Text.Json.Serialization;
using System.Text.RegularExpressions;

namespace FourN6Schema.Core;

/// <summary>Transport helpers. Full schema and semantic validation must precede deserialization.</summary>
public static class SchemaJson
{
    public const string CurrentVersion = "0.4.0";
    private static readonly HashSet<string> Supported = new(StringComparer.Ordinal) { "0.1.0", "0.2.0", "0.3.0", CurrentVersion };
    private static readonly JsonSerializerOptions Options = CreateOptions();

    private static JsonSerializerOptions CreateOptions()
    {
        var options = new JsonSerializerOptions
        {
            PropertyNameCaseInsensitive = false,
            DefaultIgnoreCondition = JsonIgnoreCondition.WhenWritingNull,
            UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
            WriteIndented = true
        };
        options.Converters.Add(new RecordConverter());
        return options;
    }

    public static Guid NewId() => Guid.NewGuid();
    public static string UtcNow() => DateTimeOffset.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss.fffffff'Z'", System.Globalization.CultureInfo.InvariantCulture);
    public static bool IsSupportedVersion(string? version) => version is not null && Supported.Contains(version);
    public static Record ReadRecord(string json) => Read<Record>(json);
    public static ExchangeBundle ReadBundle(string json) => Read<ExchangeBundle>(json);
    public static PackageManifest ReadManifest(string json) => Read<PackageManifest>(json);
    public static string WriteRecord(Record record) => JsonSerializer.Serialize(record, Options);
    public static string WriteBundle(ExchangeBundle bundle) => JsonSerializer.Serialize(bundle, Options);
    public static string WriteManifest(PackageManifest manifest) => JsonSerializer.Serialize(manifest, Options);
    public static Stream OpenSchema(string kind) => kind switch
    {
        "record" or "bundle" or "package" => typeof(SchemaJson).Assembly.GetManifestResourceStream($"4n6-{kind}.schema.json")
            ?? throw new InvalidOperationException("Embedded schema missing"),
        _ => throw new ArgumentOutOfRangeException(nameof(kind))
    };

    private static T Read<T>(string json) where T : class
    {
        using var doc = JsonDocument.Parse(json);
        RejectDuplicateKeys(doc.RootElement);
        return doc.RootElement.Deserialize<T>(Options) ?? throw new JsonException("Null document");
    }

    private static void RejectDuplicateKeys(JsonElement element)
    {
        if (element.ValueKind == JsonValueKind.Object)
        {
            var keys = new HashSet<string>(StringComparer.Ordinal);
            foreach (var property in element.EnumerateObject())
            {
                if (!keys.Add(property.Name)) throw new JsonException($"Duplicate JSON property: {property.Name}");
                RejectDuplicateKeys(property.Value);
            }
        }
        else if (element.ValueKind == JsonValueKind.Array)
            foreach (var child in element.EnumerateArray()) RejectDuplicateKeys(child);
    }

    /// <summary>Basic envelope checks only; not Draft 2020-12 or full reference validation.</summary>
    public static IReadOnlyList<string> CheckEnvelope(Record record)
    {
        var errors = new List<string>();
        if (!IsSupportedVersion(record.SchemaVersion)) errors.Add("Unsupported schemaVersion");
        if (record is CaseRecord && record.Id != record.CaseId) errors.Add("case.id must equal case.caseId");
        if (record.CreatedAt is null || !Regex.IsMatch(record.CreatedAt, @"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$") ||
            !DateTimeOffset.TryParse(record.CreatedAt, System.Globalization.CultureInfo.InvariantCulture, System.Globalization.DateTimeStyles.None, out _))
            errors.Add("createdAt must be a UTC RFC 3339 timestamp ending in Z");
        return errors;
    }

    private sealed class RecordConverter : JsonConverter<Record>
    {
        public override Record Read(ref Utf8JsonReader reader, Type typeToConvert, JsonSerializerOptions options)
        {
            using var doc = JsonDocument.ParseValue(ref reader);
            if (!doc.RootElement.TryGetProperty("recordType", out var discriminator) || discriminator.ValueKind != JsonValueKind.String ||
                !RecordTypes.ByName.TryGetValue(discriminator.GetString()!, out var concrete))
                throw new JsonException("Unknown or missing recordType");
            return (Record)(doc.RootElement.Deserialize(concrete, options) ?? throw new JsonException("Null record"));
        }
        public override void Write(Utf8JsonWriter writer, Record value, JsonSerializerOptions options) =>
            JsonSerializer.Serialize(writer, value, value.GetType(), options);
    }
}
