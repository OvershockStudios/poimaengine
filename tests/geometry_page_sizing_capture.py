#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare right-sized immutable Vulkan pages with the fixed-capacity renderer."""

import argparse
import json
from pathlib import Path
import tempfile
import traceback

import geometry_pages_capture as frozen
from rigid_mesh_lod_capture import WorldClient, digest, transform, uid
from solar_lighting_contract import VALIDATION_FAILURES, VALIDATION_LAYER


OLD_VERSION, NEW_VERSION = '0.0.479', '0.0.480'
EQUAL_FIELDS = ('sha256', 'camera_world', 'draws', 'visibility', 'viewmodel', 'uploads')
EXTRA_TEMPLATES = tuple(f'growth-{index}' for index in range(3))


def compare(current, baseline):
    assert current.keys() == baseline.keys(), (current.keys(), baseline.keys())
    for label, row in current.items():
        for key in EQUAL_FIELDS:
            assert row[key] == baseline[label][key], (label, key, row[key], baseline[label][key])


def page(allocations, count, reserved, written_meshes, live_meshes, retired=0):
    row = dict(allocate_buffers=allocations, pages=count, page_reserved_bytes=reserved,
               page_written_bytes=written_meshes*frozen.QUAD_BYTES,
               page_live_bytes=live_meshes*frozen.QUAD_BYTES)
    if retired:
        row['pages_retired'] = retired
    return row


class SizingFixture(frozen.GeometryFixture):
    def capture(self, client, label, **parameters):
        result, row = super().capture(client, label, **parameters)
        assert result['build_version'] == self.args.native_version, result['build_version']
        return result, row

    def check_pages(self, frames):
        """Check the original fixture without altering its evidence or .479 guard."""
        for label, expected in (
            ('tiny', page(2, 0, 0, 0, 0)),
            ('tiny-filled', page(2, 1, 2304, 8, 8)),
            ('tiny-emptied', page(0, 0, 0, 0, 0, retired=1)),
            ('tiny-refilled', page(2, 1, 2304, 8, 8)),
        ):
            assert frames[label]['metrics'] == expected, (label, frames[label]['metrics'], expected)
        for prefix in ('direct', 'gpu'):
            for stage, alloc, written, live in (
                ('cold', 2, 10, 10), ('born', 0, 11, 11), ('removed', 0, 11, 10),
                ('replaced', 0, 12, 11), ('returned', 0, 13, 11), ('no-mask', 0, 13, 10),
            ):
                row = frames[f'{prefix}-{stage}']
                assert row['metrics'] == page(alloc, 1, 3072, written, live), row

    def growth(self):
        self.world = self.project/'growth.json'
        with WorldClient.open(self.args.binary, self.native(self.world),
                              trace_directory=self.root/'growth-transport') as client:
            self.author(client, tiny=True)
            operations = []
            for index, name in enumerate(EXTRA_TEMPLATES):
                frozen.TEMPLATES[name] = uid(300+index)
                operations.append(dict(op='template.set', id=frozen.TEMPLATES[name], name=name, components=dict(
                    StaticMesh=self.mesh(client, 50+index, name,
                                         ((1, .3, .02), (.75, .04, .65), (.02, .7, 1))[index]),
                    Transform=transform(((index-1)*1.2, .85, 2)) | dict(scale=[.28, .22, 1]))))
            self.revision = self.transaction(client, self.revision, operations)['revision']
            self.start(client)
            self.structure_revision = 0
            anchor = self.profile_frame(client, 'growth-anchor', False)
            self.structure(client, add=frozen.RETIREMENT_TEMPLATES)
            self.profile_frame(client, 'growth-first-page', False)
            self.structure(client, add=EXTRA_TEMPLATES[:2])
            self.profile_frame(client, 'growth-full', False)
            last, = self.structure(client, add=EXTRA_TEMPLATES[2:])
            self.profile_frame(client, 'growth-overflow', False)
            self.structure(client, remove=(last,))
            self.profile_frame(client, 'growth-last-removed', False)
            returned, = self.structure(client, add=EXTRA_TEMPLATES[2:])
            self.profile_frame(client, 'growth-returned', False)
            assert last != returned
            assert self.call(client, 'runtime.capture.release', session_id=self.session)['released']
            self.call(client, 'runtime.stop', session_id=self.session)
        stderr = (self.root/'growth-transport'/'stderr.log').read_text(encoding='utf-8')
        assert VALIDATION_LAYER in stderr and all(marker not in stderr for marker in VALIDATION_FAILURES), stderr
        self.check_growth(anchor['renderer_id'])

    def check_growth(self, renderer_id):
        sized = self.args.native_version == NEW_VERSION
        reserve = 2304 if sized else frozen.PAGE_BYTES
        overflow_reserve = reserve + 512 if sized else reserve
        specification = (
            ('anchor', 1, 1, page(2, 0, 0, 0, 0)),
            ('first-page', 8, 9, page(2, 1, reserve, 8, 8)),
            ('full', 2, 11, page(0, 1, reserve, 10, 10)),
            ('overflow', 1, 12, page(2 if sized else 0, 2 if sized else 1, overflow_reserve, 11, 11)),
            ('last-removed', 0, 11, page(0, 1, reserve, 10 if sized else 11, 10, retired=int(sized))),
            ('returned', 1, 12, page(2 if sized else 0, 2 if sized else 1, overflow_reserve,
                                     11 if sized else 12, 11)),
        )
        frames = self.evidence['captures']
        previous_submission = 0
        for label, uploads, visible, expected in specification:
            row = frames['growth-'+label]
            assert row['renderer_id'] == renderer_id and row['reused'] is (label != 'anchor'), row
            assert row['submission'] > previous_submission, row
            previous_submission = row['submission']
            assert row['metrics'] == expected, (label, row['metrics'], expected)
            assert row['uploads'].get('meshes', 0) == uploads and row['draws']['camera_draws'] == visible, row
        images = {label: frames['growth-'+label]['sha256'] for label, *_ in specification}
        assert images['full'] == images['last-removed'] and images['overflow'] == images['returned'], images
        assert len({images[label] for label in ('anchor', 'first-page', 'full', 'overflow')}) == 4, images


