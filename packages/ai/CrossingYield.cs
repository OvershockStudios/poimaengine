// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Ai;

/// <summary>Horizontal axis-aligned bounds on one walking level.</summary>
public readonly record struct CrossingArea(double MinX, double MinZ, double MaxX, double MaxZ);

/// <summary>Keep this caller-owned flag with an actor's route state.</summary>
public readonly record struct CrossingYieldState(bool Waiting);

/// <summary>Reserve an authored crossing for a bounded, translating obstacle.</summary>
public static class CrossingYield
{
    public static CrossingYieldState Advance(CrossingYieldState previous, CrossingArea crossing,
        Vector3d walker, Vector3d walkingVelocity, double radius, CrossingArea obstacle,
        Vector3d obstacleVelocity, double walkingLookahead, double obstacleLookahead,
        double enterMargin, double releaseMargin)
    {
        if (!Valid(crossing) || !Valid(obstacle))
            throw new ArgumentException("Use finite, nonempty crossing and obstacle bounds.");
        if (!(Math.Abs(walker.X) <= 1_000_000 && Math.Abs(walker.Z) <= 1_000_000))
            throw new ArgumentOutOfRangeException(nameof(walker));
        if (!(radius > 0 && radius <= 10))
            throw new ArgumentOutOfRangeException(nameof(radius));
        if (!HorizontalVelocity(walkingVelocity) || !HorizontalVelocity(obstacleVelocity))
            throw new ArgumentException("Use horizontal velocities of at most 20 m/s.");
        if (!(walkingLookahead > 0 && walkingLookahead <= 3))
            throw new ArgumentOutOfRangeException(nameof(walkingLookahead));
        if (!(obstacleLookahead > 0 && obstacleLookahead <= 3))
            throw new ArgumentOutOfRangeException(nameof(obstacleLookahead));
        if (!(enterMargin >= 0 && releaseMargin >= enterMargin && releaseMargin <= 2))
            throw new ArgumentOutOfRangeException(nameof(releaseMargin));

        // A pedestrian who already occupies the crossing continues out.
        // The moving-obstacle owner must provide enough admission lead time.
        if (Inside(walker, crossing, radius))
            return default;
        if (walkingVelocity == default ||
            !Sweeps(walker.X, walker.Z, walkingVelocity,
                new(crossing.MinX - radius, crossing.MinZ - radius, crossing.MaxX + radius, crossing.MaxZ + radius),
                walkingLookahead))
            return default;

        double margin = previous.Waiting ? releaseMargin : enterMargin;
        var expanded = new CrossingArea(crossing.MinX - margin, crossing.MinZ - margin,
            crossing.MaxX + margin, crossing.MaxZ + margin);
        // Translate the obstacle's minimum corner against the Minkowski box.
        var reservation = new CrossingArea(expanded.MinX - (obstacle.MaxX - obstacle.MinX),
            expanded.MinZ - (obstacle.MaxZ - obstacle.MinZ), expanded.MaxX, expanded.MaxZ);
        return new(Sweeps(obstacle.MinX, obstacle.MinZ, obstacleVelocity, reservation, obstacleLookahead));
    }

    private static bool Valid(CrossingArea a) =>
        a.MinX >= -1_000_000 && a.MaxX <= 1_000_000 && a.MinX < a.MaxX &&
        a.MinZ >= -1_000_000 && a.MaxZ <= 1_000_000 && a.MinZ < a.MaxZ;

    private static bool HorizontalVelocity(Vector3d v) => v.Y == 0 && v.X * v.X + v.Z * v.Z <= 400;

    private static bool Inside(Vector3d p, CrossingArea area, double radius) =>
        p.X >= area.MinX - radius && p.X <= area.MaxX + radius &&
        p.Z >= area.MinZ - radius && p.Z <= area.MaxZ + radius;

    private static bool Sweeps(double x, double z, Vector3d velocity, CrossingArea bounds, double seconds)
    {
        double begin = 0, end = seconds;
        return Clip(x, velocity.X, bounds.MinX, bounds.MaxX, ref begin, ref end) &&
            Clip(z, velocity.Z, bounds.MinZ, bounds.MaxZ, ref begin, ref end);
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
}
