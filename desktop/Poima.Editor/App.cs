// SPDX-License-Identifier: Apache-2.0
using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Styling;
using Avalonia.Themes.Simple;
using Avalonia.Threading;
using Dock.Avalonia.Themes.Simple;
using System.Diagnostics;
using System.Text.Json;
using System.Text.Json.Nodes;
using System.Reflection;
using Avalonia.Platform;
using Avalonia.Media;

namespace Poima.Editor;

public sealed class App : Application
{
    public override void Initialize()
    {
        RequestedThemeVariant = ThemeVariant.Dark;
        Styles.Add(new SimpleTheme()); Styles.Add(new DockSimpleTheme());
    }
    public override void OnFrameworkInitializationCompleted()
    {
        if (ApplicationLifetime is IClassicDesktopStyleApplicationLifetime desktop)
        {
            desktop.ShutdownMode = ShutdownMode.OnMainWindowClose;
            if (Program.KeptPlayback is { } playback)
            {
                desktop.ShutdownMode = ShutdownMode.OnExplicitShutdown;
                var player = new KeptManagedPreviewWindow(playback.Project, playback.Build, Program.Options!);
                player.Closed += (_, _) =>
                {
                    try { player.Dispose(); }
                    catch (Exception failure)
                    {
                        Console.Error.WriteLine(failure.Message);
                        desktop.Shutdown(4);
                        return;
                    }
                    if (player.Failure is { } message) Console.Error.WriteLine(message);
                    else if (!player.Presented) Console.WriteLine(KeptPlaybackOwner.CancelledSignal);
                    desktop.Shutdown(player.Failure is null ? 0 : 4);
                };
                desktop.MainWindow = player;
            }
            else if (Program.CreatorProject is { } project)
            {
                var creator = new CreatorWindow(project, Program.Options!);
                creator.Opened += (_, _) => new CreatorRecentProjects(
                    Program.Options!.HomeProjectsDirectory ?? LauncherWindow.DefaultProjectsDirectory).Remember(project);
                desktop.MainWindow = creator;
            }
            else if (Program.Options is { } options) OpenEditor(desktop, options);
            else
            {
                var projectsDirectory = Program.ProjectsDirectory ?? LauncherWindow.DefaultProjectsDirectory;
                var recentProjects = new CreatorRecentProjects(projectsDirectory);
                var launcher = new LauncherWindow(async (selected, advanced, created) =>
                {
                    var previous = desktop.MainWindow!;
                    var launch = LaunchOptions.Parse([selected.World], selected) with
                    {
                        DevelopmentProfiles = Program.LauncherDevelopmentProfiles,
                        HomeProjectsDirectory = Program.ProjectsDirectory,
                        SoftwareUi = Program.LauncherSoftwareUi
                    };
                    launch = await WindowsGameplayTools.ConfigureAsync(launch, selected);
                    if (!previous.IsVisible) return;
                    if (advanced) OpenEditor(desktop, launch);
                    else desktop.MainWindow = new CreatorWindow(selected, launch, beginInterview: created);
                    desktop.MainWindow!.Show();
                    recentProjects.Remember(selected);
                    previous.Close();
                }, projectsDirectory, recentProjects);
                desktop.MainWindow = launcher;
            }
        }
        base.OnFrameworkInitializationCompleted();
    }

    private static void OpenEditor(IClassicDesktopStyleApplicationLifetime desktop, LaunchOptions options)
    {
        // The cohosted gameplay bridge routes game Console output to stderr.
        // Preserve the editor's report channel before any game can load.
        var reportOutput = Console.Out;
        var script = new DesktopScript(options.Script, options.Frames);
        var host = new NativeHost(options.World, options.Endpoint, options.Gpu, options.Samples, options.ActiveDevelopmentProfiles);
        MainWindow window;
        try { window = new MainWindow(host, options.Layout, options.ProjectRoot); }
        catch { host.Dispose(); throw; }
        desktop.MainWindow = window;
        var timer = new DispatcherTimer { Interval = TimeSpan.FromMilliseconds(33) };
        var frames = 0; var closingPumps = 0; var watch = Stopwatch.StartNew();
        var renderScaling = window.RenderScaling;
        var previousTime = watch.Elapsed.TotalSeconds;
        timer.Tick += (_, _) =>
        {
            renderScaling = window.RenderScaling;
            if (!window.ClosingPending) window.Game.ValidateCapture();
            host.Pump();
            if (window.ClosingPending)
            {
                ++closingPumps; window.CompleteCloseWhenReady(); return;
            }
            var now = watch.Elapsed.TotalSeconds; window.Navigation.Tick(now-previousTime); window.Game.Tick(); previousTime = now;
            script.Tick(frames, window); ++frames;
            if (script.Error != null || (options.Frames > 0 && frames >= options.Frames)) window.CloseQualification();
        };
        window.Opened += (_, _) => timer.Start();
        desktop.Exit += (_, exit) =>
        {
            timer.Stop();
            try
            {
                var state = host.Call("desktop.inspect");
                var failure = script.Error ?? (script.Completed ? host.LastError : "Qualification ended before all scripted actions completed.");
                if (failure != null) exit.ApplicationExitCode = 4;
                var report = new JsonObject { ["success"] = failure == null, ["error"] = failure,
                    ["frontend"] = "Avalonia 12.1.3 / Dock 12.1.0.6", ["ui_backend_requested"] = options.SoftwareUi ? "software" : "Vulkan, software fallback",
                    ["ui_backend_actual"] = PlatformGraphicsType() ?? "software",
                    ["font_resolved"] = FontManager.Current.TryGetGlyphTypeface(new Typeface(window.FontFamily), out var glyphs) ? glyphs.FamilyName : null,
                    ["render_scaling"] = renderScaling, ["base_font_dip"] = window.FontSize,
                    ["elapsed_ms"] = watch.Elapsed.TotalMilliseconds, ["pump_frames"] = frames, ["shutdown_pumps"] = closingPumps,
                    ["audio_draft"] = window.Audio.Inspect(),
                    ["private_bytes"] = Process.GetCurrentProcess().PrivateMemorySize64, ["state"] = state,
                    ["world"] = options.World, ["endpoint"] = options.Endpoint,
                    ["navigation"] = window.Navigation.Inspect(), ["game_input"] = window.Game.Inspect(), ["layout_file"] = window.LayoutPath, ["layout_error"] = window.LayoutError,
                    ["actions"] = script.Results.DeepClone(), ["draft"] = window.InspectDraft(),
                    ["limitations"] = new JsonArray("Prototype: physical IME/accessibility and full Unity parity are not qualified.") };
                if (options.Report != null)
                {
                    using var stream = new FileStream(options.Report, FileMode.CreateNew, FileAccess.Write, FileShare.None);
                    using var writer = new StreamWriter(stream); writer.Write(report.ToJsonString(new JsonSerializerOptions { WriteIndented = true }));
                }
                reportOutput.WriteLine(report.ToJsonString()); reportOutput.Flush();
            }
            catch (Exception error)
            {
                exit.ApplicationExitCode = 4;
                Console.Error.WriteLine(error);
            }
            finally { host.Dispose(); }
        };
    }
    private static string? PlatformGraphicsType()
    {
        // Diagnostic only: Avalonia's locator is not part of our engine protocol.
        var locator = typeof(AvaloniaObject).Assembly.GetType("Avalonia.AvaloniaLocator");
        var resolver = locator?.GetProperty("Current", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static)?.GetValue(null);
        return resolver?.GetType().GetMethod("GetService", [typeof(Type)])?.Invoke(resolver, [typeof(IPlatformGraphics)])?.GetType().FullName;
    }
}
