#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare completed capture pairs from terrain_foliage_traversal.py."""

import argparse
import json
from pathlib import Path
from statistics import median

from world_terrain_contract import file_hash


VERSIONS = ('0.0.474', '0.0.475')


def read(path):
    return json.loads(path.read_bytes())


def artifact_hashes(directory):
    return {path.name: file_hash(path) for path in sorted(directory.iterdir()) if path.is_file()}


def load_take(directory, workload_digest, labels):
    record = read(directory / 'evidence.json')
    assert record['workload_sha256'] == workload_digest, directory
    assert [frame['label'] for frame in record['route']] == labels, directory
    wire = directory / 'wire'
    responses = (wire / 'stdout.ndjson').read_text(encoding='utf-8').splitlines()
    assert json.loads(responses[-1])['result']['closed'], directory
    stderr = (wire / 'stderr.log').read_text(encoding='utf-8')
    assert 'Inserted device layer "VK_LAYER_KHRONOS_validation"' in stderr, directory
    assert not any(marker in stderr for marker in (
        'VUID-', 'Validation Error', 'Validation Warning', 'SYNC-HAZARD')), stderr

    reports = [frame['report'] for frame in record['route']]
    for frame in record['route']:
        assert file_hash(directory / f"{frame['label']}.bmp") == frame['image_sha256'], frame['label']
    assert all(report['hardware'] and report['nvrhi_errors'] == 0 and report['frames_presented'] == 1
               for report in reports), directory
    assert [report['renderer_reused'] for report in reports] == [False] + [True] * (len(labels) - 1)
    diagnostics = [report['render_diagnostics'] for report in reports]
    assert [diag['completed_submissions'] for diag in diagnostics] == list(range(1, len(labels) + 1))
    identities = [diag['frame_execution'] for diag in diagnostics]
    assert len({diag['renderer_id'] for diag in identities}) == 1, directory
    submissions = [diag['last_completed_submission_id'] for diag in identities]
    assert submissions == sorted(set(submissions)), directory
    return record


def capture_statistics(record, directory):
    route = record['route']
    initial = route[0]
    outbound = []
    warm_or_return = []
    for frame in route[1:]:
        if frame['label'].startswith('outbound-') or frame['label'] == 'b-first':
            outbound.append(frame)
        else:
            warm_or_return.append(frame)

    def uploads(frames):
        return {key: sum(frame['upload_counters'][key] for frame in frames)
                for key in initial['upload_counters']}

    def sample_range(values):
        return [min(values), max(values)]

    assert len(outbound) == 7 and len(warm_or_return) == 9
    assert all(frame['upload_counters']['batches'] for frame in outbound)
    assert not any(uploads(warm_or_return).values())
    prepare = [frame['report']['render_diagnostics']['cpu']['prepare']['last_ms'] for frame in outbound]
    upload_ms = [frame['upload_cpu_ns'] / 1e6 for frame in outbound]
    return dict(
        binary_sha256=record['binary_sha256'],
        raw_capture_manifest_sha256=file_hash(directory / 'evidence.json'),
        raw_wire_sha256=artifact_hashes(directory / 'wire'),
        session_closed=True, renderer_completed_submissions=len(route),
        first_view_upload=uploads([initial]), outbound_reveal_upload=uploads(outbound),
        warm_and_return_upload=uploads(warm_or_return), route_upload=uploads(route),
        first_view_prepare_ms=initial['report']['render_diagnostics']['cpu']['prepare']['last_ms'],
        outbound_reveal_prepare_range_ms=sample_range(prepare),
        outbound_reveal_prepare_median_ms=median(prepare),
        outbound_reveal_upload_scope_range_ms=sample_range(upload_ms))


def compare_pair(baseline_dir, candidate_dir, workload_digest, labels):
    baseline, candidate = (load_take(path, workload_digest, labels)
                           for path in (baseline_dir, candidate_dir))
    assert baseline['gpu'] == candidate['gpu'], (baseline_dir, candidate_dir)
    assert baseline['lighting_path'] == candidate['lighting_path'], (baseline_dir, candidate_dir)
    comparisons = []
    for first, second in zip(baseline['route'], candidate['route'], strict=True):
        assert all(first[key] == second[key] for key in ('label', 'tick', 'camera_world', 'image_sha256'))
        before, after = (frame['report'] for frame in (first, second))
        assert (before['build_version'], after['build_version']) == VERSIONS
        assert all(before[key] == after[key] for key in ('lens', 'lighting', 'gpu', 'world_id', 'object_count'))
        baseline_diag, candidate_diag = (report['render_diagnostics'] for report in (before, after))
        assert baseline_diag['last_draws'] == candidate_diag['last_draws']
        assert baseline_diag['memory_budget']['device'] == candidate_diag['memory_budget']['device']
        draws = baseline_diag['last_draws']
        paired = dict(sha256=first['image_sha256'], camera_draws=draws['camera_draws'],
                      camera_triangles=draws['camera_triangles'], shadow_draws=draws['shadow_draws'],
                      shadow_triangles=draws['shadow_triangles'], mesh_lod_tier_counts=draws['mesh_lod']['tier_counts'])
        samples = {}
        for version, frame, diag in zip(VERSIONS, (first, second), (baseline_diag, candidate_diag), strict=True):
            samples[version] = dict(
                upload=frame['upload_counters'], upload_scope_ns=frame['upload_cpu_ns'],
                prepare_ms=diag['cpu']['prepare']['last_ms'],
                cumulative_device_idle_waits=diag['frame_execution']['device_idle_waits'])
        comparisons.append(dict(label=first['label'], paired=paired, samples=samples))

    summary = {version: capture_statistics(record, path) for version, record, path in zip(
        VERSIONS, (baseline, candidate), (baseline_dir, candidate_dir), strict=True)}
    eager, deferred = (summary[version] for version in VERSIONS)
    assert deferred['first_view_upload']['payload_bytes'] < eager['first_view_upload']['payload_bytes']
    assert deferred['outbound_reveal_upload']['payload_bytes'] > eager['outbound_reveal_upload']['payload_bytes']
    report = baseline['route'][0]['report']
    return dict(adapter=report['gpu'], device=report['render_diagnostics']['memory_budget']['device'],
                adapter_index=baseline['gpu'], lighting_path=baseline['lighting_path'],
                exact_image_camera_lighting_and_draw_matches=len(comparisons), builds=summary,
                samples=comparisons)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workload', type=Path, help='Authored workload.json')
    parser.add_argument('--pair', metavar=('BASELINE', 'CANDIDATE'), type=Path, nargs=2,
                        required=True, action='append', help='Two completed capture directories, in version order')
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run with assertions enabled.')
    workload_digest = file_hash(args.workload)
    workload = read(args.workload)
    assert workload['format'] == 'poima.terrain-foliage-traversal.v1'
    labels = [frame['label'] for frame in workload['route']]
    results = [compare_pair(*pair, workload_digest, labels) for pair in args.pair]
    print(json.dumps(dict(workload_manifest_sha256=workload_digest, runs=results), indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
