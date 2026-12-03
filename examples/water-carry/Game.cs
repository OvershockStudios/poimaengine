// SPDX-License-Identifier: Apache-2.0
using Poima;
using System.Globalization;

namespace Poima.Examples;

public struct WaterCarryState
{
    public int Feedback, SuccessfulTransfers;
}

[GameModule("poima.example.water-carry")]
public sealed class WaterCarryGame : Game<WaterCarryState>, IReservoirExchangeGame, IItemAttachmentGame
{
    private enum Feedback { Ready, PickedUp, Aim, NeedVessel, Filled, Poured, Capped, VesselFull, VesselEmpty,
        SourceEmpty, ReceiverFull }

    private static readonly EntityId Player = new(0, 100), Camera = new(0, 101), Socket = new(0, 102);
    private static readonly EntityId Vessel = new(0, 200), Source = new(0, 201), Receiver = new(0, 202), Rack = new(0, 203);
    private static readonly UiId Status = new(0, 501);
    public override void Initialize(ref WaterCarryState state) => state = default;

    public override void Tick(ref WaterCarryState state, GameContext context)
    {
        if (context.Pressed(Player, GameAction.Use))
        {
            state.Feedback = (int)Use(context, out bool transferred);
            if (transferred) state.SuccessfulTransfers = checked(state.SuccessfulTransfers + 1);
        }

        double supply = context.GetReservoirContents("cistern"u8).VolumeM3;
        double vessel = context.GetReservoirContents("vessel"u8).VolumeM3;
        var receiving = context.GetReservoirContents("trough"u8);
        string advice = (Feedback)state.Feedback switch
        {
            Feedback.PickedUp => "Vessel ready. Aim at the cistern and press E.",
            Feedback.Aim => "Aim at a station within reach.",
            Feedback.NeedVessel => "Pick up the vessel at the rack first.",
            Feedback.Filled => "Cross the dry yard to the trough.",
            Feedback.Poured => "Delivered. Refill at the cistern.",
            Feedback.Capped => "Trough full. The remainder stayed in your vessel.",
            Feedback.VesselFull => "The vessel is already full.",
            Feedback.VesselEmpty => "The vessel is empty.",
            Feedback.SourceEmpty => "The cistern is empty.",
            Feedback.ReceiverFull => "The trough is already full.",
            _ => "Aim at the vessel rack and press E."
        };
        context.SetUi(Status, string.Create(CultureInfo.InvariantCulture,
            $"Cistern {supply * 1000:0.0} L   Vessel {vessel * 1000:0.0} L\nTrough {receiving.VolumeM3 * 1000:0.0} / {receiving.CapacityM3 * 1000:0.0} L\n{advice}"));
    }

    private static Feedback Use(GameContext context, out bool transferred)
    {
        transferred = false;
        var eye = context.Get(Camera).Transform;
        var hit = context.Raycast(eye.Position, eye.Forward, 2.8, [Player]);
        bool held = context.GetItemAttachment(Vessel)?.Anchor == Socket;
        if (hit is { Entity: var target } && target == Rack && !held)
        {
            context.SnapItem(Vessel, Socket, new(default, Quaterniond.Identity, new(1, 1, 1)));
            return Feedback.PickedUp;
        }
        if (hit is not { Entity: var station } || (station != Source && station != Receiver))
            return Feedback.Aim;
        if (!held) return Feedback.NeedVessel;

        if (station == Source)
        {
            var vessel = context.GetReservoirContents("vessel"u8);
            if (vessel.VolumeM3 >= vessel.CapacityM3) return Feedback.VesselFull;
            transferred = context.ExchangeReservoirWater("cistern"u8, "vessel"u8, vessel.CapacityM3) > 0;
            return transferred ? Feedback.Filled : Feedback.SourceEmpty;
        }

        var tracked = context.GetReservoirContents("vessel"u8);
        if (tracked.VolumeM3 <= 0) return Feedback.VesselEmpty;
        double moved = context.ExchangeReservoirWater("vessel"u8, "trough"u8, tracked.VolumeM3);
        transferred = moved > 0;
        if (!transferred) return Feedback.ReceiverFull;
        return moved < tracked.VolumeM3 ? Feedback.Capped : Feedback.Poured;
    }

    public override void Control(ref WaterCarryState state, ControlContext context)
    {
        switch (context.Action)
        {
            case "resume": context.RequestResume(); break;
            case "save": context.TryRequestSave("water-carry"); break;
            case "load": context.TryRequestLoad("water-carry"); break;
            default: throw new InvalidOperationException("Unknown Water Carry control.");
        }
    }
}
