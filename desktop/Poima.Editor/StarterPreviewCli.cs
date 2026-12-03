// SPDX-License-Identifier: Apache-2.0
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Poima.AgentHost;

namespace Poima.Editor;

internal static class StarterPreviewCli
{
    private sealed record PreparedBuild(int Version, string BuildId, string AssemblySha256, ManagedPreviewIdentity Identity);
    private const string ReceiptFile = "prepared.json";

    internal static async Task<int> RunAsync(string[] args)
    {
        Console.OutputEncoding = new UTF8Encoding(false);
        try
        {
            JsonObject result;
            if (args is ["--describe"])
            {
                result = new()
                {
                    ["platform"] = "windows-x64",
                    ["project_selection"] = "current_directory",
                    ["tool"] = ManagedPreviewTool.Definition()
                };
            }
            else if (args is [var requestFile])
            {
                var request = ManagedPreviewTool.Read(JsonNode.Parse(ReadBounded(Path.GetFullPath(requestFile), 1024 * 1024).Span));
                using var cancellation = new CancellationTokenSource();
                ConsoleCancelEventHandler interrupt = (_, signal) => { signal.Cancel = true; cancellation.Cancel(); };
                Console.CancelKeyPress += interrupt;
                try { result = await ExecuteAsync(request, cancellation.Token).ConfigureAwait(false); }
                finally { Console.CancelKeyPress -= interrupt; }
            }
            else throw new ArgumentException("Use poima-starter --describe or poima-starter REQUEST.json from the project directory.");

            Reply("ok", result, []);
            return 0;
        }
        catch (Exception error)
        {
            Reply("error", new(), new JsonArray(new JsonObject { ["code"] = "starter_preview.failed", ["message"] = error.Message }));
            return 4;
        }
    }

    private static void Reply(string status, JsonObject result, JsonArray diagnostics) =>
        Console.WriteLine(new JsonObject { ["protocol_version"] = 1, ["command"] = "starter-preview",
            ["status"] = status, ["result"] = result, ["diagnostics"] = diagnostics }.ToJsonString());

    private static async Task<JsonObject> ExecuteAsync(ManagedPreviewRequest request, CancellationToken cancellation)
    {
        var directory = Directory.GetCurrentDirectory();
        var manifests = new[] { ProjectFiles.DefaultManifestName, ProjectFiles.LegacyManifestName }
            .Select(name => Path.Combine(directory, name)).Where(File.Exists).ToArray();
        if (manifests.Length != 1)
            throw new InvalidOperationException("Run this command in a starter project directory with one project.poimaproject or project.json.");
        var manifest = manifests[0];
        ManagedPreviewSource.RequireRegularPath(manifest);
        var project = await ProjectFiles.Open(manifest, cancellation).ConfigureAwait(false);
        if (!File.Exists(Path.Combine(project.Root, WindowsManagedPreview.StarterProject)) ||
            !ManagedPreviewSource.CanEdit(project))
            throw new InvalidOperationException("This project does not have an eligible starter C# source directory.");

        if (request.Action == "read")
        {
            var source = ManagedPreviewSource.Read(project.Root);
            return new() { ["path"] = ManagedPreviewSource.RelativePath, ["source_sha256"] = source.Sha256,
                ["text"] = source.Text };
        }

        var slot = PrepareSlot(project);
        var lockFile = Path.Combine(slot, "owner.lock");
        if (File.Exists(lockFile)) ManagedPreviewSource.RequireRegularPath(lockFile);
        using var lease = new FileStream(lockFile, FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None);
        var current = await ProjectFiles.Open(manifest, cancellation).ConfigureAwait(false);
        if (current.ProjectId != project.ProjectId || current.ManifestSha256 != project.ManifestSha256 ||
            !ManagedPreviewSource.CanEdit(current))
            throw new InvalidOperationException("The project changed while opening the starter preview. Retry the request.");
        project = current;
        cancellation.ThrowIfCancellationRequested();

        if (request.Action == "write")
        {
            var written = ManagedPreviewSource.Replace(project.Root, request.ExpectedSourceSha256!, request.Source!);
            return new() { ["path"] = ManagedPreviewSource.RelativePath, ["source_sha256"] = written.Sha256 };
        }

        var dotnet = WindowsBuildToolchain.FindDotnet([
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "dotnet"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Microsoft", "dotnet"),
            Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".dotnet")
        ]) ?? throw new InvalidOperationException("Install the x64 .NET 10 SDK to build or playtest starter gameplay.");
        if (request.Action == "build")
            return await BuildAsync(slot, project, dotnet, request.ExpectedSourceSha256!, cancellation).ConfigureAwait(false);

