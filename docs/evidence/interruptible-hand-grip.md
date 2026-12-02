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
optional source package. NativeAOT publication and a packaged player export
were not exercised for this helper.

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
