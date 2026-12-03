// SPDX-License-Identifier: Apache-2.0
using System.Text;
using System.Text.Json.Nodes;

namespace Poima.AgentHost;

public sealed record ManagedPreviewStep(int Ticks, double MoveX, double MoveY, bool Use);
public sealed record ManagedPreviewRequest(string Action, string? ExpectedSourceSha256, string? Source,
    string? ExpectedAssemblySha256 = null, IReadOnlyList<ManagedPreviewStep>? Steps = null);

public static class ManagedPreviewTool
{
    public const string Name = "poima_managed_preview";
    public const int MaximumSourceBytes = 128 * 1024;
    private const int MaximumSteps = 16;
    private const int MaximumTicks = 120;

    public static JsonObject Definition() => new()
    {
        ["name"] = Name, ["type"] = "function",
        ["description"] = "Read or replace gameplay-src/Game.cs in the current project and compile a C# development preview. " +
            "Read first, then pass its source_sha256 as expected_source_sha256 to write or build. " +
            "To run the prepared build, pass its assembly_sha256 to playtest with up to 16 semantic steps " +
            "and 120 ticks total. This runs a separate headless simulation and reports observed gameplay values. " +
            "The creator can use Play C# preview to see and control the game, then Export C# development build to share the exact preview.",
        ["inputSchema"] = JsonNode.Parse("""
            {"type":"object","additionalProperties":false,"required":["action"],"properties":{
                "action":{"type":"string","enum":["read","write","build","playtest"]},
                "expected_source_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},
                "text":{"type":"string","maxLength":131072},
                "expected_assembly_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},
                "steps":{"type":"array","minItems":1,"maxItems":16,"items":{"type":"object",
                    "additionalProperties":false,"required":["ticks"],"properties":{
                        "ticks":{"type":"integer","minimum":1,"maximum":120},
                        "move":{"type":"array","minItems":2,"maxItems":2,"items":{"type":"number","minimum":-1,"maximum":1}},
                        "use":{"type":"boolean"}
                    }
                }}
            }}
            """)
    };

    public static ManagedPreviewRequest Read(JsonNode? arguments)
    {
        if (arguments is not JsonObject input)
            throw new ArgumentException("Choose read, write, build, or playtest for the current C# preview.");
        var action = CodexWorkerTool.Text(input["action"]);
        if (action == "read" && input.Count == 1) return new(action, null, null);
        if (action == "playtest") return ReadPlaytest(input);
        var digest = CodexWorkerTool.Text(input["expected_source_sha256"]);
        if (action is not ("write" or "build") || !IsDigest(digest))
            throw new ArgumentException("Write and build require the source SHA-256 returned by a read.");
        if (action == "build" && input.Count == 2) return new(action, digest, null);
        if (action == "write" && input.Count == 3 && CodexWorkerTool.Text(input["text"]) is { } source &&
            Encoding.UTF8.GetByteCount(source) <= MaximumSourceBytes && !source.Contains('\0'))
            return new(action, digest, source);
        throw new ArgumentException("Write accepts replacement text within 128 KiB. Build accepts only the source SHA-256.");
    }

    private static bool IsDigest(string? hash) => hash is { Length: 64 } &&
        hash.All(c => c is >= '0' and <= '9' or >= 'a' and <= 'f');

    private static ManagedPreviewRequest ReadPlaytest(JsonObject input)
    {
        var assembly = CodexWorkerTool.Text(input["expected_assembly_sha256"]);
        if (input.Count != 3 || !IsDigest(assembly) || input["steps"] is not JsonArray steps ||
            steps.Count is < 1 or > MaximumSteps)
            throw new ArgumentException("Playtest requires the prepared assembly SHA-256 and one to sixteen input steps.");
        var result = new List<ManagedPreviewStep>(steps.Count);
        var totalTicks = 0;
        foreach (var step in steps)
        {
            if (step is not JsonObject fields || fields.Any(item => item.Key is not ("ticks" or "move" or "use")) ||
                fields["ticks"] is not JsonValue ticks || !ticks.TryGetValue<int>(out var count) ||
                count is < 1 or > MaximumTicks)
                throw new ArgumentException("Each playtest step needs one to 120 ticks and optional move and use inputs.");
            totalTicks += count;
            if (totalTicks > MaximumTicks) throw new ArgumentException("A playtest may step at most 120 ticks total.");
            var x = 0.0;
            var y = 0.0;
            if (fields.ContainsKey("move") && (fields["move"] is not JsonArray { Count: 2 } move ||
                !ReadAxis(move[0], out x) || !ReadAxis(move[1], out y)))
                throw new ArgumentException("Move needs two numbers between -1 and 1.");
            var use = false;
            if (fields.ContainsKey("use") && (fields["use"] is not JsonValue button || !button.TryGetValue(out use)))
                throw new ArgumentException("Use must be true or false.");
            result.Add(new(count, x, y, use));
        }
        return new("playtest", null, null, assembly, result.AsReadOnly());
    }

    private static bool ReadAxis(JsonNode? node, out double axis)
    {
        axis = 0;
        return node is JsonValue value && value.TryGetValue(out axis) && double.IsFinite(axis) && axis is >= -1 and <= 1;
    }
}
