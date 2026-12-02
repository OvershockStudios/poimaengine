<!-- SPDX-License-Identifier: Apache-2.0 -->

# Exported-game BC7 requirement inspection

The change adds an optional `needs_bc7_material_images` result to
`game inspect`. The inspector verifies the bundle inventory and recomputes
the cooked world dependency closure. The result is independent of the
packaged runtime's `bc7_material_images` capability and the game's
`needs_model_vertex_colors` requirement.

## Linux headless

On Ubuntu x86-64, Clang 21.1.8 compiled and linked the implementation atop
`aef2da28`. Both the unchanged control and the patched CLI identified
themselves as 0.0.492. This run qualifies the implementation integrated in
`709b9be3`, before the 0.0.493 version change.

| Inspection | Verified cooked content | Unchanged control | Patched CLI |
| --- | --- | --- | --- |
| Legacy project and game | RGBA8 image (`POIMAI01`) and static model without colors (`POIMAM03`) | Both fields absent | Both fields absent |
| Mixed project | BC7 image and rigid vertex colors | Both fields true | Both fields true |
| Mixed relocated game | BC7 image (`POIMAI04`) and colored model (`POIMAM06`) | Vertex-color field true, BC7 field absent | Both fields true |

The mixed export preserved the cooked image with 13 mips and 22,369,648
block bytes. The original image and model source files were removed and the
authoring project moved aside before the bundled executable inspected the
relocated game. The regression test passed on the patched CLI and reached
the missing-field assertion on the unchanged control. Comparing the two
CLIs against the very same retained mixed bundle produced identical JSON
after removing the one new result field from the patched response.

The run used a private headless packaging fixture to exercise structural
export and inspection. Its descriptor supplied the renderer capability
needed for export. Linux graphics and player startup were outside this run.

## Reproduce

From the repository, use protocol-compatible CLI and installed runtime
builds that support exporting a game.

```bash
python3 tests/bc7_material_authoring.py /path/to/runtime/bin/poima \
  --runtime-root /path/to/runtime --output /path/to/new-evidence
```

For a Windows executable launched from WSL, add `--windows-interop` and use a
Windows-visible output location. The test retains the raw CLI and RPC calls
in `wire.json` when an output location is supplied.
