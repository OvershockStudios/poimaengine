#!/usr/bin/env python3
"""Package a self-contained Poima desktop build and its verified Windows sample."""
# SPDX-License-Identifier: Apache-2.0

import argparse
from hashlib import sha256
import json
import shutil
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from authoring_pack import load_pack
from build_desktop import MANIFEST, digest, inventory, prebuilt_desktop_inputs, prior_output, source_engine_version

PYTHON_EMBED_SHA256 = '9e35319bffedab8b36ad44d8f377cb4f1733bcec257a0b6d04d94f01486ddb38'
CREATOR_REFERENCE = (
    'CREATOR_GAMEPLAY.md', 'MANAGED_GAMEPLAY.md', 'GAME_UI.md', 'GAME_VERIFICATION.md',
    'WEATHER_CYCLE.md', 'NAVIGATION.md',
)


def replay_diagnostic_files(python_files):
    script = Path(__file__).with_name('reduce_game_check.py').read_bytes()
    name = 'diagnostics/reduce_game_check.py'
    descriptor = dict(format='poima.replay-diagnostics', version=1, python='publisher-python/python.exe',
                      script=name, sha256=sha256(script).hexdigest(), size=len(script),
                      python_sha256=sha256(python_files['python.exe']).hexdigest())
    return {name: script, 'diagnostics/replay-diagnostics.json':
            (json.dumps(descriptor, indent=2) + '\n').encode('utf-8')}


def vfx_authoring_files(source):
    files = {
        'poima-vfx.cmd': source/'scripts/poima-vfx.cmd',
        'vfx/command.py': source/'scripts/installed_vfx_command.py',
        'vfx/README.md': source/'docs/WINDOWS_VFX.md',
        'vfx/packages/vfx/author.py': source/'packages/vfx/author.py',
        'vfx/examples/vfx/beacon-pulse.json': source/'examples/vfx/beacon-pulse.json',
        'vfx/examples/vfx/spillway-spray.json': source/'examples/vfx/spillway-spray.json',
        'vfx/examples/vfx/soft-disc.png': source/'examples/vfx/soft-disc.png',
    }
    client = source/'tools/python/poima_client'
    for path in sorted(client.iterdir()):
        if path.is_file() and path.suffix in ('.py', '.json'):
            files[f'vfx/tools/python/poima_client/{path.name}'] = path
    return {name: path.read_bytes() for name, path in files.items()}


def room_irradiance_files(source):
    return {name: (source/path).read_bytes() for name, path in {
        'poima-room-bake.cmd': 'scripts/poima-room-bake.cmd',
        'lighting/bake.py': 'examples/room-irradiance/bake.py',
        'lighting/mesh_geometry.py': 'examples/room-irradiance/mesh_geometry.py',
        'lighting/texture_sampling.py': 'examples/room-irradiance/texture_sampling.py',
        'lighting/README.md': 'docs/WINDOWS_ROOM_IRRADIANCE.md',
        'lighting/examples/two-zone-starter.jsonl': 'examples/room-irradiance/two-zone-starter.jsonl',
    }.items()}


def hand_authoring_files(source):
    files = {
        'poima-hand.cmd': source/'scripts/poima-hand.cmd',
        'hand/command.py': source/'scripts/installed_hand_command.py',
        'hand/README.md': source/'docs/WINDOWS_HAND_AUTHORING.md',
    }
    for name in ('measure_pose.py', 'author_measured_pose.py', 'author.py', 'fit_planar.py',
                 'probe_fingertip.py', 'review_limits.py'):
        path = f'examples/hand-grip/{name}'
        files[f'hand/{path}'] = source/path
    client = source/'tools/python/poima_client'
    for path in sorted(client.iterdir()):
        if path.is_file() and path.suffix in ('.py', '.json'):
            files[f'hand/tools/python/poima_client/{path.name}'] = path
    return {name: path.read_bytes() for name, path in files.items()}


def optional_gameplay_sources(source):
    files = {}
    for name in ('ai', 'weather', 'interaction'):
        directory = source/'packages'/name
        sources = sorted(directory.glob('*.cs'))
        if not sources or any(path.is_symlink() or not path.is_file() for path in sources):
            raise ValueError('Missing or linked optional gameplay source: '+name)
        files.update({f'authoring-sources/{name}/{path.name}': path.read_bytes() for path in sources})
    for name in ('README.md', 'BEHAVIOR_TREE.md', 'WATER_CROSSING.md', 'NAVIGATION_FOLLOWER.md', 'DAILY_DESTINATIONS.md'):
        files[f'authoring-sources/ai/{name}'] = (source/'packages/ai'/name).read_bytes()
    files['authoring-sources/interaction/README.md'] = (source/'packages/interaction/README.md').read_bytes()
    return files


