# Village Crossing

Watch Mara and Ivo cross the village green on their way to the orchard and
workshop. They stop and turn toward each other to trade news about the well.
Approach either villager after the exchange to get a different response, then
step away and watch them return to their routine. Mara heads to the well at
08:10 and Ivo heads to the storehouse at 08:20. Each schedule follows the
village clock, including while a villager is talking.

Move with WASD and look with the mouse. Tab opens the controls and releases
the pointer. **Resume play** closes the controls. **Advance to 08:10** jumps
to the next occurrence of that time. **Save checkpoint** and **Load checkpoint**
use one durable slot in the project directory. Resume play after loading.
Esc closes the player.

The clock begins at 08:00 and advances one village minute per real second of
simulation. The exchange and visitor responses are authored captions. The
coat colors distinguish the two villagers, and their facing shows who has
their attention. Stay near a villager for a short greeting, step away,
and return within two seconds of the last completed greeting. That villager
recognizes the visitor and has a different line. Leaving before the greeting
completes leaves its memory unchanged.

## Build and play

Use .NET 10, Python 3.11 or newer, a matching managed bridge and hostfxr, and a
Poima build with simulation, navigation, game UI and CoreCLR development
gameplay enabled. Interactive play also requires Windows Vulkan. From the
repository root:

```sh
dotnet build examples/village-crossing/Poima.VillageCrossingGame.csproj -c Release --artifacts-path build/village-managed -m:1
dotnet build managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj -c Release --artifacts-path build/village-managed -m:1
dotnet build managed/Poima.NativeGame.Generator/Poima.NativeGame.Generator.csproj -c Release --artifacts-path build/village-managed -m:1
dotnet build/village-managed/bin/Poima.NativeGame.Generator/release/Poima.NativeGame.Generator.dll --components build/village-managed/bin/Poima.VillageCrossingGame/release/Poima.VillageCrossingGame.dll build/village-managed/components.json
```

Use native Windows Python and substitute the installed engine and hostfxr:

```powershell
python examples/village-crossing/run.py `
  --binary path/to/poima.exe `
  --hostfxr "C:/Program Files/dotnet/host/fxr/10.0.15/hostfxr.dll" `
  --bridge build/village-managed/bin/Poima.ManagedBridge/release/Poima.ManagedBridge.dll `
  --assembly build/village-managed/bin/Poima.VillageCrossingGame/release/Poima.VillageCrossingGame.dll `
  --manifest build/village-managed/components.json `
  --project build/my-village
```

The runner authors the primitive scene, bakes the static walking surface and
loads the compiled game when the empty world first opens. Reopen the same
project to use its existing scene and save. If initial setup stops before
navigation binds, use a fresh directory. This version adds a social component
to each villager. Use a fresh directory for this version alongside any
projects and checkpoints saved with the earlier sample.

## Replay the encounter

Add `--verify` and use a fresh project directory with Python assertions
enabled. For WSL Python driving a Windows executable, also use
`--windows-interop` and place the build and project on a Windows-visible
drive. Add `--capture --gpu 1` for an optional fixed-camera Vulkan readback
during the exchange.

The verifier sends semantic movement through the native character controller.
It inspects both villagers' committed transforms and gameplay components,
the visitor pose, the clock and encounter state, and UI captions. It checks
that the greeting holds the two routes, that Mara takes her new route after
the time jump while Ivo resumes his original route, and that Ivo reacts as
the visitor approaches and leaves. It loads a checkpoint made during the
greeting in the original and a fresh process and compares those observations
through the rest of the replay. Original requests and responses and the
comparison record are under `replay/` in the project directory.

To reproduce the early greeting save at tick 82, add `--early-turn`. The
verifier retains the original and both restored observations, reports every
exact difference, and returns a failing status if they differ. The logical
checkpoint reproduced a small future vertical difference on Windows 0.0.523.
Use the same early replay with `--early-turn --contact-checkpoint` in a separate
fresh directory to author the version-1 contact-preserving world profile.
That profile passed the same strict comparisons on the same executable.
Use a runtime that advertises this profile. [Contact-preserving checkpoints](../../docs/RUNTIME.md#contact-preserving-checkpoints)

For a saved recognition replay, use `--verify --social-memory --contact-checkpoint`
on a fresh project. It follows a brief interrupted visit, a completed greeting
with Ivo, a checkpoint after departure, a recognized return, and the original
greeting after expiry. The same-process and fresh-process loads must reproduce
every selected observation, including the ordered participant IDs, completion
ticks, and captions.

The encounter uses [PairedGreeting](../../packages/ai/README.md#paired-greetings)
and a single saved state for the authored pair. Routes and proximity state
live on the persistent actor entities. This open-green sample uses proximity
as its social cue. Occlusion, voice acting and crowd arbitration are outside
the sample's scope.

See the [native replay record](../../docs/evidence/m2-village-crossing.md) for
the tested runtime, observed save behavior and artifact hashes.
