#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure uninterrupted terrain traversal in the native Windows SDL player.

First author the workload with terrain_foliage_traversal.py. Then run this with
native Windows Python and a free foreground desktop:

  python tests/terrain_foliage_player_pacing.py POIMA AUTHORED OUTPUT --gpu 0 --lighting-path forward

AUTHORED is the author script's output directory. The shared service opens an
interactive native player. A single kinematic command stages each leg before
timing; the elapsed-clock player drives every subsequent tick. Windows reports
FIFO application present-return intervals, which are distinct from scanout.
The reverse leg uses the retained renderer and revisits the same camera path.
"""
import argparse
from collections import Counter
import ctypes
from ctypes import wintypes
import json
import math
import os
from pathlib import Path
import statistics
import time
import traceback
from uuid import uuid4

import player_service_contract as shared
from performance_yard import machine_observation
from player_performance import verify_capture
from terrain_foliage_traversal import CAMERA, CARRIER, STARTS, position, write_json


TICKS_PER_SECTOR = 128
SECTORS = len(STARTS) - 1
LEG_TICKS = TICKS_PER_SECTOR * SECTORS
TICK_RATE = 60
LEG_WALL_SECONDS = LEG_TICKS / TICK_RATE + 2
POSE_TOLERANCE = .003


def target(x):
    return dict(entity=CARRIER, position=position(x), rotation=[0, 0, 0, 1], duration_ticks=LEG_TICKS)


def step(client, session, tick, ticks, motions=()):
    result = client.call('runtime.step', dict(session_id=session, request_id=uuid4().hex,
        expected_tick=tick, ticks=ticks, motions=list(motions)))
    assert result['tick'] == tick + ticks, result
    return result['tick']


def check_pose(client, session, tick, x):
    observation = client.call('runtime.entity', dict(session_id=session, tick=tick, id=CAMERA))
    matrix = observation['world_matrix']
    assert all(abs(actual - expected) <= POSE_TOLERANCE
               for actual, expected in zip(matrix[12:15], position(x), strict=True)), observation
    return dict(tick=tick, x_expected=x, camera_world=matrix)


def verify_route(client, revision):
    """Verify the unsampled within-leg interpolation before making the player."""
    session = uuid4().hex
    client.call('runtime.start', dict(session_id=session, revision=revision))
    tick = 0
    observations = [check_pose(client, session, tick, STARTS[0])]
    for points in (STARTS, list(reversed(STARTS))):
        for i, x in enumerate(points[1:]):
            tick = step(client, session, tick, TICKS_PER_SECTOR, [target(points[-1])] if i == 0 else [])
            observations.append(check_pose(client, session, tick, x))
    client.call('runtime.stop', dict(session_id=session))
    return observations


def find_window(pid):
    user = ctypes.WinDLL('user32', use_last_error=True)
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user.EnumWindows.argtypes = [callback, wintypes.LPARAM]
    user.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user.GetForegroundWindow.restype = wintypes.HWND
    user.SetForegroundWindow.argtypes = [wintypes.HWND]
    user.SetForegroundWindow.restype = wintypes.BOOL
    windows = []

    @callback
    def visit(window, _):
        owner = wintypes.DWORD()
        user.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid:
            title = ctypes.create_unicode_buffer(256)
            user.GetWindowTextW(window, title, len(title))
            if title.value.startswith('Poima player'):
                windows.append(window)
        return True

    assert user.EnumWindows(visit, 0) and len(windows) == 1, windows
    return user, windows[0]


def system_cpu_times():
    """Cumulative CPU residency, sampled only outside the moving window."""
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.GetSystemTimes.argtypes = [ctypes.POINTER(wintypes.FILETIME)] * 3
    kernel.GetSystemTimes.restype = wintypes.BOOL
    idle, kernel_time, user_time = (wintypes.FILETIME() for _ in range(3))
    assert kernel.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel_time), ctypes.byref(user_time)), ctypes.get_last_error()
    return tuple((stamp.dwHighDateTime << 32) | stamp.dwLowDateTime
                 for stamp in (idle, kernel_time, user_time))


def stats(values):
    ordered = sorted(values)
    assert ordered, 'No timing samples'
    return dict(samples=len(ordered), mean=statistics.mean(ordered), worst=ordered[-1],
                **{f'p{p}': ordered[(len(ordered) * p + 99) // 100 - 1] for p in (50, 95, 99)})


def interval_metrics(rows, intervals):
    return dict(poll_wall_ns=stats(row['poll_wall_ns'] for row in rows),
        cpu_stage_ns={key: stats(row['cpu_wall_ns'][key] for row in rows)
                      for key in rows[0]['cpu_wall_ns']},
        gpu_total_ns=stats(row['gpu_ns']['total'] for row in rows),
        present_return_interval_ns=stats(interval['ns'] for interval in intervals))


def analyze(capture, session, begin, start_x, end_x, expected_extent):
    summary, all_rows = capture['summary'], capture['rows']
    assert not summary['full'] and not summary['counters_saturated'], summary
    assert all(summary[name] == 0 for name in ('frames_dropped', 'frames_rejected', 'sequence_gaps')), summary
    flags = summary['flag_bits']
    excluded = sum(bit for flag, bit in flags.items() if flag != 'focused')
    # The first kinematic tick was committed before resume. The measured
    # moving interval ends on reaching the target; idle tail rows stay raw.
    end = begin + LEG_TICKS
    moving = [row for row in all_rows if begin < row['tick_before'] < end]
    # The owner flags the resume boundary on its first successful return.
    # Trim this prefix only; any later pause or other intervention fails.
    first = next((i for i, row in enumerate(moving) if not row['flags'] & flags['paused']), len(moving))
    rows = moving[first:]
    assert rows and rows[0]['tick_before'] <= begin + 9 and rows[-1]['tick_after'] >= end, (
        begin, end, [(r['tick_before'], r['tick_after']) for r in all_rows[::60]])
    assert all(row['session'] == session and [row['width'], row['height']] == expected_extent and
               row['flags'] & flags['focused'] and not row['flags'] & excluded and
               0 <= row['tick_after'] - row['tick_before'] <= 8 and row['successful_present'] and
               row['gpu_state'] == 'completed' for row in rows), 'An intervention or invalid frame intersects the moving interval'
    submissions = [row['render_submission'] for row in rows]
    renderer_ids = {item['renderer_id'] for item in submissions}
    assert len(renderer_ids) == 1 and len({item['submission_id'] for item in submissions}) == len(rows)
    assert all(b['sequence'] == a['sequence'] + 1 and b['tick_before'] == a['tick_after'] and
               b['render_submission']['submission_id'] > a['render_submission']['submission_id'] and
               b['present_return_ns'] > a['present_return_ns']
               for a, b in zip(rows, rows[1:])), 'Moving frames have a timeline gap'
    intervals = []
    for previous, current in zip(rows, rows[1:]):
        travel = min(current['tick_after'] - begin, LEG_TICKS)
        x = start_x + (end_x - start_x) * travel / LEG_TICKS
        intervals.append(dict(previous_sequence=previous['sequence'], sequence=current['sequence'],
            tick_before=current['tick_before'], tick_after=current['tick_after'], route_tick=travel,
            camera_x_inferred_m=x, render_submission=current['render_submission'],
            intervening_graphics_serials=(current['render_submission']['submission_id']
                                          - previous['render_submission']['submission_id'] - 1),
            ns=current['present_return_ns'] - previous['present_return_ns']))
    windows = []
    for i in range(SECTORS):
        lo, hi = i * TICKS_PER_SECTOR, (i + 1) * TICKS_PER_SECTOR
        selected = [interval for interval in intervals if lo < interval['route_tick'] <= hi]
        assert len(selected) >= 10, (lo, hi, selected)
        selected_sequences = {interval['sequence'] for interval in selected}
        measured = interval_metrics([row for row in rows if row['sequence'] in selected_sequences], selected)
        windows.append(dict(start_x_m=start_x + (end_x - start_x) * lo / LEG_TICKS,
            end_x_m=start_x + (end_x - start_x) * hi / LEG_TICKS, start_route_tick=lo, end_route_tick=hi,
            intervening_graphics_serials=sum(interval['intervening_graphics_serials'] for interval in selected),
            metrics=measured, worst_interval=max(selected, key=lambda interval: interval['ns'])))
    wall = (rows[-1]['present_return_ns'] - rows[0]['present_return_ns']) / 1e9
    return dict(renderer_id=next(iter(renderer_ids)), metrics=interval_metrics(rows, intervals),
        observed_present_return_seconds=wall,
        ticks_per_present_return_second=(rows[-1]['tick_after'] - rows[0]['tick_after']) / wall,
        omitted_paused_prefix_frames=first, omitted_route_ticks=rows[0]['tick_before'] - begin,
        tick_advances_by_count=dict(sorted(Counter(row['tick_after'] - row['tick_before'] for row in rows).items())),
        first_tick_before=rows[0]['tick_before'], last_tick_after=rows[-1]['tick_after'],
        first_sequence=rows[0]['sequence'], last_sequence=rows[-1]['sequence'],
        intervening_graphics_serials=sum(interval['intervening_graphics_serials'] for interval in intervals),
        spatial_windows=windows, worst_intervals=sorted(intervals, key=lambda item: -item['ns'])[:10])


def measure_leg(client, ready, user, hwnd, session, record, label, start, destination, previous_capture):
    assert ready['paused'] and ready['active'] and ready['ready'] and ready['mode'] == 'interactive', ready
    assert ready['readiness']['focused'] and not ready['readiness']['replay'], ready
    assert user.GetForegroundWindow() == hwnd, 'Native player is not foreground'
    tick = ready['tick']
    evidence = dict(machine_before=machine_observation(hwnd), initial=check_pose(client, session, tick, start))
    record['legs'][label] = evidence
    staged_tick = step(client, session, tick, 1, [target(destination)])
    evidence['staged'] = check_pose(client, session, staged_tick, start + (destination - start) / LEG_TICKS)
    ready = client.call('player.inspect')
    cap = uuid4().hex
    evidence['start'] = client.call('performance.start', dict(capture_id=cap,
        expected_capture_id=previous_capture, player_id=ready['player_id'], capacity=32768))
    cpu_before = system_cpu_times()
    client.call('player.control', shared.control_parameters(ready, 'resume'))
    started = time.monotonic()
    time.sleep(LEG_WALL_SECONDS)
    evidence['stop'] = client.call('performance.stop', dict(capture_id=cap))
    evidence['unattended_wall_seconds'] = time.monotonic() - started
    cpu_after = system_cpu_times()
    idle, kernel, user_time = (after - before for before, after in zip(cpu_before, cpu_after, strict=True))
    assert 0 <= idle <= kernel and kernel + user_time > 0
    evidence['system_cpu'] = dict(unit='100ns', idle=idle, kernel_includes_idle=kernel, user=user_time,
        busy_fraction=(kernel + user_time - idle) / (kernel + user_time))
    finished = client.call('player.inspect')
    foreground_after = user.GetForegroundWindow() == hwnd
    if finished['active'] and not finished['paused']:
        client.call('player.control', shared.control_parameters(finished, 'pause'))
    paused = client.call('player.inspect')
    capture = verify_capture(client, cap)
    path = shared.ARGS.output / (label + '-frames.json')
    write_json(path, capture)
    evidence['frames_sha256'] = shared.sha(path)
    assert finished['active'] and not finished['paused'] and foreground_after, finished
    assert paused['paused'] and paused['tick'] >= tick + LEG_TICKS, paused
    evidence['end'] = check_pose(client, session, paused['tick'], destination)
    player_camera = paused['report']['camera_world']
    assert player_camera is not None and all(abs(a - b) <= POSE_TOLERANCE
        for a, b in zip(player_camera, evidence['end']['camera_world'], strict=True)), paused
    evidence['player_camera_observation'] = player_camera
    rendered = paused['report']['render_diagnostics']
    assert rendered['last_draws']['camera_draws'] > 1 and rendered['last_draws']['camera_triangles'] > 0, rendered
    evidence['endpoint_draws'] = rendered['last_draws']
    evidence['last_presented_scene'] = rendered['scene_receipts']['presented']
    evidence['machine_after'] = machine_observation(hwnd)
    evidence['analysis'] = analyze(capture, session, tick, start, destination,
                                  [shared.ARGS.width, shared.ARGS.height])
    return cap


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('authored', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--gpu', type=int, required=True)
    parser.add_argument('--lighting-path', choices=('forward', 'deferred'), required=True)
    parser.add_argument('--width', type=int, default=960)
    parser.add_argument('--height', type=int, default=540)
    args = parser.parse_args()
    if os.name != 'nt':
        parser.error('Run with native Windows Python to identify and observe the actual foreground player window.')
    if not 640 <= args.width <= 3840 or not 480 <= args.height <= 2160:
        parser.error('Use a bounded native player extent.')
    args.binary = args.binary.resolve(strict=True)
    args.authored = args.authored.resolve(strict=True)
    args.output = args.output.resolve()
    args.output.mkdir(parents=True)
    args.windows_interop, args.timeout = False, 45
    workload_path = args.authored / 'workload.json'
    workload = json.loads(workload_path.read_bytes())
    assert workload['format'] == 'poima.terrain-foliage-traversal.v1' and workload['foliage_instances'] == 1057
    assert len(workload['terrain']['tiles']) == 60
    manifest = args.authored / 'project' / 'project.poimaproject'
    endpoint = 'terrain-pacing-' + uuid4().hex
    record = dict(format='poima.terrain-foliage-player-pacing.v1', passed=False,
        renderer_context='interactive native SDL/Vulkan player owned by the shared service',
        present_policy='FIFO', workloads=dict(terrain_tiles=60, plant_instances=1057,
            workload_sha256=shared.sha(workload_path), camera_lens=workload['lens'], sector_centers_m=STARTS,
            ticks_per_sector=TICKS_PER_SECTOR, target_ticks_per_second=TICK_RATE),
        settings=dict(gpu=args.gpu, lighting_path=args.lighting_path, extent=[args.width, args.height],
                      frames_in_flight=2, samples=1, audio=False, profiler=False),
        binary_sha256=shared.sha(args.binary), harness_sha256=shared.sha(Path(__file__)), legs={}, calls=[], owners=[])
    shared.ARGS, shared.RECORD = args, record
    host = client = None
    session = uuid4().hex
    try:
        host = shared.ProcessOwner([str(args.binary), 'serve', '--project', str(manifest), '--endpoint', endpoint],
                                   'terrain-pacing-owner', endpoint, 'serve')
        client = shared.Client(endpoint, 'terrain-pacing-client')
        record['schema_revision'] = client.call('world.describe')['schema_revision']
        revision = workload['revision']
        assert client.call('world.dependencies') == workload['dependencies']
        record['headless_motion_verification'] = verify_route(client, revision)
        client.call('runtime.start', dict(session_id=session, revision=revision))
        params = shared.start_parameters(session, camera=CAMERA, gpu=args.gpu, width=args.width,
            height=args.height, frames_in_flight=2, lighting_path=args.lighting_path,
            ambient_occlusion=dict(mode='gtao' if args.lighting_path == 'deferred' else 'none',
                                   quality='medium', radius=1),
            culling=True, audio=False, profile=False)
        del params['controller']
        client.call('player.start', params)
        ready = shared.await_state(client, lambda state: state['ready'], 'native-window-ready')
        user, hwnd = find_window(host.process.pid)
        record['foreground_request_accepted'] = bool(user.SetForegroundWindow(hwnd))
        ready = shared.await_state(client, lambda state: state['ready'] and state['readiness']['focused'] and
            state['report']['render_diagnostics']['last_draws']['camera_draws'] > 1, 'native-window-focused-and-drawn')
        record['build_version'] = ready['report']['build_version']
        assert ready['readiness']['drawable_size'] == [args.width, args.height], ready
        # The initial view is populated before timing. Check actual completed
        # draw counters with no readback and no screenshot.
        draws = ready['report']['render_diagnostics']['last_draws']
        assert draws['camera_draws'] > 1 and draws['camera_triangles'] > 0, draws
        record['initial_draws'] = draws
        first = measure_leg(client, ready, user, hwnd, session, record, 'outbound', STARTS[0], STARTS[-1], None)
        ready = client.call('player.inspect')
        measure_leg(client, ready, user, hwnd, session, record, 'return', STARTS[-1], STARTS[0], first)
        renderer = [leg['analysis']['renderer_id'] for leg in record['legs'].values()]
        assert renderer[0] == renderer[1], renderer
        ready = client.call('player.inspect')
        client.call('player.control', shared.control_parameters(ready, 'stop'))
        final = client.call('player.inspect')
        report = final['report']
        assert final['state'] == 'finished' and report['success'] and report['hardware'], final
        assert report['nvrhi_errors'] == 0 and not report['capture_written'] and report['runtime_replacements'] == 0, report
        assert report['render_diagnostics']['last_draws']['camera_triangles'] > 0, report
        record['final_report'] = report
        client.call('runtime.stop', dict(session_id=session))
        client.call('host.shutdown')
        client.close()
        client = None
        host.close()
        host = None
        record['passed'] = True
    except BaseException:
        record['error'] = traceback.format_exc()
    finally:
        if not record['passed'] and client is not None and client.pending is None:
            try:
                capture = client.call('performance.status')
                if capture['admitting']:
                    client.call('performance.stop', dict(capture_id=capture['capture_id']))
                state = client.call('player.inspect')
                if state['active']:
                    client.call('player.control', shared.control_parameters(state, 'stop'))
                client.call('host.shutdown')
            except BaseException:
                record.setdefault('cleanup_errors', []).append(traceback.format_exc())
        for process in (client, host):
            if process is not None:
                try:
                    process.close(expected=False)
                except BaseException:
                    record.setdefault('cleanup_errors', []).append(traceback.format_exc())
        # Keep the complete request/response evidence separately from the summary.
        write_json(args.output / 'wire.json', record.pop('calls'))
        write_json(args.output / 'evidence.json', record)
    if not record['passed']:
        print(record['error'], flush=True)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
