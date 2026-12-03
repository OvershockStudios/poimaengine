// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Ai;

public enum WaterCrossingStatus { UnusableNavigationPath, Passable, Blocked, ProbeBudgetExceeded }

/// <summary>The caller keeps the blocked flag with its candidate route across ticks and saves.</summary>
public readonly record struct WaterCrossingAssessment(WaterCrossingStatus Status, int Reads, double MaximumDepthMeters);

public static class WaterCrossing
{
    /// <summary>Sample a known traversable polyline in the current gameplay tick.</summary>
    /// <remarks>Points are in world metres at foot height. Reserve the supplied budget from the
    /// runtime's shared 64 reads per tick. An undersized budget issues no native reads.</remarks>
    public static WaterCrossingAssessment Evaluate(GameContext context, ReadOnlySpan<Vector3d> route,
        double spacingMeters, int queryBudget, bool wasBlocked, double reopenDepthMeters, double closeDepthMeters)
    {
        if (queryBudget is < 0 or > 64)
            throw new ArgumentOutOfRangeException(nameof(queryBudget));
        ValidateDepths(reopenDepthMeters, closeDepthMeters);
        Span<Vector3d> probes = stackalloc Vector3d[queryBudget];
        int count = PlanProbes(route, spacingMeters, probes);
        if (count == 0)
            return new(WaterCrossingStatus.ProbeBudgetExceeded, 0, 0);

        double maximumDepth = 0;
        foreach (Vector3d point in probes[..count])
        {
            WaterSample sample = context.SampleWater(point);
            if (sample.Column is { DepthMeters: > 0 } column)
                maximumDepth = Math.Max(maximumDepth, column.SurfaceHeightMeters - point.Y);
        }
        return new(IsBlocked(wasBlocked, maximumDepth, reopenDepthMeters, closeDepthMeters)
            ? WaterCrossingStatus.Blocked : WaterCrossingStatus.Passable, count, maximumDepth);
    }

    /// <summary>Evaluate the copied corners of a complete native navigation result.
    /// The caller checks that the projected endpoints suit the intended route.</summary>
    public static WaterCrossingAssessment Evaluate(GameContext context, NavigationPathResult path,
        ReadOnlySpan<NavigationPoint> corners, double spacingMeters, int queryBudget,
        bool wasBlocked, double reopenDepthMeters, double closeDepthMeters)
    {
        if (path.Status != NavigationPathStatus.Complete || path.CornerCount == 0)
            return new(WaterCrossingStatus.UnusableNavigationPath, 0, 0);
        if (path.CornerCount < 0 || path.CornerCount > corners.Length)
            throw new ArgumentException("Supply every reported navigation corner.", nameof(corners));
        if (path.CornerCount > 64)
            return new(WaterCrossingStatus.ProbeBudgetExceeded, 0, 0);

        Span<Vector3d> route = stackalloc Vector3d[path.CornerCount];
        for (int i = 0; i < route.Length; ++i)
            route[i] = new(corners[i].X, corners[i].Y, corners[i].Z);
        return Evaluate(context, route, spacingMeters, queryBudget, wasBlocked, reopenDepthMeters, closeDepthMeters);
    }

    /// <summary>Write route endpoints and regularly spaced probes for each segment.
    /// Use a separate destination. A zero result leaves it untouched when the full plan exceeds the budget.</summary>
    public static int PlanProbes(ReadOnlySpan<Vector3d> route, double spacingMeters, Span<Vector3d> destination)
    {
        if (route.Length is < 1 or > 64)
            throw new ArgumentException("Use between 1 and 64 route points.", nameof(route));
        if (!(spacingMeters is >= .05 and <= 10))
            throw new ArgumentOutOfRangeException(nameof(spacingMeters));
        foreach (Vector3d point in route)
            if (!(Math.Abs(point.X) <= 1_000_000 && Math.Abs(point.Y) <= 1_000_000 && Math.Abs(point.Z) <= 1_000_000))
                throw new ArgumentException("Route points must be finite and within one million metres.", nameof(route));
        if (destination.IsEmpty)
            return 0;
        if (route.Overlaps(destination))
            throw new ArgumentException("Use a destination separate from the route.", nameof(destination));

        Span<int> subdivisions = stackalloc int[route.Length - 1];
        int count = 1;
        for (int i = 0; i < subdivisions.Length; ++i)
        {
            Vector3d a = route[i], b = route[i + 1];
            double x = b.X - a.X, y = b.Y - a.Y, z = b.Z - a.Z;
            subdivisions[i] = (int)Math.Ceiling(Math.Sqrt(x * x + y * y + z * z) / spacingMeters);
            if (subdivisions[i] > Math.Min(destination.Length, 64) - count)
                return 0;
            count += subdivisions[i];
        }

        destination[0] = route[0];
        int written = 1;
        for (int i = 0; i < subdivisions.Length; ++i)
        {
            Vector3d a = route[i], b = route[i + 1];
            for (int part = 1; part < subdivisions[i]; ++part)
            {
                double t = (double)part / subdivisions[i];
                destination[written++] = new(a.X + (b.X - a.X) * t, a.Y + (b.Y - a.Y) * t, a.Z + (b.Z - a.Z) * t);
            }
            if (subdivisions[i] != 0)
                destination[written++] = b;
        }
        return count;
    }

    /// <summary>Close above the closing depth and reopen at or below the lower reopening depth.</summary>
    public static bool IsBlocked(bool wasBlocked, double depthMeters, double reopenDepthMeters, double closeDepthMeters)
    {
        ValidateDepths(reopenDepthMeters, closeDepthMeters);
        if (!double.IsFinite(depthMeters) || depthMeters < 0)
            throw new ArgumentOutOfRangeException(nameof(depthMeters));
        return depthMeters > (wasBlocked ? reopenDepthMeters : closeDepthMeters);
    }

    private static void ValidateDepths(double reopen, double close)
    {
        if (!(reopen >= 0 && reopen < close && double.IsFinite(close)))
            throw new ArgumentException("Closing depth must be finite and greater than nonnegative reopening depth.");
    }
}
