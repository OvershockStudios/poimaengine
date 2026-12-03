# Filling Habitat

Filling Habitat follows the rising surface of an authored basin with a small
kinematic marker. The marker reads native water during its fixed tick and
targets a position 15 cm below the observed surface. A second probe sits in a
placed reservoir. The script checks that transferring water during a tick
leaves that tick's observations unchanged, then sees the new reservoir height
at the start of the next tick.

## Run headless

Build Poima with simulation and CoreCLR gameplay enabled. Build the managed
bridge and this example using the same .NET SDK. Pass the native runtime
executable, OS-matched hostfxr library, bridge and example assembly to the
runner. The output path must be new.

```sh
dotnet build managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj -c Release
dotnet build examples/filling-habitat/Poima.FillingHabitatGame.csproj -c Release
python3 examples/filling-habitat/run.py \
  --binary "$POIMA" --hostfxr "$HOSTFXR" \
  --bridge managed/Poima.ManagedBridge/bin/Release/net10.0/Poima.ManagedBridge.dll \
  --assembly examples/filling-habitat/bin/Release/net10.0/Poima.FillingHabitatGame.dll \
  --output "$RUN_DIRECTORY"
```

The script retains native JSON-RPC traces for each fresh process. It compares
module fields against the preceding committed `runtime.water.inspect`, checks
the marker's height, and compares selected module fields and its transform
after a fresh-process save restore. It also checks a world without water and
the rejection and rollback of a 65th native read in one tick. An optional
`--legacy-binary` runs the same new module against an older CoreCLR host and
requires a diagnostic naming the missing service. It also compares typed
initial point responses from both hosts.

[Native qualification](../../docs/evidence/m2-gameplay-water-sample.md)

## Verify a published Native AOT module

Pass the descriptor published for `Poima.Examples.FillingHabitatGame` to run
the same basin, reservoir and cold-restore checks without a managed bridge.
Use the target OS's runtime with the `water_sample_v1` gameplay service.

```sh
python3 examples/filling-habitat/run.py \
  --binary "$WINDOWS_POIMA" --native-descriptor "$FILLING_DESCRIPTOR" \
  --windows-interop --output /mnt/d/poima-checks/filling-habitat
```

Use `--windows-interop` when running Python in WSL with a Windows executable.
Use a new output directory on a mounted Windows drive so the Windows
runtime can create ordinary local save files. Invoke the script without
`--windows-interop` when Python and Poima run on the same operating system.
The unbound-world, sample-budget and optional older-host cases use separate
CoreCLR game types in the earlier invocation.

## Flood Crossing

Watch a courier approach a low ford. The courier starts sampling along the
route before reaching the fork. More than 10 cm of water at any probe closes
the ford. The ford reopens when every probe measures 7 cm or less. If the
ford is blocked, the courier checks the raised bank trail and takes it to
the same landing. The bank rises 35 cm above the ford. A finite upstream
reservoir supplies the ford through an authored inlet.
[Water crossing helper](../../packages/ai/WATER_CROSSING.md)

Reuse the options above with `crossing.py` and a fresh output directory. Headless
verification compares dry and rising water, a deep interior patch with
shallow edge samples, and a receding patch within the hysteresis band. It
checks capsule clearance and terrain heights. Fresh processes resume from
checkpoints during the detour and before route selection, with the ford
already blocked. The two paths are authored waypoints followed with native
character movement, so the example needs no navigation bake.

Add `--play` with a renderer-enabled CoreCLR runtime. Use the keyboard and mouse to walk the bank or
watch the orange courier from the visitor's starting position. Use
`--windows-interop` when invoking a Windows host and managed artifacts
through WSL. The renderer needs to be enabled in the chosen runtime.

[Native replay evidence](../../docs/evidence/m2-flood-crossing.md)

### Detour route trial

Build the navigation module, then run `crossing.py --navigation` with the
CoreCLR options above and the resulting `Poima.FloodNavigationGame.dll`.
Use a runtime with simulation, committed water sampling and navigation.

```sh
dotnet build examples/filling-habitat/navigation/Poima.FloodNavigationGame.csproj -c Release
```

The separate module owns a typed, saved route component. The regular
Filling Habitat and authored-route crossing continue to use
`Poima.FillingHabitatGame.dll`. Use a new navigation run directory to
create checkpoints with the route component from this version.

This headless trial bakes and binds the authored collision mesh before
starting gameplay. The courier queries Detour from its current controller
position and assesses the complete ford path. If the ford is too deep, the
courier queries each leg of the raised alternative. Bank waypoints
identify goals, while the [route follower](../../packages/ai/NAVIGATION_FOLLOWER.md)
steps through the copied native corners.

The verifier also checks a dry route for forward progress and a
disconnected landing for a stationary refusal. In an interruption case,
a live bank request replaces the accepted ford path. A crate forces a
multi-corner bank path. The verifier saves its corners and cursor during
the turn, checks compatible managed reload and compares the fresh
process's continuation against the original.
