#!/usr/bin/env python3
"""Publish one statically bound C# game as an inventoried NativeAOT artifact.

Builds execute the selected trusted project. Publishing requires a matching-host
.NET SDK and native linker toolchain; this does not cross-compile operating systems.
"""
# SPDX-License-Identifier: Apache-2.0
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]


GAMEPLAY_FEATURE_PREFIX_BYTES = {
    'baseline_v7': 176,
    'animation_inertial_v1': 192,
    'animation_layers_v1': 208,
    'character_input_v1': 216,
    'navigation_query_v1': 224,
    'hierarchical_instances_v1': 232,
    'player_preferences_v1': 256,
    'input_actions_v1': 264,
    'hit_regions_v1': 272,
    'animation_ik_v1': 288,
    'animation_root_motion_v1': 304,
    'camera_lens_v1': 320,
    'character_stance_v1': 336,
    'animation_ik_end_orientation_v1': 352,
    'animation_grounding_control_v1': 368,
    'animation_rate_v1': 376,
    'camera_pose_v1': 392,
    'capsule_cast_v1': 400,
    'physical_rig_v1': 424,
    'physical_rig_drive_v1': 448,
    'physical_rig_animation_v1': 496,
    'physical_recovery_v1': 512,
    'item_attachment_v1': 528,
    'particle_burst_v1': 536,
    'surface_mark_v1': 544,
    'surface_mark_direction_v2': 552,
    'surface_mark_texture_v3': 560,
    'surface_mark_timed_v4': 568,
    'surface_wetness_v1': 576,
    'solar_lighting_v1': 584,
    'water_reservoir_exchange_v1': 600,
    'weather_wind_v1': 608,
    'water_sample_v1': 616,
}
GAMEPLAY_IN_PREFIX_FEATURES = frozenset((
    'item_attachment_contact_v1',
    'item_attachment_surface_v1',
    'item_attachment_recovery_v1',
    'item_attachment_release_v1',
    'item_attachment_pickup_v1',
    'item_attachment_pickup_orientation_v1',
    'item_attachment_aim_v1',
    'animation_ik_clearance_v1',
    'item_attachment_pickup_clearance_v1',
    'item_attachment_pickup_pose_v1',
    'item_attachment_pickup_blend_v1',
    'item_attachment_pickup_steering_v1',
    'item_attachment_pickup_hand_fallback_v1',
))


