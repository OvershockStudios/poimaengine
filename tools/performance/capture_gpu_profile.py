# SPDX-License-Identifier: Apache-2.0
"""Opt in to native render-report timings or a single-camera GPU trace."""

import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4


class CaptureGpuProfile:
    """Profile captures in an owned native session without changing their recipes."""

    def __init__(self, client):
        self.client = client
        self.capture_id = None

    def capture(self, params, *, trace_path=None, capacity=8192, timeout=90):
        request = dict(params, profile=True)
        if trace_path is None:
            return self.client.call('runtime.capture', request, timeout=timeout)

        path = Path(trace_path)
        if os.path.lexists(path):
            raise FileExistsError(path)
        capture_id = uuid4().hex
        self.client.call('profiler.start', dict(capture_id=capture_id,
            expected_capture_id=self.capture_id, capacity=capacity, gpu_passes=True))
        self.capture_id = capture_id
        try:
            receipt = self.client.call('runtime.capture', request, timeout=timeout)
        except BaseException as error:
            try:
                self._save_trace(path)
            except Exception as trace_error:
                error.add_note(f'Partial profiler trace could not be saved: {trace_error}')
            raise
        self._save_trace(path)
        return receipt

    def _save_trace(self, path):
        params = dict(capture_id=self.capture_id)
        status = self.client.call('profiler.stop', params)
        if status['capture_id'] != self.capture_id or status['open'] or status['state'] not in ('full', 'stopped'):
            raise RuntimeError('Native profiler did not stop with a sealed capture.')
        result = self.client.call('profiler.export', params)
        if result['capture_id'] != self.capture_id:
            raise RuntimeError('Native profiler changed capture identity during export.')
        temporary = NamedTemporaryFile(mode='w', encoding='utf-8', prefix='.poima-trace-',
                                       dir=path.parent, delete=False)
        try:
            with temporary as output:
                json.dump(result['trace'], output, allow_nan=False)
                output.write('\n')
                output.flush()
                os.fsync(output.fileno())
            # Publish only complete JSON. link fails if a concurrent writer
            # has already created the destination, without replacing it.
            os.link(temporary.name, path)
        finally:
            Path(temporary.name).unlink(missing_ok=True)
