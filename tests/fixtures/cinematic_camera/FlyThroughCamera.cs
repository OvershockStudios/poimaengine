// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Camera;

namespace Poima.Tests.CinematicCamera;

public struct FlyThroughState
{
    public EntityId Camera;
    public long SeekTick;
    public int Mode;
}

[GameModule("poima.tests.camera_fly_through")]
public sealed class FlyThroughCamera : Game<FlyThroughState>, ICameraPoseGame
{
    private static readonly CameraPathKeyframe[] Keys =
    [
        new(0, new(new(-8, 0, -8), Turn(-15, 0))),
        new(34, new(new(-2, 1, -6), Turn(-4, -8))),
        new(91, new(new(4, 3, -1), Turn(30, -12))),
        new(127, new(new(10, 4, 3), Turn(67, -16))),
        new(181, new(new(10, 4, 3), Turn(67, -16))),
        new(229, new(new(6, -2, 8), Turn(50, -8))),
        new(263, new(new(-4, -4, 10), Turn(25, -4))),
        new(303, new(new(-10, -5, 5), Turn(70, 12)))
    ];
    private static readonly CinematicCameraPath Default = new(Keys);
    private static readonly CinematicCameraPath Fly = new(Keys, CameraPathMotion.FlyThrough);
    private static readonly CinematicCameraPath Flipped = new(Keys.Select((key, i) =>
        i % 2 == 0 ? key : key with { Pose = key.Pose with { Rotation = Negate(key.Pose.Rotation) } }).ToArray(),
        CameraPathMotion.FlyThrough);
    private static readonly CinematicCameraPath HalfTurn = new([
        new(0, CameraPoseOffset.Identity), new(12, new(default, new(0, 1, 0, 0))),
    ], CameraPathMotion.FlyThrough);
    private static readonly CinematicCameraPath HalfTurnFlipped = new([
        new(0, CameraPoseOffset.Identity), new(12, new(default, new(0, -1, 0, 0))),
    ], CameraPathMotion.FlyThrough);

    public override void Initialize(ref FlyThroughState state) => state.SeekTick = -1;

    public override void Tick(ref FlyThroughState state, GameContext context)
    {
        var path = state.Mode switch { 0 => Default, 1 => Fly, 2 => Flipped, 3 => HalfTurn,
            4 => HalfTurnFlipped, _ => throw new InvalidOperationException("Invalid fixture mode.") };
        path.Apply(context, state.Camera, state.SeekTick < 0 ? context.Tick : (ulong)state.SeekTick);
    }

    private static Quaterniond Negate(Quaterniond q) => new(-q.X, -q.Y, -q.Z, -q.W);

    private static Quaterniond Turn(double yaw, double pitch)
    {
        yaw *= Math.PI / 360;
        pitch *= Math.PI / 360;
        return new(Math.Cos(yaw)*Math.Sin(pitch), Math.Sin(yaw)*Math.Cos(pitch),
            -Math.Sin(yaw)*Math.Sin(pitch), Math.Cos(yaw)*Math.Cos(pitch));
    }
}
