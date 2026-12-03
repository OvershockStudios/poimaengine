// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Examples;

public struct FloodCrossingState
{
    public int Route, Waypoint, Arrived;
    public long DecisionTick;
    public double FordDepthAtDecision;
}

[GameModule("poima.example.flood-crossing")]
public sealed class FloodCrossingGame : Game<FloodCrossingState>, IWaterSampleGame, ICharacterInputGame
{
    private static readonly EntityId Courier = new(0, 40);
    private static readonly Vector3d Fork = new(-.65, 0, .5);
    private static readonly Vector3d Delivery = new(3.1, 0, .5);
    private static readonly Vector3d[] Ford = [Delivery];
    private static readonly Vector3d[] Bank = [new(-.65, 0, -1), new(2.65, 0, -1), new(2.65, 0, .5), Delivery];
    private const double MaximumFordDepth = .10;

    public override void Initialize(ref FloodCrossingState state) => state = default;

    public override void Tick(ref FloodCrossingState state, GameContext context)
    {
        var pose = context.Get(Courier).Transform;
        if (state.Route == 0)
        {
            if (Walk(context, pose, Fork))
                return;
            var west = context.SampleWater(new(.5, 0, .5));
            var east = context.SampleWater(new(1.5, 0, .5));
            state.FordDepthAtDecision = Math.Max(west.SubmersionMeters, east.SubmersionMeters);
            state.DecisionTick = (long)context.Tick;
            state.Route = west.Column?.Kind == WaterColumnKind.Grid && east.Column?.Kind == WaterColumnKind.Grid &&
                          state.FordDepthAtDecision <= MaximumFordDepth ? 1 : 2;
        }

        Vector3d[] waypoints = state.Route == 1 ? Ford : Bank;
        while (state.Waypoint < waypoints.Length)
        {
            if (Walk(context, pose, waypoints[state.Waypoint]))
                return;
            ++state.Waypoint;
        }
        state.Arrived = 1;
        context.SetCharacterInput(Courier, 0, 0);
    }

    private static bool Walk(GameContext context, WorldTransform pose, Vector3d target)
    {
        double dx = target.X - pose.Position.X;
        double dz = target.Z - pose.Position.Z;
        double distance = Math.Sqrt(dx * dx + dz * dz);
        if (distance < .06)
            return false;
        double yaw = Math.Atan2(-pose.Forward.X, -pose.Forward.Z);
        double desired = Math.Atan2(-dx, -dz);
        double turn = Math.Clamp(Math.IEEERemainder(desired - yaw, Math.Tau), -.12, .12);
        double next = yaw + turn;
        double scale = Math.Min(1, distance * 7) / distance;
        context.SetCharacterInput(Courier,
            (float)((Math.Cos(next) * dx - Math.Sin(next) * dz) * scale),
            (float)((-Math.Sin(next) * dx - Math.Cos(next) * dz) * scale),
            (float)(turn * 180 / Math.PI));
        return true;
    }
}
