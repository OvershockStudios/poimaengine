# Authored Pickup Station

Press **E** to pick up the placed handle. Press **E** again to lower it
back to its rest. **Q** cancels a reach or a lower while the transfer
is still pending in the animation. The station has a fixed camera and
a single procedural item. Press **F5** to save the current action and **F9**
to resume it. It uses Poima's ordinary Use input and a named
Cancel action. **Esc** closes the player.

The [compiled C# game](AuthoredPickupGame.cs) advances the authored arm
and fitted opening tracks one pose per simulation tick. Pickup and
placement both use recoverable sampled keep-world transfers. A miss
returns an empty hand to idle or brings the held item back up. Once a
transfer commits, the next callback consumes its outcome before handling
further input. A saved transfer boundary therefore resumes with the
same owner and outcome. The module persists the phase and clip cursor
alongside the native binding.

The arm clip, opening layer, rest anchor and frame tolerances come from
the [authored pickup recipe](../hand-grip/README.md#pick-up-a-placed-prop-with-an-authored-clip).
This station expects identity offsets at both anchors. Its four analytic
finger triangles each use two held-out sample points and check their
corresponding handle triangles. A different rig or prop needs its own
authored clip, grip probes and placement frames.

## Build and launch

Use matching [Native AOT tooling](../../docs/NATIVE_GAMEPLAY.md#publish)
and an [installed Poima runtime](../../docs/PROJECTS.md#install-a-runtime-and-export).
From the source checkout, publish the C# module for the runtime version
being used:

```sh
python scripts/publish_native_gameplay.py \
  --project examples/authored-pickup/Poima.AuthoredPickupGame.csproj \
  --type Poima.Examples.AuthoredPickupGame --engine-version <runtime-version> \
  --output build/authored-pickup-native
```

The station builder authors the original fixture and exports a standalone
bundle with the artifact. By default it also runs the native verification.
Add `--build-only` to skip verification.

```sh
python tests/authored_pickup_game.py --binary <poima> --runtime <installed-runtime> \
  --descriptor build/authored-pickup-native/native-gameplay.json \
  --output build/authored-pickup-station
```

Open `build/authored-pickup-station/game/launch.cmd` on Windows, or
`game/launch.sh` on Linux. The launcher and native runtime own gameplay.
Python is only needed to author and verify the fixture. On Windows add
`--windows-interop` when invoking the builder from WSL with a Windows
executable. Choose an ordinary Windows output directory for its external
save archives. On Linux, pass an existing external `--save-root` to the
launcher to enable F5 and F9.

The verifier sends semantic Use and Cancel to the bundled game and checks
attachment outcomes, full-size carry and return, cancellation in both
directions, and cold saves during reach and both transfer boundaries.
It uses the bundle's native game service. Those checks cover neither
physical keyboard interaction nor visual contact and clearance.

## Replay an existing export on another host

To check an existing Pickup Station export with a selected compatible native
executable, use `--verify-bundle`. This runs the station's semantic input and
save checks against the retained manifest and its inventoried content.
The expected transfer ticks come from the manifest's authored contact
and lift ticks. The runner leaves the bundle in place and records the
selected executable and manifest hashes. Use this mode to compare host compatibility while keeping the
bundle fixed.

```sh
python tests/authored_pickup_game.py --binary "$WINDOWS_POIMA" \
  --verify-bundle /path/to/pickup-station/game/game.json \
  --windows-interop --output /mnt/d/poima-checks/pickup-station
```

Use `--windows-interop` only from WSL with a Windows executable. Put external
save files on a local Windows volume. When retaining reports on WSL's
filesystem, use `--save-root` to give the Windows runtime a separate new
save directory. Keep both paths outside the game bundle. For ordinary
distribution, open `launch.cmd` from the exported Windows game to use its
included runtime.

## Tune the authored contact timing

The station bakes two-tick acceleration and braking ramps into the
[shoulder track](easing.py). The reach and carry each use 15 ticks.
That adds 50 ms per span at 60 Hz compared with the original 12-tick
linear track. The contact and held poses stay fixed. Their surrounding
samples slow down, so the wrist turns back more gradually at both
transfers. The same clip is sampled in reverse during a cancel or lower.

To compare with the original, pass `--arm-timing linear` to the builder and
use a different output directory. The `eased-original-duration` timing is
retained for comparison with ramps at the original 12-tick spans. After both native verifications pass,
compare their committed poses:

```sh
python tests/authored_pickup_easing.py \
  build/linear-station/standalone-proof.json \
  build/eased-station/standalone-proof.json
```

The witness measures the transfer and cancel reversals in the original
single-axis arm and compares peak wrist rotation and travel. Review the
actual player camera separately to judge the pacing and silhouette.

## Display the handle

The default station draws four amber contact pads with 18 mm of depth.
Each box follows the dimensions and slope of an original cooked contact
patch, with its outward face recessed 0.5 mm behind the sampled surface.
The original faces still drive the grip probes. The pads are display
geometry and add no collider. Use `--face-only` with a separate output
directory to reproduce the thin contact-patch display.
