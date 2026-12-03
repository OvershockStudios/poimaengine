// SPDX-License-Identifier: Apache-2.0
using System.Globalization;
using Poima;
using Poima.Ai;
using Poima.Weather;

namespace Poima.Examples;

[GameplayBuffer(typeof(float), 24)]
public partial struct VillageCorners { }

[GameplayComponent("f610ca26f03d41758ab2956ed2b49206")]
public partial struct VillageWalk
{
    [GameplayField("ecb450bcb079478f813067eb7bb71e6c")] public VillageCorners Corners;
    [GameplayField("d06bc683ee24417c8b858d5723f75b16")] public int Cursor;
    [GameplayField("3c8f43749d594b62bd355ffc857a8659")] public int Scheduled;
    [GameplayField("18ece38fce4341a39fb936f167580fa9")] public int Destination;
    [GameplayField("29db6d3627494cfbbf9168f64183f895")] public int Plans;
    [GameplayField("d7ce71915db5407b903d290d269f3191")] public int Arrived;
    [GameplayField("a57c3f8e139a40fa9d9907a559bd8d89")] public int NoticedVisitor;
}

[GameplayBuffer(typeof(EntityId), 4)]
public partial struct VillagePartners { }

[GameplayBuffer(typeof(long), 4)]
public partial struct VillageGreetingTicks { }

[GameplayComponent("d877e3f507e14011ad7652d7d9586bea")]
public partial struct VillageSocial
{
    public const int Capacity = 4;
    [GameplayField("91602b5ae14e4203990e398b8b26ee1a")] public VillagePartners Partners;
    [GameplayField("54f94998bbdf4985a72f0f5d13b6b627")] public VillageGreetingTicks CompletedTicks;
    [GameplayField("040cb801947545eeac8249850d769ebe")] public int VisitTicks;
    [GameplayField("e6538d4ab5274fd1ada13f4d0da29481")] public int Familiar;
}

public struct VillageState
{
    public long WorldMilliseconds;
    public int GreetingTicks;
    public int AwaitingSeparation;
    public int Greetings;
}

[GameModule("poima.example.village-crossing")]
public sealed class VillageCrossingGame : Game<VillageState>, INavigationGame, ICharacterInputGame
{
    private enum Place { Orchard = 1, Workshop, Well, Storehouse }
    private const int Minute = 60_000;
    private const int Midmorning = 8 * 60 + 10;
    private const int GreetingDwellTicks = 12;
    private const int MemoryTicks = 120;
    private static readonly EntityId Mara = new(0, 300);
    private static readonly EntityId Ivo = new(0, 303);
    private static readonly EntityId Visitor = new(0, 100);
    private static readonly UiId Status = new(0, 501);
    private static readonly PairedGreeting Greeting = new(2.4, 3.1, 180);
    private static readonly DailyRoutine MaraSchedule = new([
        new(8 * 60, (int)Place.Orchard), new(Midmorning, (int)Place.Well)
    ]);
    private static readonly DailyRoutine IvoSchedule = new([
        new(8 * 60, (int)Place.Workshop), new(Midmorning + 10, (int)Place.Storehouse)
    ]);

    public override void Initialize(ref VillageState state) => state = new()
    {
        WorldMilliseconds = 8 * 60L * Minute
    };