        var receiptPath = Path.Combine(slot, ReceiptFile);
        if (!File.Exists(receiptPath))
            throw new InvalidOperationException("Build the starter C# preview before playtesting it.");
        var prepared = JsonSerializer.Deserialize<PreparedBuild>(ReadBounded(receiptPath, 64 * 1024).Span);
        if (prepared is not { Version: 1 } || prepared.Identity is null || !IsBuildId(prepared.BuildId) ||
            prepared.AssemblySha256 is not { Length: 64 })
            throw new InvalidDataException("The prepared preview receipt is invalid. Build it again.");
        var assembly = Path.Combine(slot, AssemblyName(prepared.BuildId));
        ManagedPreviewSource.RequireRegularPath(assembly);
        var preview = new WindowsManagedPreview(slot, assembly, prepared.AssemblySha256);
        return await WindowsManagedPreviewPlaytest.RunAsync(manifest, preview, prepared.Identity, dotnet, request, cancellation)
            .ConfigureAwait(false);
    }

    private static async Task<JsonObject> BuildAsync(string slot, ProjectLocation project, string dotnet,
        string expectedSourceSha256, CancellationToken cancellation)
    {
        var source = ManagedPreviewSource.Read(project.Root, recoverInterrupted: false);
        source.Require(expectedSourceSha256);
        var identity = new ManagedPreviewIdentity(project.ProjectId, project.Revision,
            project.ManifestSha256, project.WorldSha256, source.Sha256);
        var preview = await WindowsManagedPreview.CompileAsync(project, dotnet, cancellation, source).ConfigureAwait(false);
        var id = Guid.NewGuid().ToString("N");
        var assembly = Path.Combine(slot, AssemblyName(id));
        var stagedReceipt = Path.Combine(slot, "pending-" + id + ".json");
        var copied = false;
        var recorded = false;
        var committed = false;
        try
        {
            using (var original = File.OpenRead(preview.Assembly))
            using (var output = new FileStream(assembly, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                copied = true;
                await original.CopyToAsync(output, cancellation).ConfigureAwait(false);
                output.Flush(flushToDisk: true);
            }
            if (WindowsManagedPreview.Hash(assembly) != preview.Sha256)
                throw new InvalidDataException("The selected C# preview changed while preparing its receipt.");
            using (var output = new FileStream(stagedReceipt, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                recorded = true;
                JsonSerializer.Serialize(output, new PreparedBuild(1, id, preview.Sha256, identity));
                output.Flush(flushToDisk: true);
            }
            identity.RequireCurrent(await ProjectFiles.Open(project.Manifest, cancellation).ConfigureAwait(false));
            cancellation.ThrowIfCancellationRequested();
            File.Move(stagedReceipt, Path.Combine(slot, ReceiptFile), overwrite: true);
            committed = true;
        }
        finally
        {
            WindowsManagedPreview.Retire(preview.Directory);
            if (recorded) DeleteOwned(stagedReceipt);
            if (!committed && copied) DeleteOwned(assembly);
        }
        // The slot stays locked while retiring prior prepared files. New
        // receipts always point to a fully written, hashed assembly.
        RetireSuperseded(slot, assembly);
        return identity.BuildReceipt(preview.Sha256);
    }

    private static void RetireSuperseded(string slot, string currentAssembly)
    {
        try
        {
            foreach (var path in Directory.EnumerateFiles(slot, "ProjectGameplay-*.dll"))
            {
                var name = Path.GetFileNameWithoutExtension(path);
                if (name.StartsWith("ProjectGameplay-", StringComparison.Ordinal) &&
                    !string.Equals(path, currentAssembly, StringComparison.OrdinalIgnoreCase) &&
                    IsBuildId(name["ProjectGameplay-".Length..]))
                    DeleteOwned(path);
            }
            foreach (var path in Directory.EnumerateFiles(slot, "pending-*.json"))
            {
                var name = Path.GetFileNameWithoutExtension(path);
                if (name.StartsWith("pending-", StringComparison.Ordinal) && IsBuildId(name["pending-".Length..]))
                    DeleteOwned(path);
            }
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException)
        {
            // The committed receipt stays usable when cleanup is delayed.
        }
    }

    private static string PrepareSlot(ProjectLocation project)
    {
        if (!IsBuildId(project.ProjectId))
            throw new InvalidDataException("Unexpected native project identity.");
        var path = Path.GetDirectoryName(project.Root)
            ?? throw new InvalidOperationException("The project must be in its own directory.");
        foreach (var component in new[] { ".poima-build", project.ProjectId, "starter-preview" })
        {
            path = Path.Combine(path, component);
            if (Directory.Exists(path) && (File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
                throw new InvalidOperationException("The prepared preview folder cannot use a reparse point.");
            Directory.CreateDirectory(path);
            if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
                throw new InvalidOperationException("The prepared preview folder cannot use a reparse point.");
        }
        return path;
    }

    private static ReadOnlyMemory<byte> ReadBounded(string path, int limit)
    {
        ManagedPreviewSource.RequireRegularPath(path);
        using var file = File.OpenRead(path);
        if (file.Length > limit) throw new InvalidDataException("The preview JSON exceeds its byte limit.");
        var bytes = new byte[(int)file.Length];
        file.ReadExactly(bytes);
        if (file.ReadByte() != -1) throw new IOException("The preview JSON changed while reading.");
        return bytes.AsSpan().StartsWith(Encoding.UTF8.Preamble) ? bytes.AsMemory(Encoding.UTF8.Preamble.Length) : bytes;
    }

    private static bool IsBuildId(string? value) => value is { Length: 32 } &&
        value.All(c => c is >= '0' and <= '9' or >= 'a' and <= 'f');
    private static string AssemblyName(string id) => "ProjectGameplay-" + id + ".dll";
    private static void DeleteOwned(string path)
    {
        try { File.Delete(path); }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException) { }
    }
}
