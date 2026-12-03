// SPDX-License-Identifier: Apache-2.0
using System.Diagnostics;
using System.Net;
using System.Security.Cryptography;
using System.Text.Json;
using Poima.Launcher;

if (args is ["--space", ..] && args.Length is 2 or 3)
{
    await InstallSpaceTests.RunAsync(args[1], args.Length == 3 ? args[2] : null);
    return;
}

if (args is ["--local", var firstArchive, var nextArchive, var root])
{
    await LocalInstallTests.RunAsync(firstArchive, nextArchive, root);
    return;
}

var (handler, installRoot) = args switch
{
    ["--feed", var originalArchive, var updateArchive, var output] =>
        (new FixtureFeed(originalArchive, updateArchive), output),
    [var assets, var output] => (new FixtureFeed(assets), output),
    _ => throw new ArgumentException("Supply a release asset folder and new installation root, or --feed FIRST_ZIP NEXT_ZIP NEW_ROOT.")
};
Directory.CreateDirectory(installRoot);
Require(!Directory.EnumerateFileSystemEntries(installRoot).Any(), "The test installation root must be empty.");
using var deadline = new CancellationTokenSource(TimeSpan.FromMinutes(8));
using var fixture = new HttpClient(handler);
var feed = new ReleaseFeed(fixture);
var install = new EngineInstall(installRoot, feed);
var cancel = deadline.Token;
var results = new List<string>();
var firstVersion = handler.FirstVersion;
var nextVersion = handler.NextVersion;
const string absentVersion = "9.9.9";

handler.ShowFirst = false;
var noRelease = await install.UpdateAsync(ReleaseChannel.Preview, false, null, null, cancel);
Require(noRelease is { Version: null, Downloaded: false } && install.State() == new InstallState() &&
    handler.ArchiveRequests == 0 && handler.InventoryRequests == 0, "Empty feed should leave a fresh installer without an active engine");
handler.ShowFirst = true;
results.Add("empty_preview_feed_preserves_fresh_install");

var first = await install.UpdateAsync(ReleaseChannel.Preview, false, null, null, cancel);
Require(first is { Downloaded: true } && first.Version == firstVersion && install.State().Active == first.Version, "First preview installation");
Require(await NativeVersion(first.Version) == firstVersion, "First installed engine runs");
results.Add("first_preview_install_and_native_engine");

var unchanged = await install.UpdateAsync(ReleaseChannel.Preview, true, null, null, cancel);
Require(unchanged is { Downloaded: false } && unchanged.Version == firstVersion && handler.ArchiveRequests == 1 &&
    handler.InventoryRequests == 1, "Unchanged tag made no asset requests");
results.Add("no_download_for_same_version");

var missing = await install.UpdateAsync(ReleaseChannel.Stable, false, null, null, cancel);
Require(missing.Version is null && install.State().Active == first.Version, "Unavailable stable channel preserved preview");
results.Add("empty_stable_channel_preserves_active");

handler.ShowNext = true;
handler.StableMetadata = true;
Require((await feed.LatestAsync(ReleaseChannel.Stable, cancel))?.Version == "1.0.0", "Stable selects its own release");
Require((await feed.LatestAsync(ReleaseChannel.Preview, cancel))?.Version == nextVersion, "Preview traverses release pages");
handler.StableMetadata = false;
results.Add("stable_and_preview_selection_with_pagination");

using (var interrupted = CancellationTokenSource.CreateLinkedTokenSource(cancel))
{
    try
    {
        await install.UpdateAsync(ReleaseChannel.Preview, false, null,
            new ImmediateProgress<double>(_ => interrupted.Cancel()), interrupted.Token);
        throw new InvalidOperationException("Cancel during archive transfer unexpectedly completed.");
    }
    catch (OperationCanceledException) when (interrupted.IsCancellationRequested) { }
}
Require(install.State().Active == first.Version && install.Executable(nextVersion) is null &&
    !Directory.EnumerateFileSystemEntries(Path.Combine(installRoot, ".poima-staging")).Any(), "Leaving no partial activation or staging");
results.Add("interrupted_download_keeps_active_and_cleans_staging");

