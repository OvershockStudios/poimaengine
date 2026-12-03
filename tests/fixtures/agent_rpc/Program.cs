// SPDX-License-Identifier: Apache-2.0
using System.Reflection;
using System.Text.Json.Nodes;
using Poima.AgentHost;
using Poima.Editor;

if (args.Length == 0 && Environment.GetEnvironmentVariable(AcpInterviewContract.Mode) is { } acpInterview)
{
    await AcpInterviewContract.RunPeerAsync(acpInterview);
    return;
}

if (args.Length > 0 && args[0] is "--codex" or "--codex-no-shell")
{ await CodexIntegration.RunAsync(args); return; }
if (args is ["--codex-login", var client, var engine, var directory])
{
    await CodexLoginContract.VerifyAsync(client, engine, directory, useFixture: false);
    return;
}
if (args.Length > 0 && args[0] == "app-server")
{
    var draftFixture = Environment.GetEnvironmentVariable(CodexDraftContract.ModeVariable) == "1";
    if (Environment.GetEnvironmentVariable(CodexManagedPreviewContract.TraceVariable) is { Length: > 0 } managedTrace)
        await CodexManagedPreviewContract.RunPeerAsync(managedTrace);
    else if (draftFixture && CodexDraftContract.IsDraftPeer(args)) await CodexDraftContract.RunPeerAsync(args);
    else if (draftFixture || Environment.GetEnvironmentVariable(CodexReviewContract.ModeVariable) == "1")
        await CodexReviewContract.RunPeerAsync(args);
    else await QuestionPeer.RunAsync(args);
    return;
}
if (args is ["acp"])
{
    await AcpContract.RunPeerAsync(requiresAuth: Environment.GetEnvironmentVariable("POIMA_ACP_SIGN_IN_FIXTURE") == "1");
    return;
}
if (args is ["acp", "text"]) { await AcpContract.RunPeerAsync(supportsImages: false); return; }
if (args is ["acp", "drop-image"]) { await AcpContract.RunPeerAsync(imageDelivery: "drop"); return; }
if (args is ["acp", "accept-image"]) { await AcpContract.RunPeerAsync(imageDelivery: "accept"); return; }
if (args is ["acp", "sign-in"]) { await AcpContract.RunPeerAsync(requiresAuth: true); return; }

if (args.Length > 0 && args[0] == "peer")
{
    while (await Console.In.ReadLineAsync() is { } line)
    {
        var call = JsonNode.Parse(line)!;
        var id = call["id"]?.DeepClone();
        var method = call["method"]?.GetValue<string>();
        JsonObject Response(JsonNode? value) => new() { ["id"] = id, ["result"] = value };
        switch (method)
        {
            case "echo": await Console.Out.WriteLineAsync(Response(call["params"]?.DeepClone()).ToJsonString()); break;
            case "error": await Console.Out.WriteLineAsync(new JsonObject { ["id"] = id, ["error"] = new JsonObject { ["code"] = -32000, ["message"] = "Denied" } }.ToJsonString()); break;
            case "approval":
                await Console.Out.WriteLineAsync("{\"id\":\"approval-1\",\"method\":\"approval\",\"params\":{}}");
                await Console.Out.FlushAsync();
                var answer = JsonNode.Parse((await Console.In.ReadLineAsync())!);
                await Console.Out.WriteLineAsync(Response(answer).ToJsonString()); break;
            case "first-play-guide":
                await Console.Out.WriteLineAsync(new JsonObject
                {
                    ["id"] = "first-play-guide-1", ["method"] = "mcpServer/elicitation/request",
                    ["params"] = CodexPoimaApprovalContract.ReferenceRequest("first-project", "first-brief")
                }.ToJsonString());
                await Console.Out.FlushAsync();
                var guideAnswer = JsonNode.Parse((await Console.In.ReadLineAsync())!);
                await Console.Out.WriteLineAsync(Response(guideAnswer).ToJsonString());
                break;
            case "slow":
                await Console.Out.WriteLineAsync("{\"method\":\"started\",\"params\":{}}");
                await Console.Out.FlushAsync();
                await Task.Delay(100);
                await Console.Out.WriteLineAsync(Response(JsonValue.Create("late")).ToJsonString()); break;
            case "exit": return;
            case "partial": await Console.Out.WriteAsync("{\"id\":"); await Console.Out.FlushAsync(); return;
            case "malformed": await Console.Out.WriteLineAsync("{\"id\":1,\"result\":null,\"error\":null}"); break;
            case "oversize": await Console.Out.WriteLineAsync(new string('x', AgentRpcProcess.MaximumFrameCharacters + 1)); break;
            case "diagnostics":
                await Console.Error.WriteAsync(new string('d', 20000));
                await Console.Error.FlushAsync();
                await Console.Out.WriteLineAsync(Response(JsonValue.Create(true)).ToJsonString()); break;
            case "stall":
                await Console.Out.WriteLineAsync(Response(JsonValue.Create(Environment.ProcessId)).ToJsonString());
                await Console.Out.FlushAsync();
                await Task.Delay(Timeout.Infinite); return;
            case "flood":
                for (var i = 0; i < 65; i++) await Console.Out.WriteLineAsync("{\"method\":\"event\",\"params\":{}}");
                await Console.Out.WriteLineAsync(Response(JsonValue.Create(true)).ToJsonString()); break;
            default: throw new InvalidOperationException("Unexpected test method.");
        }
        await Console.Out.FlushAsync();
    }
    return;
}

