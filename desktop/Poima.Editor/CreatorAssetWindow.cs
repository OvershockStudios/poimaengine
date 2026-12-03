// SPDX-License-Identifier: Apache-2.0
using System.Collections.ObjectModel;
using System.Text;
using System.Text.Json;
using System.Text.Json.Nodes;
using Avalonia;
using Avalonia.Automation;
using Avalonia.Controls;
using Avalonia.Layout;
using Avalonia.Media;
using Avalonia.Platform.Storage;
using Avalonia.Threading;

namespace Poima.Editor;

internal sealed record CreatorAsset(string Name, string Id, string Kind)
{
    public string Description => Kind switch { "model" => "3D model", "audio" => "audio clip", _ => "image" };
    public override string ToString() => $"{Name} ({Description})";
}

internal sealed class CreatorAssetWindow : Window
{
    private sealed record SourceKind(string Label, string Kind, string Method, string[] Patterns,
        string? ColorSpace = null, bool GeometryOnly = false)
    {
        public override string ToString() => Label;
    }

    private static readonly SourceKind[] SourceKinds =
    [
        new("3D models", "model", "asset.import", ["*.gltf", "*.glb", "*.fbx"]),
        new("FBX geometry", "model", "asset.import", ["*.fbx"], GeometryOnly: true),
        new("Color textures", "image", "asset.image.import", ["*.png", "*.jpg", "*.jpeg"], "srgb"),
        new("Data textures", "image", "asset.image.import", ["*.png", "*.jpg", "*.jpeg"], "linear"),
        new("WAV audio", "audio", "asset.audio.import", ["*.wav"])
    ];

    private readonly NativeHost host;
    private readonly ObservableCollection<CreatorAsset> imported = [];
    private readonly ComboBox kind = new() { ItemsSource = SourceKinds, SelectedIndex = 0 };
    private readonly ListBox assets = new() { SelectionMode = SelectionMode.Multiple };
    private readonly TextBlock status = new() { TextWrapping = TextWrapping.Wrap };
    private readonly Button pick = new() { Content = "Choose files…" };
    private readonly Button use = new() { Content = "Add to chat draft" };
    private readonly Button refresh = new() { Content = "Refresh" };
    private readonly Button more = new() { Content = "Load more" };
    private readonly TextBox search = new() { PlaceholderText = "Search assets by name", MaxLength = 128 };
    private readonly DispatcherTimer searchTimer = new() { Interval = TimeSpan.FromMilliseconds(200) };
    private CancellationTokenSource? activeRead;
    private Task readCancellation = Task.CompletedTask;
    private string activeName = "";
    private string? nextPage;
    private int queryGeneration;
    private bool busy, closed, reading, pendingReset;

