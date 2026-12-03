// SPDX-License-Identifier: Apache-2.0
using System.Text;
using System.Text.Json;

namespace Poima.Editor;

internal static class WindowsGameplayTools
{
    internal const string ProfileName = "creator";
    private static string PackageDirectory => AppContext.BaseDirectory;
    private static string Authoring => Path.Combine(PackageDirectory, "authoring");
    public static bool HasAuthoringPack => File.Exists(Path.Combine(Authoring, "authoring.json"));

    public static string? ReplayDiagnosticContext()
    {
        var python = Path.Combine(PackageDirectory, "publisher-python", "python.exe");
        var script = Path.Combine(PackageDirectory, "diagnostics", "reduce_game_check.py");
        var descriptor = Path.Combine(PackageDirectory, "diagnostics", "replay-diagnostics.json");
        if (!OperatingSystem.IsWindows() || !File.Exists(python) || !File.Exists(script) || !File.Exists(descriptor))
            return null;
        return $"To isolate a failed check, see the Poima game-verification guide, section Reduce a failed check for replay. " +
            $"The installed interpreter is `{python}`, the reducer is `{script}`, and its inventory is `{descriptor}`. " +
            "Use the original candidate's bundle, suite and report, and choose a new output directory. " +
            "Run this local command only with an authorized shell, or give the command to the creator.";
    }

    public static async Task<LaunchOptions> ConfigureAsync(LaunchOptions options, ProjectLocation project,
        WindowsBuildToolchain? detected = null)
    {
        if (!OperatingSystem.IsWindows() || options.DevelopmentProfiles is not null || !HasAuthoringPack)
            return options;
        try
        {
            var tools = detected;
            string? detectionError = null;
            try { tools ??= await WindowsBuildToolchain.DetectAsync(probeCppWithoutDotnet: false).ConfigureAwait(false); }
            catch (Exception error) when (IsSetupError(error)) { detectionError = error.Message; }
            var python = Path.Combine(PackageDirectory, "publisher-python", "python.exe");
            var parent = Path.GetDirectoryName(project.Root)
                ?? throw new InvalidOperationException("Move the project into its own folder before configuring builds.");
            var buildRoot = Path.Combine(parent, ".poima-build", project.ProjectId);
            var products = Directory.CreateDirectory(Path.Combine(buildRoot, "products")).FullName;
            var profile = new Dictionary<string, object>
            {
                ["name"] = ProfileName, ["project_root"] = project.Root, ["output_root"] = products,
                ["exporter"] = Path.Combine(ProjectFiles.PreviewRuntime, "bin", "poima.exe"),
                ["runtime_root"] = ProjectFiles.PreviewRuntime, ["target_rid"] = "win-x64"
            };
            SortedDictionary<string, string> environment;
            if (tools is { Dotnet: { } dotnet, Msvc: { } msvc, Sdk: { } sdk })
            {
                if (!File.Exists(python)) throw new InvalidOperationException("Extract the complete Windows creator preview.");
                profile["python"] = python;
                profile["publisher"] = Path.Combine(Authoring, "tools", "publish_native_gameplay.py");
                profile["dotnet"] = dotnet;
                profile["authoring_pack"] = Authoring;
                environment = BuildEnvironment(dotnet, msvc.VisualCpp, msvc.Compiler, msvc.Bin, sdk.Root, sdk.Version, buildRoot);
            }
            else
            {
                profile["precompiled_only"] = true;
                environment = ExportEnvironment();
            }
            profile["environment"] = environment.Select(pair => new[] { pair.Key, pair.Value }).ToArray();
            var document = JsonSerializer.Serialize(new { format = "poima.development-profiles", version = 1, profiles = new[] { profile } });
            var profilePath = Path.Combine(buildRoot, "profiles.json");
            var temporary = Path.Combine(buildRoot, $"profiles-{Guid.NewGuid():N}.pending");
            try
            {
                await File.WriteAllTextAsync(temporary, document, new UTF8Encoding(false)).ConfigureAwait(false);
                File.Move(temporary, profilePath, overwrite: true);
            }
            finally { if (File.Exists(temporary)) File.Delete(temporary); }

            var projectFile = Path.GetFileName(project.Manifest);
            var context = tools?.Ready == true ? $$"""
                Poima configured profile `{{ProfileName}}` for `{{projectFile}}`. Agree on the game brief before editing.
                For a managed starter preview, use poima_managed_preview if the creator granted C# preview access. Use the project profile and its separate permissions for Native AOT publishing.
                For build work, use `poima_reference` with guide `creator-gameplay` and the section that matches the task: `Write compiled C# gameplay`, `Publish and attach`, or `Check the playable build`. If that tool is absent, use `poima_call` with `world.reference`.
                Inspect the world and starter source before editing. Use the profile to publish, run checks, and retain a passing build for Play. A guide name alone lists its headings.
                """ : $$"""
                Poima configured profile `{{ProfileName}}` for `{{projectFile}}`. Agree on the game brief before editing.
                You can author scene content and gameplay checks, verify a standalone build, and retain it for Play.
                Use `poima_reference` with guide `creator-gameplay` and section `Check the playable build`.
                If the creator granted C# preview access, use poima_managed_preview to read, edit and build the starter C# file. The creator can use Play C# preview when the tool reports that it built successfully.
                Without that tool, the creator can use Build C# and play when the .NET SDK is available.
                Publishing for standalone distribution requires Set up gameplay builds.
                """;
            var canCompile = tools?.Ready == true;
            var status = tools switch
            {
                { Dotnet: null } => "Install the x64 .NET 10 SDK to compile C# gameplay.",
                not null => tools.Summary,
                _ => $"Couldn’t check installed gameplay build tools. {detectionError}"
            };
            if (!canCompile) status += " Scene editing, export, and verification are ready.";
            return options with { InstalledDevelopmentProfiles = profilePath, InstalledGameplayBuildToolsReady = canCompile,
                InstalledManagedPreviewSdk = tools?.Dotnet,
                GameplayToolStatus = status, GameplayToolContext = context };
        }
        catch (Exception error) when (IsSetupError(error))
        {
            return options with { GameplayToolStatus = error.Message };
        }
    }

