// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

namespace Poima.Examples;

[GameplayBuffer(typeof(float), 24)]
public partial struct LaneCorners { }

[GameplayComponent("de45219cfffd45cab2364f6878c39634")]
public partial struct LaneWalker
{
    [GameplayField("1ad865dfc09747f08cfa33175cde097d")] public LaneCorners Corners;
    [GameplayField("69ee35a118af4ca4b8d6eb660a5208f7")] public int Cursor;
    [GameplayField("01482b8d3ffa42a99396263a56acf9a0")] public int Mode;
    [GameplayField("31c1395516a041ddb4a6be5b029d15b7")] public int Plans;
    [GameplayField("79025ce230ca46bfb2f2a475f783ce5d")] public int Arrived;
    [GameplayField("e7524521cf794d6b93b3e2e9c03b65eb")] public int Adjusted;
}

public struct LaneState
{
    public int AdjustedTicks;
    public int WithoutClearCandidate;
    public int WallVetoes;
    public int NativeVetoes;
    public long FirstUnsafeTick;
    public int FirstUnsafePair;
    public double MinimumPairDistance;
    public double MinimumWallDistance;
}

[GameModule("poima.example.village-lanes")]
public sealed class VillageLanesGame : Game<LaneState>, ICharacterInputGame, INavigationGame, ICapsuleCastGame
{
    private static readonly EntityId[] Walkers = [new(0, 300), new(0, 303), new(0, 306)];
    private static readonly EntityId[] Walls = [new(0, 2), new(0, 3), new(0, 4), new(0, 5)];
    private static readonly double[] Speeds = [2.4, 1.8, 2.15];
    private static readonly UiId Status = new(0, 501);
    private const double Radius = .3;
    private const double NativeSpeed = 4;
    private const double Horizon = 1.1;
    private const double Margin = .19;

    public override void Initialize(ref LaneState state) => state = new()
    {
        FirstUnsafeTick = -1,
        MinimumPairDistance = 100,
        MinimumWallDistance = 100
    };

    public override void Tick(ref LaneState state, GameContext context)
    {
        Span<WorldTransform> poses = stackalloc WorldTransform[3];
        Span<LaneWalker> walkers = stackalloc LaneWalker[3];
        Span<bool> changed = stackalloc bool[3];
        changed.Clear();
        Span<AvoidanceAgent> agents = stackalloc AvoidanceAgent[3];
        Span<Vector3d> selected = stackalloc Vector3d[3];
        for (int i = 0; i < Walkers.Length; ++i)
        {
            var id = Walkers[i];
            poses[i] = context.Get(id).Transform;
            walkers[i] = context.Get<LaneWalker>(id);
            var preferred = Preferred(context, id, new(0, (ulong)(310 + i)), poses[i].Position, Speeds[i],
                ref walkers[i], ref changed[i]);
            agents[i] = new(id, poses[i].Position, preferred, Radius);
            selected[i] = preferred;
        }

        Span<AvoidanceWall> walls = stackalloc AvoidanceWall[4];
        for (int i = 0; i < Walls.Length; ++i)
        {
            var box = context.Get(Walls[i]).Transform;
            walls[i] = new(box.Position.X - box[0, 0] / 2, box.Position.Z - box[2, 2] / 2,
                box.Position.X + box[0, 0] / 2, box.Position.Z + box[2, 2] / 2);
        }
        if (walkers[0].Mode == 1)
            PairwiseOverwrite(agents, selected);
        else
        {
            var plan = GroupAvoidance.Choose(agents, walls, Horizon, Margin, .04, selected);
            state.WallVetoes = checked(state.WallVetoes + plan.WallVetoes);
            if (!plan.HasClearCandidate)
                state.WithoutClearCandidate = checked(state.WithoutClearCandidate + 1);
            if (!CapsulesClear(context, poses, selected))
            {
                state.NativeVetoes = checked(state.NativeVetoes + 1);
                selected.Clear();
            }
        }

        bool adjusted = false;
        for (int i = 0; i < agents.Length; ++i)
        {
            adjusted |= agents[i].Velocity != selected[i];
            Publish(context, Walkers[i], poses[i], agents[i].Velocity, selected[i], ref walkers[i], changed[i]);
        }
        if (adjusted)
            state.AdjustedTicks = checked(state.AdjustedTicks + 1);
        Observe(ref state, context.Tick, agents, walls, selected);
        context.SetUi(Status, $"Mara {Describe(walkers[0])}\nIvo {Describe(walkers[1])}\nNell {Describe(walkers[2])}");
    }

    private static void PairwiseOverwrite(ReadOnlySpan<AvoidanceAgent> agents, Span<Vector3d> selected)
    {
        // Each pair sees the original snapshot. Later pairs overwrite the
        // command chosen by earlier pairs. The replay retains this control.
        for (int i = 0; i < agents.Length; ++i)
            for (int j = i + 1; j < agents.Length; ++j)
            {
                var pair = LocalAvoidance.Choose(agents[i], agents[j], Horizon, Margin);
                selected[i] = pair.FirstVelocity;
                selected[j] = pair.SecondVelocity;
            }
    }

