// SPDX-License-Identifier: Apache-2.0
using System.Globalization;
using Poima;
using Poima.Ai;
using Poima.Weather;

namespace Poima.Examples;

[GameplayBuffer(typeof(float), 24)]
public partial struct PassageCorners { }

[GameplayComponent("754c1ef1ca5045a2905224d7a68330e0")]
public partial struct PassageWalk
{
    [GameplayField("872239bc0ee6425f98bb340626616419")] public PassageCorners Corners;
    [GameplayField("c6bbc9048a4f4f8485753da44af0e6e4")] public int Cursor;
    [GameplayField("e9fa70d844ba4c9bb582a79c737e1608")] public int Stage;
    [GameplayField("53fe4de69f7d437bb8805a43b4011e5e")] public int Side;
    [GameplayField("3e16485087f44ae68c14c27cd85762b2")] public int Plans;
}

public struct DoorwayState
{
    public long WorldMilliseconds;
    public EntityId Owner, LastGranted;
    public int Grants;
}

[GameModule("poima.example.doorway-crossing")]
public sealed class DoorwayCrossingGame : Game<DoorwayState>, INavigationGame, ICharacterInputGame
{
    private enum Stage { AtStation, ToBay, Waiting, Crossing, ToStation }
    private const int Minute = 60_000;
    private static readonly EntityId Mara = new(0, 300);
    private static readonly EntityId Ivo = new(0, 303);
    private static readonly EntityId Visitor = new(0, 100);
    private static readonly UiId Status = new(0, 501);
    private static readonly PairedPassage Doorway = new(Mara, Ivo);
    private static readonly DailyRoutine MaraSchedule = new([new(8 * 60, 2), new(8 * 60 + 8, 1)]);
    private static readonly DailyRoutine IvoSchedule = new([new(8 * 60, 1), new(8 * 60 + 8, 2)]);

    public override void Initialize(ref DoorwayState state) =>
        state = new() { WorldMilliseconds = 8 * 60L * Minute };

    public override void Tick(ref DoorwayState state, GameContext context)
    {
        state.WorldMilliseconds = (state.WorldMilliseconds + 1_000) % (WeatherClock.MaximumTimeMilliseconds + 1);
        int minute = WeatherClock.DateAt(state.WorldMilliseconds).MillisecondsOfDay / Minute;
        var mara = context.Get<PassageWalk>(Mara);
        var ivo = context.Get<PassageWalk>(Ivo);
        var next = Doorway.Advance(new(state.Owner, state.LastGranted),
            mara.Stage == (int)Stage.Waiting, ivo.Stage == (int)Stage.Waiting,
            (state.Owner == Mara && mara.Stage != (int)Stage.Crossing) ||
            (state.Owner == Ivo && ivo.Stage != (int)Stage.Crossing));
        if (next.Owner != default && next.Owner != state.Owner)
            state.Grants = checked(state.Grants + 1);
        state.Owner = next.Owner;
        state.LastGranted = next.LastGranted;

        var visitor = context.Get(Visitor).Transform.Position;
        bool maraBlocked = AdvanceWalker(context, Mara, ref mara,
            MaraSchedule.Resolve(minute).ScheduledActivityId, next.Owner, visitor);
        bool ivoBlocked = AdvanceWalker(context, Ivo, ref ivo,
            IvoSchedule.Resolve(minute).ScheduledActivityId, next.Owner, visitor);
        context.SetUi(Status, string.Create(CultureInfo.InvariantCulture,
            $"Village doorway  {minute / 60:00}:{minute % 60:00}\nMara {Describe(mara, maraBlocked)}\nIvo {Describe(ivo, ivoBlocked)}"));
    }

    private static bool AdvanceWalker(GameContext context, EntityId id, ref PassageWalk walk,
        int scheduledSide, EntityId owner, Vector3d visitor)
    {
        bool changed = false;
        var actor = context.Get(id).Transform;
        if (walk.Stage == (int)Stage.AtStation && scheduledSide != walk.Side)
        {
            SetRoute(context, id, ref walk, Stage.ToBay, Marker(320, walk.Side));
            changed = true;
        }
        else if (walk.Stage == (int)Stage.Waiting && id == owner)
        {
            SetRoute(context, id, ref walk, Stage.Crossing, Marker(330, Opposite(walk.Side)));
            changed = true;
        }

        bool blocked = walk.Stage == (int)Stage.Crossing && VisitorBlocks(walk, actor.Position, visitor);
        if (blocked)
            context.SetCharacterInput(id, 0, 0);
        else if (walk.Stage == (int)Stage.Waiting)
            Face(context, id, actor, new Vector3d(0, 0, 0), 0);
        else if (walk.Corners.Count != 0)
        {
            int previousCursor = walk.Cursor;
            while (walk.Cursor < walk.Corners.Count / 3)
            {
                int offset = walk.Cursor * 3;
                var target = new Vector3d(walk.Corners[offset], actor.Position.Y, walk.Corners[offset + 2]);
                double dx = target.X - actor.Position.X, dz = target.Z - actor.Position.Z;
                if (dx * dx + dz * dz >= .12 * .12)
                {
                    Face(context, id, actor, target, .75f);
                    break;
                }
                ++walk.Cursor;
            }
            changed |= walk.Cursor != previousCursor;
            if (walk.Cursor == walk.Corners.Count / 3)
            {
                context.SetCharacterInput(id, 0, 0);
                walk.Corners.Clear();
                walk.Cursor = 0;
                switch ((Stage)walk.Stage)
                {
                    case Stage.ToBay:
                        walk.Stage = (int)Stage.Waiting;
                        break;
                    case Stage.Crossing:
                        // The exit waypoint is far enough beyond the doorway to
                        // release it before following the rest of the routine.
                        walk.Side = Opposite(walk.Side);
                        SetRoute(context, id, ref walk, Stage.ToStation, Marker(310, walk.Side));
                        break;
                    case Stage.ToStation:
                        walk.Stage = (int)Stage.AtStation;
                        break;
                }
                changed = true;
            }
        }
        if (changed)
            context.Set(id, in walk);
        return blocked;
    }

