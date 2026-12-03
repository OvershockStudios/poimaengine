#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fit a bounded vertical swing pulse to a captured imported courier take."""

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "locomotion-yard"))
from character_library_intake import LibraryOracle
from plan_sole_stride import rotation_distance
from fit_sole_contact import add, conjugate, normalized, product, rotate, solve_chain, subtract
from functools import lru_cache
from imported_character_contract import multiply, point, transform_matrix
from traversal_yard_swept_sole import blend, crossing, settled, sole_vertices

CHAINS={54:(1,25,24,23),55:(2,29,28,27)}
MAX_LIFT=.065
CLEARANCE=.003
HEEL_FLOOR=.09
RAMP_HEEL_FLOOR=.08
RAMP_TICKS=2
MAX_JOINT_STEP=.50
MAX_JOINT_STEP_RISE=.15
SUBDIVISIONS=8


def quat(matrix):
    u,v,w=[normalized(matrix[i:i+3]) for i in (0,4,8)]
    trace=u[0]+v[1]+w[2]
    signs=(v[2]-w[1],w[0]-u[2],u[1]-v[0])
    xyz=[.5*math.copysign(math.sqrt(max(0.,1+2*axis[i]-trace)),signs[i])
         for i,axis in enumerate((u,v,w))]
    return normalized((*xyz,.5*math.sqrt(max(0.,1+trace))))


def smooth(t):
    t=max(0,min(1,t))
    return t*t*(3-2*t)


