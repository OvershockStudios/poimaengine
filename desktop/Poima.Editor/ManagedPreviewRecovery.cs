// SPDX-License-Identifier: Apache-2.0
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Poima.Editor;

internal sealed record KeptManagedPreview(ManagedPreviewIdentity Identity, string? InputProfileSha256,
    string CheckpointSha256, string AssemblySha256, string RuntimeSha256);

internal sealed record PreparedManagedRecovery(ManagedPreviewIdentity Identity, string? InputProfileSha256,
    string AssemblySha256, string RuntimeSha256);

internal static class ManagedPreviewRecovery
{
    internal static string? Latest(ProjectLocation project)
    {
        var history = History(project);
        if (!Directory.Exists(history)) return null;
        return Directory.EnumerateDirectories(history, "kept-*")
            .Where(candidate => File.Exists(Path.Combine(candidate, "kept.json")))
            .Order(StringComparer.Ordinal).LastOrDefault();
    }

    internal static async Task<string> KeepAsync(ProjectLocation project, TestedDevelopmentPreview tested,
        ManagedPreviewIdentity identity, CancellationToken cancellation)
    {
        tested.RequireScene(project);
        identity.RequireCurrent(project);
        var history = Directory.CreateDirectory(History(project)).FullName;
        var key = Guid.NewGuid().ToString("N");
        var stage = Path.Combine(history, ".pending-" + key);
        var destination = Path.Combine(history, $"kept-{DateTime.UtcNow:yyyyMMddHHmmssfffffff}-{key}");
        Directory.CreateDirectory(stage);
        try
        {
            var checkpoint = await ProjectFiles.Command(cancellation, "checkpoint", project.Manifest, "--output",
                Path.Combine(stage, "checkpoint")).ConfigureAwait(false);
            var source = await ProjectFiles.Open(checkpoint.GetProperty("source_manifest").GetString()!, cancellation)
                .ConfigureAwait(false);
            tested.RequireScene(source);
            identity.RequireCurrent(source);

            CopyAssembly(tested.Build.Assembly, AssemblyPath(stage), tested.Build.Sha256);
            var kept = new KeptManagedPreview(identity, tested.InputProfileSha256,
                checkpoint.GetProperty("source_sha256").GetString()!, tested.Build.Sha256, RuntimeDigest());
            await WriteAsync(Path.Combine(stage, "kept.json"), kept, cancellation).ConfigureAwait(false);

            var current = await ProjectFiles.Open(project.Manifest, cancellation).ConfigureAwait(false);
            tested.RequireScene(current);
            identity.RequireCurrent(current);
            cancellation.ThrowIfCancellationRequested();
            Directory.Move(stage, destination);
            return destination;
        }
        finally { WindowsManagedPreview.Retire(stage); }
    }

    private static async Task<KeptManagedPreview> ReadKeptAsync(ProjectLocation original, string directory,
        CancellationToken cancellation)
    {
        var kept = await ReadAsync<KeptManagedPreview>(Path.Combine(directory, "kept.json"), cancellation)
            .ConfigureAwait(false);
        if (kept.Identity?.ProjectId != original.ProjectId || !IsHash(kept.CheckpointSha256) ||
            !IsHash(kept.AssemblySha256) || !IsHash(kept.RuntimeSha256))
            throw new InvalidDataException("The kept C# preview metadata is invalid for this project.");
        return kept;
    }

