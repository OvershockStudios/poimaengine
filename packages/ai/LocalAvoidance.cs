// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Ai;

/// <summary>A committed center and an intended horizontal velocity for the next tick.</summary>
/// <remarks>Set CanSteer false with a measured velocity for an actor controlled elsewhere.</remarks>
public readonly record struct AvoidanceAgent(EntityId Id, Vector3d Position, Vector3d Velocity,
    double Radius, bool CanSteer = true);

public readonly record struct AvoidancePair(Vector3d FirstVelocity, Vector3d SecondVelocity, bool HasClearCandidate);

/// <summary>Bounded cooperative velocity selection for one pair on a shared, open walking surface.</summary>
public static class LocalAvoidance
{
    internal readonly record struct Choice(double X, double Z, double Cost);

    private static readonly (double Cos, double Sin)[] Turns = [Turn(18), Turn(36), Turn(55), Turn(75), Turn(95)];
    internal const int ChoiceCount = 13;
    private const double MaximumSpeed = 20;

    /// <summary>Select the least changed pair of candidate velocities with predicted planar clearance.</summary>
    public static AvoidancePair Choose(AvoidanceAgent first, AvoidanceAgent second,
        double horizonSeconds, double clearanceMeters)
    {
        Validate(first);
        Validate(second);
        if (first.Id == second.Id)
            throw new ArgumentException("Avoidance requires two distinct actors.", nameof(second));
        if (!(horizonSeconds > 0 && horizonSeconds <= 3))
            throw new ArgumentOutOfRangeException(nameof(horizonSeconds));
        if (!(clearanceMeters >= 0 && clearanceMeters <= 2))
            throw new ArgumentOutOfRangeException(nameof(clearanceMeters));

        // Use a stable order for exact score ties even if the caller swaps query order.
        bool swapped = first.Id.High > second.Id.High ||
            (first.Id.High == second.Id.High && first.Id.Low > second.Id.Low);
        if (swapped)
            (first, second) = (second, first);

        Span<Choice> left = stackalloc Choice[ChoiceCount];
        Span<Choice> right = stackalloc Choice[ChoiceCount];
        int leftCount = Fill(first, left), rightCount = Fill(second, right);
        double dx = second.Position.X - first.Position.X, dz = second.Position.Z - first.Position.Z;
        double keepAway = first.Radius + second.Radius + clearanceMeters;
        double keepAwaySquared = keepAway * keepAway;

        double best = double.PositiveInfinity;
        Choice a = first.CanSteer ? default : left[0];
        Choice b = second.CanSteer ? default : right[0];
        for (int i = 0; i < leftCount; ++i)
        {
            for (int j = 0; j < rightCount; ++j)
            {
                var x = left[i];
                var y = right[j];
                double cost = x.Cost + y.Cost;
                if (cost >= best || !Clear(dx, dz, y.X - x.X, y.Z - x.Z, horizonSeconds, keepAwaySquared))
                    continue;
                best = cost;
                a = x;
                b = y;
                if (best == 0)
                    break;
            }
            if (best == 0)
                break;
        }

        var outputA = new Vector3d(a.X, 0, a.Z);
        var outputB = new Vector3d(b.X, 0, b.Z);
        bool clear = double.IsFinite(best);
        return swapped ? new(outputB, outputA, clear) : new(outputA, outputB, clear);
    }

    internal static int Fill(AvoidanceAgent agent, Span<Choice> choices)
    {
        double x = agent.Velocity.X, z = agent.Velocity.Z;
        choices[0] = new(x, z, 0);
        if (!agent.CanSteer || (x == 0 && z == 0))
            return 1;
        int count = 1;
        foreach (var (cos, sin) in Turns)
        {
            choices[count++] = new(x * cos - z * sin, x * sin + z * cos, 1 - cos);
            choices[count++] = new(x * cos + z * sin, -x * sin + z * cos, 1 - cos);
        }
        choices[count++] = new(x * .5, z * .5, .5);
        choices[count++] = new(0, 0, 1.2);
        return count;
    }

    internal static bool Clear(double x, double z, double vx, double vz, double horizon, double clearanceSquared)
    {
        double speedSquared = vx * vx + vz * vz;
        double time = speedSquared > 0 ? Math.Clamp(-(x * vx + z * vz) / speedSquared, 0, horizon) : 0;
        double trialX = x + time * vx, trialZ = z + time * vz;
        return trialX * trialX + trialZ * trialZ >= clearanceSquared;
    }

    private static (double, double) Turn(double degrees) =>
        (Math.Cos(degrees * Math.PI / 180), Math.Sin(degrees * Math.PI / 180));

    internal static void Validate(AvoidanceAgent agent)
    {
        if (agent.Id == default)
            throw new ArgumentException("Avoidance requires a stable actor ID.", nameof(agent));
        if (!(Math.Abs(agent.Position.X) <= 1_000_000 && Math.Abs(agent.Position.Z) <= 1_000_000))
            throw new ArgumentOutOfRangeException(nameof(agent), "Planar position is outside the supported bounds.");
        if (!(agent.Radius > 0 && agent.Radius <= 10))
            throw new ArgumentOutOfRangeException(nameof(agent), "Capsule radius must be in (0, 10] metres.");
        if (agent.Velocity.Y != 0 ||
            !(agent.Velocity.X * agent.Velocity.X + agent.Velocity.Z * agent.Velocity.Z <= MaximumSpeed * MaximumSpeed))
            throw new ArgumentOutOfRangeException(nameof(agent), "Use a horizontal velocity of at most 20 m/s.");
    }
}
