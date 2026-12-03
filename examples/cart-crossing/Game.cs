// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

namespace Poima.Examples;

[GameplayBuffer(typeof(float), 24)]
public partial struct CartRouteCorners { }

[GameplayComponent("de45219cfffd45cab2364f6878c39634")]
public partial struct CartWalker
{
    [GameplayField("1ad865dfc09747f08cfa33175cde097d")] public CartRouteCorners Corners;
    [GameplayField("69ee35a118af4ca4b8d6eb660a5208f7")] public int Cursor;
    [GameplayField("01482b8d3ffa42a99396263a56acf9a0")] public int WaitTicks;
    [GameplayField("31c1395516a041ddb4a6be5b029d15b7")] public int Plans;
    [GameplayField("79025ce230ca46bfb2f2a475f783ce5d")] public int Arrived;
    [GameplayField("e7524521cf794d6b93b3e2e9c03b65eb")] public int Yielding;
    [GameplayField("c4fa16cd547c48f6b7a4fce888199487")] public int Resumed;
}

public struct CartCrossingState
{
    public int PausedCartWaitTicks;
    public double MinimumCartDistance;
    public double MinimumPeerDistance;
}

[GameModule("poima.example.cart-crossing")]
public sealed class CartCrossingGame : Game<CartCrossingState>, ICharacterInputGame, INavigationGame
{
    private static readonly EntityId[] Walkers = [new(0, 300), new(0, 303), new(0, 306)];
    private static readonly double[] Speeds = [2.4, 1.9, 2.15];
    private static readonly EntityId Cart = new(0, 200);
    private static readonly UiId Status = new(0, 501);
    private static readonly CrossingArea Crossing = new(-.55, -1.5, .55, 1.5);
    private const double Radius = .3;
    private const double NativeSpeed = 4;

    public override void Initialize(ref CartCrossingState state) => state = new()
    {
        MinimumCartDistance = 100,
        MinimumPeerDistance = 100
    };

    public override void Tick(ref CartCrossingState state, GameContext context)
    {
        ulong tick = context.Tick;
        if (tick == 0)
            context.MoveKinematic(Cart, new(0, .5, 0), System.Numerics.Quaternion.Identity, 110);
        if (tick == 170)
            context.MoveKinematic(Cart, new(0, .5, 4.2), System.Numerics.Quaternion.Identity, 110);

        var cart = context.Get(Cart);
        var center = cart.Transform.Position;
        double halfX = cart.Transform[0, 0] / 2, halfZ = cart.Transform[2, 2] / 2;
        var footprint = new CrossingArea(center.X - halfX, center.Z - halfZ, center.X + halfX, center.Z + halfZ);
        var cartVelocity = new Vector3d(cart.Velocity.X, 0, cart.Velocity.Z);
        Span<Vector3d> positions = stackalloc Vector3d[3];
        Span<CartWalker> walkers = stackalloc CartWalker[3];
        bool anyWaiting = false;
        for (int i = 0; i < Walkers.Length; ++i)
        {
            var id = Walkers[i];
            var pose = context.Get(id).Transform;
            positions[i] = pose.Position;
            var walk = context.Get<CartWalker>(id);
            bool changed = false;
            var preferred = Preferred(context, id, new(0, (ulong)(310 + i)), pose.Position, Speeds[i], ref walk, ref changed);
            bool waiting = CrossingYield.Advance(new(walk.Yielding != 0), Crossing, pose.Position, preferred, Radius,
                footprint, cartVelocity, walkingLookahead: .5, obstacleLookahead: 1.2,
                enterMargin: .15, releaseMargin: .3).Waiting;
            if (waiting)
            {
                walk.WaitTicks = checked(walk.WaitTicks + 1);
                changed = true;
                anyWaiting = true;
            }
            if (!waiting && walk.Yielding != 0)
            {
                walk.Resumed = checked(walk.Resumed + 1);
                changed = true;
            }
            int waitingFlag = waiting ? 1 : 0;
            changed |= walk.Yielding != waitingFlag;
            walk.Yielding = waitingFlag;
            Publish(context, id, pose, waiting ? default : preferred, ref walk, changed);
            walkers[i] = walk;
            double dx = Math.Max(Math.Abs(pose.Position.X - center.X) - halfX, 0);
            double dz = Math.Max(Math.Abs(pose.Position.Z - center.Z) - halfZ, 0);
            state.MinimumCartDistance = Math.Min(state.MinimumCartDistance, Math.Sqrt(dx * dx + dz * dz));
        }
        for (int i = 0; i < positions.Length; ++i)
            for (int j = i + 1; j < positions.Length; ++j)
            {
                double dx = positions[j].X - positions[i].X, dz = positions[j].Z - positions[i].Z;
                state.MinimumPeerDistance = Math.Min(state.MinimumPeerDistance, Math.Sqrt(dx * dx + dz * dz));
            }
        if (anyWaiting && cartVelocity == default && Math.Abs(center.Z) < .1)
            state.PausedCartWaitTicks = checked(state.PausedCartWaitTicks + 1);
        context.SetUi(Status, $"Mara {Describe(walkers[0])}\nIvo {Describe(walkers[1])}\nNell {Describe(walkers[2])}");
    }

    private static Vector3d Preferred(GameContext context, EntityId entity, EntityId goal, Vector3d position,
        double speed, ref CartWalker walk, ref bool changed)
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

    private static void Publish(GameContext context, EntityId actor, WorldTransform pose,
        Vector3d motion, ref CartWalker walk, bool changed)
    {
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

    private static string Describe(CartWalker walk)
    {
        if (walk.Arrived != 0) return "at the destination";
        if (walk.Corners.Count == 0) return "has no route";
        return walk.Yielding != 0 ? "waiting for the cart" : "walking";
    }

    public override void Control(ref CartCrossingState state, ControlContext context)
    {
        switch (context.Action)
        {
            case "save": context.TryRequestSave("cart-crossing"); break;
            case "load": context.TryRequestLoad("cart-crossing"); break;
            case "resume": context.RequestResume(); break;
            default: throw new InvalidOperationException("Unknown plaza control.");
        }
    }
}