    private static async Task<ProjectLocation> MaterializeAsync(ProjectLocation original, string keptDirectory,
        KeptManagedPreview kept, string stage, CancellationToken cancellation)
    {
        var draft = await ProjectFiles.Command(cancellation, "draft",
            Path.Combine(keptDirectory, "checkpoint", "checkpoint.json"),
            "--output", Path.Combine(stage, "project"), "--expected-base-sha256", kept.CheckpointSha256)
            .ConfigureAwait(false);
        var copy = await ProjectFiles.Open(draft.GetProperty("manifest").GetString()!, cancellation).ConfigureAwait(false);
        if (copy.ProjectId == original.ProjectId || copy.Revision != kept.Identity.Revision ||
            copy.WorldSha256 != kept.Identity.WorldSha256 ||
            ProjectFiles.InputProfileDigest(copy) != kept.InputProfileSha256 ||
            ManagedPreviewSource.Read(copy.Root, recoverInterrupted: false).Sha256 != kept.Identity.SourceSha256)
            throw new InvalidDataException("The project checkpoint did not reproduce the kept C# source, scene and input profile.");

        // The native draft operation checks the whole checkpoint inventory.
        File.Delete(draft.GetProperty("draft").GetString()!);
        return copy;
    }

    internal static async Task<(ProjectLocation Project, WindowsManagedPreview Build)> PreparePlaybackAsync(
        ProjectLocation original, string keptDirectory, CancellationToken cancellation)
    {
        var kept = await ReadKeptAsync(original, keptDirectory, cancellation).ConfigureAwait(false);
        var stage = Directory.CreateTempSubdirectory("poima-kept-preview-").FullName;
        try
        {
            var assembly = AssemblyPath(stage);
            CopyAssembly(AssemblyPath(keptDirectory), assembly, kept.AssemblySha256);
            var copy = await MaterializeAsync(original, keptDirectory, kept, stage, cancellation).ConfigureAwait(false);
            if (RuntimeDigest() != kept.RuntimeSha256)
                throw new InvalidOperationException("Play kept build needs the matching installed Poima runtime.");
            return (copy, new WindowsManagedPreview(stage, assembly, kept.AssemblySha256));
        }
        catch
        {
            WindowsManagedPreview.Retire(stage);
            throw;
        }
    }

    internal static async Task<ProjectLocation> RestoreAsync(ProjectLocation original, string keptDirectory,
        CancellationToken cancellation)
    {
        var kept = await ReadKeptAsync(original, keptDirectory, cancellation).ConfigureAwait(false);
        var parent = Path.GetDirectoryName(original.Root)!;
        var id = Guid.NewGuid().ToString("N");
        var stage = Path.Combine(parent, ".poima-managed-recovery-" + id);
        var leaf = Path.GetFileName(original.Root);
        if (leaf.Length > 100) leaf = "Poima Game";
        var destination = Path.Combine(parent, $"{leaf} - Recovered C# {id[..8]}");
        Directory.CreateDirectory(stage);
        string? prepared = null;
        var published = false;
        try
        {
            var copy = await MaterializeAsync(original, keptDirectory, kept, stage, cancellation).ConfigureAwait(false);
            prepared = Path.Combine(History(copy, parent), "prepared");
            Directory.CreateDirectory(prepared);
            CopyAssembly(AssemblyPath(keptDirectory), AssemblyPath(prepared), kept.AssemblySha256);
            var preparedIdentity = new ManagedPreviewIdentity(copy.ProjectId, copy.Revision, copy.ManifestSha256,
                copy.WorldSha256, kept.Identity.SourceSha256);
            await WriteAsync(Path.Combine(prepared, "prepared.json"), new PreparedManagedRecovery(preparedIdentity,
                kept.InputProfileSha256, kept.AssemblySha256, kept.RuntimeSha256), cancellation).ConfigureAwait(false);
            cancellation.ThrowIfCancellationRequested();
            Directory.Move(copy.Root, destination);
            published = true;
            return await ProjectFiles.Open(Path.Combine(destination, Path.GetFileName(copy.Manifest)), CancellationToken.None)
                .ConfigureAwait(false);
        }
        finally
        {
            WindowsManagedPreview.Retire(stage);
            if (!published && prepared is not null) WindowsManagedPreview.Retire(prepared);
        }
    }