class Study:
    def __init__(self, trace, oracle):
        self.oracle=oracle
        world=json.loads((trace/"world.json").read_text())
        rows=json.loads((trace/"observations.json").read_text())
        self.attachment=transform_matrix(**world["entities"][f"{400:032x}"]["components"]["Transform"])
        tread=world["entities"][f"{260:032x}"]["components"]["Transform"]
        assert tread["rotation"]==[0,0,0,1]
        self.depth,self.height,self.width=tread["scale"]
        x,y,z=tread["position"]
        self.origin=(x,y+self.height/2,z)
        self.markers=list(sole_vertices(oracle))
        self.frames={}
        self.raw={}
        self.heel={}
        self.family={}
        for node,(_,root,knee,ankle) in CHAINS.items():
            for index,joint in enumerate(oracle.skin["joints"]):
                while joint in oracle.parents and joint not in (root,knee,ankle):
                    joint=oracle.parents[joint]
                if joint in (root,knee,ankle):
                    self.family[index]=(node,joint)
        self.intervals=settled(rows,48)
        if not self.intervals or not all(math.dist(a['actor'][:12],b['actor'][:12])<1e-5
                                         for a,b in self.intervals):
            raise ValueError("Capture consecutive settled run frames with a fixed actor heading.")
        for first,second in self.intervals:
            for sample in range(SUBDIVISIONS+1):
                t=first["tick"]+sample/SUBDIVISIONS
                if t in self.frames:
                    continue
                u=sample/SUBDIVISIONS
                duration=oracle.clips[48]["duration"]
                before=first["playback"]["time"]
                after=second["playback"]["time"]
                _,_,bones=oracle.pose(48,(before+((after-before)%duration)*u)%duration)
                actor=multiply(blend(first["actor"],second["actor"],u),self.attachment)
                palette=[multiply(bones[joint],bind) for joint,bind in zip(oracle.skin["joints"],oracle.binds)]
                self.frames[t]=(bones, actor)
                feet={}
                for key,region,position,terms in self.markers:
                    feet[key]=[(self.family.get(joint),point(palette[joint],position),weight)
                               for joint,weight in terms]
                self.raw[t]=feet
                self.heel[t]={node:min(self.foot(t,key,0)[1] for key,region,*_ in self.markers
                                        if key[0]==node and region=="heel") for node in CHAINS}

    @lru_cache(maxsize=8192)
    def lift_pose(self,t,node,lift):
        bones,_=self.frames[t]
        _,root,knee,end=CHAINS[node]
        nodes=(root,knee,end)
        points={index:tuple(bones[index][12:15]) for index in nodes}
        axes={index:quat(bones[index]) for index in nodes}
        goal=add(points[end],(0.,lift,0.))
        chain,failure=solve_chain([(points[index],axes[index]) for index in nodes],goal,points[knee])
        if failure:
            return None
        middle,upper,lower=chain
        centers=(points[root],middle,goal)
        rotations=(upper,lower,axes[end])
        return {index:(points[index],center,product(axis,conjugate(axes[index])))
                for index,center,axis in zip(nodes,centers,rotations)}

    def foot(self,t,key,lift):
        _,actor=self.frames[t]
        values=[]
        transforms=self.lift_pose(t,key[0],lift) if lift else {}
        if transforms is None:
            raise ValueError("outside reach")
        for binding,v,w in self.raw[t][key]:
            if binding and binding[0]==key[0] and binding[1] in transforms:
                original,center,basis=transforms[binding[1]]
                v=add(center,rotate(basis,subtract(v,original)))
            values.append(tuple(axis*w for axis in v))
        result=point(actor,[sum(v[i] for v in values) for i in range(3)])
        return [a-b for a,b in zip(result,self.origin)]

    def minima(self,node,tick,values):
        prior=None
        worst=(math.inf,None,None)
        for sample in range(SUBDIVISIONS+1):
            t=tick+sample/SUBDIVISIONS
            lift=blend([values.get(tick,0)],[values.get(tick+1,0)],sample/SUBDIVISIONS)[0]
            try:
                hit={key:self.foot(t,key,lift) for key, *_ in self.markers if key[0]==node}
            except ValueError:
                return (-math.inf,None,t)
            if prior is not None:
                for key,loc in hit.items():
                    seen=crossing(prior[key],loc,self.depth/2,self.width/2)
                    if seen is not None:
                        candidate=(min(blend(prior[key],loc,portion)[1] for portion in seen),key,t)
                        if candidate[0]<worst[0]:
                            worst=candidate
            prior=hit
        return worst

    def candidate(self,node):
        ticks=[first["tick"] for first,_ in self.intervals]
        raw={tick:self.minima(node,tick,{}) for tick in ticks}
        threatened=[tick for tick in ticks if raw[tick][0]<CLEARANCE and min(self.heel[tick][node], self.heel[tick+1][node])>=HEEL_FLOOR]
        clusters=[]
        for tick in threatened:
            if clusters and tick-clusters[-1][-1]<=2*RAMP_TICKS+1:
                clusters[-1].append(tick)
            else:
                clusters.append([tick])
        curves={}
        notes=[]
        for group in clusters:
            begin,end=group[0],group[-1]+1
            active=range(begin-RAMP_TICKS+1,end+RAMP_TICKS)
            window=range(begin-RAMP_TICKS,end+RAMP_TICKS)
            if any(t not in raw for t in window) or any(
                    self.heel[t][node]<RAMP_HEEL_FLOOR for t in self.heel
                    if window.start<t<window.stop):
                notes.append((group,"heel_required_support"))
                continue
            def curve(maximum):
                result={}
                for t in active:
                    weight=smooth((t-begin+RAMP_TICKS)/RAMP_TICKS)*smooth((end+RAMP_TICKS-t)/RAMP_TICKS)
                    result[t]=maximum*weight
                return result
            for level in range(1,14):
                peak=min(MAX_LIFT,.005*level)
                proposed=curve(peak)
                if min(self.minima(node,t,proposed)[0] for t in group)>=CLEARANCE and all(
                        self.minima(node,t,proposed)[0]>=min(0.,raw[t][0]-.001)
                        for t in window):
                    curves.update(proposed)
                    notes.append((group,"clear",peak))
                    break
            else:
                notes.append((group,"outside_lift_or_reach_limit"))
        return curves,notes,min(raw.values())

    def joint_rotations(self,t,node,lift):
        _,root,knee,end=CHAINS[node]
        bones,_=self.frames[t]
        joints=(root,knee,end)
        axes={index:quat(bones[index]) for index in (*joints,self.oracle.parents[root])}
        if lift:
            for index,(_,_,delta) in self.lift_pose(t,node,lift).items():
                axes[index]=product(delta,axes[index])
        return [product(conjugate(axes[self.oracle.parents[index]]),axes[index]) for index in joints]

    def continuity(self,node,curve):
        if not curve:
            return None
        ticks=range(min(curve)-1,max(curve)+2)
        original=[self.joint_rotations(t,node,0.) for t in ticks]
        corrected=[self.joint_rotations(t,node,curve.get(t,0.)) for t in ticks]
        def max_step(poses):
            return max(rotation_distance(a,b) for before,after in zip(poses,poses[1:])
                       for a,b in zip(before,after))
        return dict(original_step_rad=max_step(original), corrected_step_rad=max_step(corrected),
                    max_pose_change_rad=max(rotation_distance(a,b) for first,second in zip(original,corrected)
                                            for a,b in zip(first,second)))

    def fit(self):
        curves,notes,raw={}, {}, {}
        for node in CHAINS:
            curves[node],notes[node],raw[node]=self.candidate(node)
        # Leave the other leg untouched whenever the two requested pulses overlap.
        if set(curves[54]) & set(curves[55]):
            for node in CHAINS:
                curves[node].clear()
                notes[node].append(([],"overlapping_swing_pulses"))
        continuity={node:self.continuity(node,curve) for node,curve in curves.items()}
        for node,metrics in continuity.items():
            if metrics and (metrics['corrected_step_rad']>MAX_JOINT_STEP or
                            metrics['max_pose_change_rad']>MAX_JOINT_STEP or
                            metrics['corrected_step_rad']-metrics['original_step_rad']>MAX_JOINT_STEP_RISE):
                curves[node].clear()
                notes[node].append(([],"joint_motion_limit"))
        commands={}
        for node,curve in curves.items():
            slot,root,knee,end=CHAINS[node]
            for t,lift in curve.items():
                bones,_=self.frames[t]
                pos=add(bones[end][12:15],(0,lift,0))
                commands.setdefault(t,[]).append(dict(entity=f"{400:032x}",slot=slot,target=pos,
                    pole=bones[knee][12:15],space="rig",weight=1.,enabled=True,
                    end_orientation=dict(rotation=quat(bones[end]),weight=1.)))
                if t+1 not in curve:
                    commands.setdefault(t+1,[]).append(dict(entity=f"{400:032x}", slot=slot,
                        target=[0,0,0],pole=[0,1,1],space="rig",weight=0.,enabled=False))
        corrected={node:min(self.minima(node,first["tick"],curves[node])
                            for first,_ in self.intervals) for node in CHAINS}
        def readings(values):
            return {node:dict(gap_m=entry[0], vertex=entry[1], sample_tick=entry[2])
                    if math.isfinite(entry[0]) else None for node,entry in values.items()}
        return dict(status="candidate" if commands else "no_solution", lifts=curves, notes=notes,
                    original=readings(raw), corrected=readings(corrected), continuity=continuity,
                    commands=commands)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("trace",type=Path)
    parser.add_argument("source",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    report=Study(args.trace,LibraryOracle(args.source.read_bytes())).fit()
    args.output.write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps({key:report[key] for key in ("status","notes","original","corrected","continuity")},indent=2))
