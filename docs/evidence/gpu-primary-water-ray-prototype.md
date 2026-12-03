# Primary water ray diagnostic qualification

## Final developer build

Two Windows Vulkan binaries were linked from candidate tree
`6bf7eb9c53f4184d059130c981ad992518bea75a` on 0.0.512 source
`882a306e5cb00d30565b07ea3e82d1fdf55bf456`. With the CMake option
unset, the cache selected OFF. The default executable omitted the section
from the discovery catalog and rejected its focused lookup with
`POIMA_WATER_RAY_PROBES=1` explicitly set. The ON executable exposed
the documented focused section and its capture restrictions.

The ON build passed the cell-slab check on an NVIDIA GeForce RTX 4070
Laptop GPU using deferred rendering. Across ticks 0 and 2 it reported six
entrances, eight exits, eleven dry rays and 45 wet rays without a selected
optical crossing. The two BMPs and existing scene-product data matched
exactly with the process opt-in disabled or enabled. A profiled capture
was rejected without writing a file. The same native session completed
the next valid capture and then omitted water rays from a capture with
no coordinates. Each of the five successful captures reported two
presented frames and zero NVRHI errors. Both qualification runs and the
native owners closed with exit 0.

| Final evidence | SHA-256 |
|---|---|
| Default Windows executable | `0a76c15f7eaabe6aff5c7b78e2f821fac3bb5e806e20de40188a5332c5e9df4b` |
| Enabled Windows executable | `6b3e623e5ec08acf0834c230178ac9211af10cdbeaab73a4c361678c1a02baf5` |
| Default discovery receipts | `8ef3bf17df4c1eea328875fd9d07537928c268905f1c2c7b5ca5ce5925c3ade7` |
| Enabled discovery and capture receipts | `eaaa53ef298545b31e50cd4fc8fbfcaa1e507f4ffce238dbdec24a2786f10c04` |
| Water ray shader SPIR-V | `ad03312c0d84df37c5bd57d06d6e0b3043abc1745a97cf0123133c2882c59ef0` |

## Earlier combined prototype

An isolated Windows Vulkan build based on 0.0.507 exercised the diagnostic
alongside a candidate air/water transport change. The native candidate tree
was `8c7a9690693d7dd160c358a379841e22936430b6` and the candidate PE SHA-256
was `2d50ea743bd06049d72fc2b6d55dfcc4b5b0e373a1de8344e21bda3d13a9df46`.
The probe patch SHA-256 was
`f60429c04efe969efe53b789e62bff29d7fb93b611a00faf45cd809a62f82559`.
The probe execution code is carried forward from that prototype.
The focused discovery entry and allocation retry handling were developed
after this native run.

On an NVIDIA GeForce RTX 4070 Laptop GPU, four 640×360 deferred captures
used the same authored fixture and native executable at ticks 0 and 2.
Opting in preserved each whole BMP and every existing scene-product
field exactly. All captures reported two presented frames and zero NVRHI
errors. The capture owners closed with exit 0.

An independent box-slab oracle checked each requested direction, depth
limit, cumulative water distance and selected interface. Across two
35-pixel gathers there were six entrances, eight exits, eleven dry rays
and 45 wet rays without an optical crossing. The first captured attempt
also produced images but failed the opt-in assertion because the WSL
environment transfer direction was reversed. The retry used the same
binary and corrected the harness environment.

| Evidence | SHA-256 |
|---|---|
| Passing requests, responses and capture receipts | `57c7fa1623ff2cf844686b32a9c915f9708ec0689ac2cf34f1469e6735bb3bb8` |
| Original environment-transfer failure | `6f71c02f8bc1aae2ff9a65e051f2d3c4bc0aa2fb53109492c34cc97c0a499c7b` |
| Tick 0 BMP with either setting | `449c2cdd7defd01b321fb09766eabd54d1ccba4400ae2082af87cb2b3cf04e0d` |
| Tick 2 BMP with either setting | `955466d8c32d32a04ad5a5836ef032199496c9bd9033ee8531d9fbb4b899ab50` |

To repeat with a Windows build that advertises the developer diagnostic,
run the fixture from a WSL checkout and select the native adapter index.
The fixture runs with the process opt-in disabled and enabled and keeps
the resulting BMPs and full request/reply evidence.

```sh
python3 tests/water_ray_probe_capture.py /path/to/poima.exe \
  --windows-interop --gpu 1 --lighting-path deferred --output /path/to/results
```

For a build configured with the developer option off, pass
`--expect-unavailable` to check that the catalog omits the section and
a focused request rejects it. This check opens the native CLI without
presenting frames.
