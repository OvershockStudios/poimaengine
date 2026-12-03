// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Ai;

/// <summary>Closed, axis-aligned horizontal bounds of a static obstacle on the walking level.</summary>
public readonly record struct AvoidanceWall(double MinX, double MinZ, double MaxX, double MaxZ);
public readonly record struct AvoidanceGroupResult(bool HasClearCandidate, int WallVetoes);

/// <summary>Choose a mutually clear finite candidate set for two to four actors on one walking level.</summary>
public static class GroupAvoidance
{
    public const int MaximumActors = 4;
    public const int MaximumWalls = 16;
    private const int CandidateCapacity = MaximumActors * LocalAvoidance.ChoiceCount;

    /// <summary>Choose velocities in caller input order. Provide one committed snapshot for all actors and walls.</summary>
    public static AvoidanceGroupResult Choose(ReadOnlySpan<AvoidanceAgent> actors,
        ReadOnlySpan<AvoidanceWall> walls, double horizonSeconds, double peerClearance, double wallClearance,
        Span<Vector3d> output)
    {
        if (actors.Length is < 2 or > MaximumActors || output.Length < actors.Length)
            throw new ArgumentException("Provide a group of two to four actors and one output slot per actor.");
        if (walls.Length > MaximumWalls)
            throw new ArgumentOutOfRangeException(nameof(walls));
        if (!(horizonSeconds > 0 && horizonSeconds <= 3))
            throw new ArgumentOutOfRangeException(nameof(horizonSeconds));
        if (!(peerClearance >= 0 && peerClearance <= 2))
            throw new ArgumentOutOfRangeException(nameof(peerClearance));
        if (!(wallClearance >= 0 && wallClearance <= 2))
            throw new ArgumentOutOfRangeException(nameof(wallClearance));
        foreach (var wall in walls)
            if (!(wall.MinX >= -1_000_000 && wall.MaxX <= 1_000_000 && wall.MinX < wall.MaxX &&
                  wall.MinZ >= -1_000_000 && wall.MaxZ <= 1_000_000 && wall.MinZ < wall.MaxZ))
                throw new ArgumentException("Use finite, nonempty wall bounds in the supported world range.", nameof(walls));

        Span<int> order = stackalloc int[MaximumActors];
        for (int i = 0; i < actors.Length; ++i)
        {
            LocalAvoidance.Validate(actors[i]);
            int slot = i;
            while (slot > 0 && Compare(actors[i].Id, actors[order[slot - 1]].Id) < 0)
            {
                order[slot] = order[slot - 1];
                --slot;
            }
            if (slot > 0 && actors[i].Id == actors[order[slot - 1]].Id)
                throw new ArgumentException("Group actors must have distinct identities.", nameof(actors));
            order[slot] = i;
        }

        Span<AvoidanceAgent> sorted = stackalloc AvoidanceAgent[MaximumActors];
        Span<LocalAvoidance.Choice> choices = stackalloc LocalAvoidance.Choice[CandidateCapacity];
        Span<int> counts = stackalloc int[MaximumActors];
        int wallVetoes = 0;
        for (int i = 0; i < actors.Length; ++i)
        {
            AvoidanceAgent actor = sorted[i] = actors[order[i]];
            var candidates = choices.Slice(i * LocalAvoidance.ChoiceCount, LocalAvoidance.ChoiceCount);
            int offered = LocalAvoidance.Fill(actor, candidates);
            int accepted = 0;
            foreach (var candidate in candidates[..offered])
            {
                if (HitsWall(actor, candidate, walls, horizonSeconds, wallClearance))
                {
                    ++wallVetoes;
                    continue;
                }
                candidates[accepted++] = candidate;
            }
            counts[i] = accepted;
        }

        Span<LocalAvoidance.Choice> trial = stackalloc LocalAvoidance.Choice[MaximumActors];
        Span<LocalAvoidance.Choice> best = stackalloc LocalAvoidance.Choice[MaximumActors];
        double bestCost = double.PositiveInfinity;
        Search(sorted[..actors.Length], choices, counts, horizonSeconds, peerClearance,
            depth: 0, score: 0, trial, best, ref bestCost);
        bool clear = double.IsFinite(bestCost);
        for (int i = 0; i < actors.Length; ++i)
        {
            output[order[i]] = clear ? new(best[i].X, 0, best[i].Z)
                : sorted[i].CanSteer ? default : sorted[i].Velocity;
        }
        return new(clear, wallVetoes);
    }

    private static void Search(ReadOnlySpan<AvoidanceAgent> actors, ReadOnlySpan<LocalAvoidance.Choice> choices,
        ReadOnlySpan<int> counts, double horizon, double clearance, int depth, double score,
        Span<LocalAvoidance.Choice> trial, Span<LocalAvoidance.Choice> best, ref double bestCost)
    {
        if (score >= bestCost)
            return;
        if (depth == actors.Length)
        {
            bestCost = score;
            trial[..depth].CopyTo(best);
            return;
        }

        var actor = actors[depth];
        foreach (var motion in choices.Slice(depth * LocalAvoidance.ChoiceCount, counts[depth]))
        {
            if (score + motion.Cost >= bestCost)
                continue;
            bool fits = true;
            for (int i = 0; i < depth; ++i)
            {
                var other = actors[i];
                double gap = actor.Radius + other.Radius + clearance;
                if (LocalAvoidance.Clear(actor.Position.X - other.Position.X, actor.Position.Z - other.Position.Z,
                        motion.X - trial[i].X, motion.Z - trial[i].Z, horizon, gap * gap))
                    continue;
                fits = false;
                break;
            }
            if (fits)
            {
                trial[depth] = motion;
                Search(actors, choices, counts, horizon, clearance, depth + 1, score + motion.Cost,
                    trial, best, ref bestCost);
            }
        }
    }

    private static bool HitsWall(AvoidanceAgent actor, LocalAvoidance.Choice motion,
        ReadOnlySpan<AvoidanceWall> walls, double horizon, double clearance)
    {
        // Expand each wall's axis-aligned box conservatively by the actor's
        // radius and margin. Intersect the same finite swept segment as peers.
        double padding = actor.Radius + clearance;
        foreach (var wall in walls)
        {
            double begin = 0, end = horizon;
            if (Clip(actor.Position.X, motion.X, wall.MinX - padding, wall.MaxX + padding, ref begin, ref end) &&
                Clip(actor.Position.Z, motion.Z, wall.MinZ - padding, wall.MaxZ + padding, ref begin, ref end))
                return true;
        }
        return false;
    }

    private static bool Clip(double origin, double speed, double low, double high, ref double begin, ref double end)
    {
        if (speed == 0)
            return origin >= low && origin <= high;
        double a = (low - origin) / speed, b = (high - origin) / speed;
        begin = Math.Max(begin, Math.Min(a, b));
        end = Math.Min(end, Math.Max(a, b));
        return begin <= end;
    }

    private static int Compare(EntityId a, EntityId b) =>
        a.High == b.High ? a.Low.CompareTo(b.Low) : a.High.CompareTo(b.High);
}