    private static bool IsSetupError(Exception error) => error is IOException or UnauthorizedAccessException
        or InvalidOperationException or JsonException or System.ComponentModel.Win32Exception or TimeoutException;

    internal static SortedDictionary<string, string> ExportEnvironment()
    {
        var env = new SortedDictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        foreach (var name in new[] { "SystemRoot", "WINDIR", "SystemDrive", "COMSPEC", "OS", "USERPROFILE", "APPDATA",
                 "LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432", "PROGRAMDATA", "PROCESSOR_ARCHITECTURE" })
            if (Environment.GetEnvironmentVariable(name) is { Length: > 0 } value) env[name] = value;
        env["PATH"] = string.Join(';', Environment.SystemDirectory,
            Environment.GetFolderPath(Environment.SpecialFolder.Windows));
        env["TMP"] = env["TEMP"] = Path.GetTempPath();
        return env;
    }

    private static SortedDictionary<string, string> BuildEnvironment(string dotnet, string vc, string compiler,
        string compilerBin, string sdk, string sdkVersion, string buildRoot)
    {
        var env = ExportEnvironment();
        var sdkBin = Path.Combine(sdk, "bin", sdkVersion, "x64");
        var includes = Path.Combine(sdk, "Include", sdkVersion);
        var libraries = Path.Combine(sdk, "Lib", sdkVersion);
        var vcLib = Path.Combine(compiler, "lib", "x64");
        env["PATH"] = string.Join(';', compilerBin, sdkBin, Path.GetDirectoryName(dotnet)!, Environment.SystemDirectory,
            Environment.GetFolderPath(Environment.SpecialFolder.Windows));
        env["INCLUDE"] = string.Join(';', new[] { Path.Combine(compiler, "include") }.Concat(
            new[] { "ucrt", "shared", "um", "winrt", "cppwinrt" }.Select(name => Path.Combine(includes, name)).Where(Directory.Exists)));
        env["LIB"] = string.Join(';', vcLib, Path.Combine(libraries, "ucrt", "x64"), Path.Combine(libraries, "um", "x64"));
        env["LIBPATH"] = vcLib;
        env["VCINSTALLDIR"] = Path.TrimEndingDirectorySeparator(vc) + "\\";
        env["VCToolsInstallDir"] = Path.TrimEndingDirectorySeparator(compiler) + "\\";
        env["WindowsSdkDir"] = Path.TrimEndingDirectorySeparator(sdk) + "\\";
        env["WindowsSDKVersion"] = sdkVersion + "\\";
        env["WindowsSdkVerBinPath"] = Path.Combine(sdk, "bin", sdkVersion) + "\\";
        env["UniversalCRTSdkDir"] = env["WindowsSdkDir"];
        env["UCRTVersion"] = sdkVersion;
        env["VSCMD_ARG_TGT_ARCH"] = env["VSCMD_ARG_HOST_ARCH"] = "x64";
        env["DOTNET_CLI_HOME"] = Directory.CreateDirectory(Path.Combine(buildRoot, "dotnet-home")).FullName;
        env["NUGET_PACKAGES"] = Environment.GetEnvironmentVariable("NUGET_PACKAGES") is { Length: > 0 } packages && Path.IsPathFullyQualified(packages)
            ? packages : Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".nuget", "packages");
        env["DOTNET_NOLOGO"] = "1";
        env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1";
        return env;
    }
}