def generated_requirements(path):
    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate generated requirement key: ' + key)
            result[key] = value
        return result
    if path.stat().st_size > 16384:
        raise ValueError('Generated gameplay requirements exceed 16 KiB.')
    data = json.loads(path.read_text(), object_pairs_hook=unique_object)
    keys = {'call_version', 'call_bytes', 'services_version', 'services_bytes', 'features'}
    if not isinstance(data, dict) or set(data) != keys:
        raise ValueError('Generated gameplay requirements have an invalid shape.')
    for key in keys - {'features'}:
        if type(data[key]) is not int or not 0 <= data[key] <= 0xffffffff:
            raise ValueError('Generated gameplay requirement must be uint32: ' + key)
    features = data['features']
    if not isinstance(features, list) or not 1 <= len(features) <= 64 or any(type(v) is not str for v in features):
        raise ValueError('Generated gameplay features must be bounded text.')
    known_features = GAMEPLAY_FEATURE_PREFIX_BYTES.keys() | GAMEPLAY_IN_PREFIX_FEATURES
    if len(set(features)) != len(features) or 'baseline_v7' not in features or not known_features.issuperset(features):
        raise ValueError('Unsupported or duplicate generated gameplay feature.')
    if (data['call_version'], data['call_bytes'], data['services_version']) != (1, 80, 7):
        raise ValueError('Generated gameplay requires an unsupported ABI.')
    if 'animation_layers_v1' in features and 'animation_inertial_v1' not in features:
        raise ValueError('Generated layer gameplay also requires animation_inertial_v1.')
    if 'animation_ik_end_orientation_v1' in features and 'animation_ik_v1' not in features:
        raise ValueError('Generated end-orientation gameplay also requires animation_ik_v1.')
    if 'animation_grounding_control_v1' in features and 'animation_ik_end_orientation_v1' not in features:
        raise ValueError('Grounding controls require animation_ik_end_orientation_v1')
    if 'animation_rate_v1' in features and 'animation_inertial_v1' not in features:
        raise ValueError('Generated rate gameplay also requires animation_inertial_v1.')
    if 'physical_rig_drive_v1' in features and 'physical_rig_v1' not in features:
        raise ValueError('Generated joint-drive gameplay also requires physical_rig_v1.')
    if 'physical_rig_animation_v1' in features and 'physical_rig_drive_v1' not in features:
        raise ValueError('Physical animation requires physical_rig_drive_v1.')
    if 'physical_recovery_v1' in features and 'physical_rig_v1' not in features:
        raise ValueError('Physical recovery requires physical_rig_v1.')
    if 'item_attachment_contact_v1' in features and 'item_attachment_v1' not in features:
        raise ValueError('Attachment contact requires item_attachment_v1.')
    if 'item_attachment_surface_v1' in features and 'item_attachment_contact_v1' not in features:
        raise ValueError('Sampled attachment contact requires item_attachment_contact_v1.')
    if 'item_attachment_recovery_v1' in features and 'item_attachment_surface_v1' not in features:
        raise ValueError('Recoverable attachment contact requires item_attachment_surface_v1.')
    if 'item_attachment_release_v1' in features and 'item_attachment_v1' not in features:
        raise ValueError('Item release requires item_attachment_v1.')
    if 'item_attachment_pickup_v1' in features and 'item_attachment_recovery_v1' not in features:
        raise ValueError('Item pickup requires item_attachment_recovery_v1.')
    if 'item_attachment_pickup_orientation_v1' in features and 'item_attachment_pickup_v1' not in features:
        raise ValueError('Oriented pickup requires item_attachment_pickup_v1.')
    if 'item_attachment_pickup_clearance_v1' in features and 'item_attachment_pickup_v1' not in features:
        raise ValueError('Pickup clearance requires item_attachment_pickup_v1.')
    if 'item_attachment_pickup_pose_v1' in features and 'item_attachment_pickup_clearance_v1' not in features:
        raise ValueError('Pickup pose fallback requires item_attachment_pickup_clearance_v1.')
    if 'item_attachment_pickup_blend_v1' in features and 'item_attachment_pickup_pose_v1' not in features:
        raise ValueError('Blended pickup fallback requires item_attachment_pickup_pose_v1.')
    if 'item_attachment_pickup_steering_v1' in features and 'item_attachment_pickup_blend_v1' not in features:
        raise ValueError('Pickup steering requires item_attachment_pickup_blend_v1.')
    if 'item_attachment_pickup_hand_fallback_v1' in features and 'item_attachment_pickup_steering_v1' not in features:
        raise ValueError('Pickup hand fallback requires item_attachment_pickup_steering_v1.')
    if 'item_attachment_aim_v1' in features and 'item_attachment_v1' not in features:
        raise ValueError('Item aim requires item_attachment_v1.')
    if 'animation_ik_clearance_v1' in features and not {'animation_ik_v1','capsule_cast_v1'} <= set(features):
        raise ValueError('IK clearance requires animation_ik_v1 and capsule_cast_v1.')
    expected_bytes = max(GAMEPLAY_FEATURE_PREFIX_BYTES.get(feature, 0) for feature in features)
    if data['services_bytes'] != expected_bytes:
        raise ValueError('Generated gameplay prefix does not match its feature requirements.')
    return data


def run(command, cwd, *, capture=False, authoring_root=None):
    # Supervised publication does not need opportunistic SDK update advertising.
    environment = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_GENERATE_ASPNET_CERTIFICATE='false',
                       DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true')
    if authoring_root is not None:
        for name in tuple(environment):
            if name.casefold() == 'poimaauthoringroot':
                del environment[name]
        environment['PoimaAuthoringRoot'] = str(authoring_root)
    result = subprocess.run([str(p) for p in command], cwd=cwd, text=True,
                            stdout=subprocess.PIPE if capture else None, check=True,
                            env=environment)
    return result.stdout.strip() if capture else None


