// SPDX-License-Identifier: Apache-2.0
using System.Text.Json;

namespace Poima.Editor;

internal static class VerifiedPlaySelection
{
    public static bool Matches(JsonElement latest, string manifest, string bundleHash, long revision) =>
        latest.ValueKind == JsonValueKind.Object &&
        latest.GetProperty("bundle_sha256").GetString() == bundleHash &&
        latest.GetProperty("revision").GetInt64() == revision &&
        string.Equals(Path.GetFullPath(latest.GetProperty("game_manifest").GetString()!), Path.GetFullPath(manifest),
            OperatingSystem.IsWindows() ? StringComparison.OrdinalIgnoreCase : StringComparison.Ordinal);
}
