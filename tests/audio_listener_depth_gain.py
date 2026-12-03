#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check a submerged ambience layer against independently mixed native stereo stems."""

import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from water_listener_audio_contract import (
    CELLS, EYE, FRAMES_PER_TICK, LISTENER, TILES, ListenerContract,
    bed, cell_center, component, pcm, rpc, success, uid, write_tones,
)
from world_particles_contract import RpcError

BED, LAYER = uid(6003), uid(6004)
SURFACE = 6.4
PROFILE = dict(onset_depth_m=.05, full_depth_m=.4)
DEPTHS = ((6, -.15), (1, .10), (1, .23), (6, .55), (1, .23), (1, .10), (6, -.15))
END = sum(ticks for ticks, _ in DEPTHS)
CHECKPOINT = 8


def transform(position):
    return dict(position=position, rotation=[0, 0, 0, 1], scale=[1, 1, 1])


def route(*sounds, segments=DEPTHS):
    result = []
    for ticks, depth in segments:
        motion = dict(entity=LISTENER, position=[EYE[0], SURFACE-depth, EYE[2]],
                      rotation=[0, 0, 0, 1], duration_ticks=1)
        result.append(dict(ticks=ticks, motions=[motion]))
    if sounds:
        result[0]['sounds'] = [dict(op='play', emitter=entity) for entity in sounds]
    return result


def modulation(depth):
    ratio = max(0, min(1, (depth - PROFILE['onset_depth_m']) /
                       (PROFILE['full_depth_m'] - PROFILE['onset_depth_m'])))
    return ratio * ratio * (3 - 2*ratio)


