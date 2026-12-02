# Interruptible static grip verification

<!-- SPDX-License-Identifier: Apache-2.0 -->

The optional C# controller uses the existing native override layer service.
It keeps the static clip at time zero, passes the incoming scalar velocity
into a new weight plan, and ends each uninterrupted plan at the exact target
with zero velocity. The native linear weight command remains available
through its existing interfaces.

## Matched moving rig

The Ubuntu CoreCLR run used the same 15-joint grip, lantern offset, moving
base and event sequence as the [static grip fixture](static-hand-grip.md).
The close, release, regrip and final open started at ticks 0, 12, 16 and 22.
Both controls reached the final open pose at tick 30. The test measured
native local joint angles at every tick.

| Measure | Native linear | C# velocity-continuous weight |
|---|---:|---:|
| Maximum change between consecutive angular steps | 9.333° | 4.667° |
| Maximum rotation in one tick | 7.000° | 9.333° |
| Grip weight one tick after starting | 0.0833 | 0.0250 |
| First tick at half grip weight | 6 | 6 |

With a ten-tick final opening, the C# cruise step measured 7.0° per tick.
That setting spends two more ticks (33 ms) than the eight-tick linear
opening. These measurements describe a segmented rig and its calibrated
static local rotations. A changing base finger pose can contribute separate
angular motion on an imported rig.

## Interruption and recovery

- At the saved tick 5, the grip had reversed from closing to opening but was
  still braking. It started the two-tick entry ramp at weight 0.5 and
  velocity 1/6 per tick. The first sample was 0.617424.
- One continuation changed the target seven times before leaving it to
  settle. A second case retargeted from a weight of 1/32 and an outgoing
  velocity of −1/16 per tick. The planned entry shortened to half a tick,
  the next native weight was 0.048077, and the command finished at
  exactly 1 after its 24 ticks.
- The managed getter confirmed the grip clip stayed at time zero.
  Another slot's active clip blend advanced during the grip update.
  A caller command on the grip slot in the same tick was rejected
  atomically, including the game's plan update.
- Cold restore from braking matched the complete original save. The
  continued take with a different step partition matched the final
  complete save. The authored world remained byte-identical.

The final check made 299 native requests and both owners closed naturally.
The comparison used Ubuntu Poima 0.0.496, CoreCLR and a matched bridge
built with .NET 10. It used no rendering.

```sh
python3 tests/static_grip_motion.py --binary /path/to/poima \
  --hostfxr /path/to/libhostfxr.so --bridge /path/to/Poima.ManagedBridge.dll \
  --assembly /path/to/Poima.StaticGripGame.dll --output build/static-grip-motion
```

| Artifact | SHA-256 |
|---|---|
| Ubuntu executable | `66e01753586c96aee61cfec507ca80dbd5b37b117edfd3a5eac065fc6a2d83b9` |
| CoreCLR bridge | `ec0af88189443a3e33351c0f7f77e47eb28676a6d23a189338a0dce3ad1f4a20` |
| Example assembly | `a5600df851eb20afef0d98836e01aa81251bd12271af1cae741d385323c60d2a` |

## Source package and creator build

The [optional animation package](../../packages/animation/README.md) was
built as a project reference and loaded as a separate `Poima.Animation.dll`
through the example's dependency manifest. The resulting game repeated all
299 native requests and both complete save comparisons.

A fresh project from `poima project create --gameplay` also built against a
separately generated format-v2 authoring pack. Its copied
`packages/animation/` directory and explicit project reference were added
after creation. The creator build produced both its game assembly and the
animation dependency, then passed the same 299-request CoreCLR fixture with
the installed pack's bridge. Selected pose, layer, and braking observations
matched exactly across the three cohorts. Each run compared whole archives
within its own assembly identity. Both builds completed with zero warnings.

This check qualifies trusted source consumption and managed development.
The creator starter and authoring pack inventories do not contain the
optional source package. The source package was added through an explicit
project reference for these runs.

