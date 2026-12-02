// SPDX-License-Identifier: Apache-2.0
using System.Text.Json.Nodes;
using Poima.AgentHost;
using Poima.Editor;

internal static class AcpInterviewContract
{
    public const string Mode = "POIMA_ACP_INTERVIEW_TEST";
    private const string AdapterName = "@agentclientprotocol/claude-agent-acp";

    public static async Task VerifyAsync(CancellationToken cancellation)
    {
        var executable = Environment.ProcessPath!;
        var directory = Directory.CreateTempSubdirectory("poima-acp-brief-");
        var prior = Environment.GetEnvironmentVariable(Mode);
        try
        {
            Environment.SetEnvironmentVariable(Mode, "incompatible");
            try
            {
                await using var incompatible = await ConnectInterview();
                throw new InvalidDataException("An unknown ACP adapter opened an interview.");
            }
            catch (InvalidOperationException error) when (error.Message.Contains("read-only interview", StringComparison.Ordinal)) { }

            var proposed = "";
            string? firstId;
            Environment.SetEnvironmentVariable(Mode, "interview");
            await using (var interview = await ConnectInterview())
            {
                await interview.OpenAsync(cancellation);
                Check(interview.IsInterview, "Interview permission policy was not attached to the session.");
                firstId = interview.ConversationId;
                var turn = interview.PromptAsync("Help me plan a one-prop game.", cancellation);
                var request = await interview.Events.ReadAsync(cancellation);
                Check(request["method"]?.GetValue<string>() == "session/request_permission",
                    "Expected the pending tool permission request.");
                await interview.ReplyAsync(request["id"]!, new JsonObject
                {
                    ["outcome"] = new JsonObject { ["outcome"] = "selected", ["optionId"] = "reject-write" }
                }, cancellation);
                interview.AcknowledgeEvent();
                var reply = await interview.Events.ReadAsync(cancellation);
                Check(reply["params"]?["sessionId"]?.GetValue<string>() == firstId, "Interview reply lost session identity.");
                proposed = reply["params"]!["update"]!["content"]!["text"]!.GetValue<string>();
                interview.AcknowledgeEvent();
                Check(await turn == "end_turn", "Interview did not reach a complete brief.");
            }

            var brief = new CreatorBriefStore(directory.FullName, Path.Combine(directory.FullName, "session", "provider.txt"),
                beginInterview: true);
            var approved = brief.Approve(proposed);
            Environment.SetEnvironmentVariable(Mode, "author");
            await using var author = await AcpSession.ConnectAsync(executable, [], executable,
                "acp-brief", directory.FullName, cancellation);
            await author.OpenAsync(cancellation);
            Check(!author.IsInterview && author.ConversationId is { } newId && newId != firstId,
                "Claude Code authoring must open a separate session.");
            Check(brief.AuthoringContext()?.Contains(approved, StringComparison.Ordinal) == true,
                "The authoring handoff omitted the approved brief.");
            Check(await author.PromptAsync("Build this brief.\n\n" + brief.AuthoringContext(), cancellation) == "end_turn",
                "The authoring session did not complete.");
        }
        finally
        {
            Environment.SetEnvironmentVariable(Mode, prior);
            directory.Delete(recursive: true);
        }
        Console.WriteLine("Claude ACP scoped interview and explicit new-session authoring handoff passed.");

        Task<AcpSession> ConnectInterview() => AcpSession.ConnectClaudeInterviewAsync(executable, executable,
            "acp-brief", directory.FullName, 7, cancellation);
    }

