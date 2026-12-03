// SPDX-License-Identifier: Apache-2.0
using Avalonia;
using System.Text.Json.Nodes;

namespace Poima.Editor;

internal sealed record LaunchOptions(string World, string Endpoint, int Gpu, uint Samples, int Frames, string? Report,
    bool SoftwareUi, string? Script, string? Layout, string? ProjectRoot, string? DevelopmentProfiles)
{
    public string? HomeProjectsDirectory { get; init; }
    public string? InstalledDevelopmentProfiles { get; init; }
    public bool InstalledGameplayBuildToolsReady { get; init; }
    public string? InstalledManagedPreviewSdk { get; init; }
    public string? GameplayToolStatus { get; init; }
    public string? GameplayToolContext { get; init; }
    public string? ActiveDevelopmentProfiles => DevelopmentProfiles ?? InstalledDevelopmentProfiles;
    public static LaunchOptions Parse(string[] args, ProjectLocation? project = null, bool creatorStartup = false)
    {
        if (args.Length == 0 || args[0].StartsWith("--"))
            throw new ArgumentException("Use: Poima.Editor <project.poimaproject | project.json | world.json> [--endpoint name] [--gpu N] [--samples 1|4] [--frames N] [--report new.json] [--script actions.json] [--software-ui] [--layout preferences.json] [--development-profiles profiles.json]");
        if (project is null && ProjectFiles.IsManifest(args[0]))
            project = ProjectFiles.Open(args[0]).GetAwaiter().GetResult();
        var world = project?.World ?? Path.GetFullPath(args[0]);
        var endpoint = project?.Endpoint ?? "poima-desktop";
        var gpu = -1; uint samples = 4; var frames = 0;
        string? report = null, script = null, layout = null, developmentProfiles = null, homeProjects = null;
        var software = false; var seen = new HashSet<string>();
        for (var i = 1; i < args.Length; i++)
        {
            var key = args[i]; if (!seen.Add(key)) throw new ArgumentException("Repeated option: " + key);
            if (key == "--software-ui") { software = true; continue; }
            if (++i >= args.Length) throw new ArgumentException("Missing value: " + key);
            var value = args[i];
            switch (key)
            {
                case "--endpoint": endpoint = value; break;
                case "--gpu": gpu = int.Parse(value); if (gpu is < 0 or > 4095) throw new ArgumentException("GPU must be 0..4095."); break;
                case "--samples": samples = uint.Parse(value); if (samples is not (1 or 4)) throw new ArgumentException("Samples must be 1 or 4."); break;
                case "--frames": frames = int.Parse(value); if (frames is < 1 or > 36000) throw new ArgumentException("Frames must be 1..36000."); break;
                case "--report": report = Path.GetFullPath(value); break;
                case "--script": script = Path.GetFullPath(value); break;
                case "--layout": layout = Path.GetFullPath(value); break;
                case "--development-profiles": developmentProfiles = ProfilePath(value); break;
                case "--projects" when creatorStartup: homeProjects = Path.GetFullPath(value); break;
                default: throw new ArgumentException("Unknown option: " + key);
            }
        }
        if (!Directory.Exists(Path.GetDirectoryName(world))) throw new ArgumentException("World parent directory must exist.");
        if (endpoint.Length is < 1 or > 64 || endpoint.Any(c => !char.IsAsciiLetterOrDigit(c) && c != '_' && c != '-'))
            throw new ArgumentException("Endpoint must contain 1..64 ASCII letters, digits, '_' or '-'.");
        if (report != null)
        {
            if (File.Exists(report) || Directory.Exists(report) || !Directory.Exists(Path.GetDirectoryName(report)))
                throw new ArgumentException("Report requires a new file in an existing directory.");
            var parent = (project?.Root ?? Path.GetDirectoryName(world)!) + Path.DirectorySeparatorChar;
            if (report.StartsWith(parent, StringComparison.OrdinalIgnoreCase)) throw new ArgumentException("Report must be outside the project directory.");
        }
        if (script != null && (frames == 0 || !File.Exists(script)))
            throw new ArgumentException("A qualification script needs an existing file and an explicit --frames limit.");
        return new(world, endpoint, gpu, samples, frames, report, software, script, layout, project?.Root, developmentProfiles)
        { HomeProjectsDirectory = homeProjects };
    }

    internal static string ProfilePath(string value)
    {
        if (string.IsNullOrWhiteSpace(value) || value.StartsWith("--", StringComparison.Ordinal))
            throw new ArgumentException("Supply a development profile file path.");
        var path = Path.GetFullPath(value);
        if (!File.Exists(path)) throw new ArgumentException("The development profile file does not exist.");
        return path;
    }
}