| Artifact | SHA-256 |
|---|---|
| Packaged example assembly | `dfc6144268becf41467550f7aa369f195187c582a4c1129f3db87ce7f5985fbf` |
| Example animation dependency | `0e3fc9bdaae3e8539e18af32b76fa1de8439730611177acf4751846507f83eb7` |
| Format-v2 authoring pack manifest | `7c2e3308bec6cb1bdf9a8359f303faa12588fc443d5824bf6f21cb55365ee439` |
| Installed-pack creator game assembly | `d6cb6663a270652a8cbcda1d2bba074c3499471d53c3b6312cea3341f33bde39` |
| Creator build animation dependency | `6257cb7dbc72079650830f01ffb5f36db3e34d2fb58cb0cef7e82666481ce733` |

## Windows CoreCLR

Poima 0.0.497 loaded the game and its separate animation dependency on
Windows x64 with hostfxr 10.0.15. Both native owners exited normally.
The run passed 299 requests, seven rapid retargets and two byte-identical
save comparisons. The peak changes between angular steps were 9.333°
with the linear ramp and 4.667° with the interruptible ramp. Both took
six ticks to reach half weight. These results use the segmented hand.

| Artifact | SHA-256 |
|---|---|
| Windows executable | `8d1a8d8d175eb27acf000ea43e5a7acf62cad5f7cd41bd285325371a9ffd9b60` |
| Game assembly | `d0e6b9642c1de85d266523211112f35486fb9345023060221e01bd0a006d8413` |
| Native fixture report | `ec7f677e0029ade050f197fdbc2fa74bcd632776381fb7fabc428a1eba66717a` |

## Windows NativeAOT export

A separate native Windows run created a fresh Lantern Grip project, copied the
optional package into the source tree, and built the game's ordinary project
reference using the installed 0.0.497 format-v2 authoring pack. .NET SDK
10.0.404 and VS2022 Build Tools published the selected game as win-x64 NativeAOT.
The guarded adoption selected the published descriptor and the verified
0.0.497 runtime exported the game.

The publication contains one 1,382,912-byte native gameplay DLL and six
license and third-party notices. Export retained their exact declared bytes
and hashes. The DLL imports Windows system libraries and UCRT API sets. The
gameplay assembly and `Poima.Animation.dll` were compiler inputs and were
absent from the exported bundle, along with gameplay source and .NET dependency
manifests.

After relocating the bundle, both the original creator path and the original
published product path were unavailable throughout two dedicated `game stdio`
lifetimes. The relocated executable identified its backend as `native_aot`,
reported dynamic code unavailable, and reported the bundled library hash
and schema. The run made 140 requests across the two owners. At tick 5,
the weight was 0.617424 during the reversal. A new process restored the whole
checkpoint byte-for-byte. Its differently partitioned continuation also
matched the original final archive byte-for-byte, including repeated retargets
and the lower-bound reversal. Both processes exited normally.

This validates standalone headless simulation and saves on Windows. It
does not qualify an interactive window, physical input, or visual cadence.
Use [the export fixture](../../tests/static_grip_native_export.py) with a fresh
test-owned creator project, its matching published descriptor and installed
Windows runtime. The fixture authors the analytic rig, adopts and exports the
artifact, temporarily withdraws both original input paths, and verifies
relocated continuation.

| Artifact | SHA-256 |
|---|---|
| Windows 0.0.497 executable | `8d1a8d8d175eb27acf000ea43e5a7acf62cad5f7cd41bd285325371a9ffd9b60` |
| Published NativeAOT library | `39b126c74aebcf49782b463402c050730d8a063c5eb637a1fe2cd4a7105a3863` |
| Published descriptor | `00147d8402a4475c30167108d57d9faf7f91d430238737e87c93e0e3d49eadff` |
| Relocated game manifest | `9aba5fdcb2cedf3bec2561145e7440dfba0e77cee21a614d904fc18218de54b6` |
| Mid-reversal save | `f74974bd2fdecd21d35b44b3ebe2f90ffd7c8ecac14c855d1f63e391f0a86cbe` |
| Continued save | `1f5348af64a4f32bcf1629e2ab23b3f8223041761983403c84cc5b799c1651a1` |
