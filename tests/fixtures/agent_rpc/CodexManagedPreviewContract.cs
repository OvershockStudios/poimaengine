// SPDX-License-Identifier: Apache-2.0
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using Poima.AgentHost;

internal static class CodexManagedPreviewContract
{
    internal const string TraceVariable = "POIMA_TEST_CODEX_MANAGED_PREVIEW_TRACE";

    internal static async Task RunPeerAsync(string trace)
    {
        var thread = $"managed-preview-{Environment.ProcessId}";
        var log = Path.Combine(trace, $"{thread}.jsonl");
        var registered = false;
        var call = 0;
        const string model = "managed-preview-fixture";

        async Task<JsonObject?> ReceiveAsync()
        {
            if (await Console.In.ReadLineAsync() is not { } line) return null;
            var message = JsonNode.Parse(line)!.AsObject();
            Retain("creator", message, line);
            return message;
        }

        async Task SendAsync(JsonObject message)
        {
            var line = message.ToJsonString();
            Retain("peer", message, line);
            await Console.Out.WriteLineAsync(line);
            await Console.Out.FlushAsync();
        }

        void Retain(string direction, JsonObject message, string? wire = null) => File.AppendAllText(log,
            new JsonObject { ["direction"] = direction, ["message"] = message.DeepClone(), ["wire"] = wire }.ToJsonString() + "\n");

        var arguments = Environment.GetCommandLineArgs();
        Check(arguments.Contains("features.shell_tool=false", StringComparer.Ordinal) &&
            !arguments.Any(argument => argument.Contains(".approval_mode=", StringComparison.Ordinal)),
            "The preview fixture unexpectedly received shell access or preapproved MCP operations.");
        Retain("peer", new JsonObject
        {
            ["kind"] = "launch",
            ["arguments"] = new JsonArray(arguments.Select(argument => (JsonNode?)JsonValue.Create(argument)).ToArray())
        });

        while (await ReceiveAsync() is { } request)
        {
            if (request["id"] is not { } id) continue;
            var method = request["method"]?.GetValue<string>();
            var parameters = request["params"]!;
            JsonObject result = new();
            var turn = $"{thread}-{id}";
            switch (method)
            {
                case "initialize": break;
                case "account/read": result["requiresOpenaiAuth"] = false; break;
                case "model/list":
                    result["data"] = new JsonArray(new JsonObject { ["model"] = model, ["isDefault"] = true,
                        ["inputModalities"] = new JsonArray("text") });
                    break;
                case "thread/start":
                    Check(parameters["sandbox"]?.GetValue<string>() == "read-only" &&
                        parameters["environments"] is JsonArray { Count: 0 }, "Unexpected execution scope.");
                    var offered = (parameters["dynamicTools"] as JsonArray)?.OfType<JsonObject>()
                        .SingleOrDefault(tool => tool["name"]?.GetValue<string>() == ManagedPreviewTool.Name);
                    registered = offered is not null;
                    if (offered is not null)
                    {
                        var schema = offered["inputSchema"]!;
                        var properties = schema["properties"]!;
                        Check(schema["additionalProperties"]!.GetValue<bool>() == false &&
                            properties["action"]!["enum"]!.AsArray().Select(action => action!.GetValue<string>())
                                .SequenceEqual(["read", "write", "build", "playtest"]) &&
                            properties["steps"]!["minItems"]!.GetValue<int>() == 1 &&
                            properties["steps"]!["maxItems"]!.GetValue<int>() == 16 &&
                            properties["steps"]!["items"]!["properties"]!["ticks"]!["maximum"]!.GetValue<int>() == 120 &&
                            properties["text"]!["maxLength"]!.GetValue<int>() == 131072,
                            "The managed preview advertised unexpected actions or bounds.");
                    }
                    result = new()
                    {
                        ["cwd"] = Directory.GetCurrentDirectory(), ["approvalPolicy"] = parameters["approvalPolicy"]!.DeepClone(),
                        ["sandbox"] = new JsonObject { ["type"] = "readOnly", ["networkAccess"] = false },
                        ["thread"] = new JsonObject { ["id"] = thread, ["cwd"] = Directory.GetCurrentDirectory(),
                            ["environments"] = new JsonArray() }
                    };
                    break;
                case "thread/turns/list": result["data"] = new JsonArray(); break;
                case "turn/start": result["turn"] = new JsonObject { ["id"] = turn }; break;
                default: throw new InvalidDataException($"Unexpected app-server request {method}.");
            }
            await SendAsync(new() { ["id"] = id.DeepClone(), ["result"] = result });
            if (method != "turn/start") continue;

            Task Notify(string name, JsonObject data) => SendAsync(new() { ["method"] = name, ["params"] = data });
            await Notify("turn/started", new() { ["threadId"] = thread, ["turn"] = new JsonObject { ["id"] = turn } });
            var text = await RunTurnAsync(parameters["input"]![0]!["text"]!.GetValue<string>());
            await Notify("item/agentMessage/delta", new() { ["threadId"] = thread, ["turnId"] = turn, ["delta"] = text });
            await Notify("turn/completed", new() { ["threadId"] = thread,
                ["turn"] = new JsonObject { ["id"] = turn, ["status"] = "completed" } });

            async Task<JsonObject> InvokeAsync(JsonObject arguments, bool success = true)
            {
                var callId = $"managed-preview-action-{++call}";
                await SendAsync(new()
                {
                    ["id"] = callId, ["method"] = "item/tool/call",
                    ["params"] = new JsonObject { ["threadId"] = thread, ["turnId"] = turn, ["callId"] = callId,
                        ["tool"] = ManagedPreviewTool.Name, ["arguments"] = arguments }
                });
                var response = await ReceiveAsync();
                var outcome = response?["result"];
                Check(response?["id"]?.GetValue<string>() == callId && outcome?["success"]?.GetValue<bool>() == success,
                    $"Unexpected response for {arguments["action"]}: {response}");
                return JsonNode.Parse(outcome!["contentItems"]![0]!["text"]!.GetValue<string>())!.AsObject();
            }

            async Task<string> RunTurnAsync(string prompt)
            {
                if (!registered)
                {
                    var denied = await InvokeAsync(new()
                    {
                        ["action"] = "playtest", ["expected_assembly_sha256"] = new string('0', 64),
                        ["steps"] = new JsonArray(new JsonObject { ["ticks"] = 1 })
                    }, false);
                    Check(denied["error"]!.GetValue<string>().Contains("Enable C# preview", StringComparison.Ordinal),
                        "The ungranted action did not receive the permission error.");
                    return "SDK_PREVIEW_PERMISSION_OFF";
                }
                var read = await InvokeAsync(new() { ["action"] = "read" });
                var original = read["text"]!.GetValue<string>();
                var originalSha = read["source_sha256"]!.GetValue<string>();
                Check(read["path"]!.GetValue<string>() == "gameplay-src/Game.cs" && Digest(original) == originalSha,
                    "The source read did not bind exact starter bytes.");
                if (prompt.StartsWith("Build my external edit.", StringComparison.Ordinal))
                {
                    Check(original.Contains("Uses = 43", StringComparison.Ordinal), "The second build did not read the external edit.");
                    var built = await BuildAsync(originalSha, "build-b.json");
                    await PlaytestAsync(built["assembly_sha256"]!.GetValue<string>());
                    return "SDK_PREVIEW_BUILT_AND_PLAYTESTED_B";
                }
                Check(prompt.StartsWith("Edit the starter and build the preview.", StringComparison.Ordinal), "Unexpected test prompt.");
                var overrideOutput = await InvokeAsync(new()
                    { ["action"] = "build", ["expected_source_sha256"] = originalSha, ["output"] = "alternate" }, false);
                Check(overrideOutput["error"]!.GetValue<string>().Contains("accepts only", StringComparison.Ordinal),
                    "The tool accepted an arbitrary output override.");
                var edited = original.Replace("state = default;", "state = new State { Uses = 37 };", StringComparison.Ordinal);
                Check(edited != original, "Starter initialization changed.");
                var staleWrite = await InvokeAsync(new()
                    { ["action"] = "write", ["expected_source_sha256"] = new string('a', 64), ["text"] = edited }, false);
                Check(staleWrite["error"]!.GetValue<string>().Contains("changed", StringComparison.Ordinal),
                    "A stale write digest did not fail.");
                var written = await InvokeAsync(new()
                    { ["action"] = "write", ["expected_source_sha256"] = originalSha, ["text"] = edited });
                var editedSha = Digest(edited);
                Check(written["source_sha256"]!.GetValue<string>() == editedSha, "Write returned an incorrect digest.");
                var staleBuild = await InvokeAsync(new() { ["action"] = "build", ["expected_source_sha256"] = originalSha }, false);
                Check(staleBuild["error"]!.GetValue<string>().Contains("changed", StringComparison.Ordinal),
                    "A stale build digest did not fail.");
                await BuildAsync(editedSha, "build-a.json");
                return "SDK_PREVIEW_BUILT_A";
            }

            async Task<JsonObject> BuildAsync(string sha, string name)
            {
                var receipt = await InvokeAsync(new() { ["action"] = "build", ["expected_source_sha256"] = sha });
                Check(receipt["state"]?.GetValue<string>() == "built" &&
                    receipt["playtest"]?.GetValue<string>() == "not_run" && receipt["source_sha256"]?.GetValue<string>() == sha,
                    "The compiler receipt did not bind the requested source and untested assembly.");
                File.WriteAllText(Path.Combine(trace, name), receipt.ToJsonString() + "\n");
                return receipt;
            }

            async Task PlaytestAsync(string assembly)
            {
                Task<JsonObject> RequestAsync(string expected, JsonArray steps, bool success = true) => InvokeAsync(new()
                {
                    ["action"] = "playtest", ["expected_assembly_sha256"] = expected, ["steps"] = steps
                }, success);
                var mismatch = await RequestAsync(new string('0', 64), new(new JsonObject { ["ticks"] = 1 }), false);
                Check(mismatch["error"]!.GetValue<string>().Contains("no longer selected", StringComparison.Ordinal),
                    "The headless playtest accepted a different assembly hash.");
                var oversized = await RequestAsync(assembly,
                    new(new JsonObject { ["ticks"] = 120 }, new JsonObject { ["ticks"] = 1 }), false);
                Check(oversized["error"]!.GetValue<string>().Contains("120 ticks total", StringComparison.Ordinal),
                    "The headless playtest accepted more than 120 total ticks.");
                foreach (var moving in new[] { false, true })
                {
                    var steps = new JsonArray();
                    foreach (var ticks in new[] { 1, 14, 1 })
                    {
                        var step = new JsonObject { ["ticks"] = ticks };
                        if (moving)
                        {
                            step["move"] = new JsonArray(0, 1);
                            step["use"] = ticks == 1;
                        }
                        steps.Add(step);
                    }
                    var observation = await RequestAsync(assembly, steps);
                    var name = moving ? "headless-movement.json" : "headless-idle.json";
                    File.WriteAllText(Path.Combine(trace, name), observation.ToJsonString() + "\n");
                }
            }
        }
        Retain("peer", new() { ["kind"] = "exit" });
    }

    private static string Digest(string text) => Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(text)));
    private static void Check(bool valid, string detail)
    {
        if (!valid) throw new InvalidDataException(detail);
    }
}