    public CreatorAssetWindow(NativeHost host)
    {
        this.host = host;
        Title = "Import assets";
        Width = 580; Height = 430; MinWidth = 420; MinHeight = 350;
        WindowStartupLocation = WindowStartupLocation.CenterOwner;
        FontFamily = new FontFamily("avares://Poima.Editor/Assets#Inter");
        FontSize = 14; UseLayoutRounding = true;
        Background = EditorTheme.Brush("#19191C");
        Foreground = EditorTheme.Brush("#F2EDEE");
        use.Background = EditorTheme.Brush("#722F37");
        use.Foreground = EditorTheme.Brush("#F7E8EB");
        status.Foreground = EditorTheme.Brush("#B4ACB2");
        assets.ItemsSource = imported;
        AutomationProperties.SetName(kind, "Asset type");
        AutomationProperties.SetName(assets, "Imported assets");
        AutomationProperties.SetName(search, "Search assets by name");
        AutomationProperties.SetAutomationId(search, "creator-asset-search");
        search.TextChanged += (_, _) => QueueSearch();
        searchTimer.Tick += (_, _) =>
        {
            searchTimer.Stop();
            RequestPage(reset: true);
        };
        AutomationProperties.SetAutomationId(status, "creator-import-status");
        assets.ContainerPrepared += (_, args) =>
        {
            if (args.Container is ListBoxItem { Content: CreatorAsset asset })
            {
                AutomationProperties.SetName(args.Container, asset.ToString());
                AutomationProperties.SetHelpText(args.Container, asset.Id);
                ToolTip.SetTip(args.Container, asset.Id);
            }
        };
        pick.Click += async (_, _) => await PickAsync();
        Opened += (_, _) => RequestPage(reset: true);
        refresh.Click += (_, _) => RequestPage(reset: true);
        more.Click += (_, _) => RequestPage(reset: false);
        assets.SelectionChanged += (_, _) => UpdateControls();
        use.Click += (_, _) =>
        {
            if (!busy && assets.SelectedItems?.OfType<CreatorAsset>().ToArray() is { Length: > 0 } selected) Close(selected);
        };
        var done = new Button { Content = "Done", IsCancel = true };
        done.Click += (_, _) => Close();
        Closed += (_, _) =>
        {
            closed = true;
            searchTimer.Stop();
            CancelRead();
        };

        var layout = new Grid { RowDefinitions = new RowDefinitions("Auto,Auto,*,Auto,Auto"), RowSpacing = 12, Margin = new Thickness(20) };
        layout.Children.Add(new WrapPanel { ItemSpacing = 8, LineSpacing = 6, Children = { kind, pick, refresh, more } });
        Grid.SetRow(search, 1); layout.Children.Add(search);
        Grid.SetRow(assets, 2); layout.Children.Add(assets);
        var messages = new ScrollViewer { Content = status, MaxHeight = 96 };
        Grid.SetRow(messages, 3); layout.Children.Add(messages);
        var actions = new WrapPanel { ItemSpacing = 8, HorizontalAlignment = HorizontalAlignment.Right, Children = { use, done } };
        Grid.SetRow(actions, 4); layout.Children.Add(actions);
        Content = layout;
        UpdateControls();
    }

    private void QueueSearch()
    {
        var current = search.Text?.Trim() ?? "";
        if (current == activeName) return;
        activeName = current;
        ++queryGeneration;
        CancelRead();
        pendingReset = false;
        nextPage = null;
        imported.Clear();
        searchTimer.Stop();
        status.Text = "Searching assets…";
        searchTimer.Start();
        UpdateControls();
    }

    private void RequestPage(bool reset)
    {
        if (busy || closed) return;
        if (reset)
        {
            ++queryGeneration;
            CancelRead();
            searchTimer.Stop();
            nextPage = null;
            pendingReset = true;
            status.Text = "Searching assets…";
        }
        if (reading || (!reset && nextPage is null))
        {
            UpdateControls();
            return;
        }
        _ = ReadPageAsync(reset);
    }

    private async Task ReadPageAsync(bool reset)
    {
        reading = true;
        pendingReset = false;
        var generation = queryGeneration;
        UpdateControls();
        try
        {
            var result = await FetchPageAsync(reset ? null : nextPage);
            if (closed || generation != queryGeneration) return;
            ApplyPage(result, reset);
        }
        catch (Exception error)
        {
            if (!closed && generation == queryGeneration) status.Text = error.Message;
        }
        finally
        {
            reading = false;
            if (!closed)
            {
                if (pendingReset) _ = ReadPageAsync(reset: true);
                else UpdateControls();
            }
        }
    }

    private void CancelRead()
    {
        if (activeRead is { IsCancellationRequested: false } request)
            readCancellation = request.CancelAsync();
    }

    private async Task<JsonElement> FetchPageAsync(string? after)
    {
        if (Encoding.UTF8.GetByteCount(activeName) > 128)
            throw new ArgumentException("Shorten the asset search to 128 UTF-8 bytes.");
        using var request = new CancellationTokenSource();
        activeRead = request;
        readCancellation = Task.CompletedTask;
        try
        {
            return await ProjectFiles.ReadAssetCatalogAsync(host.WorldPath, activeName.Length == 0 ? null : activeName,
                after, request.Token);
        }
        finally
        {
            try { await readCancellation; }
            finally { activeRead = null; }
        }
    }

