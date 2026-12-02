// SPDX-License-Identifier: Apache-2.0
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text.Json;
using Poima.Launcher;

internal static class InstallSpaceTests
{
    public static async Task RunAsync(string root, string? archiveRoot)
    {
        root = Path.GetFullPath(root);
        Directory.CreateDirectory(root);
        Require(!Directory.EnumerateFileSystemEntries(root).Any(), "Expected an empty test root.");
        var assets = Directory.CreateDirectory(archiveRoot ?? Path.Combine(root, "archives")).FullName;
        Require(!Directory.EnumerateFileSystemEntries(assets).Any(), "Expected an empty archive fixture folder.");
        var installRoot = Path.Combine(root, "installed");
        var first = Package(assets, "0.0.296");
        var next = Package(assets, "0.0.297");
        using var handler = new FixtureFeed(assets);
        using var http = new HttpClient(handler);
        var feed = new ReleaseFeed(http);
        var cluster = new InstallVolume(long.MaxValue, 4096);
        var expanded = next.Files.Values.Sum(file => cluster.PayloadAllocation(file.Bytes));
        var peak = expanded + cluster.PayloadAllocation(next.ArchiveBytes);
        Require(peak > expanded, "Fixture must allocate a separate ZIP payload.");
        Require(cluster.PayloadAllocation(4097) == 8192 && cluster.PayloadAllocation(512) == 0 &&
            new InstallVolume(long.MaxValue, 512).PayloadAllocation(768) == 0,
            "Physical allocation rounds large files per file and allows resident small files.");

        var capacity = long.MaxValue;
        var probes = new List<string>();
        Func<string, InstallVolume?> measure = path =>
        {
            probes.Add(path);
            return cluster with { Available = capacity };
        };
        var install = new EngineInstall(installRoot, feed, measure);
        await install.UpdateAsync(ReleaseChannel.Preview, false, null, null, default);
        Require(install.State() == new InstallState(first.Version), "Fixture active install could not be created.");

        handler.ShowNext = true;
        capacity = peak - 1;
        var previousRequests = handler.ArchiveRequests;
        await ExpectSpaceAsync(() => install.UpdateAsync(ReleaseChannel.Preview, false, null, null, default), "download");
        Require(handler.ArchiveRequests == previousRequests, "A short volume requested the archive.");
        ExpectPreserved();
        Require(probes.All(path => Path.GetRelativePath(installRoot, path).StartsWith(".poima-staging", StringComparison.Ordinal)),
            "Capacity was checked on the staging directory inside the install volume.");

        var phaseCalls = 0;
        var reduced = new EngineInstall(installRoot, feed, path =>
        {
            Require(Path.GetRelativePath(installRoot, path).StartsWith(".poima-staging", StringComparison.Ordinal),
                "Extraction queried the wrong volume.");
            return cluster with { Available = ++phaseCalls == 1 ? peak : expanded - 1 };
        });
        await ExpectSpaceAsync(() => reduced.UpdateAsync(ReleaseChannel.Preview, false, null, null, default), "extract");
        Require(phaseCalls == 2 && handler.ArchiveRequests == previousRequests + 1, "Extraction did not recheck capacity after download.");
        ExpectPreserved();

        var local = Path.Combine(assets, ReleaseFeed.Folder(next.Version) + ".zip");
        capacity = expanded - 1;
        await ExpectSpaceAsync(() => install.InstallPackageAsync(local, null, null, default), "ZIP");
        ExpectPreserved();
        var localDigests = new List<string>();
        var exact = new EngineInstall(installRoot, feed, path =>
        {
            localDigests.Add(Path.GetRelativePath(installRoot, path));
            Require(!File.Exists(Path.Combine(path, "release.zip")), "The offline installer allocated a duplicate ZIP.");
            return cluster with { Available = expanded };
        });
        await exact.InstallPackageAsync(local, null, null, default);
        Require(localDigests.Count == 2 && handler.ArchiveRequests == previousRequests + 1 &&
            exact.State() == new InstallState(next.Version, first.Version) &&
            exact.Installed(next.Version)!.ArchiveSha256 == next.ArchiveSha256,
            "A local ZIP with extraction-only space did not activate.");
        Require(exact.Rollback() == first.Version, "Previous engine was not preserved.");

        var otherRoot = Path.Combine(root, "exact-online");
        var onlineCalls = 0;
        var exactOnline = new EngineInstall(otherRoot, feed, _ =>
            cluster with { Available = ++onlineCalls == 1 ? peak : expanded });
        await exactOnline.UpdateAsync(ReleaseChannel.Preview, false, null, null, default);
        Require(onlineCalls == 2 && exactOnline.State().Active == next.Version,
            "An online ZIP with exactly enough space for both measured phases did not activate.");
        var activationRoot = Path.Combine(root, "activation-retry");
        var activationWrites = 0;
        var beforeActivation = handler.ArchiveRequests;
        var activation = new EngineInstall(activationRoot, feed, _ => cluster, (temporary, state) =>
        {
            if (++activationWrites == 1)
            {
                File.WriteAllText(temporary, "partial");
                throw new IOException("Synthetic disk full during state staging.", unchecked((int)0x80070070));
            }
            File.WriteAllBytes(temporary, JsonSerializer.SerializeToUtf8Bytes(state));
        });
        await ExpectSpaceAsync(() => activation.UpdateAsync(ReleaseChannel.Preview, false, null, null, default), "activate");
        Require(activation.State() == new InstallState() && activation.Installed(next.Version) is not null &&
            !Directory.EnumerateFiles(activationRoot, ".poima-state-*.tmp").Any(),
            "Activation failure left partial state or lost the verified inactive engine.");
        var activated = await activation.UpdateAsync(ReleaseChannel.Preview, false, null, null, default);
        Require(activated is { Downloaded: false } && activation.State().Active == next.Version &&
            handler.ArchiveRequests == beforeActivation + 1,
            "An activation retry with no prior engine did not reuse the validated payload.");

        var measured = InstallVolume.Measure(installRoot);
        Console.WriteLine(JsonSerializer.Serialize(new
        {
            passed = true,
            archive_volume = Path.GetPathRoot(assets),
            install_volume = Path.GetPathRoot(installRoot),
            actual_allocation_unit = measured?.AllocationUnit
        }));

        void ExpectPreserved()
        {
            var staged = Path.Combine(installRoot, ".poima-staging");
            Require(install.State() == new InstallState(first.Version) &&
                install.Installed(first.Version) is not null && install.Installed(next.Version) is null &&
                !Directory.EnumerateFileSystemEntries(staged).Any(), "Failed preflight changed the active install or left staged files.");
        }
    }