    internal static async Task<(TestedDevelopmentPreview Preview, ManagedPreviewIdentity Identity)?> LoadPreparedAsync(
        ProjectLocation current, CancellationToken cancellation)
    {
        var folder = Path.Combine(History(current), "prepared");
        var file = Path.Combine(folder, "prepared.json");
        if (!File.Exists(file)) return null;
        var recovered = await ReadAsync<PreparedManagedRecovery>(file, cancellation).ConfigureAwait(false);
        recovered.Identity.RequireCurrent(current);
        if (recovered.InputProfileSha256 != ProjectFiles.InputProfileDigest(current))
            throw new InvalidOperationException("The recovered C# input profile changed. Reopen a kept copy or rebuild this project.");
        if (RuntimeDigest() != recovered.RuntimeSha256)
            throw new InvalidOperationException("The recovered project is editable. Its kept C# build needs the matching installed Poima runtime.");
        var scratch = Directory.CreateTempSubdirectory("poima-managed-recovered-").FullName;
        try
        {
            var managed = Directory.CreateDirectory(Path.Combine(scratch, "managed")).FullName;
            var assembly = AssemblyPath(managed);
            CopyAssembly(AssemblyPath(folder), assembly, recovered.AssemblySha256);
            var build = new WindowsManagedPreview(scratch, assembly, recovered.AssemblySha256);
            return (TestedDevelopmentPreview.From(build, current, recovered.InputProfileSha256), recovered.Identity);
        }
        catch
        {
            WindowsManagedPreview.Retire(scratch);
            throw;
        }
    }

    private static string History(ProjectLocation project, string? parent = null) =>
        Path.Combine(parent ?? Path.GetDirectoryName(project.Root)!, ".poima-managed-history", project.ProjectId);

    private static string AssemblyPath(string directory) => Path.Combine(directory, "ProjectGameplay.dll");

    private static void CopyAssembly(string source, string destination, string expected)
    {
        using var image = File.OpenRead(source);
        if (image.Length is < 1 or > 64 * 1024 * 1024 ||
            Convert.ToHexStringLower(SHA256.HashData(image)) != expected)
            throw new InvalidDataException("The kept C# assembly changed or is unavailable.");
        image.Position = 0;
        using var copy = new FileStream(destination, FileMode.CreateNew, FileAccess.Write, FileShare.None);
        image.CopyTo(copy);
    }

    private static string RuntimeDigest()
    {
        string[] runtime = ["poima.exe", "poima_desktop.dll", "hostfxr.dll", "coreclr.dll", "gameplay/Poima.Gameplay.dll",
            "gameplay/Poima.ManagedBridge.dll", "gameplay/Poima.ManagedBridge.deps.json",
            "gameplay/Poima.ManagedBridge.runtimeconfig.json"];
        return Convert.ToHexStringLower(SHA256.HashData(Encoding.ASCII.GetBytes(string.Join('\n',
            runtime.Select(file => WindowsManagedPreview.Hash(Path.Combine(AppContext.BaseDirectory, file)))))));
    }

    private static bool IsHash(string text) => text is { Length: 64 } &&
        text.All(value => value is >= '0' and <= '9' or >= 'a' and <= 'f');

    private static async Task<T> ReadAsync<T>(string path, CancellationToken cancellation) where T : class
    {
        await using var file = File.OpenRead(path);
        if (file.Length is < 1 or > 16384) throw new InvalidDataException("The kept C# preview metadata size is invalid.");
        return await JsonSerializer.DeserializeAsync<T>(file, cancellationToken: cancellation).ConfigureAwait(false)
            ?? throw new InvalidDataException("The kept C# preview metadata is missing.");
    }

    private static async Task WriteAsync<T>(string path, T record, CancellationToken cancellation)
    {
        await using var file = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
        await JsonSerializer.SerializeAsync(file, record, cancellationToken: cancellation).ConfigureAwait(false);
        file.Flush(flushToDisk: true);
    }
}