def build(dotnet, operation, *arguments, capture=False, cwd=None, authoring_root=None):
    # A supervised job owns its compiler processes. Do not connect to shared
    # compiler/MSBuild servers that outlive or escape that job's process tree.
    options = ['-nodeReuse:false', '-p:UseSharedCompilation=false']
    if operation in ('build', 'publish'):
        options.append('--disable-build-servers')
    return run([dotnet, operation, *arguments, *options], ROOT if cwd is None else cwd,
               capture=capture, authoring_root=authoring_root)


def pack_isolation(pack, project, output, work):
    """Boundary checks, not a sandbox for the selected trusted MSBuild project."""
    def overlaps(a, b):
        return a.is_relative_to(b) or b.is_relative_to(a)
    for path in (output, work):
        if overlaps(path, pack.root) or overlaps(path, project.parent):
            raise ValueError('Installed publication output/work must be outside the pack and project directory.')
    if overlaps(output, work):
        raise ValueError('Installed publication output and work must not overlap.')


def pack_sdk_matches(sdk, pack):
    expected = pack.resource('sdk/Poima.Gameplay.dll')
    def identity(path):
        limit = 16 * 1024 * 1024
        size = path.stat().st_size
        if not 1 <= size <= limit:
            raise ValueError('Installed gameplay SDK exceeds its byte bounds.')
        count, digest = 0, hashlib.sha256()
        with path.open('rb') as stream:
            while True:
                block = stream.read(min(1024 * 1024, limit + 1 - count))
                if not block:
                    break
                count += len(block)
                if count > limit:
                    raise ValueError('Installed gameplay SDK grew beyond its byte bounds.')
                digest.update(block)
        if count != size:
            raise ValueError('Installed gameplay SDK changed while reading.')
        return size, digest.digest()
    if identity(sdk) != identity(expected):
        raise ValueError('Built Poima.Gameplay.dll must exactly match the installed authoring SDK.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--type', required=True, dest='game_type')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--dotnet', default='dotnet')
    parser.add_argument('--rid', choices=['linux-x64', 'win-x64'])
    parser.add_argument('--engine-version')
    parser.add_argument('--authoring-pack', type=Path, help='Inventoried installed NativeAOT authoring tools.')
    parser.add_argument('--authoring-sha256', help='Expected authoring.json identity (requires --authoring-pack).')
    parser.add_argument('--work', type=Path, help='New directory for retained build intermediates (default: temporary directory).')
    parser.add_argument('--distribution', action='store_true',
                        help='Use stable debug paths for a source-checkout Windows release.')
    args = parser.parse_args()
    if args.distribution and args.authoring_pack is not None:
        parser.error('--distribution requires the source checkout.')
    if args.authoring_sha256 is not None and args.authoring_pack is None:
        raise ValueError('--authoring-sha256 requires --authoring-pack.')
    pack = None
    if args.authoring_pack is not None:
        # Importing a validator from the pack must leave its exact inventory intact.
        sys.dont_write_bytecode = True
        # Windows embeddable Python isolates sys.path from the script location.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from authoring_pack import load_pack
        pack = load_pack(args.authoring_pack, expected_sha256=args.authoring_sha256)
    project = args.project.resolve(strict=True)
    if pack is not None and (args.output.is_symlink() or getattr(args.output, 'is_junction', lambda: False)()):
        raise ValueError('Output already exists as a linked path.')
    output = args.output.resolve() if pack is not None else args.output.absolute()
    if output.exists():
        raise ValueError('Output already exists; artifacts are published into a new directory.')
    rid = args.rid or ('win-x64' if os.name == 'nt' else 'linux-x64')
    if args.distribution and rid != 'win-x64':
        parser.error('--distribution requires a Windows x64 publication.')
    if (rid == 'win-x64') != (os.name == 'nt') or platform.machine().lower() not in ('x86_64', 'amd64'):
        raise ValueError('NativeAOT publishing requires an x64 host matching the requested operating system.')
    dotnet = str(Path(args.dotnet).resolve()) if Path(args.dotnet).is_file() else args.dotnet
    version = args.engine_version
    if not version:
        version = pack.engine_version if pack is not None else re.search(r'project\(poima\s+VERSION\s+([^\s)]+)', (ROOT / 'CMakeLists.txt').read_text(), re.I).group(1)
    if len(version)>128 or not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise ValueError('Engine version must use numeric major.minor.patch.')
    temporary = None
    if args.work:
        work = args.work.resolve() if pack is not None else args.work.absolute()
        if pack is not None:
            pack_isolation(pack, project, output, work)
        work.mkdir(parents=True, exist_ok=False)
    else:
        if pack is not None:
            # Refuse a temporary parent inside either immutable input before
            # creating even an empty build directory there.
            parent = Path(tempfile.gettempdir()).resolve()
            if parent.is_relative_to(pack.root) or parent.is_relative_to(project.parent):
                raise ValueError('Temporary build work must be outside the pack and project directory.')
        temporary = tempfile.TemporaryDirectory(prefix='poima-native-game-')
        work = Path(temporary.name)
        if pack is not None:
            pack_isolation(pack, project, output, work.resolve())
    # The generated project lives outside repo Directory.Build.props, so every
    # compilation contract is explicit and independent of ambient working paths.
    build_paths = []
    windows_symbols = ''
    if args.distribution:
        # The embedded Python distribution does not search the script directory.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from distribution_build import compiler_arguments
        build_paths = compiler_arguments(ROOT, work)
        windows_symbols = '''
    <LinkerArg Include="/PDBALTPATH:Poima.NativeGame.pdb" />
    <LinkerArg Include="/Brepro" />'''
    built = work / 'game'
    context = {} if pack is None else {'cwd': project.parent, 'authoring_root': pack.root}
    # Release builds may run Windows .NET over a checkout also used by
    # Linux .NET. Keep its restore and reference assemblies out of shared obj.
    game_artifacts = work / 'game-artifacts'
    isolated_artifacts = pack is not None or args.distribution
    game_build_options = ['--artifacts-path', game_artifacts] if isolated_artifacts else []
    game_query_options = ['-p:ArtifactsPath='+str(game_artifacts), '-p:UseArtifactsOutput=true',
                          '-p:Configuration=Release'] if isolated_artifacts else []
    if pack is not None:
        pack.verify()
    build(dotnet, 'build', project, '-c', 'Release', '-o', built, '--nologo',
          *build_paths, *game_build_options, **context)
    name = build(dotnet, 'msbuild', project, '-getProperty:AssemblyName', '-nologo',
                 *game_query_options, capture=True, **context)
    assembly = built / (name + '.dll')
    if not assembly.is_file():
        raise ValueError('Selected project produced no game assembly: ' + str(assembly))
    sdk = built / 'Poima.Gameplay.dll'
    if not sdk.is_file():
        raise ValueError('Selected project must copy its Poima.Gameplay SDK dependency to the build output: ' + str(sdk))
    generated = work / 'generated'
    if pack is None:
        generator = ROOT / 'managed/Poima.NativeGame.Generator/Poima.NativeGame.Generator.csproj'
        artifacts = ['--artifacts-path', work / 'generator-artifacts'] if args.distribution else []
        build(dotnet, 'build', generator, '-c', 'Release', '-o', work / 'generator', '--nologo', *build_paths, *artifacts)
        run([dotnet, work / 'generator/Poima.NativeGame.Generator.dll', assembly, args.game_type, generated], ROOT)
        entry = ROOT / 'managed/Poima.NativeGame/Entry.cs'
    else:
        pack.verify()
        pack_sdk_matches(sdk, pack)
        run([dotnet, pack.resource('tools/native-generator/Poima.NativeGame.Generator.dll'),
             assembly, args.game_type, generated], project.parent)
        entry = pack.resource('native/Entry.cs')
    schema = json.loads((generated / 'schema.json').read_text())
    requirements = generated_requirements(generated / 'requirements.json')
    # Referencing the original project preserves source and dependency semantics;
    # the linker sees direct calls to the exact game and state types. Binary SDK
    # references do not propagate through ProjectReference, so bind Entry.cs and
    # generated calls to the same SDK copied by the selected game's build.
    project_xml = f'''<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <TargetFramework>net10.0</TargetFramework><LangVersion>14.0</LangVersion>
    <Nullable>enable</Nullable><ImplicitUsings>enable</ImplicitUsings><AllowUnsafeBlocks>true</AllowUnsafeBlocks>
    <TreatWarningsAsErrors>true</TreatWarningsAsErrors><Deterministic>true</Deterministic>
    <AssemblyName>Poima.NativeGame</AssemblyName><PublishAot>true</PublishAot><NativeLib>Shared</NativeLib>
    <StripSymbols>true</StripSymbols><IlcTreatWarningsAsErrors>true</IlcTreatWarningsAsErrors>
  </PropertyGroup>
  <ItemGroup>
    <ProjectReference Include="{escape(str(project), {chr(34): "&quot;"})}" />
    <Reference Include="Poima.Gameplay"><HintPath>{escape(str(sdk))}</HintPath></Reference>{windows_symbols}
    <Compile Include="{escape(str(entry), {chr(34): '&quot;'})}" Link="Entry.cs" />
  </ItemGroup>
</Project>
'''
    generated_project = generated / 'Poima.NativeGame.csproj'
    generated_project.write_text(project_xml, encoding='utf-8')
    published = work / 'publish'
    if not isolated_artifacts:
        build(dotnet, 'publish', generated_project, '-c', 'Release', '-r', rid, '-o', published, '--nologo')
        assets_path = generated / 'obj/project.assets.json'
    else:
        if pack is not None:
            pack.verify()
        publish_artifacts = work / 'publish-artifacts'
        build(dotnet, 'publish', generated_project, '-c', 'Release', '-r', rid, '-o', published, '--nologo',
              '--artifacts-path', publish_artifacts, *build_paths, **context)
        if pack is not None:
            pack.verify()
        selected_assets = build(dotnet, 'msbuild', generated_project, '-getProperty:ProjectAssetsFile', '-nologo',
            '-p:ArtifactsPath='+str(publish_artifacts), '-p:UseArtifactsOutput=true',
            '-p:Configuration=Release', '-p:RuntimeIdentifier='+rid, capture=True, **context)
        assets_path = Path(selected_assets)
        if not assets_path.is_absolute() or not assets_path.resolve(strict=True).is_relative_to(work.resolve()):
            scope = 'installed publication' if pack is not None else 'distribution publication'
            raise ValueError(f'Resolved NativeAOT assets must be inside {scope} work.')

    library_name = 'Poima.NativeGame.dll' if rid == 'win-x64' else 'Poima.NativeGame.so'
    library = published / library_name
    if not library.is_file():
        raise ValueError('NativeAOT shared library was not produced.')
    # Never silently drop extra runtime dependencies emitted by a project.
    # Symbols are development-only; all other payloads need an explicit policy.
    allowed = {library_name, library_name + '.dbg', 'Poima.NativeGame.pdb'}
    unexpected = [p.name for p in published.iterdir() if p.name not in allowed and p.suffix.lower() not in ('.pdb', '.dbg')]
    if unexpected:
        raise ValueError('Additional publish payloads require explicit dependency packaging: ' + ', '.join(unexpected))
    if pack is not None:
        pack.verify()
    output.parent.mkdir(parents=True, exist_ok=True)
    # Keep staging filenames under the compiler's work root. The final output
    # can already be deep inside a creator project, and a longer staging name
    # can push Windows notice copies past the filesystem API's path limit.
    stage = Path(tempfile.mkdtemp(prefix='artifact-', dir=work))
    try:
        shutil.copy2(library, stage / library_name)
        if schema.get("components"):
            shutil.copy2(generated / "game.poima-components.json", stage / "game.poima-components.json")
        notices = stage / 'notices'
        notices.mkdir()
        shutil.copy2(pack.resource('notices/POIMA-LICENSE.txt') if pack is not None else ROOT / 'LICENSE', notices / 'POIMA-LICENSE.txt')
        shutil.copy2(pack.resource('notices/POIMA-THIRD-PARTY-NOTICES.md') if pack is not None else ROOT / 'THIRD_PARTY_NOTICES.md', notices / 'POIMA-THIRD-PARTY-NOTICES.md')
        # NativeAOT incorporates .NET runtime code; retain official SDK runtime
        # license and third-party notices, not only the engine's notices.
        assets = json.loads(assets_path.read_text())
        package_roots = [Path(path) for path in assets['packageFolders']]
        downloads = assets['project']['frameworks']['net10.0']['downloadDependencies']
        for package, label in [('Microsoft.NETCore.App.Runtime.' + rid, 'DOTNET-RUNTIME'),
                               ('Microsoft.NETCore.App.Runtime.NativeAOT.' + rid, 'DOTNET-NATIVEAOT')]:
            resolved = next((p for p in downloads if p['name'].lower() == package.lower()), None)
            if resolved is None:
                raise ValueError('Resolved publish assets omit runtime package ' + package)
            bounds = resolved['version'].strip('[]').split(',')
            if len(bounds) != 2 or bounds[0].strip() != bounds[1].strip():
                raise ValueError('Runtime package version is not exactly resolved: ' + str(resolved))
            package_version = bounds[0].strip()
            package_path = next((root / package.lower() / package_version for root in package_roots
                                 if (root / package.lower() / package_version).is_dir()), None)
            if package_path is None:
                raise ValueError('Resolved .NET runtime package is missing: ' + package + '/' + package_version)
            for original, suffix in [('LICENSE.TXT', 'LICENSE.txt'), ('THIRD-PARTY-NOTICES.TXT', 'THIRD-PARTY-NOTICES.txt')]:
                source = package_path / original
                if not source.is_file():
                    raise ValueError('Resolved .NET runtime notice is missing: ' + str(source))
                shutil.copy2(source, notices / (label + '-' + package_version + '-' + suffix))
        files = []
        for path in sorted(p for p in stage.rglob('*') if p.is_file()):
            payload = path.read_bytes()
            files.append(dict(path=path.relative_to(stage).as_posix(), size=len(payload), sha256=hashlib.sha256(payload).hexdigest(), role='library' if path.name == library_name else 'metadata' if path.name == 'game.poima-components.json' else 'notice'))
        descriptor = dict(format='poima.native-gameplay', version=2, engine_version=version,
                          target_os='Windows' if rid == 'win-x64' else 'Linux', target_arch='x86_64',
                          call_version=requirements['call_version'], call_bytes=requirements['call_bytes'],
                          services_version=requirements['services_version'], minimum_services_bytes=requirements['services_bytes'],
                          required_features=['baseline_v7'] + (['gameplay_persistence_v1'] if 'persistent' in schema else [])
                          + (['component_collections_v1'] if any(c.get('version') == 2 for c in schema.get('components', [])) else [])
                          + [v for v in requirements['features'] if v != 'baseline_v7'], entry='poima_gameplay_entry',
                          library=library_name, identity=schema['identity'], type=args.game_type,
                          schema=schema, files=files)
        (stage / 'native-gameplay.json').write_text(json.dumps(descriptor, indent=2) + '\n', encoding='utf-8')
        # Reserve a new destination atomically. POSIX rename would replace an
        # empty directory racing the final check; mkdir never does. The marker
        # and manifest-last policy make incomplete publication uninspectable.
        if pack is not None:
            pack.verify()
        output.mkdir(exist_ok=False)
        marker = output / '.poima-publishing'
        with marker.open('x', encoding='utf-8') as handle:
            handle.write('Incomplete NativeAOT artifact publication.\n')
        for directory in sorted(path for path in stage.rglob('*') if path.is_dir()):
            (output / directory.relative_to(stage)).mkdir(exist_ok=False)
        payloads = sorted(path for path in stage.rglob('*') if path.is_file() and path.name != 'native-gameplay.json')
        payloads.append(stage / 'native-gameplay.json')
        for source in payloads:
            with source.open('rb') as incoming, (output / source.relative_to(stage)).open('xb') as outgoing:
                shutil.copyfileobj(incoming, outgoing)
        # Removing this marker is the only step that exposes a valid artifact.
        if pack is not None:
            pack.verify()
        marker.unlink()
    finally:
        # Cleanup must neither replace an earlier failure nor report a failed
        # publication after the completed artifact is already visible.
        for cleanup in (lambda: shutil.rmtree(stage) if stage.exists() else None,
                        lambda: temporary.cleanup() if temporary else None):
            try:
                cleanup()
            except OSError as error:
                print('Warning: native gameplay build cleanup failed: ' + str(error), file=sys.stderr)
    print(json.dumps(dict(artifact=str(output / 'native-gameplay.json'), target=rid, schema=schema)))


if __name__ == '__main__':
    main()