def embedded_python_files(path):
    if digest(path) != PYTHON_EMBED_SHA256:
        raise ValueError('Embedded Python differs from the pinned official x64 archive.')
    files = {}
    with ZipFile(path) as archive:
        for member in archive.infolist():
            name = member.filename
            if Path(name).name != name or '\\' in name or ':' in name or name in files or member.is_dir():
                raise ValueError('Unexpected embedded Python archive entry.')
            files[name] = archive.read(member)
    if not {'python.exe', 'LICENSE.txt'} <= files.keys():
        raise ValueError('Embedded Python executable and license are required.')
    return files


def add_zip_member(archive, name, source):
    # Stable member metadata keeps the archive independent of source timestamps.
    info = ZipInfo(name)
    info.create_system = 0
    info.external_attr = 0x20
    info.compress_type = ZIP_DEFLATED
    if isinstance(source, Path):
        info.file_size = source.stat().st_size
        with source.open('rb') as stream, archive.open(info, 'w') as member:
            shutil.copyfileobj(stream, member, length=1024*1024)
    else:
        archive.writestr(info, source)


def verify_runtime_selection(desktop_files, sample_files, prebuilt):
    # A sample export includes all installed runtime files, while the desktop
    # host consumes the declared executable, bridge, audio DLL and notices.
    expected_desktop = {name: row['sha256'] for name, row in prebuilt.native_payload['files'].items()}
    expected_desktop.update({name.replace('share/poima/', 'licenses/engine/', 1): value
                             for name, value in prebuilt.hashes.items() if name.startswith('share/poima/')})
    for name, value in expected_desktop.items():
        if desktop_files.get(name) != value:
            raise ValueError('Desktop payload differs from the prebuilt runtime: '+name)
    runtime_files = {name.removeprefix('runtime/'): value for name, value in sample_files.items()
                     if name.startswith('runtime/')}
    if runtime_files != prebuilt.hashes:
        raise ValueError('Exported sample runtime differs from the prebuilt runtime inventory.')