    private static bool VisitorBlocks(in PassageWalk walk, Vector3d actor, Vector3d visitor)
    {
        // Both standing capsules are 1.8 m tall and have a 0.3 m radius.
        // The horizontal margin covers more than one tick of combined motion
        // at the authored movement speeds. Query only the remaining route so
        // a visitor alongside or behind the passage does not keep it reserved.
        const double StandHeight = 1.8;
        const double Clearance = .75;
        if (Math.Abs(actor.Y - visitor.Y) >= StandHeight)
            return false;

        double x = actor.X, z = actor.Z;
        for (int i = walk.Cursor * 3; i < walk.Corners.Count; i += 3)
        {
            double endX = walk.Corners[i], endZ = walk.Corners[i + 2];
            double dx = endX - x, dz = endZ - z;
            double lengthSquared = dx * dx + dz * dz;
            double t = lengthSquared > 0
                ? Math.Clamp(((visitor.X - x) * dx + (visitor.Z - z) * dz) / lengthSquared, 0, 1)
                : 0;
            double offsetX = visitor.X - (x + t * dx), offsetZ = visitor.Z - (z + t * dz);
            if (offsetX * offsetX + offsetZ * offsetZ <= Clearance * Clearance)
                return true;
            x = endX;
            z = endZ;
        }
        return false;
    }

    private static int Opposite(int side) => 3 - side;
    private static EntityId Marker(int firstId, int side) => new(0, (ulong)(firstId + side - 1));

    private static void SetRoute(GameContext context, EntityId id, ref PassageWalk walk, Stage stage, EntityId marker)
    {
        walk.Stage = (int)stage;
        walk.Plans = checked(walk.Plans + 1);
        Span<NavigationPoint> points = stackalloc NavigationPoint[8];
        var path = context.FindNavigationPath(id, context.Get(marker).Transform.Position, points);
        if (!path.Complete)
            return;
        foreach (var point in points[..path.CornerCount])
        {
            if (!walk.Corners.TryAdd(point.X) || !walk.Corners.TryAdd(point.Y) || !walk.Corners.TryAdd(point.Z))
                throw new InvalidOperationException("The doorway path exceeded the authored route capacity.");
        }
    }

    private static void Face(GameContext context, EntityId id, WorldTransform actor, Vector3d target, float speed)
    {
        double dx = target.X - actor.Position.X, dz = target.Z - actor.Position.Z;
        double yaw = Math.IEEERemainder(Math.Atan2(-dx, -dz) -
            Math.Atan2(-actor.Forward.X, -actor.Forward.Z), Math.Tau) * 180 / Math.PI;
        context.SetCharacterInput(id, 0, Math.Abs(yaw) > 4 ? 0 : speed, (float)Math.Clamp(yaw, -8, 8));
    }

    private static string Describe(PassageWalk walk, bool blocked)
    {
        if (blocked)
            return "waiting for the doorway to clear";
        if (walk.Stage != (int)Stage.AtStation && walk.Stage != (int)Stage.Waiting && walk.Corners.Count == 0)
            return "has no route";
        return (Stage)walk.Stage switch
        {
            Stage.ToBay => "approaching the doorway",
            Stage.Waiting => "waiting in the bay",
            Stage.Crossing => "crossing",
            Stage.ToStation => "heading to work",
            _ => walk.Side == 1 ? "at the west stall" : "at the east stall"
        };
    }

    public override void Control(ref DoorwayState state, ControlContext context)
    {
        switch (context.Action)
        {
            case "save": context.TryRequestSave("doorway-crossing"); break;
            case "load": context.TryRequestLoad("doorway-crossing"); break;
            case "resume": context.RequestResume(); break;
            default: throw new InvalidOperationException("Unknown doorway control.");
        }
    }
}