def prior_report(path, args):
    data = json.loads(path.read_text(encoding='utf-8'))
    assert data['passed'] and (data['gpu'], data['lighting_path']) == (args.gpu, args.lighting_path), path
    versions = {row['result']['build_version'] for row in data['requests'] if row['method'] == 'runtime.capture'}
    assert versions == {OLD_VERSION}, (path, versions)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--gpu', required=True, type=int)
    parser.add_argument('--lighting-path', choices=('forward', 'deferred'), default='forward')
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--baseline', type=Path, help='Raw passing 0.0.479 frozen geometry_pages_capture.py report')
    parser.add_argument('--growth-baseline', type=Path, help='Raw passing 0.0.479 geometry_page_sizing_capture.py report')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    if bool(args.baseline) != bool(args.growth_baseline):
        parser.error('Pass both baseline reports for a 0.0.480 candidate, or neither for the 0.0.479 growth control.')
    args.native_version = NEW_VERSION if args.baseline else OLD_VERSION
    args.binary = args.binary.resolve()
    args.output.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix='geometry-page-sizing-', dir=args.output.resolve()))
    evidence = dict(format='poima.geometry-page-sizing.v1', passed=False, requests=[], captures={},
                    fixture_sha256=digest(Path(frozen.__file__)), verifier_sha256=digest(Path(__file__)),
                    executable_sha256=digest(args.binary), native_version=args.native_version,
                    gpu=args.gpu, lighting_path=args.lighting_path)
    try:
        if args.baseline:
            prior = prior_report(args.baseline, args)
            growth_baseline = prior_report(args.growth_baseline, args)
            assert growth_baseline['verifier_sha256'] == evidence['verifier_sha256'], args.growth_baseline
            assert prior['executable_sha256'] == growth_baseline['executable_sha256']
            evidence['baseline_report_sha256'] = digest(args.baseline)
            evidence['growth_baseline_report_sha256'] = digest(args.growth_baseline)
        fixture = SizingFixture(args, root, evidence)
        if args.baseline:
            fixture.run()
        fixture.growth()
        if args.growth_baseline:
            compare({name: row for name, row in evidence['captures'].items() if name.startswith('growth-')},
                    growth_baseline['captures'])
        evidence['passed'] = True
    except BaseException:
        evidence['failure'] = traceback.format_exc()
        raise
    finally:
        path = root/'evidence.json'
        path.write_text(json.dumps(evidence, indent=2, allow_nan=False)+'\n', encoding='utf-8')
        print(path)


if __name__ == '__main__':
    main()
