// SPDX-License-Identifier: Apache-2.0
using System.Globalization;
using System.Text.Json.Nodes;
using System.Threading.Channels;

namespace Poima.AgentHost;

/// <summary>A local ACP v1 session with Poima's shared MCP endpoint.</summary>
public sealed class AcpSession : IAgentSession
{
    private const string ClaudeInterviewAdapterVersion = "0.106.0";
    private readonly AgentRpcProcess rpc;
    private readonly string directory, poimaExecutable, endpoint;
    private readonly long? interviewRevision;
    private readonly HashSet<string> authMethods = new(StringComparer.Ordinal);
    private int prompting;
    public string? ConversationId { get; private set; }
    public bool SupportsImages { get; private set; }
    public bool IsInterview => interviewRevision is not null;
    public ChannelReader<JsonObject> Events => rpc.Events;
    public void AcknowledgeEvent() => rpc.AcknowledgeEvent();

    private AcpSession(AgentRpcProcess rpc, string directory, string poimaExecutable, string endpoint, long? interviewRevision)
    {
        this.rpc = rpc;
        this.directory = directory;
        this.poimaExecutable = poimaExecutable;
        this.endpoint = endpoint;
        this.interviewRevision = interviewRevision;
    }

    public static Task<AcpSession> ConnectAsync(string executable, string poimaExecutable, string endpoint,
        string workingDirectory, CancellationToken cancellation = default) =>
        ConnectAsync(executable, ["acp"], poimaExecutable, endpoint, workingDirectory, cancellation);

    public static Task<AcpSession> ConnectAsync(string executable, IReadOnlyList<string> arguments,
        string poimaExecutable, string endpoint, string workingDirectory, CancellationToken cancellation = default) =>
        ConnectCoreAsync(executable, arguments, poimaExecutable, endpoint, workingDirectory, null, cancellation);

    public static Task<AcpSession> ConnectClaudeInterviewAsync(string executable, string poimaExecutable, string endpoint,
        string workingDirectory, long revision, CancellationToken cancellation = default)
    {
        if (revision is < 0 or > 9007199254740991L) throw new ArgumentOutOfRangeException(nameof(revision));
        return ConnectCoreAsync(executable, [], poimaExecutable, endpoint, workingDirectory, revision, cancellation);
    }

    private static async Task<AcpSession> ConnectCoreAsync(string executable, IReadOnlyList<string> arguments,
        string poimaExecutable, string endpoint, string workingDirectory, long? interviewRevision,
        CancellationToken cancellation)
    {
        if (endpoint.Length is < 1 or > 64 || endpoint.Any(c => !char.IsAsciiLetterOrDigit(c) && c != '-' && c != '_'))
            throw new ArgumentException("Invalid Poima endpoint.", nameof(endpoint));
        if (!Path.IsPathFullyQualified(poimaExecutable) || !File.Exists(poimaExecutable))
            throw new ArgumentException("An existing absolute Poima executable path is required.", nameof(poimaExecutable));
        var directory = Path.GetFullPath(workingDirectory);
        var rpc = new AgentRpcProcess(executable, arguments, directory, requireJsonRpcVersion: true);
        var session = new AcpSession(rpc, directory, poimaExecutable, endpoint, interviewRevision);
        try
        {
            var reply = await rpc.RequestAsync("initialize", new JsonObject
            {
                ["protocolVersion"] = 1, ["clientCapabilities"] = new JsonObject()
            }, cancellation);
            if (reply?["protocolVersion"]?.GetValue<int>() != 1)
                throw new IOException("The agent must support ACP version 1.");
            if (interviewRevision is not null && (reply?["agentInfo"]?["name"]?.GetValue<string>() != "@agentclientprotocol/claude-agent-acp" ||
                reply?["agentInfo"]?["version"]?.GetValue<string>() != ClaudeInterviewAdapterVersion))
                throw new InvalidOperationException("This Claude Code adapter cannot run the read-only interview. Install the supported adapter or build without an interview.");
            if (reply?["authMethods"] is JsonArray methods)
                foreach (var method in methods.OfType<JsonObject>())
                    if (method["id"] is JsonValue value && value.TryGetValue<string>(out var id) &&
                        (method["type"] is null || method["type"] is JsonValue type &&
                            type.TryGetValue<string>(out var kind) && kind == "agent") &&
                        id is { Length: > 0 and <= 128 } && session.authMethods.Count < 32)
                        session.authMethods.Add(id);
            session.SupportsImages = reply?["agentCapabilities"]?["promptCapabilities"]?["image"] is JsonValue image &&
                image.TryGetValue<bool>(out var supported) && supported;
            return session;
        }
        catch { await session.DisposeAsync(); throw; }
    }

