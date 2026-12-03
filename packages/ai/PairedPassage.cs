// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Ai;

public readonly record struct PassageState(EntityId Owner, EntityId LastGranted);

/// <summary>Arbitrates one authored single-lane passage for two fixed actors.</summary>
public sealed class PairedPassage
{
    private readonly EntityId first;
    private readonly EntityId second;
    private readonly EntityId firstTie;

    public PairedPassage(EntityId first, EntityId second)
    {
        if (first == default || second == default || first == second)
            throw new ArgumentException("Passage participants need distinct, nonempty entity IDs.");
        this.first = first;
        this.second = second;
        firstTie = first.High < second.High || (first.High == second.High && first.Low < second.Low)
            ? first : second;
    }

    /// <summary>
    /// Grant the passage only to an actor at its waiting point. Keep the grant
    /// until that owner reaches its clear point. Choose the other actor on a tie
    /// after a previous grant, or the smaller stable ID on the first tie.
    /// </summary>
    public PassageState Advance(PassageState previous, bool firstReady, bool secondReady, bool ownerCleared)
    {
        if ((previous.LastGranted != default && previous.LastGranted != first && previous.LastGranted != second)
            || (previous.Owner != default && previous.Owner != previous.LastGranted))
            throw new ArgumentException("Saved passage state does not match its participant pair.", nameof(previous));
        if (previous.Owner != default && !ownerCleared)
            return previous;

        EntityId owner = default;
        if (firstReady && secondReady)
            owner = previous.LastGranted == default ? firstTie
                : previous.LastGranted == first ? second : first;
        else if (firstReady)
            owner = first;
        else if (secondReady)
            owner = second;
        return owner == default ? previous with { Owner = default } : new(owner, owner);
    }
}