    private void ApplyPage(JsonElement result, bool reset)
    {
        var entries = result.GetProperty("entries").EnumerateArray().Select(value =>
        {
            var id = value.GetProperty("asset").GetString()!;
            return new CreatorAsset(value.GetProperty("label").GetString() ?? id[..12], id, value.GetProperty("kind").GetString()!);
        }).ToArray();
        nextPage = result.GetProperty("next_after").GetString();
        if (reset) imported.Clear();
        foreach (var entry in entries) Include(entry);
        status.Text = imported.Count > 0 ? "Select assets to add to your chat draft."
            : activeName.Length > 0 ? "No assets match this name."
            : "Choose local files to use in this project.";
    }

    private CreatorAsset Include(CreatorAsset entry)
    {
        // An import can name an asset already present on the page.
        var existing = imported.FirstOrDefault(asset => asset.Id == entry.Id && asset.Kind == entry.Kind);
        if (existing is null) imported.Add(entry);
        else if (existing != entry) imported[imported.IndexOf(existing)] = entry;
        return entry;
    }

    private async Task PickAsync()
    {
        if (busy || reading || searchTimer.IsEnabled || kind.SelectedItem is not SourceKind selected) return;
        busy = true;
        UpdateControls();
        try
        {
            var files = await StorageProvider.OpenFilePickerAsync(new FilePickerOpenOptions
            {
                Title = "Choose assets", AllowMultiple = true,
                FileTypeFilter = [new FilePickerFileType(selected.Label) { Patterns = selected.Patterns }]
            });
            var failures = new List<string>();
            var added = new List<CreatorAsset>();
            foreach (var file in files)
            {
                status.Text = $"Importing {file.Name}…";
                await Dispatcher.Yield();
                if (closed) return;
                try
                {
                    var path = file.TryGetLocalPath() ?? throw new InvalidOperationException("Choose a local file.");
                    var request = new JsonObject { ["source"] = path };
                    if (selected.ColorSpace is { } color) request["color_space"] = color;
                    if (selected.GeometryOnly) request["fbx_geometry_only"] = true;
                    var id = host.Call(selected.Method, request)["asset"]?.GetValue<string>()
                        ?? throw new InvalidOperationException("Poima did not return a cooked asset ID.");
                    var name = selected.ColorSpace switch
                    {
                        "srgb" => $"{file.Name} (sRGB)", "linear" => $"{file.Name} (linear)", _ => file.Name
                    };
                    try
                    {
                        name = host.Call("asset.label", new() { ["asset"] = id, ["kind"] = selected.Kind, ["label"] = name })
                            ["label"]!.GetValue<string>();
                    }
                    catch (Exception error) { failures.Add($"{file.Name} imported. Couldn’t save its name. {error.Message}"); }
                    var asset = new CreatorAsset(name, id, selected.Kind);
                    if (!added.Contains(asset)) added.Add(asset);
                }
                catch (Exception error) { failures.Add($"{file.Name} — {error.Message}"); }
            }
            if (closed || files.Count == 0) return;
            if (added.Count > 0 && activeName.Length != 0)
            {
                activeName = "";
                search.Text = "";
                try
                {
                    var result = await FetchPageAsync(null);
                    if (closed) return;
                    ApplyPage(result, reset: true);
                }
                catch (Exception error) when (!closed) { failures.Add(error.Message); }
                if (closed) return;
            }
            foreach (var asset in added) Include(asset);
            assets.SelectedItems?.Clear();
            foreach (var asset in added) assets.SelectedItems?.Add(asset);
            status.Text = failures.Count == 0 ? "Files are ready to use in this project." : string.Join('\n', failures);
        }
        catch (Exception error) { if (!closed) status.Text = error.Message; }
        finally
        {
            busy = false;
            if (!closed) UpdateControls();
        }
    }

    private void UpdateControls()
    {
        kind.IsEnabled = assets.IsEnabled = search.IsEnabled = !busy;
        pick.IsEnabled = !busy && !reading && !searchTimer.IsEnabled;
        refresh.IsEnabled = !busy;
        more.IsVisible = nextPage is not null;
        more.IsEnabled = !busy && !reading && nextPage is not null;
        use.IsEnabled = !busy && assets.SelectedItems?.Count > 0;
    }
}
