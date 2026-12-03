#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build and verify the standalone native authored pickup station."""

import argparse
from contextlib import closing
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import time

from animated_grip_handoff import ROOT as SHOULDER, arm_markers, authored
from authored_socket_pickup import CONTACT, LIFT, REST, configure
from hand_contact_fit import CAMERA, DRAW, HOLDOUT, ITEM, RIG, WRIST, probes
from runtime_attachment import close_matrix
from runtime_pose_frames import id_request, transform, uid
import world_physical_contract as native

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'/'python'))
sys.path.insert(0, str(ROOT/'examples'/'authored-pickup'))
from display import pad_box
from easing import eased_hinge_track
from fit_planar import CookedGeometry
from poima_client import RpcError, WorldClient

PLAYER, FLOOR = uid(221), uid(222)


def write(path, value):
    path.write_text(json.dumps(value, indent=2)+'\n', encoding='utf-8')


HANDLE_COLOR = [.82,.33,.06]
HANDLE_DISPLAY = tuple(uid(n) for n in range(224,228))


def solid_handle(owner, prop):
    geometry = CookedGeometry(owner.rpc,prop,dict(node=0,primitive=0))
    ops = [native.component(ITEM,'PbrMaterial',dict(base_color=HANDLE_COLOR,
           metallic=0,roughness=.75,emissive=[0,0,0],double_sided=True))]
    summary = []
    for i,id_ in enumerate(HANDLE_DISPLAY):
        faces = [[v['world_position'] for v in geometry.triangle(2*i+j)] for j in (0,1)]
        pose,normal = pad_box(faces)
        ops.extend([
            dict(op='entity.create',id=id_,parent=ITEM,name=f'Solid handle pad {i+1}'),
            native.component(id_,'Transform',pose),
            native.component(id_,'MeshRenderer',dict(primitive='box',albedo=HANDLE_COLOR,visible=True)),
        ])
        a = faces[0][0]
        signed_center = sum(n*(x-y) for n,x,y in zip(normal,pose['position'],a,strict=True))
        top_offset = signed_center + pose['scale'][1]*.5
        assert abs(top_offset + .0005)<1e-7
        summary.append(dict(entity=id_,triangles=[2*i,2*i+1],display_top_normal_offset_m=top_offset,pose=pose))
    return ops,summary


def author_station(args):
    world, prop, fit = authored(args)
    profile = args.output/'controls.poima-input.json'
    with closing(native.Session(args.output/'station', world=world)) as owner:
        contact_tick, lift_tick = (15, 30) if args.arm_timing == 'eased' else (CONTACT, LIFT)
        track = None
        if args.arm_timing != 'linear':
            track = eased_hinge_track(SHOULDER, axis=[0, 0, 1],
                                      keys=[(0, 0), (contact_tick, 21), (lift_tick, -4)],
                                      limits_deg=(-4, 21))
        revision, recipe = configure(owner, prop, fit, track,
                                     contact_tick=contact_tick,lift_tick=lift_tick)
        ops = [
            dict(op='entity.create', id=PLAYER, name='Station player'),
            native.component(PLAYER, 'Transform', transform()),
            native.component(PLAYER, 'CharacterController',
                             dict(camera=CAMERA, radius=.2, height=1.6, speed=1, jump_speed=4)),
            dict(op='entity.reparent', id=CAMERA, parent=PLAYER, mode='keep_local'),
            native.component(CAMERA, 'Transform', transform((0,1.12,0))),
            dict(op='entity.reparent', id=REST, parent=CAMERA, mode='keep_local'),
            dict(op='entity.create', id=FLOOR, name='Station floor'),
            native.component(FLOOR, 'Transform', transform((0,-.25,0))),
            native.component(FLOOR, 'BoxCollider',
                             dict(half_extents=[5,.25,5], motion='static',mass=1,friction=.7,restitution=0)),
        ]
        if not args.face_only:
            display, summary = solid_handle(owner,prop)
            ops.extend(display)
            write(args.output/'handle-geometry.json',summary)
        native.transact(owner,[*ops,*arm_markers()],revision)
        owner.rpc('input.transact', dict(path=native.native(profile), request_id=id_request(),
                  expected_revision=0, profile=dict(
                      bindings=dict(forward=[],backward=[],left=[],right=[],jump=[],use=['key.e']),
                      actions=dict(cancel_pickup=['key.q'],save_station=['key.f5'],load_station=['key.f9']), sensitivity_x=0,sensitivity_y=0,
                      invert_x=False,invert_y=False)))
        profile_inputs = owner.rpc('input.evaluate', dict(path=native.native(profile),events=[
            dict(control='key.e',down=True),dict(control='key.e',down=False),dict(consume=True),
            dict(control='key.q',down=True),dict(control='key.q',down=False),dict(consume=True),
            dict(control='key.f5',down=True),dict(control='key.f5',down=False),dict(consume=True),
            dict(control='key.f9',down=True),dict(control='key.f9',down=False),dict(consume=True)]))
        press = profile_inputs['frames']
        assert press[0]['use'] and not any(row['use'] for row in press[1:])
        for row, name in zip(press[1:], ('cancel_pickup','save_station','load_station'), strict=True):
            assert [a['name'] for a in row['actions'] if a['pressed']] == [name]
        write(args.output/'input-check.json', profile_inputs)
    return world, profile, recipe, contact_tick, lift_tick


