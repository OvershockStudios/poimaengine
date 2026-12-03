#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Portable native-install selection/staging checks; no compiler or GUI needed."""
import importlib.util
import json
import os
import stat
import shutil
from pathlib import Path
import sys
import tempfile
import unittest
from zipfile import ZipFile
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import build_windows_release as release
from authoring_pack import PAYLOAD_ROLES
from package_windows_preview import package_preview, verify_runtime_selection
from distribution_build import compiler_arguments
spec = importlib.util.spec_from_file_location('desktop_payload_under_test', ROOT/'scripts/build_desktop.py')
desktop = importlib.util.module_from_spec(spec)
spec.loader.exec_module(desktop)
VERSION = '0.0.191'


def installed(root, *, audio=True):
    (root/'bin').mkdir(parents=True)
    (root/'share/poima').mkdir(parents=True)
    document = {'format': 'poima.runtime', 'version': 1, 'engine_version': VERSION,
                'target_os': 'Windows', 'target_arch': 'x86_64', 'executable': 'bin/poima.exe',
                'features': {'simulation': True, 'renderer': True, 'managed': True,
                             'audio': audio, 'editor': False}}
    (root/'runtime.json').write_text(json.dumps(document))
    for name in ['poima.exe', 'poima_desktop.dll'] + (['phonon.dll'] if audio else []):
        (root/'bin'/name).write_bytes(('installed '+name).encode())
    for name in ('LICENSE', 'THIRD_PARTY_NOTICES.md', 'TRADEMARKS.md'):
        (root/'share/poima'/name).write_text('notice '+name)
    return document


class InstalledPayloadTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.install = self.root/'installed'
        self.document = installed(self.install)
        self.stage = self.root/'stage'
        self.stage.mkdir()

    def rewrite(self):
        (self.install/'runtime.json').write_text(json.dumps(self.document))

    def test_uses_install_bin_even_with_different_flat_artifacts(self):
        # Both a build-root and install-root flat file are irrelevant. A target
        # output subdirectory is CMake's responsibility, not a Python guess.
        build = self.root/'build'
        build.mkdir()
        for name in ('poima.exe', 'poima_desktop.dll', 'phonon.dll'):
            (build/name).write_bytes(b'stale build artifact')
            (self.install/name).write_bytes(b'wrong install-root artifact')
        result = desktop.copy_installed_native(self.install, self.stage, VERSION)
        self.assertEqual(set(result['files']), {'poima.exe', 'poima_desktop.dll', 'phonon.dll'})
        for name, identity in result['files'].items():
            self.assertEqual((self.stage/name).read_bytes(), (self.install/'bin'/name).read_bytes())
            self.assertEqual(identity['sha256'], desktop.digest(self.stage/name))
        self.assertEqual((build/'poima.exe').read_bytes(), b'stale build artifact')

    def test_valid_install_needs_no_flat_build_files(self):
        result = desktop.installed_native_payload(self.install, VERSION)
        self.assertEqual(result['engine_version'], VERSION)
        self.assertEqual(len(result['files']), 3)
        self.assertFalse((self.root/'build').exists())

    def test_missing_native_file_never_falls_back_to_flat_file(self):
        for name in ('poima.exe', 'poima_desktop.dll', 'phonon.dll'):
            with self.subTest(name=name):
                original = (self.install/'bin'/name).read_bytes()
                (self.install/'bin'/name).unlink()
                (self.install/name).write_bytes(b'cannot replace missing installed binary')
                with self.assertRaisesRegex(RuntimeError, 'Missing installed native payload'):
                    desktop.copy_installed_native(self.install, self.stage, VERSION)
                self.assertEqual(list(self.stage.iterdir()), [])
                (self.install/'bin'/name).write_bytes(original)

    def test_audio_false_does_not_require_audio_library(self):
        self.document['features']['audio'] = False
        self.rewrite()
        (self.install/'bin/phonon.dll').unlink()
        result = desktop.copy_installed_native(self.install, self.stage, VERSION)
        self.assertEqual(set(result['files']), {'poima.exe', 'poima_desktop.dll'})

    def test_version_must_match_selected_source(self):
        with self.assertRaisesRegex(RuntimeError, 'selected source version'):
            desktop.installed_native_payload(self.install, '0.0.190')
        (self.root/'CMakeLists.txt').write_text('project(Poima VERSION 0.0.191 LANGUAGES C CXX)\n')
        with mock.patch.object(desktop, 'ROOT', self.root):
            self.assertEqual(desktop.source_engine_version(), VERSION)

    def test_required_feature_types_and_enabled_flags(self):
        for feature, value in [('simulation', False), ('renderer', False), ('managed', False),
                               ('audio', 1), ('renderer', 1), ('navigation', 'true')]:
            with self.subTest(feature=feature, value=value):
                current = dict(self.document['features'])
                self.document['features'][feature] = value
                self.rewrite()
                with self.assertRaisesRegex(RuntimeError, 'Boolean feature flags'):
                    desktop.installed_native_payload(self.install, VERSION)
                self.document['features'] = current

    def test_layout_platform_and_descriptor_types(self):
        for key, value in [('executable', '../poima.exe'), ('executable', 'poima.exe'),
                           ('target_os', 'Linux'), ('target_arch', 'arm64'),
                           ('version', True), ('format', 'other')]:
            with self.subTest(key=key, value=value):
                original = self.document[key]
                self.document[key] = value
                self.rewrite()
                with self.assertRaisesRegex(RuntimeError, 'Windows x86_64 layout'):
                    desktop.installed_native_payload(self.install, VERSION)
                self.document[key] = original

    def test_required_installed_notice_missing_is_preflight_failure(self):
        (self.install/'share/poima/LICENSE').unlink()
        with self.assertRaisesRegex(RuntimeError, 'Missing installed native payload'):
            desktop.copy_installed_native(self.install, self.stage, VERSION)
        self.assertEqual(list(self.stage.iterdir()), [])

    def test_existing_stage_native_is_not_overwritten_or_partly_populated(self):
        target = self.stage/'poima_desktop.dll'
        target.write_bytes(b'preexisting managed-stage native file')
        before = desktop.inventory(self.stage)
        with self.assertRaisesRegex(RuntimeError, 'already contains a native payload'):
            desktop.copy_installed_native(self.install, self.stage, VERSION)
        self.assertEqual(desktop.inventory(self.stage), before)
        self.assertEqual(target.read_bytes(), b'preexisting managed-stage native file')

    def test_change_since_preflight_is_rejected_before_copy(self):
        expected = desktop.installed_native_payload(self.install, VERSION)
        (self.install/'bin/poima.exe').write_bytes(b'changed after selection')
        with self.assertRaisesRegex(RuntimeError, 'changed after preflight'):
            desktop.copy_installed_native(self.install, self.stage, VERSION, expected)
        self.assertEqual(list(self.stage.iterdir()), [])

    def pins(self):
        path = self.root/'runtime-hashes.json'
        path.write_text(json.dumps(desktop.inventory(self.install)))
        return path

    def reported_version(self, **overrides):
        version = {'version': VERSION, 'target_os': 'Windows', 'target_arch': 'x86_64'} | overrides
        return mock.Mock(stdout=json.dumps({'command': 'version', 'status': 'ok', 'result': version}).encode())

    def test_prebuilt_requires_expected_inventory_and_queries_installed_cli(self):
        pins = self.pins()
        with mock.patch.object(desktop.subprocess, 'run', return_value=self.reported_version()) as run:
            selected = desktop.verify_prebuilt_runtime(self.install, pins, VERSION)
            self.assertEqual(run.call_args.args[0], [str(self.install/'bin/poima.exe'), '--version'])
            self.assertEqual(selected.hashes, desktop.inventory(self.install))
            (self.install/'bin/poima_desktop.dll').write_bytes(b'stale bridge')
            with self.assertRaisesRegex(ValueError, 'expected installed inventory: bin/poima_desktop.dll'):
                desktop.verify_prebuilt_runtime(self.install, pins, VERSION)
            self.assertEqual(run.call_count, 1)

    def test_prebuilt_rejects_unpinned_or_missing_files(self):
        pins = self.pins()
        catalog = json.loads(pins.read_bytes())
        del catalog['bin/phonon.dll']
        pins.write_text(json.dumps(catalog))
        with self.assertRaisesRegex(ValueError, 'expected installed inventory: bin/phonon.dll'):
            desktop.verify_prebuilt_runtime(self.install, pins, VERSION)
        (self.install/'bin/phonon.dll').unlink()
        with self.assertRaisesRegex(RuntimeError, 'Missing installed native payload'):
            desktop.verify_prebuilt_runtime(self.install, pins, VERSION)

    def test_prebuilt_rejects_incompatible_actual_cli_version(self):
        pins = self.pins()
        stale = self.reported_version(version='0.0.190')
        with mock.patch.object(desktop.subprocess, 'run', return_value=stale):
            with self.assertRaisesRegex(ValueError, 'installed CLI version or target differs'):
                desktop.verify_prebuilt_runtime(self.install, pins, VERSION)

    def test_prebuilt_identity_guards_desktop_and_complete_export(self):
        with mock.patch.object(desktop.subprocess, 'run', return_value=self.reported_version()):
            prebuilt = desktop.verify_prebuilt_runtime(self.install, self.pins(), VERSION)
        selected = {name: props['sha256'] for name, props in prebuilt.native_payload['files'].items()}
        selected.update({name.replace('share/poima/', 'licenses/engine/', 1): value
                         for name, value in prebuilt.hashes.items() if name.startswith('share/poima/')})
        exported = {'runtime/'+name: value for name, value in prebuilt.hashes.items()}
        verify_runtime_selection(selected, exported, prebuilt)
        with self.assertRaisesRegex(ValueError, 'Desktop payload differs'):
            verify_runtime_selection(selected | {'poima_desktop.dll': 'other'}, exported, prebuilt)
        with self.assertRaisesRegex(ValueError, 'Exported sample runtime differs'):
            verify_runtime_selection(selected, exported | {'runtime/runtime.json': 'other'}, prebuilt)

    def test_sample_uses_same_prebuilt_cli_and_export_root_without_cmake(self):
        work = self.root/'release'
        work.mkdir()
        collection = self.root/'collection'
        collection.mkdir()
        (collection/'world.jsonl').write_text(json.dumps({'id': 1}))
        requests = []
        embedded_files = {'python.exe': b'python', 'pythonw.exe': b'pythonw', 'python313.dll': b'dll'}

        def run(argv, work_path, label, *, data=None):
            requests.append((label, argv))
            if label == 'collection-world':
                Path(argv[-1]).write_text('{}')
                reply = work_path/'world-response'
                reply.write_text(json.dumps({'id': 1, 'result': {}}))
                return reply

        with mock.patch.object(desktop.subprocess, 'run', return_value=self.reported_version()):
            prebuilt = desktop.verify_prebuilt_runtime(self.install, self.pins(), VERSION)
        with mock.patch.object(release, 'win', side_effect=str), \
                mock.patch.object(release, 'COLLECTION', collection), \
                mock.patch.object(release, 'embedded_python_files', return_value=embedded_files), \
                mock.patch.object(release, 'run', side_effect=run):
            release.build_sample(work, self.root/'python.zip', self.root/'dotnet.exe', prebuilt)
        calls = dict(requests)
        self.assertNotIn('runtime', calls)
        self.assertIn('--distribution', calls['collection-native-aot'])
        publisher = calls['collection-native-aot'][0]
        self.assertEqual(publisher, work/'python/python.exe')
        self.assertEqual(publisher.read_bytes(), b'python')
        if os.name == 'posix':
            self.assertTrue(publisher.stat().st_mode & stat.S_IXUSR)
            self.assertFalse((publisher.parent/'pythonw.exe').stat().st_mode & stat.S_IXUSR)
            self.assertFalse((publisher.parent/'python313.dll').stat().st_mode & stat.S_IXUSR)
        self.assertEqual(calls['collection-world'][0], self.install/'bin/poima.exe')
        export = calls['collection-export']
        self.assertEqual(export[0], self.install/'bin/poima.exe')
        self.assertEqual(export[export.index('--runtime')+1], str(self.install))

    def test_distribution_maps_child_work_before_checkout(self):
        source = self.root/'source location'
        work = source/'scratch'
        args = compiler_arguments(source, work)
        self.assertEqual(args[0], '-p:ContinuousIntegrationBuild=true')
        self.assertEqual(args[1], f'-p:PathMap="{work.resolve()}{os.sep}=/_/work/,' +
                                  f'{source.resolve()}{os.sep}=/_/poima/"')

    def test_prebuilt_release_stages_on_destination_volume(self):
        work = self.root/'work'
        work.mkdir()
        destination = self.root/'elsewhere'/'release'
        runtime = mock.Mock()
        staged_paths = []

        def assembly(work_path, staged, python, version, prebuilt):
            self.assertEqual(work_path, work)
            self.assertEqual(staged.parent.parent, destination.parent)
            self.assertIs(prebuilt, runtime)
            product = staged/'engine.zip'
            product.write_bytes(b'package evidence')
            staged_paths.append(staged.parent)
            return {'assets': [{'name': product.name, 'sha256': desktop.digest(product)}]}

        with mock.patch.object(release, 'assemble_release', side_effect=assembly):
            receipt = release.publish_release(work, destination, self.root/'python.zip', VERSION, runtime)
        self.assertEqual((destination/'engine.zip').read_bytes(), b'package evidence')
        self.assertEqual(json.loads((destination/'release.json').read_bytes()), receipt)
        self.assertEqual(len(staged_paths), 1)
        self.assertFalse(staged_paths[0].exists())
        self.assertEqual(list(work.iterdir()), [])

    def test_detached_desktop_release_matches_complete_input_and_retries(self):
        prebuilt = desktop.PrebuiltRuntime(self.install, desktop.inventory(self.install),
                                          desktop.installed_native_payload(self.install, VERSION))
        detached, complete, sample = (self.root/name for name in ('detached', 'complete', 'sample'))
        for stage in (detached, complete):
            stage.mkdir()
            (stage/'Poima.Editor.exe').write_bytes(b'managed')
        desktop.copy_installed_native(self.install, complete, VERSION)
        shutil.copytree(self.install/'share/poima', complete/'licenses/engine')
        for stage in (detached, complete):
            receipt = {'format': 'poima.desktop-build', 'version': 1, 'native_version': VERSION,
                       'files': desktop.inventory(stage)}
            if stage == detached:
                receipt['release_runtime'] = prebuilt.hashes
            (stage/desktop.MANIFEST).write_text(json.dumps(receipt))
        shutil.copytree(self.install, sample/'runtime')
        (sample/'content').mkdir()
        (sample/'content/world.json').write_text('{}')
        (sample/'game.json').write_text(json.dumps({
            'format': 'poima.game', 'name': 'Collection Room',
            'engine': dict(version=VERSION, target_os='Windows', target_arch='x86_64',
                           executable='runtime/bin/poima.exe'),
        }))
        control = self.root/'complete.zip'
        planned = self.root/'detached.zip'
        with mock.patch('package_windows_preview.source_engine_version', return_value=VERSION):
            package_preview(complete, sample, control, prebuilt=prebuilt)
            with self.assertRaisesRegex(ValueError, 'requires a pinned'):
                package_preview(detached, sample, planned)
            alternate_pins = {**prebuilt.hashes, 'bin/poima.exe': '0'*64}
            alternate = desktop.PrebuiltRuntime(self.install, alternate_pins, prebuilt.native_payload)
            with self.assertRaisesRegex(ValueError, 'different runtime inventory'):
                package_preview(detached, sample, planned, prebuilt=alternate)
            with self.assertRaisesRegex(ValueError, 'outside the input trees'):
                package_preview(detached, sample, self.install/'package.zip', prebuilt=prebuilt)
            executable = self.install/'bin/poima.exe'
            original = executable.read_bytes()
            executable.unlink()
            with self.assertRaisesRegex(ValueError, 'changed since selection'):
                package_preview(detached, sample, planned, prebuilt=prebuilt)
            executable.write_bytes(b'different')
            with self.assertRaisesRegex(ValueError, 'changed since selection'):
                package_preview(detached, sample, planned, prebuilt=prebuilt)
            executable.write_bytes(original)
            overlap = detached/'Poima.exe'
            overlap.write_bytes(b'collision')
            detached_manifest = detached/desktop.MANIFEST
            original_manifest = detached_manifest.read_bytes()
            receipt = json.loads(original_manifest)
            receipt['files'][overlap.name] = desktop.digest(overlap)
            detached_manifest.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError, 'overlaps the prebuilt'):
                package_preview(detached, sample, planned, prebuilt=prebuilt)
            detached_manifest.write_bytes(original_manifest)
            overlap.unlink()
            self.assertFalse(planned.exists())
            package_preview(detached, sample, planned, prebuilt=prebuilt)
        self.assertEqual(control.read_bytes(), planned.read_bytes())
        self.assertEqual(desktop.inventory(self.install), prebuilt.hashes)
        self.assertFalse((detached/'poima.exe').exists())

    def test_authoring_preview_ships_optional_gameplay_sources(self):
        stage, sample, authoring = (self.root/name for name in ('desktop', 'sample', 'authoring'))
        stage.mkdir()
        (stage/'Poima.Editor.exe').write_bytes(b'editor')
        (stage/'poima.exe').write_bytes(b'cli')
        (stage/desktop.MANIFEST).write_text(json.dumps({
            'format': 'poima.desktop-build', 'version': 1, 'native_version': VERSION,
            'files': desktop.inventory(stage),
        }))
        shutil.copytree(self.install, sample/'runtime')
        (sample/'content').mkdir()
        (sample/'content/world.json').write_text('{}')
        (sample/'game.json').write_text(json.dumps({
            'format': 'poima.game', 'name': 'Collection Room',
            'engine': dict(version=VERSION, target_os='Windows', target_arch='x86_64',
                           executable='runtime/bin/poima.exe'),
        }))
        payloads = []
        for name, role in sorted(PAYLOAD_ROLES.items()):
            path = authoring/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'fixture')
            payloads.append(dict(path=name, size=7, sha256=desktop.digest(path), role=role))
        (authoring/'authoring.json').write_text(json.dumps({
            'format': 'poima.authoring-tools', 'version': 1, 'engine_version': VERSION,
            'framework': 'net10.0', 'language': '14.0', 'files': payloads,
        }))
        embed = self.root/'embedded.zip'
        with ZipFile(embed, 'x') as bundle:
            bundle.writestr('python.exe', b'publisher')
            bundle.writestr('LICENSE.txt', b'notice')
        full, plain = self.root/'creator.zip', self.root/'preview.zip'
        with mock.patch('package_windows_preview.source_engine_version', return_value=VERSION), \
                mock.patch('package_windows_preview.PYTHON_EMBED_SHA256', desktop.digest(embed)):
            package_preview(stage, sample, full, authoring, embed)
            package_preview(stage, sample, plain)
        prefix = f'Poima-{VERSION}-Windows-x64/'
        with ZipFile(full) as bundle:
            for name in ('ai', 'weather', 'interaction'):
                project_sources = sorted((ROOT/'packages'/name).glob('*.cs'))
                self.assertTrue(project_sources)
                base = prefix+f'authoring-sources/{name}/'
                self.assertEqual(sorted(Path(path).name for path in bundle.namelist()
                                        if path.startswith(base) and path.endswith('.cs')),
                                 [path.name for path in project_sources])
                for source in project_sources:
                    self.assertEqual(bundle.read(base+source.name), source.read_bytes())
            interaction = prefix+'authoring-sources/interaction/'
            self.assertIn(interaction+'FocusedUse.cs', bundle.namelist())
            self.assertEqual(bundle.read(interaction+'README.md'),
                             (ROOT/'packages/interaction/README.md').read_bytes())
            ai_path = prefix+'authoring-sources/ai/'
            ai_readme = bundle.read(ai_path+'README.md')
            self.assertIn(b'(WATER_CROSSING.md)', ai_readme)
            self.assertIn(b'(NAVIGATION_FOLLOWER.md)', ai_readme)
            self.assertIn(b'(DAILY_DESTINATIONS.md)', ai_readme)
            for guide in ('WATER_CROSSING.md', 'NAVIGATION_FOLLOWER.md', 'DAILY_DESTINATIONS.md'):
                installed = Path(bundle.extract(ai_path+guide, self.root/'extracted-guide'))
                self.assertEqual(installed.read_bytes(), (ROOT/'packages/ai'/guide).read_bytes())
            self.assertIn(ai_path+'NavigationFollower.cs', bundle.namelist())
            for guide in ('WEATHER_CYCLE.md', 'NAVIGATION.md'):
                self.assertEqual(bundle.read(prefix+'reference/'+guide), (ROOT/'docs'/guide).read_bytes())
            self.assertIn(b'authoring-sources/ai', bundle.read(prefix+'reference/CREATOR_GAMEPLAY.md'))
            self.assertEqual(bundle.read(prefix+'authoring/authoring.json'),
                             (authoring/'authoring.json').read_bytes())
            resources = {
                'poima-hand.cmd': 'scripts/poima-hand.cmd',
                'hand/command.py': 'scripts/installed_hand_command.py',
                'hand/README.md': 'docs/WINDOWS_HAND_AUTHORING.md',
                'hand/tools/python/poima_client/__init__.py': 'tools/python/poima_client/__init__.py',
            }
            for script in ('author.py', 'author_measured_pose.py', 'fit_planar.py', 'measure_pose.py',
                           'probe_fingertip.py', 'review_limits.py'):
                source_path = 'examples/hand-grip/'+script
                resources['hand/'+source_path] = source_path
            for path, source in resources.items():
                self.assertEqual(bundle.read(prefix+path), (ROOT/source).read_bytes())
        with ZipFile(plain) as bundle:
            self.assertFalse(any(path.startswith(prefix+'authoring-sources/') for path in bundle.namelist()))
            self.assertFalse(any(path.startswith(prefix+'hand/') for path in bundle.namelist()))
            self.assertNotIn(prefix+'poima-hand.cmd', bundle.namelist())

    def test_main_rejects_bad_install_before_managed_publish_or_activation(self):
        checkout = self.root/'checkout'
        output = checkout/'build/desktop'
        output.mkdir(parents=True)
        (checkout/'CMakeLists.txt').write_text('project(Poima VERSION 0.0.191 LANGUAGES C CXX)\n')
        sdk = checkout/'.cache/toolchains/dotnet-10.0.404/dotnet'
        sdk.parent.mkdir(parents=True)
        sdk.write_bytes(b'not executed')
        (output/'Poima.Editor.exe').write_bytes(b'previous public candidate')
        manifest = {'format': 'poima.desktop-build', 'version': 1,
                    'files': desktop.inventory(output)}
        (output/desktop.MANIFEST).write_text(json.dumps(manifest))
        pointer = checkout/'build/desktop-current.txt'
        pointer.write_bytes(b'previous launcher pointer\n')
        before = desktop.inventory(output)
        calls = []

        def command(argv, **kwargs):
            calls.append(list(map(str, argv)))
            self.assertEqual(argv[:2], ['cmake', '--install'])
            self.assertEqual(argv[-1], '--strip')
            prefix = Path(argv[argv.index('--prefix')+1])
            installed(prefix)
            (prefix/'bin/poima_desktop.dll').unlink()

        with mock.patch.object(desktop, 'ROOT', checkout), \
                mock.patch.object(sys, 'argv', ['build_desktop.py', '--skip-native', '--output', str(output)]), \
                mock.patch.object(desktop.subprocess, 'run', side_effect=command):
            with self.assertRaisesRegex(RuntimeError, 'Missing installed native payload'):
                desktop.main()
        self.assertEqual(len(calls), 1)
        self.assertEqual(desktop.inventory(output), before)
        self.assertEqual(pointer.read_bytes(), b'previous launcher pointer\n')


if __name__ == '__main__':
    unittest.main()
