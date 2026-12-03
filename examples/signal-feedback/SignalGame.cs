// SPDX-License-Identifier: Apache-2.0
using System.Runtime.InteropServices;
using Poima;
using Poima.Interaction;

namespace Poima.Examples.SignalFeedback;

[StructLayout(LayoutKind.Sequential)]
public struct SignalState
{
    public EntityId Actor;
    public EntityId Camera;
    public EntityId Signal;
    public EntityId Embers;
    public EntityId Sparks;
    public EntityId Chime;
    public int Completed;
}

[GameModule("poima.example.signal-feedback")]
public sealed class SignalGame : Game<SignalState>, IParticleBurstGame
{
    private static readonly UiId Objective = new(0, 950);

    public override void Initialize(ref SignalState state) => state = default;

    public override void Tick(ref SignalState state, GameContext context)
    {
        if (state.Completed != 0 || !context.Pressed(state.Actor, GameAction.Use))
            return;

        Span<EntityId> signals = stackalloc EntityId[1] { state.Signal };
        if (!FocusedUse.Probe(context, state.Actor, state.Camera, signals, reach: 2.0).IsTarget)
            return;

        context.BurstParticles(state.Embers, 12);
        context.BurstParticles(state.Sparks, 6);
        if (state.Chime != default)
            context.PlaySound(state.Chime);

        context.SetUi(Objective, text: "Signal sent.");
        state.Completed = 1;
    }
}
