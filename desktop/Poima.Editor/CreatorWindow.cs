// SPDX-License-Identifier: Apache-2.0
using System.Diagnostics;
using System.Globalization;
using System.Text.Json;
using System.Text.Json.Nodes;
using Avalonia;
using Avalonia.Automation;
using Avalonia.Controls;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Controls.Templates;
using Avalonia.Layout;
using Avalonia.Markup.Xaml.Styling;
using Avalonia.Media;
using Avalonia.Platform.Storage;
using Avalonia.Threading;
using Poima.AgentHost;

namespace Poima.Editor;

internal sealed class CreatorWindow : Window
{
    private readonly ProjectLocation project;
    private readonly LaunchOptions options;
    private readonly NativeHost host;
    private readonly EditorModel model;
    private readonly GameInput game;
    private readonly AgentChat chat;
    private readonly DispatcherTimer timer = new() { Interval = TimeSpan.FromMilliseconds(33) };
    private readonly Button play = new() { Content = "Play" }, stop = new() { Content = "Stop" };
    private readonly Button export = new() { Content = "Export build" };
    private readonly Button playVerified = new() { Content = "Play verified build", IsVisible = false };
    private readonly Button showExport = new() { Content = "Open build folder", IsVisible = false };
    private readonly Button shareExport = new() { Content = "Save game ZIP", IsVisible = false };
    private readonly Button showSharedZip = new() { IsVisible = false };
    private readonly Button checkWithoutGraphics = new() { Content = "Check game without graphics", IsVisible = false };
    private readonly Button showChecks = new() { Content = "View playtest results", IsVisible = false };
    private readonly Button keepTestedBuild = new() { Content = "Keep tested build", IsVisible = false };
    private readonly Button buildHistory = new() { Content = "Build history", IsVisible = false };
    private readonly Button restore = new() { Content = "Restore verified project as copy", IsVisible = false };
    private readonly Button openRecovered = new() { Content = "Open recovered project", IsVisible = false };
    private readonly Button playAgentPreview = new() { Content = "Play C# preview", IsVisible = false };
    private readonly Button managedPreview = new() { Content = "Build C# and play", IsVisible = false };
    private WindowsManagedPreview? compiledPreview;
    private TestedDevelopmentPreview? activeDevelopmentPreview, testedDevelopmentPreview;
    private readonly Button exportDevelopment = new() { Content = "Export C# development build", IsVisible = false };
    private readonly Button showDevelopment = new() { Content = "Open C# development build", IsVisible = false };
    private string? developmentFolder;
    private string? keptManagedRecovery;
    private readonly Button keepManaged = new() { Content = "Keep tested C# preview", IsVisible = false };
    private readonly Button playKeptBuild = new() { Content = "Play kept build", IsVisible = false };
    private readonly Button restoreManaged = new() { Content = "Recover kept C# copy", IsVisible = false };
    private ManagedPreviewIdentity? agentManagedPreviewSource;
    private string? observedStarterSourceSha256;
    private bool SupportsAgentManagedPreview => options is
        { InstalledManagedPreviewSdk: not null, DevelopmentProfiles: null } &&
        File.Exists(Path.Combine(project.Root, WindowsManagedPreview.StarterProject)) && ManagedPreviewSource.CanEdit(project);

    private readonly Button setupBuilds = new() { Content = "Set up gameplay builds", IsVisible = false };
    private bool CanOfferBuildSetup => OperatingSystem.IsWindows() && WindowsGameplayTools.HasAuthoringPack &&
        options.DevelopmentProfiles is null && !options.InstalledGameplayBuildToolsReady;
    private string? ApprovedBuildGuidance => !CanOfferBuildSetup || options.InstalledDevelopmentProfiles is null ? null :
        options.InstalledManagedPreviewSdk is null
            ? "You can edit scenes, play, and verify built-in gameplay now. Choose Set up gameplay builds to add C# compilation."
            : File.Exists(Path.Combine(project.Root, WindowsManagedPreview.StarterProject))
                ? "You can edit scenes, play, and verify built-in gameplay now. Use Build C# and play for a local preview. Choose Set up gameplay builds to publish C# in a standalone game."
                : "You can edit scenes, play, and verify built-in gameplay now. Choose Set up gameplay builds to publish C# in a standalone game.";

    private readonly Button projectSettings = new() { Content = EditorIcons.Make("settings") };
    private readonly Button importAssets = new() { Content = "Import assets…" };
    private readonly Button reviewSpecialists = new() { Content = "Specialist reviews" };
    private readonly Button addBuildWorker = new() { Content = "Add build worker" };
    private readonly Button reviewDrafts = new() { Content = "Review worker scenes", IsVisible = false };
    private readonly Button newWorkerRound = new() { Content = "Start new worker round", IsVisible = false };
    private readonly Button showCombined = new() { Content = "Combined game checks", IsVisible = false };
    private readonly Button reviewProposal = new() { Content = "Review proposed build", IsVisible = false };
    private readonly Button playCombined = new() { Content = "Play combined game", IsVisible = false };
    private readonly Button earlierCombined = new() { Content = "Earlier combined games", IsVisible = false };
    private readonly Button openCombined = new() { Content = "Open combined project as copy", IsVisible = false };
    private readonly TextBlock status = new() { TextWrapping = TextWrapping.Wrap };
    private readonly TextBlock verifiedPlayStatus = new() { TextWrapping = TextWrapping.Wrap, IsVisible = false };
    private readonly Border viewport = new() { Background = EditorTheme.Brush("#190F14"), ClipToBounds = true };
    private readonly StackPanel emptyPreview = new()
    {
        Spacing = 12, HorizontalAlignment = HorizontalAlignment.Center, VerticalAlignment = VerticalAlignment.Center,
        IsHitTestVisible = false
    };
    private bool starting, waitingForPreviewFrame, playingKept, exporting, closeRequested, verifiedPlayActive, closing, allowClose;
    private bool canCheckAfterPreviewFailure;
    private bool agentWasBusy, toolsReadyForReopen, ownerDisposed;
    private (ProjectLocation Project, LaunchOptions Options)? reopen;
    private string? exportedFolder, verifiedCheckpoint, verifiedBundleHash, recoveredManifest;
    private VerifiedPlayback? verifiedPlayback;
    private string? sharedZip, shareNotice, recoveryNotice;
    private PlaytestAttempt? latestAttempt;
    private CreatorBuildTeam.CombinedCheck? combinedCheck, verifiedCombined;
    private string workDescription = "";
    private long exportedRevision;
    private Task? agentShutdown;
    private readonly TabControl conversations = new()
    {
        ItemsPanel = new FuncTemplate<Panel?>(() => new WrapPanel { ItemSpacing = 4, LineSpacing = 2 })
    };
    private readonly Grid conversationArea = new() { RowDefinitions = new RowDefinitions("*,Auto") };
    private readonly CreatorBriefStore brief;
    private string? verifiedBriefHash;
    private readonly StackPanel conversationActions = new();
    private CreatorReviews? specialistReviews;
    private CreatorBuildTeam? buildTeam;
    private CancellationTokenSource? checking, checkingVerifiedPlay;
    private string? previewSession, error;

