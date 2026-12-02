// SPDX-License-Identifier: Apache-2.0
using System;

namespace Poima.Camera;

public readonly record struct CameraPathKeyframe(uint Tick, CameraPoseOffset Pose);

/// <summary>A seekable path in metres relative to a dedicated camera's authored local pose.</summary>
public sealed class CinematicCameraPath
{
    private readonly CameraPathKeyframe[] keyframes;

    public CinematicCameraPath(ReadOnlySpan<CameraPathKeyframe> keyframes)
    {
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
