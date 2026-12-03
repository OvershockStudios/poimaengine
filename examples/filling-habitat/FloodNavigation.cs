// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

namespace Poima.Examples;

[GameplayBuffer(typeof(float), 30)]
public partial struct FloodRouteCoordinates { }

[GameplayComponent("d802d69829c44d9fa03c3b0128077d08")]
public partial struct FloodRoute
{
    [GameplayField("00000000000000000000000000000001")] public FloodRouteCoordinates Coordinates;
    [GameplayField("00000000000000000000000000000002")] public int Cursor;
}

public struct FloodNavigationState
{
    public int Disconnected, Route, Leg, Arrived, HasCorner, Refused, Plans;
    public int PrimaryStatus, PrimaryCorners, PrimaryReads, PrimaryWater, BankPaths, BankReads;
    public int RequestBank, Interruptions;
    public double PrimaryDepth, CornerX, CornerY, CornerZ;
}

[GameModule("poima.example.flood-navigation")]
public sealed class FloodNavigationGame : Game<FloodNavigationState>, IWaterSampleGame, INavigationGame, ICharacterInputGame
{
    private const int Capacity = 10;
    private static readonly Vector3d DetachedGoal = new(8, 0, .5);
    private static readonly Vector3d Extents = new(.45, .65, .45);

    public override void Initialize(ref FloodNavigationState state) => state = default;

    public override void Tick(ref FloodNavigationState state, GameContext context)
    {
        var actor = FloodCrossingGame.Courier;
        if (state.Refused != 0 || state.Arrived != 0)
        {
            context.SetCharacterInput(actor, 0, 0);
            return;
        }

        var pose = context.Get(actor).Transform;
        var saved = context.Get<FloodRoute>(actor);
        Span<NavigationPoint> corners = stackalloc NavigationPoint[Capacity];
        if (saved.Coordinates.Count % 3 != 0)
            throw new InvalidOperationException("Saved route coordinates must be XYZ triplets.");
        int count = saved.Coordinates.Count / 3;
        for (int i = 0; i < count; ++i)
            corners[i] = new(saved.Coordinates[i * 3], saved.Coordinates[i * 3 + 1], saved.Coordinates[i * 3 + 2]);
        bool replaceRoute = false;

        Vector3d directGoal = state.Disconnected == 0 ? FloodCrossingGame.Delivery : DetachedGoal;
        if (state.Route == 0)
        {
            if (FloodCrossingGame.Walk(context, pose, FloodCrossingGame.Fork))
                return;
            var primary = Plan(context, directGoal, corners, ref state, primary: true, out count);
            if (primary == WaterCrossingStatus.Passable)
            {
                state.Route = 1;
                replaceRoute = true;
            }
            else if (primary == WaterCrossingStatus.Blocked && state.Disconnected == 0)
                state.Route = 2;
            else
            {
                state.Refused = 1;
                context.SetCharacterInput(actor, 0, 0);
                return;
            }
        }

        if (state.RequestBank != 0 && state.Route == 1 && state.Disconnected == 0)
        {
            state.Route = 2;
            state.Leg = 0;
            ++state.Interruptions;
            count = 0;
            saved.Cursor = 0;
            replaceRoute = true;
        }

        ReadOnlySpan<Vector3d> legs = state.Route == 1 ? [directGoal] : FloodCrossingGame.Bank;
        while (state.Leg < legs.Length)
        {
            if (count == 0)
            {
                if (Plan(context, legs[state.Leg], corners, ref state, primary: false, out count) != WaterCrossingStatus.Passable)
                {
                    state.Refused = 1;
                    break;
                }
                replaceRoute = true;
            }
            int previousCursor = saved.Cursor;
            var step = NavigationFollower.Advance(corners[..count], ref saved.Cursor, pose.Position, .10, .06, .20);
            if (step.Status == NavigationFollowStatus.Moving)
            {
                state.HasCorner = 1;
                (state.CornerX, state.CornerY, state.CornerZ) = (step.Target.X, step.Target.Y, step.Target.Z);
                if (!FloodCrossingGame.Walk(context, pose, step.Target, arrivalRadius: 0))
                    context.SetCharacterInput(actor, 0, 0);
                if (replaceRoute)
                    WriteRoute(context, actor, ref saved, corners[..count]);
                else if (previousCursor != saved.Cursor)
                    context.Set(actor, in saved);
                return;
            }
            count = 0;
            saved.Cursor = 0;
            ++state.Leg;
        }

        state.HasCorner = 0;
        state.Arrived = state.Refused == 0 ? 1 : 0;
        context.SetCharacterInput(actor, 0, 0);
        WriteRoute(context, actor, ref saved, []);
    }

    private static void WriteRoute(GameContext context, EntityId actor, ref FloodRoute saved, ReadOnlySpan<NavigationPoint> corners)
    {
        saved.Coordinates.Clear();
        foreach (var corner in corners)
            if (!saved.Coordinates.TryAdd(corner.X) || !saved.Coordinates.TryAdd(corner.Y) || !saved.Coordinates.TryAdd(corner.Z))
                throw new InvalidOperationException("Route did not fit its persistent buffer.");
        context.Set(actor, in saved);
    }

    private static WaterCrossingStatus Plan(GameContext context, Vector3d goal, Span<NavigationPoint> accepted,
        ref FloodNavigationState state, bool primary, out int count)
    {
        Span<NavigationPoint> corners = stackalloc NavigationPoint[Capacity];
        var path = context.FindNavigationPath(FloodCrossingGame.Courier, goal, corners, Extents);
        var water = WaterCrossing.Evaluate(context, path, corners, .25, primary ? 25 : 35, false, .07, .10);
        ++state.Plans;
        if (primary)
        {
            state.PrimaryStatus = (int)path.Status;
            state.PrimaryCorners = path.CornerCount;
            state.PrimaryReads = water.Reads;
            state.PrimaryDepth = water.MaximumDepthMeters;
            state.PrimaryWater = (int)water.Status;
        }

        count = water.Status == WaterCrossingStatus.Passable ? NavigationFollower.Accept(path, corners, accepted, .20) : 0;
        if (water.Status != WaterCrossingStatus.Passable)
            return water.Status;
        if (count == 0)
            return WaterCrossingStatus.UnusableNavigationPath;
        if (!primary && state.Route == 2)
        {
            ++state.BankPaths;
            state.BankReads += water.Reads;
        }
        return water.Status;
    }
}
