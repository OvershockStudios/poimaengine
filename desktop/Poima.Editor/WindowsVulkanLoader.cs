// SPDX-License-Identifier: Apache-2.0
using System.Runtime.InteropServices;

namespace Poima.Editor;

internal sealed class VulkanLoaderUnavailable() : InvalidOperationException(
    "Poima couldn’t load the Windows Vulkan runtime (vulkan-1.dll). Install or update your graphics driver, then reopen Poima and try again.");

internal static class WindowsVulkanLoader
{
    internal static void RequireSystemLoader(string library = "vulkan-1.dll")
    {
        if (!NativeLibrary.TryLoad(library, typeof(WindowsVulkanLoader).Assembly,
            DllImportSearchPath.System32, out var handle)) throw new VulkanLoaderUnavailable();
        NativeLibrary.Free(handle);
    }

    // Direct project launch can fail before the managed desktop lifetime exists.
    internal static void ShowStartupFailure(VulkanLoaderUnavailable failure) =>
        MessageBox(IntPtr.Zero, failure.Message, "Poima", 0x10);

    [DllImport("user32.dll", EntryPoint = "MessageBoxW", CharSet = CharSet.Unicode, ExactSpelling = true)]
    [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
    private static extern int MessageBox(IntPtr owner, string text, string caption, uint type);
}
