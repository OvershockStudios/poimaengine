// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Ai;

public readonly record struct SocialMemoryEntry(EntityId Participant, long CompletedTick);

/// <summary>Bounded memory of completed interactions indexed by stable actor identity.</summary>
public static class SocialMemory
{
    public const int MaximumEntries = 16;

    /// <summary>Test whether a completion with this participant is within the inclusive tick window.</summary>
    public static bool Remembers(ReadOnlySpan<SocialMemoryEntry> entries, EntityId participant,
        long tick, int retentionTicks)
    {
        if (retentionTicks < 0)
            throw new ArgumentOutOfRangeException(nameof(retentionTicks));
        int match = Find(entries, participant, tick, out _);
        return match >= 0 && tick - entries[match].CompletedTick <= retentionTicks;
    }

    /// <summary>Refresh the participant, fill the first empty slot, or replace the oldest completion.</summary>
    public static void Record(Span<SocialMemoryEntry> entries, EntityId participant, long tick)
    {
        int match = Find(entries, participant, tick, out int replacement);
        entries[match >= 0 ? match : replacement] = new(participant, tick);
    }

    private static int Find(ReadOnlySpan<SocialMemoryEntry> entries, EntityId participant, long tick,
        out int replacement)
    {
        if (entries.Length is < 1 or > MaximumEntries)
            throw new ArgumentOutOfRangeException(nameof(entries));
        if (participant == default)
            throw new ArgumentException("An interaction needs a stable participant ID.", nameof(participant));
        if (tick < 0)
            throw new ArgumentOutOfRangeException(nameof(tick));

        int match = -1, firstEmpty = -1, oldest = 0;
        for (int i = 0; i < entries.Length; ++i)
        {
            var entry = entries[i];
            if (entry.Participant == default)
            {
                if (entry.CompletedTick != 0)
                    throw new ArgumentException("An empty slot must have a zero tick.", nameof(entries));
                if (firstEmpty < 0)
                    firstEmpty = i;
                continue;
            }
            if (entry.CompletedTick < 0 || entry.CompletedTick > tick)
                throw new ArgumentException("A completion must be at or before the current tick.", nameof(entries));
            for (int previous = 0; previous < i; ++previous)
                if (entries[previous].Participant == entry.Participant)
                    throw new ArgumentException("A participant may occupy only one memory slot.", nameof(entries));
            if (entry.Participant == participant)
                match = i;
            if (entry.CompletedTick < entries[oldest].CompletedTick)
                oldest = i;
        }
        replacement = firstEmpty >= 0 ? firstEmpty : oldest;
        return match;
    }
}
