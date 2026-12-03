// SPDX-License-Identifier: Apache-2.0
using System.Security.Cryptography;

namespace Poima.Editor;

internal sealed class ManagedPreviewInputGuard : IDisposable
{
    internal const string ChangedMessage = "C# gameplay source changed during the preview build. Save your edits and choose Build C# and play again.";
    private readonly FileSystemWatcher watcher;
    private int edited;
    public ManagedPreviewInputs Inputs { get; }

    public ManagedPreviewInputGuard(string projectRoot)
    {
        var source = Path.Combine(projectRoot, "gameplay-src");
        watcher = new FileSystemWatcher(source)
        {
            IncludeSubdirectories = true,
            NotifyFilter = NotifyFilters.FileName | NotifyFilters.DirectoryName | NotifyFilters.LastWrite |
                NotifyFilters.Size | NotifyFilters.CreationTime,
        };
        watcher.Changed += (_, args) => MarkEdited(args.FullPath);
        watcher.Created += (_, args) => MarkEdited(args.FullPath);
        watcher.Deleted += (_, args) => MarkEdited(args.FullPath);
        watcher.Renamed += (_, args) =>
        {
            MarkEdited(args.OldFullPath);
            MarkEdited(args.FullPath);
        };
        watcher.Error += (_, _) => Interlocked.Exchange(ref edited, 1);
        try
        {
            watcher.EnableRaisingEvents = true;
            Inputs = ManagedPreviewInputs.Capture(projectRoot);
        }
        catch
        {
            watcher.Dispose();
            throw;
        }
    }

    private void MarkEdited(string path)
    {
        if (!ManagedPreviewInputs.IsGenerated(Path.GetRelativePath(watcher.Path, path)))
            Interlocked.Exchange(ref edited, 1);
    }

    public void RequireCurrent()
    {
        Inputs.RequireCurrent();
        if (Volatile.Read(ref edited) != 0)
            throw new InvalidOperationException(ChangedMessage);
    }

    public void Dispose() => watcher.Dispose();
}

internal sealed class ManagedPreviewInputs
{
    private static readonly string[] SharedSettings =
        ["Directory.Build.props", "Directory.Build.targets", "Directory.Packages.props", "global.json", "NuGet.Config"];
    private readonly string root;
    private readonly Dictionary<string, string> files;

    private ManagedPreviewInputs(string root, Dictionary<string, string> files)
    {
        this.root = root;
        this.files = files;
    }

    internal static ManagedPreviewInputs Capture(string root) => new(root, ReadFiles(root));

    internal void RequireCurrent()
    {
        Dictionary<string, string> current;
        try { current = ReadFiles(root); }
        catch (IOException error)
        {
            throw new InvalidOperationException(ManagedPreviewInputGuard.ChangedMessage, error);
        }
        if (current.Count != files.Count || files.Any(item =>
            !current.TryGetValue(item.Key, out var hash) || hash != item.Value))
            throw new InvalidOperationException(ManagedPreviewInputGuard.ChangedMessage);
    }

    private static Dictionary<string, string> ReadFiles(string root)
    {
        var result = new Dictionary<string, string>(StringComparer.Ordinal);
        var source = Path.Combine(root, "gameplay-src");
        void AddFile(string file)
        {
            using var stream = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
            result.Add(file, Convert.ToHexStringLower(SHA256.HashData(stream)));
        }

        void ReadDirectory(string directory)
        {
            foreach (var path in Directory.EnumerateFileSystemEntries(directory))
            {
                if (IsGenerated(Path.GetRelativePath(source, path))) continue;
                var attributes = File.GetAttributes(path);
                if ((attributes & FileAttributes.ReparsePoint) != 0)
                    throw new IOException("The C# preview cannot pin gameplay files through a link.");
                if ((attributes & FileAttributes.Directory) != 0) ReadDirectory(path);
                else AddFile(path);
            }
        }

        ReadDirectory(source);
        for (string? directory = root; directory is not null; directory = Path.GetDirectoryName(directory))
            foreach (var name in SharedSettings)
            {
                var file = Path.Combine(directory, name);
                if (File.Exists(file)) AddFile(file);
            }
        return result;
    }

    internal static bool IsGenerated(string relative) => relative.Split(Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar)
        .Any(part => part.Equals("obj", StringComparison.OrdinalIgnoreCase) ||
            part.Equals("bin", StringComparison.OrdinalIgnoreCase));
}
