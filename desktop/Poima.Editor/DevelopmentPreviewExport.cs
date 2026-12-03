// SPDX-License-Identifier: Apache-2.0
using System.Reflection.PortableExecutable;
using System.Text.Json.Nodes;

namespace Poima.Editor;

internal sealed record TestedDevelopmentPreview(WindowsManagedPreview Build, string ProjectId, long Revision,
    string ManifestSha256, string WorldSha256, string? InputProfileSha256)
{
    internal static TestedDevelopmentPreview From(WindowsManagedPreview build, ProjectLocation project, string? inputProfileSha256) =>
        new(build, project.ProjectId, project.Revision, project.ManifestSha256, project.WorldSha256, inputProfileSha256);

    internal void RequireScene(ProjectLocation project)
    {
        if (ProjectId != project.ProjectId || Revision != project.Revision || ManifestSha256 != project.ManifestSha256 ||
            WorldSha256 != project.WorldSha256 || InputProfileSha256 != ProjectFiles.InputProfileDigest(project))
            throw new InvalidOperationException("The saved project changed after the C# preview ran. Build and play it again.");
    }

}

internal static class DevelopmentPreviewExport
{
    private static readonly string[] BridgeFiles =
        ["Poima.Gameplay.dll", "Poima.ManagedBridge.dll", "Poima.ManagedBridge.deps.json", "Poima.ManagedBridge.runtimeconfig.json"];

    private static void RequireStarterOutput(WindowsManagedPreview build)
    {
        var output = Path.GetDirectoryName(build.Assembly)!;
        foreach (var item in Directory.EnumerateFileSystemEntries(output))
        {
            if ((File.GetAttributes(item) & (FileAttributes.Directory | FileAttributes.ReparsePoint)) != 0 ||
                Path.GetFileName(item) is not ("ProjectGameplay.dll" or "ProjectGameplay.deps.json" or
                    "ProjectGameplay.pdb" or "Poima.Gameplay.dll"))
                throw new InvalidOperationException("This C# preview uses additional build files. Development export supports the starter gameplay assembly and Poima SDK.");
        }
    }

    private static bool HasLocalDebugPath(string path) => Path.GetFileName(path) != path || Path.IsPathRooted(path);

