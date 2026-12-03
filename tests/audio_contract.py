#!/usr/bin/env python3
"""Exercise native audio import, authoring, propagation and captured PCM."""
# SPDX-License-Identifier: Apache-2.0
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import unittest
import uuid

parser=argparse.ArgumentParser();parser.add_argument('binary',type=Path);parser.add_argument('--windows-interop',action='store_true');parser.add_argument('--evidence',type=Path)
parser.add_argument('--publication-only',action='store_true',help='Run only asset publication admission/recovery groups')
parser.add_argument('--scratch-root',type=Path,help='New fixture directory with an existing parent; never reuse output')
parser.add_argument('--sound-game',type=Path);parser.add_argument('--hostfxr',type=Path);parser.add_argument('--bridge',type=Path);parser.add_argument('--game',type=Path)
args=parser.parse_args();ROOT=Path(__file__).resolve().parents[1];BINARY=str(args.binary.resolve())
if args.scratch_root:
    SCRATCH=args.scratch_root.absolute()
    if not SCRATCH.parent.is_dir():parser.error('--scratch-root parent must already exist')
    SCRATCH.mkdir()
else:
    SCRATCH=ROOT/'build/audio-contract'/uuid.uuid4().hex;SCRATCH.mkdir(parents=True)
CAPS=json.loads(subprocess.check_output([BINARY,'capabilities'],text=True))['result']['features']
EVIDENCE=[]
def uid(n):return f'{n:032x}'
def native(p):return subprocess.check_output(['wslpath','-w',str(p.resolve())],text=True).strip() if args.windows_interop else str(p.resolve())
def rpc(method,params):return {'jsonrpc':'2.0','method':method,'params':params}
def create(n,name):return {'op':'entity.create','id':uid(n),'name':name}
def component(n,kind,value):return {'op':'component.set','id':uid(n),'type':kind,'value':value}
def transform(n,pos,rotation=(0,0,0,1),scale=(1,1,1)):return component(n,'Transform',{'position':pos,'rotation':rotation,'scale':scale})
def transaction(revision,ops,preview=False):return rpc('world.transact',{'request_id':uuid.uuid4().hex,'base_revision':revision,'ops':ops,'preview':preview})
def material(transmission=(.5,.15,.03),enabled=True):return {'absorption':[.1,.2,.3],'scattering':.5,'transmission':transmission,'enabled':enabled}
def emitter(asset,gain=1,loop=True,enabled=True):return {'asset':asset,'gain':gain,'loop':loop,'enabled':enabled}
def wave(samples,kind=3,rate=48000,channels=1):
    bits=32 if kind==3 else 16;stride=bits//8*channels
    data=struct.pack('<'+('f' if kind==3 else 'h')*len(samples),*samples)
    fmt=struct.pack('<HHIIHH',kind,channels,rate,rate*stride,stride,bits)
    payload=b'WAVEfmt '+struct.pack('<I',len(fmt))+fmt+b'data'+struct.pack('<I',len(data))+data
    return b'RIFF'+struct.pack('<I',len(payload))+payload
