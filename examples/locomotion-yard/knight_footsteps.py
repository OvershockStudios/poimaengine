# SPDX-License-Identifier: Apache-2.0
"""Opt-in planted audio for the original KayKit Knight in Locomotion Yard."""
from pathlib import Path
import hashlib
import json

AUDIO = Path(__file__).resolve().parents[1] / 'relay-yard' / 'audio'
CHAINS = ((1, 25, 24, 23), (2, 29, 28, 27))
# Original rest-geometry calibrations from the native grounded Knight witness.
SOLES = (
    dict(sole_offset=[3.518225173502198e-9, .17351426574300935, .02932634479185336],
         sole_up=[6.943410503710568e-8, -.7198726005913565, -.6941062158760954],
         sole_forward=[1.3696781462479196e-7, .6941062158760974, -.719872600591345]),
    dict(sole_offset=[-4.364844294028667e-9, .17351426329625338, .0293263467672322],
         sole_up=[1.021392211036242e-7, -.7198726005913618, -.6941062158760859],
         sole_forward=[1.054333437946812e-7, .6941062158760934, -.7198726005913542])
)


def import_takes(game):
    raw = (AUDIO / 'manifest.json').read_bytes()
    manifest = json.loads(raw)
    assets, operations = [], []
    for name in ('step-a', 'step-b'):
        sound = manifest['sounds'][name]
        pack = manifest['packs'][sound['pack']]
        wav = AUDIO / sound['path']
        original = AUDIO / sound['original_path']
        license_path = AUDIO / pack['license_path']
        for path, digest in ((wav, sound['sha256']), (original, sound['original_sha256']),
                             (license_path, pack['license_sha256'])):
            if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f'Pinned footstep source changed: {path.name}')
        clip = game.rpc('asset.audio.import', dict(source=game.native(wav)))
        if (clip['channels'], clip['sample_rate'], clip['frames']) != (1, 48000, sound['frames']):
            raise ValueError('Native cooked footstep clip differs from the licensed recipe.')
        asset = clip['asset']
        record = game.rpc('asset.provenance.create', dict(record=dict(
            format='poima.asset-provenance', version=1, asset=asset, kind='audio',
            title='Footstep on concrete — '+name, creator='Kenney', source=pack['source'],
            license=dict(identifier='CC0-1.0', notice=license_path.read_text()+
                '\nOriginal '+sound['original_archive_member']+'; mono 48 kHz PCM16. Recipe SHA-256 '+
                hashlib.sha256(raw).hexdigest()),
            inputs=[dict(sha256=sound['original_sha256'], bytes=sound['original_bytes']),
                    dict(sha256=pack['license_sha256'], bytes=pack['license_bytes'])])))
        assets.append(asset)
        operations.append(dict(op='asset.provenance.set', asset=asset, records=[record['record']]))
    return assets, operations


def author_operations(game, rig, asset, launcher, idle_clip):
    assets, operations = import_takes(game)
    chains = []
    for index, ((slot, root, middle, end), sole) in enumerate(zip(CHAINS, SOLES, strict=True)):
        emitters = [launcher.uid(7000+2*index+take) for take in range(len(assets))]
        for take, (emitter, clip) in enumerate(zip(emitters, assets, strict=True)):
            operations.extend([
                dict(op='entity.create', id=emitter, parent=launcher.node_id(rig, end),
                     name=f'Knight foot {slot} concrete take {take+1}'),
                dict(op='component.set', id=emitter, type='Transform', value=dict(
                    position=sole['sole_offset'], rotation=[0, 0, 0, 1], scale=[1, 1, 1])),
                dict(op='component.set', id=emitter, type='AudioEmitter',
                     value=dict(asset=clip, gain=.55, loop=False, enabled=True))])
        chains.append(dict(slot=slot, root=root, middle=middle, end=end, target=[0, 0, 0],
                           pole=[0, 1, 1], space='rig', metric='near-uniform-v1',
                           grounding=dict(sole, reference_height=0, plant_height=.025,
                                          lift_height=.12, max_correction=.35, plant_lock=True),
                           footsteps=dict(seed=497, min_weight=.2,
                                          by_surface=dict(concrete=dict(emitters=emitters, gain=.8)))))
    operations.append(dict(op='component.set', id=rig, type='AnimationRig',
        value=dict(asset=asset, clip=idle_clip, time=0, speed=1, loop=True, playing=True, ik=chains)))
    return operations
