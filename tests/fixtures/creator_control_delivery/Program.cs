// SPDX-License-Identifier: Apache-2.0
using System.Reflection;
using System.Text.Json;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.ApplicationLifetimes;
using Avalonia.Interactivity;
using Avalonia.Platform.Storage;
using Avalonia.Themes.Simple;
using Avalonia.VisualTree;

AppBuilder.Configure<ProbeApp>().UsePlatformDetect().With(new X11PlatformOptions {
    RenderingMode = [X11RenderingMode.Software]
}).StartWithClassicDesktopLifetime(args);

public sealed class ProbeApp : Application
{
    private const BindingFlags Fields=BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
    private readonly string root=Environment.GetEnvironmentVariable("POIMA_FAKE_ROOT")!;
    private readonly List<object> observations = [];
    private static readonly Assembly Editor=Assembly.Load("Poima.Editor");
    private const string Reply="Collect three crystals in a quiet cave. Touch the exit after collecting all three.";
    public override void Initialize() => Styles.Add(new SimpleTheme());
    public override void OnFrameworkInitializationCompleted()
    {
        var desktop=(IClassicDesktopStyleApplicationLifetime)ApplicationLifetime!;
        var window=new Window { Title="Isolated Creator control witness",Width=1100,Height=970 };
        desktop.MainWindow=window;
        window.Opened += async (_,_) =>
        {
            int exit=0;
            try { await Verify(window); }
            catch(Exception error) { Console.Error.WriteLine(error); exit=1; }
            File.WriteAllText(Path.Combine(root,"observations.json"),JsonSerializer.Serialize(observations));
            desktop.Shutdown(exit);
        };
        base.OnFrameworkInitializationCompleted();
    }
    private static T Field<T>(object target,string name) where T:class =>
        (T)(target.GetType().GetField(name,Fields)?.GetValue(target)??throw new MissingFieldException(name));
    private static object? Call(object target,string name,params object[] args) =>
        target.GetType().GetMethod(name,Fields)!.Invoke(target,args);
    private static object Make(string name,params object?[] args) =>
        Activator.CreateInstance(Editor.GetType("Poima.Editor."+name)!,Fields,null,args,null)!;
    private static bool Visible(Control control) => control.IsVisible && control.GetVisualAncestors().OfType<Visual>().All(parent=>parent.IsVisible);
    private static void Need(bool condition,string message) { if(!condition)throw new InvalidOperationException(message); }
    private static void Click(Control chat,string name)
    {
        var b=Field<Button>(chat,name);
        Need(b.IsEffectivelyEnabled && Visible(b),"Cannot invoke "+name);
        b.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
    }
    private static async Task Until(Func<bool> condition,string description)
    {
        var deadline=DateTime.UtcNow.AddSeconds(10);
        while(!condition() && DateTime.UtcNow<deadline)await Task.Delay(25);
        Need(condition(),description);
    }
    private static bool Enabled(Control chat,string name) => Field<Button>(chat,name).IsEffectivelyEnabled;
    private static string Text(Control chat,string name) => Field<TextBlock>(chat,name).Text??"";
    private static string DraftText(Control chat,string name) => Field<TextBox>(chat,name).Text??"";
    private static void Set(Control chat,string name,string text) => Field<TextBox>(chat,name).Text=text;
    private async Task CaptureLocalReview(string name)
    {
        if (Environment.GetEnvironmentVariable("POIMA_CREATOR_REVIEW_SCREENSHOTS") != "1") return;
        // Let the software-rendered virtual window present the current controls.
        await Task.Delay(180);
        var capture = new System.Diagnostics.ProcessStartInfo("import") { UseShellExecute = false };
        foreach (var argument in new[] { "-window", "root", Path.Combine(root, name + ".png") })
            capture.ArgumentList.Add(argument);
        using var process = System.Diagnostics.Process.Start(capture) ??
            throw new InvalidOperationException("Could not capture the isolated review window.");
        using var timeout = new CancellationTokenSource(TimeSpan.FromSeconds(5));
        await process.WaitForExitAsync(timeout.Token);
        Need(process.ExitCode == 0, "Isolated screenshot capture failed.");
    }

    private JsonElement[] Requests(string method) =>
        File.ReadLines(Path.Combine(root, "provider.jsonl"))
            .Select(line => JsonDocument.Parse(line).RootElement)
            .Where(row => row.GetProperty("method").GetString() == method).ToArray();

