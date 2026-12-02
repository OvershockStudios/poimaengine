// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Camera;

namespace Poima.Tests.CinematicCamera;

public struct ShotState
{
    public EntityId Camera;
    public long SeekTick;
    public long SampledTick;
}

[GameModule("poima.tests.cinematic_camera")]
public sealed class TidebreakCamera : Game<ShotState>, ICameraPoseGame
{
    // Rigid local offsets from Tidebreak's Morning rock wash camera.
    private static readonly CinematicCameraPath Path = new([
        new(0, CameraPoseOffset.Identity),
        new(126, new(new(0.26080587960291352, 0.10328568032469644, -0.34531709248928272),
            new(-0.0034858184945441057, 0.038552417900042789, 0.0039160979935958483, -0.99924282550338483))),
        new(268, new(new(0.58718545586439297, 0.2325401918778035, -0.77745630075442873),
            new(0.0078240144246722928, -0.086747172153434554, -0.0084292121386495104, 0.99616397310100813)))
    ]);

    public override void Initialize(ref ShotState state) => state.SeekTick = -1;

    public override void Tick(ref ShotState state, GameContext context)
    {
        ulong tick = state.SeekTick < 0 ? context.Tick : (ulong)state.SeekTick;
        Path.Apply(context, state.Camera, tick);
        state.SampledTick = (long)Math.Min(tick, Path.DurationTicks);
    }
}
