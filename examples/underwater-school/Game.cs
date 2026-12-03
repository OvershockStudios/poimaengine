// SPDX-License-Identifier: Apache-2.0
using System.Globalization;
using System.Numerics;
using Poima;
using Poima.Ai;

namespace Poima.Examples;

[GameplayComponent("a7d26b89c1134a25b3f809ec5cba42ad")]
public partial struct SurveyedWater
{
    [GameplayField("41efa0fa493a4bb7bb39c4a4f9e058a4")] public double Floor;
    [GameplayField("39408a5bf5744a939d4ee7030ab554f9")] public double Surface;
}

[GameplayComponent("914e588a6c5f4f8894bc7e28f08c3b14")]
public partial struct SchoolTrack
{
    [GameplayField("cd361b97302346bf828f6824d09fed5f")] public double PreviousX;
    [GameplayField("3f15b9ab63ed43dbba49511d8f2ff274")] public double PreviousY;
    [GameplayField("854bad1ea5c94390a216f35bd0af6a16")] public double PreviousZ;
    [GameplayField("159c208db9474c7eb8be32fc4543aa6f")] public int HasSample;
}

public struct SchoolState
{
    public int TargetHeading;
    public double Heading;
    public int BoundaryTurns, AheadCasts, MovementCasts, HeldTicks;
    public double MinimumPairDistance, MaximumPairDistance, MinimumDepthMargin;
    public EntityId LastBoundary;
}

[GameModule("poima.example.underwater-school")]
public sealed class UnderwaterSchoolGame : Game<SchoolState>, ICapsuleCastGame
{
    private static readonly EntityId[] Members = [new(0, 300), new(0, 301), new(0, 302), new(0, 303), new(0, 304)];
    private static readonly EntityId Habitat = new(0, 10);
    private static readonly UiId Status = new(0, 501);
    private static readonly SchoolProfile Profile = new(1.6, 1.05, 2.1, 5);
    private const double Radius = .24;
    private const double DepthClearance = .35;
    private const double TurnPerTick = .11;

    public override void Initialize(ref SchoolState state) => state = new()
    {
        MinimumDepthMargin = 100,
        MinimumPairDistance = 100
    };

