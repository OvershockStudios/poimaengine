// SPDX-License-Identifier: Apache-2.0
using System.Diagnostics;
using System.Runtime.InteropServices;
using Poima.Editor;

if (args is [var mode])
{
    switch (mode)
    {
        case "exit-early":
            Console.Error.WriteLine("Startup failed before rendering.");
            return 7;
        case "exit-clean":
            return 0;
        case "close-stdout":
            Console.Error.WriteLine("Child closed only stdout.");
            if (!Win32.CloseHandle(Win32.GetStdHandle(-11))) return 8;
            await Task.Delay(TimeSpan.FromSeconds(30));
            return 9;
        case "cancel":
            Console.WriteLine(KeptPlaybackOwner.CancelledSignal);
            return 0;
        case "present":
            Console.WriteLine(KeptPlaybackOwner.PresentedSignal);
            return 0;
        default:
            return 10;
    }
}

await CheckAsync("exit-early", false, "Startup failed before rendering.");
await CheckAsync("exit-clean", false, "before presenting a first frame");
await CheckAsync("close-stdout", false, "Child closed only stdout.");
await CheckAsync("cancel", false);
await CheckAsync("present", true);
Console.WriteLine("Kept playback startup and closure checks passed.");
return 0;

static async Task CheckAsync(string mode, bool expectPresented, string? expectError = null)
{
    var start = new ProcessStartInfo(Environment.ProcessPath!)
    {
        UseShellExecute = false, CreateNoWindow = true,
        RedirectStandardOutput = true, RedirectStandardError = true
    };
    start.ArgumentList.Add(mode);
    using var child = Process.Start(start) ?? throw new InvalidOperationException("Could not start the playback fixture.");
    var presented = false;
    var elapsed = Stopwatch.StartNew();
    try
    {
        await KeptPlaybackOwner.WaitAsync(child, () => presented = true).WaitAsync(TimeSpan.FromSeconds(15));
        if (expectError is not null) throw new InvalidOperationException($"Expected failure for {mode}.");
    }
    catch (InvalidOperationException failure) when (expectError is not null && failure.Message.Contains(expectError, StringComparison.Ordinal))
    {
        if (!child.HasExited || elapsed.Elapsed >= TimeSpan.FromSeconds(15))
            throw new InvalidOperationException($"Child {mode} escaped bounded shutdown.", failure);
    }
    finally
    {
        if (!child.HasExited)
        {
            child.Kill(entireProcessTree: true);
            await child.WaitForExitAsync();
        }
    }
    if (presented != expectPresented) throw new InvalidOperationException($"Unexpected presentation callback for {mode}.");
}

internal static class Win32
{
    [DllImport("kernel32.dll")]
    internal static extern IntPtr GetStdHandle(int identifier);

    [DllImport("kernel32.dll")]
    [return: MarshalAs(UnmanagedType.Bool)]
    internal static extern bool CloseHandle(IntPtr handle);
}
