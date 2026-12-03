// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Ai;

public readonly record struct SchoolMember(EntityId Id, Vector3d Position, Vector3d Velocity);
public readonly record struct SchoolProfile(double CruiseSpeed, double Spacing, double MaximumSpeed, double Acceleration);

/// <summary>Deterministic, bounded steering for a school in a surveyed static water layer.</summary>
public static class SchoolSteering
{
    public const int MaximumMembers = 8;

    public static void Choose(ReadOnlySpan<SchoolMember> members, double headingRadians, double floor,
        double surface, double clearance, SchoolProfile profile, Span<Vector3d> velocities)
    {
        if (members.Length is < 2 or > MaximumMembers || velocities.Length < members.Length)
            throw new ArgumentException("Provide two to eight school members and one output slot per member.");
        if (!double.IsFinite(headingRadians) || Math.Abs(headingRadians) > Math.Tau)
            throw new ArgumentOutOfRangeException(nameof(headingRadians));
        if (!(floor >= -1_000_000 && surface <= 1_000_000 && clearance > 0 && clearance <= 10 &&
              surface - floor > 2 * clearance))
            throw new ArgumentException("Provide a finite water layer with room for the requested clearance.");

        if (!(profile.CruiseSpeed > 0 && profile.CruiseSpeed <= profile.MaximumSpeed &&
              profile.MaximumSpeed <= 20 && profile.Spacing > 0 && profile.Spacing <= 10 &&
              profile.Acceleration > 0 && profile.Acceleration <= 60))
            throw new ArgumentOutOfRangeException(nameof(profile));

        Span<int> order = stackalloc int[MaximumMembers];
        for (int i = 0; i < members.Length; ++i)
        {
            var member = members[i];
            if (member.Id == default || !Finite(member.Position, 1_000_000) || !Finite(member.Velocity, 20))
                throw new ArgumentException("A school member needs a stable ID and bounded pose and velocity.", nameof(members));
            if (member.Position.Y < floor + clearance || member.Position.Y > surface - clearance)
                throw new ArgumentException("A school member starts outside the surveyed depth clearance.", nameof(members));
            int slot = i;
            while (slot > 0 && Compare(member.Id, members[order[slot - 1]].Id) < 0)
            {
                order[slot] = order[slot - 1];
                --slot;
            }
            if (slot > 0 && member.Id == members[order[slot - 1]].Id)
                throw new ArgumentException("School members must have distinct identities.", nameof(members));
            order[slot] = i;
        }

        var center = default(Vector3d);
        var average = default(Vector3d);
        foreach (int i in order[..members.Length])
        {
            center = Add(center, members[i].Position);
            average = Add(average, members[i].Velocity);
        }
        center = Scale(center, 1.0 / members.Length);
        average = Scale(average, 1.0 / members.Length);
        var forward = new Vector3d(Math.Cos(headingRadians), 0, Math.Sin(headingRadians));

        foreach (int i in order[..members.Length])
        {
            var member = members[i];
            var separation = default(Vector3d);
            foreach (int j in order[..members.Length])
            {
                if (i == j)
                    continue;
                Vector3d away = Subtract(member.Position, members[j].Position);
                double length = Length(away);
                if (length >= profile.Spacing)
                    continue;
                // Resolve exact coincident diagnostic samples by stable ID.
                var normal = length > 1e-8 ? Scale(away, 1 / length)
                    : new Vector3d(Compare(member.Id, members[j].Id) < 0 ? -1 : 1, 0, 0);
                separation = Add(separation, Scale(normal, (profile.Spacing - length) * 1.4));
            }

            var towardCenter = Subtract(center, member.Position);
            Vector3d cohesion = Limit(Scale(towardCenter, .4), .55);
            Vector3d alignment = Limit(Scale(Subtract(average, member.Velocity), .18), .3);
            var desired = Add(Scale(forward, profile.CruiseSpeed), Add(cohesion, Add(alignment, Limit(separation, .9))));
            // Retain a compact vertical band inside the measured water layer.
            double mid = (floor + surface) * .5;
            desired = new(desired.X, Math.Clamp(desired.Y + (mid - member.Position.Y) * .65, -.5, .5), desired.Z);
            desired = Limit(desired, profile.MaximumSpeed);
            var next = Add(member.Velocity, Limit(Subtract(desired, member.Velocity), profile.Acceleration / 60));
            velocities[i] = new(next.X, Math.Clamp(next.Y,
                (floor + clearance - member.Position.Y) * 60, (surface - clearance - member.Position.Y) * 60), next.Z);
        }
    }

    private static int Compare(EntityId a, EntityId b) =>
        a.High == b.High ? a.Low.CompareTo(b.Low) : a.High.CompareTo(b.High);

    private static bool Finite(Vector3d v, double limit) =>
        Math.Abs(v.X) <= limit && Math.Abs(v.Y) <= limit && Math.Abs(v.Z) <= limit;

    private static double Length(Vector3d v) => Math.Sqrt(v.X * v.X + v.Y * v.Y + v.Z * v.Z);
    private static Vector3d Scale(Vector3d v, double n) => new(v.X * n, v.Y * n, v.Z * n);
    private static Vector3d Add(Vector3d a, Vector3d b) => new(a.X + b.X, a.Y + b.Y, a.Z + b.Z);
    private static Vector3d Subtract(Vector3d a, Vector3d b) => new(a.X - b.X, a.Y - b.Y, a.Z - b.Z);
    private static Vector3d Limit(Vector3d v, double maximum)
    {
        double length = Length(v);
        return length > maximum ? Scale(v, maximum / length) : v;
    }
}
