// SPDX-License-Identifier: Apache-2.0
using System.Runtime.InteropServices;

namespace Poima;

/// <summary>Opts into the native finite reservoir inventory and transfer callbacks.</summary>
public interface IReservoirExchangeGame { }

[StructLayout(LayoutKind.Sequential)]
public readonly record struct ReservoirContents(double VolumeM3, double CapacityM3);

[StructLayout(LayoutKind.Sequential)]
internal unsafe struct NativeReservoirExchangeServicesV1
{
    public NativeSolarLightingServicesV1 Solar;
    public delegate* unmanaged[Cdecl]<void*, byte*, uint, ReservoirContents*, NativeError*, int> Read;
    public delegate* unmanaged[Cdecl]<void*, byte*, uint, byte*, uint, double, double*, NativeError*, int> Exchange;
}

internal static unsafe class ReservoirExchangeServiceAbi
{
    internal const string Feature = "water_reservoir_exchange_v1";
    internal const uint RequiredBytes = 600;

    internal static NativeReservoirExchangeServicesV1* Validate(NativeServices* services)
    {
        NativeReservoirExchangeServicesV1 layout = default;
        if (sizeof(NativeReservoirExchangeServicesV1) != RequiredBytes || sizeof(ReservoirContents) != 16 ||
            (byte*)&layout.Read - (byte*)&layout != 584 || (byte*)&layout.Exchange - (byte*)&layout != 592 ||
            services == null || services->Version != ServiceAbi.Epoch || services->Bytes < RequiredBytes)
            throw new ArgumentException("Reservoir exchange requires services epoch 7 with at least 600 bytes.");
        var api = (NativeReservoirExchangeServicesV1*)services;
        if (api->Read == null || api->Exchange == null)
            throw new ArgumentException("Reservoir exchange callbacks are absent.");
        return api;
    }
}

public readonly unsafe ref partial struct GameContext
{
    /// <summary>Read the authored reservoir's current Tick-local contents, including preceding exchanges.</summary>
    public ReservoirContents GetReservoirContents(scoped ReadOnlySpan<byte> id)
    {
        RequireFeature(GameplayRequiredFeatures.ReservoirExchange, nameof(IReservoirExchangeGame));
        CheckReservoirIdLength(id, nameof(id));
        var api = ReservoirExchangeServiceAbi.Validate(services);
        ReservoirContents result = default;
        NativeError error = default;
        fixed (byte* name = id)
            Check(api->Read(services->Context, name, (uint)id.Length, &result, &error), &error);
        return result;
    }

    /// <summary>Move up to the requested cubic metres between two reservoirs. Return the admitted transfer.</summary>
    public double ExchangeReservoirWater(scoped ReadOnlySpan<byte> source, scoped ReadOnlySpan<byte> destination,
        double requestedM3)
    {
        RequireFeature(GameplayRequiredFeatures.ReservoirExchange, nameof(IReservoirExchangeGame));
        CheckReservoirIdLength(source, nameof(source));
        CheckReservoirIdLength(destination, nameof(destination));
        if (!double.IsFinite(requestedM3) || requestedM3 is <= 0 or > 1_000_000)
            throw new ArgumentOutOfRangeException(nameof(requestedM3));
        var api = ReservoirExchangeServiceAbi.Validate(services);
        double result = 0;
        NativeError error = default;
        fixed (byte* from = source, to = destination)
            Check(api->Exchange(services->Context, from, (uint)source.Length, to, (uint)destination.Length,
                requestedM3, &result, &error), &error);
        return result;
    }

    private static void CheckReservoirIdLength(ReadOnlySpan<byte> id, string argument)
    {
        if (id.Length is < 1 or > 64)
            throw new ArgumentOutOfRangeException(argument);
    }
}