    internal static (string? Path, string? Sha256) CapturePlayerInput(WindowsManagedPreview preview, ProjectLocation project)
    {
        if (project.InputProfile is not { } profile) return (null, null);
        var frozen = Path.Combine(preview.Directory, $"input-{Guid.NewGuid():N}.poima-input.json");
        using (var source = File.OpenRead(Path.GetFullPath(profile, project.Root)))
        using (var copy = new FileStream(frozen, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            source.CopyTo(copy);
        return (frozen, WindowsManagedPreview.Hash(frozen));
    }

    internal static async Task<string> CreateAsync(ProjectLocation project, TestedDevelopmentPreview tested,
        ManagedPreviewIdentity? agentSource, string parent, CancellationToken cancellation)
    {
        tested.RequireScene(project);
        tested.Build.HumanSource?.RequireCurrent();
        agentSource?.RequireCurrent(project);
        RequireStarterOutput(tested.Build);
        var runtime = ProjectFiles.PreviewRuntime;
        var features = JsonNode.Parse(await File.ReadAllTextAsync(Path.Combine(runtime, "runtime.json"), cancellation)
            .ConfigureAwait(false))?["features"];
        if (features?["managed"]?.GetValue<bool>() != true || features?["renderer"]?.GetValue<bool>() != true)
            throw new InvalidOperationException("The installed Windows runtime does not support C# development playback.");
        var key = Guid.NewGuid().ToString("N");
        var stage = Path.Combine(parent, $".poima-development-pending-{key}");
        var checkpoint = Path.Combine(stage, "checkpoint");
        var leaf = Path.GetFileName(project.Root);
        if (leaf.Length > 100) leaf = "Poima Game";
        var destination = Path.Combine(parent, $"{leaf} - C# Development Build {key[..8]}");
        Directory.CreateDirectory(stage);
        try
        {
            var captured = await ProjectFiles.Command(cancellation, "checkpoint", project.Manifest,
                "--output", checkpoint).ConfigureAwait(false);
            var snapshot = await ProjectFiles.Open(captured.GetProperty("source_manifest").GetString()!, cancellation)
                .ConfigureAwait(false);
            tested.RequireScene(snapshot);
            agentSource?.RequireCurrent(snapshot);
            var game = Path.Combine(stage, "Game");
            await ProjectFiles.Command(cancellation, "build", snapshot.Manifest, "--output", game,
                "--runtime", runtime).ConfigureAwait(false);
            if (tested.InputProfileSha256 is { } testedInput &&
                WindowsManagedPreview.Hash(Path.Combine(game, "content", "default.poima-input.json")) != testedInput)
                throw new InvalidDataException("The exported input profile differs from the tested preview.");
            Directory.Delete(checkpoint, recursive: true);

            var managed = Directory.CreateDirectory(Path.Combine(stage, "Managed")).FullName;
            var assembly = Path.Combine(managed, "ProjectGameplay.dll");
            File.Copy(tested.Build.Assembly, assembly);
            if (WindowsManagedPreview.Hash(assembly) != tested.Build.Sha256)
                throw new InvalidDataException("The compiled C# preview changed. Build and play it again.");
            using (var image = File.OpenRead(assembly))
            using (var pe = new PEReader(image))
                foreach (var entry in pe.ReadDebugDirectory())
                {
                    if (entry.Type == DebugDirectoryEntryType.EmbeddedPortablePdb ||
                        (entry.Type == DebugDirectoryEntryType.CodeView &&
                            HasLocalDebugPath(pe.ReadCodeViewDebugDirectoryData(entry).Path)))
                        throw new InvalidDataException("The C# assembly contains local debug paths. Disable debug symbols and build and play it again.");
                }
            var bridge = new JsonObject();
            foreach (var name in BridgeFiles)
            {
                var installed = Path.Combine(AppContext.BaseDirectory, "gameplay", name);
                var copy = Path.Combine(managed, name);
                File.Copy(installed, copy);
                bridge[name] = WindowsManagedPreview.Hash(copy);
            }

            var document = new JsonObject
            {
                ["format"] = "poima.development-preview", ["version"] = 1, ["project_id"] = project.ProjectId,
                ["revision"] = project.Revision, ["source_manifest_sha256"] = project.ManifestSha256,
                ["source_world_sha256"] = project.WorldSha256, ["input_profile_sha256"] = tested.InputProfileSha256,
                ["assembly_sha256"] = tested.Build.Sha256,
                ["scene_bundle_sha256"] = WindowsManagedPreview.Hash(Path.Combine(game, "game.json")),
                ["player_sha256"] = WindowsManagedPreview.Hash(Path.Combine(game, "runtime", "bin", "poima.exe")), ["bridge"] = bridge
            };
            await File.WriteAllTextAsync(Path.Combine(stage, "development-preview.json"), document.ToJsonString(), cancellation)
                .ConfigureAwait(false);
            await using var script = typeof(DevelopmentPreviewExport).Assembly
                .GetManifestResourceStream("Poima.DevelopmentPreviewPlayer.ps1")
                ?? throw new InvalidDataException("The packaged development player script is missing.");
            await using (var file = new FileStream(Path.Combine(stage, "Play.ps1"), FileMode.CreateNew))
                await script.CopyToAsync(file, cancellation).ConfigureAwait(false);
            await File.WriteAllTextAsync(Path.Combine(stage, "Play.cmd"), """
                @echo off
                "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0Play.ps1" %*
                if errorlevel 1 (
                    pause
                    exit /b 1
                )
                """, cancellation).ConfigureAwait(false);
            await File.WriteAllTextAsync(Path.Combine(stage, "Read me.txt"), """
                Poima C# development build

                Open Play.cmd to play. Copy the entire folder when sharing or moving it.
                Requires Windows x64, the x64 .NET 10 Runtime and a Vulkan graphics driver.
                No C++ tools, .NET SDK or Poima installation is needed on the receiving PC.

                This development build runs the packaged C# code with your Windows
                account permissions. Play builds you trust. Each launch starts a fresh
                session. Continue to use Creator's Export build for a standalone release.
                """, cancellation).ConfigureAwait(false);
            var current = await ProjectFiles.Open(project.Manifest, cancellation).ConfigureAwait(false);
            tested.RequireScene(current);
            tested.Build.HumanSource?.RequireCurrent();
            agentSource?.RequireCurrent(current);
            RequireStarterOutput(tested.Build);
            cancellation.ThrowIfCancellationRequested();
            Directory.Move(stage, destination);
            return destination;
        }
        finally
        {
            if (Directory.Exists(stage)) WindowsManagedPreview.Retire(stage);
        }
    }
}
