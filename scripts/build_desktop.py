#!/usr/bin/env python3
"""Publish the Windows desktop into a verified, replaceable build directory."""
# SPDX-License-Identifier: Apache-2.0
import argparse
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'poima-desktop-build.json'
NOTICE_PREFIXES = ('license', 'licence', 'notice', 'thirdparty', 'third-party', 'copying')


def update_launcher_pointer(output):
    relative = (output/'Poima.Editor.exe').relative_to(ROOT)
    value = str(relative).replace('/', '\\')
    if (relative.parts[0] != 'build'
            or any(part in ('.', '..') or part.endswith(('.', ' ')) for part in relative.parts)
            or not re.fullmatch(r'[A-Za-z0-9 _./\\-]+', value)):
        print('Desktop published; launcher pointer unchanged because its path is not safe ASCII. '
              'Launch the executable directly or choose an ASCII --output path under build.')
        return False
    pointer = ROOT/'build/desktop-current.txt'
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='ascii', newline='\n',
                                         prefix='.desktop-current-', dir=pointer.parent,
                                         delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(value+'\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, pointer)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return True


def digest(file):
    value = hashlib.sha256()
    with file.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def inventory(directory):
    files = {}
    for file in sorted(directory.rglob('*')):
        if file.is_symlink():
            raise RuntimeError('Desktop output cannot contain symlinks: '+str(file))
        if file.is_file():
            files[file.relative_to(directory).as_posix()] = digest(file)
        elif not file.is_dir():
            raise RuntimeError('Unexpected desktop output entry: '+str(file))
    return files


def source_engine_version():
    match = re.search(r'\bproject\(Poima\s+VERSION\s+([0-9]+\.[0-9]+\.[0-9]+)\s',
                      (ROOT/'CMakeLists.txt').read_text())
    if match is None:
        raise RuntimeError('Cannot identify the source engine version.')
    return match.group(1)


def installed_native_payload(installed, expected_version):
    """Inspect the fresh CMake install; never guess paths in its build tree."""
    installed = Path(installed)

    def ordinary(path):
        try:
            value = path.lstat()
        except FileNotFoundError as error:
            raise RuntimeError('Missing installed native payload: '+str(path)) from error
        if not stat.S_ISREG(value.st_mode) or getattr(value, 'st_file_attributes', 0) & 0x400:
            raise RuntimeError('Installed native payload must be an ordinary file: '+str(path))

    descriptor = installed/'runtime.json'
    ordinary(descriptor)
    runtime = json.loads(descriptor.read_text())
    if (not isinstance(runtime, dict) or runtime.get('format') != 'poima.runtime'
            or type(runtime.get('version')) is not int or runtime['version'] != 1
            or runtime.get('engine_version') != expected_version
            or runtime.get('target_os') != 'Windows' or runtime.get('target_arch') != 'x86_64'
            or runtime.get('executable') != 'bin/poima.exe'):
        raise RuntimeError('Installed native runtime must match the selected source version and Windows x86_64 layout.')
    features = runtime.get('features')
    if (not isinstance(features, dict)
            or any(type(value) is not bool for value in features.values())
            or any(features.get(name) is not True for name in ('simulation', 'renderer', 'managed'))
            or type(features.get('audio')) is not bool):
        raise RuntimeError('Installed desktop runtime requires simulation, renderer and managed gameplay with Boolean feature flags.')
    names = ['poima.exe', 'poima_desktop.dll']
    if features['audio']:
        names.append('phonon.dll')
    files = {}
    for name in names:
        path = installed/'bin'/name
        ordinary(path)
        files[name] = {'bytes': path.stat().st_size, 'sha256': digest(path)}
    for name in ('LICENSE', 'THIRD_PARTY_NOTICES.md', 'TRADEMARKS.md'):
        ordinary(installed/'share/poima'/name)
    return {'engine_version': runtime['engine_version'], 'features': features,
            'descriptor_sha256': digest(descriptor), 'files': files}


@dataclass(frozen=True)
class PrebuiltRuntime:
    root: Path
    hashes: dict
    native_payload: dict


def add_native_selection_arguments(parser):
    native = parser.add_mutually_exclusive_group()
    native.add_argument('--skip-native', action='store_true',
                        help='Use the already-current configured native Windows build.')
    native.add_argument('--prebuilt-runtime', type=Path,
                        help='Use a verified installed Windows runtime instead of invoking CMake.')
    parser.add_argument('--runtime-hashes', type=Path,
                        help='Complete expected install file hashes (JSON); requires --prebuilt-runtime.')


def verify_prebuilt_runtime(installed, hash_file, expected_version):
    """Check a previously qualified install against an externally retained inventory."""
    if installed.is_symlink() or not installed.is_dir():
        raise ValueError('Prebuilt runtime must be an installed directory.')
    installed = installed.resolve(strict=True)
    hashes = json.loads(hash_file.read_text(encoding='utf-8'))
    if (not isinstance(hashes, dict) or not hashes or
            any(not isinstance(value, str) or not re.fullmatch(r'[0-9a-f]{64}', value)
                for value in hashes.values())):
        raise ValueError('Runtime hashes must be a nonempty JSON object of path-to-SHA-256 pairs.')
    payload = installed_native_payload(installed, expected_version)
    actual = inventory(installed)
    if hashes != actual:
        mismatches = sorted(name for name in hashes.keys() | actual.keys() if hashes.get(name) != actual.get(name))
        raise ValueError('Prebuilt runtime differs from the expected installed inventory: '+', '.join(mismatches[:8]))
    if (actual['runtime.json'] != payload['descriptor_sha256'] or
            any(actual['bin/'+name] != row['sha256'] for name, row in payload['files'].items())):
        raise ValueError('Prebuilt runtime changed during verification.')
    try:
        run = subprocess.run([str(installed/'bin/poima.exe'), '--version'], check=True,
                             stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        reply = json.loads(run.stdout)
    except (subprocess.SubprocessError, OSError, ValueError) as error:
        raise ValueError('Could not query the installed Windows CLI version over WSL interop.') from error
    result = reply.get('result') if isinstance(reply, dict) else None
    if (not isinstance(result, dict) or reply.get('command') != 'version' or reply.get('status') != 'ok'
            or result.get('version') != expected_version or result.get('target_os') != 'Windows'
            or result.get('target_arch') != 'x86_64'):
        raise ValueError('The installed CLI version or target differs from the selected Windows x64 source.')
    return PrebuiltRuntime(installed, hashes, payload)


def select_prebuilt_runtime(parser, args, expected_version):
    if (args.prebuilt_runtime is None) != (args.runtime_hashes is None):
        parser.error('--prebuilt-runtime and --runtime-hashes must be supplied together.')
    if args.prebuilt_runtime is None:
        return None
    try:
        return verify_prebuilt_runtime(args.prebuilt_runtime, args.runtime_hashes, expected_version)
    except (RuntimeError, OSError, ValueError) as error:
        parser.error(str(error))


def prebuilt_desktop_inputs(prebuilt):
    return {**{name: 'bin/'+name for name in prebuilt.native_payload['files']},
            **{name.replace('share/poima/', 'licenses/engine/', 1): name
               for name in prebuilt.hashes if name.startswith('share/poima/')}}


def copy_installed_native(installed, stage, expected_version, expected=None):
    """Copy only admitted install files into a new managed publication stage."""
    installed, stage = Path(installed), Path(stage)
    payload = installed_native_payload(installed, expected_version)
    if expected is not None and payload != expected:
        raise RuntimeError('Installed native payload changed after preflight.')
    for name in payload['files']:
        if os.path.lexists(stage/name):
            raise RuntimeError('Managed stage already contains a native payload: '+name)
    for name, identity in payload['files'].items():
        with (installed/'bin'/name).open('rb') as source, (stage/name).open('xb') as target:
            shutil.copyfileobj(source, target)
        if (stage/name).stat().st_size != identity['bytes'] or digest(stage/name) != identity['sha256']:
            raise RuntimeError('Copied installed native payload differs: '+name)
    if installed_native_payload(installed, expected_version) != payload:
        raise RuntimeError('Installed native payload changed while staging.')
    return payload


def prior_output(directory):
    if not directory.exists():
        return None
    if directory.is_symlink() or not directory.is_dir() or not (directory/MANIFEST).is_file():
        raise RuntimeError('Existing output is not a recorded desktop build; preserve it and choose a new --output: '+str(directory))
    record = json.loads((directory/MANIFEST).read_text())
    if record.get('format') != 'poima.desktop-build' or record.get('version') != 1 or not isinstance(record.get('files'), dict):
        raise RuntimeError('Existing desktop output has an unsupported build manifest.')
    actual = inventory(directory)
    manifest_hash = actual.pop(MANIFEST)
    if actual != record['files']:
        raise RuntimeError('Existing desktop output contains added/changed/missing files; preserve it and choose a new --output.')
    return dict(actual, **{MANIFEST: manifest_hash})


def publish(stage, destination, previous):
    if prior_output(destination) != previous:
        raise RuntimeError('Desktop output changed while building; new publish was not installed.')
    backup = None
    if previous is not None:
        backup = Path(tempfile.mkdtemp(prefix='.desktop-previous-', dir=destination.parent))
        backup.rmdir()
        destination.rename(backup)
    try:
        if destination.exists():
            raise RuntimeError('Desktop destination appeared during publication.')
        stage.rename(destination)
    except BaseException:
        if backup is not None and not destination.exists():
            backup.rename(destination)
        raise
    if backup is not None:
        # Delete only the verified old payload. Unexpected additions are retained
        # in the backup, never recursively removed as if owned build artifacts.
        # Publication has committed. A locked old file must not turn a successful
        # installation into a reported failure or prevent launcher activation.
        try:
            for relative, expected in previous.items():
                old = backup/relative
                if old.is_file() and not old.is_symlink() and digest(old) == expected:
                    old.unlink()
            for folder in sorted(backup.rglob('*'), key=lambda p: len(p.parts), reverse=True):
                if folder.is_dir() and not folder.is_symlink():
                    try:
                        folder.rmdir()
                    except OSError:
                        pass
            backup.rmdir()
        except OSError as error:
            print('Desktop published; retained previous output files in '+str(backup)+': '+str(error))


def package_notice(package, notices, identity, sha512, fallback):
    if not package.is_dir():
        raise RuntimeError('Resolved package is absent: '+str(package))
    specs = list(package.glob('*.nuspec'))
    if len(specs) != 1:
        raise RuntimeError('Expected one package specification: '+identity)
    elements = {element.tag.rsplit('}', 1)[-1]: element for element in ET.parse(specs[0]).getroot().iter()}
    license_element = elements.get('license')
    if license_element is None:
        raise RuntimeError('Package license metadata needs review: '+identity)
    license_description = {'type': license_element.get('type'), 'value': license_element.text}
    copied = []
    for file in package.rglob('*'):
        if file.is_file() and (file.suffix == '.nuspec' or file.name.lower().startswith(NOTICE_PREFIXES)):
            relative = file.relative_to(package)
            target = notices/relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, target)
            copied.append(relative.as_posix())
    if license_description['type'] == 'file':
        source = (package/license_description['value']).resolve()
        if package.resolve() not in source.parents or not source.is_file():
            raise RuntimeError('Declared package license file is missing: '+identity)
        relative = source.relative_to(package.resolve())
        target = notices/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        if relative.as_posix() not in copied:
            copied.append(relative.as_posix())
    elif license_description['type'] == 'expression':
        has_text = any(Path(path).name.lower().startswith(('license', 'licence', 'copying')) for path in copied)
        if not has_text:
            source = fallback.get(identity.lower())
            repository = elements.get('repository')
            if source is None or repository is None or repository.get('commit') != source['commit'] or license_description['value'] != source['license']:
                raise RuntimeError('No verified license text for expressed package license: '+identity)
            shutil.copy2(ROOT/'third_party/desktop_notices'/source['file'], notices/'LICENSE.upstream.txt')
            copied.append('LICENSE.upstream.txt')
    else:
        raise RuntimeError('Unsupported package license metadata: '+identity)
    return {'package': identity, 'sha512': sha512, 'license': license_description, 'notice_files': sorted(copied)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    add_native_selection_arguments(parser)
    parser.add_argument('--distribution', action='store_true',
                        help='Use stable debug source paths in the managed publication.')
    parser.add_argument('--no-activate', action='store_true', help='Publish a candidate without changing the editor launcher pointer.')
    parser.add_argument('--output', type=Path, default=ROOT/'build/desktop-win-x64')
    parser.add_argument('--release-input', action='store_true',
                        help='Stage managed files for ZIP assembly against the pinned prebuilt runtime.')
    args = parser.parse_args()
    output = args.output.absolute()
    if output.is_symlink():
        parser.error('Publish output cannot be a symlink.')
    output = output.resolve()
    if not args.no_activate and ROOT/'build' not in output.parents:
        parser.error('Use --no-activate to publish outside this checkout build directory.')
    expected_version = source_engine_version()
    prebuilt = select_prebuilt_runtime(parser, args, expected_version)
    if prebuilt and (output.is_relative_to(prebuilt.root) or prebuilt.root.is_relative_to(output)):
        parser.error('Desktop output must be separate from the prebuilt runtime.')
    if args.release_input and (prebuilt is None or not args.no_activate or not args.distribution or output.exists()):
        parser.error('Release input requires a pinned prebuilt runtime, --no-activate, --distribution and a new output.')
    previous = prior_output(output)
    if previous is not None and json.loads((output/MANIFEST).read_bytes()).get('release_runtime'):
        parser.error('Choose a new output for a standalone desktop build.')
    sdk = ROOT/'.cache/toolchains/dotnet-10.0.404/dotnet'
    if not sdk.is_file():
        parser.error('Bootstrap the pinned .NET SDK with scripts/bootstrap_tools.py --only dotnet first.')
    environment = dict(os.environ)
    environment.update(DOTNET_CLI_HOME=str(ROOT/'.cache/dotnet-home'), NUGET_PACKAGES=str(ROOT/'.cache/nuget'),
                       DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_SKIP_FIRST_TIME_EXPERIENCE='1',
                       DOTNET_GENERATE_ASPNET_CERTIFICATE='false')

    def run(command):
        subprocess.run(list(map(str, command)), cwd=ROOT, env=environment, check=True)

    build_paths = []
    if args.distribution:
        from distribution_build import compiler_arguments
        build_paths = ['-p:PoimaDistributionBuild=true', *compiler_arguments(ROOT, output.parent)]

    if not args.skip_native and prebuilt is None:
        host_headers = sdk.parent/'packs/Microsoft.NETCore.App.Host.linux-x64/10.0.15/runtimes/linux-x64/native'
        if not all((host_headers/name).is_file() for name in ('hostfxr.h', 'coreclr_delegates.h')):
            parser.error('The pinned SDK host headers are missing; rerun the .NET bootstrap.')
        run(['cmake', '--preset', 'windows-runtime', '-DPOIMA_BUILD_DESKTOP_BRIDGE=ON',
             '-DPOIMA_ENABLE_MANAGED_GAMEPLAY=ON', '-DPOIMA_DOTNET_HOST_HEADERS='+str(host_headers)])
        run(['cmake', '--build', '--preset', 'windows-runtime', '--target', 'poima_desktop', 'poima'])
    native = ROOT/'build/windows-runtime'
    project = ROOT/'desktop/Poima.Editor/Poima.Editor.csproj'
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.desktop-publish-', dir=output.parent) as temporary:
        stage = Path(temporary)/'payload'
        if prebuilt is None:
            installed = Path(temporary)/'native-install'
            # CMake selects the actual target output paths.
            run(['cmake', '--install', native, '--prefix', installed, '--strip'])
            native_payload = installed_native_payload(installed, expected_version)
        else:
            installed, native_payload = prebuilt.root, prebuilt.native_payload
        run([sdk, 'restore', project, '-r', 'win-x64', '-p:SelfContained=true', '--locked-mode'])
        editor_version = [f'-p:PoimaEditorVersion={expected_version}'] if args.distribution else []
        run([sdk, 'publish', project, '-c', 'Release', '-r', 'win-x64',
             '--self-contained', 'true', '--no-restore', '-o', stage, *build_paths, *editor_version])
        # The reloadable game bridge is a framework-dependent component hosted
        # by the editor's existing CoreCLR. Keep it outside the editor's own
        # dependency graph so game contexts share its stable SDK identity.
        bridge_output = Path(temporary)/'managed-bridge'
        run([sdk, 'build', ROOT/'managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj',
             '-c', 'Release', '--nologo', '-o', bridge_output, *build_paths])
        gameplay = stage/'gameplay'
        gameplay.mkdir()
        for name in ('Poima.ManagedBridge.dll', 'Poima.ManagedBridge.deps.json',
                     'Poima.ManagedBridge.runtimeconfig.json', 'Poima.Gameplay.dll'):
            source = bridge_output/name
            if not source.is_file():
                raise RuntimeError('Missing managed gameplay bridge artifact: '+name)
            shutil.copy2(source, gameplay/name)
        if not args.release_input:
            copy_installed_native(installed, stage, expected_version, native_payload)
            # A fresh install tree also prevents obsolete native notices persisting.
            shutil.copytree(installed/'share/poima', stage/'licenses/engine')
            if prebuilt is not None:
                notices = {name.removeprefix('share/poima/'): value for name, value in prebuilt.hashes.items()
                           if name.startswith('share/poima/')}
                if inventory(stage/'licenses/engine') != notices:
                    raise RuntimeError('Copied engine license inventory differs from the prebuilt runtime.')
        (stage/'licenses').mkdir(exist_ok=True)
        shutil.copy2(ROOT/'desktop/Branding/Landscape-NOTICE.md', stage/'licenses/Landscape-NOTICE.md')
        shutil.copy2(ROOT/'docs/branding/Playball-OFL.txt', stage/'licenses/Playball-OFL.txt')
        # Inter is embedded in the desktop resources; Source Sans remains in
        # the optional native ImGui editor shipped alongside the desktop host.
        fonts = stage/'licenses/SourceSans3'
        fonts.mkdir(parents=True)
        shutil.copy2(ROOT/'third_party/source_sans/LICENSE.md', fonts/'LICENSE.md')
        inter = stage/'licenses/Inter'
        inter.mkdir(parents=True)
        for name in ('LICENSE.txt', 'README.md'):
            shutil.copy2(ROOT/'third_party/inter'/name, inter/name)
        upstream = ROOT/'third_party/desktop_notices'
        provenance = json.loads((upstream/'provenance.json').read_text())
        fallback = {}
        for source in provenance['sources']:
            if digest(upstream/source['file']) != source['sha256']:
                raise RuntimeError('Vendored desktop license hash changed: '+source['file'])
            for name, version in source['packages'].items():
                fallback[(name+'/'+version).lower()] = source
        shutil.copytree(upstream, stage/'licenses/upstream')
        assets = json.loads((project.parent/'obj/project.assets.json').read_text())
        libraries = assets['libraries']
        if not libraries:
            raise RuntimeError('Resolved NuGet package inventory is empty.')
        caches = [Path(folder) for folder in assets['packageFolders']]

        def locate(relative):
            for cache in caches:
                candidate = cache/relative
                if candidate.is_dir():
                    return candidate
            raise RuntimeError('Resolved package not found in restore folders: '+relative)

        package_rows = []
        for identity, metadata in sorted(libraries.items()):
            if metadata['type'] != 'package':
                continue
            package_rows.append(package_notice(locate(metadata['path']), stage/'licenses/nuget'/metadata['path'],
                                               identity, metadata.get('sha512'), fallback))
        # Framework/runtime packs are downloadDependencies, not ordinary NuGet
        # libraries. Match the actual published runtime graph to resolved packs.
        deps = json.loads((stage/'Poima.Editor.deps.json').read_text())
        rid = deps['runtimeTarget']['name'].rsplit('/', 1)[-1]
        required = {name.removeprefix('runtimepack.') for name, item in deps['libraries'].items() if item['type'] == 'runtimepack'}
        downloads = {}
        for framework in assets['project']['frameworks'].values():
            for item in framework.get('downloadDependencies', []):
                bounds = item['version'].strip('[]').split(',')
                if len(bounds) != 2 or bounds[0].strip() != bounds[1].strip():
                    raise RuntimeError('Runtime download version is not exact: '+str(item))
                downloads[item['name'].lower()] = (item['name'], bounds[0].strip())
        host = downloads.get(('Microsoft.NETCore.App.Host.'+rid).lower())
        if not required or host is None:
            raise RuntimeError('Published runtime/apphost pack provenance could not be resolved.')
        required.add('/'.join(host))
        runtime_rows = []
        for identity in sorted(required):
            name, version = identity.split('/', 1)
            if downloads.get(name.lower(), (None, None))[1] != version:
                raise RuntimeError('Published runtime pack differs from resolved download: '+identity)
            relative = name.lower()+'/'+version
            package = locate(relative)
            sums = list(package.glob('*.nupkg.sha512'))
            if len(sums) != 1:
                raise RuntimeError('Missing runtime pack checksum: '+identity)
            for notice in ('LICENSE.TXT', 'THIRD-PARTY-NOTICES.TXT'):
                if not (package/notice).is_file():
                    raise RuntimeError('Missing runtime pack notice: '+identity+'/'+notice)
            runtime_rows.append(package_notice(package, stage/'licenses/dotnet'/relative, identity,
                                               sums[0].read_text().strip(), fallback))
        manifest = {'format': 'poima.desktop-build', 'version': 1,
                    'native_version': native_payload['engine_version'],
                    'runtime': rid+', self-contained CoreCLR', 'packages': package_rows, 'runtime_packs': runtime_rows,
                    'gameplay_bridge': 'gameplay/Poima.ManagedBridge.dll',
                    'limitations': ['Prototype; complete source-level license audit and clean-machine distribution qualification remain required.',
                                    'Windows Scene and Game require Vulkan. Desktop controls prefer Vulkan and can use software.'],
                    'files': inventory(stage)}
        if args.release_input:
            if set(prebuilt_desktop_inputs(prebuilt)) & manifest['files'].keys():
                raise RuntimeError('Managed stage overlaps the prebuilt desktop payload.')
            manifest['release_runtime'] = prebuilt.hashes
        (stage/MANIFEST).write_text(json.dumps(manifest, indent=2)+'\n')
        try:
            publish(stage, output, previous)
        except OSError as error:
            raise RuntimeError('Desktop publication failed; an open editor may lock its build directory. '
                               'Keep the app open and choose a new destination, for example '
                               '--output build/desktop-next. The launcher pointer was not changed.') from error
        if not args.no_activate:
            update_launcher_pointer(output)
    print(output if args.release_input else output/'Poima.Editor.exe')


if __name__ == '__main__':
    main()