    private static async Task ExpectSpaceAsync(Func<Task> work, string phase)
    {
        try { await work(); }
        catch (InstallSpaceException error) when (error.Message.Contains(phase, StringComparison.Ordinal)) { return; }
        throw new InvalidOperationException($"Expected the {phase} space check to reject the operation.");
    }

    private static PackageInventory Package(string assets, string version)
    {
        var folder = ReleaseFeed.Folder(version);
        var archive = Path.Combine(assets, folder + ".zip");
        var paths = new[] { "Poima.Editor.exe", "poima.exe", "poima-desktop-build.json", "START.md" };
        var incompressible = new byte[8193];
        new Random(100).NextBytes(incompressible);
        var compressible = new byte[8193];
        using (var zip = ZipFile.Open(archive, ZipArchiveMode.Create))
            foreach (var path in paths)
            {
                var entry = zip.CreateEntry(folder + "/" + path);
                using var member = entry.Open();
                member.Write(path.EndsWith(".exe", StringComparison.Ordinal) ? incompressible : compressible);
            }
        using var stream = File.OpenRead(archive);
        var manifest = JsonSerializer.SerializeToUtf8Bytes(new
        {
            format = "poima.windows-release",
            version = 1,
            engine_version = version,
            archive = new { name = folder + ".zip", bytes = stream.Length, sha256 = ReleaseFeed.Hex(SHA256.HashData(stream)) },
            files = paths.Select(path => new
            {
                path,
                bytes = incompressible.Length,
                sha256 = ReleaseFeed.Hex(SHA256.HashData(
                    path.EndsWith(".exe", StringComparison.Ordinal) ? incompressible : compressible))
            })
        });
        File.WriteAllBytes(Path.ChangeExtension(archive, ".manifest.json"), manifest);
        return PackageInventory.Read(manifest, version);
    }

    private static void Require(bool condition, string message)
    {
        if (!condition) throw new InvalidOperationException(message);
    }
}
