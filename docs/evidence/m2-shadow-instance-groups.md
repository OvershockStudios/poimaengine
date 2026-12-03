# Grouped opaque shadow submissions

A private retained coastal dive supplies a moving-camera workload with
repeated rigid plants, independently skinned fish and four directional
cascades. The 0.0.512 stock and candidate runtimes were built for Windows
with Clang 23.1.2. The candidate applies the shadow grouping changes to
the exact stock source 882a306e5cb00d30565b07ea3e82d1fdf55bf456. The
candidate build tree was 51e49234c98fca0ba31624016466e249bb1b5a29. The
runtime descriptors match byte for byte.

| Artifact | SHA-256 |
|---|---|
| Stock Windows CLI | `2996bb81311df34a909afa7696c1a3430292ab51e498a3f8fa047b0aec008c40` |
| Candidate Windows CLI | `688203eb3fcdf93ba3c547cf24c22794d9d07300b47fb29c1dbea884edca2308` |
| Native parity executable | `a85fc5d3c6d7b287233f9e3d4b30441f164bf342ec3030825a5844b95847280e` |
| Native parity report | `0ac1b8193de22202edbc0755b0b9d210be0264a13a7087487ce6d7b347813517` |
| Coastal comparison report | `8d19937790d4f3a68d774ebbd87adf0ec85b46b7eb6fdb1e058c151bdacbada2` |

## Geometry and image parity

The portable planner passed 11 groups and 1,986,458 checks. An independent
seeded differential expanded 885,109 commands for 12,000 layouts back to
object, geometry and range tuples. Each layer matched the original
membership and no alias list exceeded its budget.

The RTX 4070 Laptop GPU passed 32 native captures and 16 complete
RGB and available raw-product comparisons through forward 1×, forward 4×
and deferred 1×. In the separated opaque control, nine commands became
six with identical triangles. The separated masked control still issued
nine commands. One contributing masked caster was skinned. The independent
receiver oracle found the two expected opaque cells and six openings,
with zero RGB error. The Vulkan loader enabled Khronos validation and
the fixture recorded zero NVRHI errors or external validation findings.

## Coastal dive

Each ABBA arm used a new renderer, four warm-up submissions and 16
measured submissions at 960×540 deferred, with stock GTAO and
reconstruction disabled. The camera followed the same committed poses
and world state in each arm. All 40 candidate pictures, including
warm-up, matched their stock counterparts byte for byte. The repeated
stock run matched the first stock run at every pose. Draw, cull,
triangle and cache-reuse counts agreed apart from the actual shadow
command count. External validation was disabled for these timed arms.
NVRHI reported zero errors. These measurements describe the captured
workload and do not measure sustained gameplay frame rate.

| Arm | Shadow commands | Shadow triangles | CPU command record p50 / p95 | Shadow GPU p50 / p95 |
|---|---:|---:|---:|---:|
| Stock A1 | 1,729–1,733 | 4,252,492–4,255,044 | 2.299 / 3.341 ms | 1.153 / 1.160 ms |
| Grouped B1 | 295 | 4,252,492–4,255,044 | 1.346 / 1.850 ms | 1.157 / 1.159 ms |
| Grouped B2 | 295 | 4,252,492–4,255,044 | 1.395 / 1.954 ms | 1.156 / 1.160 ms |
| Stock A2 | 1,729–1,733 | 4,252,492–4,255,044 | 1.961 / 2.287 ms | 1.167 / 1.170 ms |

Grouping removed about 83% of shadow commands on this path. The mean of
the two per-arm CPU record medians fell from 2.130 to 1.370 ms. The shadow
GPU interval stayed within the stock range. Total GPU time showed no
improvement. Recording timings include CPU work beyond shadow draws and
are sensitive to host timing. The two stock passes bound that variation
for this run.

A separate profiled submission at the last pose reported 380 added
object records for the 458 original objects. At 272 bytes per record
the upload grew from 124,576 to 227,936 bytes. The candidate buffer held
249,152 bytes. It shares a group’s copied records across matching views
and leaves adjacent groups on the original upload path. The pre-existing
16 MiB object-buffer bound remains in force. Maximum additional alias
upload is 8,388,480 bytes when original and alias records each use half
the cap. A group that exceeds the available records uses the adjacent
path. No additional storage buffer, descriptor or shader is required.

See the [controls and fixture invocation](../DRAW_INSTANCING.md).