using var deadline = new CancellationTokenSource(TimeSpan.FromSeconds(30));
CodexPoimaApprovalContract.Verify();
var token = deadline.Token;
var assembly = Assembly.GetExecutingAssembly().Location;
AgentRpcProcess Start() => new(Environment.ProcessPath!,
    Path.GetFileNameWithoutExtension(Environment.ProcessPath) == "dotnet" ? [assembly, "peer"] : ["peer"],
    Directory.GetCurrentDirectory());
void Check(bool condition, string message) { if (!condition) throw new Exception(message); }
await using (var peer = Start())
{
    var calls = Enumerable.Range(0, 32).Select(async i =>
    {
        var answer = await peer.RequestAsync("echo", new JsonObject { ["value"] = i, ["text"] = "Unicode: 水; shell: $(echo nope)" }, token);
        Check(answer?["value"]?.GetValue<int>() == i, "Concurrent request correlation");
        Check(answer?["text"]?.GetValue<string>() == "Unicode: 水; shell: $(echo nope)", "Unicode/literal preservation");
    });
    await Task.WhenAll(calls);
    try { await peer.RequestAsync("error", cancellation: token); throw new Exception("Error accepted"); }
    catch (AgentRpcException e) { Check(e.Message == "Denied", "RPC error preserved"); }
    var approval = peer.RequestAsync("approval", cancellation: token);
    var request = await peer.Events.ReadAsync(token);
    await peer.ReplyAsync(request["id"]!, new JsonObject { ["decision"] = "decline" }, token);
    var reply = await approval;
    Check(reply?["id"]?.GetValue<string>() == "approval-1" && reply["result"]?["decision"]?.GetValue<string>() == "decline", "Exact server request ID and decision");
    var firstPlay = peer.RequestAsync("first-play-guide", cancellation: token);
    request = await peer.Events.ReadAsync(token);
    Check(request["method"]?.GetValue<string>() == "mcpServer/elicitation/request", "Expected a provider approval form");
    var guideApproval = CodexPoimaApproval.Read(request["params"]?.AsObject(), "first-project", "first-brief");
    var guideReply = guideApproval is null ? CodexPoimaApproval.Cancel() : CodexPoimaApproval.Accept();
    await peer.ReplyAsync(request["id"]!, guideReply, token);
    reply = await firstPlay;
    Check(guideApproval?.Title == "Codex wants to read Poima’s built-in guide" &&
        guideApproval.Details.Contains("Check the playable build", StringComparison.Ordinal),
        "Creator must offer review of the requested first-play guide");
    Check(reply?["id"]?.GetValue<string>() == "first-play-guide-1" &&
        reply["result"]?["action"]?.GetValue<string>() == "accept" &&
        reply["result"]?["content"] is JsonObject { Count: 0 }, "Provider must receive approval for the exact request");
    using var canceled = new CancellationTokenSource();
    var slow = peer.RequestAsync("slow", cancellation: canceled.Token);
    Check((await peer.Events.ReadAsync(token))["method"]?.GetValue<string>() == "started", "Peer received request");
    canceled.Cancel();
    try { await slow; throw new Exception("Cancellation ignored"); }
    catch (AgentExchangeException e) { Check(e.OutcomeUnknown, "Sent cancellation must remain uncertain"); }
    Check((await peer.RequestAsync("echo", new JsonObject { ["value"] = 99 }, token))?["value"]?.GetValue<int>() == 99, "Late response isolation");
    try { await peer.RequestAsync("echo", cancellation: canceled.Token); throw new Exception("Pre-canceled call accepted"); }
    catch (OperationCanceledException) { }
    await peer.RequestAsync("diagnostics", cancellation: token);
    Check(peer.DiagnosticTail.Length <= 8192, "Bounded diagnostic tail");
}
foreach (var failure in new[] { "exit", "partial", "malformed", "oversize", "flood" })
{
    await using var peer = Start();
    try { await peer.RequestAsync(failure, cancellation: token); throw new Exception($"Accepted {failure}"); }
    catch (AgentExchangeException e) { Check(e.OutcomeUnknown, $"Lost response remains uncertain: {failure}"); }
    try { await peer.RequestAsync("echo", cancellation: token); throw new Exception("Closed connection accepted call"); }
    catch (AgentExchangeException e) { Check(!e.OutcomeUnknown, "Closed connection does not resend"); }
}
foreach (var disposeDuringWrite in new[] { false, true })
{
    await using var peer = Start();
    var pid = (await peer.RequestAsync("stall", cancellation: token))!.GetValue<int>();
    using var writeCancellation = CancellationTokenSource.CreateLinkedTokenSource(token);
    var blocked = peer.RequestAsync("echo", new JsonObject { ["text"] = new string('x', 4 * 1024 * 1024) }, writeCancellation.Token);
    // The peer has stopped reading. Four MiB cannot fit in a pipe; let the
    // asynchronous write reach the blocked OS operation before interrupting it.
    await Task.Delay(100, token);
    if (disposeDuringWrite) await Task.WhenAll(peer.DisposeAsync().AsTask(), peer.DisposeAsync().AsTask());
    else writeCancellation.Cancel();
    try { await blocked; throw new Exception("Blocked write accepted"); }
    catch (AgentExchangeException e) { Check(e.OutcomeUnknown, "Partial write stays uncertain"); }
    try { await peer.RequestAsync("echo", cancellation: token); throw new Exception("Partial frame connection reused"); }
    catch (AgentExchangeException e) { Check(!e.OutcomeUnknown, "Partial frame closes connection"); }
    await peer.DisposeAsync();
    try
    {
        using var child = System.Diagnostics.Process.GetProcessById(pid);
        Check(child.HasExited, "Disposed child still running");
    }
    catch (ArgumentException) { } // The OS has already removed the exited child.
}
Console.WriteLine("Agent RPC contracts passed: concurrency, Unicode, errors, approval IDs, cancellation, late replies, diagnostics, EOF, malformed/oversized frames, event overflow, partial-write shutdown and concurrent disposal.");
await AcpContract.VerifyAsync(token);
await AcpContract.VerifyImageDeliveryAsync(token);
await CodexLoginContract.VerifyAsync(Environment.ProcessPath!, Environment.ProcessPath!, Directory.GetCurrentDirectory(), useFixture: true);
await CodexReviewContract.VerifyAsync(token);
await CodexDraftContract.VerifyAsync(token);
await AgentInstallContract.VerifyAsync(WindowsCodexInstall.Package, WindowsCodexInstall.PackageUrl, WindowsCodexInstall.ArchiveBytes);
await AgentInstallContract.VerifyAsync(WindowsClaudeInstall.Package, WindowsClaudeInstall.PackageUrl, WindowsClaudeInstall.ArchiveBytes);
await AgentInstallContract.VerifyAsync(WindowsAntigravityInstall.Package, WindowsAntigravityInstall.PackageUrl, WindowsAntigravityInstall.DownloadBytes);
CreatorConversationContract.Verify();
await CodexInterviewContract.VerifyAsync(token);
await AcpInterviewContract.VerifyAsync(token);
