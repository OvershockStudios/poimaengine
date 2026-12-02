// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Animation;

namespace Poima.HandGrip;

/// <summary>Configuration and durable motion state for the example module.</summary>
public struct StaticGripState
{
    public EntityId Rig;
    public int Slot, Clip, TransitionTicks;
    public int Closed;
    public int PlanTicks, PlanElapsed;
    public double SourceWeight, SourceVelocity, TargetWeight;
}

[GameModule("poima.example.static-grip")]
public sealed class StaticGripGame : Game<StaticGripState>, IMaskedAnimationGame
{
    public override void Initialize(ref StaticGripState state)
    {
        state.Slot = 1;
        state.TransitionTicks = 12;
    }

    public override void Tick(ref StaticGripState state, GameContext context)
    {
        if (state.Rig == default || state.Slot is < 1 or > 4 || state.Clip < 0 ||
            state.TransitionTicks is < 1 or > 3600 || state.Closed is < 0 or > 1)
            throw new InvalidOperationException("Configure a rig, static grip slot, clip and transition duration.");

        var layer = context.GetAnimationLayer(state.Rig, (uint)state.Slot);
        if (layer is not { } committed || committed.Mode != AnimationLayerMode.Override || committed.MaskNodes == 0 ||
            committed.WeightTransition.HasValue || committed.Playback.State.Transition.HasValue ||
            committed.Playback.State.Clip != state.Clip || committed.Playback.State.Duration != 0 ||
            committed.Playback.State.Time != 0 || committed.Playback.State.Speed != 1 ||
            committed.Playback.State.Playing || committed.Playback.State.Loop)
            throw new InvalidOperationException("The grip controller requires a dedicated paused, zero-duration override clip.");

        double target = state.Closed;
        var current = new GripWeightSample(committed.Weight, 0);
        var motion = new GripWeightMotion(current, target, state.TransitionTicks);
        if (state.PlanTicks != 0)
        {
            motion = new(new(state.SourceWeight, state.SourceVelocity), state.TargetWeight, state.PlanTicks);
            current = motion.Sample(state.PlanElapsed);
            if (current.Weight != committed.Weight)
                throw new InvalidOperationException("The committed grip weight differs from this controller's last sample.");
        }

        if (state.PlanTicks == 0 || target != motion.Target || state.TransitionTicks != motion.DurationTicks)
        {
            motion = new(current, target, state.TransitionTicks);
            state.SourceWeight = current.Weight;
            state.SourceVelocity = current.Velocity;
            state.TargetWeight = target;
            state.PlanTicks = motion.DurationTicks;
            state.PlanElapsed = current.Weight == target && current.Velocity == 0 ? motion.DurationTicks : 0;
        }

        if (state.PlanElapsed < state.PlanTicks)
            ++state.PlanElapsed;
        var next = motion.Sample(state.PlanElapsed);
        if (next.Weight != committed.Weight)
            context.SetAnimationLayer(state.Rig, (uint)state.Slot, state.Clip, next.Weight,
                time: 0, loop: false, playing: false);
    }
}
