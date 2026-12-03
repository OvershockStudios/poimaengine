// SPDX-License-Identifier: Apache-2.0
namespace Poima.Ai;

/// <summary>A daily transition at the start of a local minute. Activity IDs are game-owned.</summary>
public readonly record struct DailyActivity(int StartMinute, int ActivityId);

public readonly record struct DailyRoutineDecision(int ScheduledActivityId, int EffectiveActivityId, bool Interrupted);

/// <summary>An immutable repeating schedule with explicit temporary reassignment.</summary>
public sealed class DailyRoutine
{
    public const int MinutesPerDay = 24 * 60;
    private readonly DailyActivity[] entries;

    /// <summary>Starts must be unique and in ascending order. Activity IDs must be positive.</summary>
    public DailyRoutine(ReadOnlySpan<DailyActivity> activities)
    {
        if (activities.Length is < 1 or > MinutesPerDay)
            throw new ArgumentOutOfRangeException(nameof(activities));

        entries = activities.ToArray();
        int previous = -1;
        foreach (DailyActivity activity in entries)
        {
            if (activity.StartMinute <= previous || activity.StartMinute >= MinutesPerDay || activity.ActivityId <= 0)
                throw new ArgumentException("Activities require strictly ascending minutes in 0..1439 and positive IDs.",
                    nameof(activities));
            previous = activity.StartMinute;
        }
    }

    /// <summary>Samples the current day. Pass zero to clear an interruption and resume the current scheduled activity.</summary>
    public DailyRoutineDecision Resolve(int localMinute, int interruptionActivityId = 0)
    {
        if (localMinute is < 0 or >= MinutesPerDay)
            throw new ArgumentOutOfRangeException(nameof(localMinute));
        if (interruptionActivityId < 0)
            throw new ArgumentOutOfRangeException(nameof(interruptionActivityId));

        int first = 0, end = entries.Length;
        while (first < end)
        {
            int middle = first + (end - first) / 2;
            if (entries[middle].StartMinute <= localMinute)
                first = middle + 1;
            else
                end = middle;
        }

        // Before the first transition the previous day's final activity is still in effect.
        int scheduled = entries[first == 0 ? entries.Length - 1 : first - 1].ActivityId;
        return new(scheduled, interruptionActivityId == 0 ? scheduled : interruptionActivityId,
            interruptionActivityId != 0);
    }
}
