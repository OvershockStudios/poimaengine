// SPDX-License-Identifier: Apache-2.0
using System.Text;
using System.Text.Json.Nodes;

namespace Poima.AgentHost;

public sealed record ManagedPreviewRequest(string Action, string? ExpectedSourceSha256, string? Source);

public static class ManagedPreviewTool
{
    public const string Name = "poima_managed_preview";
    public const int MaximumSourceBytes = 128 * 1024;

    public static JsonObject Definition() => new()
    {
        ["name"] = Name, ["type"] = "function",
        ["description"] = "Read or replace gameplay-src/Game.cs in the current project and compile a C# development preview. " +
            "Read first, then pass its source_sha256 as expected_source_sha256 to write or build. " +
            "A build prepares the C# preview. The creator uses Play C# preview for the native playtest.",
        ["inputSchema"] = JsonNode.Parse("""
            {"type":"object","additionalProperties":false,"required":["action"],"properties":{
                "action":{"type":"string","enum":["read","write","build"]},
                "expected_source_sha256":{"type":"string","pattern":"^[0-9a-f]{64}$"},
                "text":{"type":"string","maxLength":131072}
            }}
            """)
    };

    public static ManagedPreviewRequest Read(JsonNode? arguments)
    {
        if (arguments is not JsonObject input)
            throw new ArgumentException("Choose read, write, or build for the current C# preview.");
        var action = CodexWorkerTool.Text(input["action"]);
        if (action == "read" && input.Count == 1) return new(action, null, null);
        var digest = CodexWorkerTool.Text(input["expected_source_sha256"]);
        if (action is not ("write" or "build") || digest is not { Length: 64 } ||
            digest.Any(c => c is not (>= '0' and <= '9' or >= 'a' and <= 'f')))
            throw new ArgumentException("Write and build require the source SHA-256 returned by a read.");
        if (action == "build" && input.Count == 2) return new(action, digest, null);
        if (action == "write" && input.Count == 3 && CodexWorkerTool.Text(input["text"]) is { } source &&
            Encoding.UTF8.GetByteCount(source) <= MaximumSourceBytes && !source.Contains('\0'))
            return new(action, digest, source);
        throw new ArgumentException("Write accepts replacement text within 128 KiB. Build accepts only the source SHA-256.");
    }
}
