#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Author and exercise the compiled signal example on an existing native host."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from uuid import uuid4
import wave

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/python'))
from poima_client import WorldClient


def entity(number):
    return f'{number:032x}'


PLAYER, CAMERA = entity(2), entity(3)
SIGNAL, SCREEN, EMBERS, SPARKS, CHIME = map(entity, range(100, 105))
LABEL = entity(950)
VALUES = dict(Actor=PLAYER, Camera=CAMERA, Signal=SIGNAL, Embers=EMBERS, Sparks=SPARKS, Chime=CHIME)


def write_chime(path):
    # Two triangle partials with a 4 ms attack and a quadratic decay.
    # Integer synthesis produces the same small PCM file on either OS.
    frames = 9600
    pcm = bytearray()
    for sample in range(frames):
        tone = 0
        for hz, weight in ((660, 3), (1080, 2)):
            phase = (sample * hz + 12000) % 48000
            tone += weight * (24000 - 2 * abs(phase - 24000))
        attack = min(sample, 192)
        tail = frames - 1 - sample
        pcm.extend(struct.pack('<h', tone * attack * tail**2 // (20 * 192 * frames**2)))
    with wave.open(str(path), 'wb') as output:
        output.setparams((1, 2, 48000, 0, 'NONE', 'not compressed'))
        output.writeframes(pcm)


def shape(identifier, name, position, scale=(1, 1, 1), **components):
    yield dict(op='entity.create', id=identifier, name=name)
    components['Transform'] = dict(position=position, scale=scale, rotation=[0, 0, 0, 1])
    for kind, value in components.items():
        yield dict(op='component.set', id=identifier, type=kind, value=value)


def box(identifier, name, position, scale, color):
    body = dict(motion='static', half_extents=[.5]*3, mass=10, friction=.5, restitution=0)
    return list(shape(identifier, name, position, scale, BoxCollider=body,
                      MeshRenderer=dict(primitive='box', visible=True, albedo=color)))


def emitter(seed, color, size):
    return dict(spawn_space='local', simulation_space='world', seed=f'{seed:016x}',
                lifetime_ticks=28, size_m=size, linear_rgb=color, live_limit=24,
                emitting=False, offset_m=dict(minimum=[-.13, 0, -.05], maximum=[.13, .18, .05]),
                velocity_m_s=dict(minimum=[-.35, .30, -.15], maximum=[.35, .90, .15]))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_capture(path, frames):
    data = path.read_bytes()
    assert data[:4] == b'RIFF' and data[8:12] == b'WAVE', path
    assert struct.unpack_from('<I', data, 4)[0] == len(data) - 8, path
    chunks = {}
    cursor = 12
    while cursor < len(data):
        kind, size = struct.unpack_from('<4sI', data, cursor)
        begin = cursor + 8
        end = begin + size
        assert end <= len(data) and kind not in chunks, (path, kind)
        chunks[kind] = data[begin:end]
        cursor = end + (size % 2)
    assert cursor == len(data), path
    # WAVE_FORMAT_IEEE_FLOAT, stereo, 48 kHz, 32-bit samples.
    assert struct.unpack_from('<HHIIHH', chunks[b'fmt ']) == (3, 2, 48000, 384000, 8, 32), path
    samples = chunks[b'data']
    assert len(samples) == frames * 8, path
    peak = max(abs(sample) for (sample,) in struct.iter_unpack('<f', samples))
    return hashlib.sha256(data).hexdigest(), peak


class Exercise:
    def __init__(self, binary, descriptor, output, windows_interop):
        self.binary = binary
        self.descriptor = descriptor
        self.output = output
        self.project = output / 'project'
        self.world = self.project / 'world.json'
        self.saves = output / 'saves'
        self.windows_interop = windows_interop

    def native(self, path):
        if self.windows_interop:
            return subprocess.check_output(['wslpath', '-w', str(path)], text=True).strip()
        return str(path)

    def owner(self, name):
        return WorldClient.open(self.binary, self.native(self.world), trace_directory=self.output/name)

    def author(self):
        command = [str(self.binary), 'project', 'create', self.native(self.project), '--name', 'Trail Signal']
        creation = subprocess.run(command, check=True, capture_output=True)
        (self.output/'create.json').write_bytes(creation.stdout)
        write_chime(self.project/'signal-chime.wav')
        with self.owner('author') as client:
            clip = client.call('asset.audio.import', dict(source='signal-chime.wav'))
            ops = box(SIGNAL, 'Trail signal button', [0, 1.55, -1.5], [1.6, .5, .3], [.65, .28, .075])
            ops += box(SCREEN, 'Vision screen', [0, 1.56, -.66], [.24, .55, .16], [.12, .24, .29])
            ops.extend(shape(EMBERS, 'Amber embers', [-.15, 1.80, -1.36],
                             ParticleEmitter=emitter(412, [1, .22, .025], .08)))
            ops.extend(shape(SPARKS, 'Bright sparks', [.15, 1.81, -1.36],
                             ParticleEmitter=emitter(413, [1, .65, .12], .05)))
            ops.extend(shape(CHIME, 'Signal chime', [.20, 1.70, -1.30],
                             AudioEmitter=dict(asset=clip['asset'], gain=.65, loop=False, enabled=True)))
            ops.append(dict(op='ui.element.set', id=LABEL, element=dict(
                name='Signal objective', kind='label', parent=None, text='Use the trail signal.',
                visible=True, enabled=True, action=None)))
            revision = client.call('world.inspect')['revision']
            authored = client.call('world.transact', dict(base_revision=revision, request_id=uuid4().hex, ops=ops))
            self.revision = authored['revision']

    def start(self, client):
        client.call('save.configure', dict(request_id=uuid4().hex, expected_generation=0, root=self.native(self.saves)))
        client.call('runtime.start', dict(session_id=uuid4().hex, revision=self.revision))
        guard = self.status(client)
        client.call('runtime.gameplay.load_native', dict(
            session_id=guard['session_id'], expected_tick=0, expected_revision=0, request_id=uuid4().hex,
            descriptor=self.native(self.descriptor), expected_descriptor_sha256=digest(self.descriptor), values=VALUES))

    @staticmethod
    def status(client):
        reply = client.call('runtime.status')
        return dict(session_id=reply['session_id'], tick=reply['tick'])

    def step(self, client, ticks, move=None, *, use=False):
        guard = self.status(client)
        command = dict(session_id=guard['session_id'], expected_tick=guard['tick'], ticks=ticks, request_id=uuid4().hex)
        if move is not None:
            command['inputs'] = [dict(entity=PLAYER, move=move)]
        if use:
            command['inputs'] = [dict(entity=PLAYER, use=True)]
        return client.call('runtime.step', command)

    def hit(self, client, distance, *, ignoring=()):
        guard = self.status(client)
        camera = client.call('runtime.entity', dict(**guard, id=CAMERA))['world_matrix']
        hit = client.call('runtime.raycast', dict(**guard, origin=camera[12:15],
                          direction=[-v for v in camera[8:11]], distance=distance, ignore=[PLAYER, *ignoring]))['hit']
        return hit['entity'] if hit else None

    def use(self, client, name, ticks=4):
        guard = self.status(client)
        path = self.output/(name + '.wav')
        clip = client.call('runtime.audio.replay', dict(
            session_id=guard['session_id'], expected_tick=guard['tick'], request_id=uuid4().hex,
            listener=CAMERA, path=self.native(path), sequence=[dict(ticks=ticks, inputs=[dict(entity=PLAYER, use=True)])]))
        assert clip['success'] and path.is_file(), clip
        capture = clip['capture']
        assert capture['frames'] == 800 * ticks and capture['channels'] == 2 and capture['sample_rate'] == 48000, capture
        file_sha256, pcm_peak = read_capture(path, 800 * ticks)
        assert capture['sha256'] == file_sha256 and abs(pcm_peak - clip['stream']['peak']) < 1e-7, clip
        return clip, pcm_peak

    def observed(self, client):
        guard = self.status(client)
        gameplay = client.call('runtime.gameplay.inspect', guard)
        ui = client.call('runtime.ui.inspect', guard)
        particles = client.call('runtime.particles.inspect', guard)
        voices = client.call('runtime.audio.voices', guard)
        objective, = [element for element in ui['elements'] if element['id'] == LABEL]
        return dict(completed=gameplay['module']['values']['Completed'], ui=objective['text'],
                    counts=particles['counts'], particles=particles['particles'], sources=particles['sources'],
                    next_voice=voices['next_voice'], voices=voices['voices'])

    def rejected(self, client, name):
        result, pcm_peak = self.use(client, name)
        after = self.observed(client)
        assert (after['completed'], after['ui'], after['counts']['spawned'], after['next_voice']) == (
            0, 'Use the trail signal.', 0, 1), after
        assert result['stream']['voices_started'] == result['stream']['peak'] == pcm_peak == 0, result
        return result

    def repeat(self, client, name):
        self.step(client, 1)
        assert self.hit(client, 2) == SIGNAL
        immediate = self.step(client, 1, use=True)
        assert immediate['sound_events'] == dict(first_voice=2, next_voice=2), immediate
        still_active = self.observed(client)
        assert still_active['counts']['spawned'] == still_active['counts']['live'] == 18, still_active

        # Re-observe with the first voice and particles drained. A new capture
        # cannot mistake their already-committed tails for a fresh invocation.
        self.step(client, 50)
        assert self.hit(client, 2) == SIGNAL
        result, pcm_peak = self.use(client, name)
        after = self.observed(client)
        assert (after['completed'], after['ui'], after['counts']['spawned'], after['counts']['live'],
                after['next_voice']) == (1, 'Signal sent.', 18, 0, 2), after
        assert result['stream']['voices_started'] == result['stream']['peak'] == pcm_peak == 0, result
        return after

    def run(self):
        module = json.loads(self.descriptor.read_bytes())
        assert module['identity'] == 'poima.example.signal-feedback', module
        assert module['minimum_services_bytes'] == 536 and 'particle_burst_v1' in module['required_features'], module
        self.output.mkdir()
        self.saves.mkdir()
        self.author()
        with self.owner('first') as client:
            self.start(client)
            self.step(client, 40)
            self.step(client, 9, [1, 0])
            assert self.hit(client, 2) is None and self.hit(client, 5) == SIGNAL
            out_of_range = self.rejected(client, 'out-of-range')
            self.step(client, 9, [-1, 0])
            self.step(client, 30, [0, 1])
            assert self.hit(client, 2) == SCREEN and self.hit(client, 2, ignoring=[SCREEN]) == SIGNAL
            occluded = self.rejected(client, 'occluded')
            self.step(client, 9, [1, 0])
            assert self.hit(client, 2) == SIGNAL
            audio, pcm_peak = self.use(client, 'accepted')
            assert audio['stream']['voices_started'] == 1 and 0 < pcm_peak < 1, audio
            accepted = self.observed(client)
            assert (accepted['completed'], accepted['ui'], accepted['counts']['spawned'],
                    accepted['counts']['live'], accepted['next_voice']) == (1, 'Signal sent.', 18, 18, 2), accepted
            sources = {source['entity']: source['id'] for source in accepted['sources']}
            for source, count in [(EMBERS, 12), (SPARKS, 6)]:
                assert sum(p['emitter'] == sources[source] for p in accepted['particles']) == count, accepted
            assert len(accepted['voices']) == 1 and accepted['voices'][0]['emitter'] == CHIME, accepted
            guard = self.status(client)
            gameplay = client.call('runtime.gameplay.inspect', guard)
            ui = client.call('runtime.ui.inspect', guard)
            checkpoint = client.call('save.write', dict(request_id=uuid4().hex, configuration_generation=1,
                slot='completed', expected_generation=0, session_id=guard['session_id'], expected_tick=guard['tick'],
                expected_gameplay_revision=gameplay['revision'], expected_structure_revision=gameplay['structure_revision'],
                expected_ui_revision=ui['ui_revision'], expected_control_sequence=ui['control_sequence']))
            warm = self.repeat(client, 'repeat')
        with self.owner('cold') as client:
            self.start(client)
            fresh = self.observed(client)
            assert fresh['completed'] == 0 and fresh['counts']['spawned'] == 0 and fresh['next_voice'] == 1, fresh
            guard = self.status(client)
            gameplay = client.call('runtime.gameplay.inspect', guard)
            ui = client.call('runtime.ui.inspect', guard)
            client.call('save.load', dict(request_id=uuid4().hex, configuration_generation=1, slot='completed',
                revision=self.revision, expected_generation=1, expected_session_id=guard['session_id'],
                expected_tick=guard['tick'], expected_gameplay_revision=gameplay['revision'],
                expected_structure_revision=gameplay['structure_revision'], expected_ui_revision=ui['ui_revision'],
                expected_control_sequence=ui['control_sequence'], new_session_id=uuid4().hex))
            restored = self.observed(client)
            assert restored == accepted, (restored, accepted)
            cold = self.repeat(client, 'restored-repeat')
            assert cold == warm, (cold, warm)
        return dict(passed=True, runtime_sha256=digest(self.binary), descriptor_sha256=digest(self.descriptor),
                    cooked_cue_identity=accepted['voices'][0]['asset'], audio=audio['stream'], pcm_peak=pcm_peak,
                    negative_audio=dict(out_of_range=out_of_range['stream'], occluded=occluded['stream']),
                    checkpoint=checkpoint, accepted=accepted, warm=warm, cold=cold)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('descriptor', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--windows-interop', action='store_true', help='Convert data paths for a Windows executable under WSL')
    args = parser.parse_args()
    run = Exercise(args.binary.resolve(), args.descriptor.resolve(), args.output.resolve(), args.windows_interop)
    result = run.run()
    (run.output/'result.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(run.output/'result.json')
