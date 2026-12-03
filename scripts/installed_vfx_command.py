#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Run the bundled VFX recipe author or cook its sample texture."""
import argparse
import json
from pathlib import Path
import runpy
import sys

VFX = Path(__file__).resolve().parent
BINARY = VFX.parent / 'poima.exe'
SAMPLE = VFX / 'examples' / 'vfx'
RECIPES = ('beacon-pulse', 'spillway-spray')


def prepare_sample(argv):
    parser = argparse.ArgumentParser(prog='poima-vfx.cmd sample', description='Cook the texture for a bundled recipe.')
    parser.add_argument('--project', required=True, type=Path, help='Project manifest to receive the cooked image.')
    parser.add_argument('--recipe', choices=RECIPES, default='beacon-pulse', help='Bundled recipe (default: beacon-pulse).')
    args = parser.parse_args(argv)
    sys.path.insert(0, str(VFX / 'tools' / 'python'))
    from poima_client import RpcError, TransportError, WorldClient

    try:
        with WorldClient.open(BINARY, project=str(args.project.resolve())) as client:
            try:
                image = client.call('asset.image.import', dict(source=str(SAMPLE / 'soft-disc.png'), color_space='srgb'))
                revision = client.call('world.inspect')['revision']
            except RpcError:
                client.call('session.close')
                raise
            client.call('session.close')
    except RpcError as error:
        print(json.dumps(dict(error=dict(code=error.code, message=error.message, data=error.data))))
        return 1
    except (OSError, TransportError) as error:
        parser.exit(2, f'{error}\n')
    print(json.dumps(dict(recipe=str(SAMPLE / f'{args.recipe}.json'),
                          texture=f"soft-disc={image['asset']}", revision=revision)))
    return 0


def main():
    if sys.argv[1:2] == ['sample']:
        return prepare_sample(sys.argv[2:])
    if len(sys.argv) == 1 or sys.argv[1:] in (['--help'], ['-h']):
        print('poima-vfx.cmd sample --project <manifest> cooks the bundled sample texture.')
        print('See vfx/README.md in the Poima installation for the sample workflow.')
        if len(sys.argv) == 1:
            sys.argv.append('--help')
    sys.argv[0] = 'poima-vfx.cmd'
    sys.argv.extend(['--binary', str(BINARY)])
    return runpy.run_path(str(VFX / 'packages' / 'vfx' / 'author.py'))['main']()


if __name__ == '__main__':
    raise SystemExit(main())