    private static bool CapsulesClear(GameContext context, ReadOnlySpan<WorldTransform> poses,
        ReadOnlySpan<Vector3d> selected)
    {
        for (int i = 0; i < poses.Length; ++i)
        {
            var velocity = selected[i];
            double length = Math.Sqrt(velocity.X * velocity.X + velocity.Z * velocity.Z);
            if (length == 0)
                continue;
            var foot = poses[i].Position;
            var center = new Vector3d(foot.X, foot.Y + .9, foot.Z);
            // Lift the bottom of this horizontal witness above floor contact.
            // The planar radius is still that of the authored controller.
            if (context.CapsuleCast(center, new(0, 0, 0, 1), Radius, .51, velocity, length / 60, Walkers) is not null)
                return false;
        }
        return true;
    }

    private static void Observe(ref LaneState state, ulong tick, ReadOnlySpan<AvoidanceAgent> agents,
        ReadOnlySpan<AvoidanceWall> walls, ReadOnlySpan<Vector3d> selected)
    {
        foreach (var wall in walls)
            foreach (var actor in agents)
            {
                double dx = Math.Max(Math.Max(wall.MinX - actor.Position.X, actor.Position.X - wall.MaxX), 0);
                double dz = Math.Max(Math.Max(wall.MinZ - actor.Position.Z, actor.Position.Z - wall.MaxZ), 0);
                state.MinimumWallDistance = Math.Min(state.MinimumWallDistance, Math.Sqrt(dx * dx + dz * dz));
            }
        for (int i = 0; i < agents.Length; ++i)
            for (int j = i + 1; j < agents.Length; ++j)
            {
                double x = agents[j].Position.X - agents[i].Position.X;
                double z = agents[j].Position.Z - agents[i].Position.Z;
                double vx = selected[j].X - selected[i].X, vz = selected[j].Z - selected[i].Z;
                state.MinimumPairDistance = Math.Min(state.MinimumPairDistance, Math.Sqrt(x * x + z * z));
                double speed = vx * vx + vz * vz;
                double time = speed > 0 ? Math.Clamp(-(x * vx + z * vz) / speed, 0, Horizon) : 0;
                double px = x + time * vx, pz = z + time * vz;
                if (state.FirstUnsafeTick < 0 && px * px + pz * pz < (2 * Radius + Margin) * (2 * Radius + Margin))
                {
                    state.FirstUnsafeTick = checked((long)tick);
                    state.FirstUnsafePair = (i + 1) * 10 + j + 1;
                }
            }
    }

    private static Vector3d Preferred(GameContext context, EntityId entity, EntityId goal, Vector3d position,
        double speed, ref LaneWalker walk, ref bool changed)
    {
        if (walk.Plans == 0)
        {
            ++walk.Plans;
            changed = true;
            Span<NavigationPoint> points = stackalloc NavigationPoint[8];
            var path = context.FindNavigationPath(entity, context.Get(goal).Transform.Position, points);
            if (path.Complete)
                foreach (var corner in points[..path.CornerCount])
                    if (!walk.Corners.TryAdd(corner.X) || !walk.Corners.TryAdd(corner.Y) ||
                        !walk.Corners.TryAdd(corner.Z))
                        throw new InvalidOperationException("Plaza route exceeded its authored bound.");
        }

        while (walk.Cursor < walk.Corners.Count / 3)
        {
            int i = walk.Cursor * 3;
            double dx = walk.Corners[i] - position.X, dz = walk.Corners[i + 2] - position.Z;
            double distance = Math.Sqrt(dx * dx + dz * dz);
            if (distance > .09)
                return new(dx * speed / distance, 0, dz * speed / distance);
            ++walk.Cursor;
            changed = true;
        }
        if (walk.Corners.Count != 0 && walk.Arrived == 0)
        {
            walk.Arrived = 1;
            changed = true;
        }
        return default;
    }

    private static void Publish(GameContext context, EntityId actor, WorldTransform pose, Vector3d preferred,
        Vector3d motion, ref LaneWalker walk, bool changed)
    {
        int adjusted = preferred == motion ? 0 : 1;
        changed |= walk.Adjusted != adjusted;
        walk.Adjusted = adjusted;
        if (changed)
            context.Set(actor, in walk);
        if (motion == default)
        {
            context.SetCharacterInput(actor, 0, 0);
            return;
        }

        // Face the chosen movement with bounded yaw and rotate the strafe/forward
        // commands into that same commanded heading for this fixed tick.
        double yaw = Math.Atan2(-pose.Forward.X, -pose.Forward.Z);
        double desired = Math.Atan2(-motion.X, -motion.Z);
        double turn = Math.Clamp(Math.IEEERemainder(desired - yaw, Math.Tau), -Math.PI / 22.5, Math.PI / 22.5);
        double next = yaw + turn;
        double cosine = Math.Cos(next), sine = Math.Sin(next);
        context.SetCharacterInput(actor, (float)((cosine * motion.X - sine * motion.Z) / NativeSpeed),
            (float)((-sine * motion.X - cosine * motion.Z) / NativeSpeed), (float)(turn * 180 / Math.PI));
    }

    private static string Describe(LaneWalker walk)
    {
        if (walk.Arrived != 0) return "at the destination";
        if (walk.Corners.Count == 0) return "has no route";
        return walk.Adjusted != 0 ? "giving room" : "walking";
    }

    public override void Control(ref LaneState state, ControlContext context)
    {
        switch (context.Action)
        {
            case "save": context.TryRequestSave("village-lanes"); break;
            case "load": context.TryRequestLoad("village-lanes"); break;
            case "resume": context.RequestResume(); break;
            default: throw new InvalidOperationException("Unknown plaza control.");
        }
    }
}
