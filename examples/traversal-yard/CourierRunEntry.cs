// SPDX-License-Identifier: Apache-2.0
using Poima;

namespace Poima.Examples;

[GameplayComponent("bbbbbbbbbbbbbbbbbbbbbbbbbbbbbb77")]
public partial struct LocomotionRunEntry
{
    [GameplayField("00000000000000000000000000000001")] public EntityId Support;
    [GameplayField("00000000000000000000000000000002")] public int Clip;
    [GameplayField("00000000000000000000000000000003",Unit="s")] public double Time;
    [GameplayField("00000000000000000000000000000004",Unit="m")] public double Radius;
}

public sealed partial class TraversalYardGame
{
    static partial void ApplyRunEntry(in TraversalState state,GameContext context,int clip,ref double time)
    {
        if(state.Destination!=1 || state.Arrivals!=0)return;
        Span<EntityId> entries=stackalloc EntityId[2];
        if(context.Query<LocomotionRunEntry>(entries)!=1)return;
        var profile=context.Get<LocomotionRunEntry>(entries[0]);
        if(profile.Clip!=clip || !context.IsAlive(profile.Support))return;
        var actor=context.Get(state.Actor).Transform;
        var entry=context.Get(entries[0]).Transform;
        var position=actor.Position;
        var start=entry.Position;
        var direction=actor.Forward;
        var forward=entry.Forward;
        double alignment=direction.X*forward.X+direction.Y*forward.Y+direction.Z*forward.Z;
        if(Distance(position.X-start.X,position.Z-start.Z)>profile.Radius || alignment<.95)return;
        var support=context.Get(profile.Support).Transform.Position;
        var hit=context.Raycast(new(support.X,support.Y+.3,support.Z),new(0,-1,0),.5);
        if(hit is { } witnessed && witnessed.Entity==profile.Support)time=profile.Time;
    }
}
