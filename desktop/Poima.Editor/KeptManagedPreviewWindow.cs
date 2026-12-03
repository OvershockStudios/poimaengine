// SPDX-License-Identifier: Apache-2.0
using Avalonia;
using Avalonia.Automation;
using Avalonia.Controls;
using Avalonia.Layout;
using Avalonia.Threading;

namespace Poima.Editor;

internal sealed class KeptManagedPreviewWindow : Window, IDisposable
{
    internal const string PresentedSignal = "poima-kept-frame-presented";

    private readonly NativeHost host;
    private readonly EditorModel model;
    private readonly GameInput input;
    private readonly DispatcherTimer clock = new() { Interval = TimeSpan.FromMilliseconds(33) };
    private readonly Border viewport = new();
    private readonly TextBlock status = new() { VerticalAlignment = VerticalAlignment.Center };
    private readonly string session = EditorModel.NewId();
    private readonly string identity;
    private bool presented, disposed;

    internal string? Failure { get; private set; }

    internal KeptManagedPreviewWindow(ProjectLocation snapshot, WindowsManagedPreview build, LaunchOptions options)
    {
        Title = snapshot.Name + " — Kept C# build";
        Width = 1024;
        Height = 720;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        identity = $"Kept C# revision {snapshot.Revision} ({build.Sha256[..12]})";
        status.Text = identity + " · Waiting for the first game frame…";
        AutomationProperties.SetAutomationId(status, "kept-play-status");
        var stop = new Button { Content = "Stop" };
        stop.Click += (_, _) => Close();
        var toolbar = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 12,
            Margin = new Thickness(10), Children = { stop, status } };
        var layout = new Grid { RowDefinitions = new RowDefinitions("Auto,*"), Children = { toolbar, viewport } };
        Grid.SetRow(viewport, 1);
        Content = layout;
        host = new NativeHost(snapshot.World, "poima-kept-" + EditorModel.NewId(), options.Gpu, options.Samples);
        try
        {
            model = new EditorModel(host);
            input = new GameInput(model);
            input.Error += message => status.Text = identity + " · " + message;
            model.SetGameCamera(snapshot.Camera);
            input.SelectProfile(snapshot.InputProfile is { } profile ? Path.GetFullPath(profile, snapshot.Root) : null);
            var current = host.Call("desktop.gameplay.inspect");
            var configured = host.Call("desktop.gameplay.configure", build.ConfigureRequest(current["generation"]!));
            host.Call("desktop.play.start", new() { ["session_id"] = session, ["revision"] = snapshot.Revision,
                ["paused"] = true, ["expected_gameplay_generation"] = configured["generation"]!.DeepClone() });
            var loaded = host.Call("runtime.gameplay.inspect", new() { ["session_id"] = session,
                ["tick"] = 0, ["include_schema"] = true });
            if (loaded["module"]?["backend"]?.GetValue<string>() != "coreclr" ||
                loaded["module"]?["assembly_sha256"]?.GetValue<string>() != build.Sha256)
                throw new InvalidDataException("The runtime did not load the kept C# assembly.");
            var audio = host.Call("desktop.audio.inspect");
            if (audio["config"]?["enabled"]?.GetValue<bool>() != snapshot.Audio)
                host.Call("desktop.audio.configure", new() { ["request_id"] = EditorModel.NewId(),
                    ["expected_generation"] = audio["generation"]!.DeepClone(), ["enabled"] = snapshot.Audio,
                    ["muted"] = audio["config"]!["muted"]!.DeepClone(), ["volume"] = audio["config"]!["volume"]!.DeepClone() });
            viewport.Child = new VulkanView(host, "game", input);
            clock.Tick += (_, _) => Pump();
            Opened += (_, _) => clock.Start();
        }
        catch { host.Dispose(); throw; }
    }

    private void Pump()
    {
        try
        {
            input.ValidateCapture();
            host.Pump();
            if (host.ViewError("game") is { } error) throw new InvalidOperationException(error);
            if (presented || host.State["views"]?["game"]?["presented_tick"] is null) return;
            host.Call("desktop.play.resume", new() { ["session_id"] = session });
            presented = true;
            status.Text = identity + " · Playing. Click to take control. Press Esc to release the mouse.";
            Console.WriteLine(PresentedSignal);
        }
        catch (Exception failure)
        {
            Failure = "Couldn’t play the kept C# build. " + failure.Message;
            Close();
        }
    }

    public void Dispose()
    {
        if (disposed) return;
        disposed = true;
        clock.Stop();
        try
        {
            input.Release();
            viewport.Child = null;
            host.Call("desktop.play.stop", new() { ["session_id"] = session });
        }
        finally
        {
            model.Dispose();
            host.Dispose();
        }
    }
}