def pcm(path):
    b=path.read_bytes();assert b[:4]==b'RIFF' and struct.unpack_from('<I',b,4)[0]==len(b)-8
    parts={};p=12
    while p<len(b):
        n=struct.unpack_from('<I',b,p+4)[0];parts[b[p:p+4]]=b[p+8:p+8+n];p+=8+n+(n&1)
    assert struct.unpack_from('<HHI',parts[b'fmt '])==(3,2,48000)
    values=struct.unpack('<'+'f'*(len(parts[b'data'])//4),parts[b'data']);assert all(math.isfinite(v) for v in values)
    assert struct.unpack('<I',parts[b'fact'])[0]==len(values)//2
    return values
def rms(samples):return math.sqrt(sum(x*x for x in samples)/len(samples))

class AudioContract(unittest.TestCase):
    def setUp(self):
        self.directory=SCRATCH/self._testMethodName;self.directory.mkdir();self.world=self.directory/'world.json'
    def requests(self,requests):
        values=[{**r,'id':i+1} for i,r in enumerate(requests)]
        p=subprocess.run([BINARY,'world',native(self.world)],input=''.join(json.dumps(r)+'\n' for r in values),capture_output=True,text=True,timeout=120)
        self.assertEqual(p.returncode,0,p.stdout+p.stderr);replies=[json.loads(line) for line in p.stdout.splitlines()];self.assertEqual(len(replies),len(values),p.stdout+p.stderr)
        self.assertEqual([r['id'] for r in replies],list(range(1,len(replies)+1)))
        EVIDENCE.append({'test':self._testMethodName,'requests':values,'responses':replies,'stderr':p.stderr})
        return replies
    def result(self,r):self.assertIn('result',r,r);return r['result']
    def error(self,r,code):self.assertEqual(r['error']['code'],code,r)
    def assert_pcm_equal(self, actual, expected, context):
        self.assertEqual(len(actual), len(expected), f'{context}: interleaved sample count')
        for index, (got, want) in enumerate(zip(actual, expected)):
            if got != want:
                channel = 'left' if index % 2 == 0 else 'right'
                self.fail(f'{context}: first mismatch at frame {index//2}, {channel}: '
                          f'{got!r} != {want!r}, absolute error {abs(got-want):.9g}')
    def import_clip(self,samples=None):
        if samples is None:samples=[.12*sum(math.sin(2*math.pi*f*i/48000) for f in [200,1000,6000]) for i in range(4800)]
        source=self.directory/'original.wav';source.write_bytes(wave(samples));info=self.result(self.requests([rpc('asset.audio.import',{'source':native(source)})])[0]);self.asset=info['asset'];return info
    def room(self,door=True,source=(0,1.5,-6),listener=(0,1.5,2),gain=1,loop=True):
        ops=[create(100,'Listener'),transform(100,listener),create(101,'Source'),transform(101,source),component(101,'AudioEmitter',emitter(self.asset,gain,loop))]
        if door:ops += [create(2,'Door'),transform(2,[0,1.5,-3],scale=[2,3,.4]),component(2,'BoxCollider',{'half_extents':[.5,.5,.5],'motion':'kinematic','mass':1,'friction':.5,'restitution':0}),component(2,'AcousticMaterial',material())]
        return transaction(0,ops)
    def inspect(self,rev=1,live=False,tick=0):return rpc('runtime.audio.inspect' if live else 'world.audio.inspect',{'session_id':uid(900),'tick':tick,'listener':uid(100)} if live else {'revision':rev,'listener':uid(100)})
    def capture(self,name,rev=1,frames=24000,live=False,tick=0):
        r=self.inspect(rev,live,tick);r['method']=r['method'].replace('inspect','capture');r['params'].update({'path':native(self.directory/(name+'.wav')),'frames':frames});return r

    @unittest.skipUnless(CAPS['audio_capture'], 'Optional Steam Audio not built')
    def test_box_face_reflection_is_opt_in_and_changes_pcm_after_arrival(self):
        self.import_clip([.5])
        room = self.room(False, source=(0, 0, -2), listener=(0, 0, 0), loop=False)
        room['params']['ops'].extend([
            create(102, 'Reflector'), transform(102, [2, 0, 0], scale=[1, 8, 8]),
            component(102, 'BoxCollider', {'half_extents': [.5, .5, .5], 'motion': 'static',
                                          'mass': 1, 'friction': .5, 'restitution': 0}),
            component(102, 'AcousticMaterial', {'absorption': [.25, .5, .75], 'scattering': .1,
                                                'transmission': [0, 0, 0], 'enabled': True}),
        ])
        direct = self.capture('direct', frames=1200)
        reflected = self.capture('reflected', frames=1200)
        reflected['params']['early_reflections'] = True
        invalid = self.inspect()
        invalid['params']['early_reflections'] = 1
        replies = self.requests([room, direct, reflected, invalid])
        self.result(replies[0])
        direct_result, reflected_result = [self.result(reply) for reply in replies[1:3]]
        self.error(replies[3], -32602)
        self.assertFalse(direct_result['reflections'])
        self.assertNotIn('early_reflection', direct_result['sources'][0])
        self.assertTrue(reflected_result['reflections'])
        self.assertFalse(reflected_result['reflection_budget_exceeded'])
        path = reflected_result['sources'][0]['early_reflection']
        arrival = round(math.sqrt(13) * 48000 / 343)
        self.assertEqual(path['entity'], uid(102))
        self.assertEqual(path['face'], 4)
        self.assertEqual(path['propagation_delay_samples'], arrival)
        self.assertAlmostEqual(path['distance_m'], math.sqrt(13))
        dry, wet = [pcm(self.directory / name) for name in ('direct.wav', 'reflected.wav')]
        self.assert_pcm_equal(dry[:arrival * 2], wet[:arrival * 2], 'dry and reflected audio before reflection arrival')
        self.assertNotEqual(dry[arrival * 2:], wet[arrival * 2:])

    def test_clip_import_is_source_independent_and_hash_checked(self):
        info=self.import_clip([-.5,0,.5]);self.assertEqual(info['frames'],3);self.assertEqual(info['channels'],1)
        source=self.directory/'original.wav';source.unlink()
        r=self.requests([rpc('asset.audio.inspect',{'asset':self.asset}),self.room(False)]);self.assertEqual(self.result(r[0]),info);self.result(r[1])
        asset=Path(str(self.world)+'.assets')/(self.asset+'.paudio')
        # Locate by authoritative content hash, independent of the store suffix.
        if not asset.exists():asset=next(self.directory.rglob(self.asset+'.paudio'))
        original=asset.read_bytes();self.assertEqual(hashlib.sha256(original).hexdigest(),self.asset)
        asset.write_bytes(original[:-1]+bytes([original[-1]^1]));r=self.requests([rpc('asset.audio.inspect',{'asset':self.asset})]);self.error(r[0],-32050)

    def test_loop_crossfade_import_and_admission(self):
        plain = self.import_clip([.5, .4, .3, .2, -.2, -.3, -.4, -.5])
        source = native(self.directory / 'original.wav')
        request = rpc('asset.audio.import', {'source': source, 'loop_crossfade_frames': 3})
        replies = self.requests([request, request] + [
            rpc('asset.audio.import', {'source': source, 'loop_crossfade_frames': value})
            for value in (None, True, -1, 0, 1, 3.0, 2**64-1, 5)
        ])
        info = self.result(replies[0])
        self.assertEqual(info, self.result(replies[1]))
        self.assertNotEqual(info['asset'], plain['asset'])
        self.assertEqual(info['frames'], 5)
        for reply in replies[2:-1]:
            self.error(reply, -32602)
        self.error(replies[-1], -32050)
        packages = sorted(self.directory.rglob('*.paudio'))
        self.assertEqual(len(packages), 2)
        baked = next(path for path in packages if path.stem == info['asset']).read_bytes()
        self.assertEqual(hashlib.sha256(baked).hexdigest(), info['asset'])
        self.assertEqual(struct.unpack_from('<5f', baked, 12),
                         struct.unpack('<5f', struct.pack('<5f', -.3, 0, .3, .2, -.2)))
        (self.directory / 'original.wav').unlink()
        self.assertEqual(self.result(self.requests([
            rpc('asset.audio.inspect', {'asset': info['asset']})
        ])[0]), info)
        pcm16 = self.directory / 'pcm16.wav'
        pcm16.write_bytes(wave([16384, 8192, -8192, -16384], kind=1))
        two_frames = self.result(self.requests([rpc('asset.audio.import', {
            'source': native(pcm16), 'loop_crossfade_frames': 2,
        })])[0])
        self.assertEqual(two_frames['frames'], 2)
        artifact = next(self.directory.rglob(two_frames['asset'] + '.paudio')).read_bytes()
        self.assertEqual(struct.unpack_from('<2f', artifact, 12), (-.25, .25))

    @unittest.skipUnless(CAPS['simulation'] and CAPS['audio_capture'], 'Native audio/simulation not built')
    def test_loop_crossfade_reduces_native_stereo_wrap(self):
        source_frames, overlap, ticks = 5401, 480, 28
        period = source_frames - overlap
        frames = ticks * 800
        source = struct.unpack(f'<{source_frames}f', struct.pack(
            f'<{source_frames}f', *(.5 - i / (source_frames - 1) for i in range(source_frames))))
        base = self.directory
        plain = self.import_clip(source)
        baked = self.result(self.requests([rpc('asset.audio.import', {
            'source': native(base / 'original.wav'), 'loop_crossfade_frames': overlap,
        })])[0])
        self.assertEqual(baked['frames'], period)
        self.assertEqual(baked['sample_rate'], 48000)
        self.assertEqual(baked['duration_seconds'], period / 48000)
        (base / 'original.wav').unlink()
        # Independent cubic overlap, expanded before ordinary one-shot
        # import so the oracle never uses the runtime loop cursor.
        mixed = []
        for i in range(overlap):
            t = i / (overlap - 1)
            mixed.append(source[period + i] * (1 + t*t*(2*t-3)) +
                         source[i] * t*t*(3-2*t))
        cycle = mixed + list(source[overlap:period])

        def render(label, asset, loop, clip_frames):
            self.directory = base / label
            self.directory.mkdir()
            self.world = self.directory / 'world.json'
            if asset is None:
                reference = cycle * (frames // period + 1)
                asset = self.import_clip(reference)['asset']
            else:
                store = Path(f'{self.world}.assets')
                store.mkdir()
                artifact = base / 'world.json.assets' / f'{asset}.paudio'
                (store / artifact.name).write_bytes(artifact.read_bytes())
            self.asset = asset
            record = self.replay_audio(label, 0, [{'ticks': ticks, 'sounds': [self.play_sound()]}])
            authored, source_info, started, observed, replayed, voices = self.requests([
                self.room(False, source=(0, 1.5, 1), loop=loop), self.inspect(),
                self.start(), record, record, self.voices(ticks)])
            self.result(authored)
            inspected, = self.result(source_info)['sources']
            self.assertEqual(inspected['loop'], loop)
            self.assertEqual(inspected['clip_frames'], clip_frames)
            self.result(started)
            report = self.result(observed)
            self.assertTrue(report['success'], report)
            self.assertEqual(report['stream']['voices_started'], 1)
            self.assertEqual(self.result(replayed), report | {'replayed': True})
            if loop:
                active = self.result(voices)
                self.assertEqual((active['emitting'], active['next_voice']), (1, 2))
                self.assertEqual(active['voices'][0]['clip_frame'], frames % clip_frames)
            else:
                self.assertEqual(self.result(voices)['emitting'], int(frames < clip_frames))
            if label == 'baked':
                slots = self.directory / 'saves'
                slots.mkdir()
                configure = lambda: rpc('save.configure', {
                    'request_id': uuid.uuid4().hex, 'expected_generation': 0, 'root': native(slots)})
                saved = rpc('save.write', {
                    'request_id': uuid.uuid4().hex, 'configuration_generation': 1, 'slot': 'loop',
                    'expected_generation': 0, 'session_id': uid(900), 'expected_tick': ticks,
                    'expected_gameplay_revision': 0, 'expected_structure_revision': 0})
                warm = self.replay_audio('warm', ticks, [{'ticks': 12}])
                # The original service exits after a request list. Save from the
                # owner holding the running voice before opening a cold owner.
                saved_owner = self.requests([
                    configure(), self.start(),
                    self.step_sound(0, ticks, [self.play_sound()]),
                    self.voices(ticks), saved, warm, self.voices(ticks + 12)])
                for reply in saved_owner:
                    self.result(reply)
                restored = rpc('save.load', {
                    'request_id': uuid.uuid4().hex, 'configuration_generation': 1, 'slot': 'loop',
                    'expected_generation': 1, 'revision': 1, 'expected_session_id': uid(900),
                    'expected_tick': 0, 'expected_gameplay_revision': 0, 'expected_structure_revision': 0,
                    'new_session_id': uid(901)})
                cold = self.replay_audio('cold', ticks, [{'ticks': 12}])
                before, after = self.voices(ticks), self.voices(ticks + 12)
                for rpc_request in (before, cold, after):
                    rpc_request['params']['session_id'] = uid(901)
                cold_owner = self.requests([configure(), self.start(), restored, before, cold, after])
                self.assertEqual(self.result(cold_owner[2])['tick'], ticks)
                self.assertEqual(self.result(cold_owner[3]), self.result(saved_owner[3]) |
                                 {'session_id': uid(901)})
                self.assertTrue(self.result(cold_owner[4])['success'])
                self.assertEqual(self.result(cold_owner[5]), self.result(saved_owner[6]) |
                                 {'session_id': uid(901)})
                self.assertEqual((self.directory / 'warm.wav').read_bytes(),
                                 (self.directory / 'cold.wav').read_bytes())
            samples = pcm(self.directory / (label + '.wav'))
            self.assertEqual(len(samples), 2 * frames)
            return samples

        hard = render('hard', plain['asset'], True, source_frames)
        smooth = render('baked', baked['asset'], True, period)
        independent = render('unrolled', None, False, period * (frames // period + 1))
        one_shot = render('baked-once', baked['asset'], False, period)
        self.assertLess(max(abs(a - b) for a, b in zip(
            smooth[:2*period], one_shot[:2*period])), 2e-6)
        self.assertLess(max(abs(value) for value in one_shot[2*(period + 2048):]), 1e-7)
        error = max(abs(actual - expected) for actual, expected in zip(smooth, independent))
        self.assertLess(error, 2e-6)
        onset = round(48000 / 343)
        def seam_steps(samples, size):
            return [max(abs(samples[2*i + ear] - samples[2*(i-1) + ear])
                        for i in range(onset + repeat*size, onset + repeat*size + 512)
                        for ear in range(2)) for repeat in (1, 2, 3)]
        hard_steps, smooth_steps = seam_steps(hard, source_frames), seam_steps(smooth, period)
        self.assertGreater(min(hard_steps), .05)
        self.assertLess(max(smooth_steps), min(hard_steps) / 30)
        (base / 'measurements.json').write_text(json.dumps({
            'frames': frames, 'source_frames': source_frames, 'cooked_period': period,
            'hard_stereo_steps': hard_steps, 'smoothed_stereo_steps': smooth_steps,
            'maximum_stereo_oracle_error': error,
        }, indent=2) + '\n')

    def publication_fixture(self):
        info=self.import_clip([-.5,0,.5]);self.result(self.requests([self.room(False)])[0])
        package=Path(str(self.world)+'.assets')/(self.asset+'.paudio')
        original=package.read_bytes();self.assertEqual(hashlib.sha256(original).hexdigest(),self.asset)
        return info,package,original
    def publication_attempt(self,expected=None):
        # A single native owner observes both sides, including its history. Exact
        # persisted bytes additionally cover receipts and the prior generation.
        paths=[Path(str(self.world)+suffix) for suffix in ('','.previous','.pending','.previous.pending')]
        before={str(p):p.read_bytes() if p.exists() else None for p in paths}
        responses=self.requests([rpc('world.inspect',{}),rpc('world.history',{}),
            rpc('asset.audio.import',{'source':native(self.directory/'original.wav')}),
            rpc('world.inspect',{}),rpc('world.history',{})])
        self.assertEqual(self.result(responses[0]),self.result(responses[3]))
        self.assertEqual(self.result(responses[1]),self.result(responses[4]))
        self.assertEqual(before,{str(p):p.read_bytes() if p.exists() else None for p in paths})
        if expected is None:self.error(responses[2],-32050)
        else:self.assertEqual(self.result(responses[2]),expected)
    def publication_recovered(self,info,package,original):
        self.publication_attempt(info);self.assertEqual(package.read_bytes(),original)
        self.assertFalse(package.with_suffix('.pending').exists())
        self.assertEqual(self.result(self.requests([rpc('asset.audio.inspect',{'asset':self.asset})])[0]),info)
    def require_native_links(self):
        # WSL-created symlinks do not establish Windows reparse behavior.
        if args.windows_interop:self.skipTest('Link qualification requires Python native to the engine OS')
    def make_symlink(self,target,path,directory=False):
        try:path.symlink_to(target,target_is_directory=directory)
        except (OSError,NotImplementedError) as error:self.skipTest('OS symlink creation unavailable: '+str(error))

    def test_audio_publication_occupied_pending_and_retry(self):
        info,package,original=self.publication_fixture();package.unlink();pending=package.with_suffix('.pending')
        sentinel=b'Existing caller-owned staging bytes';pending.write_bytes(sentinel)
        self.publication_attempt();self.assertEqual(pending.read_bytes(),sentinel);self.assertFalse(package.exists())
        pending.unlink();self.publication_recovered(info,package,original)
        # A valid final package is idempotent even with an unrelated pending file.
        pending.write_bytes(sentinel);self.publication_attempt(info)
        self.assertEqual(pending.read_bytes(),sentinel);self.assertEqual(package.read_bytes(),original)
        pending.unlink()

    def test_audio_publication_preserves_nonempty_undo_history(self):
        info,package,original=self.publication_fixture();package.unlink();pending=package.with_suffix('.pending')
        pending.write_bytes(b'History-test staging blocker')
        replies=self.requests([transaction(1,[create(300,'History witness')]),rpc('world.inspect',{}),rpc('world.history',{}),
            rpc('asset.audio.import',{'source':native(self.directory/'original.wav')}),rpc('world.inspect',{}),
            rpc('world.history',{}),rpc('world.undo',{'request_id':uuid.uuid4().hex,'base_revision':2}),
            rpc('entity.get',{'id':uid(300)})])
        self.result(replies[0]);self.assertEqual(self.result(replies[2])['undo_count'],1)
        self.error(replies[3],-32050);self.assertEqual(self.result(replies[1]),self.result(replies[4]))
        self.assertEqual(self.result(replies[2]),self.result(replies[5]));self.result(replies[6]);self.error(replies[7],-32004)
        self.assertEqual(pending.read_bytes(),b'History-test staging blocker');self.assertFalse(package.exists())
        pending.unlink();self.publication_recovered(info,package,original)

    def test_audio_publication_directory_pending_and_retry(self):
        info,package,original=self.publication_fixture();package.unlink();pending=package.with_suffix('.pending')
        pending.mkdir();sentinel=pending/'keep.txt';sentinel.write_bytes(b'Owned directory member')
        self.publication_attempt();self.assertEqual(sentinel.read_bytes(),b'Owned directory member');self.assertFalse(package.exists())
        sentinel.unlink();pending.rmdir();self.publication_recovered(info,package,original)

    def test_audio_publication_hardlink_pending_and_retry(self):
        self.require_native_links();info,package,original=self.publication_fixture();package.unlink();pending=package.with_suffix('.pending')
        victim=self.directory/'hardlink-victim';victim.write_bytes(b'Hardlink victim bytes')
        try:os.link(victim,pending)
        except (OSError,NotImplementedError) as error:self.skipTest('OS hardlink creation unavailable: '+str(error))
        self.publication_attempt();self.assertEqual(victim.read_bytes(),b'Hardlink victim bytes')
        self.assertTrue(pending.samefile(victim));self.assertFalse(package.exists())
        pending.unlink();self.publication_recovered(info,package,original)

    def test_audio_publication_symlink_pending_and_retry(self):
        self.require_native_links();info,package,original=self.publication_fixture();package.unlink();pending=package.with_suffix('.pending')
        for dangling in (False,True):
            with self.subTest(dangling=dangling):
                victim=self.directory/('missing-victim' if dangling else 'symlink-victim')
                if not dangling:victim.write_bytes(b'Symlink victim bytes')
                self.make_symlink(victim,pending);target=os.readlink(pending)
                self.publication_attempt();self.assertTrue(pending.is_symlink());self.assertEqual(os.readlink(pending),target)
                if dangling:self.assertFalse(victim.exists())
                else:self.assertEqual(victim.read_bytes(),b'Symlink victim bytes')
                self.assertFalse(package.exists());pending.unlink()
        self.publication_recovered(info,package,original)

    def test_audio_publication_symlink_package_and_retry(self):
        self.require_native_links();info,package,original=self.publication_fixture();package.unlink()
        for dangling in (False,True):
            with self.subTest(dangling=dangling):
                victim=self.directory/('missing-package' if dangling else 'valid-package-target')
                if not dangling:victim.write_bytes(original)
                self.make_symlink(victim,package);target=os.readlink(package)
                self.publication_attempt();self.assertTrue(package.is_symlink());self.assertEqual(os.readlink(package),target)
                if dangling:self.assertFalse(victim.exists())
                else:self.assertEqual(victim.read_bytes(),original)
                self.assertFalse(package.with_suffix('.pending').exists());package.unlink()
        self.publication_recovered(info,package,original)

    def test_audio_publication_invalid_existing_package_and_retry(self):
        info,package,original=self.publication_fixture();sentinel=b'Existing invalid package bytes'
        package.write_bytes(sentinel);self.publication_attempt();self.assertEqual(package.read_bytes(),sentinel)
        self.assertFalse(package.with_suffix('.pending').exists());package.unlink()
        package.mkdir();member=package/'keep.txt';member.write_bytes(sentinel)
        self.publication_attempt();self.assertEqual(member.read_bytes(),sentinel)
        self.assertFalse(package.with_suffix('.pending').exists());member.unlink();package.rmdir()
        self.publication_recovered(info,package,original)

    def test_audio_publication_linked_store_and_retry(self):
        self.require_native_links();info,package,original=self.publication_fixture();store=package.parent
        probe=self.directory/'symlink-capability';self.make_symlink(store,probe,True);probe.unlink()
        retained=self.directory/'retained-assets';keep=store/'keep.txt';keep.write_bytes(b'Owned store sentinel')
        for existing_package in (True,False):
            with self.subTest(existing_package=existing_package):
                if not existing_package:package.unlink()
                store.rename(retained);self.make_symlink(retained,store,True)
                self.publication_attempt();self.assertTrue(store.is_symlink())
                self.assertEqual((retained/'keep.txt').read_bytes(),b'Owned store sentinel')
                self.assertEqual(sorted(p.name for p in retained.iterdir()),sorted(['keep.txt']+([package.name] if existing_package else [])))
                if existing_package:self.assertEqual((retained/package.name).read_bytes(),original)
                else:self.assertFalse((retained/package.name).exists())
                store.unlink();retained.rename(store);self.publication_recovered(info,package,original)
                self.assertEqual(keep.read_bytes(),b'Owned store sentinel')

    @unittest.skipUnless(os.name=='nt','Native Windows junction qualification only')
    def test_audio_publication_junction_store_and_retry(self):
        info,package,original=self.publication_fixture();store=package.parent
        retained=self.directory/'junction-target';keep=store/'keep.txt';keep.write_bytes(b'Owned junction sentinel')
        for existing_package in (True,False):
            with self.subTest(existing_package=existing_package):
                if not existing_package:package.unlink()
                store.rename(retained)
                created=subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(store),str(retained)],capture_output=True,text=True,timeout=10)
                EVIDENCE.append({'test':self._testMethodName,'existing_package':existing_package,'junction_creation':{'returncode':created.returncode,'stdout':created.stdout,'stderr':created.stderr}})
                if created.returncode!=0:
                    retained.rename(store)
                    self.skipTest('Windows junction creation unavailable: '+created.stderr)
                self.publication_attempt();self.assertEqual((retained/'keep.txt').read_bytes(),b'Owned junction sentinel')
                self.assertEqual(sorted(p.name for p in retained.iterdir()),sorted(['keep.txt']+([package.name] if existing_package else [])))
                if existing_package:self.assertEqual((retained/package.name).read_bytes(),original)
                else:self.assertFalse((retained/package.name).exists())
                # rmdir removes only this owned junction, not its target directory.
                os.rmdir(store);retained.rename(store);self.publication_recovered(info,package,original)
                self.assertEqual(keep.read_bytes(),b'Owned junction sentinel')

    def test_wav_validation_and_pcm16(self):
        good=self.directory/'pcm16.wav';good.write_bytes(wave([-32768,0,32767],kind=1))
        r=self.requests([rpc('asset.audio.import',{'source':native(good)})]);self.assertEqual(self.result(r[0])['frames'],3)
        malformed=[wave([float('nan')]),wave([float('inf')]),wave([1.01]),wave([0],rate=44100),wave([0,0],channels=2),wave([]),wave([0])[:-1],b'not a wave']
        requests=[]
        for i,b in enumerate(malformed):
            path=self.directory/f'bad-{i}.wav';path.write_bytes(b);requests.append(rpc('asset.audio.import',{'source':native(path)}))
        for r in self.requests(requests):self.error(r,-32050)

    def test_authoring_schema_preview_and_validation(self):
        self.import_clip();r=self.requests([rpc('world.describe',{}),self.room(False),transaction(1,[component(101,'AudioEmitter',emitter(self.asset,.25))],True),rpc('entity.get',{'id':uid(101),'component':'AudioEmitter'}),transaction(1,[component(100,'AcousticMaterial',material())]),transaction(1,[component(101,'AudioEmitter',emitter(self.asset,5))])])
        self.assertIn('world.audio.capture',self.result(r[0])['methods']);self.result(r[1]);self.assertFalse(self.result(r[2])['committed']);self.assertEqual(self.result(r[3])['value']['gain'],1);self.error(r[4],-32602);self.error(r[5],-32602)
        if not CAPS['audio_capture']:self.error(self.requests([self.inspect()])[0],-32003)

    @staticmethod
    def buses(values):
        return {'op': 'audio.buses.set', 'buses': values}

    def test_audio_bus_admission_and_history(self):
        self.import_clip()
        catalog = {'effects': .25, 'ambience': .5}
        route = component(101, 'AudioEmitter', dict(emitter(self.asset), bus='effects'))
        dormant_route = component(101, 'AudioEmitter', dict(emitter(self.asset, enabled=False), bus='missing'))
        invalid = [{}, [], {'Effects': 1}, {'a'*33: 1}, {'effects': True}, {'effects': 1.01},
                   {'effects': -.01}, {f'bus{i}': 1 for i in range(17)}]
        invalid_edits = [transaction(1, [self.buses(values)]) for values in invalid]
        replies = iter(self.requests([rpc('world.describe', {}), self.room(False),
            *invalid_edits, transaction(1, [route]), transaction(1, [self.buses(catalog), dormant_route]),
            transaction(1, [route, self.buses(catalog)], True), rpc('world.inspect', {}),
            transaction(1, [route, self.buses(catalog)]), transaction(2, [self.buses(None)]),
            transaction(2, [self.buses({'ambience': 1})]),
            rpc('world.undo', {'base_revision': 2, 'request_id': uid(700)}), rpc('world.inspect', {}),
            rpc('world.redo', {'base_revision': 3, 'request_id': uid(701)}), rpc('world.inspect', {})]))
        description = self.result(next(replies))
        self.assertEqual(description['audio_buses']['catalog']['maxProperties'], 16)
        self.result(next(replies))
        for _ in range(len(invalid)+2):
            self.error(next(replies), -32602)
        self.assertFalse(self.result(next(replies))['committed'])
        self.assertNotIn('audio_buses', self.result(next(replies)))
        self.assertEqual(self.result(next(replies))['changed_world_fields'], ['audio_buses'])
        self.error(next(replies), -32602)
        self.error(next(replies), -32602)
        self.assertEqual(self.result(next(replies))['changed_world_fields'], ['audio_buses'])
        self.assertNotIn('audio_buses', self.result(next(replies)))
        self.assertEqual(self.result(next(replies))['changed_world_fields'], ['audio_buses'])
        self.assertEqual(self.result(next(replies))['audio_buses'], catalog)

    @unittest.skipUnless(CAPS['audio_capture'] and CAPS['simulation'], 'Requires native simulation and Steam Audio')
    def test_audio_bus_signal_and_frozen_save_continuation(self):
        # Isolated captures are independent references for each path. The test
        # computes the expected mix externally, including an unrouted emitter.
        ids = (101, 102, 103)
        gains = (.5, .75, 1.)
        event_gains = (.5, .25, .75)
        names = ('effects', 'ambience', None)
        bus_gains = (.25, .5, 1.)
        assets = [self.import_clip([.15*math.sin(2*math.pi*f*i/48000) for i in range(4800)])['asset']
                  for f in (197, 523, 1117)]
        def sources(enabled, routed=False):
            values = [emitter(asset, gain, enabled=entity in enabled)
                      for asset, gain, entity in zip(assets, gains, ids)]
            for value, name in zip(values, names):
                if routed and name is not None:
                    value['bus'] = name
            return [component(entity, 'AudioEmitter', value) for entity, value in zip(ids, values)]
        def start(revision, session_id):
            return rpc('runtime.start', {'session_id': session_id, 'revision': revision})
        sounds = [{'op': 'play', 'emitter': uid(entity), 'gain': gain}
                  for entity, gain in zip(ids, event_gains)]
        def record(name, session_id, events):
            request = self.replay_audio(name, 0, [{'ticks': 12, 'sounds': events}])
            request['params']['session_id'] = session_id
            return request
        def assert_mix(actual, references, multipliers):
            expected = [sum(sample*gain for sample, gain in zip(samples, multipliers))
                        for samples in zip(*references)]
            self.assertEqual(len(actual), len(expected))
            self.assertLess(max(abs(got-want) for got, want in zip(actual, expected)), 1e-6)
        reqs = [transaction(0, [create(100, 'Listener')] +
            [op for entity, x in zip(ids, (-1, 0, 1))
             for op in (create(entity, f'Source {entity}'), transform(entity, (x, 0, -2)))])]
        for rev, (entity, sound) in enumerate(zip(ids, sounds), start=2):
            session_id = uid(900+rev)
            reqs += [transaction(rev-1, sources([entity])), self.capture(f'solo-{entity}', rev, 9600),
                start(rev, session_id), record(f'stream-{entity}', session_id, [sound]),
                rpc('runtime.stop', {'session_id': session_id})]
        live_sources = self.inspect(6, live=True)
        live_voices = self.voices(12)
        muted_session = uid(906)
        muted_voices = self.voices(12)
        muted_voices['params']['session_id'] = muted_session
        reqs += [transaction(4, sources(ids, True) + [self.buses(dict(zip(names[:2], bus_gains[:2])))]),
            self.capture('routed', 5, 9600), start(5, uid(900)),
            transaction(5, [self.buses({'effects': 0, 'ambience': 0})]),
            self.capture('muted', 6, 9600), live_sources,
            record('routed-stream', uid(900), sounds), live_voices]
        save_root = self.directory/'saves'
        save_root.mkdir()
        configure = rpc('save.configure', {'request_id': uid(710), 'expected_generation': 0, 'root': native(save_root)})
        write = rpc('save.write', {'request_id': uid(711), 'configuration_generation': 1,
            'slot': 'routed', 'expected_generation': 0, 'session_id': uid(900), 'expected_tick': 12,
            'expected_gameplay_revision': 0, 'expected_structure_revision': 0})
        reqs += [configure, write, self.replay_audio('continued', 12, [{'ticks': 12}]),
            rpc('runtime.stop', {'session_id': uid(900)}), start(6, muted_session),
            record('muted-stream', muted_session, sounds), muted_voices]
        replies = [self.result(reply) for reply in self.requests(reqs)]
        for request, result in zip(reqs, replies):
            if request['method'] == 'runtime.audio.replay':
                self.assertTrue(result['success'], result)
        def captured(name):
            return pcm(self.directory/(name+'.wav'))
        for entity in ids:
            self.assertGreater(rms(captured(f'solo-{entity}')), 1e-4)
            self.assertGreater(rms(captured(f'stream-{entity}')), 1e-4)
        assert_mix(captured('routed'), [captured(f'solo-{entity}') for entity in ids], bus_gains)
        self.assert_pcm_equal(captured('muted'), captured('solo-103'), 'muted buses and unrouted solo')
        self.assert_pcm_equal(captured('muted-stream'), captured('stream-103'), 'muted buses and unrouted continuous solo')
        assert_mix(captured('routed-stream'), [captured(f'stream-{entity}') for entity in ids], bus_gains)
        routed_sources = replies[reqs.index(live_sources)]['sources']
        prior = replies[reqs.index(live_voices)]['voices']
        muted_state = replies[reqs.index(muted_voices)]
        self.assertEqual(muted_state['emitting'], 3)
        self.assertEqual([voice['effective_gain'] for voice in muted_state['voices'][:2]], [0,0])
        self.assertEqual([voice['clip_frame'] for voice in muted_state['voices']],
                         [voice['clip_frame'] for voice in prior])
        for i, name in enumerate(names):
            if name is None:
                for key in ('bus', 'bus_gain', 'effective_gain'):
                    self.assertNotIn(key, prior[i]);self.assertNotIn(key, routed_sources[i])
                continue
            self.assertEqual(prior[i]['bus'], name)
            self.assertEqual(prior[i]['bus_gain'], bus_gains[i])
            self.assertEqual(prior[i]['effective_gain'], gains[i]*event_gains[i]*bus_gains[i])
            self.assertEqual(routed_sources[i]['effective_gain'], gains[i]*bus_gains[i])
        load = rpc('save.load', {'request_id': uid(712), 'configuration_generation': 1, 'slot': 'routed',
            'expected_generation': 1, 'revision': 6, 'expected_session_id': None, 'expected_tick': None,
            'expected_gameplay_revision': None, 'expected_structure_revision': None, 'new_session_id': uid(900)})
        fresh = [self.result(reply) for reply in self.requests([configure, load, self.voices(12),
            self.capture('restored', live=True, tick=12, frames=9600),
            rpc('save.write', {'request_id': uid(713), 'configuration_generation': 1, 'slot': 'routed',
                'expected_generation': 1, 'session_id': uid(900), 'expected_tick': 12,
                'expected_gameplay_revision': 0, 'expected_structure_revision': 0}),
            self.replay_audio('restored-continued', 12, [{'ticks': 12}])])]
        self.assertEqual(fresh[2]['voices'], prior)
        self.assert_pcm_equal(captured('restored'), captured('routed'), 'restored and original frozen mix')
        self.assertEqual(fresh[-2]['sha256'], replies[reqs.index(write)]['sha256'])
        self.assertTrue(fresh[-1]['success'], fresh[-1])
        self.assertGreater(rms(captured('continued')), 1e-4)
        self.assert_pcm_equal(captured('restored-continued'), captured('continued'), 'restored and original continuous mix')

    @unittest.skipUnless(CAPS['audio_capture'],'Optional Steam Audio not built')
    def test_stationary_endpoints_door_opening_and_material_filter(self):
        self.import_clip()
        r=self.requests([self.room(),self.capture('closed'),transaction(1,[transform(2,[2.2,1.5,-3],scale=[2,3,.4])]),self.capture('open',2),self.capture('repeat',2),transaction(2,[component(101,'AudioEmitter',emitter(self.asset,.25))]),self.capture('quiet',3),self.inspect(1)])
        self.result(r[0]);closed=self.result(r[1]);opened=self.result(r[3]);self.result(r[4]);self.result(r[6]);self.error(r[7],-32009)
        a,b=closed['sources'][0],opened['sources'][0];self.assertEqual(a['source_position'],b['source_position']);self.assertEqual(a['listener_position'],b['listener_position']);self.assertEqual(a['direct_visibility'],0);self.assertEqual(b['direct_visibility'],1)
        self.assertLess(a['transmission'][2],a['transmission'][0]);self.assertEqual(closed['triangles'],12)
        blocked=pcm(self.directory/'closed.wav');clear=pcm(self.directory/'open.wav');quiet=pcm(self.directory/'quiet.wav')
        self.assertGreater(rms(clear[4096:]),rms(blocked[4096:])*2);self.assert_pcm_equal(clear,pcm(self.directory/'repeat.wav'),'repeated open-door capture');self.assertAlmostEqual(rms(quiet)/rms(clear),.25,places=5)
        def band(values,f):
            # Integer periods after filter startup; independent frequency measurement.
            left=values[2*4800:2*14400:2];return abs(sum(x*complex(math.cos(2*math.pi*f*i/48000),math.sin(2*math.pi*f*i/48000)) for i,x in enumerate(left)))
        low=band(blocked,200)/band(clear,200);high=band(blocked,6000)/band(clear,6000);self.assertLess(high,low*.5)

    @unittest.skipUnless(CAPS['audio_capture'] and CAPS['simulation'],'Audio and simulation required')
    def test_runtime_geometry_is_current_and_authoring_is_frozen(self):
        self.import_clip();session={'session_id':uid(900)}
        r=self.requests([self.room(),rpc('runtime.start',{**session,'revision':1}),self.capture('runtime-closed',live=True),transaction(1,[component(2,'AcousticMaterial',material(enabled=False))]),self.inspect(live=True),rpc('runtime.step',{**session,'request_id':uid(1000),'expected_tick':0,'ticks':120,'motions':[{'entity':uid(2),'position':[2.2,1.5,-3],'rotation':[0,0,0,1],'duration_ticks':120}]}),self.capture('runtime-open',live=True,tick=120),rpc('runtime.inspect',session),self.inspect(live=True,tick=0),self.inspect(2)])
        for i in [0,1,2,3,4,5,6,7,9]:self.result(r[i])
        self.assertEqual(self.result(r[4])['sources'][0]['direct_visibility'],0);self.assertEqual(self.result(r[6])['sources'][0]['direct_visibility'],1)
        self.assertEqual(self.result(r[6])['revision'],1);self.assertEqual(self.result(r[7])['tick'],120);self.error(r[8],-32009);self.assertEqual(self.result(r[9])['triangles'],0)
        self.assertGreater(rms(pcm(self.directory/'runtime-open.wav')),rms(pcm(self.directory/'runtime-closed.wav'))*2)

    @unittest.skipUnless(CAPS['audio_capture'],'Optional Steam Audio not built')
    def test_distance_delay_elevation_and_listener_orientation(self):
        self.import_clip([.5]+[0]*255)
        r=self.requests([self.room(False,source=(0,0,-343),listener=(0,0,0),loop=False),self.capture('distant',frames=60000),transaction(1,[transform(101,[2,2,-2])]),self.capture('above',2,frames=4096),transaction(2,[transform(101,[2,-2,-2])]),self.capture('below',3,frames=4096),transaction(3,[transform(101,[-2,-2,-2])]),self.capture('left',4,frames=4096),transaction(4,[transform(100,[0,0,0],rotation=[0,1,0,0])]),self.capture('turned',5,frames=4096)])
        for item in r:self.result(item)
        self.assertEqual(self.result(r[1])['sources'][0]['propagation_delay_samples'],48000);distant=pcm(self.directory/'distant.wav');self.assertTrue(all(v==0 for v in distant[:96000]));self.assertGreater(rms(distant[96000:]),1e-7)
        above=pcm(self.directory/'above.wav');below=pcm(self.directory/'below.wav');left=pcm(self.directory/'left.wav');turned=pcm(self.directory/'turned.wav')
        self.assertNotEqual(above,below);self.assertGreater(rms(below[1::2]),rms(below[::2]));self.assertGreater(rms(left[::2]),rms(left[1::2]));self.assertGreater(rms(turned[1::2]),rms(turned[::2]))

    @unittest.skipUnless(CAPS['audio_capture'],'Optional Steam Audio not built')
    def test_audio_observation_ignores_unrelated_graphics_assets(self):
        self.import_clip();room=self.room(False);room['params']['ops'] += [create(200,'Uncooked visual placeholder'),component(200,'StaticMesh',{'asset':'a'*64,'primitive':0,'visible':True}),component(200,'PbrTextures',{'base_color':{'asset':'b'*64}})]
        r=self.requests([room,self.capture('without-render-assets')])
        for item in r:self.result(item)
        self.assertEqual(self.result(r[1])['triangles'],0);self.assertGreater(rms(pcm(self.directory/'without-render-assets.wav')),0)

    @unittest.skipUnless(CAPS['audio_capture'] and CAPS['managed_gameplay'] and args.hostfxr and args.bridge and args.game,'Explicit CoreCLR bridge/game paths required')
    def test_CSharp_use_changes_native_audio_path(self):
        self.import_clip();fixture=json.loads((ROOT/'examples/interaction-room.jsonl').read_text());session={'session_id':uid(900)}
        sound=transaction(1,[component(2,'AcousticMaterial',material()),create(300,'Sound beyond the door'),transform(300,[0,1.5,-6]),component(300,'AudioEmitter',emitter(self.asset))])
        config={**session,'request_id':uid(4000),'expected_tick':0,'expected_revision':0,'hostfxr':native(args.hostfxr),'bridge':native(args.bridge),'assembly':native(args.game),'type':'Poima.Examples.DoorGame','values':{'UseDistance':10}}
        def step(tick,use=False):return rpc('runtime.step',{**session,'request_id':uuid.uuid4().hex,'expected_tick':tick,'ticks':120,'inputs':[{'entity':uid(100),'use':use}]})
        def capture(name,tick):return rpc('runtime.audio.capture',{**session,'tick':tick,'listener':uid(101),'frames':24000,'path':native(self.directory/(name+'.wav'))})
        r=self.requests([fixture,sound,rpc('runtime.start',{**session,'revision':2}),rpc('runtime.gameplay.load',config),step(0),capture('CSharp-closed',120),step(120,True),capture('CSharp-open',240),rpc('runtime.gameplay.inspect',session)])
        for item in r:self.result(item)
        closed=self.result(r[5])['sources'][0];opened=self.result(r[7])['sources'][0]
        self.assertEqual(closed['source_position'],opened['source_position']);self.assertEqual(closed['listener_position'],opened['listener_position']);self.assertEqual(closed['direct_visibility'],0);self.assertEqual(opened['direct_visibility'],1)
        self.assertEqual(self.result(r[8])['module']['values']['Activations'],1)
        self.assertGreater(rms(pcm(self.directory/'CSharp-open.wav')),rms(pcm(self.directory/'CSharp-closed.wav'))*2)

    @unittest.skipUnless(CAPS['audio_capture'],'Optional Steam Audio not built')
    def test_imported_mesh_geometry_and_scaled_source(self):
        from gltf_fixture import sphere,glb
        self.import_clip();path=self.directory/'sphere.glb';path.write_bytes(glb(*sphere(6,12)))
        model=self.result(self.requests([rpc('asset.import',{'source':native(path)})])[0])['asset']
        room=self.room(False);room['params']['ops'] += [create(2,'Acoustic imported mesh'),transform(2,[0,1.5,-3]),component(2,'StaticMesh',{'asset':model,'primitive':0,'visible':False}),component(2,'AcousticMaterial',material()),transform(101,[0,1.5,-6],scale=[2,3,4])]
        r=self.requests([room,self.inspect(),transaction(1,[{'op':'component.remove','id':uid(2),'type':'AcousticMaterial'}]),self.inspect(2)])
        for item in r:self.result(item)
        self.assertEqual(self.result(r[1])['triangles'],120);self.assertEqual(self.result(r[1])['sources'][0]['direct_visibility'],0);self.assertEqual(self.result(r[3])['sources'][0]['direct_visibility'],1)
        self.assertEqual(self.result(r[1])['geometry'][0]['shape'],'static_mesh')

    @unittest.skipUnless(CAPS['audio_capture'],'Optional Steam Audio not built')
    def test_mix_linearity_disabled_geometry_and_capture_protection(self):
        self.import_clip();r=self.requests([self.room(),transaction(1,[component(2,'AcousticMaterial',material(enabled=False))]),self.capture('single',2),transaction(2,[create(102,'Second emitter'),transform(102,[0,1.5,-6]),component(102,'AudioEmitter',emitter(self.asset))]),self.capture('double',3),transaction(3,[component(102,'AudioEmitter',emitter(self.asset,enabled=False))]),self.capture('one-again',4),self.capture('single',4)])
        for item in r[:-1]:self.result(item)
        self.error(r[-1],-32602);self.assertEqual(self.result(r[2])['triangles'],0)
        single=pcm(self.directory/'single.wav');double=pcm(self.directory/'double.wav');self.assert_pcm_equal(single,pcm(self.directory/'one-again.wav'),'single source before and after disabling the other source');self.assertLess(max(abs(b-2*a) for a,b in zip(single,double)),1e-7)
        bad=self.capture('bad',4);bad['params']['path']=native(self.world)
        asset_path=next(self.directory.rglob(self.asset+'.paudio'));reserved=self.capture('bad',4);reserved['params']['path']=native(asset_path.parent/'new.wav')
        r=self.requests([bad,reserved]);self.error(r[0],-32602);self.error(r[1],-32602)

    def start(self):return rpc('runtime.start',{'session_id':uid(900),'revision':1})
    def voices(self,tick,**kwargs):return rpc('runtime.audio.voices',{'session_id':uid(900),'tick':tick,**kwargs})
    def step_sound(self,tick,ticks=1,sounds=None):return rpc('runtime.step',{'session_id':uid(900),'request_id':uuid.uuid4().hex,'expected_tick':tick,'ticks':ticks,'sounds':sounds or []})
    def replay_audio(self,name,tick,sequence):return rpc('runtime.audio.replay',{'session_id':uid(900),'request_id':uuid.uuid4().hex,'expected_tick':tick,'listener':uid(100),'path':native(self.directory/(name+'.wav')),'sequence':sequence})
    @staticmethod
    def play_sound(gain=1):return {'op':'play','emitter':uid(101),'gain':gain}

    @unittest.skipUnless(CAPS['simulation'],'Native simulation not built')
    def test_sound_transactions_receipts_history_and_validation(self):
        self.import_clip();play=self.step_sound(0,sounds=[self.play_sound()])
        failed=self.step_sound(1,sounds=[{'op':'stop','voice':1},self.play_sound(),{'op':'play','emitter':uid(999)}])
        r=self.requests([self.room(False),self.start(),play,play,self.voices(1),failed,self.voices(1),self.step_sound(1,sounds=[self.play_sound(.5)]),self.voices(2),self.step_sound(2,sounds=[{'op':'stop','voice':1}]),self.voices(3,limit=1),self.voices(3,after=1),self.voices(2)])
        for i in [0,1,2,3,4,6,7,8,9,10,11]:self.result(r[i])
        self.assertTrue(self.result(r[3])['replayed']);self.assertEqual(self.result(r[2])['sound_events'],{'first_voice':1,'next_voice':2})
        self.error(r[5],-32040);self.assertEqual(self.result(r[4]),self.result(r[6]));self.assertEqual(self.result(r[8])['next_voice'],3)
        self.assertTrue(self.result(r[10])['has_more']);self.assertFalse(self.result(r[10])['voices'][0]['emitting']);self.assertEqual(self.result(r[11])['voices'][0]['voice'],2);self.error(r[12],-32009)
        # Native events work without Steam Audio. Finished history is bounded;
        # monotonic IDs cannot accidentally stop a new voice after eviction.
        self.directory=self.directory/'history';self.directory.mkdir();self.world=self.directory/'world.json';self.import_clip([.1])
        requests=[self.room(False,loop=False),self.start()]+[self.step_sound(i,sounds=[self.play_sound()]) for i in range(260)]+[self.voices(260,limit=256),self.step_sound(260,sounds=[{'op':'stop','voice':1}]),self.voices(260)]
        r=self.requests(requests);state=self.result(r[-3]);self.assertEqual((state['retained'],state['emitting'],state['next_voice']),(256,0,261));self.assertEqual(state['voices'][0]['voice'],5);self.error(r[-2],-32040);self.assertEqual(self.result(r[-1])['next_voice'],261)

    @unittest.skipUnless(CAPS['simulation'],'Native simulation not built')
    def test_sound_voice_budget_and_invalid_commands(self):
        self.import_clip();r=self.requests([self.room(False),self.start(),self.step_sound(0,sounds=[self.play_sound()]*64),self.step_sound(1,sounds=[self.play_sound()]),self.voices(1),self.step_sound(1,sounds=[{'op':'stop','voice':1},self.play_sound()]),self.voices(2),self.step_sound(2,sounds=[self.play_sound(5)]),self.step_sound(2,sounds=[{'op':'stop','voice':0}]),self.step_sound(2,sounds=[{'op':'play','emitter':uid(101),'voice':1}])])
        self.result(r[2]);self.error(r[3],-32040);self.assertEqual(self.result(r[4])['emitting'],64);self.result(r[5]);self.assertEqual(self.result(r[6])['next_voice'],66)
        for item in r[-3:]:self.error(item,-32602)

    @unittest.skipUnless(CAPS['simulation'] and CAPS['audio_capture'],'Native audio/simulation not built')
    def test_stream_short_event_onset_oneshot_and_retry(self):
        # A 128-sample clip is shorter than one 800-sample simulation tick.
        self.import_clip([.3*math.sin(2*math.pi*1000*i/48000) for i in range(128)])
        record=self.replay_audio('short',0,[{'ticks':2},{'ticks':28,'sounds':[self.play_sound()]}])
        r=self.requests([self.room(False,source=(0,1.5,1),loop=False),self.start(),record,record,self.voices(30)])
        info=self.result(r[2]);self.assertTrue(info['success'],info);self.assertEqual(info['capture']['frames'],24000);self.assertEqual(info['stream']['voices_started'],1);self.assertEqual(info['stream']['path_updates'],1);self.assertTrue(self.result(r[3])['replayed']);self.assertEqual(self.result(r[4])['emitting'],0)
        samples=pcm(self.directory/'short.wav');onset=1600+round(48000/343)
        self.assertTrue(all(v==0 for v in samples[:onset*2]));self.assertGreater(rms(samples[onset*2:4000*2]),1e-4);self.assertLess(max(abs(v) for v in samples[8000*2:]),1e-7)

    @unittest.skipUnless(CAPS['simulation'] and CAPS['audio_capture'],'Native audio/simulation not built')
    def test_stream_delayed_finished_voice_survives_attachment(self):
        self.import_clip([.3*math.sin(2*math.pi*1000*i/48000) for i in range(128)])
        r=self.requests([self.room(False,source=(0,1.5,-341),loop=False),self.start(),self.step_sound(0,30,[self.play_sound()]),self.voices(30),self.replay_audio('arrival',30,[{'ticks':60}])])
        for item in r:self.result(item)
        self.assertEqual(self.result(r[3])['emitting'],0);self.assertTrue(self.result(r[4])['success'],r[4])
        samples=pcm(self.directory/'arrival.wav');self.assertEqual(len(samples),96000)
        self.assertTrue(all(v==0 for v in samples[:48000]));self.assertGreater(rms(samples[48000:52000]),1e-6);self.assertLess(max(abs(v) for v in samples[80000:]),1e-7)

    @unittest.skipUnless(CAPS['simulation'] and CAPS['audio_capture'],'Native audio/simulation not built')
    def test_stream_phase_gain_stop_and_midgame_attach(self):
        self.import_clip([.2*math.sin(2*math.pi*733*i/48000) for i in range(48000)])
        record=self.replay_audio('full',0,[{'ticks':60,'sounds':[self.play_sound()]}])
        restart=rpc('runtime.stop',{'session_id':uid(900)})
        requests=json.loads(json.dumps([self.room(False,source=(0,1.5,1)),self.start(),record,restart,self.start(),self.replay_audio('half',0,[{'ticks':60,'sounds':[self.play_sound(.5)]}]),restart,self.start(),self.step_sound(0,10,[self.play_sound()]),self.replay_audio('attach',10,[{'ticks':20},{'ticks':30,'sounds':[{'op':'stop','voice':1}]}])]))
        session=899
        for request in requests:
            if request["method"]=="runtime.start":session+=1
            if "session_id" in request["params"]:request["params"]["session_id"]=uid(session)
        r=self.requests(requests)
        for item in r:self.result(item)
        full=pcm(self.directory/'full.wav');half=pcm(self.directory/'half.wav');attached=pcm(self.directory/'attach.wav')
        self.assertLess(max(abs(a*.5-b) for a,b in zip(full,half)),1e-7)
        # Compare a continuous reference well after new HRTF filter warm-up.
        self.assertLess(max(abs(a-b) for a,b in zip(full[10000*2:20000*2],attached[2000*2:12000*2])),2e-5)
        self.assertLess(max(abs(v) for v in attached[24000*2:]),1e-7)
        self.assertEqual(len(attached),50*800*2)

    @unittest.skipUnless(CAPS['simulation'] and CAPS['audio_capture'],'Native audio/simulation not built')
    def test_stream_moving_acoustics_and_partial_failure(self):
        self.import_clip();move={'entity':uid(2),'position':[3,1.5,-3],'rotation':[0,0,0,1],'duration_ticks':60}
        good=self.replay_audio('moving',0,[{'ticks':30,'sounds':[self.play_sound()]},{'ticks':60,'motions':[move]},{'ticks':30}])
        failed=self.replay_audio('failed',120,[{'ticks':2},{'ticks':2,'sounds':[{'op':'stop','voice':999}]}])
        r=self.requests([self.room(),self.start(),good,failed,failed,self.voices(122)])
        info=self.result(r[2]);self.assertTrue(info['success'],info);self.assertGreater(info['stream']['path_updates'],30)
        samples=pcm(self.directory/'moving.wav');closed=rms(samples[10000:40000]);opened=rms(samples[-40000:]);self.assertGreater(opened,closed*2)
        failure=self.result(r[3]);self.assertFalse(failure['success']);self.assertEqual(failure['tick'],122);self.assertIsNone(failure['capture']);self.assertFalse((self.directory/'failed.wav').exists());self.assertTrue(self.result(r[4])['replayed']);self.result(r[5])

    @unittest.skipUnless(CAPS['simulation'] and CAPS['audio_capture'] and args.sound_game and args.hostfxr and args.bridge,'Sound C# fixture/host/bridge not supplied')
    def test_csharp_sound_rollback_reload_stop_and_pcm(self):
        self.import_clip()
        def load(tick,revision,values):return rpc('runtime.gameplay.load',{'session_id':uid(900),'request_id':uuid.uuid4().hex,'expected_tick':tick,'expected_revision':revision,'hostfxr':native(args.hostfxr),'bridge':native(args.bridge),'assembly':native(args.sound_game),'type':'Poima.Tests.AudioProbe','values':values})
        def edit(tick,revision,values):return rpc('runtime.gameplay.edit',{'session_id':uid(900),'request_id':uuid.uuid4().hex,'expected_tick':tick,'expected_revision':revision,'values':values})
        r=self.requests([self.room(),self.start(),load(0,0,{'FailAt':3,'MoveDoor':1}),self.step_sound(0,5),rpc('runtime.entity',{'session_id':uid(900),'tick':0,'id':uid(2)}),self.voices(0),rpc('runtime.gameplay.inspect',{'session_id':uid(900)}),edit(0,1,{'FailAt':-1}),self.replay_audio('csharp',0,[{'ticks':10}]),load(10,2,{'StopAt':12,'FailAt':13}),self.step_sound(10,5),self.voices(10),edit(10,3,{'FailAt':-1}),self.replay_audio('stopped',10,[{'ticks':30}]),self.voices(40)])
        for item in r[:3]:self.result(item)
        self.error(r[3],-32040);self.assertEqual(self.result(r[4])['world_matrix'][12:15],[0,1.5,-3]);self.assertEqual(self.result(r[5])['next_voice'],1);self.assertEqual(self.result(r[6])['module']['values']['Voice'],'0')
        info=self.result(r[8]);self.assertTrue(info['success'],info);self.assertGreater(rms(pcm(self.directory/'csharp.wav')),1e-4)
        self.result(r[9]);self.error(r[10],-32040);state=self.result(r[11]);self.assertEqual((state['next_voice'],state['emitting']),(2,1));self.assertIsNone(state['voices'][0]['stop_sample'])
        self.assertTrue(self.result(r[13])['success']);self.assertEqual(self.result(r[14])['emitting'],0);samples=pcm(self.directory/'stopped.wav');self.assertGreater(rms(samples[:6000]),1e-4);self.assertLess(max(abs(v) for v in samples[12000:]),1e-7)

if __name__=='__main__':
    import sys
    selected=['AudioContract.'+name for name in dir(AudioContract) if name.startswith('test_audio_publication')] if args.publication_only else []
    result=unittest.main(argv=['audio_contract',*selected],verbosity=2,exit=False).result
    if args.evidence:
        images={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in SCRATCH.rglob('*.wav')}
        args.evidence.parent.mkdir(parents=True,exist_ok=True);args.evidence.write_text(json.dumps({'binary':BINARY,'binary_sha256':hashlib.sha256(Path(BINARY).read_bytes()).hexdigest(),'test_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'passed':result.wasSuccessful(),'scope':'publication_only' if args.publication_only else 'audio_contract','tests_run':result.testsRun,'skips':[(str(test),reason) for test,reason in result.skipped],'run':str(SCRATCH),'calls':EVIDENCE,'wave_files':images},indent=2)+'\n')
    sys.exit(0 if result.wasSuccessful() else 1)
