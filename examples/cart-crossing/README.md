# Cart Crossing

Mara, Ivo, and Nell head across the market while a loaded cart moves between
the stalls. The cart pauses on the crossing, then continues. The pedestrians
yield from their current positions and resume their original walks when the
back of the cart clears. Watch the waiting and walking captions as they pass.

Move the visitor with WASD and look with the mouse. Tab opens the checkpoint
controls and releases the pointer. **Resume play** returns to the market.
**Save checkpoint** and **Load checkpoint** share one durable slot. Esc closes
the player.

## Build and play

Use .NET 10, Python 3.11 or newer, and a matching Poima runtime with simulation,
navigation, game UI, CoreCLR gameplay and version-1 contact-preserving
checkpoints. Interactive play also requires Windows Vulkan. From the repository
root:

```sh
dotnet build examples/cart-crossing/Poima.CartCrossingGame.csproj -c Release --artifacts-path build/cart-managed -m:1
dotnet build managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj -c Release --artifacts-path build/cart-managed -m:1
dotnet build managed/Poima.NativeGame.Generator/Poima.NativeGame.Generator.csproj -c Release --artifacts-path build/cart-managed -m:1
dotnet build/cart-managed/bin/Poima.NativeGame.Generator/release/Poima.NativeGame.Generator.dll --components build/cart-managed/bin/Poima.CartCrossingGame/release/Poima.CartCrossingGame.dll build/cart-managed/components.json
```

Run the interactive player with Windows Python. Substitute your engine and
hostfxr locations:

```powershell
python examples/cart-crossing/run.py `
  --binary path/to/poima.exe `
  --hostfxr "C:/Program Files/dotnet/host/fxr/10.0.15/hostfxr.dll" `
  --bridge build/cart-managed/bin/Poima.ManagedBridge/release/Poima.ManagedBridge.dll `
  --assembly build/cart-managed/bin/Poima.CartCrossingGame/release/Poima.CartCrossingGame.dll `
  --manifest build/cart-managed/components.json `
  --project build/my-cart-crossing
```

The runner creates and bakes the authored market on the first launch and
reuses the world and checkpoint on subsequent launches.

## Replay

Use `--verify` with Python assertions enabled and a fresh project directory.
When WSL Python launches Windows Poima, also pass `--windows-interop` and use
a Windows-visible build and project directory. The runner writes the traces
and evidence under the project directory by default. Supply
`--trace-directory` with a fresh path to store the traces elsewhere.

The replay inspects the stopped cart, confirms the native collider blocks
an otherwise straight navigation route, and saves while the cart is moving
again and all three pedestrians are still yielding. It checks clearance
at native simulation ticks and compares the selected observations through
departure and arrival after same-process and fresh-process loads.

The [crossing policy](../../packages/ai/README.md#moving-obstacle-crossings)
uses the cart's committed transform, collision footprint and velocity.
Each pedestrian's existing route and cursor remain in game state during
the yield. The cart is a translating kinematic body with a finite authored
passage. It leaves the crossing under the same timed motion after restore.
[Native replay evidence](../../docs/evidence/m2-cart-crossing.md)
