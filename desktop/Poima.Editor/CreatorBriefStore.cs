// SPDX-License-Identifier: Apache-2.0
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Poima.Editor;

internal sealed class CreatorBriefNeedsReviewException(string message, bool requiresReopen = false) : IOException(message)
{
    public bool RequiresReopen { get; } = requiresReopen;
}

internal sealed class CreatorBriefStore
{
    public const string SourceName = "Game brief.md";
    private const int MaximumBytes = 32 * 1024;
    private readonly string statePath;
    private const string ReviewPrefix = "review ";
    private readonly string sourcePath;
    private string ApprovalFolder => statePath + ".approvals";
    public string? InitializationError { get; }
    public bool Revising => State.StartsWith(ReviewPrefix, StringComparison.Ordinal);
    public bool Planning => State == "planning" || Revising;
    public string? ApprovedHash => IsHash(State) ? State : null;
    private string? PriorHash => Revising ? State.Split(' ')[1] : ApprovedHash;
    private string? ReviewGuard => Revising && State.Split(' ')[2] is { } value && value != "-" ? value : null;
    private string observedState = "";
    private string State => Mode(observedState);

    public CreatorBriefStore(string root, string conversationPath, bool beginInterview)
    {
        statePath = conversationPath + ".brief";
        sourcePath = Path.Combine(root, SourceName);
        try
        {
            observedState = ReadState();
            if (State.Length == 0 && beginInterview)
            {
                using var writer = OpenStateWriter();
                observedState = ReadState();
                if (State.Length == 0) SetState("planning");
            }
        }
        catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException)
        {
            observedState = "planning";
            InitializationError = "Poima couldn’t save or read the interview state. " + error.Message;
        }
    }

    // The persisted review guard identifies the source revision, not the
    // editable draft. After reopening, the creator must explicitly load text.
    public string BeginRevision()
    {
        using var writer = OpenStateWriter();
        RequireCurrentState();
        if (PriorHash is not { } prior) throw new InvalidOperationException("There is no earlier approved brief to revise.");
        var source = ReadSource();
        var hash = source is null ? null : Hash(source);
        Record(prior, hash == prior ? source : null);
        var text = source is { Length: > 0 } ? source : ReadApproval(prior);
        SetState(ReviewPrefix + prior + " " + (hash ?? "-"));
        return text is null ? "" : Encoding.UTF8.GetString(text);
    }

    public string Approve(string brief)
    {
        using var writer = OpenStateWriter();
        RequireCurrentState();
        if (!Planning) throw new InvalidOperationException("Open a game interview before approving a brief.");
        var content = Encoding.UTF8.GetBytes(brief.Trim() + "\n");
        if (content.Length > MaximumBytes || string.IsNullOrWhiteSpace(brief))
            throw new InvalidDataException("Write a short game brief before approving it.");
        var hash = Hash(content);
        var original = ReadSource();
        var observed = original is null ? null : Hash(original);
        if (observed != hash)
        {
            if (Revising ? observed != ReviewGuard : observed is not null)
                throw new CreatorBriefNeedsReviewException("The brief changed while you were reviewing it. Review the saved text again before approving.");
            // Publication is optimistic against external editors. A missing
            // file uses create-new, so it cannot replace an unexpected file.
            WriteAtomic(sourcePath, content, overwrite: observed is not null);
        }
        Record(hash, content);
        SetState(hash);
        return hash;
    }

    public void UseDirectBuild()
    {
        using var writer = OpenStateWriter();
        RequireCurrentState();
        if (PriorHash is { } previous)
        {
            var source = TryReadSource();
            Record(previous, source is not null && Hash(source) == previous ? source : null);
        }
        SetState("direct");
    }

    public string? AuthoringContext()
    {
        RequireCurrentState();
        if (State == "direct")
            return "The creator chose to continue directly. Follow their current request. Earlier briefs are project history.";
        if (ApprovedHash is not { } expected) return null;
        var text = TryReadSource();
        RequireCurrentState();
        if (text is null)
            throw new CreatorBriefNeedsReviewException($"Poima can’t read '{SourceName}'. Review the brief or continue without it.");
        if (Hash(text) != expected)
            throw new CreatorBriefNeedsReviewException($"'{SourceName}' changed since approval. Review the change or continue without a brief.");
        return $"The creator approved this brief (SHA-256 {expected}). Implement the agreed playable goal and verify it against the resulting build.\n" +
            Encoding.UTF8.GetString(text);
    }

    private byte[]? ReadSource() => File.Exists(sourcePath) ? ReadRegular(sourcePath, MaximumBytes, allowEmpty: true) : null;

    private byte[]? TryReadSource()
    {
        try { return ReadSource(); }
        catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException) { return null; }
    }

    private byte[]? ReadApproval(string hash)
    {
        var path = Path.Combine(ApprovalFolder, hash);
        if (!File.Exists(path)) return null;
        var record = ReadRegular(path, MaximumBytes, allowEmpty: true);
        if (record.Length == 0) return null; // A legacy digest may lack recoverable text.
        if (Hash(record) != hash) throw new InvalidDataException("The saved brief approval changed.");
        return record;
    }

    private bool KnownApproval(string hash)
    {
        if (hash == PriorHash) return true;
        var path = Path.Combine(ApprovalFolder, hash);
        if (!File.Exists(path)) return false;
        var record = ReadRegular(path, MaximumBytes, allowEmpty: true);
        return record.Length == 0 || Hash(record) == hash;
    }

    private void Record(string hash, byte[]? text)
    {
        Directory.CreateDirectory(ApprovalFolder);
        var path = Path.Combine(ApprovalFolder, hash);
        if (!File.Exists(path)) WriteAtomic(path, text ?? [], overwrite: false);
        else if (text is not null && ReadApproval(hash) is null) WriteAtomic(path, text, overwrite: true);
    }

    public string? CheckpointBriefHash(string checkpoint, string report, string snapshot)
    {
        try
        {
            var document = ReadRegular(checkpoint, 4 * 1024 * 1024);
            var reportBytes = ReadRegular(report, 32 * 1024 * 1024);
            if (Hash(Encoding.ASCII.GetBytes(Hash(document) + Hash(reportBytes))) != snapshot) return null;
            using var parsed = JsonDocument.Parse(document);
            foreach (var file in parsed.RootElement.GetProperty("files").EnumerateArray())
            {
                if (file.GetProperty("path").GetString() != "source/" + SourceName) continue;
                var hash = file.GetProperty("sha256").GetString();
                return IsHash(hash) && KnownApproval(hash!) ? hash : null;
            }
            return null;
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException or JsonException or
            InvalidOperationException or KeyNotFoundException or InvalidDataException)
        { return null; }
    }

    private string ReadState()
    {
        if (!File.Exists(statePath)) return "";
        var bytes = ReadRegular(statePath, 192);
        var saved = Encoding.ASCII.GetString(bytes);
        var state = Mode(saved);
        if (state is "planning" or "direct" || IsHash(state)) return saved;
        if (state.Split(' ') is ["review", var previous, var guard] && IsHash(previous) && (guard == "-" || IsHash(guard)))
            return saved;
        throw new InvalidDataException("The saved interview state is invalid.");
    }

    private static string Mode(string saved) =>
        saved.Length > 33 && saved[32] == '\n' && Guid.TryParseExact(saved.AsSpan(0, 32), "N", out _)
            ? saved[33..] : saved; // Older Creator versions wrote the mode alone.

    private void RequireCurrentState()
    {
        string saved;
        try { saved = ReadState(); }
        catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException)
        { throw new CreatorBriefNeedsReviewException("Poima can’t read the saved brief state. Reopen this project before continuing.", requiresReopen: true); }
        if (saved != observedState)
            throw new CreatorBriefNeedsReviewException("Another Creator window changed this brief. Reopen this project before continuing.", requiresReopen: true);
    }

    // Only participating Creator windows hold this handle, including across
    // processes. External editors of the Markdown are still optimistic.
    private FileStream OpenStateWriter()
    {
        Directory.CreateDirectory(Path.GetDirectoryName(statePath)!);
        var path = statePath + ".lock";
        if (File.Exists(path) && File.GetAttributes(path).HasFlag(FileAttributes.ReparsePoint))
            throw new IOException("The brief state lock path is a link.");
        try { return new FileStream(path, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None); }
        catch (IOException error) when ((error.HResult & 0xffff) is 32 or 33)
        { throw new CreatorBriefNeedsReviewException("Another Creator window is updating this brief. Try again."); }
    }

    private void SetState(string state)
    {
        var saved = Guid.NewGuid().ToString("N") + "\n" + state;
        WriteAtomic(statePath, Encoding.ASCII.GetBytes(saved), overwrite: true);
        observedState = saved;
    }

    private static bool IsHash(string? value) => value is { Length: 64 } &&
        value.All(digit => digit is >= '0' and <= '9' or >= 'a' and <= 'f');

    private static byte[] ReadRegular(string path, int limit, bool allowEmpty = false)
    {
        if (File.GetAttributes(path).HasFlag(FileAttributes.ReparsePoint))
            throw new IOException("The game brief path is a link.");
        using var input = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read | FileShare.Delete);
        if (input.Length == 0 && !allowEmpty || input.Length > limit)
            throw new InvalidDataException("The game brief exceeds its saved size limit.");
        var bytes = new byte[(int)input.Length];
        input.ReadExactly(bytes);
        return bytes;
    }

    private static string Hash(byte[] bytes) => Convert.ToHexStringLower(SHA256.HashData(bytes));

    private static void WriteAtomic(string path, byte[] bytes, bool overwrite)
    {
        var temporary = Path.Combine(Path.GetDirectoryName(path)!, ".game-brief-" + Guid.NewGuid().ToString("N") + ".tmp");
        try
        {
            using (var output = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                output.Write(bytes);
                output.Flush(flushToDisk: true);
            }
            File.Move(temporary, path, overwrite);
        }
        finally { File.Delete(temporary); }
    }
}
