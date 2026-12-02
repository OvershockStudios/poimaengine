// SPDX-License-Identifier: Apache-2.0
using System;
using System.Runtime.InteropServices;

namespace Poima;

/// <summary>Opt in to signed surface contact limits for released-item pickup.</summary>
public interface IItemPickupOrientationGame : IItemAttachmentPickupGame { }

/// <summary>A surface sample with optional inclusive bounds on signed displacement and facing.
/// Positive offset points out along the target face's wound normal.
/// Opposing wound triangle normals have an alignment near minus one.</summary>
public readonly record struct ItemOrientedSurfaceProbe(ItemSurfaceProbe Sample,
    double? MinimumNormalOffsetM = null, double? MaximumNormalAlignment = null);

public enum ItemPickupOrientationLimit : uint { MinimumNormalOffset=1, MaximumNormalAlignment=2 }

/// <summary>A contact refusal at the committed tick. A null value means the required normal was unavailable.</summary>
public readonly record struct ItemPickupOrientationMiss(EntityId Item, EntityId AttemptedAnchor, ulong SampledTick,
    ItemPickupOrientationLimit FailedLimit, double? Value, double Limit);

[StructLayout(LayoutKind.Sequential)] internal struct NativeItemProbeOrientationV1
{
    public uint Flags, Reserved;
    public double MinimumNormalOffsetM, MaximumNormalAlignment;
}

[StructLayout(LayoutKind.Sequential)] internal unsafe struct NativeItemOrientedPickupV12
{
    public NativeItemAttachmentSurfaceCommandV3 Sampled;
    public NativeItemProbeOrientationV1* Orientation;
}

[StructLayout(LayoutKind.Sequential)] internal struct NativeItemOrientationMissV6
{
    public uint Version, Bytes, Kind, ValuePresent;
    public EntityId Item, Anchor;
    public ulong SampledTick;
    public double Value, Limit;
}

public readonly unsafe ref partial struct GameContext
{
    /// <summary>Attempt a released-item pickup using 1..8 surface probes and at least one
    /// orientation limit. A refused probe leaves the release body and holder in place.</summary>
    public void AttemptOrientedItemPickup(EntityId item, EntityId anchor, ItemAttachmentContact contact,
        ReadOnlySpan<ItemOrientedSurfaceProbe> probes)
    {
        RequireFeature(GameplayRequiredFeatures.ItemPickupOrientation,nameof(IItemPickupOrientationGame));
        if(probes.IsEmpty)throw new ArgumentException("Supply 1..8 oriented item surface probes.",nameof(probes));
        StageSampledTransfer(item,anchor,contact,default,12,oriented:probes);
    }

    /// <summary>Read orientation details supplementing GetItemTransferOutcome.
    /// Returns null for success, a distance or frame miss, or no attempt at this tick.</summary>
    public ItemPickupOrientationMiss? GetItemPickupOrientationMiss(EntityId item)
    {
        RequireFeature(GameplayRequiredFeatures.ItemPickupOrientation,nameof(IItemPickupOrientationGame));
        if(item==default)throw new ArgumentException("Item identity is absent.",nameof(item));
        var api=ItemAttachmentServiceAbi.Validate(services);
        NativeItemOrientationMissV6 result=new(){Version=6,Bytes=72};
        NativeError error=default;
        Check(api->Get(services->Context,&item,(NativeItemAttachmentStateV1*)&result,&error),&error);
        if(result.Version!=6 || result.Bytes!=72 || result.Item!=item || result.SampledTick!=Tick ||
            result.Kind>2 || result.ValuePresent>1 || result.Anchor==item ||
            (result.Kind==0)!=(result.Anchor==default) ||
            (result.ValuePresent==0 && result.Value!=0) ||
            (result.Kind==0 && (result.ValuePresent!=0 || result.Limit!=0)) ||
            !double.IsFinite(result.Value) || !double.IsFinite(result.Limit))
            throw new InvalidOperationException("Invalid committed item pickup orientation miss.");
        if(result.Kind==0)return null;
        return new(item,result.Anchor,result.SampledTick,(ItemPickupOrientationLimit)result.Kind,
            result.ValuePresent!=0 ? result.Value : null,result.Limit);
    }
}
