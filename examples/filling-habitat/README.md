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

Watch a courier approach a low ford. At the fork, the courier samples both
ford cells. If either is more than 10 cm deep, the courier takes the raised
bank trail and delivers to the same landing. The bank rises 35 cm above the
ford. A finite upstream reservoir supplies the ford through an authored inlet.

Reuse the options above with `crossing.py` and a fresh output directory. Headless
verification compares the dry and rising-water cases, checks capsule clearance
and heights against the authored terrain, and resumes a new process from
a checkpoint on the bank. The route decision and waypoint live in saved
gameplay state. The two paths are authored waypoints followed with native
character movement, so the example needs no navigation bake.

Add `--play` with a renderer-enabled CoreCLR runtime. Use the keyboard and mouse to walk the bank or
watch the orange courier from the visitor's starting position. Use
`--windows-interop` when invoking a Windows host and managed artifacts
through WSL. The renderer needs to be enabled in the chosen runtime.

[Native replay evidence](../../docs/evidence/m2-flood-crossing.md)