handler.BadArchive = true;
try
{
    await install.UpdateAsync(ReleaseChannel.Preview, false, null, null, cancel);
    throw new InvalidOperationException("A corrupt archive was accepted.");
}
catch (InvalidDataException) { }
Require(install.State().Active == first.Version && install.Executable(nextVersion) is null, "Corrupt download never becomes active");
handler.BadArchive = false;
results.Add("corrupt_archive_rejected");

handler.BadFileInventory = true;
try
{
    await install.UpdateAsync(ReleaseChannel.Preview, false, null, null, cancel);
    throw new InvalidOperationException("A valid archive with a bad inventory was accepted.");
}
catch (InvalidDataException) { }
Require(install.State().Active == first.Version && install.Executable(nextVersion) is null &&
    !Directory.EnumerateFileSystemEntries(Path.Combine(installRoot, ".poima-staging")).Any(), "Failed extracted-file check preserves first engine");
handler.BadFileInventory = false;
results.Add("individual_file_digest_rejected_after_archive_passed");

var updated = await install.UpdateAsync(ReleaseChannel.Preview, true, null, null, cancel);
Require(updated is { Downloaded: true } && updated.Version == nextVersion &&
    install.State() == new InstallState(nextVersion, firstVersion), "Changed tag activates after verification");
Require(await NativeVersion(updated.Version) == nextVersion && await NativeVersion(first.Version) == firstVersion,
    "Both installed native engines run");
results.Add("update_preserves_working_prior_engine");

Require(install.Rollback() == first.Version && install.State().Active == firstVersion, "Rollback restores previous engine");
var held = await install.UpdateAsync(ReleaseChannel.Preview, true, null, null, cancel);
Require(held.Held && install.State().Active == first.Version, "Automatic update respects rollback");
var downloads = handler.ArchiveRequests;
var retry = await install.UpdateAsync(ReleaseChannel.Preview, false, null, null, cancel);
Require(retry is { Downloaded: false } && retry.Version == nextVersion && handler.ArchiveRequests == downloads &&
    install.State().Active == nextVersion, "Explicit reactivation uses verified cached install");
results.Add("rollback_persists_until_explicit_reactivation");

var projectPin = new ProjectEnginePin(first.Version!, install.Installed(first.Version)!.ArchiveSha256);
Require(projectPin.ArchiveSha256 is not null, "The original install records its archive digest");
var selectedState = install.State();
var versionFolder = Path.GetDirectoryName(install.Executable(first.Version))!;
// Both installers have already launched and their original archives remain
// available. Retire the test-owned installed copy before exact-tag recovery.
Directory.Delete(versionFolder, recursive: true);
Require(install.ProjectEngine(projectPin) is null, "The remembered installation is missing");

var lookups = handler.VersionRequests.Count;
var checksBeforeAssets = (handler.InventoryRequests, handler.ArchiveRequests);
foreach (var (pin, message) in new[]
{
    (new ProjectEnginePin(absentVersion, null), "No public Windows package"),
    (new ProjectEnginePin(first.Version!, new string('0', 64)), "original Poima")
})
{
    try
    {
        await install.RestoreProjectEngineAsync(pin, null, null, cancel);
        throw new InvalidOperationException("An unavailable project pin unexpectedly installed.");
    }
    catch (InvalidOperationException error) when (error.Message.Contains(message, StringComparison.Ordinal)) { }
    catch (InvalidDataException error) when (error.Message.Contains(message, StringComparison.Ordinal)) { }
}
Require((handler.InventoryRequests, handler.ArchiveRequests) == checksBeforeAssets &&
    install.State() == selectedState && install.ProjectEngine(projectPin) is null,
    "Missing release and archive mismatch preserve the current selection without downloading assets");
results.Add("exact_tag_unavailable_or_wrong_archive_keeps_active");

var recovered = await install.RestoreProjectEngineAsync(projectPin, null, null, cancel);
Require(recovered is { Downloaded: true } && recovered.Version == firstVersion && install.State() == selectedState &&
    install.ProjectEngine(projectPin)?.ArchiveSha256 == projectPin.ArchiveSha256 &&
    await NativeVersion(recovered.Version) == projectPin.Version,
    "Exact release restoration starts the original project engine and leaves the active selection alone");