    public override void Tick(ref VillageState state, GameContext context)
    {
        // At 60 Hz the village advances one local minute per second.
        state.WorldMilliseconds = (state.WorldMilliseconds + 1_000) % (WeatherClock.MaximumTimeMilliseconds + 1);
        var date = WeatherClock.DateAt(state.WorldMilliseconds);
        int minute = date.MillisecondsOfDay / Minute;
        var mara = context.Get(Mara).Transform;
        var ivo = context.Get(Ivo).Transform;
        var visitor = context.Get(Visitor).Transform.Position;
        var maraWalk = context.Get<VillageWalk>(Mara);
        var ivoWalk = context.Get<VillageWalk>(Ivo);

        var previous = new GreetingState(state.GreetingTicks, state.AwaitingSeparation != 0);
        var greeting = Greeting.Advance(previous, DistanceSquared(mara.Position, ivo.Position),
            eligible: maraWalk.Arrived == 0 && ivoWalk.Arrived == 0);
        bool talking = greeting.TicksRemaining > 0;
        if (talking && previous.TicksRemaining == 0)
            state.Greetings = checked(state.Greetings + 1);
        state.GreetingTicks = greeting.TicksRemaining;
        state.AwaitingSeparation = greeting.AwaitingSeparation ? 1 : 0;

        UpdateActor(context, Mara, mara, ref maraWalk, MaraSchedule.Resolve(minute).ScheduledActivityId, visitor,
            talking, ivo.Position);
        UpdateActor(context, Ivo, ivo, ref ivoWalk, IvoSchedule.Resolve(minute).ScheduledActivityId, visitor,
            talking, mara.Position);

        bool completed = previous.TicksRemaining > 0 && !talking;
        bool maraFamiliar = UpdateSocial(context, Mara, Ivo, maraWalk.NoticedVisitor != 0 && !talking, completed);
        bool ivoFamiliar = UpdateSocial(context, Ivo, Mara, ivoWalk.NoticedVisitor != 0 && !talking, completed);

        string lines = talking
            ? "Mara: Is the well bucket mended?\nIvo: New rope and a sound handle."
            : $"{Describe("Mara", maraWalk, maraFamiliar)}\n{Describe("Ivo", ivoWalk, ivoFamiliar)}";
        context.SetUi(Status, string.Create(CultureInfo.InvariantCulture,
            $"Village Crossing   {minute / 60:00}:{minute % 60:00}\n{lines}"));
    }

    private static void UpdateActor(GameContext context, EntityId id, WorldTransform actor, ref VillageWalk walk,
        int scheduled, Vector3d visitor, bool talking, Vector3d partner)
    {
        bool changed = scheduled != walk.Scheduled;
        walk.Scheduled = scheduled;

        // A small exit margin keeps a visitor at the edge from repeatedly stopping the actor.
        bool noticed = DistanceSquared(actor.Position, visitor) < (walk.NoticedVisitor != 0 ? 4 : 2.56);
        changed |= noticed != (walk.NoticedVisitor != 0);
        walk.NoticedVisitor = noticed ? 1 : 0;
        if (talking || noticed)
        {
            Steer(context, id, actor, talking ? partner : visitor, 0);
        }
        else
        {
            if (walk.Destination != scheduled)
            {
                walk.Destination = scheduled;
                walk.Cursor = 0;
                walk.Arrived = 0;
                walk.Corners.Clear();
                walk.Plans = checked(walk.Plans + 1);
                EntityId marker = new(0, (ulong)(309 + scheduled));
                Span<NavigationPoint> points = stackalloc NavigationPoint[8];
                var path = context.FindNavigationPath(id, context.Get(marker).Transform.Position, points);
                if (path.Complete)
                {
                    foreach (var point in points[..path.CornerCount])
                    {
                        if (!walk.Corners.TryAdd(point.X) || !walk.Corners.TryAdd(point.Y) ||
                            !walk.Corners.TryAdd(point.Z))
                            throw new InvalidOperationException("Village route exceeded its corner capacity.");
                    }
                }
                changed = true;
            }
            int startCursor = walk.Cursor;
            while (walk.Cursor < walk.Corners.Count / 3)
            {
                int offset = walk.Cursor * 3;
                var point = new Vector3d(walk.Corners[offset], actor.Position.Y, walk.Corners[offset + 2]);
                if (DistanceSquared(actor.Position, point) >= .12 * .12)
                {
                    Steer(context, id, actor, point, .75f);
                    break;
                }
                ++walk.Cursor;
            }
            changed |= walk.Cursor != startCursor;
            walk.Arrived = walk.Corners.Count != 0 && walk.Cursor == walk.Corners.Count / 3 ? 1 : 0;
            if (walk.Arrived != 0 || walk.Corners.Count == 0)
                context.SetCharacterInput(id, 0, 0);
        }
        if (changed)
            context.Set(id, in walk);
    }

