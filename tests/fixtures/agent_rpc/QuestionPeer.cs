// SPDX-License-Identifier: Apache-2.0
using System.Text.Json.Nodes;

// A deterministic Codex app-server peer for the desktop question workflow.
static class QuestionPeer
{
    public static async Task RunAsync(string[] arguments)
    {
        const string thread = "question-fixture";
        const string login = "poima-browser-login";
        var handoff = Environment.GetEnvironmentVariable(CodexInterviewContract.ModeVariable);
        var nativeArguments = arguments.SingleOrDefault(value => value.StartsWith("mcp_servers.poima.args=", StringComparison.Ordinal));
        var interview = handoff is not null && nativeArguments?.Contains("--review-revision", StringComparison.Ordinal) == true;
        if (interview && (!nativeArguments!.EndsWith("\"--review-revision\",\"7\"]", StringComparison.Ordinal) ||
            !arguments.Contains("features.default_mode_request_user_input=true") || arguments.Any(value => value.Contains("approval_mode="))))
            throw new InvalidDataException("Interview lost pinned, question-enabled read-only authoring scope.");
        var authentication = Environment.GetEnvironmentVariable("POIMA_TEST_CODEX_SIGN_IN");
        var signedIn = authentication is null;
        var loginPending = false;
        var turn = "";
        while (await Console.In.ReadLineAsync() is { } line)
        {
            var call = JsonNode.Parse(line)!;
            var id = call["id"]?.DeepClone();
            var method = call["method"]?.GetValue<string>();
            if (method is null)
            {
                if (handoff is not null && !interview && id?.GetValue<string>() == "build-approval")
                {
                    if (call["result"]?["action"]?.GetValue<string>() != "accept")
                        throw new InvalidDataException("Authoring did not receive the creator's tool approval.");
                    await Finish("completed");
                    continue;
                }
                if (id?.ToJsonString() == "701" && call["error"] is not null)
                {
                    await Send(Question(702, thread));
                    continue;
                }
                if (id?.ToJsonString() != "702" ||
                    call["result"]?["answers"]?["task"]?["answers"]?[0]?.GetValue<string>() != "Repair a valve" ||
                    call["result"]?["answers"]?["tone"]?["answers"]?[0]?.GetValue<string>() != "After the rain, 水")
                    throw new InvalidDataException("The question reply did not preserve the request ID and exact answers.");
                await Send(new JsonObject { ["method"] = "serverRequest/resolved",
                    ["params"] = new JsonObject { ["threadId"] = thread, ["requestId"] = 702 } });
                await Send(new JsonObject { ["method"] = "item/agentMessage/delta",
                    ["params"] = new JsonObject { ["threadId"] = thread, ["delta"] = "QUESTIONS_ACCEPTED" } });
                await Finish("completed");
                continue;
            }

            JsonObject Response(JsonNode? result) => new() { ["id"] = id, ["result"] = result };
            switch (method)
            {
                case "initialize":
                    if (call["params"]?["capabilities"]?["experimentalApi"]?.GetValue<bool>() != true)
                        throw new InvalidDataException("Desktop did not enable supported experimental requests.");
                    await Send(Response(new JsonObject()));
                    break;
                case "initialized": break;
                case "account/read":
                    await Send(Response(new JsonObject { ["requiresOpenaiAuth"] = true,
                        ["account"] = signedIn ? new JsonObject { ["type"] = "chatgpt" } : null }));
                    break;
                case "account/login/start":
                    if (signedIn || loginPending || call["params"]?["type"]?.GetValue<string>() != "chatgpt")
                        throw new InvalidDataException("Unexpected browser login start.");
                    loginPending = true;
                    await Send(LoginCompleted("another-login", true));
                    await Send(Response(new JsonObject { ["type"] = "chatgpt", ["loginId"] = login,
                        ["authUrl"] = authentication == "invalid-url" ? "https://auth.openai.com.example.org/" : "https://auth.openai.com/oauth/authorize" }));
                    if (authentication == "success")
                    {
                        var signal = Environment.GetEnvironmentVariable("POIMA_TEST_CODEX_AUTH_SIGNAL")!;
                        using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(30));
                        while (!File.Exists(signal)) await Task.Delay(50, deadline.Token);
                        signedIn = true;
                        loginPending = false;
                        await Send(LoginCompleted(login, true));
                    }
                    break;
                case "account/login/cancel":
                    if (!loginPending || call["params"]?["loginId"]?.GetValue<string>() != login)
                        throw new InvalidDataException("The fixture did not receive its pending login ID.");
                    loginPending = false;
                    await Send(Response(new JsonObject { ["status"] = "canceled" }));
                    await Send(LoginCompleted(login, false));
                    if (Environment.GetEnvironmentVariable("POIMA_TEST_CODEX_AUTH_SIGNAL") is { } record)
                        await File.WriteAllTextAsync(record, login);
                    break;
                case "model/list":
                    if (!signedIn) throw new InvalidDataException("Opened the model catalog before sign-in.");
                    await Send(Response(new JsonObject { ["data"] = new JsonArray(
                        new JsonObject { ["model"] = "question-fixture", ["isDefault"] = true }) }));
                    break;
                case "thread/resume" when handoff is not null && !interview:
                    if (call["params"]?["threadId"]?.GetValue<string>() != thread ||
                        call["params"]?["sandbox"]?.GetValue<string>() != "read-only")
                        throw new InvalidDataException("Approved authoring must resume the same safely scoped thread.");
                    await Send(Response(ScopedThread()));
                    break;
                case "mcpServerStatus/list" when interview:
                    await Send(Response(new JsonObject
                    {
                        ["data"] = new JsonArray(new JsonObject
                        {
                            ["name"] = "poima",
                            ["tools"] = new JsonObject
                            {
                                ["poima_discover"] = new JsonObject(), ["poima_reference"] = new JsonObject(),
                                [handoff == "invalid" ? "poima_call" : "poima_inspect"] = new JsonObject()
                            }
                        })
                    }));
                    break;
                case "thread/start":
                    if (interview && (call["params"]?["ephemeral"]?.GetValue<bool>() != false ||
                        call["params"]?["approvalPolicy"]?.GetValue<string>() != "on-request" ||
                        call["params"]?["dynamicTools"] is not null))
                        throw new InvalidDataException("Interview thread cannot be continued or restrict its tools.");
                    var result = new JsonObject { ["thread"] = new JsonObject { ["id"] = thread } };
                    if (call["params"]?["sandbox"]?.GetValue<string>() == "read-only")
                    {
                        if (call["params"]?["environments"] is not JsonArray { Count: 0 })
                            throw new InvalidDataException("The question thread retained a local executor.");
                        result["thread"]!["environments"] = new JsonArray();
                        result["cwd"] = Directory.GetCurrentDirectory();
                        result["approvalPolicy"] = "on-request";
                        result["sandbox"] = new JsonObject { ["type"] = "readOnly", ["networkAccess"] = false };
                    }
                    await Send(Response(result));
                    break;
                case "turn/start":
                    turn = Guid.NewGuid().ToString("N");
                    await Send(Response(new JsonObject { ["turn"] = new JsonObject { ["id"] = turn } }));
                    await Send(new JsonObject { ["method"] = "turn/started",
                        ["params"] = new JsonObject { ["threadId"] = thread, ["turn"] = new JsonObject { ["id"] = turn } } });
                    if (handoff is not null && !interview)
                    {
                        var input = call["params"]?["input"]?[0]?["text"]?.GetValue<string>();
                        if (input?.Contains("The creator approved this brief (SHA-256 ", StringComparison.Ordinal) != true ||
                            !input.Contains("Deliver one prop to the holder.", StringComparison.Ordinal))
                            throw new InvalidDataException("Authoring turn omitted the approved brief.");
                        var form = CodexPoimaApprovalContract.ReferenceRequest(thread, turn);
                        form["_meta"]!["tool_name"] = "poima_source";
                        form["_meta"]!["tool_params"] = new JsonObject
                            { ["method"] = "project.source.write", ["params"] = new JsonObject { ["path"] = "gameplay-src/Game.cs" } };
                        await Send(new JsonObject { ["id"] = "build-approval", ["method"] = "mcpServer/elicitation/request", ["params"] = form });
                    }
                    else await Send(Question(701, "other-thread"));
                    break;
                case "turn/interrupt":
                    await Send(Response(new JsonObject()));
                    await Finish("interrupted");
                    break;
                default: throw new InvalidDataException("Unexpected question fixture method.");
            }
        }

