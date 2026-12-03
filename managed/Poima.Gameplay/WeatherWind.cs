// SPDX-License-Identifier: Apache-2.0
using System.Runtime.InteropServices;

namespace Poima;

/// <summary>Opts into the committed horizontal environmental wind service.</summary>
public interface IWeatherWindGame { }

[StructLayout(LayoutKind.Sequential)]
internal unsafe struct NativeWeatherWindServicesV1
{
    public NativeReservoirExchangeServicesV1 Reservoir;
    public delegate* unmanaged[Cdecl]<void*, double, double, NativeError*, int> Set;
}

internal static unsafe class WeatherWindServiceAbi
{
    internal const string Feature = "weather_wind_v1";
    internal const uint RequiredBytes = 608;

    internal static NativeWeatherWindServicesV1* Validate(NativeServices* services)
    {
        NativeWeatherWindServicesV1 layout = default;
        if (sizeof(NativeWeatherWindServicesV1) != RequiredBytes ||
            (byte*)&layout.Set - (byte*)&layout != 600 || services == null ||
            services->Version != ServiceAbi.Epoch || services->Bytes < RequiredBytes)
            throw new ArgumentException("Weather wind requires services epoch 7 with at least 608 bytes.");
        var api = (NativeWeatherWindServicesV1*)services;
        if (api->Set == null)
            throw new ArgumentException("Weather wind callback is absent.");
        return api;
    }
}

public readonly unsafe ref partial struct GameContext
{
    /// <summary>Stage wind along world +X and +Z in metres per second for this completed Tick.</summary>
    public void SetWeatherWind(double xMetersPerSecond, double zMetersPerSecond)
    {
        RequireFeature(GameplayRequiredFeatures.WeatherWind, nameof(IWeatherWindGame));
        if (!double.IsFinite(xMetersPerSecond) || xMetersPerSecond is < -100 or > 100)
            throw new ArgumentOutOfRangeException(nameof(xMetersPerSecond));
        if (!double.IsFinite(zMetersPerSecond) || zMetersPerSecond is < -100 or > 100)
            throw new ArgumentOutOfRangeException(nameof(zMetersPerSecond));
        var api = WeatherWindServiceAbi.Validate(services);
        NativeError error = default;
        Check(api->Set(services->Context, xMetersPerSecond, zMetersPerSecond, &error), &error);
    }
}
