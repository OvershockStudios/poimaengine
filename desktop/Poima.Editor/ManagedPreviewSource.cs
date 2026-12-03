// SPDX-License-Identifier: Apache-2.0
using System.ComponentModel;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using Microsoft.Win32.SafeHandles;
using Poima.AgentHost;

namespace Poima.Editor;

internal sealed record ManagedPreviewSource(string Text, string Sha256)
{
    internal const string RelativePath = "gameplay-src/Game.cs";
    private static readonly UTF8Encoding Utf8 = new(false, true);

    internal static bool CanEdit(ProjectLocation current)
    {
        var source = Path.GetFullPath(ManagedPreviewSource.RelativePath, current.Root);
        var directory = Path.GetDirectoryName(source)! + Path.DirectorySeparatorChar;
        return !current.World.StartsWith(directory, StringComparison.OrdinalIgnoreCase) &&
            (current.InputProfile is null || !current.InputProfile.StartsWith(directory, StringComparison.OrdinalIgnoreCase)) &&
            (current.Gameplay is not { } gameplay ||
                !Path.GetFullPath(gameplay.GetProperty("descriptor").GetString()!, current.Root)
                    .StartsWith(directory, StringComparison.OrdinalIgnoreCase));
    }

    internal static ManagedPreviewSource Read(string projectRoot, bool recoverInterrupted = true)
    {
        var source = Path.GetFullPath(RelativePath, projectRoot);
        if (recoverInterrupted) RecoverInterruptedWrite(source);
        using var stream = OpenOwned(source, allowRename: false);
        return Read(stream);
    }

