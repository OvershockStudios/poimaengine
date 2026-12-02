// SPDX-License-Identifier: Apache-2.0
using System;

namespace Poima.Camera;

public enum CameraPathMotion { StopAtKeys, FlyThrough }

public readonly record struct CameraPathKeyframe(uint Tick, CameraPoseOffset Pose);

/// <summary>A seekable path in metres relative to a dedicated camera's authored local pose.</summary>
public sealed class CinematicCameraPath
{
    private readonly CameraPathKeyframe[] keyframes;
    private readonly FlyThroughKey[]? flyThrough;

    private readonly record struct FlyThroughKey(Quaterniond Rotation, Vector3d LinearTangent, Quaterniond AngularTangent);

    public CinematicCameraPath(ReadOnlySpan<CameraPathKeyframe> keyframes)
        : this(keyframes, CameraPathMotion.StopAtKeys) { }

    public CinematicCameraPath(ReadOnlySpan<CameraPathKeyframe> keyframes, CameraPathMotion motion)
    {
        if (motion is not (CameraPathMotion.StopAtKeys or CameraPathMotion.FlyThrough))
            throw new ArgumentOutOfRangeException(nameof(motion));
        if (keyframes.Length is < 2 or > 64 || keyframes[0].Tick != 0)
            throw new ArgumentException("Supply 2 to 64 camera keyframes starting at tick zero.", nameof(keyframes));
        for (int i = 0; i < keyframes.Length; i++)
        {
            CameraPathKeyframe key = keyframes[i];
            Vector3d position = key.Pose.Position;
            double squared = Dot(key.Pose.Rotation, key.Pose.Rotation);
            if ((i != 0 && key.Tick <= keyframes[i - 1].Tick) ||
                !(Math.Abs(position.X) <= 10 && Math.Abs(position.Y) <= 10 && Math.Abs(position.Z) <= 10) ||
                !(Math.Abs(squared - 1) <= 1e-8))
                throw new ArgumentException("Camera keys need increasing ticks, local offsets within ±10 metres per axis, and unit rotations.", nameof(keyframes));
        }
        this.keyframes = keyframes.ToArray();
        if (motion == CameraPathMotion.FlyThrough)
            flyThrough = PrepareFlyThrough(this.keyframes);
    }

    public uint DurationTicks => keyframes[^1].Tick;

    public CameraPoseOffset Sample(ulong tick)
    {
        if (tick >= DurationTicks)
            return keyframes[^1].Pose;
        int left = 0, right = keyframes.Length - 1;
        while (right - left > 1)
        {
            int middle = (left + right) / 2;
            if (keyframes[middle].Tick <= tick)
                left = middle;
            else
                right = middle;
        }

        CameraPathKeyframe a = keyframes[left], b = keyframes[right];
        if (tick == a.Tick)
            return a.Pose;
        double fraction = (double)(tick - a.Tick) / (b.Tick - a.Tick);
        if (flyThrough is { } path)
            return SampleFlyThrough(a, b, path[left], path[right], fraction);
        // Rest at each authored waypoint. The easing has zero first and second
        // derivatives at both ends, even when adjoining segment lengths differ.
        double eased = fraction * fraction * fraction * (10 + fraction * (-15 + 6 * fraction));
        Vector3d p = a.Pose.Position, q = b.Pose.Position;
        return new(new(Mix(p.X, q.X, eased), Mix(p.Y, q.Y, eased), Mix(p.Z, q.Z, eased)),
            ShortestRotation(a.Pose.Rotation, b.Pose.Rotation, eased));
    }

    /// <summary>Stage the sampled world-camera channel during a game declaring ICameraPoseGame.</summary>
    public void Apply(GameContext context, EntityId camera, ulong tick) =>
        context.SetCameraPose(camera, world: Sample(tick));

    private static FlyThroughKey[] PrepareFlyThrough(CameraPathKeyframe[] keys)
    {
        var path = new FlyThroughKey[keys.Length];
        for (int i = 0; i < keys.Length; i++)
        {
            // Canonicalize an antipodal pair first so an exact half-turn has
            // the same interpolation choice if the caller negates any key.
            var rotation = CanonicalRotation(Normalize(keys[i].Pose.Rotation));
            if (i != 0 && Dot(path[i - 1].Rotation, rotation) < 0)
                rotation = Scale(rotation, -1);
            path[i] = new(rotation, default, default);
        }
        for (int i = 1; i < keys.Length - 1; i++)
        {
            double before = keys[i].Tick - keys[i - 1].Tick, after = keys[i + 1].Tick - keys[i].Tick;
            Vector3d a = keys[i - 1].Pose.Position, b = keys[i].Pose.Position, c = keys[i + 1].Pose.Position;
            path[i] = path[i] with
            {
                LinearTangent = new(
                    MonotoneTangent((b.X - a.X) / before, (c.X - b.X) / after, before, after),
                    MonotoneTangent((b.Y - a.Y) / before, (c.Y - b.Y) / after, before, after),
                    MonotoneTangent((b.Z - a.Z) / before, (c.Z - b.Z) / after, before, after)),
                AngularTangent = AngularTangent(path[i - 1].Rotation, path[i].Rotation,
                    path[i + 1].Rotation, before, after)
            };
        }
        return path;
    }

