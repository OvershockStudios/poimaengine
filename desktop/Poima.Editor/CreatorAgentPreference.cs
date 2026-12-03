// SPDX-License-Identifier: Apache-2.0
using System.Runtime.Versioning;
using System.Security;
using Microsoft.Win32;

namespace Poima.Editor;

[SupportedOSPlatform("windows")]
internal sealed record CreatorAgentPreference(string Provider, string? Executable)
{
    private const string Key = @"Software\Poima\Creator";
    private const string Value = "AgentConnection-v1";

    public static CreatorAgentPreference? Read()
    {
        try
        {
            using var settings = Registry.CurrentUser.OpenSubKey(Key);
            if (settings?.GetValue(Value) is not string[] { Length: 1 or 2 } saved || !KnownProvider(saved[0]))
                return null;
            return new(saved[0], saved.Length == 2 && AbsoluteExecutable(saved[1]) ? saved[1] : null);
        }
        catch (Exception error) when (Unavailable(error)) { return null; }
    }

    public static void Remember(string provider, string? executable)
    {
        if (!KnownProvider(provider)) return;
        try
        {
            using var settings = Registry.CurrentUser.CreateSubKey(Key);
            string[] selection = AbsoluteExecutable(executable) ? [provider, executable!] : [provider];
            settings.SetValue(Value, selection, RegistryValueKind.MultiString);
        }
        catch (Exception error) when (Unavailable(error)) { }
    }

    private static bool KnownProvider(string name) => name is "Codex" or "Antigravity" or "Claude Code";

    private static bool AbsoluteExecutable(string? path) =>
        path is { Length: > 0 and <= 32767 } && !path.Contains('\0') && Path.IsPathFullyQualified(path);

    private static bool Unavailable(Exception error) =>
        error is IOException or SecurityException or UnauthorizedAccessException or ArgumentException;
}