internal static class Program
{
    public static LaunchOptions? Options { get; private set; }
    internal static (ProjectLocation Project, WindowsManagedPreview Build)? KeptPlayback { get; private set; }
    internal static ProjectLocation? CreatorProject { get; private set; }
    internal static string? ProjectsDirectory { get; private set; }
    internal static string? LauncherDevelopmentProfiles { get; private set; }
    internal static bool LauncherSoftwareUi { get; private set; }
    [STAThread]
    public static int Main(string[] args)
    {
        try
        {
            if (!OperatingSystem.IsWindows()) throw new PlatformNotSupportedException("This desktop prototype currently targets Windows.");
            if (args.Length != 0 && args[0] == "--starter-preview")
                return StarterPreviewCli.RunAsync(args[1..]).GetAwaiter().GetResult();
            if (args is ["--kept-playback", var manifest, var manifestSha256, var worldSha256, var assemblySha256, var inputSha256, ..])
            {
                WindowsVulkanLoader.RequireSystemLoader();
                var snapshot = ProjectFiles.Open(manifest).GetAwaiter().GetResult();
                var stage = Path.GetDirectoryName(snapshot.Root)!;
                var assembly = Path.Combine(stage, "ProjectGameplay.dll");
                if (snapshot.ManifestSha256 != manifestSha256 || snapshot.WorldSha256 != worldSha256 ||
                    (ProjectFiles.InputProfileDigest(snapshot) ?? "-") != inputSha256 || WindowsManagedPreview.Hash(assembly) != assemblySha256)
                    throw new InvalidDataException("The prepared kept C# build changed.");
                Options = LaunchOptions.Parse([manifest, .. args[6..]], snapshot);
                KeptPlayback = (snapshot, new WindowsManagedPreview(stage, assembly, assemblySha256));
            }
            else if (args.Length != 0 && args[0] is "--projects" or "--development-profiles" or "--software-ui")
            {
                for (var i = 0; i < args.Length;)
                {
                    var option = args[i++];
                    if (option == "--software-ui" && !LauncherSoftwareUi)
                    {
                        LauncherSoftwareUi = true;
                        continue;
                    }
                    if (i >= args.Length) throw new ArgumentException("Missing value or repeated launcher option: " + option);
                    var value = args[i++];
                    switch (option)
                    {
                        case "--projects" when ProjectsDirectory is null:
                            ProjectsDirectory = Path.GetFullPath(value); break;
                        case "--development-profiles" when LauncherDevelopmentProfiles is null:
                            LauncherDevelopmentProfiles = LaunchOptions.ProfilePath(value); break;
                        default: throw new ArgumentException("Unknown or repeated launcher option: " + option);
                    }
                }
            }
            else if (args.Length >= 2 && args[0] == "--creator")
            {
                WindowsVulkanLoader.RequireSystemLoader();
                CreatorProject = ProjectFiles.Open(args[1]).GetAwaiter().GetResult();
                Options = LaunchOptions.Parse(args[1..], CreatorProject, creatorStartup: true);
                if (Options.Script is not null || Options.Report is not null || Options.Frames != 0 || Options.Layout is not null)
                    throw new ArgumentException("Creator startup accepts --endpoint, --gpu, --samples, --software-ui, --projects and --development-profiles.");
                Options = WindowsGameplayTools.ConfigureAsync(Options, CreatorProject).GetAwaiter().GetResult();
            }
            else if (args.Length != 0)
            {
                // Manifest parsing inspects the project with the native executable.
                var opensProject = ProjectFiles.IsManifest(args[0]);
                if (opensProject) WindowsVulkanLoader.RequireSystemLoader();
                Options = LaunchOptions.Parse(args);
                if (!opensProject) WindowsVulkanLoader.RequireSystemLoader();
            }
            return AppBuilder.Configure<App>().UsePlatformDetect()
                .With(new Win32PlatformOptions { RenderingMode = (Options?.SoftwareUi ?? LauncherSoftwareUi)
                    ? [Win32RenderingMode.Software] : [Win32RenderingMode.Vulkan, Win32RenderingMode.Software] })
                .LogToTrace().StartWithClassicDesktopLifetime(args);
        }
        catch (Exception error)
        {
            Console.Error.WriteLine(args.FirstOrDefault() == "--kept-playback" ? error.Message : error.ToString());
            if (error is VulkanLoaderUnavailable loaderFailure &&
                !args.Any(arg => arg is "--report" or "--frames"))
                WindowsVulkanLoader.ShowStartupFailure(loaderFailure);
            if (Options?.Report is string path)
                try { using var stream = new FileStream(path, FileMode.CreateNew, FileAccess.Write, FileShare.None);
                    using var writer = new StreamWriter(stream); writer.Write(new JsonObject { ["success"] = false, ["error"] = error.ToString() }.ToJsonString()); }
                catch (IOException) { }
            return 4;
        }
    }
}
