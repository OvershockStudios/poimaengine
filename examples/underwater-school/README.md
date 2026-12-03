# Underwater School

Watch five colored markers swim together below the surface of a small
basin. The school changes direction together when its forward probes
reach a wall. The markers use stock primitives to make movement,
heading, and spacing visible.

Use WASD and the mouse to move the visitor. Tab opens the controls and
releases the pointer. Use **Resume play** to return to the basin,
**Save checkpoint** and **Load checkpoint** for the same durable slot,
and Esc to exit.

## Build and play

Use .NET 10, Python 3.11 or newer, and a matching Poima runtime with
simulation, water, game UI, CoreCLR, compiled capsule casts, and
version-1 contact-preserving checkpoints. Interactive play also requires
Windows Vulkan. From the repository root:

```sh
dotnet build examples/underwater-school/Poima.UnderwaterSchoolGame.csproj -c Release --artifacts-path build/school-managed -m:1
dotnet build managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj -c Release --artifacts-path build/school-managed -m:1
dotnet build managed/Poima.NativeGame.Generator/Poima.NativeGame.Generator.csproj -c Release --artifacts-path build/school-managed -m:1
dotnet build/school-managed/bin/Poima.NativeGame.Generator/release/Poima.NativeGame.Generator.dll --components build/school-managed/bin/Poima.UnderwaterSchoolGame/release/Poima.UnderwaterSchoolGame.dll build/school-managed/components.json
```

Use Windows Python for interactive play and substitute your native engine
and hostfxr locations:

```powershell
python examples/underwater-school/run.py `
  --binary path/to/poima.exe `
  --hostfxr "C:/Program Files/dotnet/host/fxr/10.0.15/hostfxr.dll" `
  --bridge build/school-managed/bin/Poima.ManagedBridge/release/Poima.ManagedBridge.dll `
  --assembly build/school-managed/bin/Poima.UnderwaterSchoolGame/release/Poima.UnderwaterSchoolGame.dll `
  --manifest build/school-managed/components.json `
  --project build/my-underwater-school
```

On first launch the runner cooks the flat basin fixture, creates the
solid walls, and binds still water. It opens a native survey session to
read water depth at five wet locations and test one dry point outside
the basin. It persists the surveyed floor and surface heights before
loading gameplay. The sample uses this uniform stationary layer for
depth limits. During gameplay it probes native solid geometry directly.
Use a fresh project after an interrupted setup.

## Replay

Add `--verify` and use a fresh project directory with Python assertions
enabled. For WSL Python driving Windows Poima, pass `--windows-interop`
and use a Windows-visible build and project directory.
`--trace-directory` writes the original messages and evidence to a
separate fresh directory.

The replay saves while the school is turning and compares exact
selected observations after a same-process and a fresh-process load.
It checks the native water samples at each observed swimmer, committed
displacement and separation, solid boundary turns, and all five members
following the shared heading in four directions.
[Native evidence](../../docs/evidence/m2-underwater-school.md)

The [school steering helper](../../packages/ai/README.md#school-steering)
combines a shared heading with alignment, cohesion, and separation.
The game owns the static habitat survey, boundary probes, heading
selection and native kinematic moves. It measures velocity from
successive committed positions and saves the preceding sample for
each swimmer. The fixture demonstrates behavior with stock geometry.

## Optional animated swimmers

For a fresh project, append the four model options to the normal play or
verification command. Supply a skinned GLB and the exact name of an
in-place swim clip with rotation tracks. Choose its model-space forward
axis (`+x`, `-x`, `+z`, or `-z`) and a uniform scale that fits the
basin. The fish asset remains caller-supplied.

```powershell
--fish-model path/to/fish.glb --fish-clip "Armature|Swim" --fish-forward=+z --fish-scale 0.05
```

Those settings are for Quaternius's CC0 [Fish](https://poly.pizza/m/XWl86YFtpF).
The supplied clip uses fixed phase offsets for the five swimmers. The
native collider, steering pose, and tracked positions stay authoritative.
The runner places each model and its animation below that swimmer's
transform. It verifies the visual wrapper pose and animation clock in the
same restore comparison as the diagnostic replay. Keep the model's license
with any exported project.

For the stock diagnostic markers, launch without model options in a fresh
project. To reopen either prepared scene, reuse its project directory with
the ordinary play command.