    public bool OffersAuthentication(string methodId) => authMethods.Contains(methodId);

    public async Task AuthenticateAsync(string methodId, CancellationToken cancellation = default)
    {
        if (!OffersAuthentication(methodId))
            throw new InvalidOperationException("The agent did not offer this sign-in method.");
        var reply = await rpc.RequestAsync("authenticate", new JsonObject { ["methodId"] = methodId }, cancellation);
        if (reply is not JsonObject) throw new IOException("The agent did not confirm authentication.");
    }

    public async Task OpenAsync(CancellationToken cancellation = default)
    {
        if (ConversationId is not null) throw new InvalidOperationException("The ACP session is already open.");
        var mcpArgs = new JsonArray("mcp", "--endpoint", endpoint);
        var request = new JsonObject
        {
            ["cwd"] = directory,
            ["mcpServers"] = new JsonArray(new JsonObject
            {
                ["name"] = "poima", ["command"] = poimaExecutable,
                ["args"] = mcpArgs, ["env"] = new JsonArray()
            })
        };
        if (interviewRevision is { } revision)
        {
            mcpArgs.Add("--review-revision");
            mcpArgs.Add(revision.ToString(CultureInfo.InvariantCulture));
            // Claude ACP 0.106.0 forwards these SDK options. The native MCP
            // scope separately guards the only project tools we register.
            request["_meta"] = new JsonObject
            {
                ["claudeCode"] = new JsonObject
                {
                    ["options"] = new JsonObject
                    {
                        ["tools"] = new JsonArray(),
                        ["settingSources"] = new JsonArray(),
                        ["strictMcpConfig"] = true,
                        ["allowDangerouslySkipPermissions"] = false,
                        ["settings"] = new JsonObject { ["disableAllHooks"] = true },
                        ["allowedTools"] = new JsonArray("mcp__poima__poima_discover",
                            "mcp__poima__poima_reference", "mcp__poima__poima_inspect")
                    }
                }
            };
        }
        var reply = await rpc.RequestAsync("session/new", request, cancellation);
        var id = reply?["sessionId"]?.GetValue<string>();
        if (string.IsNullOrWhiteSpace(id)) throw new IOException("The agent returned no ACP session ID.");
        ConversationId = id;
    }

    public Task<string> PromptAsync(string text, CancellationToken cancellation = default) => PromptAsync(text, [], cancellation);

    public async Task<string> PromptAsync(string text, IReadOnlyList<AgentImage> images, CancellationToken cancellation)
    {
        ArgumentException.ThrowIfNullOrWhiteSpace(text);
        AgentImage.CheckCount(images);
        if (images.Count > 0 && !SupportsImages) throw new InvalidOperationException("This agent connection accepts text only.");
        var id = RequireSession();
        if (Interlocked.Exchange(ref prompting, 1) != 0)
            throw new InvalidOperationException("Wait for the current agent turn to finish.");
        try
        {
            var prompt = new JsonArray(new JsonObject { ["type"] = "text", ["text"] = text });
            foreach (var image in images) prompt.Add(image.AcpInput());
            var reply = await rpc.RequestAsync("session/prompt", new JsonObject
            {
                ["sessionId"] = id, ["prompt"] = prompt
            }, cancellation);
            await rpc.WaitForEventDeliveryAsync(cancellation);
            return reply?["stopReason"]?.GetValue<string>() ??
                throw new AgentExchangeException("The agent returned no prompt completion reason.", true);
        }
        finally { Volatile.Write(ref prompting, 0); }
    }

    public Task CancelAsync(CancellationToken cancellation = default) => rpc.NotifyAsync("session/cancel",
        new JsonObject { ["sessionId"] = RequireSession() }, cancellation);
    public Task ReplyAsync(JsonNode id, JsonNode? response, CancellationToken cancellation = default) =>
        rpc.ReplyAsync(id, response, cancellation);
    public Task RejectAsync(JsonNode id, string reason, CancellationToken cancellation = default) =>
        rpc.RejectAsync(id, reason, cancellation);
    private string RequireSession() => ConversationId ?? throw new InvalidOperationException("Open an ACP session first.");
    public ValueTask DisposeAsync() => rpc.DisposeAsync();
}
