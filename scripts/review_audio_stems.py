#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Measure aligned native offline audio captures and verify a proposed stem sum."""

import argparse
from array import array
from contextlib import ExitStack
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

FRAMES_PER_TICK = 800
BLOCK_FRAMES = 4096
MAX_TICKS = 3600
WAVE_HEADER = struct.Struct('<4sI4s4sIHHIIHHH4sII4sI')


def open_capture(stack, folder, entry):
    receipt = entry['receipt']
    capture = receipt['capture']
    start, end = receipt['previous_tick'], receipt['tick']
    if (receipt['success'] is not True or type(start) is not int or type(end) is not int
            or start < 0 or not 0 < end - start <= MAX_TICKS):
        raise ValueError('Expected a successful runtime.audio.replay receipt and a valid tick span.')
    count = (end - start) * FRAMES_PER_TICK
    if (capture['format'], capture['channels'], capture['sample_rate'], capture['frames']) != (
            'WAV IEEE float32', 2, 48000, count):
        raise ValueError('Capture must contain 800 native stereo float32 frames per committed tick.')
    path = folder / entry['wav']
    audio = stack.enter_context(path.open('rb'))
    expected_bytes = WAVE_HEADER.size + 8 * count
    if audio.seek(0, 2) != expected_bytes:
        raise ValueError(f'WAV length mismatch for {path}.')
    audio.seek(0)
    if hashlib.file_digest(audio, 'sha256').hexdigest() != capture['sha256']:
        raise ValueError(f'Capture receipt SHA-256 mismatch for {path}.')
    audio.seek(0)
    header = WAVE_HEADER.unpack(audio.read(WAVE_HEADER.size))
    if header != (b'RIFF', expected_bytes - 8, b'WAVE', b'fmt ', 18, 3, 2, 48000, 384000,
                  8, 32, 0, b'fact', 4, count, b'data', count * 8):
        raise ValueError(f'Invalid native stereo float32 WAV header for {path}.')
    return audio, (start, end, receipt['listener']), capture['sha256']


def read_block(audio, frames):
    samples = array('f')
    data = audio.read(8 * frames)
    if len(data) != 8 * frames:
        raise ValueError('Capture ended during PCM review.')
    samples.frombytes(data)
    if sys.byteorder != 'little':
        samples.byteswap()
    return samples


class Level:
    def __init__(self):
        self.peak = self.squares = 0.0
        self.over_range_samples = 0

    def add(self, samples):
        self.peak = max(self.peak, max(map(abs, samples)))
        self.over_range_samples += sum(abs(sample) > 1 for sample in samples)
        self.squares += math.fsum(sample * sample for sample in samples)
        if not math.isfinite(self.squares):
            raise ValueError('Capture contains nonfinite samples.')

    def merge(self, other):
        self.peak = max(self.peak, other.peak)
        self.squares += other.squares
        self.over_range_samples += other.over_range_samples
        return self

    def report(self, count):
        rms = math.sqrt(self.squares / count)
        return {'peak': self.peak, 'rms': rms,
                'rms_dbfs': 20 * math.log10(rms) if rms else None,
                'over_range_samples': self.over_range_samples}


def measure(audio_files, first_frame, frames):
    tracks = {name: (Level(), Level()) for name in (*audio_files, 'residual')}
    for audio in audio_files.values():
        audio.seek(WAVE_HEADER.size + first_frame * 8)
    for offset in range(0, frames, BLOCK_FRAMES):
        count = min(BLOCK_FRAMES, frames - offset)
        block = {name: read_block(audio, count) for name, audio in audio_files.items()}
        mix = block['mix']
        stems = [pcm for name, pcm in block.items() if name != 'mix']
        block['residual'] = [sample - sum(parts) for sample, *parts in zip(mix, *stems, strict=True)]
        for name, pcm in block.items():
            for channel, level in enumerate(tracks[name]):
                level.add(pcm[channel::2])
    return {name: {'left': left.report(frames), 'right': right.report(frames),
                   'stereo': Level().merge(left).merge(right).report(frames * 2)}
            for name, (left, right) in tracks.items()}


def review(spec, folder):
    stems = spec['stems']
    if not isinstance(stems, dict) or not 1 <= len(stems) <= 8 or any(
            not name or name in ('mix', 'residual') for name in stems):
        raise ValueError('Provide one to eight named stems, excluding mix and residual.')
    windows = spec['windows']
    if not isinstance(windows, dict) or not 1 <= len(windows) <= 32:
        raise ValueError('Provide one to 32 named tick windows.')
    with ExitStack() as stack:
        inputs = {'mix': spec['mix'], **stems}
        files, hashes = {}, {}
        for name, entry in inputs.items():
            files[name], identity, hashes[name] = open_capture(stack, folder, entry)
            if name == 'mix':
                mix_identity = identity
            elif identity != mix_identity:
                raise ValueError(f'Stem {name!r} differs from the mix listener or committed tick span.')
        start, end, listener = mix_identity
        requested = []
        for name, (first, last) in windows.items():
            if type(first) is not int or type(last) is not int or not start <= first < last <= end:
                raise ValueError(f'Window {name!r} must be a nonempty half-open span of capture ticks.')
            requested.append((name, first, last))
        if sum(last - first for _, first, last in requested) > MAX_TICKS:
            raise ValueError('Total duration across windows exceeds 3600 ticks.')
        return {
            'capture_sha256': hashes, 'tick_span': [start, end], 'listener': listener,
            'sample_rate': 48000, 'frames_per_tick': FRAMES_PER_TICK,
            'windows': {
                name: {'tick_span': [first, last],
                       'levels': measure(files, (first - start) * FRAMES_PER_TICK,
                                         (last - first) * FRAMES_PER_TICK)}
                for name, first, last in requested
            },
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path, help='JSON manifest with native render receipts and WAV paths.')
    args = parser.parse_args()
    try:
        spec = json.loads(args.manifest.read_text(encoding='utf-8'))
        result = review(spec, args.manifest.parent)
    except (OSError, TypeError, ValueError, KeyError, AttributeError, struct.error) as exc:
        parser.exit(2, f'{parser.prog}: {exc}\n')
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
