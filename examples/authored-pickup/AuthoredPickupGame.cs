// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Examples;

public struct AuthoredPickupState
{
    public EntityId Player, Rig, Socket, Rest, Item, HandDrawable;
    public int ActionClip, OpeningClip, FingerLayer, ContactTick, LiftTick;
    public double OpeningSeconds, PositionLimitM, RotationLimitDegrees, PadLimitM;
    public int Phase, Cursor, Picks, Places, Cancels, Misses;
    public long PendingTick;
}

[GameModule("poima.example.authored-pickup")]
public sealed class AuthoredPickupGame : Game<AuthoredPickupState>,
    IItemAttachmentRecoveryGame, IMaskedAnimationGame, IInputActionsGame
{
    internal const int Ready = 0, Reach = 1, PickPending = 2, Lift = 3, Held = 4,
        Lower = 5, PlacePending = 6, Retract = 7;

    private const string Slot = "station";

    public override void Initialize(ref AuthoredPickupState state) { }

    private static void ValidateSettings(in AuthoredPickupState state)
    {
        if (state.Rig == default || state.Socket == default || state.Rest == default ||
            state.Item == default || state.HandDrawable == default)
            throw new ArgumentException("Pickup requires Rig, Socket, Rest, Item and HandDrawable.");
        if (state.ContactTick < 1 || state.LiftTick <= state.ContactTick || state.LiftTick > 600)
            throw new ArgumentException("Pickup requires 1 <= ContactTick < LiftTick <= 600.");
        if (state.ActionClip < 0 || state.OpeningClip < 0 || state.FingerLayer is < 1 or > 4 ||
            !double.IsFinite(state.OpeningSeconds) || state.OpeningSeconds <= 0)
            throw new ArgumentException("Pickup requires authored clips and a valid finger layer and duration.");
        if (!double.IsFinite(state.PositionLimitM) || state.PositionLimitM < 0 ||
            !double.IsFinite(state.RotationLimitDegrees) || state.RotationLimitDegrees is < 0 or > 180 ||
            !double.IsFinite(state.PadLimitM) || state.PadLimitM < 0)
            throw new ArgumentException("Pickup requires finite nonnegative contact limits.");
    }

    public override void Tick(ref AuthoredPickupState state, GameContext context)
    {
        // The host installs manifest values after zero-state initialization.
        if (state.Player == default)
        {
            if (state.Rig != default || state.Socket != default || state.Rest != default ||
                state.Item != default || state.HandDrawable != default ||
                state.ContactTick != 0 || state.LiftTick != 0 || state.Phase != Ready)
                throw new ArgumentException("Pick a Player entity before using the configured pickup station.");
            return;
        }

        ResolveTransfer(ref state, context);
        if (context.GetInputAction(state.Player, "load_station").Pressed)
        {
            context.TryRequestLoad(Slot);
            return;
        }

        bool cancel = context.GetInputAction(state.Player, "cancel_pickup").Pressed;
        bool use = context.Pressed(state.Player, GameAction.Use);
        if (cancel && state.Phase is Reach or Lower)
        {
            ++state.Cancels;
            state.Phase = state.Phase == Reach ? Retract : Lift;
        }
        else if (use && !cancel)
        {
            if (state.Phase == Ready)
            {
                ValidateSettings(state);
                state.Phase = Reach;
            }
            else if (state.Phase == Held) state.Phase = Lower;
        }

        switch (state.Phase)
        {
            case Reach:
                Pose(ref state, context, state.Cursor + 1);
                if (state.Cursor == state.ContactTick) Attempt(ref state, context, picking: true);
                break;
            case Lift:
                Pose(ref state, context, state.Cursor + 1);
                if (state.Cursor == state.LiftTick) state.Phase = Held;
                break;
            case Lower:
                Pose(ref state, context, state.Cursor - 1);
                if (state.Cursor == state.ContactTick) Attempt(ref state, context, picking: false);
                break;
            case Retract:
                Pose(ref state, context, state.Cursor - 1);
                if (state.Cursor == 0) state.Phase = Ready;
                break;
        }
        if (context.GetInputAction(state.Player, "save_station").Pressed)
            context.TryRequestSave(Slot);
    }

    private static void Pose(ref AuthoredPickupState state, GameContext context, int cursor)
    {
        state.Cursor = cursor;
        double open = 1 - Math.Min(1, (double)cursor / state.ContactTick);
        context.SetAnimation(state.Rig, state.ActionClip, time: cursor / 60.0,
            loop: false, playing: false);
        context.SetAnimationLayer(state.Rig, (uint)state.FingerLayer, state.OpeningClip, weight: 1,
            time: open * state.OpeningSeconds, loop: false, playing: false);
    }

    private static void Attempt(ref AuthoredPickupState state, GameContext context, bool picking)
    {
        var contact = new ItemAttachmentContact(ItemGripFrame.Identity, ItemGripFrame.Identity,
            state.PositionLimitM, state.RotationLimitDegrees);
        // The original fixture pairs finger triangle i with handle triangles 2i and 2i+1.
        ItemSurfaceProbe[] pads = new ItemSurfaceProbe[8];
        for (uint i = 0; i < 4; ++i)
        {
            uint[] target = [2 * i, 2 * i + 1];
            pads[2 * i] = new(new(state.HandDrawable, i, new(.68, .16, .16)),
                state.Item, state.PadLimitM, target);
            pads[2 * i + 1] = new(new(state.HandDrawable, i, new(.16, .20, .64)),
                state.Item, state.PadLimitM, target);
        }
        context.AttemptItemTransfer(state.Item, picking ? state.Socket : state.Rest, contact, pads);
        state.Phase = picking ? PickPending : PlacePending;
        state.PendingTick = checked((long)context.Tick + 1);
    }

    private static void ResolveTransfer(ref AuthoredPickupState state, GameContext context)
    {
        if (state.Phase is not (PickPending or PlacePending))
            return;
        if (context.GetItemTransferOutcome(state.Item) is not { } outcome ||
            outcome.SampledTick != (ulong)state.PendingTick)
            throw new InvalidOperationException("The committed pickup outcome is missing.");

        bool picking = state.Phase == PickPending;
        state.PendingTick = 0;
        if (outcome.Status == ItemTransferStatus.Transferred)
        {
            if (picking) ++state.Picks;
            else ++state.Places;
            state.Phase = picking ? Lift : Retract;
        }
        else
        {
            ++state.Misses;
            state.Phase = picking ? Retract : Lift;
        }
    }
}