    private static void SelectProvider(Control chat, string name)
    {
        var provider = Field<ComboBox>(chat, "provider");
        provider.SelectedItem = provider.Items.OfType<string>().Single(item => item == name);
    }

    private int Sends() => File.Exists(Path.Combine(root,"provider.jsonl"))
        ? File.ReadLines(Path.Combine(root,"provider.jsonl")).Count(line=>JsonDocument.Parse(line).RootElement.GetProperty("method").GetString()=="turn/start") : 0;
    private void Record(string stage,Control chat) => observations.Add(new {stage,
        status=Text(chat,"status"),notice=Text(chat,"imageRetryNotice"),
        retryVisible=Visible(Field<TextBlock>(chat,"imageRetryNotice")),
        send=Field<Button>(chat,"send").Content,sendEnabled=Enabled(chat,"send"),
        images=Field<StackPanel>(chat,"imageChips").Children.Count,
        briefVisible=Visible(Field<StackPanel>(chat,"briefPanel")),
        approve=Enabled(chat,"approveBrief"),direct=Enabled(chat,"buildDirect"),lastReply=Enabled(chat,"useLastReply"),
        prompt=DraftText(chat,"prompt"),brief=DraftText(chat,"briefDraft"),turns=Sends()});
    private (Control Chat,object State) NewChat(Window window,string name,bool fresh)
    {
        var folder=Directory.CreateDirectory(Path.Combine(root,name)).FullName;
        var stateFolder=Directory.CreateDirectory(Path.Combine(root,name+"-settings")).FullName;
        var conversation=Make("CreatorConversationStore", Path.Combine(folder,"project.poimaproject"), "project-"+name,stateFolder);
        var conversationPath=(string)conversation.GetType().GetProperty("FilePath")!.GetValue(conversation)!;
        var brief=Make("CreatorBriefStore",folder,conversationPath,fresh);
        var chat=(Control)Make("AgentChat",folder,"poima-ui-fake",true,null,null,conversation,null,brief,(Func<long>)(()=>7),null);
        Set(chat,"executable",Path.Combine(root,"fake-provider"));
        Set(chat,"engine",Path.Combine(root,"fake-provider"));
        Set(chat,"claudeExecutable",Path.Combine(root,"fake-provider"));
        Set(chat,"agyExecutable",Path.Combine(root,"fake-provider"));
        window.Content=chat;
        return (chat,brief);
    }
    private static Task Close(Control chat)=>(Task)Call(chat,"CloseAsync")!;
    private async Task Verify(Window window)
    {
        var (chat,_)=NewChat(window,"guided",true);
        try
        {
            await Task.Delay(90);
            Need(Visible(Field<StackPanel>(chat,"briefPanel")) && !Enabled(chat,"approveBrief") &&
                 !Enabled(chat,"useLastReply") && Enabled(chat,"buildDirect") && !Enabled(chat,"send"),"Unexpected first-use control state.");
            Record("fresh",chat);
            Click(chat,"connect");
            await Until(()=>Enabled(chat,"send"),"Codex fake did not connect: "+Text(chat,"status"));
            Need(Enabled(chat,"addImages"),"Connected image-capable provider did not enable Add images.");
            Set(chat,"prompt","Plan a tiny cave game");
            Click(chat,"send");
            await Until(()=>Enabled(chat,"useLastReply"),"Completed interview did not enable Use last reply: "+Text(chat,"status"));
            Click(chat,"useLastReply");
            await Until(()=>DraftText(chat,"briefDraft")==Reply && Enabled(chat,"approveBrief"), "Last reply did not populate the actual brief editor: "+DraftText(chat,"briefDraft"));
            Need(!File.Exists(Path.Combine(root,"guided","Game brief.md")), "The interview wrote an unapproved brief.");
            Record("reply copied",chat);
            await CaptureLocalReview("guided-brief");
            var imagePath=Path.Combine(root,"reference.png");
            File.WriteAllBytes(imagePath,Convert.FromBase64String("iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEElEQVR4nGP4r+AARAwQCgApbgV9qgZvUAAAAABJRU5ErkJggg=="));
            var storageField=typeof(TopLevel).GetFields(Fields).SingleOrDefault(field=>field.FieldType==typeof(IStorageProvider));
            Need(storageField is not null,"TopLevel storage provider could not be controlled.");
            var picker=DispatchProxy.Create<IStorageProvider,Picker>();
            ((Picker)(object)picker).Path=imagePath;
            storageField!.SetValue(window,picker);
            Click(chat,"addImages");
            await Until(()=>Field<StackPanel>(chat,"imageChips").Children.Count==1,
                "Normal picker did not queue the reference: "+Text(chat,"status"));
            Set(chat,"prompt","Consider this image while planning");
            Click(chat,"send");
            await Until(()=>Visible(Field<TextBlock>(chat,"imageRetryNotice")) && Enabled(chat,"connect"),"Image did not become a retryable draft: "+Text(chat,"status"));
            Need(!Enabled(chat,"send") && Field<Button>(chat,"send").Content?.ToString()=="Resend draft" &&
                Field<StackPanel>(chat,"imageChips").Children.Count==1 && Sends()==2,"Lost image did not stay in held draft.");
            Need(Text(chat,"imageRetryNotice").Contains("previous send may have reached the agent") &&
                Text(chat,"imageRetryNotice").Contains("copies selected earlier") &&
                Field<StackPanel>(chat,"imageChips").GetVisualDescendants().OfType<TextBlock>()
                    .Any(label=>label.Text=="reference.png"), "The retry notice or selected image label is missing.");
            Record("first image delivery unclear",chat);
            File.WriteAllBytes(imagePath,[0,1,2]);File.Delete(imagePath);
            var saved=Call(chat,"CaptureDraft")!;
            await Close(chat);
            var replacement=NewChat(window,"guided",false);
            chat=replacement.Chat;
            Call(chat,"RestoreDraft",saved);
            Need(DraftText(chat,"briefDraft")==Reply && DraftText(chat,"prompt")=="Consider this image while planning" &&
                Visible(Field<TextBlock>(chat,"imageRetryNotice")),"Rebuilt controls lost the briefing or image retry draft.");
            Record("draft restored in new controls",chat);
            Click(chat,"connect");
            await Until(()=>Enabled(chat,"send"),"Reconnect did not enable explicit resend: "+Text(chat,"status"));
            Need(Sends()==2,"Reconnect automatically resent an uncertain request.");
            Click(chat,"send");
            await Until(()=>Enabled(chat,"send") && !Visible(Field<TextBlock>(chat,"imageRetryNotice")),"Confirmed retry did not clear the notice.");
            Need(Sends()==3 && Field<StackPanel>(chat,"imageChips").Children.Count==0 &&
                DraftText(chat,"prompt")=="" && Enabled(chat,"approveBrief"),"Acknowledged retry did not clear only the delivered draft.");
            var sends=File.ReadLines(Path.Combine(root,"provider.jsonl")).Select(line=>JsonDocument.Parse(line).RootElement)
                .Where(row=>row.GetProperty("method").GetString()=="turn/start").ToArray();
            var lost=sends[1].GetProperty("params").GetProperty("input");
            var retried=sends[2].GetProperty("params").GetProperty("input");
            Need(lost[0].GetProperty("text").GetString()=="Consider this image while planning" &&
                 retried[0].GetProperty("text").GetString()!.StartsWith("Consider this image while planning",StringComparison.Ordinal) &&
                 lost[1].GetRawText()==retried[1].GetRawText(),"Explicit retry changed the entered message or selected reference.");
            Record("confirmed image resend",chat);
            Click(chat,"approveBrief");
            await Until(()=>!Visible(Field<Button>(chat,"approveBrief")) && Enabled(chat,"send") &&
                DraftText(chat,"prompt")=="Build the approved game brief.","Approval did not open the authoring connection.");
            Need(Sends()==3 && File.ReadAllText(Path.Combine(root,"guided","Game brief.md"))==Reply+"\n","Approval should persist the brief without automatically sending a build.");
            Record("approved authoring ready",chat);
            await CaptureLocalReview("approved-handoff");
            Click(chat,"send");
            await Until(()=>Sends()==4 && Enabled(chat,"send") && DraftText(chat,"prompt")=="","Explicit approved build prompt did not complete.");
            var afterApproval=File.ReadLines(Path.Combine(root,"provider.jsonl")).Select(line=>JsonDocument.Parse(line).RootElement)
                .Last(row=>row.GetProperty("method").GetString()=="turn/start");
            Need(!afterApproval.GetProperty("interview").GetBoolean() && afterApproval.GetRawText().Contains("approved this brief"),"Build request lost its approved authoring context.");
            Record("explicit approved build request",chat);
            Click(chat,"disconnect");
            await Until(()=>Enabled(chat,"connect"),"Could not reopen approved authoring for the local preflight case.");
            Click(chat,"connect");
            await Until(()=>Enabled(chat,"send"),"Approved authoring did not reconnect.");
            var briefPath=Path.Combine(root,"guided","Game brief.md");
            File.WriteAllText(briefPath,new string('x',32769));
            File.WriteAllBytes(imagePath,Convert.FromBase64String("iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAAEElEQVR4nGP4r+AARAwQCgApbgV9qgZvUAAAAABJRU5ErkJggg=="));
            Click(chat,"addImages");
            await Until(()=>Field<StackPanel>(chat,"imageChips").Children.Count==1,"Preflight image did not queue.");
            Set(chat,"prompt","Try a send after a local validation error.");
            Click(chat,"send");
            await Until(()=>!Enabled(chat,"send") && Visible(Field<Button>(chat,"reviseBrief")) && Enabled(chat,"reviseBrief"),
                "Unreadable approved brief did not retire the idle authoring connection.");
            Need(Sends()==4 && Field<StackPanel>(chat,"imageChips").Children.Count==1 &&
                !Visible(Field<TextBlock>(chat,"imageRetryNotice")) && Text(chat,"briefMessage").Contains("Review"),
                "Local rejection must keep the draft without marking it as ambiguously delivered.");
            Record("local send validation rejected",chat);
            Click(chat,"buildDirect");
            await Until(()=>Enabled(chat,"connect") && !Visible(Field<StackPanel>(chat,"briefPanel")),
                "Continue without a brief did not restore the reconnect controls.");
            Need(Sends()==4 && Field<StackPanel>(chat,"imageChips").Children.Count==1,
                "Recovering from failed local validation sent or removed the queued draft.");
            Need(Text(chat,"status")=="Connect to build directly.",
                "Direct continuation left the resolved brief failure in the status line.");
            Record("local brief rejection recovered",chat);
        }
        finally { await Close(chat); }

        var claude = NewChat(window, "claude-guided", true).Chat;
        try
        {
            SelectProvider(claude, "Claude Code");
            await Until(() => Enabled(claude, "connect") && Text(claude, "briefMessage").Contains("Plan your game with Claude Code"),
                "Claude Code guided entry did not enable Connect.");
            Click(claude, "connect");
            await Until(() => Enabled(claude, "send"), "The fake Claude interview did not connect.");
            Set(claude, "prompt", "Plan the cave with Claude");
            Click(claude, "send");
            await Until(() => Enabled(claude, "useLastReply"), "The completed ACP reply could not be used as a brief.");
            Click(claude, "useLastReply");
            await Until(() => DraftText(claude, "briefDraft") == Reply && Enabled(claude, "approveBrief"),
                "The ACP reply did not populate the editable brief.");
            var guided = Requests("session/new").Single();
            var settings = guided.GetProperty("params");
            var arguments = settings.GetProperty("mcpServers")[0].GetProperty("args").EnumerateArray()
                .Select(argument => argument.GetString());
            var options = settings.GetProperty("_meta").GetProperty("claudeCode").GetProperty("options");
            Need(arguments.SequenceEqual(new[] { "mcp", "--endpoint", "poima-ui-fake", "--review-revision", "7" }) &&
                 options.GetProperty("tools").GetArrayLength() == 0 &&
                 options.GetProperty("allowedTools").GetArrayLength() == 3,
                 "The Claude interview lost its narrowed project tools.");
            Click(claude, "approveBrief");
            await Until(() => Enabled(claude, "send") && Text(claude, "status").Contains("new Claude Code chat"),
                "Approving did not open a new Claude authoring chat.");
            var sessions = Requests("session/new");
            Need(sessions.Length == 2 && sessions[1].GetProperty("pid").GetInt32() != guided.GetProperty("pid").GetInt32() &&
                !sessions[1].GetProperty("params").TryGetProperty("_meta", out _) && Requests("session/prompt").Length == 1,
                "The Claude handoff must start a fresh unrestricted chat and await explicit Send.");
            var approved = File.ReadAllBytes(Path.Combine(root, "claude-guided", "Game brief.md"));
            var digest = Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(approved));
            Need(System.Text.Encoding.UTF8.GetString(approved) == Reply + "\n", "Approved Claude brief changed on disk.");
            Record("Claude approved chat ready", claude);
            Click(claude, "send");
            await Until(() => Requests("session/prompt").Length == 2 && Enabled(claude, "send") && DraftText(claude, "prompt") == "",
                "The explicit Claude authoring request did not finish.");
            var prompts = Requests("session/prompt");
            var authored = prompts[1].GetProperty("params").GetProperty("prompt")[0].GetProperty("text").GetString()!;
            Need(prompts[0].GetProperty("params").GetProperty("sessionId").GetString() !=
                 prompts[1].GetProperty("params").GetProperty("sessionId").GetString() &&
                 authored.Contains(Reply, StringComparison.Ordinal) && authored.Contains(digest, StringComparison.Ordinal),
                 "The new Claude authoring chat did not receive the approved brief text and identity.");
            Record("Claude explicit approved authoring", claude);
        }
        finally { await Close(claude); }

