// SPDX-License-Identifier: Apache-2.0
using System.Numerics;
using Poima;

namespace Poima.Examples;

public struct FillingHabitatState
{
    public double Floor, Surface, Depth, Submersion, CurrentX, CurrentZ, TankBefore, TankAfter, Transferred;
    public double AtSurface, BelowBed, OffshoreDepth;
    public int HasCurrent, DryGridColumn, OutsideRegion, OutsideColumn, OutsideCurrent;
}

[GameModule("poima.example.filling-habitat")]
public sealed class FillingHabitatGame : Game<FillingHabitatState>, IWaterSampleGame, IReservoirExchangeGame
{
    private static readonly EntityId Marker = new(0, 2);
    private static readonly Vector3d Tank = new(3.25, .1, .5);

    public override void Initialize(ref FillingHabitatState state) => state = default;

    public override void Tick(ref FillingHabitatState state, GameContext context)
    {
        WaterSample sample = context.SampleWater(new(.75, .1, .5));
        WaterColumn grid = sample.Column ?? throw new InvalidOperationException("The marker needs a grid column.");
        if (grid.Kind != WaterColumnKind.Grid)
            throw new InvalidOperationException("The marker needs finite-grid water.");
        state.Floor = grid.FloorHeightMeters;
        state.Surface = grid.SurfaceHeightMeters;
        state.Depth = grid.DepthMeters;
        state.Submersion = sample.SubmersionMeters;
        state.HasCurrent = sample.CurrentMetersPerSecond.HasValue ? 1 : 0;
        state.CurrentX = sample.CurrentMetersPerSecond?.X ?? 0;
        state.CurrentZ = sample.CurrentMetersPerSecond?.Z ?? 0;
        state.AtSurface = context.SampleWater(new(.75, state.Surface, .5)).SubmersionMeters;
        state.BelowBed = context.SampleWater(new(.75, state.Floor - .01, .5)).SubmersionMeters;
        WaterSample dry = context.SampleWater(new(1.75, 1, .5));
        state.DryGridColumn = dry.Column?.Kind == WaterColumnKind.Grid && !dry.IsSubmerged &&
                              !dry.CurrentMetersPerSecond.HasValue ? 1 : 0;
        WaterSample outside = context.SampleWater(new(8, .1, .5));
        state.OutsideRegion = outside.RegionActive ? 1 : 0;
        state.OutsideColumn = outside.Column.HasValue ? 1 : 0;
        state.OutsideCurrent = outside.CurrentMetersPerSecond.HasValue ? 1 : 0;

        WaterSample offshore = context.SampleWater(new(-.5, .1, .5));
        if (offshore.Column is not { Kind: WaterColumnKind.Offshore } sea || !offshore.IsSubmerged ||
            offshore.CurrentMetersPerSecond.HasValue || sea.SurfaceNormal != new Vector3d(0, 1, 0))
            throw new InvalidOperationException("Expected a flat offshore column without grid current.");
        state.OffshoreDepth = sea.DepthMeters;

        state.TankBefore = TankSurface(context.SampleWater(Tank));
        if (context.Tick == 0)
            state.Transferred = context.ExchangeReservoirWater("buffer"u8, "tank"u8, .2);
        state.TankAfter = TankSurface(context.SampleWater(Tank));
        context.MoveKinematic(Marker, new(.75, state.Surface - .15, .5), Quaternion.Identity, 1);
    }

    private static double TankSurface(WaterSample sample) =>
        sample.Column is { Kind: WaterColumnKind.Reservoir } tank && sample.IsSubmerged &&
        !sample.CurrentMetersPerSecond.HasValue && tank.SurfaceNormal == new Vector3d(0, 1, 0)
            ? tank.SurfaceHeightMeters : throw new InvalidOperationException("Expected submerged reservoir water.");
}

public struct WaterSampleProbeState
{
    public int Observed;
}

[GameModule("poima.example.water-sample-unbound")]
public sealed class WaterSampleUnboundGame : Game<WaterSampleProbeState>, IWaterSampleGame
{
    public override void Initialize(ref WaterSampleProbeState state) => state = default;

    public override void Tick(ref WaterSampleProbeState state, GameContext context)
    {
        WaterSample dry = context.SampleWater(default);
        state.Observed = dry is { RegionActive: false, Column: null, IsSubmerged: false, CurrentMetersPerSecond: null }
            ? 1 : throw new InvalidOperationException("Expected a runtime with no water binding.");
    }
}

[GameModule("poima.example.water-sample-budget")]
public sealed class WaterSampleBudgetGame : Game<WaterSampleProbeState>, IWaterSampleGame
{
    public override void Initialize(ref WaterSampleProbeState state) => state = default;

    public override void Tick(ref WaterSampleProbeState state, GameContext context)
    {
        for (int i = 0; i <= 64; ++i)
        {
            _ = context.SampleWater(default);
            ++state.Observed;
        }
    }
}
