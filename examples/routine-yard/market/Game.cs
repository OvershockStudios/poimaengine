// SPDX-License-Identifier: Apache-2.0
using System.Numerics;
using Poima;
using Poima.Ai;

namespace Poima.Examples;

[GameplayBuffer(typeof(float), 30)]
public partial struct MarketCorners { }

[GameplayComponent("4bc3ea2add344845bec225bfd00d8f22")]
public partial struct MarketRoute
{
    [GameplayField("00000000000000000000000000000001")] public MarketCorners Coordinates;
    [GameplayField("00000000000000000000000000000002")] public int Cursor;
}

public struct MarketState
{
    public long ClockMilliseconds;
    public EntityId Destination;
    public int Activity, Arrived, Plans, ShutterOpen, ShutterChanges, RouteRefused;
}

[GameModule("poima.example.market-routine")]
public sealed class MarketRoutineGame : Game<MarketState>, INavigationGame, ICharacterInputGame
{
    private const int Home = 1, Stall = 2;
    private static readonly EntityId Vendor = new(0, 10);
    private static readonly EntityId Shutter = new(0, 20);
    private static readonly DailyDestinationSchedule Schedule = new(
        [new(Home, new(0, 11)), new(Stall, new(0, 12))],
        fallbackActivityId: Home, windows: [new(1438, 2, Stall)]);

    public override void Initialize(ref MarketState state) => state = new() { ClockMilliseconds = 1438 * 60_000L - 1000 };

    public override void Tick(ref MarketState state, GameContext context)
    {
        state.ClockMilliseconds += 1000;
        var decision = Schedule.Resolve(state.ClockMilliseconds / 60_000);
        var actor = context.Get(Vendor).Transform;
        var route = context.Get<MarketRoute>(Vendor);
        Span<NavigationPoint> corners = stackalloc NavigationPoint[10];
        int count = route.Coordinates.Count / 3;
        if (route.Coordinates.Count % 3 != 0)
            throw new InvalidOperationException("Market route must contain XYZ triplets.");
        bool changed = state.Activity != decision.Routine.EffectiveActivityId;
        if (changed)
        {
            state.Activity = decision.Routine.EffectiveActivityId;
            state.Destination = decision.Destination;
            state.Arrived = 0;
            ++state.Plans;
            Span<NavigationPoint> queried = stackalloc NavigationPoint[10];
            var goal = context.Get(state.Destination).Transform.Position;
            var path = context.FindNavigationPath(Vendor, goal, queried, new(.5, .6, .5));
            count = NavigationFollower.Accept(path, queried, corners, .20);
            state.RouteRefused = count == 0 ? 1 : 0;
            route.Cursor = 0;
            route.Coordinates.Clear();
            foreach (var corner in corners[..count])
                if (!route.Coordinates.TryAdd(corner.X) || !route.Coordinates.TryAdd(corner.Y) || !route.Coordinates.TryAdd(corner.Z))
                    throw new InvalidOperationException("Market route exceeds its saved capacity.");
        }
        else
        {
            for (int i = 0; i < count; ++i)
                corners[i] = new(route.Coordinates[3 * i], route.Coordinates[3 * i + 1], route.Coordinates[3 * i + 2]);
        }

        int previousCursor = route.Cursor;
        var step = NavigationFollower.Advance(corners[..count], ref route.Cursor, actor.Position, .10, .06, .20);
        state.Arrived = step.Status == NavigationFollowStatus.Arrived ? 1 : 0;
        if (changed || route.Cursor != previousCursor)
            context.Set(Vendor, in route);
        if (step.Status == NavigationFollowStatus.Moving)
            Move(context, actor, step.Target);
        else
            context.SetCharacterInput(Vendor, 0, 0);

        int open = state.Activity == Stall && state.Arrived != 0 ? 1 : 0;
        if (open != state.ShutterOpen)
        {
            state.ShutterOpen = open;
            ++state.ShutterChanges;
            context.MoveKinematic(Shutter, new(2, open == 1 ? 2.55 : .90, -1.15), Quaternion.Identity, 18);
        }
    }

    private static void Move(GameContext context, WorldTransform actor, Vector3d target)
    {
        double dx = target.X - actor.Position.X, dz = target.Z - actor.Position.Z;
        double distance = Math.Sqrt(dx * dx + dz * dz);
        double heading = Math.Atan2(-actor.Forward.X, -actor.Forward.Z);
        double desired = Math.Atan2(-dx, -dz);
        double turn = Math.Clamp(Math.IEEERemainder(desired - heading, Math.Tau), -.13, .13);
        double yaw = heading + turn;
        double scale = distance == 0 ? 0 : Math.Min(1, distance * 7) / distance;
        context.SetCharacterInput(Vendor, (float)((Math.Cos(yaw) * dx - Math.Sin(yaw) * dz) * scale),
            (float)((-Math.Sin(yaw) * dx - Math.Cos(yaw) * dz) * scale), (float)(turn * 180 / Math.PI));
    }
}
