// SPDX-License-Identifier: Apache-2.0
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

namespace Poima.Editor;

internal sealed class CreatorRecentProjects
{
    public sealed record Entry(string Name, string Manifest, string ProjectId);
    private const int MaximumProjects = 12, MaximumBytes = 64 * 1024;
    private readonly string? preferences;
    private readonly string mutexName;
    internal static StringComparer PathComparer => OperatingSystem.IsWindows()
        ? StringComparer.OrdinalIgnoreCase : StringComparer.Ordinal;

    public CreatorRecentProjects(string projectsDirectory)
    {
        var root = Path.TrimEndingDirectorySeparator(Path.GetFullPath(projectsDirectory));
        if (OperatingSystem.IsWindows()) root = root.ToUpperInvariant();
        var key = Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(root)));
        var local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
        if (Path.IsPathFullyQualified(local))
            preferences = Path.Combine(local, "Poima", "Creator", "Recent-v1", key + ".json");
        mutexName = "Poima.Creator.Recent." + key;
    }

    public Entry[] Available()
    {
        try { return Read().Where(entry => File.Exists(entry.Manifest)).ToArray(); }
        catch (Exception error) when (PreferenceFailure(error)) { return []; }
    }

    public void Remember(ProjectLocation project)
    {
        if (preferences is null) return;
        string? temporary = null;
        try
        {
            using var mutex = new Mutex(false, mutexName);
            try { if (!mutex.WaitOne(100)) return; }
            catch (AbandonedMutexException) { }
            try
            {
                var entry = new Entry(project.Name, project.Manifest, project.ProjectId);
                if (!Valid(entry)) return;
                Entry[] previous;
                try { previous = Read(); }
                catch (JsonException) { previous = []; }
                if (previous.FirstOrDefault() == entry) return;
                var updated = previous.Where(old => !PathComparer.Equals(old.Manifest, entry.Manifest)
                    && File.Exists(old.Manifest))
                    .Prepend(entry).Take(MaximumProjects).ToArray();
                var bytes = JsonSerializer.SerializeToUtf8Bytes(updated);
                if (bytes.Length > MaximumBytes) return;
                var folder = Path.GetDirectoryName(preferences)!;
                Directory.CreateDirectory(folder);
                temporary = Path.Combine(folder, ".recent-" + Guid.NewGuid().ToString("N") + ".tmp");
                using (var output = new FileStream(temporary, FileMode.CreateNew, FileAccess.Write, FileShare.None))
                    output.Write(bytes);
                File.Move(temporary, preferences, overwrite: true);
                temporary = null;
            }
            finally { mutex.ReleaseMutex(); }
        }
        catch (Exception error) when (PreferenceFailure(error)) { }
        finally
        {
            if (temporary is not null)
                try { File.Delete(temporary); }
                catch (Exception error) when (PreferenceFailure(error)) { }
        }
    }

    private Entry[] Read()
    {
        if (preferences is null || !File.Exists(preferences)) return [];
        if ((File.GetAttributes(preferences) & FileAttributes.ReparsePoint) != 0)
            throw new IOException("Recent-project preferences must be an ordinary file.");
        using var input = new FileStream(preferences, FileMode.Open, FileAccess.Read, FileShare.Read | FileShare.Delete);
        if (input.Length is < 1 or > MaximumBytes) return [];
        var bytes = new byte[(int)input.Length];
        input.ReadExactly(bytes);
        if (input.ReadByte() != -1) return [];
        return (JsonSerializer.Deserialize<Entry[]>(bytes) ?? []).OfType<Entry>().Where(Valid)
            .DistinctBy(entry => entry.Manifest, PathComparer).Take(MaximumProjects).ToArray();
    }

    private static bool Valid(Entry entry) => entry.Name is { Length: > 0 and <= 256 } &&
        entry.Manifest is { Length: > 0 and <= 4096 } && Path.IsPathFullyQualified(entry.Manifest) &&
        ProjectFiles.IsManifest(entry.Manifest) && entry.ProjectId is { Length: 32 } &&
        entry.ProjectId.All(c => char.IsAsciiHexDigitLower(c));

    private static bool PreferenceFailure(Exception error) =>
        error is IOException or UnauthorizedAccessException or JsonException or ArgumentException or NotSupportedException;
}
