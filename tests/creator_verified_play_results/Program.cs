// SPDX-License-Identifier: Apache-2.0
using System.Text.Json;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Interactivity;
using Avalonia.Themes.Simple;
using Avalonia.Threading;
using Avalonia.VisualTree;
using Avalonia.X11;
using Poima.Editor;

CheckFailureText();
if (args is ["--formatter-only"]) return 0;

return AppBuilder.Configure<ResultsTrial>()
    .UsePlatformDetect()
    .With(new X11PlatformOptions { RenderingMode = [X11RenderingMode.Software] })
    .StartWithClassicDesktopLifetime(args);

static void CheckFailureText()
{
    Check("""{"observed":true,"actual_omitted":false,"actual":false}""", "Observed false.");
    Check("""{"observed":true,"actual_omitted":false,"actual":false,"expectation":{"operator":"equals","value":true,"value_omitted":false}}""",
        "Expected true. Observed false.");
    Check("""{"observed":false,"actual_omitted":false,"actual":null,"expectation":{"operator":"equals","value":null,"value_omitted":false}}""",
        "Expected null. No value was observed at the checked path.");
    Check("""{"observed":true,"actual_omitted":false,"actual":null,"expectation":{"operator":"equals","value":true,"value_omitted":false}}""",
        "Expected true. Observed null.");
    Check("""{"observed":true,"actual_omitted":false,"actual":3.8,"expectation":{"operator":"between","value":[0,2.5],"value_omitted":false}}""",
        "Expected a value from 0 to 2.5, inclusive. Observed 3.8.");
    Check("""{"observed":true,"actual_omitted":true,"actual":null,"expectation":{"operator":"equals","value":null,"value_omitted":true}}""",
        "Expected an exact value. See the check suite for the full value. The observed value was too large to show.");

    static void Check(string json, string expected)
    {
        using var document = JsonDocument.Parse(json);
        var actual = PlaytestCheckExplanation.Describe(document.RootElement);
        if (actual != expected)
            throw new InvalidOperationException($"Expected failure description '{expected}', got '{actual}'.");
    }
}

internal sealed class ResultsTrial : Application
{
    private const string WorkingBundle = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa";
    private const string FailedBundle = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb";
    private const long WorkingRevision = 1;
    private readonly string workingManifest = Path.Combine(Path.GetTempPath(), "signed-off", "game.json");
    private readonly JsonElement report = JsonSerializer.SerializeToElement(new
    {
        groups = new[] { new { name = "Walk forward", passed = false, checks = Array.Empty<object>() } }
    });

    public override void Initialize() => Styles.Add(new SimpleTheme());

    public override void OnFrameworkInitializationCompleted()
    {
        var desktop = (IClassicDesktopStyleApplicationLifetime)ApplicationLifetime!;
        var owner = new Window { Title = "Verified play selection test", Width = 320, Height = 180, ShowActivated = false };
        desktop.MainWindow = owner;
        owner.Opened += async (_, _) =>
        {
            try
            {
                await RunAsync(owner);
                desktop.Shutdown();
            }
            catch (Exception error)
            {
                Console.Error.WriteLine(error);
                desktop.Shutdown(1);
            }
        };
        base.OnFrameworkInitializationCompleted();
    }

    private async Task RunAsync(Window owner)
    {
        var latest = Receipt(WorkingBundle, workingManifest, WorkingRevision);
        var playerLaunches = 0;
        foreach (var change in new (string Name, JsonElement Receipt, bool CanPlay)[]
        {
            (Name: "unchanged", Receipt: latest, CanPlay: true),
            ("missing", JsonSerializer.SerializeToElement<object?>(null), false),
            ("new bundle", Receipt(FailedBundle, workingManifest, WorkingRevision), false),
            ("new manifest", Receipt(WorkingBundle, Path.Combine(Path.GetTempPath(), "newer", "game.json"), WorkingRevision), false),
            ("new revision at the same path with the same bundle SHA", Receipt(WorkingBundle, workingManifest, 2), false)
        })
        {
            var result = Dialog(canPlayEarlier: true);
            var selected = await ClickAsync(owner, result, "Play verified revision 1", () => latest = change.Receipt);
            Require(selected == PlaytestResultsWindow.Decision.Play, "Play selected the wrong outcome.");
            var launch = VerifiedPlaySelection.Matches(latest, workingManifest, WorkingBundle, WorkingRevision);
            Require(launch == change.CanPlay, $"Unexpected result for {change.Name}.");
            if (launch) playerLaunches++;
        }
        Require(playerLaunches == 1, "More than one selection reached the stand-in launcher.");

        Require(await ClickAsync(owner, Dialog(canPlayEarlier: true), "Restore revision 1 as copy") ==
            PlaytestResultsWindow.Decision.Restore, "Restore selected the wrong outcome.");
        Require(await ClickAsync(owner, Dialog(canPlayEarlier: true), "Done") ==
            PlaytestResultsWindow.Decision.None, "Done selected an operation.");
        var withoutKept = Dialog(canPlayEarlier: false);
        Require(await ClickAsync(owner, withoutKept, "Done", () =>
            Require(!Buttons(withoutKept).Any(button => Equals(button.Content, "Play verified revision 1")),
                "The modal offered play without a selectable verified build.")) == PlaytestResultsWindow.Decision.None,
            "Closing the modal without playback selected an operation.");

        Console.WriteLine(JsonSerializer.Serialize(new
        {
            passed = true,
            ui = "Avalonia native windows", exact_selection_reached_stand_in_launcher = playerLaunches,
            rejected = new[] { "missing", "bundle", "manifest", "revision" },
            restore_and_done_distinct = true
        }));
    }

    private PlaytestResultsWindow Dialog(bool canPlayEarlier)
    {
        var attempt = new PlaytestAttempt("", "", FailedBundle, 2, 0, 1,
            Passed: false, Retained: false, Checkpoint: null, Snapshot: null);
        return new PlaytestResultsWindow(attempt, report, canPlayEarlier ? WorkingBundle : null, WorkingRevision,
            canRestoreEarlier: canPlayEarlier, canPlayEarlier: canPlayEarlier) { ShowActivated = false };
    }

    private static async Task<PlaytestResultsWindow.Decision> ClickAsync(
        Window owner, PlaytestResultsWindow dialog, string label, Action? onOpen = null)
    {
        var selected = dialog.ShowDialog<PlaytestResultsWindow.Decision>(owner);
        try
        {
            await Dispatcher.UIThread.InvokeAsync(static () => { }, DispatcherPriority.Render);
            Require(dialog.IsVisible && dialog.TryGetPlatformHandle()?.Handle is IntPtr handle && handle != IntPtr.Zero,
                "The dialog did not open a platform window.");
            var button = Buttons(dialog).Single(button => Equals(button.Content, label));
            Require(button.IsEnabled && button.IsVisible, $"The dialog did not expose {label}.");
            onOpen?.Invoke();
            button.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
            return await selected.WaitAsync(TimeSpan.FromSeconds(5));
        }
        finally { if (dialog.IsVisible) dialog.Close(); }
    }

    private static IEnumerable<Button> Buttons(Window dialog) => dialog.GetVisualDescendants().OfType<Button>();

    private static JsonElement Receipt(string bundle, string manifest, long revision) =>
        JsonSerializer.SerializeToElement(new { bundle_sha256 = bundle, game_manifest = manifest, revision });

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }
}
