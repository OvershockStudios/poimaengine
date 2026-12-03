# Committed water samples in compiled gameplay

The [Filling Habitat verifier](../../examples/filling-habitat/README.md) ran
on an exact-source Linux headless candidate based on Poima 0.0.592
(`795160d5`). The candidate enabled simulation, CoreCLR, Native AOT module
loading and audio. The build used Clang 21.1.8 at `-O1`, reused 159 verified
objects and rebuilt 113 affected objects with one compiler worker.

Filling Habitat made 150 native requests across six fresh processes, all of
which closed normally. The managed module observed the basin's surface rise
from 0.400 to 0.911276 m. It moved a kinematic marker toward a target 0.15 m
below each observed surface. At every tick the verifier matched the module's
floor, surface, depth, submersion and current against the preceding committed
`runtime.water.inspect` response. A save at tick 8 reproduced eleven
selected snapshots through tick 18 in a fresh process, including the module
fields and full marker matrix.

The first gameplay tick transferred 0.20 m³ into a placed reservoir. The
point query on either side of that call returned a surface height of 0.25 m.
The next gameplay tick saw 0.45 m. The fixture also sampled dry grid columns,
points at the surface and below the bed, offshore water, a point outside
all footprints and an unbound world. The 65th native read failed with
`Gameplay water sample budget exceeded.` The runtime was still at tick 0 and
the module's state matched its pre-tick state.

The retained Linux 0.0.572 host refused the new module with a diagnostic
naming `water_sample_v1` and 616 bytes. On the same authoring inputs, the
old and new hosts returned identical typed JSON point records at tick 0,
including integer normals for placed reservoirs and offshore water, and
the fitted grid's floating-point normals. The separately retained old wind
module loaded on the new host and passed the native wind, particle and
cold restore fixture. The runtime water, rain and listener-depth audio
contracts passed on the new host.

The first native compatibility-policy run failed because three historical
host fixtures advertised the new 616-byte feature while declaring older
shorter extents. Commit `4bddd38d` restored those fixtures' historical
feature lists and added an explicit check for a short host that advertises
water sampling. Recompiling that test alone against the unchanged runtime
archive passed the policy checks and bounded legacy callback view.

The Native AOT generator emitted epoch 7, 616 bytes and the named baseline,
reservoir exchange and water sample requirements. The Windows Native AOT
build produced a seven-file module. The retained 608-byte Windows host
refused its required prefix and then ran a tick with the older wind module.

The installed Windows x64 0.0.597 host loaded the same Native AOT module.
The basin reached 0.911276 m at tick 18. All 18 observations of the declared
gameplay fields and marker transform matched the Linux CoreCLR results.
After restoring the tick 8 checkpoint in a fresh Windows process, the
checkpoint observation and ten further steps matched the continuous run.
The Windows proof used local NTFS save storage. These checks exercised
the native gameplay callback headlessly.

The 0.0.602 Windows install repeated the same check with the same DLL and
descriptor. Both sessions exited normally after 131 requests in total.
The 18 selected observations matched the 0.0.597 run, including tick 8
and the continuation through tick 18. Creating a fresh world produced a
different world ID and therefore different hashes in the saved checkpoint.

| Artifact | SHA-256 |
|---|---|
| Windows 0.0.602 executable | `9c94931ab4a65fb2dee3f0de874307be712d3945bbdd7e419ffc9aaadea0602e` |
| Windows 0.0.597 executable | `9d9c9b6bac3e75e16c9e32e3b22cf58844a1ee1af6a1e2416072138afee5d7f6` |
| Windows Native AOT gameplay DLL | `faeaf5e16ca2134358971102fd4a7a0d5e48a3fc68f72f48c9096491b9e5519d` |
| Linux exact-source executable | `911c359bd4079553cc870bcbf35500f370addce71b2ed3ea48f6c21789c1aea4` |
| Retained Linux 0.0.572 control | `c88a74429d4fd9c2a13688727b4b8823df8b501b1f4f6c692aba8dfc49b3b21b` |
| Managed bridge | `6508dbe9d6a7569f4b1333bddd84ef4918760a51273ee8add0204c955d2fff37` |
| Filling Habitat assembly | `94a5206a0ac4f000b112333fcd1b69b02224ff2bf2b6996638d04d0dcc44955e` |
| Retained wind module | `a8b047f4baa02a75062190c57a2fe672f5080961fbdcb09a4c3a935cda1db1e3` |
| Water plan | `6dd74bd234ab7f3ba260cec64afdea66135360d217745fc113f535abdabd05af` |
| Saved checkpoint | `a35a7887498c55351a35415f491421a8fec430764621a009ff0d6a0855bb6143` |
