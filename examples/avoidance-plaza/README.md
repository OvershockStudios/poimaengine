# Avoidance Plaza

Mara and Ivo cross a town square at different speeds. On an opposed route
or a crossing course, they make room and continue to their original
destinations. Watch from the visitor's camera or move around the plaza
with WASD and the mouse. Tab releases the pointer and opens the controls.
Use **Resume play** to return, **Save checkpoint** and **Load checkpoint**
for the plaza's durable slot, and Esc to close the player.

Each pedestrian uses a native character controller and a bounded Detour
route. The game evaluates one pair from the same committed tick, chooses
horizontal velocities, and submits character input. The floor is open
and the goal markers are the only authored path targets.

## Build and play

Use .NET 10, Python 3.11 or newer, a matching managed bridge and hostfxr, and
a Poima runtime with simulation, navigation, game UI, CoreCLR gameplay and
version-1 contact-preserving checkpoints. Interactive play requires Windows
Vulkan. From the repository root:

```sh
dotnet build examples/avoidance-plaza/Poima.AvoidancePlazaGame.csproj -c Release --artifacts-path build/plaza-managed -m:1
dotnet build managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj -c Release --artifacts-path build/plaza-managed -m:1
dotnet build managed/Poima.NativeGame.Generator/Poima.NativeGame.Generator.csproj -c Release --artifacts-path build/plaza-managed -m:1
dotnet build/plaza-managed/bin/Poima.NativeGame.Generator/release/Poima.NativeGame.Generator.dll --components build/plaza-managed/bin/Poima.AvoidancePlazaGame/release/Poima.AvoidancePlazaGame.dll build/plaza-managed/components.json
```

Use Windows Python for interactive play and substitute your engine and
hostfxr locations:

```powershell
python examples/avoidance-plaza/run.py `
  --binary path/to/poima.exe `
  --hostfxr "C:/Program Files/dotnet/host/fxr/10.0.15/hostfxr.dll" `
  --bridge build/plaza-managed/bin/Poima.ManagedBridge/release/Poima.ManagedBridge.dll `
  --assembly build/plaza-managed/bin/Poima.AvoidancePlazaGame/release/Poima.AvoidancePlazaGame.dll `
  --manifest build/plaza-managed/components.json `
  --project build/my-avoidance-plaza
```

The runner authors and bakes the plaza on its first launch. It reuses the
scene and slot on subsequent launches. Choose a fresh directory to author
a different scenario.

## Replay

Add `--verify` with a fresh project directory and Python assertions enabled.
For WSL Python driving Windows Poima, also pass `--windows-interop` and use a
Windows-visible build and project directory.

| `--scenario` | Verified behavior |
|---|---|
| `solo` | Mara walks the straight route without another pedestrian. |
| `opposed` | Both pedestrians approach on one line, adjust, pass, and reach their destinations. Save during the avoidance and compare same-process and cold continuation. |
| `crossing` | Perpendicular travelers at different speeds pass and resume their original routes. |
| `near-miss` | Nearby travelers keep their nominal velocities. |
| `stopped` | Mara steers around stationary Ivo while a native ray still detects his capsule on the straight navigation route. |

The verifier retains original native messages and selected observations
in the project directory under `replay/`. It checks clearance on each
sampled tick, unchanged route corners, destination arrival and exact
selected continuation after loading the opposed-traffic checkpoint.
[Native evidence](../../docs/evidence/m2-avoidance-plaza.md)

The [local steering policy](../../packages/ai/README.md#local-pair-avoidance)
uses a finite lookahead over horizontal velocity candidates. The baked mesh
and static route remain in use. The policy does not search around scene
boundaries or coordinate groups. The sample qualifies one pair on an open
floor with the visitor outside their routes.
