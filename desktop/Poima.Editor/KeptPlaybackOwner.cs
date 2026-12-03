// SPDX-License-Identifier: Apache-2.0
using System.Diagnostics;

namespace Poima.Editor;

internal static class KeptPlaybackOwner
{
    internal const string PresentedSignal = "poima-kept-frame-presented";
    internal const string CancelledSignal = "poima-kept-cancelled";

    internal static async Task WaitAsync(Process player, Action presented)
    {
        var diagnostics = player.StandardError.ReadToEndAsync();
        var exited = player.WaitForExitAsync();
        string? failure = null;
        try
        {
            var signal = await player.StandardOutput.ReadLineAsync().WaitAsync(TimeSpan.FromSeconds(45));
            switch (signal)
            {
                case PresentedSignal:
                    presented();
                    await exited;
                    break;
                case CancelledSignal:
                    await exited.WaitAsync(TimeSpan.FromSeconds(5));
                    break;
                case null:
                    failure = "The kept C# player closed its output before presenting a first frame.";
                    break;
                default:
                    failure = "The kept C# player returned an unexpected startup response.";
                    break;
            }
        }
        catch (TimeoutException)
        {
            failure = "The kept C# player did not finish starting or closing in time.";
        }
        if (failure is not null && !player.HasExited)
        {
            player.CloseMainWindow();
            try { await exited.WaitAsync(TimeSpan.FromSeconds(5)); }
            catch (TimeoutException)
            {
                try { player.Kill(entireProcessTree: true); }
                catch (InvalidOperationException) when (player.HasExited) { }
                await exited;
            }
        }

        string detail;
        try { detail = (await diagnostics.WaitAsync(TimeSpan.FromSeconds(5))).Trim(); }
        catch (TimeoutException) { detail = ""; }
        if (failure is not null)
            throw new InvalidOperationException(detail.Length == 0 ? failure : failure + " " + detail);
        if (player.ExitCode != 0)
            throw new InvalidOperationException(detail.Length == 0 ? "The kept C# player did not close cleanly." : detail);
    }
}
