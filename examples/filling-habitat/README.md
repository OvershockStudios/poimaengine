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

Run `crossing.py --navigation` with the same CoreCLR options and a runtime
with simulation, committed water sampling and the native navigation
backend. This headless trial bakes and binds the authored collision mesh
before starting gameplay. The courier queries Detour from its current
controller position, assesses the complete ford path, and queries and
follows each leg of the raised alternative when the ford is too deep.
The bank waypoints identify route goals, while the movement targets are
corners returned by each native query.

The dry scenario checks that the accepted direct route uses one plan and
makes no backward step. A separate scenario requests a destination on a
disconnected landing. The verifier compares the compiled query result with
a native `runtime.navigation.path` observation. It checks every tick after
refusal for an unchanged pose, one total plan, zero water reads and no
accepted movement corner.