    private static double MonotoneTangent(double incoming, double outgoing, double before, double after)
    {
        if (incoming == 0 || outgoing == 0 || (incoming > 0) != (outgoing > 0))
            return 0;
        // Algebraically the weighted harmonic mean. Scale by the smaller
        // slope first to avoid reciprocal overflow on very small inputs.
        double first = 2 * after + before, second = after + 2 * before;
        double slope = Math.Min(Math.Abs(incoming), Math.Abs(outgoing));
        return Math.CopySign(slope * ((first + second) /
            (first * (slope / Math.Abs(incoming)) + second * (slope / Math.Abs(outgoing)))), incoming);
    }

    private static Quaterniond AngularTangent(Quaterniond a, Quaterniond b, Quaterniond c, double before, double after)
    {
        double ab = Math.Clamp(Dot(a, b), 0, 1), bc = Math.Clamp(Dot(b, c), 0, 1);
        var incoming = Add(Scale(a, -1), Scale(b, ab));
        var outgoing = Add(c, Scale(b, -bc));
        double incomingLength = Math.Sqrt(Dot(incoming, incoming)), outgoingLength = Math.Sqrt(Dot(outgoing, outgoing));
        if (incomingLength < 1e-12 || outgoingLength < 1e-12 || Dot(incoming, outgoing) <= 0)
            return default;
        var direction = Normalize(Add(Scale(incoming, 1 / incomingLength), Scale(outgoing, 1 / outgoingLength)));
        double speed = MonotoneTangent(Math.Atan2(incomingLength, ab) / before,
            Math.Atan2(outgoingLength, bc) / after, before, after);
        // A cubic control can move at most 1/4 from its endpoint in R4.
        // The four controls then stay in the strict hemisphere of a + b,
        // since aligned unit endpoints have dot(a,b) >= 0. Normalizing
        // the cubic is well-defined everywhere and keeps the shared derivative.
        return Scale(direction, Math.Min(speed, .75 / Math.Max(before, after)));
    }

    private static CameraPoseOffset SampleFlyThrough(CameraPathKeyframe a, CameraPathKeyframe b,
        FlyThroughKey left, FlyThroughKey right, double t)
    {
        double thirdDuration = (b.Tick - a.Tick) / 3.0;
        Vector3d p = a.Pose.Position, q = b.Pose.Position;
        Vector3d u = left.LinearTangent, v = right.LinearTangent;
        Quaterniond start = left.Rotation, end = right.Rotation;
        var first = Add(start, Scale(left.AngularTangent, thirdDuration));
        var second = Add(end, Scale(right.AngularTangent, -thirdDuration));
        var inner = Mix(first, second, t);
        var towardStart = Mix(Mix(start, first, t), inner, t);
        var towardEnd = Mix(inner, Mix(second, end, t), t);
        return new(new(
            PositionCubic(p.X, q.X, u.X, v.X, thirdDuration, t),
            PositionCubic(p.Y, q.Y, u.Y, v.Y, thirdDuration, t),
            PositionCubic(p.Z, q.Z, u.Z, v.Z, thirdDuration, t)),
            Normalize(Mix(towardStart, towardEnd, t)));
    }

    private static double PositionCubic(double start, double end, double incoming, double outgoing,
        double thirdDuration, double t)
    {
        double low = Math.Min(start, end), high = Math.Max(start, end);
        // Monotone slopes already put the controls in this interval.
        // Clamp the controls against rounding at a representable boundary.
        double first = Math.Clamp(start + incoming * thirdDuration, low, high);
        double second = Math.Clamp(end - outgoing * thirdDuration, low, high);
        double inner = Mix(first, second, t);
        return Mix(Mix(Mix(start, first, t), inner, t), Mix(inner, Mix(second, end, t), t), t);
    }

    private static Quaterniond CanonicalRotation(Quaterniond q)
    {
        double sign = q.W != 0 ? q.W : q.X != 0 ? q.X : q.Y != 0 ? q.Y : q.Z;
        return sign < 0 ? Scale(q, -1) : q;
    }

    private static Quaterniond Add(Quaterniond a, Quaterniond b) =>
        new(a.X + b.X, a.Y + b.Y, a.Z + b.Z, a.W + b.W);

    private static Quaterniond Mix(Quaterniond a, Quaterniond b, double t) =>
        new(Mix(a.X, b.X, t), Mix(a.Y, b.Y, t), Mix(a.Z, b.Z, t), Mix(a.W, b.W, t));

    private static double Mix(double a, double b, double u) => a + (b - a) * u;

    private static double Dot(Quaterniond a, Quaterniond b) =>
        a.X * b.X + a.Y * b.Y + a.Z * b.Z + a.W * b.W;

    private static Quaterniond Scale(Quaterniond q, double scale) =>
        new(q.X * scale, q.Y * scale, q.Z * scale, q.W * scale);

    private static Quaterniond Normalize(Quaterniond q) => Scale(q, 1 / Math.Sqrt(Dot(q, q)));

    private static Quaterniond ShortestRotation(Quaterniond a, Quaterniond b, double u)
    {
        a = Normalize(a);
        b = Normalize(b);
        double dot = Dot(a, b);
        if (dot < 0)
        {
            b = Scale(b, -1);
            dot = -dot;
        }
        double left = 1 - u, right = u;
        if (dot < .999999)
        {
            double angle = Math.Acos(dot);
            double inverseSine = 1 / Math.Sin(angle);
            left = Math.Sin(left * angle) * inverseSine;
            right = Math.Sin(right * angle) * inverseSine;
        }
        return Normalize(new(a.X * left + b.X * right, a.Y * left + b.Y * right,
            a.Z * left + b.Z * right, a.W * left + b.W * right));
    }
}