var cached = await install.RestoreProjectEngineAsync(projectPin, null, null, cancel);
Require(!cached.Downloaded && handler.VersionRequests.Skip(lookups).SequenceEqual(new[] { absentVersion, firstVersion, firstVersion }),
    "Exact release restoration uses the tag endpoint and reuses the verified installed package");
results.Add("exact_tag_recovers_project_without_activating");

foreach (var path in new[] { "../poima.exe", "/poima.exe", "C:/poima.exe", "runtime\\poima.exe", "NUL.txt",
    "foo./poima.exe", "foo//poima.exe", "foo/open:stream", "com¹.txt", ".poima-install.json" })
    Require(!PackageInventory.SafePath(path), $"Windows path validation rejected {path}");
Require(PackageInventory.SafePath("samples/Collection Room/runtime/bin/poima.exe"), "Real path allowed");
results.Add("windows_archive_path_bounds");

Console.WriteLine(JsonSerializer.Serialize(new
{
    passed = true, tests = results, archive_requests = handler.ArchiveRequests,
    inventory_requests = handler.InventoryRequests, tag_lookups = handler.VersionRequests, file_counts = handler.FileCounts,
    active = install.State().Active, previous = install.State().Previous,
    scope = "Windows installation and native process startup with a controlled GitHub HTTP fixture and original archives"
}));

async Task<string> NativeVersion(string? version)
{
    var editor = install.Executable(version) ?? throw new InvalidOperationException("Expected an installed executable.");
    using var process = Process.Start(new ProcessStartInfo(Path.Combine(Path.GetDirectoryName(editor)!, "poima.exe"), "version")
    {
        UseShellExecute = false, RedirectStandardOutput = true, CreateNoWindow = true
    })!;
    var text = await process.StandardOutput.ReadToEndAsync(cancel);
    await process.WaitForExitAsync(cancel);
    Require(process.ExitCode == 0, "Native CLI exits successfully");
    using var reply = JsonDocument.Parse(text);
    Require(reply.RootElement.GetProperty("status").GetString() == "ok", "Native CLI returns a successful reply");
    return reply.RootElement.GetProperty("result").GetProperty("version").GetString()!;
}

static void Require(bool condition, string detail)
{
    if (!condition) throw new InvalidOperationException(detail);
}

sealed class ImmediateProgress<T>(Action<T> report) : IProgress<T>
{
    public void Report(T value) => report(value);
}

sealed class FixtureFeed : HttpMessageHandler
{
    private const string Repository = "OvershockStudios/poimaengine";
    private readonly Dictionary<string, string> archivePaths = new();
    private readonly Dictionary<string, (long Bytes, string Sha)> archives = new();
    private readonly Dictionary<string, byte[]> inventories = new();

    public string FirstVersion { get; }
    public string NextVersion { get; }
    public bool ShowFirst { get; set; } = true;
    public bool ShowNext { get; set; }
    public bool StableMetadata { get; set; }
    public bool BadArchive { get; set; }
    public bool BadFileInventory { get; set; }
    public int ArchiveRequests { get; private set; }
    public int InventoryRequests { get; private set; }
    public List<string> VersionRequests { get; } = new();
    public Dictionary<string, int> FileCounts { get; } = new();

    public FixtureFeed(string assets) : this(
        Path.Combine(assets, ReleaseFeed.Folder("0.0.296") + ".zip"),
        Path.Combine(assets, ReleaseFeed.Folder("0.0.297") + ".zip")) { }

    public FixtureFeed(string firstArchive, string nextArchive)
    {
        FirstVersion = AddPackage(firstArchive);
        NextVersion = AddPackage(nextArchive);
        var first = EngineVersion.Parse(FirstVersion);
        var next = EngineVersion.Parse(NextVersion);
        if (first is null || next is null || first.Stable || next.Stable || next.CompareTo(first) <= 0)
            throw new ArgumentException("Use two increasing preview builds.");
    }

