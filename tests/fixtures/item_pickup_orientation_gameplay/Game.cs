// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Tests;

public struct PickupOrientationState
{
    public EntityId Item, Holder, Pad, Handle, Rig, Actor;
    public long ReleaseTemplate;
    public int ReloadWitness, LastTransfer, ObservedOrientationMisses, FailedLimit;
    public double Measured, Limit;
}

[GameModule("poima.test.item-pickup-orientation")]
public sealed class PickupOrientationGame : Game<PickupOrientationState>,
    IItemPickupOrientationGame, IItemAttachmentReleaseGame, IInputActionsGame
{
    public override void Initialize(ref PickupOrientationState state) { }

    public override void Tick(ref PickupOrientationState state, GameContext context)
    {
#if PICKUP_RELOAD
        state.ReloadWitness=2;
#else
        state.ReloadWitness=1;
#endif
        state.LastTransfer=(int)(context.GetItemTransferOutcome(state.Item)?.Status ?? 0);
        if(context.GetItemPickupOrientationMiss(state.Item) is { } miss)
        {
            ++state.ObservedOrientationMisses;
            state.FailedLimit=(int)miss.FailedLimit;
            state.Measured=miss.Value ?? throw new InvalidOperationException("Expected a wound handle face.");
            state.Limit=miss.Limit;
        }

        if(context.GetInputAction(state.Actor,"drop").Pressed)
            context.AttemptItemRelease(state.Item,new(0,(ulong)state.ReleaseTemplate),default,default);
        if(context.GetInputAction(state.Actor,"curl").Pressed)
            context.SetAnimation(state.Rig,2,loop:false);
        if(context.GetInputAction(state.Actor,"pickup").Pressed)
        {
            var guard=new ItemAttachmentContact(ItemGripFrame.Identity,ItemGripFrame.Identity,.015,5);
            ItemOrientedSurfaceProbe[] probes=[
                new(new(new(state.Pad,3,new(.3,.6,.1)),state.Handle,.007,new uint[]{2,3}),
                    MinimumNormalOffsetM:-.001,MaximumNormalAlignment:-.95)
            ];
            context.AttemptOrientedItemPickup(state.Item,state.Holder,guard,probes);
        }
    }
}
