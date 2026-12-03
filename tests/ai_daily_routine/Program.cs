// SPDX-License-Identifier: Apache-2.0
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
Console.WriteLine("Daily routine verified for all 1,440 minutes, interruption, midnight and invalid inputs.");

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
