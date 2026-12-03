// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Ai;

public enum NavigationFollowStatus { Idle, Moving, Arrived }
public readonly record struct NavigationFollowStep(NavigationFollowStatus Status, Vector3d Target);

/// <summary>Bounded route admission and cursor advancement. The game owns the copied corners and cursor.</summary>
public static class NavigationFollower
{
    public const int MaximumCorners = 32;

    /// <summary>Copy a complete route with suitable endpoint projection into caller-owned storage.</summary>
    /// <remarks>Zero means refusal. On refusal the destination is untouched.</remarks>
    public static int Accept(NavigationPathResult path, ReadOnlySpan<NavigationPoint> corners,
        Span<NavigationPoint> destination, double maximumProjectionMeters)
    {
        if (!(maximumProjectionMeters >= 0 && double.IsFinite(maximumProjectionMeters)))
            throw new ArgumentOutOfRangeException(nameof(maximumProjectionMeters));
        if (!path.Complete || path.CornerCount is < 1 or > MaximumCorners ||
            path.CornerCount > corners.Length || path.CornerCount > destination.Length ||
            !WithinProjection(path.StartProjectionDistance, maximumProjectionMeters) ||
            !WithinProjection(path.EndProjectionDistance, maximumProjectionMeters))
            return 0;

        ReadOnlySpan<NavigationPoint> route = corners[..path.CornerCount];
        foreach (NavigationPoint corner in route)
            if (!Finite(corner))
                return 0;
        route.CopyTo(destination);
        return route.Length;
    }

    /// <summary>Skip reached corners and return the next steering target or completed arrival.</summary>
    public static NavigationFollowStep Advance(ReadOnlySpan<NavigationPoint> route, ref int cursor,
        Vector3d foot, double cornerRadius, double arrivalRadius, double verticalTolerance)
    {
        if (route.Length > MaximumCorners || cursor < 0 || cursor > route.Length)
            throw new ArgumentException("The route or persisted cursor is outside its bounds.");
        if (!(arrivalRadius > 0 && arrivalRadius <= cornerRadius && cornerRadius <= 2 &&
              verticalTolerance >= 0 && verticalTolerance <= 2))
            throw new ArgumentException("Use positive horizontal radii and a finite vertical tolerance within two metres.");
        if (!double.IsFinite(foot.X) || !double.IsFinite(foot.Y) || !double.IsFinite(foot.Z))
            throw new ArgumentException("Use a finite controller foot position.", nameof(foot));
        if (route.IsEmpty)
            return new(NavigationFollowStatus.Idle, default);

        // Validate the full persisted slice before changing the cursor.
        foreach (NavigationPoint corner in route)
            if (!Finite(corner))
                throw new ArgumentException("Route coordinates must be finite.", nameof(route));

        while (cursor < route.Length)
        {
            NavigationPoint target = route[cursor];
            double dx = target.X - foot.X, dz = target.Z - foot.Z;
            double radius = cursor == route.Length - 1 ? arrivalRadius : cornerRadius;
            if (dx * dx + dz * dz > radius * radius || Math.Abs(target.Y - foot.Y) > verticalTolerance)
                return new(NavigationFollowStatus.Moving, new(target.X, target.Y, target.Z));
            ++cursor;
        }
        return new(NavigationFollowStatus.Arrived, default);
    }

    private static bool WithinProjection(double? distance, double limit) => distance is >= 0 && distance <= limit;
    private static bool Finite(NavigationPoint point) =>
        float.IsFinite(point.X) && float.IsFinite(point.Y) && float.IsFinite(point.Z);
}
