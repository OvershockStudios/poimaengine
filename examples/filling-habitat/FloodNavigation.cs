// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

namespace Poima.Examples;

public struct FloodNavigationState
{
    public int Disconnected, Route, Leg, Arrived, HasCorner, Refused, Plans;
    public int PrimaryStatus, PrimaryCorners, PrimaryReads, PrimaryWater, BankPaths, BankReads;
    public double PrimaryDepth, CornerX, CornerY, CornerZ;
}

[GameModule("poima.example.flood-navigation")]
public sealed class FloodNavigationGame : Game<FloodNavigationState>, IWaterSampleGame, INavigationGame, ICharacterInputGame
{
    private static readonly Vector3d DetachedGoal = new(8, 0, .5);
    private static readonly Vector3d Extents = new(.45, .65, .45);

    public override void Initialize(ref FloodNavigationState state) => state = default;

    public override void Tick(ref FloodNavigationState state, GameContext context)
    {
        if (state.Refused != 0 || state.Arrived != 0)
        {
            context.SetCharacterInput(FloodCrossingGame.Courier, 0, 0);
            return;
        }

        var pose = context.Get(FloodCrossingGame.Courier).Transform;
        Vector3d directGoal = state.Disconnected == 0 ? FloodCrossingGame.Delivery : DetachedGoal;
        if (state.Route == 0)
        {
            if (FloodCrossingGame.Walk(context, pose, FloodCrossingGame.Fork))
                return;
            var primary = Plan(context, pose.Position, directGoal, ref state, primary: true);
            if (primary == WaterCrossingStatus.Passable)
                state.Route = 1;
            else if (primary == WaterCrossingStatus.Blocked && state.Disconnected == 0)
                state.Route = 2;
            else
            {
                state.Refused = 1;
                context.SetCharacterInput(FloodCrossingGame.Courier, 0, 0);
                return;
            }
        }

        // Continue the accepted primary query toward its original goal.
        ReadOnlySpan<Vector3d> legs = state.Route == 1 ? [directGoal] : FloodCrossingGame.Bank;
        if (state.HasCorner != 0)
        {
            if (FloodCrossingGame.Walk(context, pose, new(state.CornerX, state.CornerY, state.CornerZ)))
                return;
            state.HasCorner = 0;
        }

        while (state.Leg < legs.Length && Reached(pose.Position, legs[state.Leg]))
            ++state.Leg;
        if (state.Leg == legs.Length)
            state.Arrived = 1;
        else if (Plan(context, pose.Position, legs[state.Leg], ref state, primary: false) == WaterCrossingStatus.Passable &&
                 state.HasCorner != 0 &&
                 FloodCrossingGame.Walk(context, pose, new(state.CornerX, state.CornerY, state.CornerZ)))
            return;
        else
            state.Refused = 1;
        context.SetCharacterInput(FloodCrossingGame.Courier, 0, 0);
    }

    private static WaterCrossingStatus Plan(GameContext context, Vector3d position, Vector3d goal,
        ref FloodNavigationState state, bool primary)
    {
        Span<NavigationPoint> corners = stackalloc NavigationPoint[24];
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

        if (water.Status != WaterCrossingStatus.Passable)
            return water.Status;
        if (path.StartProjectionDistance is not <= .20 || path.EndProjectionDistance is not <= .20)
            return WaterCrossingStatus.UnusableNavigationPath;
        if (!primary && state.Route == 2)
        {
            ++state.BankPaths;
            state.BankReads += water.Reads;
        }
        foreach (NavigationPoint corner in corners[..path.CornerCount])
        {
            Vector3d target = new(corner.X, corner.Y, corner.Z);
            if (Reached(position, target))
                continue;
            state.HasCorner = 1;
            (state.CornerX, state.CornerY, state.CornerZ) = (target.X, target.Y, target.Z);
            break;
        }
        return water.Status;
    }

    private static bool Reached(Vector3d position, Vector3d target)
    {
        double x = target.X - position.X, z = target.Z - position.Z;
        return x * x + z * z <= .08 * .08;
    }
}
