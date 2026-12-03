# Doorway Crossing

Mara and Ivo both leave their stalls at 08:00. When they reach opposite
sides of the narrow doorway, one crosses while the other waits in a marked
bay. Once the first villager clears the far side, the waiting villager
takes the doorway. At 08:08 they head back the other way. The clock advances
one village minute per real second of simulation.

Move with WASD and look with the mouse. The visitor starts facing the doorway.
Use Tab to open the controls and release the pointer, **Resume play** to return
to the courtyard, and Esc to close the player. The caption shows who is
approaching, waiting, crossing, and working at a stall. **Save checkpoint** and
**Load checkpoint** use one durable slot in the project directory.

## Build and play

Use .NET 10, Python 3.11 or newer, and a matching Poima runtime with simulation,
navigation, game UI, CoreCLR gameplay and version-1 contact-preserving
checkpoints. Interactive play also requires Windows Vulkan. From the
repository root:

```sh
dotnet build examples/doorway-crossing/Poima.DoorwayCrossingGame.csproj -c Release --artifacts-path build/doorway-managed -m:1
dotnet build managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj -c Release --artifacts-path build/doorway-managed -m:1
dotnet build managed/Poima.NativeGame.Generator/Poima.NativeGame.Generator.csproj -c Release --artifacts-path build/doorway-managed -m:1
dotnet build/doorway-managed/bin/Poima.NativeGame.Generator/release/Poima.NativeGame.Generator.dll --components build/doorway-managed/bin/Poima.DoorwayCrossingGame/release/Poima.DoorwayCrossingGame.dll build/doorway-managed/components.json
```

Use native Windows Python for interactive play and substitute the installed
engine and hostfxr:

```powershell
python examples/doorway-crossing/run.py `
  --binary path/to/poima.exe `
  --hostfxr "C:/Program Files/dotnet/host/fxr/10.0.15/hostfxr.dll" `
  --bridge build/doorway-managed/bin/Poima.ManagedBridge/release/Poima.ManagedBridge.dll `
  --assembly build/doorway-managed/bin/Poima.DoorwayCrossingGame/release/Poima.DoorwayCrossingGame.dll `
  --manifest build/doorway-managed/components.json `
  --project build/my-doorway
```

The runner authors the courtyard, bakes the navigation surface, and binds the
contact-preserving save profile when it creates the world. It reuses the world
and slot on subsequent launches. Use a fresh directory after an interrupted
setup if navigation had yet to bind.

## Replay

Add `--verify` with a fresh project directory and Python assertions enabled.
To run Windows Poima from WSL Python, also pass `--windows-interop` and use a
Windows-visible project and build directory. The verifier records the native
transforms, walking state and UI on each sampled tick. It checks simultaneous
bay arrival in both directions, each grant and clear-point handoff, the
waiting actor's position, the jamb geometry, and the minimum distance between
the two actors. It saves while Ivo yields to Mara and compares same-process and
fresh-process continuation through the return trip. The original request and
response traces and the evidence JSON are under `replay/`.

[PairedPassage](../../packages/ai/README.md#paired-passage) owns the decision
about who may enter. The game owns its two distinct approach bays, clear
points, live native route queries, movement and schedules. It holds the grant
until the owner reaches the clear point, including when the visitor is in
the way. Route failures leave the actor in place. More participants, several
competing passages, and rerouting around a player who stays in the doorway
require game-specific coordination. [Native replay evidence](../../docs/evidence/m2-doorway-crossing.md)
