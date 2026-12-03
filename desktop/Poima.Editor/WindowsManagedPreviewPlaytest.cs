// SPDX-License-Identifier: Apache-2.0
using System.Security.Cryptography;
using System.Text.Json.Nodes;
using Poima.AgentHost;

namespace Poima.Editor;

internal sealed record ManagedPreviewIdentity(string ProjectId, long Revision, string ManifestSha256,
    string WorldSha256, string SourceSha256)
{
    internal JsonObject BuildReceipt(string assemblySha256) => new()
    {
        ["state"] = "built", ["source_sha256"] = SourceSha256, ["assembly_sha256"] = assemblySha256,
        ["project_id"] = ProjectId, ["revision"] = Revision, ["manifest_sha256"] = ManifestSha256,
        ["world_sha256"] = WorldSha256, ["playtest"] = "not_run"
    };

    public void RequireCurrent(ProjectLocation project)
    {
        if (project.ProjectId != ProjectId || project.Revision != Revision ||
            project.ManifestSha256 != ManifestSha256 || project.WorldSha256 != WorldSha256)
            throw new InvalidOperationException("The project changed after the C# preview was built. Build it again.");
        if (ManagedPreviewSource.Read(project.Root, recoverInterrupted: false).Sha256 != SourceSha256)
            throw new InvalidOperationException("The starter C# source changed after the preview was built. Build it again.");
    }
}

internal static class WindowsManagedPreviewPlaytest
{
    internal static async Task<JsonObject> RunAsync(string manifest, WindowsManagedPreview preview, ManagedPreviewIdentity identity,
        string dotnet, ManagedPreviewRequest request, CancellationToken cancellation)
    {
        if (request.ExpectedAssemblySha256 != preview.Sha256)
            throw new InvalidOperationException("The requested C# preview is no longer selected. Build it again.");
        cancellation.ThrowIfCancellationRequested();
        var scratch = Directory.CreateTempSubdirectory("poima-preview-playtest-").FullName;
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        deadline.CancelAfter(TimeSpan.FromSeconds(45));
        try
        {
            // Pin the selected image before awaiting I/O. Creator can close or
            // choose a different compiled preview without changing this copy.
            var assembly = Path.Combine(scratch, "ProjectGameplay.dll");
            using (var prepared = File.OpenRead(preview.Assembly))
            {
                if (prepared.Length is < 1 or > 64 * 1024 * 1024)
                    throw new InvalidDataException("The prepared C# assembly exceeds the runtime image bounds.");
                using var destination = new FileStream(assembly, FileMode.CreateNew, FileAccess.Write, FileShare.None);
                prepared.CopyTo(destination);
            }
            using var image = File.OpenRead(assembly);
            if (Convert.ToHexStringLower(SHA256.HashData(image)) != preview.Sha256)
                throw new InvalidDataException("The prepared C# game assembly changed. Build it again.");

            var current = await ProjectFiles.Open(manifest, deadline.Token).ConfigureAwait(false);
            identity.RequireCurrent(current);
            var captured = await ProjectFiles.Command(deadline.Token, "checkpoint", manifest, "--output",
                Path.Combine(scratch, "checkpoint")).ConfigureAwait(false);
            var snapshot = await ProjectFiles.Open(captured.GetProperty("source_manifest").GetString()!, deadline.Token)
                .ConfigureAwait(false);
            identity.RequireCurrent(snapshot);
            var inputProfileSha256 = ProjectFiles.InputProfileDigest(snapshot);
            identity.RequireCurrent(await ProjectFiles.Open(manifest, deadline.Token).ConfigureAwait(false));
            var controller = snapshot.Controller ?? throw new InvalidOperationException("The saved project has no player controller.");

            var package = AppContext.BaseDirectory;
            var environment = WindowsGameplayTools.ExportEnvironment();
            environment["TEMP"] = environment["TMP"] = scratch;
            await using var owner = new AgentRpcProcess(Path.Combine(package, "poima.exe"),
                ["world", "--project", snapshot.Manifest], scratch, requireJsonRpcVersion: true, environment: environment);
            async Task<JsonNode> Call(string method, JsonObject parameters) =>
                await owner.RequestAsync(method, parameters, deadline.Token).ConfigureAwait(false)
                ?? throw new InvalidDataException("Poima returned an empty headless playtest result.");

            var session = EditorModel.NewId();
            await Call("runtime.start", new() { ["session_id"] = session, ["revision"] = snapshot.Revision }).ConfigureAwait(false);
            var loaded = await Call("runtime.gameplay.load", new()
            {
                ["session_id"] = session, ["request_id"] = EditorModel.NewId(), ["expected_tick"] = 0,
                ["expected_revision"] = 0, ["expected_structure_revision"] = 0,
                ["hostfxr"] = InstalledHostFxr(dotnet),
                ["bridge"] = Path.Combine(package, "gameplay", "Poima.ManagedBridge.dll"),
                ["assembly"] = assembly, ["type"] = WindowsManagedPreview.GameType
            }).ConfigureAwait(false);
            var module = loaded["module"];
            RequireSelectedModule(module, preview.Sha256);
            var initial = module!["values"]!.DeepClone();
            var playerBefore = await ObservePlayerAsync(Call, session, controller, 0, loaded).ConfigureAwait(false);
            var tick = 0;
            var boundaries = new JsonArray();
            foreach (var step in request.Steps!)
            {
                var advanced = await Call("runtime.step", new()
                {
                    ["session_id"] = session, ["request_id"] = EditorModel.NewId(),
                    ["expected_tick"] = tick, ["ticks"] = step.Ticks,
                    ["inputs"] = new JsonArray(new JsonObject
                    {
                        ["entity"] = controller, ["move"] = new JsonArray(step.MoveX, step.MoveY), ["use"] = step.Use
                    })
                }).ConfigureAwait(false);
                tick += step.Ticks;
                if (advanced["tick"]?.GetValue<int>() != tick)
                    throw new InvalidDataException("The headless runtime did not advance the requested ticks.");
                boundaries.Add(tick);
            }

            var final = await Call("runtime.gameplay.inspect", new()
            {
                ["session_id"] = session, ["tick"] = tick, ["include_schema"] = true
            }).ConfigureAwait(false);
            RequireSelectedModule(final["module"], preview.Sha256);
            var playerAfter = await ObservePlayerAsync(Call, session, controller, tick, final).ConfigureAwait(false);
            await Call("runtime.stop", new() { ["session_id"] = session }).ConfigureAwait(false);
            return new()
            {
                ["state"] = "completed", ["mode"] = "headless", ["project_id"] = snapshot.ProjectId,
                ["revision"] = snapshot.Revision, ["manifest_sha256"] = snapshot.ManifestSha256,
                ["world_sha256"] = snapshot.WorldSha256, ["source_sha256"] = identity.SourceSha256,
                ["input_profile_sha256"] = inputProfileSha256,
                ["assembly_sha256"] = preview.Sha256, ["ticks"] = tick, ["step_end_ticks"] = boundaries,
                ["initial_values"] = initial, ["observed_values"] = final["module"]!["values"]!.DeepClone(),
                ["initial_player"] = playerBefore, ["observed_player"] = playerAfter
            };
        }
        catch (Exception error) when (!cancellation.IsCancellationRequested && deadline.IsCancellationRequested &&
            error is OperationCanceledException or AgentExchangeException)
        {
            throw new TimeoutException("The headless C# preview playtest timed out.", error);
        }
        finally { WindowsManagedPreview.Retire(scratch); }
    }

