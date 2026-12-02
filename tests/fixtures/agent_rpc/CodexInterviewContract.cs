// SPDX-License-Identifier: Apache-2.0
using System.Security.Cryptography;
using System.Text;
using System.Text.Json.Nodes;
using Poima.AgentHost;
using Poima.Editor;

static class CodexInterviewContract
{
    internal const string ModeVariable = "POIMA_CODEX_INTERVIEW_FIXTURE";

    public static async Task VerifyAsync(CancellationToken cancellation)
    {
        var directory = Directory.CreateTempSubdirectory("poima-brief-");
        var client = Environment.ProcessPath!;
        var conversation = Path.Combine(directory.FullName, "session", "codex.txt");
        var setting = Environment.GetEnvironmentVariable(ModeVariable);
        try
        {
            var brief = new CreatorBriefStore(directory.FullName, conversation, beginInterview: true);
            Check(brief.Planning && new CreatorBriefStore(directory.FullName, conversation, false).Planning,
                "The fresh interview must survive reopening.");
            Environment.SetEnvironmentVariable(ModeVariable, "invalid");
            await using (var invalid = await OpenInterview())
            {
                await invalid.OpenAsync(cancellation: cancellation);
                try
                {
                    await invalid.ConfirmInterviewToolsAsync(cancellation);
                    throw new InvalidDataException("Interview accepted a writable tool catalog.");
                }
                catch (InvalidOperationException error) when (error.Message.Contains("read-only", StringComparison.Ordinal)) { }
            }
            Environment.SetEnvironmentVariable(ModeVariable, "valid");
            string thread;
            await using (var interview = await OpenInterview())
            {
                thread = await interview.OpenAsync(cancellation: cancellation);
                await interview.ConfirmInterviewToolsAsync(cancellation);
                var turn = await interview.SendAsync("I want to make a game with one prop.", cancellation);
                JsonObject request;
                do { request = await interview.Events.ReadAsync(cancellation); }
                while (request["id"] is null);
                Check(request["params"]?["threadId"]?.GetValue<string>() != thread, "Expected a foreign question first.");
                await interview.RejectAsync(request["id"]!, "Wrong thread", cancellation);
                request = await interview.Events.ReadAsync(cancellation);
                Check(request["params"]?["turnId"]?.GetValue<string>() == turn, "Interview question lost the active turn.");
                await interview.ReplyAsync(request["id"]!, JsonNode.Parse("""
                    {"answers":{"task":{"answers":["Repair a valve"]},"tone":{"answers":["After the rain, 水"]}}}
                    """)!, cancellation);
                await AwaitCompleted(interview, turn, cancellation);
                Check(!File.Exists(Path.Combine(directory.FullName, CreatorBriefStore.SourceName)),
                    "The interview alone must leave the brief and project unchanged.");
            }

            var accepted = brief.Approve("Deliver one prop to the holder.");
            var reopened = new CreatorBriefStore(directory.FullName, conversation, false);
            var context = reopened.AuthoringContext() ?? throw new InvalidDataException("Approved brief was lost.");
            Check(reopened.ApprovedHash == accepted && context.Contains(accepted, StringComparison.Ordinal),
                "Authoring context lost the approved brief identity.");
            await using (var author = await CodexSession.ConnectAsync(client, client, "author-fixture",
                directory.FullName, cancellation, receiveQuestions: true, disableShell: true))
            {
                Check(await author.OpenAsync(thread, cancellation) == thread, "Authoring changed the interview thread.");
                var turn = await author.SendAsync("Build the approved game brief.\n\n" + context, cancellation);
                JsonObject request;
                do { request = await author.Events.ReadAsync(cancellation); }
                while (request["id"] is null);
                var approval = CodexPoimaApproval.Read(request["params"]?.AsObject(), thread, turn);
                Check(approval?.Details.Contains("project.source.write", StringComparison.Ordinal) == true,
                    "Guarded authoring did not surface an explicit source approval.");
                await author.ReplyAsync(request["id"]!, CodexPoimaApproval.Accept(), cancellation);
                await AwaitCompleted(author, turn, cancellation);
            }

            static string Hash(byte[] bytes) => Convert.ToHexStringLower(SHA256.HashData(bytes));
            var checkpoint = Path.Combine(directory.FullName, "checkpoint.json");
            var report = Path.Combine(directory.FullName, "checks.json");
            File.WriteAllText(checkpoint,
                new JsonObject
                {
                    ["files"] = new JsonArray(new JsonObject
                        { ["path"] = "source/" + CreatorBriefStore.SourceName, ["sha256"] = accepted })
                }.ToJsonString());
            File.WriteAllText(report, """{"passed":true}""");
            var snapshot = Hash(Encoding.ASCII.GetBytes(Hash(File.ReadAllBytes(checkpoint)) + Hash(File.ReadAllBytes(report))));
            Check(reopened.MatchesCheckpoint(checkpoint, report, snapshot), "Exact snapshot lost its approved brief.");
            File.WriteAllText(report, """{"passed":false}""");
            Check(!reopened.MatchesCheckpoint(checkpoint, report, snapshot), "Changed evidence relabeled the verified build.");
            var source = Path.Combine(directory.FullName, CreatorBriefStore.SourceName);
            File.WriteAllText(source, "Creator edit");
            Check(reopened.AuthoringContext() is null, "Unapproved text took the place of the brief.");
            var direct = new CreatorBriefStore(directory.FullName, conversation + ".direct", beginInterview: true);
            direct.UseDirectBuild();
            Check(!new CreatorBriefStore(directory.FullName, conversation + ".direct", false).Planning &&
                direct.ApprovedHash is null, "Direct build incorrectly retained a brief requirement.");
        }
        finally
        {
            Environment.SetEnvironmentVariable(ModeVariable, setting);
            directory.Delete(recursive: true);
        }
        Console.WriteLine("Creator interview tool scope, question turn, same-chat approved authoring, direct choice and exact snapshot identity passed.");

        Task<CodexSession> OpenInterview() => CodexSession.ConnectInterviewAsync(client, client, "interview-fixture",
            directory.FullName, 7, cancellation);
    }

    private static async Task AwaitCompleted(CodexSession session, string turn, CancellationToken cancellation)
    {
        await foreach (var message in session.Events.ReadAllAsync(cancellation))
        {
            if (message["method"]?.GetValue<string>() == "turn/completed" &&
                message["params"]?["turn"]?["id"]?.GetValue<string>() == turn)
            {
                Check(message["params"]?["turn"]?["status"]?.GetValue<string>() == "completed", "The turn did not complete.");
                return;
            }
        }
        throw new EndOfStreamException("The session closed before completing the turn.");
    }

    private static void Check(bool condition, string message)
    {
        if (!condition) throw new InvalidDataException(message);
    }
}
