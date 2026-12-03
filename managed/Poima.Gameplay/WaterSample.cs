// SPDX-License-Identifier: Apache-2.0
using System.Runtime.InteropServices;

namespace Poima;

/// <summary>Opts a compiled module into committed water point reads during Tick.</summary>
public interface IWaterSampleGame { }

public enum WaterColumnKind { Grid = 1, Offshore = 2, Reservoir = 3 }

public readonly record struct WaterColumn(WaterColumnKind Kind, double FloorHeightMeters,
    double SurfaceHeightMeters, double DepthMeters, Vector3d SurfaceNormal);

public readonly record struct WaterSample(bool RegionActive, WaterColumn? Column,
    double SubmersionMeters, Vector3d? CurrentMetersPerSecond)
{
    public bool IsSubmerged => SubmersionMeters > 0;
}

[StructLayout(LayoutKind.Sequential)]
internal struct NativeWaterSampleRequestV1
{
    public uint Version, Bytes;
    public Vector3d Point;
}

[StructLayout(LayoutKind.Sequential)]
internal struct NativeWaterSampleResultV1
{
    public uint Version, Bytes, Flags, Kind;
    public double Floor, Surface, Depth, Submersion;
    public Vector3d Normal, Current;
}

[StructLayout(LayoutKind.Sequential)]
internal unsafe struct NativeWaterSampleServicesV1
{
    public NativeWeatherWindServicesV1 Wind;
    public delegate* unmanaged[Cdecl]<void*, NativeWaterSampleRequestV1*, NativeWaterSampleResultV1*, NativeError*, int> Read;
}

internal static unsafe class WaterSampleServiceAbi
{
    internal const string Feature = "water_sample_v1";
    internal const uint RequiredBytes = 616;

    internal static NativeWaterSampleServicesV1* Validate(NativeServices* services)
    {
        NativeWaterSampleServicesV1 layout = default;
        NativeWaterSampleRequestV1 request = default;
        NativeWaterSampleResultV1 result = default;
        if (sizeof(NativeWaterSampleServicesV1) != RequiredBytes || (byte*)&layout.Read - (byte*)&layout != 608 ||
            sizeof(NativeWaterSampleRequestV1) != 32 || (byte*)&request.Point - (byte*)&request != 8 ||
            sizeof(NativeWaterSampleResultV1) != 96 || (byte*)&result.Flags - (byte*)&result != 8 ||
            (byte*)&result.Kind - (byte*)&result != 12 || (byte*)&result.Floor - (byte*)&result != 16 ||
            (byte*)&result.Normal - (byte*)&result != 48 || (byte*)&result.Current - (byte*)&result != 72 ||
            services == null || services->Version != ServiceAbi.Epoch || services->Bytes < RequiredBytes)
            throw new ArgumentException("Water sampling requires services epoch 7 with at least 616 bytes.");
        var api = (NativeWaterSampleServicesV1*)services;
        if (api->Read == null)
            throw new ArgumentException("Water sample callback is absent.");
        return api;
    }

    internal static WaterSample Decode(NativeWaterSampleResultV1 value)
    {
        bool active = (value.Flags & 1) != 0, hasCurrent = (value.Flags & 2) != 0;
        if (value.Version != 1 || value.Bytes != 96 || value.Kind > 3 || (value.Flags & ~3u) != 0 ||
            (!active && value.Kind != 0) || (hasCurrent && (value.Kind != 1 || !(value.Submersion > 0))) ||
            !double.IsFinite(value.Submersion) || value.Submersion < 0)
            throw new InvalidOperationException("Native water sample returned an invalid result.");
        if (value.Kind == 0)
        {
            if (value.Submersion != 0)
                throw new InvalidOperationException("Native water sample returned submersion without a column.");
            return new(active, null, 0, null);
        }
        if (!double.IsFinite(value.Floor) || !double.IsFinite(value.Surface) || !double.IsFinite(value.Depth) ||
            value.Depth < 0 || !Finite(value.Normal) || (hasCurrent && !Finite(value.Current)))
            throw new InvalidOperationException("Native water sample returned invalid column values.");
        return new(active, new((WaterColumnKind)value.Kind, value.Floor, value.Surface, value.Depth, value.Normal),
            value.Submersion, hasCurrent ? value.Current : null);
    }

    private static bool Finite(Vector3d v) => double.IsFinite(v.X) && double.IsFinite(v.Y) && double.IsFinite(v.Z);
}

public readonly unsafe ref partial struct GameContext
{
    /// <summary>Read a committed water point in world metres during Tick. At most 64 native reads per Tick.</summary>
    /// <remarks>Returns a column even above its surface. Current is available only inside configured finite-grid water.</remarks>
    public WaterSample SampleWater(Vector3d point)
    {
        RequireFeature(GameplayRequiredFeatures.WaterSample, nameof(IWaterSampleGame));
        if (!(Math.Abs(point.X) <= 1_000_000 && Math.Abs(point.Y) <= 1_000_000 && Math.Abs(point.Z) <= 1_000_000))
            throw new ArgumentOutOfRangeException(nameof(point));
        var api = WaterSampleServiceAbi.Validate(services);
        NativeWaterSampleRequestV1 request = new() { Version = 1, Bytes = 32, Point = point };
        NativeWaterSampleResultV1 result = new() { Version = 1, Bytes = 96 };
        NativeError error = default;
        Check(api->Read(services->Context, &request, &result, &error), &error);
        return WaterSampleServiceAbi.Decode(result);
    }
}
