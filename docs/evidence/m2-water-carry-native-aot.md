# Water Carry Native AOT qualification

The [game publisher](../NATIVE_GAMEPLAY.md#publish) in the Water Carry candidate used .NET 10.0.404 and Native AOT 10.0.15 to produce Linux x64 shared libraries for the game and its fault fixture. The descriptors report 0.0.544, the candidate’s build version. Reproduction from main requires the reservoir publisher fix in 0.0.546 or later. Both advertise the
600-byte service extent and `water_reservoir_exchange_v1`. Water Carry also
requires `item_attachment_v1`. The published games export
`poima_gameplay_entry`.

The publisher whitelist initially rejected the generated 600-byte profile.
The added publishing regression checks the independent named requirement,
its combination with existing services, and wrong or unnamed extents. All
22 publisher requirements tests passed after the fix.

The Linux native owner used the previously qualified 0.0.533 Water Carry
candidate with its exact simulation, water storage and dependency archives.
For this focused witness, the two source files that consume the compile-time
gameplay switches, `core.cpp` and `gameplay.cpp`, were recompiled from that
cohort with Native AOT enabled and the CoreCLR host disabled, then relinked
with the cohort's archived objects. This path exercised the source-world
launcher directly.

The [sample verifier](../../examples/water-carry/README.md#native-aot)
completed 324 native RPCs across three owners that exited zero. Native
load and fresh-process restore identified the Native AOT backend and
reported dynamic code support and compilation as false. The replay observed
a 4 L vessel in the dry cell and 2 L left in the vessel when the trough
filled. It also repeated the exact mid-carry checkpoint and continuation
after restart, and ran the separately published fault image for late-batch
rollback and first-tick save/restore.

A fresh CoreCLR replay through the same launcher completed 267 calls in two
owners. An independent comparison matched all eleven common observation
objects exactly, including reservoir rows, water ledger, vessel and
player transforms, bindings, managed fields and logical UI. This comparison
covered the selected observations.

| Linux artifact | SHA-256 |
| --- | --- |
| Native AOT-only host | `398f7998760854c876af079013daea91210e8f6b5787036b39ba47b0e1d470b3` |
| Game descriptor | `df9ea32c7d0c5592c62674050c013732813827b064ac65c9875e3fe427f02fd6` |
| Game shared library | `0cd2d47edda10c297d0636398bf05a07de6ab839e3a67e26f8949e73bf1c1e0f` |
| Fault descriptor | `9585b7bd018053cd48087d0c139a1870c7a631ef4b7f9cfcc61ab0b2897dc5b5` |
| Fault shared library | `b7e7951963a3c5fe5db440fcbd025087791092273a09148090042d4bdbc165fd` |
| Replay runner | `085fb3e7622d3c8d548f6461b4d3fdf464e09afc0eb87280834067de158b35e4` |
