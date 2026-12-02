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

            VerifyRevisions(directory.FullName, conversation, accepted);
            VerifySharedState(directory.CreateSubdirectory("shared").FullName);
        }
        finally
        {
            Environment.SetEnvironmentVariable(ModeVariable, setting);
            directory.Delete(recursive: true);
        }
        Console.WriteLine("Creator interview tool scope, question turn, same-chat approved authoring, direct choice, stale brief recovery, re-approval and historical snapshot identity and concurrent state admission passed.");

        Task<CodexSession> OpenInterview() => CodexSession.ConnectInterviewAsync(client, client, "interview-fixture",
            directory.FullName, 7, cancellation);
    }

    private static void VerifyRevisions(string directory, string conversation, string accepted)
    {
        var checkpoint = Path.Combine(directory, "checkpoint.json");
        var report = Path.Combine(directory, "checks.json");
        var source = Path.Combine(directory, CreatorBriefStore.SourceName);
        var oldSnapshot = Snapshot(accepted);
        var current = Reopen();
        Check(current.CheckpointBriefHash(checkpoint, report, oldSnapshot) == accepted,
            "Exact snapshot lost its approved brief.");
        File.WriteAllText(report, """{"passed":false}""");
        Check(current.CheckpointBriefHash(checkpoint, report, oldSnapshot) is null,
            "Changed evidence relabeled the verified build.");
        oldSnapshot = Snapshot(accepted);

        File.WriteAllText(source, "External draft\n");
        current = Reopen();
        NeedsReview(() => current.AuthoringContext(), "Externally changed text entered authoring.");
        Check(current.BeginRevision() == "External draft\n", "Review must start from current saved text.");
        Check(current.Planning && current.Revising && current.ApprovedHash is null,
            "Review failed to retire the earlier active approval.");
        File.WriteAllText(source, "New external text\n");
        NeedsReview(() => current.Approve("Reviewed replacement"), "A concurrent external change was overwritten.");
        Check(File.ReadAllText(source) == "New external text\n", "Rejected approval changed source bytes.");
        current = Reopen();
        Check(current.Revising && current.BeginRevision() == "New external text\n",
            "Reopen must restore review state without restoring stale draft text.");

        var replacement = current.Approve("Deliver the prop to the blue holder.");
        current = Reopen();
        Check(replacement != accepted && current.AuthoringContext()?.Contains(replacement, StringComparison.Ordinal) == true,
            "A revised brief did not acquire its own authoring identity.");
        Check(current.CheckpointBriefHash(checkpoint, report, oldSnapshot) == accepted,
            "Re-approval relabeled or hid older verified evidence.");
        var replacementSnapshot = Snapshot(replacement);
        Check(current.CheckpointBriefHash(checkpoint, report, replacementSnapshot) == replacement &&
            current.CheckpointBriefHash(checkpoint, report, oldSnapshot) is null,
            "The previous report could identify the revised brief.");
        var unknownSnapshot = Snapshot(new string('f', 64));
        Check(current.CheckpointBriefHash(checkpoint, report, unknownSnapshot) is null,
            "A valid snapshot alone cannot approve an unknown brief.");

        File.Delete(source);
        current = Reopen();
        NeedsReview(() => current.AuthoringContext(), "Missing brief silently became writable chat.");
        Check(current.BeginRevision() == "Deliver the prop to the blue holder.\n",
            "Missing approved source had no recovery text.");
        Check(current.Approve("Deliver the prop to the blue holder.") == replacement && File.Exists(source),
            "Re-approving the recovered text did not restore the same identity.");

        File.WriteAllText(source, "Unapproved changed scope\n");
        current.UseDirectBuild();
        current = Reopen();
        Check(!current.Planning && current.ApprovedHash is null &&
            current.AuthoringContext()?.Contains("continue directly", StringComparison.Ordinal) == true &&
            File.ReadAllText(source) == "Unapproved changed scope\n",
            "Explicit direct authoring retained approval or changed user text.");
        Check(current.CheckpointBriefHash(checkpoint, report, Snapshot(accepted)) == accepted &&
            current.CheckpointBriefHash(checkpoint, report, Snapshot(replacement)) == replacement,
            "Continue directly lost old proof identities.");
        var direct = new CreatorBriefStore(directory, conversation + ".direct", beginInterview: true);
        direct.UseDirectBuild();
        Check(!new CreatorBriefStore(directory, conversation + ".direct", false).Planning &&
            direct.ApprovedHash is null, "Direct build incorrectly retained the first interview requirement.");

        string Snapshot(string hash)
        {
            File.WriteAllText(checkpoint, new JsonObject
            {
                ["files"] = new JsonArray(new JsonObject
                    { ["path"] = "source/" + CreatorBriefStore.SourceName, ["sha256"] = hash })
            }.ToJsonString());
            File.WriteAllText(report, """{"passed":true}""");
            static string Hash(byte[] bytes) => Convert.ToHexStringLower(SHA256.HashData(bytes));
            return Hash(Encoding.ASCII.GetBytes(Hash(File.ReadAllBytes(checkpoint)) + Hash(File.ReadAllBytes(report))));
        }

        CreatorBriefStore Reopen() => new(directory, conversation, false);

        static void NeedsReview(Action action, string message)
        {
            try { action(); }
            catch (CreatorBriefNeedsReviewException) { return; }
            throw new InvalidDataException(message);
        }
    }

    private static void VerifySharedState(string directory)
    {
        var conversation = Path.Combine(directory, "state", "codex.txt");
        CreatorBriefStore Open(bool begin = false) => new(directory, conversation, begin);
        var first = Open(begin: true);
        var stalePlanning = Open();
        var original = first.Approve("Carry the red prop.");
        var staleAuthor = Open();

        first.BeginRevision(); // The approved source bytes have not changed.
        var staleReview = Open();
        var blocked = new List<bool>();
        IsBlocked(() => staleAuthor.AuthoringContext());
        IsBlocked(() => staleAuthor.UseDirectBuild());
        IsBlocked(() => stalePlanning.Approve("Carry the red prop."));
        // Deterministically record every admission result without allowing one
        // stale write in the old implementation to mask the other failures.
        var oldAttemptResults = blocked.ToArray();
        Check(oldAttemptResults.All(result => result),
            "Stale send, direct, and approval admission must all fail: " + string.Join(", ", oldAttemptResults));
        Check(Open().Revising, "A stale window changed the current review.");

        var revised = first.Approve("Carry the blue prop.");
        Check(revised != original && Open().ApprovedHash == revised, "Winning re-approval was lost.");
        IsBlocked(() => staleReview.UseDirectBuild());
        IsBlocked(() => staleReview.Approve("Carry the blue prop."));
        Check(blocked.TakeLast(2).All(result => result) && Open().ApprovedHash == revised,
            "An older review changed the winning approval.");

        first.BeginRevision();
        var staleIdenticalReview = Open();
        first.Approve("Carry the blue prop.");
        first.BeginRevision(); // Same mode, prior hash and source guard again.
        IsBlocked(() => staleIdenticalReview.Approve("This draft belongs to an older review."));
        Check(blocked[^1] && Open().Revising, "An identical-looking later review reused an older draft.");
        first.Approve("Carry the blue prop.");
        Check(first.AuthoringContext()?.Contains(revised, StringComparison.Ordinal) == true,
            "The current creator could not resume unchanged approved authoring.");

        using (var held = new FileStream(conversation + ".brief.lock", FileMode.Open, FileAccess.ReadWrite, FileShare.None))
        {
            var denied = false;
            try { first.BeginRevision(); }
            catch (IOException) { denied = true; }
            Check(denied && Open().ApprovedHash == revised, "A second Creator writer passed the active lock.");
        }

        void IsBlocked(Action action)
        {
            try { action(); blocked.Add(false); }
            catch (CreatorBriefNeedsReviewException error) { blocked.Add(error.RequiresReopen); }
        }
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
