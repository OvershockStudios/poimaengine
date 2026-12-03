// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

namespace Poima.Examples;

[GameplayBuffer(typeof(float), 24)]
public partial struct PlazaCorners { }

[GameplayComponent("de45219cfffd45cab2364f6878c39634")]
public partial struct PlazaWalker
{
    [GameplayField("1ad865dfc09747f08cfa33175cde097d")] public PlazaCorners Corners;
    [GameplayField("69ee35a118af4ca4b8d6eb660a5208f7")] public int Cursor;
    [GameplayField("01482b8d3ffa42a99396263a56acf9a0")] public int Mode;
    [GameplayField("31c1395516a041ddb4a6be5b029d15b7")] public int Plans;
    [GameplayField("79025ce230ca46bfb2f2a475f783ce5d")] public int Arrived;
    [GameplayField("e7524521cf794d6b93b3e2e9c03b65eb")] public int Adjusted;
}

public struct PlazaState
{
    public int AdjustedTicks;
    public int WithoutClearCandidate;
}

[GameModule("poima.example.avoidance-plaza")]
public sealed class AvoidancePlazaGame : Game<PlazaState>, ICharacterInputGame, INavigationGame
{
    private static readonly EntityId Mara = new(0, 300);
    private static readonly EntityId Ivo = new(0, 303);
    private static readonly UiId Status = new(0, 501);
    private const double Radius = .3;
    private const double NativeSpeed = 4;
    public override void Initialize(ref PlazaState state) => state = default;

    public override void Tick(ref PlazaState state, GameContext context)
    {
        var mara = context.Get(Mara).Transform;
        var first = context.Get<PlazaWalker>(Mara);
        bool firstChanged = false;
        Vector3d preferredA = Preferred(context, Mara, new(0, 310), mara.Position, 2.4, ref first, ref firstChanged);
        var motionA = preferredA;
        string secondStatus = "";

        if (context.IsAlive(Ivo))
        {
            var ivo = context.Get(Ivo);
            var second = context.Get<PlazaWalker>(Ivo);
            bool secondChanged = false;
            bool stationary = second.Mode == 1;
            Vector3d preferredB = stationary ? new(ivo.Velocity.X, 0, ivo.Velocity.Z)
                : Preferred(context, Ivo, new(0, 311), ivo.Transform.Position, 1.8, ref second, ref secondChanged);
            var plan = LocalAvoidance.Choose(new(Mara, mara.Position, preferredA, Radius),
                new(Ivo, ivo.Transform.Position, preferredB, Radius, CanSteer: !stationary),
                horizonSeconds: 1.1, clearanceMeters: .19);
            if (!plan.HasClearCandidate)
                state.WithoutClearCandidate = checked(state.WithoutClearCandidate + 1);
            if (plan.FirstVelocity != preferredA || plan.SecondVelocity != preferredB)
                state.AdjustedTicks = checked(state.AdjustedTicks + 1);
            motionA = plan.FirstVelocity;
            Publish(context, Ivo, ivo.Transform, preferredB, plan.SecondVelocity, ref second, secondChanged);
            secondStatus = $"\nIvo {Describe(second)}";
        }

        Publish(context, Mara, mara, preferredA, motionA, ref first, firstChanged);
        context.SetUi(Status, $"Mara {Describe(first)}{secondStatus}");
    }

    private static Vector3d Preferred(GameContext context, EntityId entity, EntityId goal, Vector3d position,
        double speed, ref PlazaWalker walk, ref bool changed)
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
        Vector3d motion, ref PlazaWalker walk, bool changed)
    {
        int adjusted = preferred == motion ? 0 : 1;
        changed |= walk.Adjusted != adjusted;
        walk.Adjusted = adjusted;
        if (changed)
            context.Set(actor, in walk);
        if (walk.Mode == 1)
            return;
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

    private static string Describe(PlazaWalker walk)
    {
        if (walk.Mode == 1) return "waiting at the noticeboard";
        if (walk.Arrived != 0) return "at the destination";
        if (walk.Corners.Count == 0) return "has no route";
        return walk.Adjusted != 0 ? "giving room" : "walking";
    }

    public override void Control(ref PlazaState state, ControlContext context)
    {
        switch (context.Action)
        {
            case "save": context.TryRequestSave("avoidance-plaza"); break;
            case "load": context.TryRequestLoad("avoidance-plaza"); break;
            case "resume": context.RequestResume(); break;
            default: throw new InvalidOperationException("Unknown plaza control.");
        }
    }
}
