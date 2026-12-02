// SPDX-License-Identifier: Apache-2.0
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Poima.Editor;

internal sealed class CreatorBriefStore
{
    public const string SourceName = "Game brief.md";
    private const int MaximumBytes = 32 * 1024;
    private readonly string statePath;
    private readonly string sourcePath;
    public string? InitializationError { get; }
    public bool Planning => State == "planning";
    public string? ApprovedHash => State.Length == 64 ? State : null;
    private string State { get; set; }

    public CreatorBriefStore(string root, string conversationPath, bool beginInterview)
    {
        statePath = conversationPath + ".brief";
        sourcePath = Path.Combine(root, SourceName);
        try
        {
            State = ReadState();
            if (State.Length == 0 && beginInterview) SetState("planning");
        }
        catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException)
        {
            State = "planning";
            InitializationError = "Poima couldn’t save or read the interview state. " + error.Message;
        }
    }

    public string Approve(string brief)
    {
        if (!Planning) throw new InvalidOperationException("Open a game interview before approving a brief.");
        var content = Encoding.UTF8.GetBytes(brief.Trim() + "\n");
        if (content.Length > MaximumBytes || string.IsNullOrWhiteSpace(brief))
            throw new InvalidDataException("Write a short game brief before approving it.");
        var hash = Hash(content);
        if (File.Exists(sourcePath))
        {
            if (ReadHash(sourcePath) != hash)
                throw new IOException($"'{SourceName}' already has different text. Keep or move that file before approving this draft.");
        }
        else WriteAtomic(sourcePath, content, overwrite: false);
        SetState(hash);
        return hash;
    }

    public void UseDirectBuild()
    {
        if (Planning) SetState("direct");
    }

    public string? AuthoringContext()
    {
        if (ApprovedHash is not { } expected || ReadHash(sourcePath) != expected) return null;
        var text = ReadRegular(sourcePath, MaximumBytes);
        return Hash(text) == expected
            ? $"The creator approved this brief (SHA-256 {expected}). Implement the agreed playable goal and verify it against the resulting build.\n" +
              Encoding.UTF8.GetString(text)
            : null;
    }

    public bool MatchesCheckpoint(string checkpoint, string report, string snapshot)
    {
        if (ApprovedHash is not { } expected) return false;
        try
        {
            var document = ReadRegular(checkpoint, 4 * 1024 * 1024);
            var reportBytes = ReadRegular(report, 32 * 1024 * 1024);
            if (Hash(Encoding.ASCII.GetBytes(Hash(document) + Hash(reportBytes))) != snapshot) return false;
            using var parsed = JsonDocument.Parse(document);
            return parsed.RootElement.GetProperty("files").EnumerateArray().Any(file =>
                file.GetProperty("path").GetString() == "source/" + SourceName &&
                file.GetProperty("sha256").GetString() == expected);
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException or JsonException or
            InvalidOperationException or KeyNotFoundException or InvalidDataException)
        { return false; }
    }

    private string ReadState()
    {
        if (!File.Exists(statePath)) return "";
        var bytes = ReadRegular(statePath, 64);
        var state = Encoding.ASCII.GetString(bytes);
        return state is "planning" or "direct" ||
            state.Length == 64 && state.All(value => value is >= '0' and <= '9' or >= 'a' and <= 'f')
            ? state : throw new InvalidDataException("The saved interview state is invalid.");
    }

    private void SetState(string state)
    {
        Directory.CreateDirectory(Path.GetDirectoryName(statePath)!);
        WriteAtomic(statePath, Encoding.ASCII.GetBytes(state), overwrite: true);
        State = state;
    }

    private static string? ReadHash(string path) =>
        File.Exists(path) ? Hash(ReadRegular(path, MaximumBytes)) : null;

    private static byte[] ReadRegular(string path, int limit)
    {
        if (File.GetAttributes(path).HasFlag(FileAttributes.ReparsePoint))
            throw new IOException("The game brief path is a link.");
        using var input = File.OpenRead(path);
        if (input.Length is < 1 || input.Length > limit)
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
