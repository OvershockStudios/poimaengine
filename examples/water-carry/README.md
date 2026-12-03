# Water Carry

Aim at the copper vessel's rack and press E to pick it up. Move over to the
cistern, aim at its back plate and press E to fill. Walk around the left side
of the cistern and across the dry yard. Use the same action at the trough to
pour. A second trip fills the trough to six litres and leaves two litres in
the vessel. You can check the three volumes on the HUD. Save while carrying
water and continue the trip after loading.

The yard uses the native region's three finite reservoir inventories, an
authored dry terrain cell, and a normally closed drain port. Cistern and
trough have placed water surfaces. The game maps the unplaced `vessel`
reservoir to a visible native item whose attachment follows the player
camera. The ray must hit the intended station within reach, and the actual
vessel binding must name the held socket. The game keeps feedback and a
transfer count in C# state. The region owns all litres through the
[reservoir exchange service](../../docs/SHALLOW_WATER.md#carry-water-with-a-gameplay-item).

## Build and play

Use a simulation build exposing `water_reservoir_exchange_v1`, CoreCLR
development gameplay and its matching SDK. The interactive player requires
Windows Vulkan and game UI support. Compile with .NET 10:

```sh
dotnet build examples/water-carry/Poima.WaterCarryGame.csproj -c Release --artifacts-path build/water-managed -m:1
dotnet build managed/Poima.ManagedBridge/Poima.ManagedBridge.csproj -c Release --artifacts-path build/water-managed -m:1
```

From the repository root with Python 3.11 or newer, pass paths on the
engine's operating system:

```sh
python examples/water-carry/run.py \
  --binary path/to/poima \
  --hostfxr path/to/hostfxr \
  --bridge build/water-managed/bin/Poima.ManagedBridge/release/Poima.ManagedBridge.dll \
  --assembly build/water-managed/bin/Poima.WaterCarryGame/release/Poima.WaterCarryGame.dll \
  --project build/my-water-yard
```

The launcher creates the project in a fresh directory and reuses it on
subsequent launches. Use a new project directory if the initial authoring
fails before water is bound. Move with WASD, look with the mouse, and press E
to use the aimed station. Tab releases the pointer. Use the checkpoint
buttons and **Resume** to continue play. The sample writes its checkpoint
under the project directory. Match the authored world and game assembly
when restoring.

Add `--verify` and use a fresh project to drive the real player controller
with recorded semantic inputs. The runner checks a full vessel, a detached
vessel, empty pouring, and a full receiver. It checks that the carried item
moves as the visitor crosses the dry cell and that supplies, drains and
combined native volume agree. Same-process and fresh-process replay compare
native reservoir rows, overall ledger, selected world matrices, attachment,
gameplay state and UI elements. Trace and evidence files are placed under
`replay/` in the project.

For the batch rollback check, build
`tests/reservoir_exchange_gameplay/Poima.ReservoirExchangeFault.csproj` and
pass its assembly with `--fault-assembly`. This separate test game rejects an
unknown reservoir, stages a valid exchange and fails on the next tick of
the same native batch. The verifier compares the snapshots before and after
rejection, then runs the same operation successfully.

The [qualification record](../../docs/evidence/m2-water-carry.md) reports
the Linux CoreCLR replay, first-tick rollback and save checks, and retained
archive comparison.