    private static async Task<JsonObject> ObservePlayerAsync(Func<string, JsonObject, Task<JsonNode>> call,
        string session, string controller, int tick, JsonNode gameplay)
    {
        var structure = gameplay["structure_revision"]?.GetValue<long>()
            ?? throw new InvalidDataException("The native runtime did not report a structure revision.");
        var observation = new JsonObject
        {
            ["entity"] = controller, ["tick"] = tick, ["structure_revision"] = structure
        };
        JsonNode player;
        try
        {
            player = await call("runtime.entity", new()
            {
                ["session_id"] = session, ["id"] = controller, ["tick"] = tick, ["structure_revision"] = structure
            }).ConfigureAwait(false);
        }
        catch (AgentRpcException error) when (error.Error["code"]?.GetValue<int>() == -32004)
        {
            observation["state"] = "absent";
            observation["position"] = null;
            return observation;
        }

        if (player["id"]?.GetValue<string>() != controller || player["tick"]?.GetValue<int>() != tick ||
            player["structure_revision"]?.GetValue<long>() != structure ||
            player["world_matrix"] is not JsonArray { Count: 16 } transform)
            throw new InvalidDataException("The native runtime returned a different player observation.");
        observation["state"] = "present";
        observation["position"] = new JsonArray(transform[12]!.DeepClone(), transform[13]!.DeepClone(), transform[14]!.DeepClone());
        return observation;
    }

    private static void RequireSelectedModule(JsonNode? module, string sha256)
    {
        if (module?["backend"]?.GetValue<string>() != "coreclr" ||
            module["assembly_sha256"]?.GetValue<string>() != sha256 || module["values"] is not JsonObject)
            throw new InvalidDataException("The headless runtime did not observe the selected C# preview.");
    }

    private static string InstalledHostFxr(string dotnet)
    {
        var hostRoot = Path.Combine(Path.GetDirectoryName(dotnet)!, "host", "fxr");
        var chosen = Directory.EnumerateDirectories(hostRoot)
            .Select(path => (Path: Path.Combine(path, "hostfxr.dll"),
                Version: Version.TryParse(Path.GetFileName(path), out var version) ? version : null))
            .Where(item => item.Version?.Major == 10 && File.Exists(item.Path))
            .OrderByDescending(item => item.Version).FirstOrDefault();
        return chosen.Path ?? throw new InvalidOperationException("The installed .NET 10 SDK host is unavailable.");
    }
}