    private static bool UpdateSocial(GameContext context, EntityId actor, EntityId partner, bool visiting,
        bool completedPairGreeting)
    {
        var state = context.Get<VillageSocial>(actor);
        if (!completedPairGreeting && (visiting ? state.VisitTicks == GreetingDwellTicks : state.VisitTicks == 0))
            return state.Familiar != 0;

        if (state.Partners.Count != state.CompletedTicks.Count)
            throw new InvalidOperationException("Village greeting memory columns have different lengths.");
        Span<SocialMemoryEntry> entries = stackalloc SocialMemoryEntry[VillageSocial.Capacity];
        entries.Clear();
        for (int i = 0; i < state.Partners.Count; ++i)
            entries[i] = new(state.Partners[i], state.CompletedTicks[i]);

        long tick = checked((long)context.Tick);
        if (completedPairGreeting)
            SocialMemory.Record(entries, partner, tick);
        if (visiting)
        {
            if (state.VisitTicks == 0)
                state.Familiar = SocialMemory.Remembers(entries, Visitor, tick, MemoryTicks) ? 1 : 0;
            if (++state.VisitTicks == GreetingDwellTicks)
                SocialMemory.Record(entries, Visitor, tick);
        }
        else
        {
            state.VisitTicks = 0;
            state.Familiar = 0;
        }

        if (completedPairGreeting || state.VisitTicks == GreetingDwellTicks)
        {
            state.Partners.Clear();
            state.CompletedTicks.Clear();
            foreach (var entry in entries)
            {
                if (entry.Participant == default)
                    break;
                if (!state.Partners.TryAdd(entry.Participant) || !state.CompletedTicks.TryAdd(entry.CompletedTick))
                    throw new InvalidOperationException("Village greeting memory exceeded its authored capacity.");
            }
        }
        context.Set(actor, in state);
        return state.Familiar != 0;
    }

    private static void Steer(GameContext context, EntityId id, WorldTransform actor, Vector3d target, float speed)
    {
        double dx = target.X - actor.Position.X;
        double dz = target.Z - actor.Position.Z;
        double yaw = 0;
        if (dx * dx + dz * dz > 1e-8)
        {
            double desired = Math.Atan2(-dx, -dz);
            double current = Math.Atan2(-actor.Forward.X, -actor.Forward.Z);
            yaw = Math.IEEERemainder(desired - current, Math.Tau) * 180 / Math.PI;
        }
        context.SetCharacterInput(id, 0, Math.Abs(yaw) > 4 ? 0 : speed, (float)Math.Clamp(yaw, -8, 8));
    }

    private static double DistanceSquared(Vector3d a, Vector3d b)
    {
        double x = a.X - b.X, y = a.Y - b.Y, z = a.Z - b.Z;
        return x * x + y * y + z * z;
    }

    private static string Describe(string name, VillageWalk walk, bool familiar)
    {
        if (walk.NoticedVisitor != 0 && familiar)
            return name == "Mara" ? "Mara: Back for the apples?" : "Ivo: Back for the bucket?";
        if (walk.NoticedVisitor != 0)
            return name == "Mara" ? "Mara: The orchard path is open." : "Ivo: Mind the tools by the shed.";
        string motion = walk.Arrived != 0 ? "at" : walk.Corners.Count == 0 ? "waiting for a path to" : "heading to";
        return $"{name} {motion} the {((Place)walk.Scheduled).ToString().ToLowerInvariant()}";
    }

    public override void Control(ref VillageState state, ControlContext context)
    {
        switch (context.Action)
        {
            case "midmorning":
                long day = state.WorldMilliseconds / WeatherClock.MillisecondsPerDay;
                if (WeatherClock.DateAt(state.WorldMilliseconds).MillisecondsOfDay >= Midmorning * Minute)
                    ++day;
                state.WorldMilliseconds = (day * WeatherClock.MillisecondsPerDay + Midmorning * Minute)
                    % (WeatherClock.MaximumTimeMilliseconds + 1);
                break;
            case "save": context.TryRequestSave("village-crossing"); break;
            case "load": context.TryRequestLoad("village-crossing"); break;
            case "resume": context.RequestResume(); break;
            default: throw new InvalidOperationException("Unknown village control.");
        }
    }
}