    public static async Task RunPeerAsync(string mode)
    {
        var request = await Read("initialize");
        var interview = mode == "interview";
        await Respond(request, new JsonObject
        {
            ["protocolVersion"] = 1,
            ["agentInfo"] = new JsonObject
            {
                ["name"] = mode == "incompatible" ? "unknown" : AdapterName, ["version"] = WindowsClaudeInstall.Version
            }
        });
        if (mode == "incompatible")
        {
            Check(await Console.In.ReadLineAsync() is null, "An incompatible adapter received session/new.");
            return;
        }

        request = await Read("session/new");
        var parameters = request["params"]!;
        var args = parameters["mcpServers"]?[0]?["args"];
        var options = parameters["_meta"]?["claudeCode"]?["options"];
        if (interview)
        {
            Check(JsonNode.DeepEquals(args, new JsonArray("mcp", "--endpoint", "acp-brief", "--review-revision", "7")),
                "The interview attached a mutable MCP server.");
            Check(options?["tools"] is JsonArray { Count: 0 } &&
                options["settingSources"] is JsonArray { Count: 0 } &&
                options["strictMcpConfig"]?.GetValue<bool>() == true &&
                options["settings"]?["disableAllHooks"]?.GetValue<bool>() == true &&
                options["allowDangerouslySkipPermissions"]?.GetValue<bool>() == false &&
                JsonNode.DeepEquals(options["allowedTools"], new JsonArray("mcp__poima__poima_discover",
                    "mcp__poima__poima_reference", "mcp__poima__poima_inspect")) &&
                options["mcpServers"] is null && parameters["mcpServers"] is JsonArray { Count: 1 },
                "The Claude SDK did not receive its restricted interview options.");
        }
        else Check(JsonNode.DeepEquals(args, new JsonArray("mcp", "--endpoint", "acp-brief")) && options is null,
            "The new authoring session did not regain normal project tools.");
        var id = "acp-brief-" + mode;
        await Respond(request, new JsonObject { ["sessionId"] = id });
        request = await Read("session/prompt");
        Check(request["params"]?["sessionId"]?.GetValue<string>() == id, "The prompt went to another session.");
        if (interview)
        {
            await Send(new JsonObject
            {
                ["id"] = "write",
                ["method"] = "session/request_permission",
                ["params"] = new JsonObject { ["sessionId"] = id }
            });
            var denied = JsonNode.Parse((await Console.In.ReadLineAsync())!)!;
            Check(denied["id"]?.GetValue<string>() == "write" &&
                denied["result"]?["outcome"]?["optionId"]?.GetValue<string>() == "reject-write",
                "The fixture allowed a write during the interview.");
            await Send(new JsonObject
            {
                ["method"] = "session/update",
                ["params"] = new JsonObject
                {
                    ["sessionId"] = id,
                    ["update"] = new JsonObject
                    {
                        ["sessionUpdate"] = "agent_message_chunk",
                        ["content"] = new JsonObject { ["type"] = "text", ["text"] = "Deliver one prop to the holder." }
                    }
                }
            });
        }
        else Check(request["params"]?["prompt"]?[0]?["text"]?.GetValue<string>() is { } text &&
            text.Contains("SHA-256", StringComparison.Ordinal) && text.Contains("Deliver one prop to the holder.", StringComparison.Ordinal),
            "The new authoring session did not receive the approved brief.");
        await Respond(request, new JsonObject { ["stopReason"] = "end_turn" });
        Check(await Console.In.ReadLineAsync() is null, "Unexpected request after turn completion.");
    }

    private static async Task<JsonObject> Read(string method)
    {
        var message = JsonNode.Parse((await Console.In.ReadLineAsync())!)!.AsObject();
        Check(message["method"]?.GetValue<string>() == method, "Unexpected ACP method.");
        return message;
    }

    private static Task Respond(JsonObject request, JsonObject result) =>
        Send(new JsonObject { ["id"] = request["id"]!.DeepClone(), ["result"] = result });

    private static async Task Send(JsonObject message)
    {
        message["jsonrpc"] = "2.0";
        await Console.Out.WriteLineAsync(message.ToJsonString());
        await Console.Out.FlushAsync();
    }

    private static void Check(bool condition, string message)
    {
        if (!condition) throw new InvalidDataException(message);
    }
}
