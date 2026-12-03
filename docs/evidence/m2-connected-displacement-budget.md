# Connected displacement groups under overload

A retained 0.0.512 Windows stock run showed that excess patch submissions
from hidden geometry could remove relief from unrelated foreground
surfaces. The candidate selects complete groups of conservatively
overlapping displaced bounds. The same selection applies in the camera
and every shadow view, and the existing hard patch and segment budgets
remain in force.

## Reproduce

```sh
python tests/material_displacement_budget_capture.py PATH_TO_POIMA \
  --runtime-root PATH_TO_INSTALLED_RUNTIME --output EVIDENCE_DIR \
  --gpu 0 --lighting-path forward
```

Add `--windows-interop` from WSL. Repeat with the GPU index for the other
adapter. The native fixture keeps the snow tiles and load drawable fixed
through the disconnected cases, then moves the load close enough that
its conservative displaced bounds join both tiles. The test measures both
geometry and shadows with unchanged camera, controlling base output and
recovery separately.

## Windows native observations

The candidate was built from 0.0.523 plus the isolated source change. Six
captures on AMD Radeon Graphics and six on NVIDIA GeForce RTX 4070 Laptop
GPU verified the following.

| Case | Active patches | Outcome |
| --- | ---: | --- |
| Two displacement tiles | 20,480 | Relief active |
| Unconnected overload | 20,480 | Over-budget group rejected, image and numeric probes identical to active control |
| Recovery with load displacement disabled | 20,480 | Image and numeric probes identical to active control |
| Overlapping overload | 0 | One connected group rejected, image and numeric probes identical to corresponding base control |

A separate moving-camera study used two real heightfield slices and a
split rigid test mesh. Across five poses per adapter, load admission and
recovery preserved the foreground image byte for byte, along with selected
raw HDR, depth, motion and a physical ray. The hidden load requested
40,960 patches. The renderer rejected those patches and kept the 728–1,010
foreground patches, with the same segment cap of 16. On AMD the five
unloaded images also matched the retained 0.0.512 input case byte for byte.
The fixture crosses a terrain LOD boundary.

The stock shape study compared five poses with an independently dense
reference. It found no missing candidate surface at 616 sampled interior
seam projections. Bed crest p95 error was 2 pixels and split rigid crest
p95 error was 1–5 pixels. Shadow mask intersection over union was
0.9870–0.9999 with p95 boundary error up to 2 pixels. The budget change
preserves this relief under the demonstrated load. Tessellation density,
unqualified edge cases and whole-frame performance remain separate.

## Identities

- Compiled candidate source commit `452dc3fb187b2e4de80f1c744f3c586ece8a6f62`.
- Candidate Windows PE SHA-256 `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c`.
- AMD native budget receipt SHA-256 `3a89e0d0064c5534763bf74ba37ca2bc0b8206860e3f6ec61af89b61ef053f90`.
- NVIDIA native budget receipt SHA-256 `a93ae22ad07b6cc6ea37b156ecabc43f260f25a0470eaa01211bdca2649f631d`.
- Moving cohort comparison SHA-256 `5b40602843878d24c3bc0f44ac4b4353cb2e4efbb2d44c43b53555b4b338ae91`.
