# Windows shoreline foam bathymetry qualification

## Isolated export and relocation

The Windows 0.0.639 build from `f906a2725e8bb62f22008c12235c29cd88cff9ac`
passed the synthetic [water-region contract](../../tests/world_water_contract.py).
The guarded public plan and cook agreed. Export rejected runtime descriptors
that omitted or disabled `water_foam_bathymetry` and left no bundle. The
matching runtime exported the exact cooked asset. A relocated native game
replayed the CPU foam observations with both the original project path and
source recipe unavailable.

## Retained coastal Vulkan comparison

The full-grid coastal comparison used the same 8,192 × 8,192 m water region,
256 m cells and authored optics in both arms. The fine arm added only a
245 × 310 m foam bed with 2.5 m samples and a 15 m fade. The omitted arm
on the initial build wrote a frame. The fine arm reported a null NVRHI
compute pipeline and failed frame submission. Preparation had selected the
fine compositor while dispatch indexed the legacy slot. The correction
shares the variant selector between those calls and checks for a prepared
pipeline and bindings before dispatch.

On the corrected Windows 0.0.639 build
`1fe648fd12f433b8e88b2d7beba9769239a20fdc`, both arms on the NVIDIA GeForce
RTX 4070 Laptop GPU presented two frames and reported zero NVRHI errors.
They used the same camera, tick 1441, 960 × 540 resolution, deferred
lighting, one sample and no reconstruction. Capture reported a 49,532-byte
foam-bed buffer in the fine arm. The omitted arm reported no foam-bed
buffer and its BMP exactly matched the initial Windows 0.0.639 omission
and the retained Windows 0.0.602 omission. At 53 fixed pixels, opaque
depth, shading normal, raw HDR and surface validity matched across arms.

| Observation | Result |
| --- | --- |
| Five wet CPU segment entries | Exact parity. All five coarse depths were foam-eligible and all five refined depths were ineligible. |
| Mean absolute bed-height error at those entries | 6.242591 m coarse, 0.132 mm refined against the cooked terrain collider. Maximum refined error was 0.211 mm. |
| Five stock-dry directions and five collider controls | No water entry in either arm. All five collider controls retained a first collision hit. |
| Image difference | 5,511 pixels changed by at least five display RGB codes in one channel, all within x=792–959 and y=340–497. |
| Five wet midpoint image neighborhoods | 5 × 5 median display luma dropped by 25.6–28.4 codes. |
| Image controls | All five stock-dry pixels and seven hillside pixels had exact RGB parity. |

The finer bed suppressed the broad pale foam stripe. The angular water
boundary and dark wedge remained visible, consistent with the unchanged
coarse water region. These stills establish a local foam improvement.
Native per-pixel optical-interface observations were unavailable in this
stock build. No moving-camera or performance result was collected.

The fine coastal project also exported on the corrected build. A fresh
standalone game opened at tick 0 with the authored project unavailable and
referenced the exact cooked water ID. The source scene and captures remain
private.

| Artifact | SHA-256 |
| --- | --- |
| Corrected Windows executable | `c38cd801ee0775cdbc98f458890c7d1d540d73884d7c3238bcedabe56c45dd20` |
| Omitted-arm BMP | `0fae04acb9535a3316ff7fb3d6e6c3850a952c2f534212a880b36d52d649a967` |
| Fine-arm BMP | `6bd78c76dfed515d6af3c4465ce0d83c8e3df4208af28642aa92de9acad2c059` |
| Fine cooked water asset and runtime plan | `c431aa59d365beed023ecee951e85607254dc443f205668bf98d3af55c5ea169` |
| Coastal bundle manifest | `f4a607a05f5ee374050971abf2af58bfa1e3179e48095f2f8b6113c096f68701` |