    public override void Tick(ref SchoolState state, GameContext context)
    {
        var water = context.Get<SurveyedWater>(Habitat);
        Span<SchoolMember> observations = stackalloc SchoolMember[5];
        Span<WorldTransform> poses = stackalloc WorldTransform[5];
        for (int i = 0; i < Members.Length; ++i)
        {
            var entity = context.Get(Members[i]);
            poses[i] = entity.Transform;
            var track = context.Get<SchoolTrack>(Members[i]);
            var p = poses[i].Position;
            // Completed one-tick kinematic targets clear native velocity.
            // Measure displacement from the preceding committed sample.
            Vector3d velocity = track.HasSample == 0 ? default : new(
                (p.X - track.PreviousX) * 60, (p.Y - track.PreviousY) * 60, (p.Z - track.PreviousZ) * 60);
            observations[i] = new(Members[i], p, velocity);
            track = new() { PreviousX = p.X, PreviousY = p.Y, PreviousZ = p.Z, HasSample = 1 };
            context.Set(Members[i], in track);
            double y = p.Y;
            state.MinimumDepthMargin = Math.Min(state.MinimumDepthMargin, Math.Min(y - water.Floor, water.Surface - y));
        }

        double turn = HeadingError(state);
        if (Math.Abs(turn) < 1e-10)
        {
            var forward = new Vector3d(Math.Cos(state.Heading), 0, Math.Sin(state.Heading));
            foreach (var fish in observations)
            {
                ++state.AheadCasts;
                var hit = context.CapsuleCast(fish.Position, new(0, 0, 0, 1), Radius, 0, forward, 1.35, Members);
                if (hit is null)
                    continue;
                state.LastBoundary = hit.Value.Entity;
                ++state.BoundaryTurns;
                state.TargetHeading = (state.TargetHeading + 1) % 4;
                turn = HeadingError(state);
                break;
            }
        }
        state.Heading = Math.IEEERemainder(state.Heading + Math.Clamp(turn, -TurnPerTick, TurnPerTick), Math.Tau);

        Span<Vector3d> velocities = stackalloc Vector3d[5];
        Span<Vector3d> targets = stackalloc Vector3d[5];
        SchoolSteering.Choose(observations, state.Heading, water.Floor, water.Surface, DepthClearance, Profile, velocities);
        bool clear = true;
        for (int i = 0; i < observations.Length; ++i)
        {
            Vector3d v = velocities[i], p = observations[i].Position;
            targets[i] = new(p.X + v.X / 60, p.Y + v.Y / 60, p.Z + v.Z / 60);
            double distance = Math.Sqrt(v.X * v.X + v.Y * v.Y + v.Z * v.Z) / 60;
            if (distance == 0) continue;
            ++state.MovementCasts;
            if (context.CapsuleCast(p, new(0, 0, 0, 1), Radius, 0, v, distance, Members) is not null)
                clear = false;
        }
        for (int i = 0; i < observations.Length; ++i)
            for (int j = i + 1; j < observations.Length; ++j)
            {
                double separation = Math.Sqrt(SquaredDistance(observations[i].Position, observations[j].Position));
                state.MinimumPairDistance = Math.Min(state.MinimumPairDistance, separation);
                state.MaximumPairDistance = Math.Max(state.MaximumPairDistance, separation);
                if (SquaredDistance(targets[i], targets[j]) < 4 * Radius * Radius)
                    clear = false;
            }

        if (clear)
        {
            for (int i = 0; i < Members.Length; ++i)
            {
                var v = velocities[i];
                float yaw = (float)Math.Atan2(-v.X, -v.Z);
                float pitch = (float)Math.Atan2(v.Y, Math.Sqrt(v.X * v.X + v.Z * v.Z));
                var desired = Quaternion.CreateFromYawPitchRoll(yaw, pitch, 0);
                context.MoveKinematic(Members[i], targets[i], TurnToward(poses[i], desired), 1);
            }
        }
        else
            ++state.HeldTicks;

        string motion = !clear ? "Holding for clearance" : Math.Abs(HeadingError(state)) > .001 ? "School turning" : "School swimming";
        context.SetUi(Status, string.Create(CultureInfo.InvariantCulture, $"{motion}\nBoundary turns {state.BoundaryTurns}"));
    }

    private static Quaternion TurnToward(WorldTransform pose, Quaternion desired)
    {
        // World transforms include authored nonuniform primitive scale.
        // Recover an orthonormal rotation before applying a bounded turn.
        var x = Axis(pose, 0);
        var y = Axis(pose, 1);
        var z = Axis(pose, 2);
        var matrix = new Matrix4x4(x.X, x.Y, x.Z, 0, y.X, y.Y, y.Z, 0,
            z.X, z.Y, z.Z, 0, 0, 0, 0, 1);
        var current = Quaternion.Normalize(Quaternion.CreateFromRotationMatrix(matrix));
        float angle = 2 * MathF.Acos(Math.Clamp(MathF.Abs(Quaternion.Dot(current, desired)), 0, 1));
        return angle > .25f ? Quaternion.Slerp(current, desired, .25f / angle) : desired;
    }

    private static Vector3 Axis(WorldTransform pose, int column) =>
        Vector3.Normalize(new((float)pose[column, 0], (float)pose[column, 1], (float)pose[column, 2]));

    private static double HeadingError(SchoolState state) =>
        Math.IEEERemainder(state.TargetHeading * Math.PI / 2 - state.Heading, Math.Tau);

    private static double SquaredDistance(Vector3d a, Vector3d b)
    {
        double x = a.X - b.X, y = a.Y - b.Y, z = a.Z - b.Z;
        return x * x + y * y + z * z;
    }

    public override void Control(ref SchoolState state, ControlContext context)
    {
        switch (context.Action)
        {
            case "save": context.TryRequestSave("underwater-school"); break;
            case "load": context.TryRequestLoad("underwater-school"); break;
            case "resume": context.RequestResume(); break;
            default: throw new InvalidOperationException("Unknown school control.");
        }
    }
}
