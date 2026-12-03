# Routine Yard

Follow a yard keeper as it leaves the workshop at 22:00 and walks home. Call
it to the violet gate, advance the clock through midnight to sunrise, then
release it to head for the green garden. The HUD shows the current destination
and the activity due on the keeper's schedule. The yard uses primitive markers
and a solid divider. The keeper walks with the native character controller and
takes the baked route around the divider.

The visitor moves with WASD and looks with the mouse. Tab opens the controls
and releases the pointer. Click **Resume play** to see commands take effect
after a pause. Esc closes the player. The clock starts at 21:50 and advances
one game minute per real second of simulation. **Advance to midnight** and
**Advance to sunrise** jump to the next occurrence. The two time controls
change the schedule and HUD clock while the scene lighting stays fixed.
**Save checkpoint** and **Load checkpoint** use one durable slot in the
project directory. Resume play after loading.

## Build and run

Use .NET 10, Python 3.11 or newer, the matching C# gameplay bridge with
hostfxr, and a Poima build with simulation, navigation, game UI and CoreCLR
development gameplay enabled. The interactive player also requires Windows
Vulkan. From the repository root:

```sh
dotnet build examples/routine-yard/Poima.RoutineYardGame.csproj -c Release --artifacts-path build/routine-managed -m:1
dotnet build managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj -c Release --artifacts-path build/routine-managed -m:1
dotnet build managed/Poima.NativeGame.Generator/Poima.NativeGame.Generator.csproj -c Release --artifacts-path build/routine-managed -m:1
dotnet build/routine-managed/bin/Poima.NativeGame.Generator/release/Poima.NativeGame.Generator.dll --components build/routine-managed/bin/Poima.RoutineYardGame/release/Poima.RoutineYardGame.dll build/routine-managed/components.json
```

Run with native Windows Python for the interactive player. Substitute your
paths to the engine and Windows hostfxr.

```powershell
python examples/routine-yard/run.py `
  --binary path/to/poima.exe `
  --hostfxr "C:/Program Files/dotnet/host/fxr/10.0.15/hostfxr.dll" `
  --bridge build/routine-managed/bin/Poima.ManagedBridge/release/Poima.ManagedBridge.dll `
  --assembly build/routine-managed/bin/Poima.RoutineYardGame/release/Poima.RoutineYardGame.dll `
  --manifest build/routine-managed/components.json `
  --project build/my-routine-yard
```

The runner authors the world when the project is empty, bakes and binds the
navigation asset, and loads the compiled game. Subsequent launches can reuse
this world and its save. Use a fresh destination if setup was interrupted
before navigation bound. The project directory is a development workspace.
The [compiled gameplay prerequisites](../../docs/MANAGED_GAMEPLAY.md#build)
and [navigation contract](../../docs/NAVIGATION.md) describe the native
configuration.

## Inspect and replay

Add `--verify` with a fresh project directory and Python assertions enabled.
When using WSL Python to run a Windows executable and write a Windows-visible
project, also pass `--windows-interop`. The verifier records actual navigation
and character queries, save results, gameplay fields, ordered route corners,
cursor, keeper matrix and logical UI. It restores the mid-route checkpoint in
the same process and a fresh native process and checks both continuations
against the first. Read `replay/routine-yard-evidence.json` and the original
stdio traces in the project directory. Add `--capture --gpu 1` with a Vulkan
build to check four fixed-camera readbacks. The verifier projects the observed
keeper into each image and checks its teal coat at the active station and the
other three station projections.

The [AI package](../../packages/ai/README.md#daily-routines) resolves the
scheduled and effective activity. The game shares its persisted time with
`WeatherClock`, maps activity IDs to authored markers, and submits a fresh
native route only when the effective activity changes. An incomplete route
leaves the keeper in place and shows the failed destination. A later effective
activity change triggers another query. The clock, active override and route
cursor live in the save, so an interruption can remain active while the
schedule crosses midnight or sunrise.

The [recorded replay](../../docs/evidence/m2-routine-yard.md) covers
Windows CoreCLR and NVIDIA Vulkan readbacks. Physical input, interactive
window presentation, Native AOT and population-scale behavior need separate
qualification.

For explicit activity windows with destination markers, see
[Night Market](market/README.md).