def package_preview(desktop, sample, output, authoring=None, python_embed=None, *, prebuilt=None):
    desktop, sample, output = desktop.resolve(), sample.resolve(), output.absolute()
    version = source_engine_version()
    files = prior_output(desktop)
    if not files or 'Poima.Editor.exe' not in files:
        raise ValueError('Supply a complete Poima desktop build.')
    desktop_manifest = json.loads((desktop/MANIFEST).read_text(encoding='utf-8'))
    native_sources = {}
    release_runtime = desktop_manifest.pop('release_runtime', None)
    if release_runtime is not None:
        if prebuilt is None:
            raise ValueError('This desktop release input requires a pinned prebuilt runtime.')
        if release_runtime != prebuilt.hashes:
            raise ValueError('The desktop release input was prepared for a different runtime inventory.')
        mapping = prebuilt_desktop_inputs(prebuilt)
        if {name.casefold() for name in mapping} & {name.casefold() for name in files}:
            raise ValueError('Desktop release input overlaps the prebuilt runtime.')
        if inventory(prebuilt.root) != prebuilt.hashes:
            raise ValueError('Prebuilt runtime changed since selection.')
        files.update({name: prebuilt.hashes[path] for name, path in mapping.items()})
        native_sources = {name: prebuilt.root/path for name, path in mapping.items()}
    if 'poima.exe' not in files:
        raise ValueError('Supply a complete Poima desktop build.')
    if desktop_manifest.get('native_version') != version:
        raise ValueError('The desktop build must match the selected engine version.')
    preview_paths = {'samples', 'start.md', 'authoring', 'authoring-sources', 'publisher-python', 'reference', 'diagnostics',
                     'poima-starter.cmd', 'poima-vfx.cmd', 'vfx', 'poima-room-bake.cmd', 'lighting'}
    if any(name.split('/')[0].casefold() in preview_paths for name in files):
        raise ValueError('The desktop input already includes preview content.')
    manifest = json.loads((sample/'game.json').read_text(encoding='utf-8'))
    if (manifest.get('format') != 'poima.game' or manifest.get('name') != 'Collection Room' or
            manifest.get('engine') != dict(version=version, target_os='Windows', target_arch='x86_64',
                                          executable='runtime/bin/poima.exe')):
        raise ValueError('The sample must be a Windows x64 Collection Room export from this engine version.')
    sample_files = inventory(sample)
    if 'runtime/bin/poima.exe' not in sample_files or 'content/world.json' not in sample_files:
        raise ValueError('The sample must include its runtime and world.')
    if prebuilt is not None:
        verify_runtime_selection(files, sample_files, prebuilt)
    if output.suffix.lower() != '.zip' or output.is_symlink() or output.exists():
        raise ValueError('Choose a new .zip file.')
    if bool(authoring) != bool(python_embed):
        raise ValueError('Supply the authoring pack and embedded Python together.')
    roots = [desktop, sample]
    if native_sources:
        roots.append(prebuilt.root)
    python_files = {}
    if authoring:
        authoring = authoring.resolve(strict=True)
        pack = load_pack(authoring)
        if pack.engine_version != version:
            raise ValueError('The authoring pack must match the engine version.')
        roots.append(authoring)
        python_files = embedded_python_files(python_embed.resolve(strict=True))
    if any(root in output.resolve().parents for root in roots):
        raise ValueError('The archive must be outside the input trees.')
    prefix = f'Poima-{version}-Windows-x64'
    source = Path(__file__).resolve().parents[1]
    docs = source/'docs'
    readme_files = {f'{prefix}/START.md': (docs/'WINDOWS_PREVIEW.md').read_bytes()}
    desktop_files = {name: checksum for name, checksum in sorted(files.items(), key=lambda item: Path(item[0]))
                     if name != MANIFEST and Path(name).suffix.lower() != '.pdb'}
    desktop_manifest['files'] = desktop_files
    receipt = (json.dumps(desktop_manifest, indent=2)+'\n').encode('utf-8')
    payload = {f'{prefix}/{name}': (native_sources.get(name, desktop/name), checksum) for name,checksum in desktop_files.items()}
    payload.update({f'{prefix}/samples/Collection Room/{name}': (sample/name, checksum)
                    for name,checksum in sample_files.items()})
    if authoring:
        auth_files = {name: checksum for name, _, checksum, _ in pack._entries}
        auth_files['authoring.json'] = pack.manifest_sha256
        payload.update({f'{prefix}/authoring/{name}': (authoring/name, checksum)
                        for name, checksum in auth_files.items()})
        readme_files.update({f'{prefix}/reference/{name}': (docs/name).read_bytes() for name in CREATOR_REFERENCE})
        readme_files.update({f'{prefix}/{name}': data for name, data in replay_diagnostic_files(python_files).items()})
        readme_files[f'{prefix}/poima-starter.cmd'] = Path(__file__).with_name('poima-starter.cmd').read_bytes()
        readme_files.update({f'{prefix}/{name}': data for name, data in vfx_authoring_files(source).items()})
        readme_files.update({f'{prefix}/{name}': data for name, data in room_irradiance_files(source).items()})
        readme_files.update({f'{prefix}/{name}': data for name, data in hand_authoring_files(source).items()})
        readme_files.update({f'{prefix}/{name}': data for name, data in optional_gameplay_sources(source).items()})
    with tempfile.TemporaryDirectory(prefix='.poima-preview-', dir=output.parent) as directory:
        staged = Path(directory)/'preview.zip'
        with ZipFile(staged, 'x', compression=ZIP_DEFLATED, compresslevel=6) as archive:
            for name,(path,_) in sorted(payload.items()):
                add_zip_member(archive, name, path)
            for name, contents in sorted(python_files.items()):
                add_zip_member(archive, f'{prefix}/publisher-python/{name}', contents)
            add_zip_member(archive, f'{prefix}/{MANIFEST}', receipt)
            for name, contents in sorted(readme_files.items()):
                add_zip_member(archive, name, contents)
        with ZipFile(staged) as archive:
            for name,(_,checksum) in payload.items():
                with archive.open(name) as member:
                    value = sha256()
                    for block in iter(lambda: member.read(1024*1024), b''):
                        value.update(block)
                if value.hexdigest() != checksum:
                    raise RuntimeError('Package input changed during assembly: '+name)
            for name, contents in readme_files.items():
                if archive.read(name) != contents:
                    raise RuntimeError('Archive preview tooling or reference integrity check failed: '+name)
            if archive.read(f'{prefix}/{MANIFEST}') != receipt:
                raise RuntimeError('Archive desktop receipt integrity check failed.')
            for name, contents in python_files.items():
                if archive.read(f'{prefix}/publisher-python/{name}') != contents:
                    raise RuntimeError('Archive embedded Python integrity check failed: '+name)
        output.hardlink_to(staged)
    return dict(archive=str(output), version=version, sha256=digest(output), bytes=output.stat().st_size,
                installed_authoring_tools=bool(authoring))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--desktop', type=Path, required=True, help='Output of build_desktop.py.')
    parser.add_argument('--sample', type=Path, required=True, help='Collection Room export from poima project build.')
    parser.add_argument('--authoring', type=Path, help='Installed authoring pack from package_authoring.py.')
    parser.add_argument('--python-embed', type=Path, help='Official Python 3.13.17 embeddable x64 ZIP.')
    parser.add_argument('--output', type=Path, required=True, help='A new ZIP file.')
    args = parser.parse_args()
    try:
        result = package_preview(args.desktop, args.sample, args.output, args.authoring, args.python_embed)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result))


if __name__ == '__main__':
    main()