    private string AddPackage(string path)
    {
        var bytes = File.ReadAllBytes(Path.ChangeExtension(path, ".manifest.json"));
        using var document = JsonDocument.Parse(bytes);
        var root = document.RootElement;
        var version = root.GetProperty("engine_version").GetString()!;
        var archive = root.GetProperty("archive");
        if (Path.GetFileName(path) != ReleaseFeed.Folder(version) + ".zip")
            throw new ArgumentException("Use the package's original ZIP filename.");
        archivePaths.Add(version, path);
        archives.Add(version, (archive.GetProperty("bytes").GetInt64(), archive.GetProperty("sha256").GetString()!));
        inventories.Add(version, bytes);
        FileCounts.Add(version, root.GetProperty("files").GetArrayLength());
        return version;
    }

    protected override Task<HttpResponseMessage> SendAsync(HttpRequestMessage request, CancellationToken cancel)
    {
        cancel.ThrowIfCancellationRequested();
        var uri = request.RequestUri!;
        HttpResponseMessage response;
        if (uri.Host == "api.github.com" &&
            uri.AbsolutePath.StartsWith($"/repos/{Repository}/releases/tags/v", StringComparison.Ordinal))
        {
            var version = uri.Segments[^1][1..];
            VersionRequests.Add(version);
            response = archives.ContainsKey(version)
                ? new(HttpStatusCode.OK) { Content = new ByteArrayContent(JsonSerializer.SerializeToUtf8Bytes(Release(version, version, true))) }
                : new(HttpStatusCode.NotFound);
        }
        else if (uri.Host == "api.github.com")
        {
            var page = uri.Query.EndsWith("page=1", StringComparison.Ordinal);
            var releases = new List<object>();
            if (page)
            {
                if (ShowFirst) releases.Add(Release(FirstVersion, FirstVersion, true));
                if (StableMetadata) releases.Add(Release("1.0.0", FirstVersion, false));
            }
            else if (ShowNext) releases.Add(Release(NextVersion, NextVersion, true));
            response = new(HttpStatusCode.OK) { Content = new ByteArrayContent(JsonSerializer.SerializeToUtf8Bytes(releases)) };
            if (page && ShowNext)
                response.Headers.TryAddWithoutValidation("Link", $"<https://api.github.com/repos/{Repository}/releases?per_page=100&page=2>; rel=\"next\"");
        }
        else
        {
            if (uri.Host != "github.com") throw new InvalidOperationException("Unexpected release host.");
            var tag = uri.Segments[^2].Trim('/');
            var version = tag[1..];
            if (uri.AbsolutePath.EndsWith(".manifest.json", StringComparison.Ordinal))
            {
                ++InventoryRequests;
                response = new(HttpStatusCode.OK) { Content = new ByteArrayContent(Inventory(version)) };
            }
            else
            {
                ++ArchiveRequests;
                Stream content = BadArchive ? new MemoryStream([1, 2, 3]) :
                    File.OpenRead(archivePaths[version]);
                response = new(HttpStatusCode.OK) { Content = new StreamContent(content) };
            }
        }
        response.RequestMessage = request;
        return Task.FromResult(response);
    }

    private byte[] Inventory(string version)
    {
        if (!BadFileInventory || version != NextVersion) return inventories[version];
        var node = System.Text.Json.Nodes.JsonNode.Parse(inventories[version])!;
        node["files"]![0]!["sha256"] = new string('0', 64);
        return JsonSerializer.SerializeToUtf8Bytes(node);
    }

    private object Release(string version, string source, bool preview)
    {
        var prefix = ReleaseFeed.Folder(version);
        var inventory = Inventory(source);
        return new
        {
            tag_name = "v" + version, draft = false, prerelease = preview,
            assets = new[]
            {
                Asset(prefix + ".zip", archives[source].Bytes, archives[source].Sha),
                Asset(prefix + ".manifest.json", inventory.LongLength, ReleaseFeed.Hex(SHA256.HashData(inventory)))
            }
        };

        object Asset(string name, long size, string sha) => new
        {
            name, state = "uploaded", size, digest = "sha256:" + sha,
            browser_download_url = $"https://github.com/{Repository}/releases/download/v{version}/{name}"
        };
    }
}
