// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

namespace Poima.Examples;

public struct FloodCrossingState
{
    public int Route, Waypoint, Arrived, FordBlocked, FordReads, BankReads;
    public long DecisionTick;
    public double FordDepthAtDecision;
}

[GameModule("poima.example.flood-crossing")]
public sealed class FloodCrossingGame : Game<FloodCrossingState>, IWaterSampleGame, ICharacterInputGame
{
    internal static readonly EntityId Courier = new(0, 40);
    internal static readonly Vector3d Fork = new(-.65, 0, .5);
    internal static readonly Vector3d Delivery = new(3.1, 0, .5);
    private static readonly Vector3d[] Ford = [Delivery];
    internal static readonly Vector3d[] Bank = [new(-.65, .35, -1), new(2.65, .35, -1), new(2.65, 0, .5), Delivery];
    private static readonly Vector3d[] FordRoute = [Fork, Delivery];
    private static readonly Vector3d[] BankRoute = [Fork, .. Bank];
    private const double MaximumFordDepth = .10;

    public override void Initialize(ref FloodCrossingState state) => state = default;

    public override void Tick(ref FloodCrossingState state, GameContext context)
    {
        var pose = context.Get(Courier).Transform;
        if (state.Route == 0)
        {
            if (pose.Position.X < -1.3)
            {
                Walk(context, pose, Fork);
                return;
            }

            var ford = WaterCrossing.Evaluate(context, FordRoute, .25, 20, state.FordBlocked != 0, .07, MaximumFordDepth);
            if (ford.Status is WaterCrossingStatus.Passable or WaterCrossingStatus.Blocked)
                state.FordBlocked = ford.Status == WaterCrossingStatus.Blocked ? 1 : 0;
            if (Walk(context, pose, Fork))
                return;

            state.FordDepthAtDecision = ford.MaximumDepthMeters;
            state.FordReads = ford.Reads;
            if (ford.Status == WaterCrossingStatus.Passable)
                state.Route = 1;
            else
            {
                var bank = WaterCrossing.Evaluate(context, BankRoute, .25, 35, false, .07, MaximumFordDepth);
                state.BankReads = bank.Reads;
                if (bank.Status != WaterCrossingStatus.Passable)
                {
                    context.SetCharacterInput(Courier, 0, 0);
                    return;
                }
                state.Route = 2;
            }
            state.DecisionTick = (long)context.Tick;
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

    internal static bool Walk(GameContext context, WorldTransform pose, Vector3d target, double arrivalRadius = .06)
    {
        double dx = target.X - pose.Position.X;
        double dz = target.Z - pose.Position.Z;
        double distance = Math.Sqrt(dx * dx + dz * dz);
        if (distance <= arrivalRadius)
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
