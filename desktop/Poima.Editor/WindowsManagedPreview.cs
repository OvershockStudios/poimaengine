// SPDX-License-Identifier: Apache-2.0
using System.Security.Cryptography;
using System.Text.Json.Nodes;
using Poima.AgentHost;

namespace Poima.Editor;

internal sealed record WindowsManagedPreview(string Directory, string Assembly, string Sha256)
{
    internal const string GameType = "ProjectGameplay.Game";
    internal const string StarterProject = "gameplay-src/Game.csproj";
    private const int BuildTimeoutMilliseconds = 120_000;
    internal ManagedPreviewInputs? HumanSource { get; init; }

    internal static async Task<WindowsManagedPreview> CompileAsync(ProjectLocation project, string dotnet,
        CancellationToken cancellation)
    {
        var projectFile = Path.GetFullPath(StarterProject, project.Root);
        RequireRegularPath(projectFile);
        RequireRegularPath(dotnet);
        var package = AppContext.BaseDirectory;
        var authoring = Path.Combine(package, "authoring");
        var sdk = Path.Combine(authoring, "sdk", "Poima.Gameplay.dll");
        RequireRegularPath(sdk);
        using var sourceGuard = new ManagedPreviewInputGuard(project.Root);
        var scratch = System.IO.Directory.CreateTempSubdirectory("poima-managed-preview-").FullName;
        try
        {
            var environment = WindowsGameplayTools.ExportEnvironment();
            environment["PATH"] = $"{Path.GetDirectoryName(dotnet)};{environment["PATH"]}";
            environment["PoimaAuthoringRoot"] = authoring;
            environment["DOTNET_ROOT"] = Path.GetDirectoryName(dotnet)!;
            environment["DOTNET_CLI_HOME"] = scratch;
            environment["DOTNET_NOLOGO"] = "1";
            environment["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1";
            environment["DOTNET_GENERATE_ASPNET_CERTIFICATE"] = "false";
            var output = Path.Combine(scratch, "build");
            using var deadline = new CancellationTokenSource(TimeSpan.FromMilliseconds(BuildTimeoutMilliseconds + 30_000));
            await using var owner = new AgentRpcProcess(Path.Combine(package, "poima.exe"),
                ["world", Path.Combine(scratch, "compiler.json")], project.Root,
                requireJsonRpcVersion: true, environment: environment);
            async Task<JsonNode> Call(string method, JsonObject parameters)
            {
                try
                {
                    return await owner.RequestAsync(method, parameters, deadline.Token).ConfigureAwait(false)
                        ?? throw new InvalidDataException("Poima returned an empty managed compilation result.");
                }
                catch (AgentExchangeException error) when (deadline.IsCancellationRequested)
                {
                    throw new TimeoutException("The C# preview compiler did not respond in time.", error);
                }
                catch (AgentExchangeException error)
                {
                    var detail = owner.DiagnosticTail.Trim();
                    throw new InvalidOperationException(detail.Length == 0 ? error.Message : detail, error);
                }
            }

            cancellation.ThrowIfCancellationRequested();
            var accepted = await Call("development.compile", new()
            {
                ["request_id"] = EditorModel.NewId(), ["executable"] = dotnet, ["project"] = projectFile,
                ["output"] = output, ["configuration"] = "Debug", ["timeout_ms"] = BuildTimeoutMilliseconds
            }).ConfigureAwait(false);
            var job = accepted["job_id"] ?? throw new InvalidDataException("Poima did not return a managed compilation job.");
            JsonNode snapshot;
            var cancelled = false;
            while (true)
            {
                if (cancellation.IsCancellationRequested && !cancelled)
                {
                    await Call("development.cancel", new() { ["job_id"] = job.DeepClone() }).ConfigureAwait(false);
                    cancelled = true;
                }
                snapshot = await Call("development.inspect", new() { ["job_id"] = job.DeepClone(), ["include_output"] = false })
                    .ConfigureAwait(false);
                if (snapshot["terminal"]!.GetValue<bool>()) break;
                await Task.Delay(250).ConfigureAwait(false);
            }
            cancellation.ThrowIfCancellationRequested();
            sourceGuard.RequireCurrent();
            if (snapshot["state"]?.GetValue<string>() != "succeeded")
            {
                var feedback = await Call("development.diagnostics", new() { ["job_id"] = job.DeepClone(), ["limit"] = 8 })
                    .ConfigureAwait(false);
                var terminal = await Call("development.inspect", new() { ["job_id"] = job.DeepClone() }).ConfigureAwait(false);
                throw new InvalidOperationException(WindowsGameplayBuildCheck.DescribeFailure(terminal, feedback, "C# preview build"));
            }

            var assembly = Path.Combine(output, "managed", "ProjectGameplay.dll");
            var copiedSdk = Path.Combine(output, "managed", "Poima.Gameplay.dll");
            RequireRegularPath(assembly);
            RequireRegularPath(copiedSdk);
            if (Hash(copiedSdk) != Hash(sdk))
                throw new InvalidDataException("The compiled game did not copy the installed Poima gameplay SDK.");
            return new(scratch, assembly, Hash(assembly)) { HumanSource = sourceGuard.Inputs };
        }
        catch
        {
            Retire(scratch);
            throw;
        }
    }

    internal JsonObject ConfigureRequest(JsonNode generation) => new()
    {
        ["request_id"] = EditorModel.NewId(), ["expected_generation"] = generation.DeepClone(),
        ["profile"] = new JsonObject
        {
            ["hostfxr"] = Path.Combine(AppContext.BaseDirectory, "hostfxr.dll"),
            ["bridge"] = Path.Combine(AppContext.BaseDirectory, "gameplay", "Poima.ManagedBridge.dll"),
            ["assembly"] = Assembly, ["type"] = GameType, ["values"] = new JsonObject()
        }
    };

    internal static string Hash(string path)
    {
        using var stream = File.OpenRead(path);
        return Convert.ToHexStringLower(SHA256.HashData(stream));
    }

    internal static void Retire(string path)
    {
        try { System.IO.Directory.Delete(path, recursive: true); }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException) { }
    }

    private static void RequireRegularPath(string file)
    {
        if (!File.Exists(file))
            throw new FileNotFoundException("The installed SDK or gameplay source is missing.", file);
        for (string? path = file; path is not null; path = Path.GetDirectoryName(path))
            if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
                throw new InvalidOperationException("The C# preview build requires ordinary project and tool paths.");
    }
}
