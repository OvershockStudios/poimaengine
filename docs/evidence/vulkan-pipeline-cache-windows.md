# Windows Vulkan pipeline cache qualification

This experiment used the opt-in cache candidate built against Poima 0.0.505
(`e18f7912`). Its built-in SPIR-V files matched the stock build byte for byte.
The results below describe that binary and fixture.

## Fresh process captures

A fixed coastal scene at 640 × 360 was captured at tick 45. Each adapter ran
seven fresh processes in order. The first used an empty Poima cache directory,
followed by retained, disabled, disabled, retained, truncated, and repaired
cache runs. Every owner exited naturally. The BMP, camera, lens, and 16 scene
probes matched across all seven captures on each adapter. No Vulkan validation
or NVRHI errors were reported.

| Adapter and lighting | Initial sum of native pipeline calls | Warm median native calls, disabled / retained | Warm median capture RPC, disabled / retained |
| --- | ---: | ---: | ---: |
| AMD integrated, forward | 5,319.25 ms | 2.560 / 2.257 ms | 666.95 / 681.85 ms |
| NVIDIA discrete, deferred | 5,238.48 ms | 76.169 / 7.927 ms | 889.07 / 854.49 ms |

Synchronous native Vulkan calls accounted for the initial pipeline creation
time. The AMD total included 1,931.89 ms of graphics and 3,387.36 ms of compute
calls. The NVIDIA total included 21.16 ms of graphics and 5,217.32 ms of compute
calls. Vulkan reported cache hits on 12/12 AMD and 13/13 NVIDIA calls with a
retained cache, versus 0/12 and 2/13 with persistence disabled. NVRHI still
uses an in-memory cache when persistence is disabled.

Reading, validating, and merging the retained payload took 2.62–2.71 ms for
514,448 bytes on AMD and 2.14–2.68 ms for 1,623,256 bytes on NVIDIA. Each adapter
used a distinct cache key. The truncated file was rejected with zero seed bytes.
A healthy close replaced it, and the next fresh owner imported the replacement
with all measured calls reporting hits.

The driver-managed disk cache was uncontrolled. The initial sample establishes
an empty Poima cache directory. The capture RPC starts after process startup
and includes fresh renderer creation and capture. Warm disabled RPC times ranged
from 549 to 785 ms on AMD and from 860 to 918 ms on NVIDIA. Warm retained times
ranged from 675 to 688 ms and from 849 to 860 ms, respectively. These observations
leave first-ever and process-launch-to-first-frame performance unmeasured.

## CLI and relocated package

The standalone triangle smoke command produced the same 320 × 240 BMP with
persistence enabled and disabled. It imported the retained coastal seed and
reported zero hits for its distinct triangle pipeline in both runs. A relocated
game package with the source project moved aside produced the same 640 × 360
camera BMP and 16 probes in both modes. Its disabled capture reported 2/13 hits
and its retained capture reported 13/13. All four NVIDIA owners exited normally
after one presented frame.

The Windows filesystem lifecycle test exercised a competing writer lock, corrupt
data, driver rejection, incomplete extraction, and a pre-existing staging
hardlink with mocked Vulkan calls. The native GPU captures ran sequentially.

## Integrated 0.0.510 Windows build

Seven fresh NVIDIA processes repeated the coastal capture on engine commit
`01d8522c`. Both retained-cache runs and the run after corruption recovery
reported 13 application-cache hits across 13 Vulkan pipeline calls. Both
disabled runs, the empty-cache run and the corrupt-cache run reported two
hits each. Every process exited normally and produced the same BMP as the
earlier candidate at the same camera. The executable SHA-256 was
`e0ab34076839ceb5a46f798214f0b38212e7ba3ea75ccc0811ae65fb0ecf3619`.

The AMD timings in the table above remain measurements of the 0.0.505
candidate. The integrated capture establishes cache behavior and image
parity on the NVIDIA fixture.