        JsonObject ScopedThread() => new()
        {
            ["thread"] = new JsonObject { ["id"] = thread, ["environments"] = new JsonArray() },
            ["cwd"] = Directory.GetCurrentDirectory(),
            ["approvalPolicy"] = "on-request",
            ["sandbox"] = new JsonObject { ["type"] = "readOnly", ["networkAccess"] = false }
        };

        static JsonObject LoginCompleted(string id, bool success) => new()
        {
            ["method"] = "account/login/completed",
            ["params"] = new JsonObject { ["loginId"] = id, ["success"] = success }
        };

        JsonObject Question(int id, string target) => new()
        {
            ["id"] = id, ["method"] = "item/tool/requestUserInput",
            ["params"] = new JsonObject
            {
                ["threadId"] = target, ["turnId"] = turn, ["itemId"] = "test-input", ["isBlocking"] = true,
                ["questions"] = JsonNode.Parse("""
                    [{"id":"task","header":"Activity","question":"What should the player do?","options":[
                        {"label":"Repair a valve","description":"Restore the flow of water."},
                        {"label":"Plant a seed","description":"Grow a plant."}
                    ]},{"id":"tone","header":"Mood","question":"How should this feel?","isOther":true,"options":[
                        {"label":"Calm","description":"A quiet room after the rain."},
                        {"label":"Tense","description":"A storm is coming."}
                    ]}]
                    """)
            }
        };

        Task Finish(string status) => Send(new JsonObject { ["method"] = "turn/completed",
            ["params"] = new JsonObject { ["threadId"] = thread,
                ["turn"] = new JsonObject { ["id"] = turn, ["status"] = status } } });
    }

    private static async Task Send(JsonObject message)
    {
        await Console.Out.WriteLineAsync(message.ToJsonString());
        await Console.Out.FlushAsync();
    }
}
