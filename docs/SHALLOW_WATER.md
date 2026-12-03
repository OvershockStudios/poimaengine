# Local water volume

[The native water grid](../include/poima/shallow_water.hpp) moves water through
bounded basins, channels and floodable ground. A caller supplies floor heights,
opens or blocks passages, adds or drains water at chosen cells, and advances
fixed steps. A world can bind one region to cooked terrain and use named inputs
to control gates. The solver uses a single layer of overdamped flow.

## Author a terrain-bound region

Use Poima 0.0.353 or later. Cook and bind the native terrain following
[terrain authoring](TERRAIN.md#author-terrain-in-a-world). Retain the terrain
recipe digest and tile entity IDs in the order the cooker returned them.
Discover `world.water.plan` and `world.water.cook` through `world.describe`
or MCP `poima_discover`.

Plan the region at the current world revision. This example puts two one-metre
cells on a terrain footprint covering X 0–2 m and Z 0–1 m. Replace the digest
and ID placeholders with values from the current project.

```json
{
  "revision": 2,
  "terrain": {"source": "terrain/basin.json"},
  "expected_terrain_recipe_sha256": "<reviewed terrain recipe SHA-256>",
  "tile_entities": ["<first cooked tile entity ID>"],
  "grid": {"cells_x": 2, "cells_z": 1, "cell_size_m": 1,
    "origin_x_m": 0, "origin_z_m": 0, "relaxation_per_second": 6},
  "initial_depths_m": [0.75, 0],
  "faces": [{"cell": [0, 0], "axis": "x", "openness": 0,
    "sill_height_m": 0.25, "action": "sluice.toggle", "action_openness": 0.5}],
  "exchanges": [{"cell": [1, 0], "source_m3_per_second": 0,
    "drain_m3_per_second": 0.012}]
}
```

`terrain` also accepts `recipe` with inline JSON text. Draft file paths start
at the entry world's directory. The region must fit the rounded terrain
surface, including its outer cell corners. The cooker samples each bed at the
cell centre. Selected terrain tiles have root `StaticMesh` and `MeshCollider`
pairs bound to primitive zero at identity transforms.

Send the same request to `world.water.cook` with `expected_plan_sha256` from
the preview. This publishes the exact reviewed `.pwater` bytes. Bind the hash
in a [guarded world transaction](WORLD_SERVICE.md#iteration-conflicts-and-retries)
with `{"op":"water.set","asset":"<plan_sha256>"}`. Use `asset:null` to
clear it. Undo and redo use the same authored field. A stale revision, recipe,
plan or tile binding returns `-32009`. A missing or corrupt package returns
`-32050`. Recook and rebind after changing terrain tiles. Active sessions
continue using their frozen definition until stopped or replaced.

If project preflight stops on a stale binding, open the entry world directly
with `poima world <world.json>`. Clear the stale binding or cook and bind a new
region before opening through the project manifest again.

After binding, inspect the initial water surface in the editor's Scene view
or the stopped Game camera. Agents can capture the same initial depths with
`world.capture` at the current authored revision. Select the underlying terrain
to edit the bed, and use the water binding to change the region. Capture a
runtime tick to inspect the result of flow, rainfall, or an open sluice.

One region supports up to 32×32 cells, 128 authored faces and 128 exchange
cells. Omitted depths start dry. Interior faces default to open, so close the
other faces of a dam to prevent bypassing a sluice. Sills use absolute world Y.
Named input presses flip each matching face between its initial and action
openness. Held inputs leave the gate in place. One press can operate several
faces. Authored source and drain rates apply each committed 60 Hz tick.

## Collect precipitation

Set optional `rain_cells` in the plan and cook requests to designate an open
catchment, for example `"rain_cells":[[0,0],[1,0]]`. Addresses must be unique
and within the grid. The plan orders them by Z then X before hashing.
An absent or empty list keeps the original region format and behavior.
A nonempty list requires an export runtime with `features.water_rain`.
Rain-only regions use `.pwater` v2.

Give the runtime the same one-second precipitation samples used for
[surface wetness](SURFACE_WETNESS.md#apply-rain-and-drying), through
`runtime.wetness.step` or compiled gameplay's `AdvanceSurfaceWetness`.
A catchment can use the clock without a `SurfaceWetness` receiver.
The summed batch depth in nanometres becomes water depth in each designated
cell on the first simulation tick. Existing source and drain rules run next,
then water flows across open faces. A batch advances the weather cursor by
its number of game seconds and uses the requested number of 60 Hz simulation
ticks. Identical doses produce the same total supplied volume at the same
catchment area. Drain and flow results follow the actual simulation cadence.

The authored list defines which cells collect direct precipitation. Adjacent
cells can receive runoff across open faces. Film retention, drying, and
moving shelter affect drawable receivers. These settings do not affect
catchment supply.

Cook a separate bed to use water beside [compactable snow](TERRAIN.md#compact-snow-on-cooked-tiles).
The water grid rectangle and the snow lattice must have disjoint interiors
in XZ. They can share a boundary. The exported game reports the combined
requirement as `needs_snow_water`.

## Author surface ripples

Use Poima 0.0.374 or later. Add `surface_ripples` to the plan and cook request
to change the shading normals of wet cells. All four fields are required when
selected.

```json
{"surface_ripples":{"wavelength_m":0.75,"slope":0.14,"period_ticks":60,"heading_degrees":30}}
```

Choose a wavelength from 0.10 to 8 metres, a normal slope from 0 to 0.4,
an integer period from 8 to 3600 ticks, and a heading from −180 to 180 degrees.
The heading is zero along world +X and rotates toward +Z for positive angles.
Phase follows the committed simulation tick, so replay, pause and save restore
retain the same phase at the same tick. The solver still determines depths,
volume and the water mesh. The terrain retains its authored collision.
A slope of zero keeps the original shading and retains the authored profile.
The renderer combines two directional waves and fades their slopes as the
projected wavelength approaches pixel scale. Forward and deferred lighting
use the resulting shading normals.

Plan, cook and `runtime.water.inspect` return the selected profile. It uses
`.pwater` v3, including when combined with a rain catchment. Omission preserves
the earlier region encodings. A different profile produces a different
region hash. Save restoration checks the region hash from the save.
Dependency and project inspection report
`needs_water_ripples` for selected profiles. Build and bundle verification
require a Vulkan runtime with `features.water_ripples`.

The Vulkan fixture checks normals, terrain collision and save continuation in
relocated builds. With a matching installed Windows runtime, run it from WSL.

```sh
python3 tests/water_ripples_capture.py build/installed/bin/poima.exe \
    --runtime-root build/installed --output build/ripple-captures \
    --windows-interop --lighting-path deferred
```

## Author directional wave layers

Use Poima 0.0.390 or later. Supply `surface_wave_layers` to the water plan
and cook methods when a surface needs independently moving wave directions.
This profile accepts one to four ordered layers with a combined slope of at
most 0.4. Choose one of `surface_wave_layers` and `surface_ripples`.

```json
{
  "surface_wave_layers": [
    {"wavelength_m": 1.8, "slope": 0.055, "period_ticks": 64, "heading_degrees": 22},
    {"wavelength_m": 0.94, "slope": 0.037, "period_ticks": 49, "heading_degrees": -39},
    {"wavelength_m": 0.57, "slope": 0.028, "period_ticks": 37, "heading_degrees": 75},
    {"wavelength_m": 0.31, "slope": 0.017, "period_ticks": 27, "heading_degrees": -108}
  ]
}
```

Each layer uses the [ripple parameter ranges](#author-surface-ripples).
Choose several wavelengths and headings to break up parallel highlights.
Each phase follows the committed tick modulo its own period. The renderer
filters each gradient at its projected pixel footprint, sums the gradients
and normalizes the result. This controls shading while the water grid
determines the visible and queried surface heights, volume and flow.

Cooked layered regions use `.pwater` v4. Layer order participates in the
content hash and is returned by `runtime.water.inspect`. Rain can coexist
with the profile. An all-zero selection gives the unlayered shading and
still uses the v4 package. Project and game inspection expose
`needs_water_wave_layers`, and export requires a simulation and Vulkan
runtime that advertises `features.water_wave_layers`.

The [layered water contract](../tests/water_wave_layers_contract.py) checks
the cooked package, native water state, save continuation, export admission
and Vulkan normals. Pass `--runtime-root`, `--windows-interop` from WSL, and
`--gpu` to exercise the standalone capture path. The forward and deferred
recipes use `--lighting-path`.

## Displace the water surface

Add `surface_swell` to the same region plan and cook request. This example
uses a grid with cells no larger than 1.1 metres.

```json
{
  "surface_swell": [
    {"wavelength_m": 5.4, "slope": 0.16, "period_ticks": 152, "heading_degrees": 32},
    {"wavelength_m": 4.4, "slope": 0.08, "period_ticks": 118, "heading_degrees": -25}
  ]
}
```

Enable `optics.follow_terrain`. Each of the one to four layers needs at least
four cells per wavelength. Wavelength ranges from 0.1 to 1,024 metres and a
period from 8 to 3,600 simulation ticks. Heading zero travels along world +X,
with positive angles turning toward +Z. Slope is positive and the sum is
at most 0.4. Each layer's amplitude is slope times wavelength divided by
`2π`. Their sum is bounded by half a cell or eight metres, whichever is lower.
Keep the optional, shorter `surface_wave_layers` or `surface_ripples` for
shading detail. Existing region plans can add swell through a new cook.

The engine samples the sine waves at the cell centres and shared corners
using the committed tick. Geometry and optical rays use the same piecewise
planar surface. The wetted shore stops where that surface meets the fitted bed.
An adjoining dry wedge needs a wet donor and an open face. The committed stage
must exceed the sill before that face can supply the wedge. Water exchange,
storage and rain accounting continue through the conserved grid.

`runtime.water.inspect` returns the height, geometric normal and submersion
for wet point samples. The `cells` rows and `volume_m3` describe the grid.
A listener at a fixed position can enter or leave the water as the swell
passes. Runtime and save restoration derive the wave phase from the saved
tick. Camera translation and projection leave that phase intact.

Single-sample Vulkan captures use the tilted surface for entry and exit,
refraction, shoreline foam and sprite attenuation. Caustics use the displaced
entry height and the local surface slope when the solver finds a stable light
path. Scene capture reports `water_optics.surface_swell` and the rendered
camera's submersion. The multisampled fallback draws the region's displaced
surface mesh. The region remains bounded to its authored footprint.
Ocean LOD and breaking-wave transport remain separate systems.

The selected field cooks `.pwater` version 11. Project and game inspection
report `needs_water_surface_swell`, and exporting requires
`features.water_surface_swell`. Omission retains the earlier artifact formats.
The [swell fixture](../tests/water_surface_swell_capture.py) compares
independent clipped wave prisms with rendered HDR and checks fresh-process
save continuation, spatial audio and export admission.

### Trace entry into water

Pass up to 64 `segments` to `runtime.water.inspect` with the current
`session_id` and `tick`. Each segment has `from_world` and `to_world`
endpoints in metres as `[x, y, z]` vectors within ±1,000 km of the origin.
The results follow request order. Each entry reports `fraction` from 0 to 1,
`position_m`, an upward-facing unit `normal`, the `cell` as `[x, z]`,
and `offshore`. A miss returns null. Offshore hits have a null cell.

Entry is measured toward the wet side of the top surface. This includes
descending onto flat water and crossing the sloped face of a swell. The
query visits only the crossed grid cells. It uses the fitted wedges, dry
bed clipping and saved wave phase for local water, and the fixed medium
plane offshore. Short waves used for shading leave the entry position intact.
Side entry through a grid wall and exit through the top are outside this
query. Use the existing point query to inspect current submersion.
[Uniform grid traversal reference](https://www.eecs.yorku.ca/~amana/research/grid.pdf)

World particle emitters can [use this contact](PARTICLES.md#splash-on-the-water-surface)
to stop drops and spawn splash effects.

### Float a dynamic box

Add `buoyancy` to a dynamic `BoxCollider` on a hierarchy root. This
example gives a one-metre cube a mass of 250 kg at unit scale. In calm
freshwater deep enough to float, it displaces about 0.25 m³ at equilibrium.

```json
{
  "motion": "dynamic",
  "half_extents": [0.5, 0.5, 0.5],
  "mass": 250,
  "friction": 0.6,
  "restitution": 0,
  "buoyancy": {"linear_drag": 0.6, "angular_drag": 0.2}
}
```

The water displacement calculation uses the scaled, rotated box and clips
it against the intersected water volumes. Dry cells, the fitted terrain bed,
local swell and the fixed offshore plane shape that volume. Poima applies
lift at the center of the submerged part, so an edge touching the water can
tip the body. The Jolt impulse uses freshwater density of 1,000 kg/m³ and
caps lift at 32 times the body's weight. Drag uses the submerged fraction
and the [local water velocity](#carry-floating-objects-with-a-current).
[Jolt buoyancy implementation](https://github.com/jrouwe/JoltPhysics/blob/036ea7b1d717b3e713ac9d8cbd47118fb9cd5d60/Jolt/Physics/Body/Body.cpp#L181)

Both drag coefficients accept 0–2 and default to 0.6 and 0.2. Use an empty
`buoyancy` object for both defaults. Mass must be at least 1 g. A world can
have up to 64 live buoyant bodies, including instances spawned from templates.
Dry boxes use normal rigid-body motion. Submerged boxes wake to receive
the impulse. Each physics step reads the water from the start of the tick.
The displaced volume is used for forces. The water balance remains owned
by the region solver.

Pass `bodies` with up to 64 buoyant entity IDs to `runtime.water.inspect`.
Supply the current `structure_revision` when runtime membership has changed.
The result reports `body_volume_m3`, `submerged_volume_m3`,
`center_of_buoyancy` in world metres or null when dry, and `lift_n`.
These values describe the current body pose and water state. A previously
applied impulse can differ if the body moved or the water changed during
the tick.

Export with a runtime advertising `features.water_buoyancy`. Run the
[buoyancy fixture](../tests/water_buoyancy_capture.py) for geometry, motion
and checkpoint continuation. Add `--gpu` for Vulkan images and
`--runtime-root` to check the relocated export.

### Carry floating objects with a current

Supply `currents` in the region plan and cook request. This example limits
the velocity to 1.2 m/s and uses a 2 cm minimum depth when reconstructing
velocity in a thin wet cell.

```json
{"max_speed_m_s": 1.2, "min_depth_m": 0.02}
```

The grid records the volume actually transferred across each cell face.
The completed tick's discharge provides a horizontal, depth-averaged velocity.
Poima interpolates between a cell's opposing faces and limits the velocity
using the committed depth and the profile. The normal flow at a sealed face
is zero. A sluice can change the current when its action changes openness.
The local field uses the accounted grid water. Dry points and the offshore
plane report a still-water velocity.
[Staggered-grid discharge reference](https://gmd.copernicus.org/articles/14/3577/2021/)

Buoyant boxes sample the volume-weighted velocity of the water they overlap.
Drag acts at the center of buoyancy against the body's relative velocity at
that point, so a stationary object can be carried by flow. The next physics
step uses the preceding committed water tick. Forces act on the body and the
regional solver retains ownership of all water transfers.

`max_speed_m_s` accepts 0.1–30 m/s. `min_depth_m` accepts 0.001–1 m.
The profile cooks `.pwater` version 16 and requires
`features.water_currents` for export. The saved transfer record restores the
current before the next physics step. Existing plans without a current
profile use the earlier still-water force path and snapshot formats.

`runtime.water.inspect` adds `water_velocity_m_s` to requested points and
buoyant bodies in a region with currents. Use `current_faces` to inspect up
to 64 interior faces as `{"cell":[1,0],"axis":"x"}`. Each result reports
`discharge_m3_s`, positive toward increasing X or Z. The
[counterflow fixture](../tests/water_currents_capture.py) compares both
directions with an independent water ledger and replays a relocated save.

### Leave wakes behind floating props

Supply `surface_wakes` in a water plan with `optics.follow_terrain: true`.
The profile below works with one-metre cells. A moving buoyant box adds a
crest in the direction of its motion through the water and a trough on
the other side of the transfer.

```json
{
  "speed_m_s": 5,
  "damping_per_second": 4,
  "max_amplitude_m": 0.1,
  "body_gain": 1
}
```

The wave field advances on the water tick. Open wet faces couple adjacent
cells and partially open gates attenuate the wave transfer. Closed or dry
seams anchor the affected corners. Prop sources use relative motion at the
center of buoyancy and scale by immersion and body size. Wakes propagate
after the source moves on and decay toward the underlying water surface.
The grid still owns the water volume ledger.
[Interactive water wave research](https://visualcomputing.ist.ac.at/publications/2018/WSW/)

Wave speed is 0.1–30 m/s with a limit of half a cell per tick. Damping
is 0.5–20 per second. Amplitude is 0.001–0.25 m and at most 12% of the
cell width. Combined wake and authored swell amplitude is limited to
half a cell or 8 m, whichever is smaller. Body gain is greater than zero
and at most one. A body can generate a wake when it is 1–99% submerged
and moves through the water faster than 0.05 m/s horizontally.

Read `runtime.water.inspect` at the committed tick. Selected cells
report `wake_height_m` and `wake_vertical_step_m`. Point submersion and
segment crossings include the displaced surface, which also drives
buoyancy and fitted-water rendering. `render_diagnostics.water_optics`
reports when the rendered region uses `surface_wakes`.

This profile cooks `.pwater` version 17 and saves both the height field
and its vertical increment. Export with `features.water_surface_wakes`.
The [wake fixture](../tests/water_wakes_capture.py) checks that a crest
crosses an optical probe while the underlying grid stage is below it,
then compares the field and captured frames after save restoration.

### Let props push water into adjacent cells

Add `body_displacement` when planning and cooking a local region. Keep
`buoyancy` on each dynamic box that should move water. This example lets
a body raise the regional water stage by up to ten centimetres.

```json
{"max_rise_m": 0.1}
```

At the start of a tick, Poima clips each participating box against the
committed water geometry. It accumulates the submerged volume in each
overlapped cell, converts it to an equivalent height and uses the higher
stage for the next transfer. The extra pressure can move water through an
open gate or leave a raised stage behind a sealed gate. Each outgoing face
is limited by the donor's water. Removing the box frees its occupied
space on the next tick.

`max_rise_m` accepts 0.01–4 m and at most twice the cell width. The
applied rise is also limited to one quarter of each cell's water-equivalent
depth to keep the explicit transfer stable. This is a bounded,
depth-averaged approximation to excluded volume. The solver tracks liquid
volume separately from the raised surface. Rain, wells and drains retain
their existing volume accounting.
[Two-way shallow-water interaction research](https://diglib.eg.org/items/c70c2671-ab7e-49ab-8136-7caf47ca7d59)

In `runtime.water.inspect`, a selected cell reports
`body_occupied_depth_m` after the authored cap and
`body_surface_rise_m` after the depth limit. Its `depth_m` and
`volume_m3` describe liquid. Points and segments use the resulting
geometric surface. Currents can report the signed flow generated by the
body, and wakes can add their separate displacement to the surface.

The profile cooks `.pwater` version 18 and saves the occupation field.
Export with `features.water_body_displacement`. The
[displacement fixture](../tests/water_body_displacement_capture.py)
checks a sealed sluice, a downstream waterline rise, backflow after
removal, and save continuation in the relocated build.

### Fill and drain connected reservoirs

Add `storage` to the water plan and cook requests to connect finite tanks,
cisterns or raised basins to the terrain. Each reservoir models a fixed
horizontal cross-section. Its water surface in metres is its floor height
plus the stored cubic metres divided by the area in square metres.

```json
{
  "storage": {
    "reservoirs": [
      {"id": "cistern", "floor_height_m": 0, "area_m2": 1,
       "capacity_m3": 2, "initial_volume_m3": 0.85}
    ],
    "ports": [
      {"id": "sluice", "from": {"reservoir": "cistern"}, "to": {"cell": [0, 0]},
       "sill_height_m": 0, "conductance_m2_s": 12, "max_flow_m3_s": 20,
       "openness": 0, "action": "sluice.release", "action_openness": 1}
    ]
  }
}
```

Author 1–32 reservoirs and 1–128 ports. Use unique IDs within each list and
the same lowercase name grammar as input actions. The area is 0.01–1,000,000 m²,
the capacity is 0.001–1,000,000 m³, and the capacity divided by area cannot
exceed a depth of 1,000,000 m. Initial volume must fit the capacity. A port
connects two different endpoints, at least one of which is a reservoir.
Use interior faces for terrain-to-terrain flow. Sill and floor elevations
are in metres within ±1,000,000. Conductance and maximum flow must be positive
and at most 1,000,000 in their respective units. Port openings are in [0,1].
On a pressed action edge the port toggles between its initial opening and
`action_openness`, which defaults to 1.

The simulator compares the surfaces above the higher of the sill and the
endpoint floors. Water can flow in either direction. Conductance multiplied
by that head difference is a flow rate in m³/s. The solver caps it by the
authored maximum and opening, available water, the stability allowance for
active connections, and receiving capacity. Ports compute from the same
beginning-of-tick water state. Competing inflows share the available space
in proportion to their proposals. Water received by storage ports during a
tick becomes available to the network on its next tick. Terrain water can
already spread through interior faces in the current tick. Rain and external
sources and drains are applied to terrain after storage transfers. Closed
gates and full receiving reservoirs stop flow.

`runtime.water.inspect` reports the total liquid volume, the separate
`grid_volume_m3`, each reservoir stage and volume under `storage`, and
`discharge_m3_s` for the last committed transfer. Positive discharge follows
the authored `from` to `to` direction. `last_step` accounts for the combined
volume, with internal transfers excluded from supply and drain. Terrain
optics, waterline sound and point queries follow the water added to and
removed from terrain cells. Give a tank a [footprint](#place-a-reservoir-in-the-world)
to use the same systems inside it.

The guarded cook sorts both lists by ID for a stable plan hash. Storage
without footprints uses `.pwater` v19. Runtime snapshots preserve volumes, openings and the last
transfer for every port. Project, world and game inspection report
`needs_water_storage`. Export requires a simulation runtime advertising
`features.water_storage`.

Run the [storage fixture](../tests/water_storage_capture.py) on a simulation
build. Supply `--runtime-root` and `--gpu` to check the waterline and relocated
save on Windows. Add `--windows-interop` from WSL.

#### Place a reservoir in the world

Add `footprint` to a reservoir and enable the region's `optics`. Use
`min_xz_m` for the corner with the lowest X and Z and `size_xz_m` for the two
horizontal lengths. Their product must match `area_m2` within a relative
tolerance of `1e-10`.

```json
{
  "id": "cistern",
  "floor_height_m": 0,
  "area_m2": 1,
  "capacity_m3": 2,
  "initial_volume_m3": 0.85,
  "footprint": {"min_xz_m": [1.5, -5.5], "size_xz_m": [1, 1]}
}
```

Each length is at least 0.01 m. The footprint edges, floor and full water
level stay within ±1,000,000 m. The maximum X and Z edges are exclusive.
Footprints can touch the edges of the terrain-water grid, the offshore
water plane or another footprint. Their interiors must remain disjoint.
Author the container's walls, mesh and colliders separately. Its water
level follows the committed volume and its floor and footprint stay fixed.

On the single-sample Vulkan path, tank water uses the region's extinction,
scattering and Fresnel reflectance. When enabled, screen-space refraction
can validate a hit inside a reservoir. Terrain-specific foam, swell and
caustics stay on the terrain. The multisample path uses a simple top mesh.
Gameplay point queries return `column.reservoir`; top-surface sweep hits
return `reservoir`. The existing listener filter, particle water contacts
and box buoyancy can use that same water level. Pressure from a moving box
still affects terrain cells only. To carry a finite volume with an item,
use the [gameplay transfer API](#carry-water-with-a-gameplay-item).

Placed reservoirs cook `.pwater` v20. Export needs `features.water_reservoirs`.
The [fixture](../tests/water_reservoir_capture.py) verifies a gate transfer,
the change in listener submersion, and fresh save restoration. On Windows it
also checks the Vulkan output against an independent calculation of the
water path and Fresnel reflection. Use `--gpu` and `--runtime-root` for the
rendered export check.

#### Carry water with a gameplay item

A compiled game that declares `IReservoirExchangeGame` can use the
`water_reservoir_exchange_v1` feature. It requires an active region with an
authored storage definition. Use named, unplaced reservoirs for portable
inventories. Keep them out of the passive port graph until the game has
explicitly defined a fixed connection. The game owns the association between
a reservoir name and the native item, plus reach, line of sight, holder and
the direction of transfer.

```csharp
var vessel = context.GetReservoirContents("vessel"u8);
double filledM3 = context.ExchangeReservoirWater("cistern"u8, "vessel"u8,
    vessel.CapacityM3);
```

Both methods accept ASCII names following the authored lowercase action-name
grammar. Reads return volume and capacity in cubic metres. The exchange
accepts distinct reservoirs in the same active region and a positive finite
request up to 1,000,000 m³. It moves the smallest of the requested volume,
source contents and destination capacity remaining. Zero means no transfer
was possible, including requests too small to change both volumes at the
stored precision. Excess remains in the source. Invalid names, unknown
reservoirs, self-transfer and invalid volumes reject before changing either
inventory. A game can distinguish an empty source and full destination using
the two measured inventories.

The ABI extends service epoch 7 with a 600-byte negotiated view. Reads and
exchanges are Tick-only and have native budgets of 16 and 8 attempts per Tick,
respectively. Each admitted exchange is visible to subsequent reservoir reads
in that callback. The hydraulic step then evaluates passive ports against the
updated volumes and separately reports actual passive discharge. The normal
native batch rollback covers both kinds of movement. The storage snapshot
records the last tick's pre-exchange contents in reservoir ID order and up
to eight accepted commands in execution order. Save validation replays
the capacity-limited exchange commands and accounts for the separate passive
port deltas. At tick one the pre-exchange contents must match the authored
start. A tick without an accepted exchange retains the existing snapshot shape. The region
balance records no external supply or drain for internal exchange. Placed
reservoirs update their authored
water surfaces. An unplaced inventory has no world-space water surface and
does not register submersion around the moving item.

[Water Carry](../examples/water-carry/README.md) verifies the native inventories,
item attachment, dry passage, refusal, capped pouring and mid-carry restore.

#### Spill over a reservoir crest

Give a storage port an `overflow` profile in place of `conductance_m2_s`.
The `from` endpoint must be a reservoir. Connect `to` to a different
reservoir or one of the terrain-water cells. Set `sill_height_m` to the crest
elevation in world space. It must be above the source floor, below the
source's full stage and at or above the receiving floor.

```json
{
  "id": "cistern.spill",
  "from": {"reservoir": "cistern"},
  "to": {"cell": [0, 0]},
  "sill_height_m": 0.7,
  "overflow": {"width_m": 1, "coefficient_sqrt_m_s": 1.7},
  "max_flow_m3_s": 10,
  "openness": 1
}
```

Use a width of 0.01–256 m and a coefficient of 0.01–10 √m/s. An open port
starts draining on the first tick that begins with the source surface above
the crest and above the receiving surface. Water above the crest at the
receiving end reduces discharge. Rising tailwater can stop the flow entirely.
Reverse flow is blocked. The free-flow relation is `Q = C × width × H^1.5`.
Poima models partial submergence by subtracting the same head term for the
tailwater, then applies the storage network's limits on capacity, available
water and stable transfer per tick. [USACE spillway reference](https://www.hec.usace.army.mil/confluence/hmsdocs/hmstrm/reservoir-modeling/reservoir-modeling-concepts-and-equations/spillways)

Optional `action` and `action_openness` control a gate on the weir. The
committed `storage.ports` report includes the same positive-direction
`discharge_m3_s` field as other ports. The source and receiving water levels
drive their existing visuals. Add a [falling sheet](#render-a-falling-water-sheet)
for the continuous spill and a [flow-driven particle emitter](PARTICLES.md#drive-spray-from-committed-water-flow)
for spray. Both use the same committed transfer. A [water-driven audio emitter](AUDIO_EVENTS.md#drive-an-emitter-with-water-flow)
uses that discharge to control the level of a spatial sound.
The combined ledger includes the transfer once and a save retains the
last completed discharge. Overflow uses `.pwater` v21 and requires
`features.water_overflow` in exported runtimes.

The [overflow fixture](../tests/water_overflow_capture.py) fills a cistern
through a linear port, closes the inlet and checks 120 ticks of weir discharge
and conserved volume across save restoration. With `--runtime-root` and
`--gpu` it also checks the pictured waterline in a relocated Windows game.

#### Render a falling water sheet

Add `sheet` to an overflow port and enable the region's `optics`. The
port's crest supplies the lip height and its overflow width supplies the
sheet width. Place the lip at the open edge of the spillway and put the
outlet inside the receiving cell or the receiving tank's placed footprint.

```json
{
  "sheet": {
    "lip_xz_m": [1.5, -5],
    "outlet_xz_m": [-0.5, -5],
    "outlet_floor_m": 0
  }
}
```

Author up to eight sheets. Both the horizontal reach and the nominal drop
from the crest to `outlet_floor_m` must be 0.05–256 m. The lower edge meets
the higher of that floor and the receiving water stage. For each committed
tick, Poima fits a parabolic fall between those endpoints. The visual
thickness follows the transfer divided by the overflow width and the
horizontal launch speed, capped at the current drop or 8 m. A closed port
or submerged lip hides the sheet. `runtime.water.inspect` reports the
derived geometry in the port's `active_sheet` field.

Single-sample Vulkan uses the shaped water volume for absorption and
Fresnel reflection. Small surface ripples travel down the sheet according
to its launch speed and committed tick. Solids in front of the sheet stop
the optical path. At higher sample counts the renderer projects a curved
top mesh. The hydraulic ledger transfers water directly between the two
stores. In-flight liquid, collision with the sheet and double-interface
refraction have separate requirements.

The sheet uses `.pwater` v22 and export requires `features.water_sheets`.
The [sheet fixture](../tests/water_sheet_capture.py) compares the stock
Vulkan image to a same-tick control with matching water levels and spray.
It checks the visible depth and reflection against an independent ray
calculation and verifies the sheet after restoring a save. Supply `--gpu`
and `--runtime-root` to qualify the relocated game on Windows.

##### Aerate a falling water sheet

Set `sheet.aeration` between 0 and 1 to add visible bubbles inside the fall.
The strength starts low at the lip and builds downstream. Bands of bubbles
travel along the curve at the committed launch speed and fade to their
average density when projected too small to resolve. The profile controls
optical scattering. Flow, the receiving surface, and the water ledger keep
their normal behavior.

Single-sample Vulkan integrates the bubble density along each clipped view
ray. The bubble layer receives ambient light and the shadowed directional
sun when the sky names one. It tints the water's transmitted light and
attenuates reflections seen through the bubbles. The mixer uses a midpoint
density within each intersected sheet interval. The effect covers opaque
surfaces and world sprites behind the sheet. The 4× MSAA mesh fallback
uses the existing sheet geometry.

An authored value, including explicit zero, uses `.pwater` v23 and requires
`features.water_sheet_aeration` for export. Zero uses clear-water shading.
`runtime.water.inspect` reports the authored strength on the port and the
active sheet. Water optics capture diagnostics report `aerated_sheets` and
`aerated_sheets_sun` when the pass renders a positive profile.
The [aeration fixture](../tests/water_sheet_aeration_capture.py) isolates
the effect from the opaque scene and the clear sheet and checks its output
against an independent optical calculation.

##### Leave foam in the receiving pool

Add `impact_foam` to a falling sheet when its outlet reaches a terrain cell
or placed reservoir. The profile controls surface coverage around the
landing point.

```json
{
  "radius_m": 0.72,
  "half_life_s": 0.5,
  "spread_s": 0.22,
  "volume_at_full_coverage_m3": 0.004
}
```

Radius is 0.05–64 m, half-life is 0.1–30 s, spread time is 0.05–10 s, and
the full-coverage volume is 0.00001–1,000,000 m³. Committed discharge adds
coverage at the point where the sheet reaches the pool. Existing coverage
decays each tick and moves from the dense center into a wider downstream
fringe. The radius sets the scale, and the receiving footprint clips the patch. A dry
receiver clears it, and a submerged lip or raised outlet stops new foam.
Closing the gate leaves the existing patch to decay. These are bounded
coverage fields with no effect on liquid volume.

Single-sample Vulkan puts the patch on the visible wet interface and lights
it with ambient light and the shadowed sun. At a distance, the bubble
pattern fades to its average brightness. The patch is attached to its
receiver and does not drift between cells. Multisample rendering uses the
current surface meshes.

The feature uses `.pwater` v24, water snapshot version 7 and
`features.water_impact_foam` for export. `runtime.water.inspect` reports
`impact_foam.core` and `impact_foam.fringe` on the port, and the Vulkan
report includes the active `impact_foam_patches` count. The
[native fixture](../tests/water_impact_foam_capture.py) checks a closed-gate
save, a reopened gate and the disappearance of aged foam.

### Vary the swell across a coast

Set `swell_variation` alongside `surface_swell` in the plan and cook request.
This profile varies the crest positions and amplitude across the world:

```json
{
  "scale_m": 172,
  "strength": 0.75,
  "seed": 1597463007
}
```

The patch scale must be at least eight grid cells and lie in 0.1–65,536 m.
Strength is greater than zero and at most one. Seed is an integer from zero
through 4,294,967,295 and selects a reproducible field relative to the grid
origin. The cooker includes the variation in its conservative four-cells-per-
wavelength check and 0.4 combined slope bound. Longer swell wavelengths
leave more room for crest variation at coarse grid resolutions.

The fitted surface samples the field at its centres and corners. The
offshore shader evaluates the same field and filters the wave slope using
the resulting local wavelength. Spatial patches stay at fixed positions as
the committed wave phase advances. Save continuation restores that phase.
The offshore medium still uses the fixed plane for depth and crossings.

A selected profile cooks `.pwater` version 13. Inspect it in
`runtime.water.inspect` and `render_diagnostics.water_optics.swell_variation`.
Project dependencies report `needs_water_swell_variation`. Export with a
runtime that advertises `features.water_swell_variation`. The
[offshore fixture](../tests/water_offshore_capture.py) exercises the field
with `--swell-variation`, including a view across offshore patch boundaries.

## Continue the water offshore

Set `offshore` inside the terrain-fitted `optics` profile when the water
should continue beyond one side of the simulation grid. Choose the side that
faces open water and a stage at the same world height as the adjacent coast.

```json
{
  "edge": "min_z",
  "surface_height_m": 0,
  "depth_m": 80
}
```

`edge` accepts `min_z`, `max_x`, `max_z` or `min_x`. The offshore band
extends outward along that axis and across the other axis. It has a fixed
surface height and depth. The world height ranges from −1,000,000 to
1,000,000 m and the depth from 0.1 to 10,000 m. Keep terrain and opaque
geometry in front of the band wherever those surfaces should occlude the sea.

The fitted surface meets the offshore stage at its outer corners. Authored
swell continues to move the inner corners and centers. The simulation grid
keeps its original closed exterior faces and volume. Exchanges, rain, gates
and saves continue to account for the simulated cells. Offshore uses the same
extinction, scattering, refraction and authored wave normals as local water.
Foam fades toward the boundary. Geometric swell and focused caustics remain
within the local fit. Single-sample Vulkan color draws the offshore water,
including the FSR path. Multisample fallback draws the local surface mesh.

`runtime.water.inspect` reports offshore columns with `offshore:true`,
`cell:null` and a vertical surface normal. Listener audio uses depth through
the same boundary. A submitted color capture reports
`render_diagnostics.water_optics.offshore`.

With `surface_swell` authored, the reflection and refraction shaders use
the same analytic wave slope across the fitted water and the offshore plane.
Each band fades as its phase spans more of a projected screen pixel. Color
capture reports the number of active bands in
`render_diagnostics.water_optics.offshore_swell_layers`. The fitted triangles
and offshore plane still determine water depth, medium crossings and the
normal returned by point queries.

When the camera sees the water surface from air, height fog and aerial
perspective use the distance to the first water entry. This applies across
the join, including views with a visible seabed or a sky background.
[Multi-scale wave filtering research](https://onlinelibrary.wiley.com/doi/10.1111/cgf.70495)

The profile cooks `.pwater` version 12 and adds `needs_water_offshore` to
project dependencies. Use a runtime that advertises `features.water_offshore`
to export it. Run [the offshore fixture](../tests/water_offshore_capture.py)
with `--help` for scenario, capture and relocated-export options.

## Author the waterline sound transition

Discover `water_listener_audio` on an audio and simulation build. Add a
`listener_audio` object to the parameters for `world.water.plan` and
`world.water.cook`, then bind the reviewed hash as usual. For example:

```json
{"listener_audio":{"cutoff_hz":900,"gain":0.6,"full_depth_m":0.5}}
```

The digital low-pass cutoff accepts 80 to 8,000 Hz. Gain accepts 0 to 1.
Full blend depth accepts 0.01 to 10 metres. The three fields are required
together. A selected profile is stored in version 5 of the cooked region,
alongside any existing catchment and wave settings. Projects report
`needs_water_listener_audio` and export checks the corresponding runtime feature.
Regions without a profile retain their existing artifact format and audio mix.

The listener samples the committed column at its world position. The target
blend is zero at the surface and reaches one at the authored depth below it.
As the target changes, the 48 kHz stereo world mix crossfades between its
spatial output and the attenuated low-pass signal. A full-scale change takes
about 50 ms. Authored captures use the initial water levels. Frozen live
captures apply the selected tick's target from the first sample.

Compare `listener_water.target_blend` and `listener_water.submersion_m` in
`runtime.audio.inspect` against a point query at the same tick.
`runtime.audio.replay` records initial and final observations with the native
stereo mix. This is a listener-side effect. Sources still use the existing
direct paths and optional early reflections. Underwater-specific propagation,
cross-surface sound transmission and underwater optics need separate systems.
[Native audio controls](AUDIO.md)

### Compare a continuous waterline replay

Start the spatial cues in air and let them play through entry, a submerged
hold, and return to air. Keep one voice per layer. Use clips longer than the
route or prepare them for looping. If the scene uses
[rain gain](AUDIO_EVENTS.md#mix-continuous-ambience-with-rain), supply its
wetness doses along the same replay. The listener filter acts on the final
world mix, including any rain layer.

Cook a second region from the same terrain, grid, and water inputs with
`listener_audio` omitted. Replay the same motion, cue timing and weather
against both regions. Inspect the committed water column along the route.
Check that the listener reaches the intended depth above the bed and that
the output settles back to the dry reference after resurfacing. Apply the
same monitoring gain to both audition files and keep the original native
WAVs for comparison.

Save during the submerged hold while the cues are active. A fresh owner
should recover the listener's depth and the voice cursors. Compare its
continuation to a new replay attached at the same saved tick in the
original owner. Both attachments start fresh audio filter history.

### Observe the water column at a world position

Pass optional `points` to `runtime.water.inspect` alongside the session and
exact tick. Up to 64 finite world-space `[x,y,z]` positions are reported in
request order. Each row contains the original `point_world`, a `column` with
its cell index, bed height, surface height and depth, and `submersion_m`.
A point outside the region has a null column and zero submersion. A point
inside the footprint has zero submersion when the column is dry, when it is
on or above the surface, or when it is below that cell's terrain bed. At an
interior cell edge the higher-index cell owns the point. The normal-only
wave profiles leave these sampled heights unchanged. Selected surface swell
moves the point column's surface.

## Author transparent water

Add an optional `optics` profile to `world.water.plan` and
`world.water.cook`. Keep the terrain revision and plan hash guards. The two
RGB arrays are required together. Extinction is measured per metre in
`[0,8]`. In-scattered radiance is scene-linear and bounded to `[0,16]`.

```json
{"optics":{"extinction_per_m":[1.15,0.38,0.16],"scattered_radiance":[0.025,0.15,0.25]}}
```

The water becomes more opaque over longer sightlines. Higher red
extinction can produce the blue-green cast of clear water. Increase all
three channels for shorter visibility. The scattering color is the
radiance the view approaches as the path through water gets longer.
Choose it alongside the scene lighting and exposure.

Single-sample Vulkan color replaces the opaque water surface with the
world media compositor. It intersects the view ray with the committed
water columns and stops at opaque scene depth. It integrates RGB
transmittance and constant in-scattering over the intersected lengths.
The first visible top surface reflects according to its angle and a
water index of refraction of 1.333. Above water it reflects the
environment IBL cube, or ambient radiance when IBL is disabled. Existing
ripples and wave layers affect the reflected angle. From below, the
reflection uses the water scattering radiance and the Fresnel term permits
total internal reflection. By default, transmission follows the original
sightline. Water-aware transparent particle ordering remains open.

### Separate air and water along the view ray

For one continuous wet span, the shared compositor applies height fog and
aerial perspective along the dry portions of the sightline. The part beyond
the water applies to transmitted radiance. The dry part closest to the eye
applies after transmission, reflection and foam are combined. A fully
submerged sightline retains water extinction and in-scattering without
integrating air fog through the same span. For an accepted exiting refraction,
height fog follows its bent outgoing ray. Aerial perspective estimates that
dry leg from the cumulative lookup at the selected depth pixel. Disconnected
wet spans still use the earlier compositor. When a contiguous eye-side water
segment reaches a local surface in total internal reflection, farther air
and water on the primary ray cannot add air fog over the reflected radiance.
This behavior needs no project or water profile fields.
[Terminal-reflection qualification](evidence/m2-water-terminal-reflection-air.json) [Windows acceptance checks](evidence/m2-connected-water-air-transport.md)
[Grid traversal](https://par.cse.nsysu.edu.tw/resource/paper/2024/241022/A%20Fast%20Voxel%20Traversal%20Algorithm.pdf)
[Water optics reference](https://developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/chapter-2-rendering-water-caustics)

Use one sample with forward or deferred rendering. FSR can consume the
composed color. MSAA and diagnostic views retain the opaque water mesh.
Observe `render_diagnostics.water_optics` for the active path, sampled
column count, camera submersion and shared media timing. Compare the
submersion to a `runtime.water.inspect` point query at the same tick.
Use preserved raw scene HDR and depth to distinguish water changes from
a change to the underlying opaque geometry. Authored optics select
version 6 of the cooked region. Project inspection, export and relocated
game validation require `features.water_optics`.

### Soften water reflections

Set `optics.reflection_roughness` to a perceptual roughness from 0 to 1.
With [environment IBL](ENVIRONMENT_IBL.md) enabled, the sky reflection
uses that roughness as its minimum. Ripples and offshore swell add
roughness as their slopes become too fine for the projected pixel footprint.
Each wave band contributes its unresolved mean-square slope. Poima adds
that contribution to the fourth power of the authored roughness and takes
the fourth root to select the existing GGX sky level and split-sum response.
The result is an isotropic approximation to the combined wave slopes.

Zero keeps the sharpest lobe where all wave detail is resolved. Omit the
field to retain the earlier reflection model. The rough reflection uses
the existing sky cube and applies to air-side interfaces and the optical
particle pass. A constant ambient reflection still works with IBL disabled.
An underwater view keeps its dielectric interface and total internal
reflection. Medium crossings and displaced surface depths follow the
committed water geometry.

This setting cooks `.pwater` version 14. Check
`render_diagnostics.water_optics.rough_reflection` for the authored value
and active state. Project dependencies report `needs_water_rough_reflection`
and export checks the corresponding runtime feature. The
[offshore fixture](../tests/water_offshore_capture.py) accepts
`--rough-reflection` with optional `--swell-variation`.
[Multi-scale ocean lighting](https://www-evasion.imag.fr/Publications/2010/BNH10/),
[Projected-space specular filtering](https://www.jcgt.org/published/0010/02/02/)

### Reflect the changing clear sky

Enable `LightingEnvironment.atmosphere.water_reflection` to use the current
clear atmosphere for reflection at air-side optical water interfaces.
This requires enabled environment IBL and an active, non-orbital atmosphere.
The renderer samples the atmosphere view table at the reflected world ray
and includes the sky gradient. Committed sky gain scales the radiance once.
The IBL specular intensity still controls the strength of the reflection.
The water's Fresnel response and roughness still determine how much of that
radiance the surface reflects and across which directions it samples.

The filter uses up to 17 samples from the camera-altitude sky table.
The clear atmosphere includes the scattering around the sun and excludes
the drawn solar disk and halo. View clouds, geometry, and light behind
the interface have their existing paths. Water scattering, foam lighting
and submerged reflection continue to use their own inputs.

Use one sample per pixel and an active optical water profile. Inspect
`render_diagnostics.water_optics.atmosphere_reflection` for the active
state or fallback reason. Omit the setting or set it to false to
use the cached environment reflection. The world dependency report,
project inspection and cooked game inspection expose
`needs_water_atmosphere_reflection` for the opt-in. Export requires
`features.water_atmosphere_reflection`.

The capture fixture checks mirrored camera rays in clear atmosphere and
calm offshore water, opposite sun azimuths at the same gain, and bulk
water in isolation. It accepts `--retained` for a legacy comparison.
[Fixture](../tests/water_atmosphere_reflection_capture.py) ·
[Qualification record](evidence/m2-water-atmosphere-reflection-495.json) ·
[Atmosphere view table](https://doi.org/10.1111/cgf.14050) ·
[Dynamic sky capture reference](https://dev.epicgames.com/documentation/unreal-engine/sky-lights-in-unreal-engine)

### Let scattered water light follow the sky

Set `optics.solar_scattering` to a strength from 0 to 1 when water should
dim as the scene's [solar lighting](WEATHER_CYCLE.md#drive-the-sun-and-sky)
changes. Set it to 1 to follow the full brightness change. Intermediate
values blend between the authored radiance and the sky-scaled radiance.
For example, a strength of 0.75 and a committed sky gain of 0.2 scale each
`scattered_radiance` channel by 0.4. Until gameplay commits a sky sample,
the renderer uses a gain of 1.

The compositor supplies the same effective scene-linear radiance to
fitted and offshore water, views from below the surface and water-aware
sprites. The strength acts on the medium's scattered-light term. Extinction,
Fresnel reflection, surface geometry, caustics and foam use their own controls.
This is an artist-controlled approximation to changing incident light.

An omitted or zero strength cooks the existing artifact bytes. A positive
strength cooks `.pwater` version 15. Project and bundle inspection report
`needs_water_solar_scattering`, and export requires a runtime with
`features.water_solar_scattering`. The existing water-optics fallback
conditions apply. Check `render_diagnostics.water_optics.active` to confirm
optical composition and its `solar_scattering` object for the authored
strength, committed sky gain and selected radiance scale.

Run the [solar scattering fixture](../tests/water_solar_scattering_capture.py)
with a simulation build to check authoring, legacy cooking and save
continuation. With Windows Vulkan, a compiled solar fixture and
`--gpu GPU_INDEX`, it checks HDR above and below water. Supply
`--runtime-root` to exercise the relocated build and older-runtime rejection.
Use `--solar-native-descriptor` on the
[optical sprite fixture](../tests/water_sprite_capture.py) to check blending
through the dusk medium.


### Reflect visible underwater geometry at a total-internal-reflection exit

Set `optics.screen_space_underwater_tir` to `true` to sample visible opaque
scene radiance along the reflected direction from below the committed
local water surface. The crossing must be total internal reflection.
The eye-side and reflected legs must stay within the water, and the
selected receiver must be submerged. Extinction and scattering apply
over both legs. This option is independent of refraction.

Use single-sample forward or deferred world-media composition. The
search uses at most 24 projected depth probes and five refinements
within 12 m, followed by a bounded local water-column trace. It uses the
opaque color and depth already available from the camera. At the first signed
depth crossing, the reflection trace refines the bracket before comparing
the two depths. Each midpoint must stay consistent with the local
perspective depth to keep smooth slopes eligible and reject changes to a
different surface. An uncertain crossing, disocclusion, offscreen direction,
wrong medium, or unsupported interface retains the in-water reflection
fallback. [Refined crossing qualification](evidence/m2-water-tir-refined-crossing.json) The supported interface is the local water top. Offshore,
reservoir and falling-sheet interfaces keep their current behavior.
There is no recursive or geometry-complete reflection. The sprite
optics path keeps its existing behavior.

A positive selection cooks the provisional `.pwater` version 29 and
requires `features.water_screen_space_underwater_tir` for export.
False and omission cook identical bytes. Inspect the authored value
with `runtime.water.inspect` and the selected compositor setting in
`render_diagnostics.water_optics.screen_space_underwater_tir`. The
diagnostic indicates profile selection for the rendered view.

Use [the two-pose receiver fixture](../tests/water_underwater_tir_capture.py)
to reproduce the native checks. Run a stock .512 executable first
with `--legacy-only`, then pass its `evidence.json` with `--stock` to
the candidate run. Match adapter index, `--lighting-path deferred`,
`--frames 32` and `--profile-passes` in both runs. Repeat with
`--aerial` for the atmospheric compositor. The fixture uses
640×360, one sample, no reconstruction and a fixed set of 60 HDR
probes. Each timed pose uses the renderer warmed by its first pose.
For export checks, supply the candidate distribution with
`--runtime-root` and the stock .512 distribution with
`--previous-runtime`.

On the Windows RTX 4070 Laptop GPU check, both water compositors
matched stock images and selected scene probes with the option omitted
or disabled. All 36 expected colored receiver probes matched the
two-leg attenuation oracle within 0.00101 absolute HDR channel error.
All 12 occluded and 12 offscreen probes retained exact fallback.
Previous-runtime exports preserved the identical omitted/disabled
water package. Enabled export succeeded with the feature advertised
and rejected a missing capability or a descriptor that lacked water
optics or the renderer.

The median world-media compute pass measured 76.8 µs for stock and
disabled ordinary water and 140.3 µs when enabled. With aerial
perspective active, the corresponding medians were 77.8 µs and
141.3 µs. The enabled ordinary and aerial windows had 95th
percentiles of 280.7 µs and 143.7 µs respectively. These are
single 32-frame warmed timestamp windows on the small fixture.
Both active water SPIR-V modules grew by about 204 kB in this build.

### Refract the view across the surface

Add `"refraction": true` inside the `optics` profile. This cooks version 7 of
the region and requires `features.water_refraction` for export. Omission and
`false` cook the same version 6 bytes.

From above or below, the renderer bends the transmitted ray at the first
visible surface using Snell's law and the current ripple normal. It traces
up to 12 metres from that interface against camera-visible opaque depth.
A depth hit must have a consistent bracket, lie on the transmitted side of
the surface, and stay in the corresponding medium along the bent path.
RGB absorption follows the new length through water. Foreground
occluders, depth breaks, missing depth and off-screen rays use the
original sightline. A short fade at the image edge smooths that fallback.
Total internal reflection uses the existing reflected color.
[Screen-space depth tracing](https://jcgt.org/published/0003/04/04/paper.pdf)

`render_diagnostics.water_optics.refraction` is present on submitted
views with the effect active. Compare two captures at the same tick,
one with the option enabled and one without. Use raw HDR and depth to
confirm that a foreground object stays in front of the water, then
compare resolved HDR to judge the visible displacement.

### Focus sunlight underwater

Set `"caustics_strength": 0.9` inside `optics`. The range is `[0,1]`.
Omission and zero produce the same artifact. A positive strength cooks
version 8 and requires `features.water_caustics` for export. The same
profile can also enable refraction.

Set `LightingEnvironment.sky.sun` to the directional light that
illuminates the water. The light needs positive intensity and a direction
above the horizon cutoff. Author ripples or wave layers with positive
slope. Their phase advances on the committed water clock and restores
with it. The renderer reports the active path or an inactive reason in
`render_diagnostics.water_optics.caustics`.

The lighting pass bends incoming sunlight at the surface and estimates
how much the neighboring rays converge at each submerged opaque
receiver. The signed change in the sun's contribution is bounded and
experiences RGB attenuation along the light's water path. Ordinary surface
shadows remain in effect. A shadow at the calculated water entry also
suppresses the pattern. Cloud shadows attenuate the linked sun when
enabled.

The approximation searches around one solution seeded by a flat water
surface. It fades in near the surface, fades beyond 3 metres of depth,
and stops at 8 metres. Near-horizon light, unstable solutions and a
large height change between the receiver and entry column fade or fall
back. Strong wave folds can send several light paths to one receiver.
This stage captures the local contribution and uses the authored
strength to control it. It runs in the forward and deferred lighting
paths when single-sample water optics are active, including with FSR.
The refracted image can see the lit geometry. [Underwater shafts](#let-sunlight-shaft-through-water)
add a separate scattering contribution along the view ray. Multiple light
paths through the waves remain open.
[Water caustics reference](https://developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/chapter-2-rendering-water-caustics)

For a diagnostic, capture `raw_hdr` at the same receiver with strength
zero and positive. Compare two committed phases. Test a dry receiver, a
zero-slope control and a shadow at the water entry point. Inspect
`resolved_hdr` or the BMP to review the effect through depth color and
refraction.

### Let sunlight shaft through water

Set `"sun_shafts": 0.4` inside `optics` and link the directional sun in
`LightingEnvironment.sky.sun`. Enable its shadows to see a jetty, cliff,
or other shadow caster interrupt the beams. The range is `[0,1]`.
Omission and zero produce the same cooked bytes. A positive value cooks
water format version 25 and requires `features.water_sun_shafts` for export.

The renderer integrates directional scattering along the submerged part of
the view. It bends the sun's direction at a level interface, finds entry
heights on the committed water and uses the directional shadow map at
those points. RGB extinction applies to both the incoming sunlight and the
view path. Fitted terrain and offshore water share the calculation.
Reflection and refraction use the scattering along their visible view
segments. The world-media and particle sprite passes use the same optical
calculation. [Real-Time Underwater Spectral Rendering](https://onlinelibrary.wiley.com/doi/full/10.1111/cgf.15009)

The approximation takes 12 samples over at most 12 metres per view segment.
It uses a fixed forward-scattering phase function and samples for surface-entry
visibility. Fine focusing by waves belongs to the caustics lighting pass.
Shadowing by submerged objects, diffuse multiple scattering and shafts in
placed reservoirs and spill sheets need separate treatment.

Inspect `render_diagnostics.water_optics.sun_shafts` for the authored
strength and active reason. Single-sample forward and deferred composition
support it. For verification, compare same-tick `resolved_hdr` probes on
both sides of an overhead shadow. Check that dry probes and opaque
`raw_hdr` and depth match the control.

### Audit the shoreline fit before rendering

Use `tools/water_shoreline_fit_audit.py` to compare a local terrain-fitted
water region with the same cooked terrain colliders at selected world XZ
positions. The tool opens a native headless session, advances to the requested
committed tick, samples the fitted water column and casts a downward ray.
It compares sample heights only when the first hit belongs to a terrain tile
bound by the water package. Local land, props and offshore half-planes can
make a query inconclusive. Choose a ray start above the targeted terrain and
a ray length that reaches below the bed.

```bash
python tools/water_shoreline_fit_audit.py /path/to/poima \
  --world /path/to/world.json --points points.json \
  --ray-top-m 150 --ray-length-m 400 --tick 0 --output shoreline-audit.json
```

`points.json` contains an array of 1–64 finite `[x, z]` coordinates in metres.
Use `--windows-interop` to launch a Windows binary from WSL. Add
`--trace-directory` to retain the native request and response stream.

The report records the signed fitted-minus-cooked bed offset and compares
the two depths from the same committed water surface. With active shore foam,
it counts depth-band comparisons for local columns with positive committed
depth. Dry columns still contribute their bed offset and report
`unavailable_dry_column` for foam. These checks isolate the fit under the
sampled surface. Rendered foam also depends on interface,
coverage, animation, visibility and light. Inspect the opaque terrain
height before interpreting a submerged point under dry land as visible water.

On hosts that advertise `runtime.water.inspect.visual_foam`, add
`--visual-foam-segments segments.json` or use it in place of `--points`.
The file contains an array of objects with a unique `label`, a world-space
`from_world` point and a `to_world` point. Each segment is 0.001–10,000 m.
The tool shares the runtime tick across queries. It reports the first
collider hit along each segment, including segments with no water entry. It
compares both foam beds to the cooked terrain at a local water entry only
when there is no collider at or before that entry. Collision proxies can
differ from rendered geometry. Pixel visibility requires separate rendered
depth evidence. A retained host without the optional method
field still supports the point audit. Explicit segment requests on such
hosts exit before starting simulation.

A 256-metre water cell fitted against 64-metre terrain triangles can place a
shallow band over a deeper bed. For a focused coastal shot, choose a smaller,
terrain-aligned finite grid around the visible shoreline and use the existing
offshore profile for continuation where appropriate. Recheck a separate
shore segment and both sides of the new join. Changing a finite region changes
its simulation bounds and can affect shoreline and foam elsewhere in the
world. Qualify those bounds separately before replacing a wider region.

### Add shoreline foam

Set `shore_foam` inside `optics` when planning and cooking a water region.

```json
{"shore_foam":{"depth_m":0.65,"opacity":0.92}}
```

Choose a vertical depth limit between 0.02 and 3 metres and opacity from
0 to 1. Both fields are required. Zero opacity keeps the profile with no
visual effect. Omitting the profile retains the original artifact rules.
A selected profile cooks `.pwater` version 9. Dependency and standalone
inspection report `needs_water_shore_foam`. Export requires an installed
runtime with `features.water_shore_foam`.

The renderer samples the committed water interface and interpolates the
terrain bed between the grid's cell centres. Foam fades as this depth
approaches the limit. An original world-space pattern moves in bands
along the shallow bed. It uses a four-second cycle from the committed tick,
and small features fade where the camera cannot resolve them. Geometry in
front of the surface occludes foam. Ambient light and the linked directional
sun illuminate it, including ordinary geometry shadows. The profile controls
a surface effect on local water in single-sample forward and deferred color
views, including with FSR. Spray, wakes, breaking surf and cloud shadows
on foam remain open.

From 0.0.483, a ray exiting the local terrain-backed surface from below
uses the same depth threshold, opacity and animated coverage as a ray
entering from above. At covered points, lit foam replaces that share of
the clear-interface color. The foam radiance passes through the water
between the surface and the camera, including extinction, scattering and
light shafts along that part of the path. An opaque hit before the exit
occludes the foam. Offshore interfaces, reservoir surfaces and falling
sheets are outside this shoreline profile. Existing cooked shore foam
profiles use the same depth and opacity fields.

Inspect authored values in `runtime.water.inspect` and the selected
rendering path in `render_diagnostics.water_optics.shore_foam`. Compare
`resolved_hdr` or the presented image at a shallow receiver, a deep point
and a point outside the water. Capture two committed phases and restore
the later phase from a save. The independent [Vulkan fixture](../tests/water_shore_foam_capture.py)
checks those paths and shading under an isolated shadow.

The [underside fixture](../tests/water_shore_foam_underside_capture.py)
compares co-located surface points from above and below, then checks
submerged occlusion, increased extinction and saved-phase replay after
relocation. Run the control against 0.0.480 with `--stock`. Supply that
adapter's passing evidence and the installed runtime root for 0.0.483.

```sh
python tests/water_shore_foam_underside_capture.py "$BASELINE" --output "$CONTROL_OUTPUT" --gpu 0 --lighting-path forward --stock
python tests/water_shore_foam_underside_capture.py "$CANDIDATE" --output "$CANDIDATE_OUTPUT" --gpu 0 --lighting-path forward --baseline "$BASELINE_REPORT" --runtime-root "$CANDIDATE_RUNTIME"
```

Use the Khronos validation layer. From WSL, add `--windows-interop`.
Compare empty and sprite views at the same committed tick so the animated
foam phase stays fixed. The [sprite profile fixture](../tests/water_sprite_foam_profile_capture.py)
checks omitted, zero-opacity, and enabled foam at that tick.
[Underside qualification](evidence/m2-shore-foam-underside-483.json)

#### Refine the shoreline foam bed locally

Add one optional `foam_bathymetry` rectangle to `world.water.plan`
and `world.water.cook` when a fitted water region's coarse bed puts
foam on terrain that drops away sharply. Keep the original grid,
terrain bindings, stage and optics, including `optics.follow_terrain`
and `optics.shore_foam`. The patch samples the reviewed terrain's
committed triangle heights and changes procedural shoreline foam
depth after an existing local water entry.

```json
{
  "foam_bathymetry": {
    "origin_x_m": -120,
    "origin_z_m": 180,
    "spacing_m": 1,
    "fade_m": 8,
    "samples_x": 129,
    "samples_z": 129
  }
}
```

Use world metres for the minimum X and Z corner. The extent on each
axis is its sample count minus one, multiplied by spacing. Specify
3 to 129 samples on each axis, spacing of at least 0.25 m and finer
than the water cells, and an extent no larger than 512 m on either
axis. Keep the entire rectangle inside the reviewed water grid.
The smooth transition to the coarse bed starts at the edge and
reaches full weight at `fade_m` metres. Use at least one lattice
spacing and at most half the shorter extent. Height samples use
integer millimetres in the cooked package and share the existing
256 KiB water asset limit.

Review the same plan SHA-256 during cook and install the resulting
`.pwater` v30 asset with `water.set`. An omitted patch retains legacy
artifact and rendering paths. The patch leaves flood accounting,
fitted surface entry, offshore coverage, refraction and transported
foam unchanged. Where the coarse surface provides no first entry,
the patch provides no foam. At a confirmed entry with positive
patch weight, a blended bed at or above the water surface also
suppresses shoreline foam. Water saves are still pinned to the
authored asset identity.

`project.inspect` reports `needs_water_foam_bathymetry` for a patched
region. Export requires a compatible Vulkan runtime advertising
`features.water_foam_bathymetry`. The renderer uploads one immutable
region-local bed buffer, with a maximum payload of 66,596 bytes.
Scene changes without an active patch release the cache. A replacement
patch or new device prepares a new upload.

For an agent-readable check, use `runtime.water.inspect` with the
current session and tick, bounded `segments`, and `visual_foam: true`.
The reply adds a parallel row for each segment. Fitted local entries
include coarse and blended bed heights, foam depth and bathymetry
weight. A missing entry, the offshore plane, and reservoirs have
explicit reasons. `depth_eligible` means the fitted CPU reference is
inside the profile's depth range and the authored opacity is positive.
`emerged_bed` identifies a weighted bed at or above the entry while the
coarse water intersection remains present.
Pixel visibility and final foam coverage also depend on scene depth,
view angle, pattern and lighting. Use a retained camera replay to
judge the appearance. See the [Windows export and coastal Vulkan qualification](evidence/water-foam-bathymetry-639.md).

Run the synthetic clean-export regression against a matching native
tool and a feature-capable installed Windows runtime.

```sh
python3 tests/world_water_contract.py ./path/to/poima.exe \
  --runtime-root ./path/to/installed-runtime --foam-bathymetry \
  --work-output ./foam-bed-export
```

Add `--windows-interop` from WSL. Give `--work-output` a new directory
under an existing parent. It keeps the bundle, raw wire and
`evidence.json` even on failure. Omit it for temporary scratch and an
optional standalone `--evidence` report. The test exercises guarded plan and
cook, rejects runtime manifests with the feature missing or disabled,
checks the exported asset hash and opens the relocated game with the
source recipe and original project path unavailable. It compares the
authored and exported CPU foam references, including a full-weight
sample, a faded sample and a missing entry. GPU capture is separate.

### Carry foam with shallow flow

Add a top-level `foam_transport` profile to the region plan and set
`optics.follow_terrain` to true. Keep the other required optics and terrain
fields. Review the result of `world.water.plan`, pass its SHA-256 to
`world.water.cook`, then bind the cooked asset with `water.set`.

```json
{"foam_transport":{"max_depth_m":0.75,"min_froude":0.25,"half_life_s":2,"source_strength":0.8}}
```

| Required field | Range | Behavior |
| --- | --- | --- |
| `max_depth_m` | 0.02–3 m | Deepest receiving cell that can generate foam. Existing foam can move into deeper cells. |
| `min_froude` | 0.05–4 | Minimum estimated ratio of flow speed to shallow-water wave speed. Generation ramps from zero at this threshold to full strength at twice the threshold. |
| `half_life_s` | 0.1–60 s | Time for half the remaining amount to decay. |
| `source_strength` | 0–1 | Maximum fraction of an eligible face transfer converted into the foam tracer. Zero cooks the same asset as omission. |

Each committed 60 Hz step moves foam at the donor cell's pre-transfer
concentration using the accepted hydraulic face transfer. New foam comes
from flow to a higher bed where the receiving cell stays wet and shallow.
The flow-speed estimate uses the transferred depth, cell width, step
duration and donor depth. For accepted transfer depth `d`, donor depth
`h` and cell width `w`, the Froude estimate is
`abs(d) * w / (step_seconds * h * sqrt(9.80665 * h))`. Generation fills
at most the receiving depth still free of tracer. The step then multiplies
the remaining amount by
`2^(-step_seconds / half_life_s)`. Drains and withdrawals to storage
remove a proportional share, including actual reservoir withdrawals that
coincide with incoming water at the same cell. Rain and supplied water
dilute the tracer.
The concentration stays between zero and one, and depths below
one micrometre clear the tracer. Water volume and face flow continue
to follow the hydraulic solver independently.

A positive profile cooks `.pwater` version 26. The nested water snapshot
uses version 8 and pins the plan hash and committed tick. It stores the
row-major foam amount field and the last step's ledger. Amount is water
depth times tracer concentration. Multiplying by cell area gives the
ledger's equivalent cubic metres. The ledger closes as prior plus
generated, minus drained, decayed and discarded, to give the remaining
amount. Export requires an installed runtime with
`features.water_foam_transport`. Dependency, project and exported game
inspection report `needs_water_foam_transport`.

Terrain-fit color views sample the committed coverage on both sides
of the visible local water surface. The renderer encodes concentration
as a 16-bit normalized value per cell and interpolates between connected
wet cell centers. A sealed face or a sill above either cell's water level
blocks interpolation across that face. A diagonal sample requires both
two-edge routes to be connected.
If the region also uses [authored shoreline foam](#add-shoreline-foam),
transported coverage fills the uncovered share. The combined coverage is
`shore + (1 - shore) * transported`. Both use the same foam lighting and
extinction through the water toward the camera. Reservoir,
offshore and falling-sheet interfaces use their separate optical paths.
The transport is a bounded tracer for surface coverage. Breaking-wave
physics and physical foam volume are outside this model.

Read `runtime.water.inspect` at the committed tick for the authored
`foam_transport` profile, its `last_report` ledger and each requested cell's
`amount_m` and `coverage`. Check `render_diagnostics.water_optics.foam_transport`
for activation, covered column count and sun lighting. Match the committed
tick when comparing the render to the tracer.
The [authoring fixture](../tests/water_foam_transport_authoring.py) checks
schema bounds, cooked compatibility and the export feature gate. The
[rollback fixture](../tests/water_foam_transport_rollback.py) checks that a
rejected tick batch preserves the prior tracer and ledger. The
[Vulkan fixture](../tests/water_foam_transport_capture.py) compares motion,
barrier coverage, and the rendered continuation after restoring the save.
Run the 0.0.483 control with `--stock`, then run the 0.0.484 candidate
with `--baseline` pointing to the control's evidence and `--runtime-root`
pointing to the installed candidate runtime. Use the same adapter and
lighting path in both runs. The fixture moves the bundle, hides the
authoring source and compares its restored tick with the authoring run.
[Foam transport qualification](evidence/m2-water-foam-transport-484.json)

### Style transported foam

Set `foam_surface` inside `optics` on a terrain-fitted region that has
positive [foam transport](#carry-foam-with-shallow-flow).

```json
{"foam_surface":{"scale_m":0.26,"density_scale":0.48}}
```

Choose a world-space pattern scale from 0.04 to 4 m and a density multiplier
greater than zero and at most one. The surface uses broad patches with finer
gaps. Committed face flow biases the pattern's texture, and concentration
continues to control where the foam travels. Very shallow surface coverage
fades into the bed. Distant and grazing views blend toward the local
scaled density as pixels cover a larger area. The patterned coverage uses
the existing foam lighting, shadows, and attenuation from the surface to
the camera. It leaves the tracer field, accepted transfers, and saved
ledger intact.

This profile cooks `.pwater` version 27. A region that also selects
[continuous fitted surfaces](#connect-fitted-water-surfaces) cooks version
28 and retains both profiles. Omitting the style retains the original
transport coverage and artifact rules. Dependency and export inspection
report `needs_water_foam_surface`, and export requires a runtime with
`features.water_foam_surface`. The renderer reports the profile under
`render_diagnostics.water_optics.foam_surface`. A selected profile with no
visible transported coverage can report inactive.

Compare the same committed camera and tick with and without the style.
The authoring fixture checks the current and retained artifact formats.
The fitted-surface capture with `--water-style` checks that zero transported
coverage leaves image bytes and committed water readings unchanged.
[Authoring fixture](../tests/water_continuous_surface_authoring.py)
[Fitted-surface capture](../tests/water_continuous_surface_capture.py)

### Fit the shoreline to the terrain

Set `"follow_terrain":true` inside `optics` to cook `.pwater` version 10.
The cooker samples the reviewed heightfield at the grid corners as well as
the cell centres. Four triangles connect each centre to its edges. Water
ends where the committed level meets the fitted bed. Choose a cell size
that resolves the important changes in slope. The optical bed approximates
terrain detail between those samples. From 0.0.484, the optical trace finds
the interface point before clipping the in-water segment to individual
triangles. The point selects one triangle at a diagonal boundary even
when the interval clips round differently.

At a wet cell the surface stays at its committed level. On a dry cell an
adjacent wet cell can extend the surface only into the triangle facing their
shared edge. The bed at the dry centre must be at or above the water level,
part of the edge must be below that level, and the face must be open with
its sill below the surface. Depressions fill through the existing solver.
The shoreline follows changes in the water level and gates.

Fitted geometry drives scene attenuation, refraction, caustics, foam and the
opaque fallback surface. `runtime.water.inspect` uses it for `points`,
and listener audio uses the same submersion. `cells`, `volume_m3` and the
flow ledger continue to report the conserved grid state. Saves retain the
gate controls and solved depths and derive the fitted surface on restore.
`render_diagnostics.water_optics.follow_terrain` reports the selected
profile. Export advertises `needs_water_terrain_fit` and requires a runtime
with `features.water_terrain_fit`. Omission and explicit false select
the same earlier artifact.

The [terrain fit fixture](../tests/water_terrain_fit_capture.py) checks an
affine bed contour, an opening gate, a blocking sill, unchanged cell volumes
and dry/submerged point audio. It also checks a relocated save with the
authored project unavailable.

### Connect fitted water surfaces

Set `continuous_surface` inside terrain-fitted `optics` to reconstruct the top
across connected wet cells.

```json
{"continuous_surface":{"max_stage_step_m":0.15}}
```

The maximum eligible stage step is between 0.001 and 3 m. An interior face
shares its top midpoint when it is open, both committed stages are above its
hydraulic sill, and their difference is within the authored limit. Each cell
keeps its committed centre stage. At a common corner, connected wet cells
share the average stage of their local component. Each original bed triangle
splits into two at its outer edge midpoint. A closed or excessive-step face
keeps separate midpoints even when neighboring water connects around one
corner.

A dry sloping bank can still receive a terrain-clipped fringe from an eligible
wet neighbor. The wedge uses the donor's shared edge and meets the terrain
at the dry centre. If disconnected donors would meet through the same dry
corner, their tops meet the bed there. A flat dry bank above the donor level
keeps its dry surface. A raised sill above either participating wet stage
blocks reconstruction across the face. Falling sheets and reservoirs retain
their own geometry.

Geometric swell and wakes add their committed surface offsets to the shared
top. The selected outer offshore edge keeps the original offshore datum.
The original terrain fit and swell still govern buoyant displacement and
body forces. Point and segment queries, listener submersion, and water
optics use the reconstructed top. The solver's committed stages, volumes,
accepted transfers, and water snapshot format are unchanged.

In `runtime.water.inspect`, `cells[].surface_height_m` reports the hydraulic
stage. For local point queries with this profile, compare
`column.hydraulic_center_stage_m` to the effective
`column.surface_height_m`. The point's `surface_model` is
`continuous_fitted`. Renderer diagnostics expose the fitted camera surface
and hydraulic centre stage in `water_optics.continuous_surface` when
available.

The profile cooks `.pwater` version 28. Dependency and export inspection
report `needs_water_continuous_surface`, and export requires a runtime with
`features.water_continuous_surface`. Omitting the profile keeps the earlier
fitted fan and artifact format.

For a headless check, run the fitted-surface fixture without `--gpu`.
On a hardware Vulkan build, add `--gpu` and select the forward or deferred
lighting path. Use the validation layer in the adapter runs. The fixture
covers an open seam, a closed gate, a stage drop, nearshore reflection,
listener submersion and matched buoyancy. The authoring fixture can compare
a prior executable with `--baseline` and check runtime package admission
with `--runtime-root` and `--previous-runtime-root`.
[Fitted-surface capture](../tests/water_continuous_surface_capture.py)
[Authoring fixture](../tests/water_continuous_surface_authoring.py)
[Qualification results](evidence/m2-continuous-water-489.json)

## Use translucent particles in water

Enable water optics and author ordinary [translucent sprites](PARTICLES.md#see-particles-through-water).
The water and particle passes read the same committed bed and stages.
Particles retain their saved motion, opacity and lifetime as they pass
through the surface. Water filters each card according to its visible
camera path.

## Observe and verify local flow

Discover `runtime.water.inspect` in a simulation build. Pass `session_id`, the
exact `tick`, and up to 64 `cells` as `[x,z]` pairs. An observation reports the
plan SHA-256, sampled depths and surface heights, face controls, and the latest
tick's volume receipt. A catchment also reports its sorted `rain.cells`,
`rain.cumulative_depth_nm`, `rain.cumulative_m3`, and `last_step.rain_m3`.
The cumulative depth counts across the shared weather clock. Multiply it
by 10⁻⁹, the selected cell count and the area of each cell in square metres
to obtain cubic metres supplied. Check that the latest volume equals the
previous volume plus authored supply and rain supply minus the drain, within
floating-point tolerance. Check a dry cell beyond the closed sluice, replay a
`pressed:true` named input on the controller, and check for downstream depth.
The same read is available to a [standalone verification suite](GAME_VERIFICATION.md).

The fixed tick owns water state. A failed batch restores depths, gate settings
and receipts. Durable saves store the state under the frozen region identity.
Fresh-process loads verify the identity and restore the water tick before more
input. Rain-enabled saves include the water depths and cumulative supply
ledger, whose bounds depend on the saved weather cursor and simulation tick.
The package includes the selected `.pwater` and cooked terrain meshes.
Keep the editable heightfield recipe for later revisions.

The default renderer projects wet cells into one opaque, depth-tested mesh.
From 0.0.355, changing geometry uploads through frame-owned vertex and index
buffers. The depth-color palette stays bound across changes in cell heights.
Compare captures taken before and after opening a gate from a view that
exposes the downstream bed. Use [the draw report](RENDER_DIAGNOSTICS.md#submission-and-presentation-lifetime)
to check the water and particle payloads together. Terrain can obscure shallow
edges where its slope rises above the local water surface. Wave momentum,
vertical stacking, buoyancy, optical effects and large water bodies are
separate work.

Run the integrated checks from a built simulation checkout.

```sh
ctest --test-dir build/linux-game -R '^(shallow_water_native|water_region_native|water_region_scene_native|world_water(_rain)?_contract)$' --output-on-failure
```

From WSL, use an installed Windows runtime of the same build for capture and
standalone verification. Repeat with each available GPU index.

```sh
python3 tests/world_water_contract.py "$runtime/bin/poima.exe" \
  --windows-interop --runtime-root "$runtime" --gpu 0 \
  --capture-output build/water-captures
```

To check authored wet and dry surfaces without starting simulation, run the
focused capture fixture. It compares rendered depth and the projected wet
footprint, and verifies that each capture preserves the authored files.

```sh
python3 tests/water_authored_capture.py "$runtime/bin/poima.exe" \
  --windows-interop --gpu 0 --output build/authored-water-captures
```

[Authored water qualification](evidence/m2-authored-water-399.json).
[Water qualification](evidence/m2-terrain-water-353.json).
[Combined water and particle replay](evidence/m2-shared-water-particle-stream-355.json).

## Build a basin

Each grid has 1 to 256 square cells on either axis. Store cells from west to
east in each row, then advance along world Z. Heights and depths use meters,
with world Y up. Pass one floor height per cell. The optional initial depth
array uses the same order and defaults to zero throughout.

```cpp
const std::array floors{0.0, 0.0, 0.0};
const std::array initial_depths{1.0, 0.0, 0.0};
poima::water::Grid basin({.cells_x = 3, .cells_z = 1}, floors, initial_depths);
basin.set_face({0, 0}, poima::water::FaceAxis::x,
               {.openness = 0.0, .sill_height_m = 0.25});
basin.step();
basin.set_face({0, 0}, poima::water::FaceAxis::x,
               {.openness = 1.0, .sill_height_m = 0.25});
const auto receipt = basin.step();
const auto downstream = basin.sample({1, 0});
```

The first tick leaves the stored depth intact. The second sends 0.075 m³ to
the center cell. A face is addressed from the lower coordinate along its
axis. Its openness ranges from 0 for a closed passage to 1 for fully open.
Its sill is an absolute world height. The effective sill is the highest of
the two floors and the supplied sill. Faces along the outside of the grid
are closed. A raised floor or sill keeps water with a lower surface on its
original side.

`sample_world` finds the containing cell in the half-open X/Z footprint.
The sample contains the floor, depth, volume and surface height. The surface
of a dry sample equals the floor, and its depth is zero. Callers can use these
values to place water surfaces or drive depth-based gameplay.

## Advance and restore the grid

Pass a cell exchange only on ticks where a source or drain should run. Rates
use m³/s. A drain can remove the water supplied to its cell on the same tick,
then removes up to the available stored volume. Water arriving across faces
is available to drains on the next tick. Each cell may appear once per tick.
The receipt reports the committed tick and the volumes before and after the
step, supplied and drained. In exact arithmetic, after equals before plus
supplied minus drained. Use a floating-point tolerance when reconciling
observations.

The solver computes all face transfers against the same post-exchange
depths, then applies their signed contributions. The transferable head on
each side is its water depth above the effective sill, clamped to zero.
The head difference times openness and the configured rate produces the
transfer. At 60 Hz, the maximum rate of 12 s⁻¹ moves at most one fifth of
a cell's depth through any one face per tick. An interior donor with four
outgoing faces therefore retains water before receiving incoming flow.
Changing cell spacing changes how far this approximation moves water per
tick. Tune the rate for the chosen resolution.

Cell size ranges from 0.01 to 256 m. Horizontal origins, authored floors
and sills support magnitudes through 1,000,000 m. Supported depths range
from zero to 1,000,000 m, and source and drain rates range from zero to
1,000,000 m³/s. A step that would exceed the supported depth throws
`std::overflow_error` before publishing its state. Invalid shapes, values
and duplicate exchanges also leave the grid intact.

`snapshot` captures the grid configuration, tick, every floor and depth
and both face arrays. `Grid::restore` validates the materialized snapshot.
X face rows hold one fewer value than cell rows. Z faces have one fewer
row. Continue with the same future exchanges and gate changes to reproduce
the result on the same build and floating-point environment. The higher-level
`water::Region` owns authored exchanges, press-driven gate controls and the
versioned snapshot used by the native runtime.

## Check the result

The focused native fixture checks flood routing across an opened dam,
stationary water on uneven terrain, supply and drain receipts, unchanged
state after rejected steps, and exact replay after snapshot restoration.
It also advances a wet and dry slope for 1,024 ticks and measures total
volume. Build that fixture directly with a C++20 compiler.

```sh
water_test_dir=$(mktemp -d)
c++ -std=c++20 -O2 -Iinclude src/shallow_water.cpp tests/shallow_water_native.cpp -o "$water_test_dir/shallow-water"
"$water_test_dir/shallow-water"
```

Adjacent heightfield columns and face-local transport follow the setup used
in virtual-pipe research. Poima's present rate rule is a synchronous
head-relaxation approximation. Recent research includes multiple vertical
layers for blocked flow and a separate surface-wave model for deep water.
[Mei, Decaudin and Hu](https://nlpr.ia.ac.cn/2007papers/gjhy/116.pdf),
[Nilles et al.](https://diglib.eg.org/bitstream/handle/10.2312/vmv20241211/vmv20241211.pdf),
[Jeschke and Wojtan](https://visualcomputing.ist.ac.at/publications/2023/GSWSDSW/)
