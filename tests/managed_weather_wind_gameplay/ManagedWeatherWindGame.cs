// SPDX-License-Identifier: Apache-2.0
using Poima.Weather;

namespace Poima.Tests;

public struct ManagedWeatherWindState
{
    public long WorldMilliseconds;
    public double LastWindX;
    public double LastWindZ;
}

[GameModule("poima.test.managed-weather-wind")]
public sealed class ManagedWeatherWindGame : Game<ManagedWeatherWindState>, IWeatherWindGame
{
    private static readonly WeatherSchedule Forecast = new(6, 60, 12, new WeatherWeights(0, 0, 0, 1));

    public override void Initialize(ref ManagedWeatherWindState state) => state.WorldMilliseconds = 30_000;

    public override void Tick(ref ManagedWeatherWindState state, GameContext context)
    {
        var weather = Forecast.Sample(state.WorldMilliseconds).Conditions;
        context.SetWeatherWind(weather.WindX, weather.WindZ);
        state.LastWindX = weather.WindX;
        state.LastWindZ = weather.WindZ;
        state.WorldMilliseconds += 30_000;
    }
}