def build(args):
    source = args.output/'source'
    source.mkdir()
    author_args = argparse.Namespace(**vars(args))
    author_args.output = source
    world, profile, recipe, contact_tick, lift_tick = author_station(author_args)
    target = source/'gameplay'
    shutil.copytree(args.descriptor.parent,target)
    values = dict(Player=PLAYER, Rig=RIG, Socket=WRIST, Rest=REST, Item=ITEM, HandDrawable=DRAW,
                  ActionClip=recipe['clip'], OpeningClip=recipe['opening']['clip'],
                  FingerLayer=recipe['opening']['slot'], ContactTick=contact_tick, LiftTick=lift_tick,
                  OpeningSeconds=recipe['opening']['seconds'], PositionLimitM=.0001,
                  RotationLimitDegrees=.02, PadLimitM=.003)
    manifest = source/'project.poimaproject'
    write(manifest,dict(format='poima.project',version=2,project_id=id_request(),name='Authored Pickup Station',
                        entry=dict(world=world.relative_to(source).as_posix(),camera=CAMERA,controller=PLAYER),
                        input_profile=profile.name,audio=False,startup_splash=False,
                        gameplay=dict(descriptor=(target/args.descriptor.name).relative_to(source).as_posix(),
                                      values=values)))
    bundled = args.output/'game'
    reply = subprocess.run([str(args.binary), 'project','build',native.native(manifest),
                             '--runtime',native.native(args.runtime),'--output',native.native(bundled)],
                            capture_output=True,text=True,timeout=120)
    (args.output/'export.json').write_text(reply.stdout,encoding='utf-8')
    (args.output/'export.stderr').write_text(reply.stderr,encoding='utf-8')
    assert reply.returncode==0, (reply.stdout,reply.stderr)
    return bundled


