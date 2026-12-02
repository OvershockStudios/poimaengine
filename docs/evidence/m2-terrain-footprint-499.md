<!-- SPDX-License-Identifier: Apache-2.0 -->

# Terrain-contact footprints for scatter

Native Linux x86-64 qualification used the 0.0.499 source at `cdb84fc0`
and Clang 21.1.8. Nine focused checks passed, covering the terrain and
foliage planners, world service, source-package guard and asset references.

The native fixture used ordinary cooked terrain tiles with one broad slope
and one uneven section. With 128 seeded cells, the planner placed 63 models,
rejected 48 candidates with unsupported contacts and rejected 17 with no
common vertical fit. A separate stricter angle rejected candidates by tilt.
The test checked the same plan across pinned pages, stable identities and
choices for unaffected cells, spacing among admitted candidates, guarded
commits, and undo and redo.

Four fitted props straddled a cooked tile boundary. Each had four authored
underside contacts and a seeded yaw and scale. Sixteen downward physics
rays and native world matrices independently verified their final contact
positions. Observed signed vertical gaps ranged from −34.0004 to −9.3737 mm.
The largest difference between the reported and raycast gap extrema was
0.593 micrometres on this fixture.

The legacy scatter fixture matched all 12 successful plan response lines
byte-for-byte against the installed 0.0.498 Linux control. A source-hidden
relocated export kept the authored transforms exactly. That export used a
headless test descriptor for structural packaging. The checks qualify
native authoring, collision and bundle inspection. They do not qualify
Linux graphics or Windows playback.

```sh
ctest --test-dir build/linux-game \
  -R '^(terrain_native|terrain_asset_native|world_terrain_contract|foliage_scatter_native|foliage_authoring_native|world_foliage_contract|world_foliage_footprint|project_source_package|asset_references_contract)$' \
  --output-on-failure
```

The [foliage guide](../FOLIAGE_SCATTER.md#fit-broad-props-to-terrain)
describes authoring, admission and the signed contact report.

## Windows standalone export

The Windows executable built from public commit `37befb98` ran the same
terrain fixture. After moving the 67-file export and hiding its source
project, a fresh process inside the bundle repeated the 16 collision probes.
Every signed gap matched its pre-export value exactly.

A second run placed a 6 mm square exclusion over one underside contact.
Every candidate pivot lay outside the square. The affected rock was rejected,
the accepted count fell from 63 to 62, and the other placements stayed identical.
These runs exercised native simulation headlessly. Visual inspection is pending.

| Artifact | SHA-256 |
| --- | --- |
| Windows executable | `0f00bcf2f01b087c9d0a3deb3cca93c420fc6d6a472356c44ff68c44c56ff422` |
| Original fixture receipt | `945349584b74013fbc1364202017d32a5501efd965da2ee4f5930f4e96c7990a` |
| Supplemental run before regression integration | `f27f9ee0da371baa235f824ba43b647622d022ddd52665c6922501374e72e66f` |
| Checked-in regression receipt | `86f72dd145751e77099b150e60ebb4469c0e6a237bfe19c096d504971df955b4` |

To repeat the Windows check from WSL, supply the packaged Windows runtime
directory and its executable. The output directory must exist.

```sh
mkdir -p footprint-results
python3 tests/world_foliage_footprint.py "$runtime_root/bin/poima.exe" \
  --runtime-root "$runtime_root" --windows-interop --output footprint-results
```
