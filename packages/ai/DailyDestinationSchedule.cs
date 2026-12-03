// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Ai;

public readonly record struct DailyDestination(int ActivityId, EntityId Destination);

/// <summary>An inclusive opening minute and exclusive closing minute on the local clock.</summary>
public readonly record struct DailyActivityWindow(int OpenMinute, int CloseMinute, int ActivityId);

public readonly record struct DailyDestinationDecision(DailyRoutineDecision Routine, EntityId Destination);

/// <summary>Resolve authored daily windows and interruptions to stable destination entities.</summary>
public sealed class DailyDestinationSchedule
{
    private readonly DailyRoutine routine;
    private readonly Dictionary<int, EntityId> destinations;

    public DailyDestinationSchedule(ReadOnlySpan<DailyDestination> activities, int fallbackActivityId,
        ReadOnlySpan<DailyActivityWindow> windows)
    {
        if (activities.Length is < 1 or > DailyRoutine.MinutesPerDay)
            throw new ArgumentOutOfRangeException(nameof(activities));
        if (windows.Length > DailyRoutine.MinutesPerDay)
            throw new ArgumentOutOfRangeException(nameof(windows));

        destinations = new(activities.Length);
        foreach (var activity in activities)
            if (activity.ActivityId <= 0 || activity.Destination == default ||
                !destinations.TryAdd(activity.ActivityId, activity.Destination))
                throw new ArgumentException("Activities need unique positive IDs and nonzero destination IDs.", nameof(activities));
        if (!destinations.ContainsKey(fallbackActivityId))
            throw new ArgumentOutOfRangeException(nameof(fallbackActivityId));

        int[] assigned = new int[DailyRoutine.MinutesPerDay];
        foreach (var window in windows)
        {
            CheckMinute(window.OpenMinute, nameof(windows));
            CheckMinute(window.CloseMinute, nameof(windows));
            if (window.OpenMinute == window.CloseMinute || !destinations.ContainsKey(window.ActivityId))
                throw new ArgumentException("Windows need different opening and closing minutes and a known activity.", nameof(windows));

            for (int minute = window.OpenMinute; minute != window.CloseMinute; minute = (minute + 1) % assigned.Length)
            {
                if (assigned[minute] != 0)
                    throw new ArgumentException("Daily activity windows cannot overlap.", nameof(windows));
                assigned[minute] = window.ActivityId;
            }
        }

        var transitions = new List<DailyActivity>();
        int previous = 0;
        for (int minute = 0; minute < assigned.Length; ++minute)
        {
            int activity = assigned[minute] == 0 ? fallbackActivityId : assigned[minute];
            if (activity == previous)
                continue;
            transitions.Add(new(minute, activity));
            previous = activity;
        }
        routine = new(transitions.ToArray());
    }

    /// <summary>Resolve the local minute of a saved absolute game clock. Zero means no interruption.</summary>
    public DailyDestinationDecision Resolve(long absoluteMinute, int interruptionActivityId = 0)
    {
        if (absoluteMinute < 0)
            throw new ArgumentOutOfRangeException(nameof(absoluteMinute));
        if (interruptionActivityId != 0 && !destinations.ContainsKey(interruptionActivityId))
            throw new ArgumentOutOfRangeException(nameof(interruptionActivityId));

        var decision = routine.Resolve((int)(absoluteMinute % DailyRoutine.MinutesPerDay), interruptionActivityId);
        return new(decision, destinations[decision.EffectiveActivityId]);
    }

    private static void CheckMinute(int minute, string parameter)
    {
        if (minute is < 0 or >= DailyRoutine.MinutesPerDay)
            throw new ArgumentOutOfRangeException(parameter, "Use local minutes from 0 through 1439.");
    }
}
