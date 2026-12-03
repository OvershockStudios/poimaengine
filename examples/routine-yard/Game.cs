// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;
using Poima.Weather;
using System.Globalization;

namespace Poima.Examples;

[GameplayBuffer(typeof(float), 30)]
public partial struct RoutineCorners { }

[GameplayComponent("a9ef79ade29743a4906c74065a7b4527")]
public partial struct RoutineRoute
{
    [GameplayField("914dccb701324bc687026fd6585966ec")] public RoutineCorners Corners;
    [GameplayField("31390cfc469240cbb0daba1bc7bcc4ea")] public int Cursor;
}

public struct RoutineYardState
{
    public long WorldMilliseconds;
    public int Scheduled, Activity, Interruption, Plans, RouteStatus, Arrived;
}

[GameModule("poima.example.routine-yard")]
public sealed class RoutineYardGame : Game<RoutineYardState>, INavigationGame, ICharacterInputGame
{
    private enum Activity { Garden = 1, Workshop, Home, Gate }

    private const int Minute = 60_000;
    private static readonly EntityId Keeper = new(0, 300);
    private static readonly UiId Status = new(0, 501);
    private static readonly DailyRoutine Schedule = new([
        new(6 * 60, (int)Activity.Garden),
        new(14 * 60, (int)Activity.Workshop),
        new(22 * 60, (int)Activity.Home)
    ]);

    public override void Initialize(ref RoutineYardState state) => state = new()
    {
        WorldMilliseconds = 21 * 60L * Minute + 50 * Minute
    };

    public override void Tick(ref RoutineYardState state, GameContext context)
    {
        // One game minute per real second at 60 Hz. The persistent clock advances only in Tick.
        state.WorldMilliseconds = (state.WorldMilliseconds + 1_000) % (WeatherClock.MaximumTimeMilliseconds + 1);
        var date = WeatherClock.DateAt(state.WorldMilliseconds);
        int minute = date.MillisecondsOfDay / Minute;
        var decision = Schedule.Resolve(minute, state.Interruption);
        var route = context.Get<RoutineRoute>(Keeper);
        bool changed = state.Activity != decision.EffectiveActivityId;
        state.Scheduled = decision.ScheduledActivityId;

        if (changed)
        {
            state.Activity = decision.EffectiveActivityId;
            state.Arrived = 0;
            route.Cursor = 0;
            route.Corners.Clear();

            EntityId marker = (Activity)state.Activity switch
            {
                Activity.Garden => new(0, 310),
                Activity.Workshop => new(0, 311),
                Activity.Home => new(0, 312),
                Activity.Gate => new(0, 313),
                _ => throw new InvalidOperationException("Unknown keeper activity.")
            };
            Span<NavigationPoint> points = stackalloc NavigationPoint[10];
            var path = context.FindNavigationPath(Keeper, context.Get(marker).Transform.Position, points);
            state.Plans = checked(state.Plans + 1);
            state.RouteStatus = (int)path.Status;
            if (path.Complete)
            {
                foreach (var point in points[..path.CornerCount])
                {
                    if (!route.Corners.TryAdd(point.X) || !route.Corners.TryAdd(point.Y) || !route.Corners.TryAdd(point.Z))
                        throw new InvalidOperationException("Keeper route exceeded its authored capacity.");
                }
            }
        }

        if (route.Corners.Count != 0 && state.Arrived == 0)
        {
            var actor = context.Get(Keeper).Transform;
            int previous = route.Cursor;
            while (route.Cursor < route.Corners.Count / 3)
            {
                double dx = route.Corners[route.Cursor * 3] - actor.Position.X;
                double dz = route.Corners[route.Cursor * 3 + 2] - actor.Position.Z;
                if (Math.Sqrt(dx * dx + dz * dz) >= .12)
                {
                    double desired = Math.Atan2(-dx, -dz);
                    double current = Math.Atan2(-actor.Forward.X, -actor.Forward.Z);
                    double yaw = Math.IEEERemainder(desired - current, Math.Tau) * 180 / Math.PI;
                    context.SetCharacterInput(Keeper, 0, Math.Abs(yaw) > 4 ? 0 : .75f,
                        (float)Math.Clamp(yaw, -8, 8));
                    break;
                }
                ++route.Cursor;
            }
            state.Arrived = route.Cursor == route.Corners.Count / 3 ? 1 : 0;
            changed |= route.Cursor != previous;
        }
        if (changed) context.Set(Keeper, in route);

        string motion = state.Arrived != 0 ? "At" : route.Corners.Count == 0 ? "No route to" : "Going to";
        context.SetUi(Status, string.Create(CultureInfo.InvariantCulture,
            $"Day {date.DayOfYear}  {minute / 60:00}:{minute % 60:00}  |  {motion} {(Activity)state.Activity}\nScheduled: {(Activity)state.Scheduled}"));
    }

    public override void Control(ref RoutineYardState state, ControlContext context)
    {
        long day = state.WorldMilliseconds / WeatherClock.MillisecondsPerDay;
        switch (context.Action)
        {
            case "sunrise":
                // First sunrise after the current clock reading.
                if (WeatherClock.DateAt(state.WorldMilliseconds).MillisecondsOfDay >= 6 * 60 * Minute)
                    ++day;
                state.WorldMilliseconds = (day * WeatherClock.MillisecondsPerDay + 6 * 60L * Minute)
                    % (WeatherClock.MaximumTimeMilliseconds + 1);
                break;
            case "midnight":
                state.WorldMilliseconds = ((day + 1) * WeatherClock.MillisecondsPerDay)
                    % (WeatherClock.MaximumTimeMilliseconds + 1);
                break;
            case "call": state.Interruption = (int)Activity.Gate; break;
            case "release": state.Interruption = 0; break;
            case "save": context.TryRequestSave("routine-yard"); break;
            case "load": context.TryRequestLoad("routine-yard"); break;
            case "resume": context.RequestResume(); break;
            default: throw new InvalidOperationException("Unknown routine yard control.");
        }
    }
}