    public CreatorWindow(ProjectLocation project, LaunchOptions options, AgentChat.Draft? draft = null, bool beginInterview = false)
    {
        this.project = project;
        this.options = options;
        Title = project.Name + " — Poima Creator";
        Width = 1180; Height = 760; MinWidth = 760; MinHeight = 560;
        WindowStartupLocation = WindowStartupLocation.CenterScreen;
        FontFamily = new FontFamily("avares://Poima.Editor/Assets#Inter");
        FontSize = 14;
        UseLayoutRounding = true;
        Background = EditorTheme.Brush("#211016");
        Foreground = EditorTheme.Brush("#F7E8EB");
        Styles.Add(new StyleInclude(new Uri("avares://Poima.Editor/"))
        { Source = new Uri("avares://Poima.Editor/Themes/CreatorControls.axaml") });
        host = new NativeHost(project.World, options.Endpoint, options.Gpu, options.Samples, options.ActiveDevelopmentProfiles);
        try
        {
            model = new EditorModel(host);
            game = new GameInput(model);
            game.Error += message => { error = message; UpdateControls(); };
            var conversations = new CreatorConversationStore(project.Manifest, project.ProjectId);
            brief = new CreatorBriefStore(project.Root, conversations.FilePath, beginInterview);
            chat = new AgentChat(project.Root, host.Endpoint, creator: true,
                gameplayToolStatus: options.GameplayToolStatus, gameplayToolContext: options.GameplayToolContext,
                conversationStore: conversations, coordinateWorkers: CoordinateWorkersAsync,
                brief: brief, readPlanningRevision: () => host.Call("world.inspect")["revision"]!.GetValue<long>(),
                managedPreview: SupportsAgentManagedPreview ? HandleManagedPreviewAsync : null,
                approvedBuildGuidance: ApprovedBuildGuidance);
            if (draft is not null) chat.RestoreDraft(draft);
            Content = BuildContent();
        }
        catch { host.Dispose(); throw; }
        timer.Tick += (_, _) => Pump();
        Opened += async (_, _) =>
        {
            UpdateControls();
            timer.Start();
            await ProjectWork("Restoring the workspace…", async () =>
            {
                using var cancellation = new CancellationTokenSource();
                checking = cancellation;
                try
                {
                    if (Path.GetDirectoryName(project.Root) is not null && Directory.Exists(HistoryDirectory()))
                        await LoadLatestVerification(cancellation.Token);
                    keptManagedRecovery = ManagedPreviewRecovery.Latest(project);
                    if (!closeRequested)
                    {
                        var recovered = await ManagedPreviewRecovery.LoadPreparedAsync(project, cancellation.Token);
                        if (recovered is { } ready)
                        {
                            if (closeRequested) WindowsManagedPreview.Retire(ready.Preview.Build.Directory);
                            else
                            {
                                compiledPreview = ready.Preview.Build;
                                testedDevelopmentPreview = ready.Preview;
                                agentManagedPreviewSource = ready.Identity;
                                observedStarterSourceSha256 = ready.Identity.SourceSha256;
                                shareNotice = $"Recovered C# preview ({ready.Preview.Build.Sha256[..12]}). Choose Play C# preview.";
                            }
                        }
                    }
                }
                finally
                {
                    if (!closeRequested)
                        (combinedCheck, verifiedCombined) = await BuildTeam().RestoreAsync(cancellation.Token);
                }
            });
            if (!closing && SupportsAgentManagedPreview)
            {
                try { ManagedPreviewSource.Recover(project.Root); }
                catch (Exception failure) when (failure is IOException or UnauthorizedAccessException or InvalidOperationException)
                {
                    error = failure.Message;
                    UpdateControls();
                }
            }
        };
        play.Click += async (_, _) => await PlayAsync();
        playAgentPreview.Click += async (_, _) =>
        {
            if (agentManagedPreviewSource is not null && compiledPreview is { } candidate) await PlayAsync(candidate);
        };
        managedPreview.IsVisible = options.InstalledManagedPreviewSdk is not null &&
            File.Exists(Path.Combine(project.Root, WindowsManagedPreview.StarterProject));
        ToolTip.SetTip(managedPreview, "Compile the gameplay source in this project and run it in the local preview. Build targets run as your user.");
        managedPreview.Click += async (_, _) => await BuildAndPlayAsync();
        stop.Click += (_, _) => ExecuteStop();
        export.Click += async (_, _) => await ExportAsync();
        checkWithoutGraphics.Click += async (_, _) => await ExportAsync(requireVerification: true);
        playVerified.Click += async (_, _) => await PlayVerifiedAsync();
        showExport.Click += (_, _) => OpenExportItem(exportedFolder, Directory.Exists);
        shareExport.Click += async (_, _) => await ShareVerifiedAsync();
        showSharedZip.Click += (_, _) => RevealSharedZip();
        exportDevelopment.Click += async (_, _) => await ExportDevelopmentAsync();
        keepManaged.Click += async (_, _) => await KeepManagedAsync();
        playKeptBuild.Click += async (_, _) => await PlayKeptBuildAsync();
        restoreManaged.Click += async (_, _) => await RestoreManagedAsync();
        showDevelopment.Click += (_, _) => OpenExportItem(developmentFolder, Directory.Exists);
        showChecks.Click += async (_, _) => await ShowPlaytestResultsAsync();
        keepTestedBuild.Click += async (_, _) => await KeepTestedBuildAsync();
        buildHistory.Click += async (_, _) => await ShowBuildHistoryAsync();
        restore.Click += async (_, _) => await RestoreVerifiedAsync();
        openRecovered.Click += (_, _) => OpenRecoveredProject();
        importAssets.Click += async (_, _) => await ImportAssetsAsync();
        reviewSpecialists.Click += (_, _) => OpenSpecialistReviews();
        addBuildWorker.Click += async (_, _) => await AddBuildWorkerAsync();
        reviewDrafts.Click += async (_, _) => await ReviewDraftsAsync();
        newWorkerRound.Click += async (_, _) =>
        {
            if (!newWorkerRound.IsEnabled || buildTeam is not { } team) return;
            await ProjectWork("Starting a new worker round…", async () =>
            {
                await team.StartRoundAsync();
                combinedCheck = verifiedCombined = null;
            });
        };
        showCombined.Click += async (_, _) => await ShowCombinedChecksAsync();
        reviewProposal.Click += async (_, _) => await ReviewProposalAsync();
        playCombined.Click += async (_, _) => await PlayCombinedAsync();
        earlierCombined.Click += async (_, _) => await ShowEarlierCombinedAsync();
        openCombined.Click += async (_, _) => await OpenCombinedAsync();
        projectSettings.Click += async (_, _) => await OpenProjectSettingsAsync();
        AutomationProperties.SetName(projectSettings, "Project settings");
        ToolTip.SetTip(projectSettings, "Project settings");
        ToolTip.SetTip(reviewSpecialists, "Connect the main Codex chat to open independent scene reviews.");
        ToolTip.SetTip(addBuildWorker, "Give a Codex worker its own editable draft.");
        setupBuilds.IsVisible = CanOfferBuildSetup;
        setupBuilds.Click += async (_, _) =>
        {
            if (toolsReadyForReopen)
            {
                (ProjectLocation Project, LaunchOptions Options)? configured = null;
                await ProjectWork("Preparing the gameplay build tools…", async () =>
                {
                    var current = await OpenCurrentProject();
                    var launch = await WindowsGameplayTools.ConfigureAsync(options, current);
                    if (!launch.InstalledGameplayBuildToolsReady &&
                        (options.InstalledManagedPreviewSdk is not null || launch.InstalledManagedPreviewSdk is null))
                        throw new InvalidOperationException(launch.GameplayToolStatus ?? "Poima could not set up gameplay builds.");
                    configured = (current, launch);
                });
                if (configured is null || closing || !IsVisible) return;
                reopen = configured;
                Close();
                if (!closing) reopen = null;
            }
            else if (await new GameplaySetupWindow(allowManagedPreview: options.InstalledManagedPreviewSdk is null).ShowDialog<bool>(this))
            {
                toolsReadyForReopen = true;
                setupBuilds.Content = "Reopen with build tools";
                chat.ShowApprovedBuildGuidance("Choose Reopen with build tools to activate them and keep your approved brief.");
                error = "Reopen to activate the installed tools and keep your draft.";
                UpdateControls();
            }
        };
        Closing += (_, args) =>
        {
            if (allowClose) return;
            args.Cancel = true;
            if (closing) return;
            if (exporting || verifiedPlayActive)
            {
                closeRequested = true;
                checking?.Cancel();
                checkingVerifiedPlay?.Cancel();
                UpdateControls();
                return;
            }
            try
            {
                game.Release();
                host.Call("desktop.close.begin");
                closing = true;
                host.RefreshState();
                viewport.Child = null;
                agentShutdown = Task.WhenAll(chat.CloseAsync(), specialistReviews?.RetireAsync() ?? Task.CompletedTask,
                    buildTeam?.RetireAsync() ?? Task.CompletedTask);
            }
            catch (Exception failure) { error = failure.Message; }
            UpdateControls();
        };
        Closed += (_, _) => DisposeOwner();
    }

    private void DisposeOwner()
    {
        if (ownerDisposed) return;
        ownerDisposed = true;
        timer.Stop();
        model.Dispose();
        host.Dispose();
        if (compiledPreview is not null) WindowsManagedPreview.Retire(compiledPreview.Directory);
    }

    private void OpenWithBuildTools(ProjectLocation current, LaunchOptions configured, AgentChat.Draft draft)
    {
        CreatorWindow? replacement = null;
        try
        {
            if (Application.Current?.ApplicationLifetime is not IClassicDesktopStyleApplicationLifetime desktop ||
                desktop.MainWindow != this)
                throw new InvalidOperationException("The creator workspace is no longer active.");
            replacement = new CreatorWindow(current, configured, draft);
            replacement.Show();
            desktop.MainWindow = replacement;
        }
        catch (Exception failure)
        {
            replacement?.DisposeOwner();
            var retry = new Button { Content = "Retry opening the project" };
            retry.Click += (_, _) => OpenWithBuildTools(current, configured, draft);
            Content = new StackPanel { Margin = new Thickness(26), Spacing = 12, Children =
                {
                    new TextBlock { Text = "Couldn’t reopen the project. " + failure.Message, TextWrapping = TextWrapping.Wrap },
                    new TextBox { Text = draft.Text, IsReadOnly = true, AcceptsReturn = true, TextWrapping = TextWrapping.Wrap },
                    retry
                } };
            return;
        }
        Close();
    }

