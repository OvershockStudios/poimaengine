#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stable producer source paths for managed Windows distributions."""

import os


def compiler_arguments(source, work):
    roots = {work.resolve(): '/_/work/', source.resolve(): '/_/poima/'}
    entries = []
    # A work directory inside the checkout needs its own, more specific map.
    for root in sorted(roots, key=lambda path: -len(path.parts)):
        path = str(root).rstrip(os.sep) + os.sep
        if any(character in path for character in ',;="\r\n'):
            raise ValueError('The release path contains a character reserved by the compiler PathMap.')
        entries.append(path + '=' + roots[root])
    # Keep the comma-separated mappings in one MSBuild property.
    return ['-p:ContinuousIntegrationBuild=true', '-p:PathMap="' + ','.join(entries) + '"']
