// SPDX-License-Identifier: Apache-2.0
using System.Runtime.InteropServices;
using System.Text;

namespace Poima.Launcher;

internal sealed record InstallVolume(long Available, long AllocationUnit, string? Root = null)
{
    public long PayloadAllocation(long bytes)
    {
        // Small files can be resident even on a volume with 512-byte clusters.
        // Omit files up to one cluster or a large NTFS file record from this
        // lower bound. The filesystem accounts for metadata during writes.
        if (bytes <= Math.Max(AllocationUnit, 4096)) return 0;
        return checked((bytes + AllocationUnit - 1) / AllocationUnit * AllocationUnit);
    }

    public static InstallVolume? Measure(string path)
    {
        // Both staging and publication use ordinary directories on the install
        // volume. Compressed directories have no reliable size before writing.
        if (!OperatingSystem.IsWindows() ||
            File.GetAttributes(path).HasFlag(FileAttributes.Compressed))
            return null;
        var root = VolumeRoot(path);
        if (root is null || !GetDiskFreeSpace(root, out var sectors, out var sectorBytes, out _, out _) ||
            !GetDiskFreeSpaceEx(Path.TrimEndingDirectorySeparator(path) + Path.DirectorySeparatorChar, out var available, out _, out _))
            return null;
        var unit = (long)sectors * sectorBytes;
        return unit > 0 ? new((long)Math.Min(available, long.MaxValue), unit, root) : null;
    }

    internal static string? VolumeRoot(string path)
    {
        if (!OperatingSystem.IsWindows()) return null;
        var root = new StringBuilder(32768);
        return GetVolumePathName(Path.GetFullPath(path), root, (uint)root.Capacity) ? root.ToString() : null;
    }

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetVolumePathName(string path, StringBuilder volumePath, uint capacity);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetDiskFreeSpace(string root, out uint sectorsPerCluster, out uint bytesPerSector,
        out uint freeClusters, out uint totalClusters);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    [return: MarshalAs(UnmanagedType.Bool)]
    private static extern bool GetDiskFreeSpaceEx(string directory, out ulong available, out ulong total,
        out ulong free);
}

internal sealed class InstallSpaceException : IOException
{
    public InstallSpaceException(string path, string phase, long needed, InstallVolume volume)
        : base($"{Drive(path, volume.Root)} needs {Size(needed - volume.Available)} more free space to {phase}. Free space or change the install location, then retry.")
    { }

    public InstallSpaceException(string path, string phase, IOException error)
        : base($"{Drive(path, InstallVolume.VolumeRoot(path))} ran out of space while trying to {phase}. Free space or change the install location, then retry.", error)
    { }

    internal static bool IsDiskFull(IOException error) =>
        error.HResult is unchecked((int)0x80070027) or unchecked((int)0x80070070) or unchecked((int)0x8007050F);

    private static string Drive(string path, string? volumeRoot) =>
        $"The {volumeRoot ?? Path.GetPathRoot(Path.GetFullPath(path))} drive";

    private static string Size(long bytes) => bytes switch
    {
        >= 1024 * 1024 => $"{bytes / (1024d * 1024):N1} MiB",
        >= 1024 => $"{bytes / 1024d:N1} KiB",
        _ => $"{bytes:N0} bytes"
    };
}
