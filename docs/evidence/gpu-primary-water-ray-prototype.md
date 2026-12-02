# Primary water ray diagnostic prototype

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
