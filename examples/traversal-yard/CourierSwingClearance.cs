// SPDX-License-Identifier: Apache-2.0
using System.Numerics;
using Poima;

namespace Poima.Examples;

[GameplayComponent("bbbbbbbbbbbbbbbbbbbbbbbbbbbbbb78")]
public partial struct CourierSwingProfile
{
    [GameplayField("00000000000000000000000000000001")] public EntityId Guide;
    [GameplayField("00000000000000000000000000000002")] public EntityId Root;
    [GameplayField("00000000000000000000000000000003")] public EntityId Knee;
    [GameplayField("00000000000000000000000000000004")] public EntityId Ankle;
    [GameplayField("00000000000000000000000000000005")] public EntityId Support;
    [GameplayField("00000000000000000000000000000006")] public int Slot;
    [GameplayField("00000000000000000000000000000007")] public double HeelX;
    [GameplayField("00000000000000000000000000000008")] public double HeelY;
    [GameplayField("00000000000000000000000000000009")] public double HeelZ;
    [GameplayField("0000000000000000000000000000000a")] public double ToeX;
    [GameplayField("0000000000000000000000000000000b")] public double ToeY;
    [GameplayField("0000000000000000000000000000000c")] public double ToeZ;
    [GameplayField("0000000000000000000000000000000d")] public double LiftLimit;
}

public sealed partial class TraversalYardGame : ITwoBoneIkOrientationGame
{
    static Vector3d ToWorld(WorldTransform frame,double x,double y,double z)
    {
        var p=frame.Position;
        return new(p.X+frame[0,0]*x+frame[1,0]*y+frame[2,0]*z,
                   p.Y+frame[0,1]*x+frame[1,1]*y+frame[2,1]*z,
                   p.Z+frame[0,2]*x+frame[1,2]*y+frame[2,2]*z);
    }

    static Vector3d ToRig(WorldTransform frame,Vector3d p)
    {
        double x=p.X-frame.Position.X,y=p.Y-frame.Position.Y,z=p.Z-frame.Position.Z;
        return new(frame[0,0]*x+frame[0,1]*y+frame[0,2]*z,
                   frame[1,0]*x+frame[1,1]*y+frame[1,2]*z,
                   frame[2,0]*x+frame[2,1]*y+frame[2,2]*z);
    }

    static Quaternion Basis(WorldTransform m) => Quaternion.Normalize(Quaternion.CreateFromRotationMatrix(new(
        (float)m[0,0],(float)m[0,1],(float)m[0,2],0,
        (float)m[1,0],(float)m[1,1],(float)m[1,2],0,
        (float)m[2,0],(float)m[2,1],(float)m[2,2],0,
        0,0,0,1)));

    static double Distance3(Vector3d a,Vector3d b)
    {
        double x=a.X-b.X,y=a.Y-b.Y,z=a.Z-b.Z;
        return Math.Sqrt(x*x+y*y+z*z);
    }

    static partial void ApplySwingClearance(ref TraversalState state,GameContext context,
        in LocomotionVisualConfig config,in AnimationState current,bool runSettled,double travelX,double travelZ)
    {
        if(!context.TryGet<CourierSwingProfile>(state.Actor,out var profile))return;
        Check(profile.Slot is >=1 and <=8 && profile.LiftLimit is >0 and <=.065,
            "CourierSwingProfile needs a bounded lift and a configured native IK slot.");
        uint slot=(uint)profile.Slot;
        if(!runSettled || current.Duration<=0)
        {
            if(state.SwingLift>0)context.SetTwoBoneIk(config.Visual,slot,default,new(0,1,1),false,IkSpace.Rig,0);
            state.SwingLift=0;
            state.SwingSampleTick=0;
            return;
        }

        var guide=(context.GetAnimationExtended(profile.Guide)
            ?? throw new InvalidOperationException("CourierSwingProfile needs an authored guide rig.")).State;
        double dt=context.DeltaTime;
        double expected=(current.Time+state.AnimationRate*dt)%current.Duration;
        // A committed animation command advances by one fixed tick after this callback.
        // Schedule the hidden guide one tick ahead of the upcoming visible clock.
        context.SetAnimation(profile.Guide,config.RunClip,time:expected,speed:state.AnimationRate,loop:true,playing:true);
        long tick=checked((long)context.Tick);
        var rig=context.Get(profile.Guide).Transform;
        var ankle=context.Get(profile.Ankle).Transform;
        var toe=ToWorld(ankle,profile.ToeX,profile.ToeY,profile.ToeZ);
        var heel=ToWorld(ankle,profile.HeelX,profile.HeelY,profile.HeelZ);
        double desired=0;
        double error=Math.Abs(guide.Time-expected);
        bool clockValid=guide.Clip==config.RunClip && Math.Min(error,current.Duration-error)<.023;
        if(clockValid && state.SwingSampleTick+1==tick && heel.Y-toe.Y>.16)
        {
            Span<EntityId> ignore=stackalloc EntityId[1]{state.Actor};
            for(int sample=0;sample<3;++sample)
            {
                double x=toe.X+travelX+sample*(toe.X-state.SwingToeX);
                double y=toe.Y+sample*(toe.Y-state.SwingToeY);
                double z=toe.Z+travelZ+sample*(toe.Z-state.SwingToeZ);
                var result=context.Raycast(new(x,y+.3,z),new(0,-1,0),.65,ignore);
                if(result is { Entity: var found,Normal: { Y: > .9 } } hit &&
                    found==profile.Support && heel.Y-hit.Position.Y>.09)
                    desired=Math.Max(desired,hit.Position.Y+.034-y);
            }
        }
        state.SwingToeX=toe.X;state.SwingToeY=toe.Y;state.SwingToeZ=toe.Z;
        state.SwingSampleTick=clockValid ? tick : 0;

        double previous=state.SwingLift;
        double lift=clockValid ? Math.Clamp(desired,Math.Max(0,previous-.008),previous+.014) : 0;
        lift=Math.Clamp(lift,0,profile.LiftLimit);
        var foot=ToRig(rig,ankle.Position);
        var knee=ToRig(rig,context.Get(profile.Knee).Transform.Position);
        var root=ToRig(rig,context.Get(profile.Root).Transform.Position);
        var goal=new Vector3d(foot.X,foot.Y+lift,foot.Z);
        double upper=Distance3(root,knee),lower=Distance3(knee,foot),reach=Distance3(root,goal);
        if(reach>=upper+lower-.002 || reach<=Math.Abs(upper-lower)+.002 || heel.Y-toe.Y<=.10)lift=0;
        state.SwingLift=lift;
        if(lift>0)
        {
            var q=Quaternion.Normalize(Quaternion.Conjugate(Basis(rig))*Basis(ankle));
            context.SetTwoBoneIkOrientation(new(config.Visual,slot,goal,knee,true,IkSpace.Rig,1,
                new(new(q.X,q.Y,q.Z,q.W),1)));
        }
        else if(previous>0)
            context.SetTwoBoneIk(config.Visual,slot,default,new(0,1,1),false,IkSpace.Rig,0);
    }
}