    internal static ManagedPreviewSource Replace(string projectRoot, string expectedSha256, string replacement)
    {
        var bytes = Utf8.GetBytes(replacement);
        if (bytes.Length > ManagedPreviewTool.MaximumSourceBytes || replacement.Contains('\0'))
            throw new InvalidDataException("The replacement must be UTF-8 text within 128 KiB.");
        var source = Path.GetFullPath(RelativePath, projectRoot);
        RecoverInterruptedWrite(source);
        var root = Path.GetDirectoryName(source)!;
        var id = Guid.NewGuid().ToString("N");
        var staged = Path.Combine(root, $"preview-source-{id}.pending");
        var recovery = Path.Combine(root, $"preview-source-{id}.recovery");
        var receipt = Path.Combine(root, $"preview-source-{id}.receipt");
        var recovering = false;
        var stagedOwned = false;
        var recoveryOwned = false;
        var receiptOwned = false;
        try
        {
            // Deny write/delete access through every link while checking and
            // moving this specific file. A new pathname occupant always wins
            // against our no-replace publish.
            using var owner = OpenOwned(source, allowRename: true);
            var current = Read(owner);
            current.Require(expectedSha256);
            var sha = Convert.ToHexStringLower(SHA256.HashData(bytes));
            if (sha == current.Sha256) return current;
            using (var stream = new FileStream(staged, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                stagedOwned = true;
                stream.Write(bytes);
                stream.Flush(flushToDisk: true);
            }
            using (var stream = new FileStream(receipt, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                receiptOwned = true;
                stream.Write(Encoding.ASCII.GetBytes(current.Sha256));
                stream.Flush(flushToDisk: true);
            }
            MoveOwnedFile(owner.SafeFileHandle, recovery);
            recoveryOwned = true;
            recovering = true;
            try { File.Move(staged, source); }
            catch (Exception error) when (error is IOException or UnauthorizedAccessException)
            {
                try
                {
                    MoveOwnedFile(owner.SafeFileHandle, source);
                    recoveryOwned = false;
                    recovering = false;
                }
                catch (IOException)
                {
                    throw new IOException($"The starter source changed while saving. Its replacement was not installed. The original bytes are in {recovery}.", error);
                }
                throw;
            }
            recovering = false;
            return new(replacement, sha);
        }
        finally
        {
            if (stagedOwned) DeleteIfPossible(staged);
            if (recoveryOwned && !recovering) DeleteIfPossible(recovery);
            if (receiptOwned && !recovering && !File.Exists(recovery)) DeleteIfPossible(receipt);
        }
    }

    internal void Require(string expectedSha256)
    {
        if (Sha256 != expectedSha256)
            throw new InvalidOperationException("The starter C# source changed. Read it again before writing or building.");
    }

    internal static void Recover(string projectRoot) =>
        RecoverInterruptedWrite(Path.GetFullPath(RelativePath, projectRoot));

    private static void RecoverInterruptedWrite(string source)
    {
        var root = Path.GetDirectoryName(source)!;
        var recoveries = Directory.EnumerateFiles(root, "preview-source-*.recovery")
            .Where(path => Guid.TryParseExact(Path.GetFileNameWithoutExtension(path)["preview-source-".Length..], "N", out _))
            .Take(2).ToArray();
        if (recoveries.Length == 0) return;
        if (recoveries.Length != 1 || File.Exists(source))
            throw new InvalidOperationException($"An interrupted C# source write needs reconciliation. Keep the current file and inspect the recovery files in {root}.");
        var recovery = recoveries[0];
        var receipt = Path.ChangeExtension(recovery, ".receipt");
        using (var owner = OpenOwned(recovery, allowRename: true))
        {
            using var recorded = OpenOwned(receipt, allowRename: false);
            if (recorded.Length != 64) throw new InvalidDataException("The C# source recovery receipt is invalid.");
            Span<byte> digest = stackalloc byte[64];
            recorded.ReadExactly(digest);
            Read(owner).Require(Encoding.ASCII.GetString(digest));
            // If another owner creates Game.cs here, the recovery remains intact.
            MoveOwnedFile(owner.SafeFileHandle, source);
        }
        DeleteIfPossible(receipt);
        DeleteIfPossible(Path.ChangeExtension(recovery, ".pending"));
    }

    private static ManagedPreviewSource Read(FileStream stream)
    {
        if (stream.Length > ManagedPreviewTool.MaximumSourceBytes)
            throw new InvalidDataException("The starter C# source exceeds 128 KiB.");
        var bytes = new byte[(int)stream.Length];
        stream.ReadExactly(bytes);
        var text = Utf8.GetString(bytes);
        if (text.Contains('\0')) throw new InvalidDataException("The starter C# file must contain UTF-8 text.");
        return new(text, Convert.ToHexStringLower(SHA256.HashData(bytes)));
    }

    private static FileStream OpenOwned(string source, bool allowRename)
    {
        RequireRegularPath(source);
        const uint genericRead = 0x80000000;
        const uint deleteAccess = 0x00010000;
        const uint shareRead = 1;
        const uint openExisting = 3;
        const uint openReparsePoint = 0x00200000;
        var expectedPath = ExtendedPath(source);
        var handle = CreateFileW(expectedPath, genericRead | (allowRename ? deleteAccess : 0),
            shareRead, IntPtr.Zero, openExisting, openReparsePoint, IntPtr.Zero);
        try
        {
            if (handle.IsInvalid) throw NativeError("Could not open the starter C# source");
            if (!GetFileInformationByHandle(handle, out var info)) throw NativeError("Could not inspect the starter C# source");
            if (info.NumberOfLinks != 1 || (info.Attributes & (FileAttributes.Directory | FileAttributes.ReparsePoint)) != 0)
                throw new InvalidOperationException("The starter C# source must be an ordinary file with a single link.");
            var actual = new StringBuilder(32768);
            var length = GetFinalPathNameByHandleW(handle, actual, (uint)actual.Capacity, 0);
            if (length == 0) throw NativeError("Could not resolve the starter C# source");
            if (length >= actual.Capacity || !string.Equals(actual.ToString(), expectedPath, StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("The starter C# source resolved outside its expected path.");
            return new FileStream(handle, FileAccess.Read);
        }
        catch
        {
            handle.Dispose();
            throw;
        }
    }

    internal static void RequireRegularPath(string file)
    {
        if (!File.Exists(file))
            throw new FileNotFoundException("The installed SDK or gameplay source is missing.", file);
        for (string? path = file; path is not null; path = Path.GetDirectoryName(path))
            if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
                throw new InvalidOperationException("The C# preview build requires ordinary project and tool paths.");
    }

    private static void MoveOwnedFile(SafeFileHandle handle, string destination)
    {
        // FILE_RENAME_INFO with RootDirectory = NULL and
        // ReplaceIfExists = FALSE. Creator runs on Windows x64.
        const int lengthOffset = 16;
        const int nameOffset = 20;
        var name = Encoding.Unicode.GetBytes(ExtendedPath(destination) + "\0");
        var buffer = new byte[nameOffset + name.Length];
        BitConverter.TryWriteBytes(buffer.AsSpan(lengthOffset), name.Length - 2);
        name.CopyTo(buffer, nameOffset);
        const int fileRenameInfo = 3;
        if (!SetFileInformationByHandle(handle, fileRenameInfo, buffer, (uint)buffer.Length))
            throw NativeError("Could not move the guarded starter C# source");
    }

    private static string ExtendedPath(string path) => path.StartsWith(@"\\", StringComparison.Ordinal)
        ? @"\\?\UNC\" + path[2..] : @"\\?\" + path;

    private static void DeleteIfPossible(string path)
    {
        try { File.Delete(path); }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException) { }
    }

    private static IOException NativeError(string message) =>
        new($"{message}. {new Win32Exception(Marshal.GetLastWin32Error()).Message}");

    [StructLayout(LayoutKind.Sequential)]
    private struct FileInformation
    {
        public FileAttributes Attributes;
        public uint CreationLow, CreationHigh, AccessLow, AccessHigh, WriteLow, WriteHigh;
        public uint VolumeSerialNumber, FileSizeHigh, FileSizeLow, NumberOfLinks, IndexHigh, IndexLow;
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern SafeFileHandle CreateFileW(string name, uint access, uint share, IntPtr security,
        uint creation, uint flags, IntPtr template);

    [DllImport("kernel32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetFileInformationByHandle(SafeFileHandle file, out FileInformation information);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern uint GetFinalPathNameByHandleW(SafeFileHandle file, StringBuilder path, uint size, uint flags);

    [DllImport("kernel32.dll", SetLastError = true)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool SetFileInformationByHandle(SafeFileHandle file, int informationClass, byte[] information,
        uint size);
}