def inventory(root):
    return {p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


class Game:
    def __init__(self, engine, saves):
        self.engine, self.saves = engine, saves
        self.status = self.engine.call('runtime.status')

    def call(self, method, **params):
        return self.engine.call(method,dict(session_id=self.status['session_id'], **params))

    def observe(self):
        tick=self.status['tick']
        module=self.call('runtime.gameplay.inspect',tick=tick,include_schema=True)['module']
        assert module['backend']=='native_aot', module
        part=self.call('runtime.observe',tick=tick,structure_revision=self.status['structure_revision'],
                       ids=[ITEM,WRIST,RIG,REST],entity_fields=['world_matrix','animation'])
        binding=self.call('runtime.attachment.inspect',tick=tick)['bindings']
        outcome=self.call('runtime.attachment.outcomes',tick=tick)['outcomes']
        item={row['id']:row['state'] for row in part['entities']}
        return dict(tick=tick,structure=self.status['structure_revision'],values=module['values'],
                    item=item[ITEM]['world_matrix'],wrist=item[WRIST]['world_matrix'],
                    rest=item[REST]['world_matrix'],
                    animation=item[RIG]['animation'],bindings=binding,outcomes=outcome)

    def display_offsets(self):
        guard = dict(tick=self.status['tick'], structure_revision=self.status['structure_revision'])
        rows = self.call('runtime.observe',**guard,ids=list(HANDLE_DISPLAY),
                         entity_fields=['world_matrix'])['entities']
        matrices = {row['id']:row['state']['world_matrix'] for row in rows}
        probe_pairs = probes(HOLDOUT)
        pads = self.call('runtime.surface.measure',**guard,pairs=probe_pairs)['pairs']
        assert len(pads) == len(probe_pairs)
        errors = []
        for i,pad in enumerate(pads):
            matrix = matrices[HANDLE_DISPLAY[i//2]]
            face_axis = matrix[4:7]
            face_center = [matrix[k+12]+.5*face_axis[k] for k in range(3)]
            target = pad['target']
            projected_depth = sum(n*a for n,a in zip(target['normal'],face_axis,strict=True))
            assert abs(math.hypot(*face_axis) - projected_depth) < 1e-7
            offset = sum(n*(a-b) for n,a,b in zip(target['normal'],face_center,target['point_m'],strict=True))
            assert abs(offset + .0005)<1e-7
            errors.append(offset)
        return errors

    def step(self, *, use=False, cancel=False, save=False, load=False):
        buttons = {'cancel_pickup': cancel, 'save_station': save, 'load_station': load}
        actions = [dict(name=name,held=False,pressed=True,released=True)
                   for name, pressed in buttons.items() if pressed]
        inputs=[dict(entity=PLAYER,use=use,actions=actions)] if use or actions else []
        self.call('runtime.step',request_id=id_request(),expected_tick=self.status['tick'],
                  expected_structure_revision=self.status['structure_revision'],ticks=1,inputs=inputs)
        self.status=self.engine.call('runtime.status')
        return self.observe()

    def save(self, slot):
        gameplay=self.call('runtime.gameplay.inspect')['revision']
        self.call('save.write',request_id=id_request(),configuration_generation=1,slot=slot,
                  expected_generation=0,expected_tick=self.status['tick'],
                  expected_gameplay_revision=gameplay,expected_structure_revision=self.status['structure_revision'])
        return next((self.saves/f'slot-{slot}').glob('p-*.bin')).read_bytes()

    def restore(self, slot):
        gameplay=self.call('runtime.gameplay.inspect')['revision']
        self.engine.call('save.load',dict(request_id=id_request(),configuration_generation=1,slot=slot,
                         expected_generation=1,revision=self.status['authored_revision'],
                         expected_session_id=self.status['session_id'],expected_tick=self.status['tick'],
                         expected_gameplay_revision=gameplay,expected_structure_revision=self.status['structure_revision'],
                         new_session_id=id_request()))
        self.status=self.engine.call('runtime.status')
        return self.observe()


def drive(game, inputs):
    return [game.step(**entry) for entry in inputs]


def verification_schedule(contact_tick, lift_tick):
    if (type(contact_tick) is not int or type(lift_tick) is not int or
            not 4 < contact_tick < lift_tick <= 600 or lift_tick-contact_tick <= 3):
        raise ValueError('Authored contact and lift ticks must leave time to cancel both transfers.')
    # Cancel an open reach; use again, lift, cancel one lower, then put down.
    commands = ([dict(use=True)] + [{}]*3 + [dict(cancel=True)] + [{}]*4 +
                [dict(use=True)] + [{}]*(lift_tick-1) + [dict(use=True)] + [{}]*2 +
                [dict(cancel=True)] + [{}]*3 + [dict(use=True)] + [{}]*lift_tick)
    pick_tick = 9 + contact_tick
    held_tick = 9 + lift_tick
    place_tick = held_tick + 7 + (lift_tick-contact_tick)
    return commands, pick_tick, held_tick, place_tick


def verify(args, bundle):
    configuration = json.loads((bundle/'game.json').read_bytes())
    authored_values = configuration['gameplay']['values']
    contact_tick, lift_tick = authored_values['ContactTick'], authored_values['LiftTick']
    commands, pick_tick, held_tick, place_tick = verification_schedule(contact_tick, lift_tick)
    saves = args.save_root or args.output/'saves'
    saves.mkdir()
    before = inventory(bundle)
    executable = args.binary if args.verify_bundle else bundle/configuration['engine']['executable']
    document = json.loads((bundle/configuration['entry']['world']).read_bytes())
    display_count = sum(id_ in document['entities'] for id_ in HANDLE_DISPLAY)
    assert display_count in (0,len(HANDLE_DISPLAY)), 'Incomplete solid handle display'
    offsets = {}

    def open_game(label):
        return WorldClient.open_game(executable,native.native(bundle/'game.json'),
            save_root=native.native(saves),trace_directory=args.output/label)

    checkpoints={}
    with open_game('standalone') as client:
        game=Game(client,saves)
        initial=game.observe()
        assert (initial['values']['ContactTick'], initial['values']['LiftTick']) == (contact_tick, lift_tick)
        observations=[]
        for entry in commands:
            row=game.step(**entry)
            observations.append(row)
            if display_count and row['tick'] in (pick_tick,held_tick,place_tick):
                offsets[row['tick']] = game.display_offsets()
            for name,tick in (('reach',4),('grip',pick_tick),('placement',place_tick)):
                if row['tick']==tick:
                    checkpoints[name]=(row,game.save(name))
        final=game.save('final')
    def at(tick):
        return observations[tick-1]
    assert at(4)['values']['Phase']==1
    assert at(9)['values']['Phase']==0 and at(9)['values']['Cancels']==1
    assert all(row['structure']==0 for row in observations[:pick_tick-1])
    assert at(pick_tick)['values']['Phase']==2 and at(pick_tick)['bindings'][0]['anchor']==WRIST
    assert at(held_tick)['values']['Phase']==4
    assert at(held_tick+7)['values']['Phase']==4 and at(held_tick+7)['values']['Cancels']==2
    assert at(place_tick)['values']['Phase']==6 and at(place_tick)['bindings'][0]['anchor']==REST
    assert observations[-1]['values']['Phase']==0
    assert (observations[-1]['values']['Picks'],observations[-1]['values']['Places'],
            observations[-1]['values']['Misses'])==(1,1,0)
    close_matrix(initial['item'],initial['rest'])
    for tick in (pick_tick,place_tick):
        close_matrix(at(tick)['item'],at(tick)['rest'])
        close_matrix(at(tick)['item'],at(tick)['wrist'])
    for row in observations:
        assert all(abs(sum(x*x for x in row['item'][i:i+3])-1)<1e-8 for i in (0,4,8))
    for name,(checkpoint,payload) in checkpoints.items():
        with open_game('cold-'+name) as client:
            game=Game(client,saves)
            assert game.restore(name)==checkpoint
            assert game.save('restored-'+name)==payload
            assert drive(game,commands[checkpoint['tick']:])==observations[checkpoint['tick']:]
            assert game.save('final-'+name)==final
    with open_game('player-save-load') as client:
        game = Game(client,saves)
        game.step(use=True)
        saved = game.step(save=True)
        assert saved['values']['Phase'] == 1 and saved['values']['Cursor'] == 2
        assert len(list((saves/'slot-station').glob('p-*.bin'))) == 1
        game.step()
        game.step()
        assert game.step(load=True) == saved
    assert inventory(bundle)==before
    return dict(observations=observations,save_tick_checkpoints=list(checkpoints),bundle_files=len(before),display_offsets_m=offsets)


def check_author_configuration(args, project):
    manifest = json.loads((project/'project.poimaproject').read_bytes())
    world = project/manifest['entry']['world']
    descriptor = project/manifest['gameplay']['descriptor']
    values = manifest['gameplay']['values']
    for label, overrides, error in (
        ('zero-init', {}, None),
        ('missing-rest', dict(Rest='0'*32), 'Pickup requires Rig, Socket, Rest, Item and HandDrawable.'),
        ('invalid-clock', dict(ContactTick=values['LiftTick']), 'Pickup requires 1 <= ContactTick < LiftTick <= 600.'),
        ('tight-pad', dict(PadLimitM=0), None),
    ):
        with WorldClient.open(args.binary,native.native(world),trace_directory=args.output/label) as client:
            revision=client.inspect()['revision']
            session=id_request()
            client.call('runtime.start',dict(session_id=session,revision=revision))
            client.call('runtime.gameplay.load_native',dict(session_id=session,request_id=id_request(),
                expected_tick=0,expected_revision=0,expected_structure_revision=0,
                descriptor=native.native(descriptor),
                expected_descriptor_sha256=hashlib.sha256(descriptor.read_bytes()).hexdigest(),
                values={} if label=='zero-init' else {**values,**overrides}))
            request=dict(session_id=session,request_id=id_request(),expected_tick=0,ticks=1,
                         inputs=[] if label=='zero-init' else [dict(entity=PLAYER,use=True)])
            if error:
                try:
                    client.call('runtime.step',request)
                except RpcError as rejected:
                    assert error in str(rejected),rejected
                else:
                    raise AssertionError(f'{label} should reject Use')
                assert client.call('runtime.status')['tick']==0
            else:
                assert client.call('runtime.step',request)['tick']==1
                if label=='tight-pad':
                    game=Game(client,None)
                    for _ in range(values['ContactTick']-1):
                        result=game.step()
                    assert result['outcomes'][0]['status']=='surface_miss'
                    assert result['bindings']==[] and result['structure']==0
                    result=game.step()
                    assert result['values']['Phase']==7 and result['values']['Misses']==1
            client.call('runtime.stop',dict(session_id=session))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for flag in ('binary','output'):
        parser.add_argument('--'+flag,type=Path,required=True)
    for flag in ('runtime','descriptor'):
        parser.add_argument('--'+flag,type=Path)
    parser.add_argument('--windows-interop',action='store_true')
    parser.add_argument('--build-only',action='store_true')
    parser.add_argument('--verify-bundle',type=Path,metavar='GAME_JSON',
                        help='Replay an existing game with --binary without rebuilding its bundle.')
    parser.add_argument('--save-root',type=Path,help='New external directory for saves during verification.')
    parser.add_argument('--arm-timing',choices=['eased','linear','eased-original-duration'],
                        help='Timing for a newly authored station (default: eased).')
    parser.add_argument('--face-only',action='store_true',help='Render the original contact faces without solid display pads')
    args=parser.parse_args()
    if not __debug__:
        parser.error('Verification requires Python assertions.')
    args.output=args.output.resolve()
    if args.verify_bundle:
        if args.runtime or args.descriptor or args.build_only or args.arm_timing or args.face_only:
            parser.error('--verify-bundle cannot be combined with build inputs, --build-only, --face-only or --arm-timing.')
        manifest=args.verify_bundle.resolve()
        if manifest.name!='game.json' or not manifest.is_file():
            parser.error('--verify-bundle requires an existing game.json.')
        bundle_root=manifest.parent
        if args.output.is_relative_to(bundle_root):
            parser.error('--output must be outside the existing game bundle.')
    else:
        if not (args.runtime and args.descriptor):
            parser.error('Supply both --runtime and --descriptor to build a bundle.')
        bundle_root=args.output/'game'
        args.arm_timing=args.arm_timing or 'eased'
    if args.save_root:
        args.save_root=args.save_root.resolve()
        if args.build_only:
            parser.error('--save-root requires verification.')
        if args.save_root.is_relative_to(bundle_root) or args.save_root==args.output:
            parser.error('--save-root must be outside the game bundle and separate from --output.')
        if args.save_root.exists():
            parser.error('--save-root must be a new directory.')
    args.output.mkdir()
    native.ARGS,native.DEADLINE,native.MAX_CALLS=args,time.monotonic()+160,1000
    if args.verify_bundle:
        bundle=manifest.parent
        proof=verify(args,bundle)
        proof['executed_host_sha256']=hashlib.sha256(args.binary.read_bytes()).hexdigest()
        proof['existing_game_manifest_sha256']=hashlib.sha256(manifest.read_bytes()).hexdigest()
        write(args.output/'standalone-proof.json',proof)
    else:
        bundle=build(args)
        if not args.build_only:
            check_author_configuration(args,args.output/'source')
            write(args.output/'standalone-proof.json',verify(args,bundle))
    print(bundle/'game.json')


if __name__=='__main__':
    main()
