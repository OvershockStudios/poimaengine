// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

var first = new EntityId(2, 10);
var second = new EntityId(3, 10);
var third = new EntityId(0, 20);
var entries = new SocialMemoryEntry[2];

Check(!SocialMemory.Remembers(entries, first, 0, 0), "An empty table remembered someone.");
SocialMemory.Record(entries, first, 0);
Check(SocialMemory.Remembers(entries, first, 0, 0), "A tick-zero completion was lost.");
Check(!SocialMemory.Remembers(entries, second, 0, 0), "Two actors shared a low ID and were confused.");
SocialMemory.Record(entries, second, 0);
SocialMemory.Record(entries, third, 1);
Check(entries[0] == new SocialMemoryEntry(third, 1) && entries[1].Participant == second,
    "A same-tick eviction did not replace the first slot.");
Check(SocialMemory.Remembers(entries, second, 10, 10), "The exact retention boundary expired.");
Check(!SocialMemory.Remembers(entries, second, 11, 10), "An old completion still matched.");
SocialMemory.Record(entries, second, 11);
Check(entries[0].Participant == third && entries[1] == new SocialMemoryEntry(second, 11),
    "A refresh did not update the existing slot.");
SocialMemory.Record(entries, first, 12);
Check(entries[0] == new SocialMemoryEntry(first, 12) && entries[1].Participant == second,
    "A full table did not evict the oldest completion.");

var invalid = new SocialMemoryEntry[] { new(first, 2), new(first, 3) };
Reject(() => SocialMemory.Record(invalid, third, 4));
Check(invalid.SequenceEqual(new SocialMemoryEntry[] { new(first, 2), new(first, 3) }),
    "A refused record changed its caller-owned table.");
Reject(() => SocialMemory.Remembers(entries, first, 11, 0));
Reject(() => SocialMemory.Remembers(entries, second, 12, -1));
Reject(() => SocialMemory.Record([], first, 12));
Reject(() => SocialMemory.Record(entries, default, 12));
Reject(() => SocialMemory.Record([new(default, 1)], first, 12));
Console.WriteLine("Social memory identity, expiry, bounded eviction and failure atomicity passed.");

static void Check(bool condition, string reason)
{
    if (!condition)
        throw new InvalidOperationException(reason);
}

static void Reject(Action action)
{
    try
    {
        action();
    }
    catch (ArgumentException)
    {
        return;
    }
    throw new InvalidOperationException("Expected the invalid memory operation to be refused.");
}