    private Control BuildContent()
    {
        var title = new TextBlock { Text = project.Name, FontSize = 26, FontWeight = FontWeight.SemiBold,
            TextTrimming = TextTrimming.CharacterEllipsis, VerticalAlignment = VerticalAlignment.Center };
        ToolTip.SetTip(title, project.Root);
        var root = new Grid { RowDefinitions = new RowDefinitions("Auto,*"), Margin = new Thickness(24), RowSpacing = 18 };
        var heading = new Grid { ColumnDefinitions = new ColumnDefinitions("*,Auto"), ColumnSpacing = 16 };
        heading.Children.Add(title);
        var projectActions = new WrapPanel { ItemSpacing = 8, VerticalAlignment = VerticalAlignment.Top,
            Children = { importAssets, reviewSpecialists, addBuildWorker, setupBuilds, projectSettings } };
        Grid.SetColumn(projectActions, 1);
        heading.Children.Add(projectActions);
        root.Children.Add(heading);
        var panels = new Grid { ColumnDefinitions = new ColumnDefinitions("5*,7*"), ColumnSpacing = 16 };
        conversations.Items.Add(ConversationTab("Main chat", chat));
        conversations.SelectedIndex = 0;
        conversations.SelectionChanged += (_, _) =>
        {
            if (specialistReviews is { } team)
                team.Footer.IsVisible = conversations.SelectedItem is TabItem selected && team.Tabs.Contains(selected);
        };
        conversationArea.Children.Add(conversations);
        conversationActions.Children.Add(reviewDrafts);
        conversationActions.Children.Add(newWorkerRound);
        Grid.SetRow(conversationActions, 1);
        conversationArea.Children.Add(conversationActions);
        panels.Children.Add(conversationArea);
        var preview = new Grid { RowDefinitions = new RowDefinitions("Auto,*,Auto"), RowSpacing = 14, Margin = new Thickness(16) };
        var bar = new Grid { ColumnDefinitions = new ColumnDefinitions("*,Auto") };
        bar.Children.Add(new TextBlock { Text = "Game preview", FontSize = 20,
            FontWeight = FontWeight.SemiBold, VerticalAlignment = VerticalAlignment.Center });
        var transport = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 8 };
        play.Classes.Add("primary");
        AutomationProperties.SetName(play, "Play project");
        AutomationProperties.SetName(stop, "Stop preview");
        AutomationProperties.SetName(export, "Export Windows build");
        export.IsVisible = File.Exists(Path.Combine(ProjectFiles.PreviewRuntime, "runtime.json"));
        transport.Children.Add(play); transport.Children.Add(playAgentPreview);
        transport.Children.Add(managedPreview); transport.Children.Add(stop);
        transport.Children.Add(export);
        Grid.SetColumn(transport, 1); bar.Children.Add(transport);
        preview.Children.Add(bar);
        var previewSurface = new Grid { Children = { viewport, emptyPreview } };
        emptyPreview.Children.Add(EditorIcons.Make("play", 28));
        emptyPreview.Children.Add(new TextBlock { Text = "Preview will appear here", Foreground = EditorTheme.Brush("#EBC7CE"),
            HorizontalAlignment = HorizontalAlignment.Center });
        Grid.SetRow(previewSurface, 1); preview.Children.Add(previewSurface);
        AutomationProperties.SetAutomationId(status, "preview-status");
        AutomationProperties.SetAutomationId(verifiedPlayStatus, "verified-play-status");
        var result = new StackPanel { Spacing = 8 };
        result.Children.Add(status);
        result.Children.Add(checkWithoutGraphics);
        result.Children.Add(playVerified);
        result.Children.Add(exportDevelopment);
        result.Children.Add(showDevelopment);
        result.Children.Add(keepManaged);
        result.Children.Add(new WrapPanel { ItemSpacing = 8, LineSpacing = 8, Children = { playKeptBuild, restoreManaged } });
        result.Children.Add(verifiedPlayStatus);
        var sharing = new WrapPanel { ItemSpacing = 8, LineSpacing = 8 };
        sharing.Children.Add(showExport);
        sharing.Children.Add(shareExport);
        var revealZipLabel = OperatingSystem.IsWindows() ? "Show ZIP in Explorer" : "Open ZIP folder";
        showSharedZip.Content = new StackPanel { Orientation = Orientation.Horizontal, Spacing = 6,
            Children = { EditorIcons.Make("folder"), new TextBlock { Text = revealZipLabel } } };
        AutomationProperties.SetName(showSharedZip, revealZipLabel);
        sharing.Children.Add(showSharedZip);
        result.Children.Add(sharing);
        result.Children.Add(new WrapPanel { ItemSpacing = 8, LineSpacing = 8, Children = { showChecks, keepTestedBuild, buildHistory } });
        result.Children.Add(new WrapPanel { ItemSpacing = 8, LineSpacing = 8,
            Children = { reviewProposal, showCombined, playCombined, openCombined, earlierCombined } });
        result.Children.Add(restore);
        result.Children.Add(openRecovered);
        Grid.SetRow(result, 2); preview.Children.Add(result);
        var previewCard = Card(preview);
        Grid.SetColumn(previewCard, 1); panels.Children.Add(previewCard);
        Grid.SetRow(panels, 1); root.Children.Add(panels);
        return root;
    }

    private static Border Card(Control child) => new() { Child = child, Background = EditorTheme.Brush("#2B1A23"),
        BorderBrush = EditorTheme.Brush("#513641"), BorderThickness = new Thickness(1), CornerRadius = new CornerRadius(9),
        ClipToBounds = true };

    internal static TabItem ConversationTab(string name, Control content)
    {
        var tab = new TabItem { Header = name, Content = content };
        AutomationProperties.SetName(tab, name);
        return tab;
    }

    private async Task ImportAssetsAsync()
    {
        if (!importAssets.IsEnabled) return;
        var selected = await new CreatorAssetWindow(host).ShowDialog<CreatorAsset[]?>(this);
        if (!closing && selected is { Length: > 0 }) chat.AddAssetReferences(selected);
    }

    private Task OpenProjectSettingsAsync() => ProjectWork("Opening project settings…", async () =>
    {
        var current = await ProjectFiles.Command("inspect", project.Manifest);
        if (closeRequested || closing) return;
        var hash = current.GetProperty("manifest_sha256").GetString()!;
        var dialog = new CreatorProjectSettingsWindow(current)
        {
            FontFamily = FontFamily, FontSize = FontSize, UseLayoutRounding = UseLayoutRounding,
            Background = Background, Foreground = Foreground
        };
        if (await dialog.ShowDialog<JsonObject?>(this) is { } patch && !closeRequested && !closing)
        {
            await ProjectFiles.Command("configure", project.Manifest, "--patch", patch.ToJsonString(),
                "--expected-manifest-sha256", hash);
        }
    });

    private async Task<JsonObject> HandleManagedPreviewAsync(ManagedPreviewRequest request, CancellationToken cancellation)
    {
        if (!SupportsAgentManagedPreview || options.InstalledManagedPreviewSdk is not { } sdk ||
            closing || closeRequested || starting || exporting || verifiedPlayActive || buildTeam?.IsVerifying == true)
            throw new InvalidOperationException("The C# preview is unavailable while the workspace has another active operation.");
        if (request.Action == "playtest")
        {
            if (compiledPreview is not { } prepared || agentManagedPreviewSource is not { } identity)
                throw new InvalidOperationException("Build the starter C# preview before playtesting it.");
            var current = await OpenCurrentProject();
            identity.RequireCurrent(current);
            var observed = await WindowsManagedPreviewPlaytest.RunAsync(project.Manifest, prepared, identity, sdk, request, cancellation);
            if (!closing && ReferenceEquals(compiledPreview, prepared))
                PublishTestedDevelopmentPreview(TestedDevelopmentPreview.From(prepared, current,
                    observed["input_profile_sha256"]?.GetValue<string>()));
            observed["creator_export_action"] = "Export C# development build";
            UpdateControls();
            return observed;
        }
        host.RefreshState();
        if (model.RuntimeId is not null)
            throw new InvalidOperationException("Stop the current playtest before editing or building the C# preview.");
        if (request.Action == "read")
        {
            var source = ManagedPreviewSource.Read(project.Root);
            ObserveStarterSource(source.Sha256);
            return new() { ["path"] = ManagedPreviewSource.RelativePath, ["source_sha256"] = source.Sha256,
                ["text"] = source.Text };
        }
        cancellation.ThrowIfCancellationRequested();
        if (request.Action == "write")
        {
            var written = ManagedPreviewSource.Replace(project.Root, request.ExpectedSourceSha256!, request.Source!);
            ObserveStarterSource(written.Sha256, written.Sha256 != request.ExpectedSourceSha256);
            return new() { ["path"] = ManagedPreviewSource.RelativePath, ["source_sha256"] = written.Sha256 };
        }
        var currentSource = ManagedPreviewSource.Read(project.Root);
        ObserveStarterSource(currentSource.Sha256);
        currentSource.Require(request.ExpectedSourceSha256!);
        using var buildCancellation = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        checking = buildCancellation;
        exporting = true;
        workDescription = "Compiling C# gameplay for preview…";
        error = null;
        UpdateControls();
        WindowsManagedPreview? candidate = null;
        try
        {
            var current = await OpenCurrentProject();
            if (!ManagedPreviewSource.CanEdit(current))
                throw new InvalidOperationException("The starter source directory overlaps saved project content.");
            var identity = new ManagedPreviewIdentity(current.ProjectId, current.Revision, current.ManifestSha256,
                current.WorldSha256, currentSource.Sha256);
            candidate = await WindowsManagedPreview.CompileAsync(current, sdk, buildCancellation.Token, currentSource);
            var updated = await OpenCurrentProject();
            buildCancellation.Token.ThrowIfCancellationRequested();
            identity.RequireCurrent(updated);
            host.RefreshState();
            if (model.RuntimeId is not null)
                throw new InvalidOperationException("Stop the current playtest before preparing the new preview.");
            var configured = host.Call("desktop.gameplay.inspect");
            var previous = compiledPreview;
            if (previous is not null && configured["profile"]?["assembly"]?.GetValue<string>() == previous.Assembly)
                host.Call("desktop.gameplay.configure", new() { ["request_id"] = EditorModel.NewId(),
                    ["expected_generation"] = configured["generation"]!.DeepClone(), ["profile"] = null });
            var receipt = identity.BuildReceipt(candidate.Sha256);
            compiledPreview = candidate;
            shareNotice = $"C# preview ({candidate.Sha256[..12]}) built. Playtest it before exporting.";
            candidate = null;
            agentManagedPreviewSource = identity;
            if (previous is not null) WindowsManagedPreview.Retire(previous.Directory);
            return receipt;
        }
        finally
        {
            if (candidate is not null) WindowsManagedPreview.Retire(candidate.Directory);
            checking = null;
            exporting = false;
            UpdateControls();
            CloseWhenWorkEnds();
        }
    }

    private bool StarterPreviewSourceIsCurrent => agentManagedPreviewSource is null ||
        observedStarterSourceSha256 == agentManagedPreviewSource.SourceSha256;

    private void ObserveStarterSource(string sha256, bool changedByWrite = false)
    {
        var wasCurrent = StarterPreviewSourceIsCurrent;
        observedStarterSourceSha256 = sha256;
        if (!StarterPreviewSourceIsCurrent || (changedByWrite && agentManagedPreviewSource is null))
            shareNotice = "C# source updated. Build it before testing or exporting the preview.";
        else if (!wasCurrent && compiledPreview is { } prepared)
        {
            if (testedDevelopmentPreview is { } tested && ReferenceEquals(tested.Build, prepared))
                PublishTestedDevelopmentPreview(tested);
            else
                shareNotice = $"C# preview ({prepared.Sha256[..12]}) built. Playtest it before exporting.";
        }
        UpdateControls();
    }

    private void PublishTestedDevelopmentPreview(TestedDevelopmentPreview preview)
    {
        testedDevelopmentPreview = preview;
        shareNotice = $"C# preview ({preview.Build.Sha256[..12]}) tested. Export C# development build is available.";
    }

    private async Task BuildAndPlayAsync()
    {
        if (!managedPreview.IsEnabled || options.InstalledManagedPreviewSdk is not { } sdk) return;
        WindowsManagedPreview? candidate = null;
        var configuredPreview = false;
        await ProjectWork("Compiling C# gameplay for preview…", async () =>
        {
            using var cancellation = new CancellationTokenSource();
            checking = cancellation;
            var current = await OpenCurrentProject();
            candidate = await WindowsManagedPreview.CompileAsync(current, sdk, cancellation.Token);
            if (closeRequested || closing) return;
            var updated = await OpenCurrentProject();
            if (updated.Revision != current.Revision || updated.ProjectId != current.ProjectId)
                throw new InvalidOperationException("The project changed while building gameplay. Build it again.");
            host.RefreshState();
            if (model.RuntimeId is not null || chat.Busy)
                throw new InvalidOperationException("Stop the playtest and wait for the agent before configuring the preview.");
            var configured = host.Call("desktop.gameplay.inspect");
            host.Call("desktop.gameplay.configure", candidate.ConfigureRequest(configured["generation"]!));
            var previous = compiledPreview;
            compiledPreview = candidate;
            candidate = null;
            agentManagedPreviewSource = null;
            configuredPreview = true;
            if (previous is not null) WindowsManagedPreview.Retire(previous.Directory);
        });
        if (candidate is not null) WindowsManagedPreview.Retire(candidate.Directory);
        if (configuredPreview && !closing && !closeRequested && compiledPreview is not null)
            await PlayAsync(compiledPreview);
    }

    private async Task PlayAsync(WindowsManagedPreview? preview = null)
    {
        if (!play.IsEnabled) return;
        starting = true; canCheckAfterPreviewFailure = false; error = null; UpdateControls();
        string? started = null;
        try
        {
            // Resolve the current manifest through the CLI before starting a
            // playtest. The native guarded startup pins the inspected revision.
            var current = await OpenCurrentProject();
            if (closing) return;
            if (chat.Busy) throw new InvalidOperationException("Wait for the agent to finish its turn, then try Play again.");
            host.RefreshState();
            if (model.RuntimeId is not null)
                throw new InvalidOperationException("Stop the current playtest before starting a new preview.");
            model.SetGameCamera(current.Camera);
            var input = preview is not null ? DevelopmentPreviewExport.CapturePlayerInput(preview, current) :
                (Path: current.InputProfile, Sha256: (string?)null);
            game.SelectProfile(input.Path);
            var configured = host.Call("desktop.gameplay.inspect");
            if (preview is not null)
            {
                preview.HumanSource?.RequireCurrent();
                agentManagedPreviewSource?.RequireCurrent(current);
                if (WindowsManagedPreview.Hash(preview.Assembly) != preview.Sha256)
                    throw new InvalidOperationException("The compiled preview changed. Build C# and play again.");
                if (configured["profile"] is null && agentManagedPreviewSource is not null)
                {
                    host.Call("desktop.gameplay.configure", preview.ConfigureRequest(configured["generation"]!));
                    configured = host.Call("desktop.gameplay.inspect");
                }
                if (configured["profile"]?["assembly"]?.GetValue<string>() != preview.Assembly)
                    throw new InvalidOperationException("The selected gameplay profile changed. Build C# and play again.");
            }
            else if (compiledPreview is { } previous &&
                (agentManagedPreviewSource is not null || configured["profile"]?["assembly"]?.GetValue<string>() == previous.Assembly))
            {
                if (configured["profile"]?["assembly"]?.GetValue<string>() == previous.Assembly)
                {
                    host.Call("desktop.gameplay.configure", new() { ["request_id"] = EditorModel.NewId(),
                        ["expected_generation"] = configured["generation"]!.DeepClone(), ["profile"] = null });
                    configured = host.Call("desktop.gameplay.inspect");
                }
                agentManagedPreviewSource = null;
                compiledPreview = null;
                shareNotice = null;
                WindowsManagedPreview.Retire(previous.Directory);
            }
            var session = EditorModel.NewId();
            host.Call("desktop.play.start", new() { ["session_id"] = session, ["revision"] = current.Revision,
                ["paused"] = true, ["expected_gameplay_generation"] = configured["generation"]!.DeepClone() });
            started = session;
            if (preview is not null)
            {
                var loaded = host.Call("runtime.gameplay.inspect", new() { ["session_id"] = session,
                    ["tick"] = 0, ["include_schema"] = true });
                if (loaded["module"]?["backend"]?.GetValue<string>() != "coreclr" ||
                    loaded["module"]?["assembly_sha256"]?.GetValue<string>() != preview.Sha256)
                    throw new InvalidOperationException("The runtime did not load the selected C# preview.");
            }
            if (current.Gameplay is { } module && configured["profile"] is null)
            {
                var descriptor = Path.GetFullPath(module.GetProperty("descriptor").GetString()!, project.Root);
                host.Call("runtime.gameplay.load_native", new() { ["session_id"] = session, ["request_id"] = EditorModel.NewId(),
                    ["expected_tick"] = 0, ["expected_revision"] = 0, ["descriptor"] = descriptor,
                    ["values"] = JsonNode.Parse(module.GetProperty("values").GetRawText()) });
            }
            var audio = host.Call("desktop.audio.inspect");
            if (audio["config"]?["enabled"]?.GetValue<bool>() != current.Audio)
            {
                host.Call("desktop.audio.configure", new() { ["request_id"] = EditorModel.NewId(),
                    ["expected_generation"] = audio["generation"]!.DeepClone(), ["enabled"] = current.Audio,
                    ["muted"] = audio["config"]!["muted"]!.DeepClone(), ["volume"] = audio["config"]!["volume"]!.DeepClone() });
            }
            host.RefreshState();
            viewport.Child = new VulkanView(host, "game", game);
            previewSession = session;
            activeDevelopmentPreview = preview is not null ? TestedDevelopmentPreview.From(preview, current, input.Sha256) : null;
            waitingForPreviewFrame = true;
        }
        catch (Exception failure)
        {
            if (started is not null) AbandonPreview(started, failure.Message);
            else { error = failure.Message; ClearPreview(); }
        }
        finally { starting = false; UpdateControls(); }
    }

    private void ExecuteStop()
    {
        if (closing || starting || exporting || chat.Busy) return;
        error = null;
        try
        {
            host.RefreshState();
            if (model.RuntimeId is string session) StopRuntime(session);
            ClearPreview();
        }
        catch (Exception failure) { error = failure.Message; }
        UpdateControls();
    }

    private void StopRuntime(string session)
    {
        game.Release();
        host.Call("desktop.play.stop", new() { ["session_id"] = session });
        host.RefreshState();
    }

    private void ClearPreview()
    {
        viewport.Child = null;
        previewSession = null;
        activeDevelopmentPreview = null;
        waitingForPreviewFrame = false;
    }

    private void StartAfterFirstFrame(string session)
    {
        var view = host.State["views"]?["game"];
        if (view?["graphics_error"]?.GetValue<string>() is { } fault)
        {
            canCheckAfterPreviewFailure = activeDevelopmentPreview is null && export.IsVisible &&
                File.Exists(Path.Combine(project.Root, ProjectFiles.VerificationSuiteName));
            var next = canCheckAfterPreviewFailure
                ? "You can run the saved gameplay checks without opening a game window. "
                : "";
            AbandonPreview(session, "Couldn’t start the Vulkan game preview. Check your graphics driver and try again. " + next + fault);
            return;
        }
        if (view?["presented_tick"] is null) return;
        try
        {
            host.Call("desktop.play.resume", new() { ["session_id"] = session });
            waitingForPreviewFrame = false;
            if (activeDevelopmentPreview is not null) PublishTestedDevelopmentPreview(activeDevelopmentPreview);
            host.RefreshState();
        }
        catch (Exception failure) { AbandonPreview(session, failure.Message); }
    }

    private void AbandonPreview(string session, string reason)
    {
        error = reason;
        try { StopRuntime(session); }
        catch (Exception cleanup) { error += " Unable to stop the preview. " + cleanup.Message; }
        finally { ClearPreview(); }
    }

    private async Task<ProjectLocation> OpenCurrentProject()
    {
        var current = await ProjectFiles.Open(project.Manifest);
        if (current.World != project.World || current.Endpoint != project.Endpoint)
            throw new InvalidOperationException("The project entry changed. Reopen the project to continue.");
        return current;
    }

    private string ProjectParent() => Path.GetDirectoryName(project.Root) ??
        throw new InvalidOperationException("Move the project into its own folder before creating a build.");

    private string HistoryDirectory() => Path.Combine(ProjectParent(), ".poima-history", project.ProjectId);

    private Task ExportDevelopmentAsync()
    {
        if (!exportDevelopment.IsEnabled || testedDevelopmentPreview is not { } tested ||
            !ReferenceEquals(tested.Build, compiledPreview))
            return Task.CompletedTask;

        return ProjectWork("Exporting the C# development build…", async () =>
        {
            using var cancellation = new CancellationTokenSource();
            checking = cancellation;
            var current = await OpenCurrentProject();
            developmentFolder = await DevelopmentPreviewExport.CreateAsync(current, tested, agentManagedPreviewSource,
                ProjectParent(), cancellation.Token);
            shareNotice = "C# development build saved. Open Play.cmd on a Windows PC with the x64 .NET 10 Runtime.";
        });
    }

    private Task KeepManagedAsync()
    {
        if (!keepManaged.IsEnabled || testedDevelopmentPreview is not { } tested ||
            agentManagedPreviewSource is not { } identity || !ReferenceEquals(tested.Build, compiledPreview))
            return Task.CompletedTask;
        return ProjectWork("Keeping the tested C# preview…", async () =>
        {
            using var cancellation = new CancellationTokenSource();
            checking = cancellation;
            var current = await OpenCurrentProject();
            keptManagedRecovery = await ManagedPreviewRecovery.KeepAsync(current, tested, identity, cancellation.Token);
            recoveryNotice = $"C# revision {tested.Revision} kept ({tested.Build.Sha256[..12]}).";
        });
    }

    private Task PlayKeptBuildAsync()
    {
        if (!playKeptBuild.IsEnabled || keptManagedRecovery is not { } kept) return Task.CompletedTask;
        return ProjectWork("Preparing the kept C# build…", async () =>
        {
            using var cancellation = new CancellationTokenSource();
            checking = cancellation;
            var prepared = await ManagedPreviewRecovery.PreparePlaybackAsync(project, kept, cancellation.Token);
            try
            {
                if (closeRequested) return;
                var snapshot = prepared.Project;
                var start = new ProcessStartInfo(Path.Combine(AppContext.BaseDirectory, "Poima.Editor.exe"))
                {
                    UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, RedirectStandardError = true
                };
                foreach (var argument in new[] { "--kept-playback", snapshot.Manifest, snapshot.ManifestSha256,
                    snapshot.WorldSha256, prepared.Build.Sha256, ProjectFiles.InputProfileDigest(snapshot) ?? "-", "--samples", options.Samples.ToString(CultureInfo.InvariantCulture) })
                    start.ArgumentList.Add(argument);
                if (options.SoftwareUi) start.ArgumentList.Add("--software-ui");
                if (options.Gpu >= 0)
                {
                    start.ArgumentList.Add("--gpu");
                    start.ArgumentList.Add(options.Gpu.ToString(CultureInfo.InvariantCulture));
                }
                using var player = Process.Start(start) ?? throw new InvalidOperationException("Poima could not start the kept C# player.");
                playingKept = true;
                checking = null;
                await KeptPlaybackOwner.WaitAsync(player, () =>
                {
                    workDescription = "The kept C# build is playing in a separate window.";
                    UpdateControls();
                });
            }
            finally
            {
                playingKept = false;
                WindowsManagedPreview.Retire(prepared.Build.Directory);
            }
        });
    }

    private Task RestoreManagedAsync()
    {
        if (!restoreManaged.IsEnabled || keptManagedRecovery is not { } kept) return Task.CompletedTask;
        return ProjectWork("Recovering a copy of the kept C# preview…", async () =>
        {
            using var cancellation = new CancellationTokenSource();
            checking = cancellation;
            var recovered = await ManagedPreviewRecovery.RestoreAsync(project, kept, cancellation.Token);
            recoveredManifest = recovered.Manifest;
            recoveryNotice = $"Kept C# revision {recovered.Revision} restored. Open the editable copy to play it.";
        });
    }

    private async Task ExportAsync(bool requireVerification = false)
    {
        if (!export.IsEnabled || !export.IsVisible || requireVerification && !checkWithoutGraphics.IsEnabled) return;
        await ProjectWork(requireVerification ? "Preparing the saved game for headless checks…" :
            "Exporting the saved project…", async () =>
        {
            var current = await OpenCurrentProject();
            host.RefreshState();
            if (model.RuntimeId is not null || chat.Busy)
                throw new InvalidOperationException("Stop the playtest and wait for the agent before exporting.");
            if (agentManagedPreviewSource is not null || host.Call("desktop.gameplay.inspect")["profile"] is not null)
                throw new InvalidOperationException("Clear the desktop gameplay profile and attach the published Native AOT game before exporting.");

            var name = Path.GetFileName(current.Root);
            if (name.Length > 160) name = "Poima";
            var suffix = Guid.NewGuid().ToString("N")[..8];
            var suite = Path.Combine(current.Root, ProjectFiles.VerificationSuiteName);
            var manifest = current.Manifest;
            string? checkpoint = null;
            string folder;
            if (File.Exists(suite))
            {
                var history = Directory.CreateDirectory(HistoryDirectory()).FullName;
                var time = DateTime.UtcNow.ToString("yyyyMMdd-HHmmssfff", CultureInfo.InvariantCulture);
                checkpoint = Path.Combine(history, $"{time}-{suffix}");
                var captured = await ProjectFiles.Command("checkpoint", manifest, "--output", checkpoint);
                manifest = captured.GetProperty("source_manifest").GetString()!;
                suite = Path.Combine(Path.GetDirectoryName(manifest)!, ProjectFiles.VerificationSuiteName);
                folder = Path.Combine(checkpoint, "game");
            }
            else if (requireVerification)
                throw new InvalidOperationException("The saved gameplay checks are missing. Restore game.verify.json to run them.");
            else folder = Path.Combine(ProjectParent(), $"{name} - Build {DateTime.Now:yyyy-MM-dd HHmmss} {suffix}");
            if (closeRequested) return;
            var result = await ProjectFiles.Command("build", manifest, "--output", folder, "--runtime", ProjectFiles.PreviewRuntime);
            var candidate = Path.GetFullPath(result.GetProperty("output").GetString()!);
            var revision = result.GetProperty("revision").GetInt64();
            if (closeRequested) return;
            if (checkpoint is null)
            {
                if (verifiedCheckpoint is not null)
                    error = $"Revision {revision} was exported without a check suite." + EarlierExportMessage();
                else
                {
                    exportedFolder = candidate;
                    exportedRevision = revision;
                }
                return;
            }
            using var cancellation = new CancellationTokenSource();
            checking = cancellation;
            workDescription = "Checking the exported game…";
            UpdateControls();
            var report = Path.Combine(checkpoint, "checks.json");
            var verification = await ProjectFiles.VerifyExport(candidate, suite, report, cancellation.Token);
            await LoadLatestVerification(cancellation.Token);
            if (latestAttempt is null || latestAttempt.Passed != verification.GetProperty("passed").GetBoolean() ||
                !string.Equals(Path.GetFullPath(latestAttempt.Report), Path.GetFullPath(report), StringComparison.OrdinalIgnoreCase))
                throw new InvalidOperationException("The exported game's results could not be paired with its source checkpoint.");
            canCheckAfterPreviewFailure = false;
        });
    }

    private async Task LoadLatestVerification()
    {
        using var cancellation = new CancellationTokenSource();
        checking = cancellation;
        await LoadLatestVerification(cancellation.Token);
    }

    private async Task RefreshAgentHistory()
    {
        var previous = verifiedCheckpoint;
        var previousAttempt = latestAttempt;
        var priorError = error;
        await ProjectWork("Checking for a new verified build…", async () =>
        {
            await LoadLatestVerification();
            if (verifiedCheckpoint == previous && latestAttempt == previousAttempt)
                error = priorError;
        });
    }

    private async Task LoadLatestVerification(CancellationToken cancellation) =>
        ApplyVerificationHistory(await ReadHistory(cancellation));

    private void ApplyVerificationHistory(JsonElement history)
    {
        var latest = history.GetProperty("latest");
        var tested = history.GetProperty("latest_check");
        var attempt = tested.ValueKind == JsonValueKind.Object ? PlaytestAttempt.FromHistory(tested) : null;
        if (attempt != latestAttempt)
            recoveryNotice = null;
        latestAttempt = attempt;
        verifiedBriefHash = null;
        if (latest.ValueKind != JsonValueKind.Object)
        {
            if (verifiedCheckpoint is not null) exportedFolder = null;
            verifiedCheckpoint = null;
            verifiedBundleHash = null;
            return;
        }
        verifiedCheckpoint = latest.GetProperty("checkpoint").GetString();
        verifiedBundleHash = latest.GetProperty("bundle_sha256").GetString();
        exportedFolder = Path.GetDirectoryName(latest.GetProperty("game_manifest").GetString());
        exportedRevision = latest.GetProperty("revision").GetInt64();
        if (verifiedCheckpoint is not null && attempt?.Checkpoint == verifiedCheckpoint && attempt.Build == verifiedBundleHash)
            verifiedBriefHash = ApprovedBriefForAttempt(attempt);
    }

    private string? ApprovedBriefForAttempt(PlaytestAttempt attempt) =>
        attempt is { Checkpoint: { } checkpoint, Snapshot: { } snapshot }
            ? brief.CheckpointBriefHash(checkpoint, attempt.Report, snapshot) : null;

    private Task<JsonElement> ReadHistory(CancellationToken cancellation) =>
        ProjectFiles.Command(cancellation, "history", HistoryDirectory(), "--project-id", project.ProjectId);

    private async Task KeepTestedBuildAsync()
    {
        if (!keepTestedBuild.IsEnabled || latestAttempt is not { CanKeep: true } attempt) return;
        await ProjectWork("Keeping the tested build…", async () =>
        {
            await ProjectFiles.Command("keep", project.Manifest, "--checkpoint", attempt.Checkpoint!,
                "--expected-snapshot-sha256", attempt.Snapshot!);
            if (!closeRequested) await LoadLatestVerification();
        });
    }

    private async Task ShowPlaytestResultsAsync()
    {
        if (latestAttempt is not { } attempt || closing || exporting) return;
        try
        {
            using var report = await attempt.ReadReportAsync();
            if (closing || exporting || latestAttempt != attempt) return;
            var checkpoint = verifiedCheckpoint;
            var bundle = verifiedBundleHash;
            var earlierRevision = exportedRevision;
            var earlierManifest = !attempt.Passed && exportedFolder is not null && bundle is not null
                ? Path.Combine(exportedFolder, "game.json") : null;
            var canRestoreEarlier = earlierManifest is not null && restore.IsEnabled && checkpoint is not null;
            var canPlayEarlier = earlierManifest is not null && playVerified.IsEnabled;
            var selected = await new PlaytestResultsWindow(attempt, report.RootElement, bundle, earlierRevision,
                canKeepBuild: attempt.CanKeep, approvedBriefHash: ApprovedBriefForAttempt(attempt),
                canRestoreEarlier: canRestoreEarlier, canPlayEarlier: canPlayEarlier)
                .ShowDialog<PlaytestResultsWindow.Decision>(this);
            if (selected == PlaytestResultsWindow.Decision.Restore && canRestoreEarlier && restore.IsEnabled)
                await RestoreCheckpointAsync(checkpoint!, expectedBundle: bundle);
            if (selected == PlaytestResultsWindow.Decision.Play && canPlayEarlier && playVerified.IsEnabled)
                await PlayVerifiedAsync(project.ProjectId, HistoryDirectory(), earlierManifest!, bundle!, earlierRevision);
        }
        catch (Exception failure) { error = failure.Message; UpdateControls(); }
    }

    private async Task ShowBuildHistoryAsync()
    {
        if (!buildHistory.IsEnabled) return;
        try
        {
            var selected = await new BuildHistoryWindow(ReadHistoryPage, verifiedBundleHash, exportedRevision, ApprovedBriefForAttempt)
                .ShowDialog<BuildHistorySelection?>(this);
            if (selected is null || !buildHistory.IsEnabled) return;
            var entry = selected.Entry;
            if (selected.Action == BuildHistoryAction.Share)
                await ShareBuildAsync(entry.Checkpoint, entry.Attempt.Build, entry.Attempt.Revision);
            else await RestoreCheckpointAsync(entry.Checkpoint, entry.Snapshot);
        }
        catch (Exception failure) { error = failure.Message; UpdateControls(); }
    }

    private Task<JsonElement> ReadHistoryPage(string? before, CancellationToken cancellation)
    {
        string[] arguments = ["versions", HistoryDirectory(), "--project-id", project.ProjectId];
        return ProjectFiles.Command(cancellation, before is null ? arguments : [.. arguments, "--before", before]);
    }

    private async Task PlayVerifiedAsync()
    {
        if (!playVerified.IsEnabled || exportedFolder is null || verifiedBundleHash is null) return;
        await PlayVerifiedAsync(project.ProjectId, HistoryDirectory(), Path.GetFullPath(Path.Combine(exportedFolder, "game.json")),
            verifiedBundleHash, exportedRevision);
    }

    private Task PlayCombinedAsync() => playCombined.IsEnabled && verifiedCombined is { } combined
        ? PlayVerifiedAsync(combined.ProjectId, combined.History, combined.GameManifest, combined.Attempt.Build, combined.Attempt.Revision)
        : Task.CompletedTask;

    private async Task PlayVerifiedAsync(string projectId, string history, string manifest, string bundleHash, long revision)
    {
        manifest = Path.GetFullPath(manifest);
        var playback = verifiedPlayback = new VerifiedPlayback(bundleHash, revision);
        verifiedPlayActive = true;
        verifiedPlayStatus.Text = $"Checking verified revision {revision}…";
        UpdateControls();
        try
        {
            PublishVerifiedPlayback();
            using (var cancellation = new CancellationTokenSource())
            {
                checkingVerifiedPlay = cancellation;
                try
                {
                    var refreshed = await ProjectFiles.Command(cancellation.Token, "history", history, "--project-id", projectId);
                    var latest = refreshed.GetProperty("latest");
                    if (!VerifiedPlaySelection.Matches(latest, manifest, bundleHash, revision))
                    {
                        if (projectId != project.ProjectId)
                            throw new InvalidOperationException("The selected verified build changed or is unavailable. Reopen the project to refresh it.");
                        ApplyVerificationHistory(refreshed);
                        throw new InvalidOperationException("The selected verified build changed or is unavailable. Check Playtest results for the current history.");
                    }
                }
                finally { checkingVerifiedPlay = null; }
            }
            if (closeRequested) { playback.Ended("cancelled"); return; }
            var local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            if (!Path.IsPathFullyQualified(local))
                throw new InvalidOperationException("Poima could not locate local storage for playtest saves.");
            var saves = Directory.CreateDirectory(Path.Combine(local, "Poima", "Playtests", projectId, bundleHash)).FullName;
            verifiedPlayStatus.Text = $"Preparing verified revision {revision}…";
            UpdateControls();
            using var preparation = new CancellationTokenSource();
            checkingVerifiedPlay = preparation;
            var result = await ProjectFiles.PlayExport(manifest, saves, options.Gpu, playback,
                preparation.Token, () => checkingVerifiedPlay = null);
            var played = result.GetProperty("play");
            playback.Closed(played);
            Console.WriteLine(JsonSerializer.Serialize(new
            {
                event_type = "verified_play_closed", revision, bundle_sha256 = bundleHash,
                tick = played.GetProperty("tick"), frames_presented = played.GetProperty("frames_presented"),
                stop_reason = played.GetProperty("stop_reason")
            }));
        }
        catch (OperationCanceledException) when (closeRequested) { playback.Ended("cancelled"); }
        catch (Exception failure) { playback.Ended("failed", failure); error = failure.Message; }
        finally
        {
            checkingVerifiedPlay = null;
            PublishVerifiedPlayback();
            verifiedPlayStatus.Text = null;
            verifiedPlayActive = false;
            UpdateControls();
            CloseWhenWorkEnds();
        }
    }

    private void PublishVerifiedPlayback()
    {
        if (verifiedPlayback?.TakeSnapshot() is not { } snapshot) return;
        if (snapshot["state"]?.GetValue<string>() == "running")
            verifiedPlayStatus.Text = $"Verified revision {snapshot["revision"]!.GetValue<long>()} is running in a separate window.";
        try { host.PublishVerifiedPlayback(snapshot); }
        catch (InvalidOperationException failure) { error = failure.Message; }
    }

    private Task RestoreVerifiedAsync() => restore.IsEnabled && verifiedCheckpoint is { } checkpoint
        ? RestoreCheckpointAsync(checkpoint) : Task.CompletedTask;

    private async Task RestoreCheckpointAsync(string checkpoint, string? snapshot = null, string? expectedBundle = null)
    {
        await ProjectWork("Restoring a copy of the verified project…", async () =>
        {
            if (expectedBundle is not null)
            {
                var history = await ReadHistory(CancellationToken.None);
                if (closeRequested) return;
                var latest = history.GetProperty("latest");
                if (latest.ValueKind != JsonValueKind.Object ||
                    latest.GetProperty("checkpoint").GetString() != checkpoint ||
                    latest.GetProperty("bundle_sha256").GetString() != expectedBundle)
                {
                    ApplyVerificationHistory(history);
                    error = "The verified build changed. Reopen Playtest results before restoring a copy.";
                    return;
                }
            }
            var name = Path.GetFileName(project.Root);
            if (name.Length > 140) name = "Poima";
            var suffix = Guid.NewGuid().ToString("N")[..8];
            var destination = Path.Combine(ProjectParent(), $"{name} - Recovered {suffix}");
            string[] arguments = ["recover", checkpoint, "--output", destination];
            if (snapshot is not null) arguments = [.. arguments, "--expected-snapshot-sha256", snapshot];
            var result = await ProjectFiles.Command(arguments);
            var revision = result.GetProperty("revision").GetInt64();
            recoveredManifest = result.GetProperty("restored_manifest").GetString();
            recoveryNotice = $"Revision {revision} was restored as an editable copy.";
        });
    }

    private Task ShareVerifiedAsync() =>
        shareExport.IsEnabled && verifiedCheckpoint is { } checkpoint && verifiedBundleHash is { } bundle
            ? ShareBuildAsync(checkpoint, bundle, exportedRevision) : Task.CompletedTask;

    private Task ShareBuildAsync(string checkpoint, string bundle, long revision) =>
        ProjectWork("Choose where to save the game…", async () =>
        {
            var leaf = Path.GetFileName(project.Root);
            var name = leaf.Length <= 100 ? leaf : "Poima Game";
            var destination = await StorageProvider.SaveFilePickerAsync(new FilePickerSaveOptions
            {
                Title = "Save game ZIP",
                SuggestedStartLocation = await StorageProvider.TryGetFolderFromPathAsync(ProjectParent()),
                SuggestedFileName = $"{name} r{revision}",
                DefaultExtension = "zip",
                FileTypeChoices = [new FilePickerFileType("ZIP archive") { Patterns = ["*.zip"] }],
                ShowOverwritePrompt = false,
            });
            if (destination is null || closeRequested) return;
            var path = destination.TryGetLocalPath() ?? throw new InvalidOperationException("Choose a local folder for the game ZIP.");
            if (IsInside(path, project.Root) || IsInside(path, HistoryDirectory()))
                throw new InvalidOperationException("Save the ZIP outside the editable project and its build history.");
            workDescription = "Saving the verified game ZIP…";
            UpdateControls();
            var result = await ProjectFiles.Command("share", checkpoint, "--expected-bundle-sha256", bundle, "--output", path);
            sharedZip = result.GetProperty("archive").GetString()!;
            shareNotice = $"Saved {Path.GetFileName(sharedZip)}. Extract the ZIP and open launch.cmd to play.";
        });

    private static bool IsInside(string file, string directory)
    {
        var relative = Path.GetRelativePath(directory, file);
        return !Path.IsPathRooted(relative) && relative != ".." &&
            !relative.StartsWith(".." + Path.DirectorySeparatorChar, StringComparison.Ordinal);
    }

    private void OpenRecoveredProject()
    {
        if (recoveredManifest is null || !openRecovered.IsEnabled) return;
        try
        {
            using var process = Process.Start(CreatorStart(recoveredManifest)) ??
                throw new InvalidOperationException("Poima could not open the recovered project.");
            Close();
        }
        catch (Exception failure) { error = failure.Message; UpdateControls(); }
    }

    private ProcessStartInfo CreatorStart(string manifest)
    {
        var info = new ProcessStartInfo(Path.Combine(AppContext.BaseDirectory, "Poima.Editor.exe")) { UseShellExecute = false };
        info.ArgumentList.Add("--creator");
        info.ArgumentList.Add(manifest);
        if (options.HomeProjectsDirectory is { } homeProjects)
        {
            info.ArgumentList.Add("--projects");
            info.ArgumentList.Add(homeProjects);
        }
        if (options.DevelopmentProfiles is not null)
        {
            info.ArgumentList.Add("--development-profiles");
            info.ArgumentList.Add(options.DevelopmentProfiles);
        }
        if (options.SoftwareUi) info.ArgumentList.Add("--software-ui");
        if (options.Gpu >= 0)
        {
            info.ArgumentList.Add("--gpu");
            info.ArgumentList.Add(options.Gpu.ToString(CultureInfo.InvariantCulture));
        }
        info.ArgumentList.Add("--samples");
        info.ArgumentList.Add(options.Samples.ToString(CultureInfo.InvariantCulture));
        return info;
    }

    private async Task ProjectWork(string description, Func<Task> work)
    {
        exporting = true;
        error = null;
        shareNotice = null;
        workDescription = description;
        UpdateControls();
        try { await work(); }
        catch (OperationCanceledException) when (closeRequested) { }
        catch (Exception failure) { error = failure.Message + EarlierExportMessage(); }
        finally
        {
            checking = null;
            exporting = false;
            UpdateControls();
            CloseWhenWorkEnds();
        }
    }

    private void CloseWhenWorkEnds()
    {
        if (!closeRequested || exporting || verifiedPlayActive) return;
        closeRequested = false;
        Close();
    }

    private string EarlierExportMessage() => exportedFolder is null ? "" :
        $" The earlier export of revision {exportedRevision} is still available.";

    private void RevealSharedZip()
    {
        if (closing || exporting || sharedZip is not { } path) return;
        if (!File.Exists(path))
        {
            sharedZip = null;
            shareNotice = null;
            error = "The game ZIP has moved or been removed.";
            UpdateControls();
            return;
        }
        try
        {
            if (OperatingSystem.IsWindows()) WindowsExplorer.RevealFile(path);
            else OpenExportItem(Path.GetDirectoryName(path), Directory.Exists);
        }
        catch (Exception failure)
        {
            error = $"Could not show the game ZIP in Explorer. {failure.Message}";
            UpdateControls();
        }
    }

    private void OpenExportItem(string? path, Func<string, bool> exists)
    {
        if (path is null || closing || exporting) return;
        try
        {
            if (!exists(path)) throw new InvalidOperationException("The item has moved or been removed.");
            using var process = Process.Start(new ProcessStartInfo(path) { UseShellExecute = true });
        }
        catch (Exception failure) { error = failure.Message; UpdateControls(); }
    }

    private void Pump()
    {
        if (!closing) game.ValidateCapture();
        if (verifiedPlayActive) PublishVerifiedPlayback();
        host.Pump();
        if (closing)
        {
            if (agentShutdown?.IsCompleted == true && host.WorkersRetired)
            {
                allowClose = true;
                if (reopen is { } configured)
                {
                    var draft = chat.CaptureDraft();
                    DisposeOwner();
                    OpenWithBuildTools(configured.Project, configured.Options, draft);
                }
                else Close();
            }
            return;
        }
        if (previewSession is not null && model.RuntimeId != previewSession) ClearPreview();
        if (waitingForPreviewFrame && previewSession is string session) StartAfterFirstFrame(session);
        if (previewSession is not null && !waitingForPreviewFrame) game.Tick();
        if (chat.Busy) agentWasBusy = true;
        else if (agentWasBusy && !closeRequested && !starting && !exporting && model.RuntimeId is null)
        {
            agentWasBusy = false;
            if (Path.GetDirectoryName(project.Root) is not null && Directory.Exists(HistoryDirectory()))
                _ = RefreshAgentHistory();
        }
        UpdateControls();
    }

    private void UpdateControls()
    {
        var ready = !closing && !closeRequested && !starting && !exporting && buildTeam?.IsVerifying != true;
        projectSettings.IsEnabled = ready;
        var canPreview = ready && !verifiedPlayActive && model.RuntimeId is null;
        play.IsEnabled = canPreview && !chat.Busy;
        playAgentPreview.IsVisible = agentManagedPreviewSource is not null && StarterPreviewSourceIsCurrent;
        playAgentPreview.IsEnabled = play.IsEnabled && playAgentPreview.IsVisible;
        stop.IsEnabled = ready && !chat.Busy && model.RuntimeId is not null;
        stop.IsVisible = model.RuntimeId is not null;
        emptyPreview.IsVisible = previewSession is null && !starting;
        managedPreview.IsEnabled = play.IsEnabled;
        export.IsEnabled = play.IsEnabled;
        checkWithoutGraphics.IsVisible = canCheckAfterPreviewFailure;
        checkWithoutGraphics.IsEnabled = canCheckAfterPreviewFailure && export.IsEnabled && export.IsVisible;
        exportDevelopment.IsVisible = StarterPreviewSourceIsCurrent && compiledPreview is not null &&
            ReferenceEquals(testedDevelopmentPreview?.Build, compiledPreview);
        exportDevelopment.IsEnabled = play.IsEnabled && exportDevelopment.IsVisible;
        keepManaged.IsVisible = exportDevelopment.IsVisible && agentManagedPreviewSource is not null;
        keepManaged.IsEnabled = play.IsEnabled && keepManaged.IsVisible;
        playKeptBuild.IsVisible = restoreManaged.IsVisible = keptManagedRecovery is not null;
        playKeptBuild.IsEnabled = restoreManaged.IsEnabled = play.IsEnabled && restoreManaged.IsVisible;
        showDevelopment.IsVisible = developmentFolder is not null;
        showDevelopment.IsEnabled = ready;
        importAssets.IsEnabled = play.IsEnabled;
        reviewSpecialists.IsEnabled = ready && (specialistReviews is not null || chat.ReviewClient is not null);
        var codexConnected = chat.ReviewClient is not null;
        buildTeam?.UpdateConnection(codexConnected);
        addBuildWorker.IsEnabled = ready && codexConnected && buildTeam?.CanAdd == true;
        reviewDrafts.IsVisible = buildTeam?.HasWorkers == true && export.IsVisible;
        reviewDrafts.IsEnabled = play.IsEnabled && buildTeam?.CanReview == true;
        newWorkerRound.IsVisible = buildTeam?.CanStartRound == true;
        newWorkerRound.IsEnabled = play.IsEnabled && newWorkerRound.IsVisible;
        reviewProposal.IsVisible = buildTeam?.Proposal is not null;
        reviewProposal.IsEnabled = canPreview;
        showCombined.IsVisible = combinedCheck is not null && combinedCheck != buildTeam?.Proposal;
        showCombined.IsEnabled = ready;
        playCombined.IsVisible = openCombined.IsVisible = verifiedCombined is not null;
        playCombined.IsEnabled = openCombined.IsEnabled = play.IsEnabled;
        earlierCombined.IsVisible = buildTeam?.HasRoundHistory == true;
        earlierCombined.IsEnabled = play.IsEnabled;
        setupBuilds.IsEnabled = play.IsEnabled;
        chat.IsEnabled = !closing && !closeRequested && !exporting;
        playVerified.IsVisible = verifiedBundleHash is not null;
        playVerified.IsEnabled = canPreview;
        verifiedPlayStatus.IsVisible = verifiedPlayActive || playVerified.IsVisible;
        if (!verifiedPlayActive && verifiedBundleHash is { } bundle)
            verifiedPlayStatus.Text = $"Verified revision {exportedRevision} ({bundle[..12]})" +
                (verifiedBriefHash is { } approved ? (approved == brief.ApprovedHash
                    ? $" · Approved brief {approved[..12]} included"
                    : $" · Earlier approved brief {approved[..12]} included") : "");
        showExport.IsVisible = exportedFolder is not null;
        showExport.IsEnabled = !closing && !closeRequested && !exporting;
        shareExport.IsVisible = verifiedCheckpoint is not null;
        shareExport.IsEnabled = play.IsEnabled;
        showSharedZip.IsVisible = sharedZip is not null;
        showSharedZip.IsEnabled = showExport.IsEnabled;
        showChecks.IsVisible = latestAttempt is not null;
        showChecks.IsEnabled = !closing && !closeRequested && !exporting;
        keepTestedBuild.IsVisible = latestAttempt?.CanKeep == true;
        keepTestedBuild.IsEnabled = keepTestedBuild.IsVisible && play.IsEnabled;
        buildHistory.IsVisible = latestAttempt is not null;
        buildHistory.IsEnabled = play.IsEnabled;
        restore.IsVisible = verifiedCheckpoint is not null;
        restore.IsEnabled = play.IsEnabled;
        openRecovered.IsVisible = recoveredManifest is not null;
        openRecovered.IsEnabled = play.IsEnabled;
        var gameView = host.State["views"]?["game"];
        status.Text = closing ? "Closing project…" : closeRequested
            ? playingKept ? "Close the kept game window to finish closing Poima."
            : verifiedPlayActive && checkingVerifiedPlay is null ? "Close the verified game window to finish closing Poima." : "Finishing project work before closing…" :
            exporting ? workDescription :
            starting ? "Starting preview…" : error ?? host.ViewError("game") ??
            model.PlaybackError ?? (previewSession is not null
                ? gameView?["presented_tick"] is not null
                    ? (compiledPreview is null ? "" : "C# development preview. ") + "Click the game to take control. Press Esc to release the mouse."
                    : "Waiting for the first game frame…"
                : model.RuntimeId is not null ? "A playtest is running. Stop it to start a preview."
                : shareNotice is not null ? shareNotice
                : recoveryNotice is not null ? recoveryNotice
                : latestAttempt is { } attempt ? attempt.Summary + (attempt.CanKeep ? " The tested build is ready to keep." : "")
                : exportedFolder is not null ? $"Exported revision {exportedRevision}. Open the build folder and run launch.cmd."
                : "Play opens the current project. Chat changes appear the next time you play.");
    }

    private async Task AddBuildWorkerAsync()
    {
        if (!addBuildWorker.IsEnabled || chat.ReviewClient is null) return;
        await BuildTeam().AddAsync();
        UpdateControls();
    }

    private CreatorBuildTeam BuildTeam() => buildTeam ??= new CreatorBuildTeam(project, conversations, finding =>
        {
            if (!chat.AddReviewToDraft(finding)) return false;
            conversations.SelectedIndex = 0;
            return true;
        }, message => { error = message; UpdateControls(); },
        result => combinedCheck = result, () => chat.ReviewClient);

    private Task<JsonObject> CoordinateWorkersAsync(CodexWorkerRequest request, CancellationToken cancellation)
    {
        if (closing || closeRequested || chat.ReviewClient is null)
            throw new InvalidOperationException("Connect the main Codex chat in an open creator workspace.");
        if (request.ExpectedRevision is not null || request.Drafts is not null || request.FollowUp is not null)
        {
            host.RefreshState();
            if (request.ExpectedRevision is not null && (exporting || starting || model.RuntimeId is not null))
                throw new InvalidOperationException("Stop the project preview or wait for project work before assigning scene workers.");
        }
        return BuildTeam().CoordinateAsync(request, !exporting && !starting && !verifiedPlayActive && model.RuntimeId is null, cancellation);
    }

    private Task ReviewDraftsAsync()
    {
        if (!reviewDrafts.IsEnabled || buildTeam is not { } team) return Task.CompletedTask;
        return ProjectWork("Loading worker scenes…", async () =>
        {
            using var cancellation = new CancellationTokenSource();
            checking = cancellation;
            var drafts = await team.ReviewAsync(cancellation.Token);
            if (closeRequested) return;
            if (drafts.Length == 0) throw new InvalidOperationException("Wait for a worker to finish its draft.");
            var selected = await new CreatorDraftReviewWindow(team.BaseRevision, drafts)
                .ShowDialog<CreatorBuildTeam.ReviewedDraft[]?>(this);
            if (closeRequested || selected is not { Length: > 0 }) return;
            workDescription = "Combining the selected scenes…";
            UpdateControls();
            var result = await team.CombineAsync(selected, progress =>
            {
                workDescription = progress;
                UpdateControls();
            }, cancellation.Token);
            combinedCheck = result;
            if (result.Attempt.Retained) verifiedCombined = result;
            error = "Combined game. " + result.Attempt.Summary +
                (!result.Attempt.Passed && verifiedCombined is not null ? " The previous combined game is still playable." : "");
        });
    }

    private async Task ShowCombinedChecksAsync()
    {
        if (!showCombined.IsEnabled || combinedCheck is not { } combined) return;
        try
        {
            using var report = await combined.Attempt.ReadReportAsync();
            if (!showCombined.IsEnabled || combinedCheck != combined) return;
            await new PlaytestResultsWindow(combined.Attempt, report.RootElement,
                verifiedCombined?.Attempt.Build, verifiedCombined?.Attempt.Revision ?? 0).ShowDialog(this);
        }
        catch (Exception failure) { error = failure.Message; UpdateControls(); }
    }

    private Task ReviewProposalAsync()
    {
        if (!reviewProposal.IsEnabled || buildTeam is not { Proposal: { } proposal } team) return Task.CompletedTask;
        return ProjectWork("Opening the proposed build results…", async () =>
        {
            using var cancellation = new CancellationTokenSource();
            checking = cancellation;
            using var report = await proposal.Attempt.ReadReportAsync();
            if (closeRequested) return;
            var review = new PlaytestResultsWindow(proposal.Attempt, report.RootElement, verifiedCombined?.Attempt.Build,
                verifiedCombined?.Attempt.Revision ?? 0, approveBuild: true);
            if (await review.ShowDialog<PlaytestResultsWindow.Decision>(this) != PlaytestResultsWindow.Decision.Approve ||
                closeRequested) return;
            verifiedCombined = await team.AcceptAsync(proposal, cancellation.Token);
            shareNotice = "The approved build is ready to play.";
        });
    }

    private async Task ShowEarlierCombinedAsync()
    {
        if (!earlierCombined.IsEnabled || buildTeam is not { } team) return;
        CreatorBuildTeam.HistoricalCombined[]? entries = null;
        await ProjectWork("Reading earlier worker rounds…", async () =>
        {
            using var cancellation = new CancellationTokenSource();
            checking = cancellation;
            entries = await team.ReadHistoricalCombinedAsync(cancellation.Token);
        });
        if (entries is null || !earlierCombined.IsEnabled || closeRequested) return;
        var selection = await new CreatorCombinedHistoryWindow(entries)
            .ShowDialog<CreatorCombinedHistoryWindow.Selection?>(this);
        if (selection is null || !earlierCombined.IsEnabled || closeRequested) return;
        CreatorBuildTeam.CombinedCheck? selected = null;
        await ProjectWork("Checking the earlier verified game…", async () =>
        {
            using var cancellation = new CancellationTokenSource();
            checking = cancellation;
            selected = await team.ReadHistoricalCombinedAsync(selection.Entry, cancellation.Token);
        });
        if (selected is not { } combined || closeRequested || !earlierCombined.IsEnabled) return;
        if (selection.OpenCopy) await OpenCombinedAsync(combined);
        else await PlayVerifiedAsync(combined.ProjectId, combined.History, combined.GameManifest,
            combined.Attempt.Build, combined.Attempt.Revision);
    }

    private Task OpenCombinedAsync() => openCombined.IsEnabled && verifiedCombined is { } combined
        ? OpenCombinedAsync(combined) : Task.CompletedTask;

    private Task OpenCombinedAsync(CreatorBuildTeam.CombinedCheck combined)
    {
        return ProjectWork("Opening a copy of the verified combined project…", async () =>
        {
            var name = Path.GetFileName(project.Root);
            if (name.Length > 140) name = "Poima";
            var output = Path.Combine(ProjectParent(), $"{name} - Combined {Guid.NewGuid().ToString("N")[..8]}");
            var recovered = await ProjectFiles.Command("recover", combined.Checkpoint,
                "--output", output, "--expected-snapshot-sha256", combined.Snapshot);
            if (closeRequested) return;
            var manifest = Path.GetFullPath(recovered.GetProperty("restored_manifest").GetString()!);
            using var process = Process.Start(CreatorStart(manifest)) ??
                throw new InvalidOperationException("Poima could not open the combined project.");
            shareNotice = "Opened the verified combined project as an editable copy.";
        });
    }

    private void OpenSpecialistReviews()
    {
        if (specialistReviews is not null) { conversations.SelectedItem = specialistReviews.Tabs[0]; return; }
        if (chat.ReviewClient is not { } client) return;
        try
        {
            specialistReviews = new CreatorReviews(host, project.Root, client.Executable, client.Model, finding =>
            {
                if (!chat.AddReviewToDraft(finding)) return false;
                conversations.SelectedIndex = 0;
                return true;
            });
            foreach (var tab in specialistReviews.Tabs) conversations.Items.Add(tab);
            conversationActions.Children.Insert(0, specialistReviews.Footer);
            conversations.SelectedItem = specialistReviews.Tabs[0];
        }
        catch (Exception failure) { specialistReviews = null; error = failure.Message; UpdateControls(); }
    }
}
