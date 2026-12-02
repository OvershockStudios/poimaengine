#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run fresh owners against absent, retained, disabled and corrupt Vulkan app caches."""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from time import perf_counter_ns
import traceback

from retained_capture import WorldClient
from world_water_contract import uid

DIRECTORY = 'POIMA_VULKAN_PIPELINE_CACHE_DIRECTORY'
TRACE = 'POIMA_VULKAN_PIPELINE_TRACE'
CAMERA = '00000000000000000000000000001fa5'


@contextmanager
def cache_environment(directory, windows_interop):
    old = {name: os.environ.get(name) for name in (DIRECTORY, TRACE, 'WSLENV')}
    os.environ[TRACE] = '1'
    if directory is None:
        os.environ.pop(DIRECTORY, None)
    else:
        os.environ[DIRECTORY] = directory
    if windows_interop:
        share = [var for var in os.environ.get('WSLENV', '').split(':') if var and var.split('/')[0] not in (DIRECTORY, TRACE)]
        os.environ['WSLENV'] = ':'.join([*share, DIRECTORY, TRACE])
    try:
        yield
    finally:
        for name, value in old.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value


def file_hash(path):
    with path.open('rb') as data:
        return hashlib.file_digest(data, 'sha256').hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('binary', type=Path)
    parser.add_argument('coast', type=Path, help='Project directory for the retained water-offshore fixture.')
    parser.add_argument('output', type=Path)
    parser.add_argument('--windows-interop', action='store_true')
    parser.add_argument('--gpu', type=int, nargs='+', required=True)
    args = parser.parse_args()
    root = Path(tempfile.mkdtemp(prefix='vulkan-pipeline-cache-', dir=args.output.resolve()))
    cache = root/'cache'
    cache.mkdir()
    project = root/'Project'
    evidence = dict(passed=False,binary_sha256=file_hash(args.binary),harness_sha256=file_hash(Path(__file__)),artifacts=str(root),gpus={},
                    driver_cache='Uncontrolled. First owner is cold only with respect to the Poima application directory.')

    def native(path):
        if args.windows_interop:
            return subprocess.check_output(['wslpath','-w',str(path.resolve())], text=True).strip()
        return str(path.resolve())

    def cache_files():
        return {name.name: {'bytes':name.stat().st_size,'sha256':file_hash(name)} for name in sorted(cache.glob('pipeline-v1-*.bin'))}

    try:
        shutil.copytree(args.coast, project)
        discovery = subprocess.run([str(args.binary.resolve()),'capabilities'],capture_output=True,text=True,timeout=12,check=True)
        (root/'capabilities.json').write_text(discovery.stdout)
        assert json.loads(discovery.stdout)['result']['features']['vulkan_pipeline_cache']
        keys = set()
        for gpu in args.gpu:
            runs=evidence['gpus'][gpu]=[]
            key=None
            expected=None
            retained=False
            lighting='forward' if gpu==0 else 'deferred'
            order=(('initial',True),('retained-a',True),('disabled-a',False),('disabled-b',False),('retained-b',True),
                   ('corrupt',True),('after-corruption',True))
            for index, (label, enabled) in enumerate(order):
                name=f'gpu-{gpu}-{label}'
                if label=='corrupt':
                    bad=cache/('pipeline-v1-'+key+'.bin')
                    if bad.is_file(): shutil.copyfile(bad,root/(name+'-original.bin'))
                    bad.write_bytes(b'Truncated pipeline cache fixture.\n')
                    shutil.copyfile(bad,root/(name+'-corrupt.bin'))
                before=cache_files()
                output=root/(name+'.bmp')
                wire=root/(name+'-wire')
                capture_timeout=90
                session=uid(98100+index)
                with cache_environment(native(cache) if enabled else None, args.windows_interop), WorldClient.open(
                    args.binary.resolve(),project=native(project/'project.poimaproject'),cwd=root,trace_directory=wire) as owner:
                    revision=owner.call('world.inspect')['revision']
                    assert owner.call('runtime.start',dict(session_id=session,revision=revision))['started']
                    tick=owner.call('runtime.step',dict(session_id=session,request_id=uid(98120+index),expected_tick=0,ticks=45))['current_tick']
                    start=perf_counter_ns()
                    report=owner.call('runtime.capture',dict(session_id=session,tick=tick,camera=CAMERA,path=native(output),
                       width=640,height=360,gpu=gpu,samples=1,lighting_path=lighting,capture_frames=1,frames_in_flight=1,
                       scene_product_probes=[dict(x=x,y=y) for y in (30,100,180,280) for x in (40,145,310,560)]),timeout=capture_timeout)
                    capture_wall=perf_counter_ns()-start
                    assert owner.call('session.close')['closed']
                assert owner.transport.returncode==0 and owner.closed and not owner.cleanup_error
                diag=report['render_diagnostics']
                assert report['capture_written'] and report['hardware'] and report['frames_presented']==1 and report['nvrhi_errors']==0
                assert diag['water_optics']['active'] and diag['water_optics']['offshore']
                assert report['tick']==45 and (report['width'],report['height'])==(640,360)
                timing=[]
                readback=wire/'stderr.log'
                log=readback.read_text()
                assert not any(word in log for word in ('VUID-','Validation Error','Validation Warning','SYNC-HAZARD'))
                for kind, wall, result, flags, duration in re.findall(r'POIMA_VULKAN_PIPELINE (compute|graphics) (\d+) (-?\d+) (\d+) (\d+)',log):
                    bits=int(flags)
                    assert int(result)==0 and int(wall)>0
                    timing.append(dict(kind=kind,wall_ns=int(wall),feedback_valid=bool(bits&1),
                        application_hit=bool(bits&2) if bits&1 else None,driver_ns=int(duration) if bits&1 else None))
                assert {entry['kind'] for entry in timing}=={'compute','graphics'}
                image_hash=file_hash(output)
                selected=(image_hash,diag['scene_products']['probes'],report['camera_world'],report['lens'],
                          [entry['kind'] for entry in timing])
                if expected is None: expected=selected
                assert selected==expected, name
                status=diag.get('vulkan_pipeline_cache')
                after=cache_files()
                if enabled:
                    assert status is not None
                    if key is None:
                        key=status['key']; assert key not in keys; keys.add(key)
                    assert status['key']==key and status['startup_ns']>0
                    if label=='initial': assert status['seed_status']=='missing'
                    elif label=='corrupt': assert status['seed_status']=='invalid' and status['seed_bytes']==0
                    elif retained:
                        assert status['seed_status'] in ('merged','driver_rejected') and status['seed_bytes']>32
                    path='pipeline-v1-'+key+'.bin'
                    retained=path in after and after[path]['bytes']>len(b'POIMA-VULKAN-PSO-1\n')+128+32
                    for other in before.keys()-{path}:
                        assert before[other]==after[other]
                else:
                    assert status is None and before==after
                runs.append(dict(label=label,owner_process=owner.transport.process_id,natural_exit=owner.transport.returncode,
                    cache=status,cache_files_before=before,cache_files_after=after,
                    wall_capture_ns=capture_wall,image_sha256=image_hash,api_calls=timing,wire=str(wire)))
                print(name,status,len(timing),flush=True)
        evidence['passed']=True
    except BaseException:
        evidence['failure']=traceback.format_exc()
        raise
    finally:
        report_path=root/'evidence.json'
        report_path.write_text(json.dumps(evidence,indent=2,allow_nan=False)+'\n')
        print(report_path,flush=True)


if __name__=='__main__':
    main()
