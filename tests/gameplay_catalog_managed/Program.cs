// SPDX-License-Identifier: Apache-2.0
using System.Reflection;
using System.Text.Json;
using System.Text.Json.Nodes;
using Poima;

using var catalog = JsonDocument.Parse(File.ReadAllText(args[0]));
var root = catalog.RootElement;
var assembly = typeof(EntityId).Assembly;
var requirements = assembly.GetType("Poima.GameplayRequirements", throwOnError: true);
var flags = assembly.GetType("Poima.GameplayRequiredFeatures", throwOnError: true);
const BindingFlags methods = BindingFlags.Static | BindingFlags.NonPublic;
var generate = requirements.GetMethod("Json", methods, [flags]);
var declare = requirements.GetMethod("DeclaredFeatures", methods);
var validate = requirements.GetMethod("ValidateHost", methods);

var cases = root.GetProperty("cases");
ulong all = 0;
foreach (object flag in Enum.GetValues(flags))
    all |= Convert.ToUInt64(flag);
using var full = JsonDocument.Parse((string)generate.Invoke(null, [Enum.ToObject(flags, all)]));
Check(Names(full.RootElement).SequenceEqual(cases.EnumerateObject().Select(c => c.Name).Order()),
    "Managed generated feature names differ from native service names.");

foreach (var entry in cases.EnumerateObject())
{
    var required = entry.Value.GetProperty("required");
    var mask = declare.Invoke(null, [required.GetRawText()]);
    using var generated = JsonDocument.Parse((string)generate.Invoke(null, [mask]));
    foreach (var field in required.EnumerateObject())
    {
        bool equal = field.Name == "features" ? Names(generated.RootElement).SequenceEqual(Names(required)) :
            JsonElement.DeepEquals(field.Value, generated.RootElement.GetProperty(field.Name));
        Check(equal, $"{entry.Name} generated declaration differs for {field.Name}.");
    }

    var host = JsonNode.Parse(root.GetProperty("host").GetRawText()).AsObject();
    validate.Invoke(null, [JsonSerializer.SerializeToElement(new { host_contract = host }), mask]);
    validate.Invoke(null, [JsonSerializer.SerializeToElement(new { host_contract = required }), mask]);

    // A larger allocation alone still cannot grant a missing named feature.
    host = JsonNode.Parse(required.GetRawText()).AsObject();
    var offered = host["features"].AsArray();
    offered.RemoveAt(offered.ToList().FindIndex(n => n.GetValue<string>() == entry.Name));
    Reject(validate, [JsonSerializer.SerializeToElement(new { host_contract = host }), mask], entry.Name);
    host = JsonNode.Parse(required.GetRawText()).AsObject();
    int width = required.GetProperty("services_bytes").GetInt32();
    host["services_bytes"] = width - 1;
    Reject(validate, [JsonSerializer.SerializeToElement(new { host_contract = host }), mask], entry.Name);
    Reject(declare, [host.ToJsonString()], entry.Name);
    host["services_bytes"] = width + 1;
    Reject(declare, [host.ToJsonString()], entry.Name);
    foreach (var incomplete in entry.Value.GetProperty("missing").EnumerateArray())
        Reject(declare, [incomplete.GetRawText()], entry.Name);

    var legacy = JsonSerializer.SerializeToElement(new { });
    if (Names(required).Length == 1)
        validate.Invoke(null, [legacy, mask]);
    else
        Reject(validate, [legacy, mask], entry.Name);
}
Console.WriteLine($"Checked managed declaration and host parity for {cases.EnumerateObject().Count()} service contracts.");

static string[] Names(JsonElement contract) => contract.GetProperty("features").EnumerateArray()
    .Select(n => n.GetString()).Order().ToArray();

static void Check(bool condition, string message)
{
    if (!condition) throw new InvalidOperationException(message);
}

static void Reject(MethodInfo method, object[] arguments, string feature)
{
    try { method.Invoke(null, arguments); }
    catch (TargetInvocationException error) when (error.InnerException is ArgumentException ||
        (method.Name == "ValidateHost" && error.InnerException is InvalidOperationException)) { return; }
    throw new InvalidOperationException($"{method.Name} accepted an invalid {feature} contract.");
}
