# Village Lanes

Mara and Ivo take opposite routes down the middle of a lane. Nell crosses
between two courtyards through openings in the lane walls. They make
room for each other and continue to the same destinations. Their floor
markers show their destinations, and the captions show who is giving room.

Use WASD and the mouse to observe from the visitor's perspective. Tab
opens the checkpoint controls and frees the pointer. **Resume play**
returns to the lane. **Save checkpoint** and **Load checkpoint** use one
durable slot in the project directory. Esc closes the player.

## Build and play

Use .NET 10, Python 3.11 or newer, and a Poima runtime with navigation,
simulation, game UI, compiled character and capsule query services,
CoreCLR and version-1 contact-preserving checkpoints. Interactive play
requires Windows Vulkan. From the repository root:

```sh
dotnet build examples/village-lanes/Poima.VillageLanesGame.csproj -c Release --artifacts-path build/lanes-managed -m:1
dotnet build managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj -c Release --artifacts-path build/lanes-managed -m:1
dotnet build managed/Poima.NativeGame.Generator/Poima.NativeGame.Generator.csproj -c Release --artifacts-path build/lanes-managed -m:1
dotnet build/lanes-managed/bin/Poima.NativeGame.Generator/release/Poima.NativeGame.Generator.dll --components build/lanes-managed/bin/Poima.VillageLanesGame/release/Poima.VillageLanesGame.dll build/lanes-managed/components.json
```

Use native Windows Python for interactive play and substitute installed
engine and hostfxr locations:

```powershell
python examples/village-lanes/run.py `
  --binary path/to/poima.exe `
  --hostfxr "C:/Program Files/dotnet/host/fxr/10.0.15/hostfxr.dll" `
  --bridge build/lanes-managed/bin/Poima.ManagedBridge/release/Poima.ManagedBridge.dll `
  --assembly build/lanes-managed/bin/Poima.VillageLanesGame/release/Poima.VillageLanesGame.dll `
  --manifest build/lanes-managed/components.json `
  --project build/my-village-lanes
```

The runner creates the lane and bakes its static navigation surface on
the first launch, then reuses the authored world and save slot.

## Replay

Add `--verify` and use a fresh project directory with Python assertions
enabled. Use `--windows-interop` and a Windows-visible build and project
directory when running Windows Poima from WSL Python.

The verifier checks doorway and wall rays, native movement, route retention,
peer and wall clearance, goal arrival, and exact selected continuation in
the original and a fresh native process. The game accumulates clearance
measurements each tick. The replay samples full actor state every 15 ticks
and writes native messages and the comparison record under `replay/`.

Use `--verify --baseline` with another fresh directory to reproduce the
independent-pair failure. That mode verifies that the failure occurred.
The fixed scene, actor inputs, goal locations and managed assembly are
shared between modes.

The [group policy](../../packages/ai/README.md#bounded-group-avoidance)
chooses from one shared snapshot. This example derives planar bounds
from the committed wall transforms and checks the selected one-tick
moves with native capsule casts against the scene. The baked navigation
routes stay fixed throughout the encounter. [Native replay evidence](../../docs/evidence/m2-village-lanes.md)