        var direct=NewChat(window,"direct",true).Chat;
        try
        {
            SelectProvider(direct, "Antigravity");
            await Task.Delay(90);
            Need(!Enabled(direct,"connect") && !Enabled(direct,"approveBrief") &&
                Enabled(direct,"buildDirect") && Text(direct,"briefMessage").Contains("Write and approve your brief below to connect to Antigravity"),
                "Alternative provider did not offer an explicit direct choice.");
            Record("alternate guided choice",direct);
            Click(direct,"buildDirect");
            await Until(()=>!Visible(Field<StackPanel>(direct,"briefPanel")) && Enabled(direct,"connect"),"Direct choice did not unlock the selected provider.");
            Need(Sends()==4 && !File.Exists(Path.Combine(root,"direct","Game brief.md")),"Direct choice wrote a brief or triggered a wire turn.");
            Record("direct build choice",direct);
            Need(Requests("session/prompt").Length == 2, "Direct choice sent an unsolicited prompt.");
            Click(direct, "connect");
            await Until(() => Enabled(direct, "send"), "Antigravity direct connection did not open.");
            Set(direct, "prompt", "Build directly in Antigravity");
            Click(direct, "send");
            await Until(() => Requests("session/prompt").Length == 3 && Enabled(direct, "send"),
                "Antigravity direct prompt did not finish.");
            var opened = Requests("session/new").Last().GetProperty("params");
            var directPrompt = Requests("session/prompt").Last().GetProperty("params").GetProperty("prompt")[0];
            Need(!opened.TryGetProperty("_meta", out _) &&
                directPrompt.GetProperty("text").GetString()!.StartsWith("Build directly in Antigravity", StringComparison.Ordinal),
                "Antigravity direct path received interview restrictions or the wrong prompt.");
            Record("Antigravity explicit direct authoring", direct);
        }
        finally { await Close(direct); }
        await VerifyManualBrief(window);
        await VerifyHomeSceneRoute(window);
        Console.WriteLine("Actual Avalonia Creator interview, manual brief, image retry, draft restoration and direct-build controls passed.");
    }

    private async Task VerifyManualBrief(Window window)
    {
        const string draft = "Explore an observatory.\nLight the beacon before walking back.";
        const string changed = "Explore an observatory.\nBring the lantern to the door.";
        const string revised = "Explore an observatory.\nBring two lanterns to the door.";
        var (chat, _) = NewChat(window, "written", true);
        var folder = Path.Combine(root, "written");
        var briefPath = Path.Combine(folder, "Game brief.md");
        var sourcePath = Path.Combine(folder, "project.poimaproject");
        var statePath = Directory.GetFiles(Path.Combine(root, "written-settings"), "*.brief", SearchOption.AllDirectories).Single();
        byte[] source = [0, 12, 33, 255];
        File.WriteAllBytes(sourcePath, source);
        var opened = Requests("session/new").Length;
        var sent = Requests("session/prompt").Length;
        var codexTurns = Sends();

        string CheckApproval(string text)
        {
            var bytes = File.ReadAllBytes(briefPath);
            var digest = Convert.ToHexStringLower(System.Security.Cryptography.SHA256.HashData(bytes));
            Need(bytes.SequenceEqual(System.Text.Encoding.UTF8.GetBytes(text + "\n")) &&
                File.ReadAllText(statePath).EndsWith("\n" + digest, StringComparison.Ordinal) &&
                File.ReadAllBytes(sourcePath).SequenceEqual(source), "Approval changed project source or saved the wrong brief identity.");
            return digest;
        }

        async Task SendApproved(string provider, string text, string digest)
        {
            Click(chat, "connect");
            await Until(() => Enabled(chat, "send") && Text(chat, "status") == $"Connected to {provider}.",
                $"Authoring did not connect to {provider}.");
            Need(Requests("session/new").Length == ++opened && Requests("session/prompt").Length == sent &&
                Sends() == codexTurns, "Connection started an unsolicited turn.");
            var session = Requests("session/new").Last().GetProperty("params");
            Need(!session.TryGetProperty("_meta", out _) &&
                !session.GetProperty("mcpServers")[0].GetProperty("args").EnumerateArray()
                    .Any(argument => argument.GetString() == "--review-revision"),
                "The approved brief opened a restricted interview session.");
            Set(chat, "prompt", "Implement the approved scope.");
            Click(chat, "send");
            await Until(() => Requests("session/prompt").Length == sent + 1 &&
                Enabled(chat, "send") && DraftText(chat, "prompt") == "", "Authoring prompt did not finish.");
            sent++;
            var payload = Requests("session/prompt").Last().GetProperty("params")
                .GetProperty("prompt")[0].GetProperty("text").GetString()!;
            Need(payload.StartsWith("Implement the approved scope.\n", StringComparison.Ordinal) &&
                payload.Contains("The creator approved this brief (SHA-256 " + digest + ").", StringComparison.Ordinal) &&
                payload.EndsWith("\n" + text + "\n", StringComparison.Ordinal),
                "The normal authoring session did not receive the exact approved context.");
        }

        try
        {
            SelectProvider(chat, "Antigravity");
            Set(chat, "briefDraft", " ");
            Need(!Enabled(chat, "approveBrief") && !Enabled(chat, "connect") && !Enabled(chat, "signIntoAntigravity"),
                "An empty brief enabled approval or unlocked Antigravity during planning.");
            Set(chat, "briefDraft", draft);
            await Until(() => Enabled(chat, "approveBrief"), "Antigravity did not allow approving a written brief offline.");
            Need(!Enabled(chat, "connect") && !File.Exists(briefPath), "An unapproved draft unlocked authoring or wrote a source file.");
            Click(chat, "approveBrief");
            await Until(() => Enabled(chat, "connect"), "Offline approval did not unlock Antigravity.");
            var originalHash = CheckApproval(draft);
            Need(Requests("session/new").Length == opened && Requests("session/prompt").Length == sent,
                "Offline approval opened a session or started a turn.");
            Record("Antigravity written brief approved offline", chat);
            await SendApproved("Antigravity", draft, originalHash);

            Click(chat, "disconnect");
            await Until(() => Enabled(chat, "connect"), "Antigravity did not disconnect.");
            await SendApproved("Antigravity", draft, originalHash);

            Click(chat, "reviseBrief");
            await Until(() => Enabled(chat, "approveBrief") && !Enabled(chat, "connect"),
                "Antigravity revision did not retire authoring and load the approved text.");
            Need(DraftText(chat, "briefDraft") == draft + "\n" && Requests("session/new").Length == opened,
                "Revising opened an unsupported interview or loaded the wrong draft.");
            var guardedState = File.ReadAllText(statePath);
            File.WriteAllText(briefPath, changed + "\n");
            Set(chat, "briefDraft", revised);
            Click(chat, "approveBrief");
            await Until(() => Text(chat, "status").Contains("changed while you were reviewing", StringComparison.Ordinal),
                "Approval did not detect an external edit during review.");
            Need(File.ReadAllText(briefPath) == changed + "\n" && File.ReadAllText(statePath) == guardedState &&
                !Enabled(chat, "connect"), "A conflicted approval overwrote the source, changed the review state or unlocked authoring.");
            Click(chat, "reviseBrief");
            await Until(() => DraftText(chat, "briefDraft") == changed + "\n", "Review did not load the changed brief.");
            Set(chat, "briefDraft", revised);
            Click(chat, "approveBrief");
            await Until(() => Enabled(chat, "connect"), "The revised approval did not unlock authoring.");
            var revisedHash = CheckApproval(revised);
            Need(revisedHash != originalHash && Requests("session/new").Length == opened &&
                Requests("session/prompt").Length == sent, "Revision approval started a session or failed to update the identity.");
            await Close(chat);

            chat = NewChat(window, "written", false).Chat;
            SelectProvider(chat, "Claude Code");
            await Until(() => Enabled(chat, "connect"), "Reopening with another provider lost the approved state.");
            await SendApproved("Claude Code", revised, revisedHash);
            CheckApproval(revised);
            Record("Manual revision reloaded in another provider", chat);
        }
        finally { await Close(chat); }
    }


    private async Task VerifyHomeSceneRoute(Window owner)
    {
        var projects = Path.Combine(root, "empty-home", "projects");
        var recent = Make("CreatorRecentProjects", projects);
        var native = Path.Combine(AppContext.BaseDirectory, "poima.exe");
        File.Copy(Path.Combine(root, "fake-provider"), native);
        if (!OperatingSystem.IsWindows())
            File.SetUnixFileMode(native, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);
        var routes = new List<(string Project, bool Advanced, bool Created)>();
        Action<object, bool, bool> collect = (project, advanced, created) =>
            routes.Add(((string)project.GetType().GetProperty("Name")!.GetValue(project)!, advanced, created));
        var open = typeof(ProbeApp).GetMethod(nameof(HomeRouteCallback), BindingFlags.NonPublic | BindingFlags.Static)!
            .MakeGenericMethod(Editor.GetType("Poima.Editor.ProjectLocation")!).Invoke(null, [collect])!;
        var home = (Window)Make("LauncherWindow", open, projects, recent);
        try
        {
            home.Show(owner);
            var mode = Field<CheckBox>(home, "advanced");
            var actions = Field<StackPanel>(home, "actions");
            var create = home.GetVisualDescendants().OfType<Button>().Single(button => Equals(button.Content, "Create project"));
            Need(!Directory.Exists(projects) && Visible(mode) && mode.IsChecked == false &&
                Equals(mode.Content, "Edit scenes in the full editor") && actions.Children[0] == mode,
                "Empty Home did not show the optional manual scene route before creation.");
            Set(home, "projectName", "Creator Default");
            create.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
            await Until(() => create.IsEffectivelyEnabled, "Default Home create did not complete.");
            Need(routes.Count == 1, "Default Home create did not route: " + Text(home, "status"));
            mode.IsChecked = true;
            Set(home, "projectName", "Manual Scene");
            create.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
            await Until(() => create.IsEffectivelyEnabled, "Manual scene Home create did not complete.");
            Need(routes.Count == 2, "Manual scene Home create did not route: " + Text(home, "status"));
            Need(routes.SequenceEqual(new[] { ("Creator Default", false, true), ("Manual Scene", true, true) }),
                "Home creation did not route the same project operation to the selected workspace.");
            observations.Add(new { stage = "empty Home default and manual scene creation routes",
                routes = routes.Select(route => new { route.Project, route.Advanced, route.Created }) });
        }
        finally
        {
            home.Close();
            File.Delete(native);
        }
    }

    private static Func<T, bool, bool, Task> HomeRouteCallback<T>(Action<object, bool, bool> collect) =>
        (project, advanced, created) =>
        {
            collect(project!, advanced, created);
            return Task.CompletedTask;
        };

}

public class Picker : DispatchProxy
{
    public string Path {get;set;}="";
    protected override object? Invoke(MethodInfo? method,object?[]? args)
    {
        if(method?.Name=="get_CanOpen")return true;
        if(method?.Name=="OpenFilePickerAsync")
        {
            var file=Create<IStorageFile,SelectedFile>();
            ((SelectedFile)(object)file).Path=Path;
            return Task.FromResult<IReadOnlyList<IStorageFile>>([file]);
        }
        throw new NotSupportedException(method?.Name);
    }
}

public class SelectedFile : DispatchProxy
{
    public string Path {get;set;}="";
    protected override object? Invoke(MethodInfo? method,object?[]? args) => method?.Name switch
    {
        "get_Name"=>System.IO.Path.GetFileName(Path),
        "OpenReadAsync"=>Task.FromResult<Stream>(File.OpenRead(Path)),
        "Dispose"=>null,
        _=>throw new NotSupportedException(method?.Name)
    };
}
