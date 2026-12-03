// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

DailyActivity[] authored = [new(360, 8), new(720, 3), new(721, 8), new(1320, 6)];
var schedule = new DailyRoutine(authored);
authored[0] = new(0, 100);

for (int minute = 0; minute < DailyRoutine.MinutesPerDay; ++minute)
{
    int activity = minute switch
    {
        >= 360 and < 720 => 8,
        720 => 3,
        >= 721 and < 1320 => 8,
        _ => 6
    };
    Require(schedule.Resolve(minute) == new DailyRoutineDecision(activity, activity, false));
    Require(schedule.Resolve(minute, 17) == new DailyRoutineDecision(activity, 17, true));
    Require(schedule.Resolve(minute, activity) == new DailyRoutineDecision(activity, activity, true));
}

var full = new DailyRoutine(Enumerable.Range(0, DailyRoutine.MinutesPerDay)
    .Select(i => new DailyActivity(i, i + 1)).ToArray());
Require(full.Resolve(0).ScheduledActivityId == 1);
Require(full.Resolve(1439).ScheduledActivityId == 1440);
Require(new DailyRoutine([new(900, 5)]).Resolve(0).ScheduledActivityId == 5);
Require(schedule.Resolve(1439).ScheduledActivityId == schedule.Resolve(0).ScheduledActivityId);

Reject<ArgumentOutOfRangeException>(() => new DailyRoutine([]));
Reject<ArgumentOutOfRangeException>(() => new DailyRoutine(new DailyActivity[1441]));
Reject<ArgumentException>(() => new DailyRoutine([new(-1, 1)]));
Reject<ArgumentException>(() => new DailyRoutine([new(1440, 1)]));
Reject<ArgumentException>(() => new DailyRoutine([new(0, 0)]));
Reject<ArgumentException>(() => new DailyRoutine([new(7, 1), new(7, 2)]));
Reject<ArgumentException>(() => new DailyRoutine([new(7, 1), new(6, 2)]));
Reject<ArgumentOutOfRangeException>(() => schedule.Resolve(-1));
Reject<ArgumentOutOfRangeException>(() => schedule.Resolve(1440));
Reject<ArgumentOutOfRangeException>(() => schedule.Resolve(0, -1));
DailyDestination[] places = [new(1, new(0, 10)), new(2, new(0, 20)), new(3, new(0, 30))];
DailyActivityWindow[] windows = [new(1438, 2, 2), new(2, 3, 3), new(400, 480, 3)];
var timed = new DailyDestinationSchedule(places, 1, windows);
windows[0] = new(10, 11, 1);
places[1] = new(2, new(0, 99));
for (long minute = 0; minute < DailyRoutine.MinutesPerDay * 3; ++minute)
{
    int local = (int)(minute % DailyRoutine.MinutesPerDay);
    int activity = local is < 2 or >= 1438 ? 2 : local is 2 or (>= 400 and < 480) ? 3 : 1;
    Require(timed.Resolve(minute) == new DailyDestinationDecision(new(activity, activity, false), new(0, (ulong)activity * 10)));
    Require(timed.Resolve(minute, 3) == new DailyDestinationDecision(new(activity, 3, true), new(0, 30)));
}
Require(timed.Resolve(long.MaxValue) == timed.Resolve(long.MaxValue % DailyRoutine.MinutesPerDay));
Require(new DailyDestinationSchedule(places, 1, []).Resolve(1439).Destination == new EntityId(0, 10));
Require(new DailyDestinationSchedule(places, 1, [new(1438, 0, 3)]).Resolve(1440).Destination == new EntityId(0, 10));

Reject<ArgumentException>(() => new DailyDestinationSchedule(places, 1, [new(1438, 3, 2), new(1, 4, 3)]));
Reject<ArgumentException>(() => new DailyDestinationSchedule(places, 1, [new(500, 700, 2), new(600, 800, 2)]));
Reject<ArgumentException>(() => new DailyDestinationSchedule(places, 1, [new(10, 10, 2)]));
Reject<ArgumentException>(() => new DailyDestinationSchedule(places, 1, [new(5, 6, 4)]));
Reject<ArgumentException>(() => new DailyDestinationSchedule([new(1, default)], 1, []));
Reject<ArgumentException>(() => new DailyDestinationSchedule([new(1, new(0, 10)), new(1, new(0, 20))], 1, []));
Reject<ArgumentOutOfRangeException>(() => new DailyDestinationSchedule(places, 4, []));
Reject<ArgumentOutOfRangeException>(() => new DailyDestinationSchedule(places, 1, [new(1430, 1440, 2)]));
Reject<ArgumentOutOfRangeException>(() => timed.Resolve(-1));
Reject<ArgumentOutOfRangeException>(() => timed.Resolve(0, 4));
Console.WriteLine("Daily transitions and destination windows verified across midnight, interruption, overlaps and invalid inputs.");

static void Require(bool condition)
{
    if (!condition) throw new InvalidOperationException("Unexpected routine decision.");
}

static void Reject<T>(Action run) where T : ArgumentException
{
    try { run(); }
    catch (T failure) when (failure.GetType() == typeof(T)) { return; }
    throw new InvalidOperationException($"Expected {typeof(T).Name}.");
}