class DepthContract(ListenerContract):
    def replay(self, client, session, start, sequence, label):
        path = self.root/(label+'.wav')
        request = dict(session_id=session, request_id=uid(7010+start), expected_tick=start,
                       listener=LISTENER, path=self.native(path), sequence=sequence)
        result = client.call('runtime.audio.replay', request)
        assert result['success'] and result['capture']['frames'] == sum(s['ticks'] for s in sequence)*FRAMES_PER_TICK
        assert result['capture']['sha256'] == hashlib.sha256(path.read_bytes()).hexdigest()
        assert client.call('runtime.audio.replay', request) == result | dict(replayed=True)
        return result, path

    def observation(self, client, session, tick):
        result = client.call('runtime.audio.inspect', dict(session_id=session,tick=tick,listener=LISTENER))
        row = next(row for row in result['sources'] if row['entity']==LAYER)
        params = dict(session_id=session,tick=tick)
        point = client.call('runtime.water.inspect', params | dict(points=[result['listener_world'][12:15]]))['points'][0]
        gain = row['listener_depth_gain']
        assert abs(gain['submersion_m'] - point['submersion_m']) < 1e-7
        assert abs(gain['target_gain'] - modulation(point['submersion_m'])) < 1e-6
        return dict(point=point, gain=gain,
                    voices=client.call('runtime.audio.voices',params)['voices'])

    def run(self):
        caps = success(json.loads(self.cli('capabilities')))['features']
        assert caps['audio_listener_depth_gain'], caps
        recipe, _, revision = self.arm_terrain()
        source = self.root/'two-tone probe.wav'
        write_tones(source)
        asset = self.world_call('asset.audio.import',source=self.native(source))['asset']
        params = dict(revision=revision,terrain=dict(source=recipe.name),tile_entities=TILES,
                      expected_terrain_recipe_sha256=self.terrain['recipe_sha256'],
                      grid=dict(cells_x=4,cells_z=2,cell_size_m=1,origin_x_m=10,origin_z_m=-4,
                                relaxation_per_second=0),
                      initial_depths_m=[SURFACE-bed(*cell_center((0,0)))]+[0]*(len(CELLS)-1))
        pin = self.cook(params, 1)
        emitter = dict(asset=asset,gain=.5,loop=True,enabled=True)
        def placed(entity,name,pose,parent=None):
            birth=dict(op='entity.create',id=entity,name=name)
            if parent:
                birth['parent']=parent
            return [birth,component(entity,'Transform',transform(pose))]
        authored = [
            *placed(LISTENER,'Diving listener',[EYE[0],SURFACE+.15,EYE[2]]),
            component(LISTENER,'BoxCollider',dict(half_extents=[.05]*3,motion='kinematic',
                                                  mass=1,friction=.5,restitution=0)),
            *placed(BED,'Reference ambience',[-1,0,-2],LISTENER),
            component(BED,'AudioEmitter',emitter),
            *placed(LAYER,'Submerged ambience',[1,0,-2],LISTENER),
            component(LAYER,'AudioEmitter',emitter),dict(op='water.set',asset=pin)]
        revision=success(self.world_calls(self.transaction(revision,7020,*authored))[0])['revision']
        def record(label,sounds):
            session=uid(7009)
            with self.owner(label) as (client,_):
                client.call('runtime.start',dict(session_id=session,revision=revision))
                return self.replay(client,session,0,route(*sounds),label)
        _, bed_path=record('bed-only',[BED])
        _, layer_path=record('layer-unmodulated',[LAYER])
        dry=pcm(bed_path)
        isolated=pcm(layer_path)

        saves=self.root/'saves'
        saves.mkdir()
        session=uid(7030)
        with self.owner('authored depth route') as (client,_):
            for i,bad in enumerate((dict(listener_depth_gain=dict(onset_depth_m=.4,full_depth_m=.4)),
                                    dict(listener_depth_gain=dict(onset_depth_m=True,full_depth_m=.4)),
                                    dict(listener_depth_gain=PROFILE,loop=False),
                                    dict(listener_depth_gain=PROFILE,rain_gain=dict(full_rain_nm=4)))):
                try:
                    client.call('world.transact',self.transaction(revision,7040+i,
                        component(LAYER,'AudioEmitter',emitter | bad))['params'])
                except RpcError as error:
                    assert error.code==-32602,error
                else:
                    raise AssertionError(('Invalid depth layer accepted',bad))
            assert client.call('world.inspect')['revision']==revision
            revision=client.call('world.transact',self.transaction(revision,7045,
                component(LAYER,'AudioEmitter',emitter | dict(listener_depth_gain=PROFILE)))['params'])['revision']
            assert client.call('world.dependencies')['needs_audio_listener_depth_gain']
            client.call('runtime.start',dict(session_id=session,revision=revision))
            receipt,path=self.replay(client,session,0,route(BED,LAYER),'layer-native')
            assert receipt['stream']['voices_started']==2
            assert len(self.observation(client,session,END)['voices'])==2

        native=pcm(path)
        targets=[0.] + [modulation(depth) for count,depth in DEPTHS for _ in range(count)]
        maximum_error=0.
        for frame in range(END*FRAMES_PER_TICK):
            tick,offset=divmod(frame,FRAMES_PER_TICK)
            weight=(offset+1)/FRAMES_PER_TICK
            gain=targets[tick]*(1-weight)+targets[tick+1]*weight
            for channel in (0,1):
                idx=2*frame+channel
                maximum_error=max(maximum_error,abs(native[idx]-dry[idx]-isolated[idx]*gain))
        dry_spans=[(0,6*FRAMES_PER_TICK),((END-5)*FRAMES_PER_TICK,END*FRAMES_PER_TICK)]
        for start,end in dry_spans:
            assert native[2*start:2*end]==dry[2*start:2*end]
        assert maximum_error<2e-6,maximum_error
        assert any(left != right for left,right in zip(native,dry,strict=True))

        with self.owner('warm attachment') as (client,_):
            client.call('save.configure',dict(request_id=uid(7050),expected_generation=0,root=self.native(saves)))
            client.call('runtime.start',dict(session_id=session,revision=revision))
            self.replay(client,session,0,route(BED,LAYER,segments=DEPTHS[:3]),'checkpoint')
            warm=self.observation(client,session,CHECKPOINT)
            assert 0<warm['gain']['target_gain']<1
            assert len(warm['voices'])==2 and all(v['clip_frame']==1600 for v in warm['voices'])
            client.call('save.write',self.write(session,CHECKPOINT,'checkpoint',7051)['params'])
            _,warm_wav=self.replay(client,session,CHECKPOINT,route(segments=DEPTHS[3:]),'warm-tail')
            warm_save=client.call('save.write',self.write(session,END,'warm-tail',7052)['params'])
        with self.owner('cold attachment') as (client,_):
            client.call('save.configure',dict(request_id=uid(7053),expected_generation=0,root=self.native(saves)))
            restored=uid(7031)
            client.call('save.load',self.load(restored,revision,7054)['params'])
            assert self.observation(client,restored,CHECKPOINT)==warm
            _,cold_wav=self.replay(client,restored,CHECKPOINT,route(segments=DEPTHS[3:]),'cold-tail')
            cold_save=client.call('save.write',self.write(restored,END,'cold-tail',7055)['params'])
            assert warm_wav.read_bytes()==cold_wav.read_bytes()
            assert warm_save['sha256']==cold_save['sha256']
        self.measurements.update(maximum_stereo_error=maximum_error,dry_spans=dry_spans,
                                 checkpoint=warm,tail_sha256=warm_save['sha256'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary',type=Path)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--windows-interop',action='store_true')
    args=parser.parse_args()
    def run_in(root):
        run=DepthContract(args,root)
        try:
            run.run()
        finally:
            (root/'evidence.json').write_text(json.dumps(dict(measurements=run.measurements,calls=run.calls),indent=2)+'\n')

    if args.output:
        args.output.mkdir(exist_ok=True)
        run_in(Path(tempfile.mkdtemp(prefix='audio-depth-',dir=args.output)))
    else:
        with tempfile.TemporaryDirectory(prefix='audio-depth-') as directory:
            run_in(Path(directory))


if __name__=='__main__':
    main()
