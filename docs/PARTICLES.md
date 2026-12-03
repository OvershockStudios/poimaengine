# Fixed-tick scene particles

A `ParticleEmitter` component gives an entity or spawn-template member a
seeded fixed-tick effect. Use [focused discovery](WORLD_SERVICE.md#focused-discovery-development)
to retrieve the component and `runtime.particles.inspect` schemas from the
installed executable. Authoring needs the component schema. Running and
shipping the scene need simulation and, for export, a matching runtime with
`features.scene_particles`. Windows Vulkan presents camera-facing quads.
An emitter can use the default opaque emissive quad or a textured,
translucent sprite.

## Author a scene effect

Use the following component value in a revision-guarded `component.set`
operation or a spawn template. This example emits detached sparks from a
rotated source when the `spark` input action is pressed.

```json
{
  "spawn_space": "local",
  "simulation_space": "world",
  "seed": "0000000000000007",
  "lifetime_ticks": 36,
  "size_m": 0.035,
  "linear_rgb": [1, 0.35, 0.08],
  "velocity_m_s": {"minimum": [-1, 2, -1], "maximum": [1, 4, 1]},
  "acceleration_m_s2": [0, -9.81, 0],
  "burst": {"action": "spark", "count": 12}
}
```

Bind `spark` in a [named input profile](INPUT_ACTIONS.md) for physical play.
Replay can supply the named action directly. A pressed edge triggers a burst
once, even when its input spans several ticks. The emitter uses the pose
committed after physics, animation and attachments for that tick. An emitter's
world basis must be rigid and proper. An inherited scale, shear or reflection
that violates this basis causes the edit or runtime operation to fail.

Continuous emission defaults to zero. Set `particles_per_second` to an integer
up to 61,440. `emitting: false` pauses the continuous rate and still permits
explicit bursts. The optional seed is a sixteen-digit lowercase hexadecimal
string, which preserves all 64 bits in JSON. Lifetime is 1–36,000 ticks, size
is 0.001–100 m, and linear RGB channels are 0–1. Authored offset, velocity
and acceleration components are bounded to ±1,000,000 in their respective SI
units. Random ranges must be ordered on each axis. The scene reserves up to
16 active or draining sources and 4,096 live particles. Set `live_limit` to
bound one source within that pool. Zero allows the full shared capacity.

Removing an attached source removes its local particles immediately. Removing
a world-space source stops emission and lets its detached particles live out
their original lifetime. A draining source retains its identity until the
last particle expires. A runtime attachment transfer updates local particle
positions at the same tick, with their ages unchanged. The renderer uses
frame-owned Vulkan buffers for the changing quad geometry.

### Birth axes and motion on a moving source

`spawn_space` selects the axes used for a new particle's offset and initial
velocity. A local birth uses the source's committed orientation. A world
birth uses world axes with its offset still measured from the source's
committed position. New particles use the pose from the tick that emits them.

`simulation_space` controls each particle after birth. Local particles
move with the source's later translation and rotation, even if they were
born along world axes. World particles keep the position and velocity
established at birth and continue integrating in world coordinates. For a
mixed spray, use local simulation for the effect at the moving nozzle and
world simulation for the droplets it leaves behind.

The [native particle contract test](../tests/world_particles_contract.py)
covers all four space combinations with two overlapping bursts from
children of a moving source. It checks the second cohort on the tick the
source completes its turn, then follows both cohorts through a second turn
and a cold save restore.

### Slow spray and mist after birth

Set `linear_drag_s_inv` on a billboard emitter to damp live particle
velocity relative to its simulation frame. The value is in inverse
seconds and ranges from 0 to 60. The default of 0 preserves the
undamped motion. Drag applies after birth, so the first position and
velocity still come from the source pose and authored birth settings.

Each 60 Hz update adds the tick's acceleration and divides the result
by `1 + linear_drag_s_inv / 60` before advancing the particle center.
At 60 inverse seconds this halves the velocity each tick in the absence
of acceleration. Authored acceleration and optional committed weather
wind can continue to move damped particles. A local particle still follows
the source, and a detached particle is damped in world space. Ribbons
follow their sampled source path and cannot use this control.

## Compose a layered effect

Use the [layered effects authoring package](../packages/vfx/README.md) to
compile a named burst recipe into placed entities or a spawn template.
Each layer keeps its own simulation space, cooked image, and lifetime
curves. The [Beacon pulse example](../examples/vfx/README.md) combines an
attached flash with detached flares and a delayed mist.

## Switch a continuous spray during play

Set `emission_toggle_action` to a [named input action](INPUT_ACTIONS.md) on
an emitter with a positive `particles_per_second`. For example, give a
moving irrigation boom an emitter with this configuration:

```json
{
  "spawn_space": "local",
  "simulation_space": "world",
  "lifetime_ticks": 42,
  "size_m": 0.05,
  "linear_rgb": [0.55, 0.74, 1],
  "particles_per_second": 31,
  "emitting": false,
  "emission_toggle_action": "toggle-spray",
  "velocity_m_s": {"minimum": [0, 1, 0], "maximum": [0, 1.5, 0]},
  "acceleration_m_s2": [0, -9.81, 0]
}
```

Bind `toggle-spray` in a complete named input profile for physical play.
The first press enables the rate on that same tick. The next press pauses
it, and holding the control adds no presses. The initial gate comes from
`emitting`. Pausing retains any fractional rate phase and leaves existing
particles to age in their authored simulation space. Explicit bursts are
still available. A shared action can switch several sources together.
Rain, water-flow, and ribbon sources use their own emission drivers.

Inspect `sources[].emitting` and per-source counts with
`runtime.particles.inspect`. The save stores the current gate and rate
phase. Exports that use this field, including in a template, require a
runtime advertising `features.particle_emission_toggle`.

Run the [moving spray fixture](../tests/particle_emission_toggle.py) with
a simulation-enabled CLI. It switches attached and detached sources,
checks that the resumed rate uses the saved fractional phase, and
compares exact archives after cold continuation. Supply `--runtime-root`
to repeat the check from a relocated game with the authoring project
unavailable. From WSL, add `--windows-interop --output <windows-path>`.
A Windows Vulkan build can also capture and check the authored scene using
`--gpu 0 --gpu-lock <path>`.
See the [Windows qualification](evidence/m2-particle-emission-toggle.md).

## Carry motion into detached spray

Set `inherit_velocity` to a fraction from 0 to 1 on a world-simulated
billboard emitter. The source can still use either spawn space. Poima adds the
fraction of the emitter origin's world velocity to the particle's authored
launch velocity after converting the authored axes. A value of 0 uses only
the authored launch velocity. The default is 0. Omit the field for an export targeting a runtime that
predates this option. The frozen world retains any explicitly supplied
value, including zero, so export requires `features.particle_velocity_inheritance`
when the field is present. Check `world.dependencies` or `project inspect`
for `needs_particle_velocity_inheritance`.

The origin comes from the final rigid pose after physics, animation and
attachment updates. For example, `inherit_velocity: 0.5` on a nozzle moving
at 6 m/s adds 3 m/s in the direction of travel to that tick's births.
Particles already in flight keep their velocity and continue in world space.
Motion sampled at the source origin includes a boom's motion at its attached
nozzle. A random spawn offset does not add a separate angular velocity.

Poima treats a change greater than 4 m between 60 Hz samples as a
discontinuity. An attachment transfer rebases the origin sample and ignores
the transfer's displacement. Once the new sample is established, subsequent
ticks can carry motion from the new attachment. When gameplay changes the
attachment during a simulation tick, that tick's births receive no inherited
contribution. Continuous emission and ordinary bursts use the sampled motion.
Rain, water-flow emitters and ribbons require the factor to be zero. A burst
placed by a contact uses the contact frame and its authored launch velocity.

For a source with a positive factor, `runtime.particles.inspect` reports
`velocity_inheritance` with the authored launch range, factor and world-space
`contribution_m_s`. Particle rows report their current world velocity including
any inherited contribution. The saved source pose is the starting sample
for the next tick after a cold load.

```sh
python3 tests/particle_birth_velocity.py build/linux-game/poima
```

## Carry weather wind into detached particles

Set `wind_response_s_inv` from 0 to 4 on a world-simulated billboard
emitter. The response is in inverse seconds. For each fixed tick the
engine multiplies the committed horizontal wind in m/s by that response
and adds the resulting acceleration to the emitter's authored X and Z
acceleration. The default is zero. Burst and water-flow births use the
same integration path.

```json
{
  "spawn_space": "local",
  "simulation_space": "world",
  "wind_response_s_inv": 1.25,
  "lifetime_ticks": 32,
  "size_m": 0.045,
  "linear_rgb": [0.75, 0.88, 1],
  "burst": {"action": "spray", "count": 4}
}
```

Age-zero particles start at their normal birth pose and launch velocity.
Wind acts on their subsequent ticks, including collision sweeps. A calm
sample of `[0, 0]` stops the wind acceleration. Particles keep the motion
they accumulated during earlier gusts.

Use [committed weather wind](WEATHER_CYCLE.md#commit-horizontal-wind) to
set or inspect the sampled vector. The sample and its source tick are
saved once as environmental state. Individual particle saves retain
the positions and velocities already produced by that state. Projects
that explicitly author the response require
`features.particle_weather_wind` for export.

In a [Linux headless trial](evidence/m2-water-flow-repair-wind-572.json), the project service reopened a spray emitter before its outlet existed. Play reported the missing outlet by name. Attaching the outlet, then enabling wind, made the spray respond to gusts. Both direct input and a compiled C# weather schedule reproduced their final save bytes after a fresh-process replay.

## Place a roof-aware rain source

Give an authored world entity a `ParticleEmitter` with world spawn and
simulation spaces. Weather drives its births through the same guarded
[rain doses](SURFACE_WETNESS.md#apply-rain-and-drying) used for surface films.
Rain-only worlds can receive doses. A rain source uses zero continuous rate.
All of its births originate from weather.

```json
{
  "spawn_space": "world",
  "simulation_space": "world",
  "seed": "0000000000000721",
  "lifetime_ticks": 12,
  "size_m": 0.03,
  "linear_rgb": [0.24, 0.31, 0.42],
  "live_limit": 96,
  "offset_m": {"minimum": [-1.1, 0, -0.9], "maximum": [1.1, 0, 0.9]},
  "velocity_m_s": {"minimum": [0.1, -10, 0], "maximum": [0.4, -7, 0.2]},
  "rain": {"nm_per_particle": 30, "max_particles_per_tick": 6}
}
```

The last complete game second in a dose batch sets the current visual
intensity. It takes effect on the accepted tick and lasts up to 60 simulation
ticks, including that tick. A new dose replaces the window. Zero closes it.
All seconds in the batch contribute to wetness. During an active window,
the emitter turns one depth increment per tick into a bounded integer birth
count. Dividing the dose's nanometres by `nm_per_particle` gives the scheduled
births across a full window, subject to the tick cap and carry-over.
The native phase retains the fractional part across active windows. Set
`nm_per_particle` between 1 and 1,000,000 and `max_particles_per_tick`
between 1 and 32. Particle capacity and `emitting: false` also apply.

Place the emitter's origin within the same area as its spawn offsets.
The physics roof test casts up 100 m from that origin each active tick and
uses the final physics pose. Static and kinematic collision can block the
source. Covered ticks spend their scheduled births. Live drops keep aging
and moving in world space when the window ends or a roof slides over the
source. Place separate emitters on opposite sides of a shelter boundary.
This pass samples one exposure point per emitter and handles birth and
motion through the established particle path.

To keep rain active during play, implement `ISurfaceWetnessGame` and call
`context.AdvanceSurfaceWetness` with successive complete game seconds.
With a one-to-one game clock, send one dose every 60 gameplay ticks. Save
the game's clock and forecast using gameplay state. Configure a zero dose
for a dry second. Add a translucent sprite for a visible streak.

`runtime.particles.inspect` returns a `rain` window with the last dose depth,
remaining ticks, and the last active sample tick. Each enabled rain
source includes its phase, blocker and scheduled births from that sample.
The phase denominator is `nm_per_particle * 60`.
The native counts report actual spawn and capacity outcomes. The scheduled
count belongs to `sample_tick` after a dry dose or the window's expiry.
The rain clock, birth window, phase, shelter witness and live drops
participate in rollback and save continuation.

```sh
python3 tests/world_precipitation_contract.py build/linux-game/poima
python3 tests/world_precipitation_contract.py "$runtime/bin/poima.exe" \
  --windows-interop --runtime-root "$runtime" --gpu 0 --output build/rain-captures
```

Pass `--native-descriptor` with the descriptor from the
[compiled weather fixture](SURFACE_WETNESS.md#drive-it-from-compiled-gameplay)
to test a rain-only world through the existing gameplay service.

## Add a translucent sprite

Import a PNG or JPEG through `asset.image.import`. Choose `srgb` for ordinary
color textures. Use the resulting cooked image SHA-256 in the emitter's
`sprite` value.

```json
{
  "texture": "<cooked image SHA-256>",
  "opacity": 0.5,
  "depth_fade_m": 0.4
}
```

Opacity defaults to 1. Depth fade defaults to zero, which gives a hard
occlusion edge at solid geometry. A positive value up to 10 m fades the sprite
over its distance from the opaque surface behind it. The sprite uses
`linear_rgb` as a tint. The renderer premultiplies each texel in linear space
before bilinear filtering at the base mip. This prevents hidden RGB in a
transparent texel from bleeding into its neighbors.

The translucent pass sorts instances from far to near across emitters.
Persistent particle IDs break ties at the same view depth. It blends into
scene HDR after opaque shading, fog and reflections and before FSR,
independent foreground, post effects, bloom, tone mapping and UI. Depth,
normal and motion observations continue to describe the opaque geometry
underneath. With FSR active, the [temporal sprite path](RECONSTRUCTION.md#textured-world-sprites)
uses visible particle coverage to protect the current frame's sprite color.

Use one world sample. The exported runtime must
advertise `features.scene_particle_sprites`. Cooked images belong to the
frozen world and are prepared even before an emitter's first burst. Up to 16
distinct sprite images may be referenced by the world and its templates. Each
image is at most 1024×1024, with a combined 16 MiB limit for the base levels.

### Light a small spray or dust sprite

A textured sprite can receive one existing spotlight. Set `spotlight.entity`
to an authored spot `Light` and enable shadows on that light. Set
`spotlight.gain` from 0 to 1. Height fog can be authored independently.

```json
{
  "texture": "<cooked image SHA-256>",
  "opacity": 0.5,
  "spotlight": {"entity": "00000000000000000000000000000015", "gain": 0.4}
}
```

The renderer samples the light cone, distance attenuation and its existing
shadow map at the card's committed world center. It scales source RGB before
premultiplied blending and water transfer. Depth fade and FSR coverage follow
the original opacity. Center sampling best fits small sprites. One card can
span multiple shadow regions at larger sizes.

Omitting the profile, setting gain to zero, disabling the light or running
without an active spot shadow view keeps the authored tint. Shadow visibility
outside the available shadow projection is unoccluded. Invalid or non-spot
entity references reject the authored change. A hierarchical template
references a local spot in its own graph. Poima remaps the selector when it
spawns that graph. Detached, draining world-space particles keep their
trajectory and age and return to their authored tint.

At committed ticks, an opted-in particle reports its authored binding in
`presentation.spotlight`. Its position tracks local or world simulation using
the existing emitter policy. This observation gives the binding and particle
position. Use the rendered HDR probe and the shadowed and unblocked controls
to inspect the resulting color. Profiled frames expose the number of active
sprite-light candidates under `renderer.sprite_spotlight_candidates`.

Projects with this binding report `needs_particle_spotlights` and require
`features.scene_particle_spotlights` in the installed Vulkan runtime to export.
The standalone witness compares a moving occluder, attached and detached
simulation, omitted and zero gain, preview fallback and a fresh save resumed
from a relocated bundle. [Qualification](evidence/m2-particle-spotlights-488.json) ·
[Synthetic cost](evidence/m2-particle-spotlights-candidate.json)

To run the focused Windows witness from WSL, use a new output root and the
same GPU lock path as other captures on the machine. The optional profiling
script reports pass and total timing for 512 or 2,048 static sprites at two
overdraw levels. Those measurements describe a bounded fixture.

```sh
python3 tests/spotlit_sprite_capture.py "$runtime/bin/poima.exe" \
  --output "$capture_root" --windows-interop --render --gpu-lock "$shared_gpu_lock" \
  --gpu 1 --lighting-path deferred --reconstruction fsr3_native \
  --runtime-root "$runtime" --previous-runtime-root "$previous_runtime"
python3 tests/profile_spotlit_sprites.py "$runtime/bin/poima.exe" \
  --output "$cost_root" --gpu-lock "$shared_gpu_lock" --cards 2048 --fill high \
  --gpu 1 --lighting-path deferred --reconstruction fsr3_native
```

### See particles through water

Translucent sprite emitters automatically use active [water optics](SHALLOW_WATER.md#author-transparent-water).
The renderer traces the committed water to each visible card. A card seen
through water picks up the same depth-dependent absorption and
in-scattering as opaque objects. Reflections and foam remain visible in
front of particles behind the interface. Cards in front of the water retain
their authored color. Overlapping cards use the ordinary back-to-front blend
and retain the water shared by both sightlines. This includes FSR coverage,
opaque occlusion and authored soft depth fade.

The runtime advertises `features.water_sprite_optics` and completed frames
report `render_diagnostics.water_optics.sprites` when they used this path.
Existing emitters and cooked water assets use their current formats.
Refraction samples scene depth for opaque geometry. Sprite positions use
their direct screen projection. The sprite pass leaves atmospheric haze
and local height fog behavior as before.

The [water sprite fixture](../tests/water_sprite_capture.py) compares
translucent cards against opaque colors at matching depths in air and water.
It checks overlapping and blocked cards, FSR and a resumed standalone save.

### Animate size, opacity, and the sprite sheet

Add `size_over_life`, `opacity_over_life`, or `flipbook` inside the emitter's
`sprite` object. This example starts small, grows, fades, and plays six cells
from a four-column, two-row texture.

```json
{
  "texture": "<cooked image SHA-256>",
  "size_over_life": [[0, 0.4], [0.25, 1], [1, 1.5]],
  "opacity_over_life": [[0, 0], [0.25, 1], [1, 0]],
  "flipbook": {
    "columns": 4,
    "rows": 2,
    "first_frame": 1,
    "frame_count": 6,
    "ticks_per_frame": 4,
    "loop": false
  }
}
```

Curves have two to eight knots. Phases start at 0, increase strictly, and end
at 1. The renderer multiplies the base size and opacity by linearly
interpolated values at `age_ticks / lifetime_ticks`. Size multipliers range
from 0 to 8 and opacity multipliers from 0 to 1. An omitted curve supplies 1.
A particle with zero displayed size or opacity still ages and counts toward
the simulation limit.

Billboards can also add a linear RGB tint curve such as
`"tint_over_life": [[0, [1, 0.7, 0.18]], [0.5, [0.7, 0.2, 0.04]],
[1, [0.15, 0.025, 0.01]]]`. The same phase and knot bounds apply. Each
channel is a multiplier from 0 to 1 on the emitter's birth `linear_rgb`.
Use white birth color to author the tint directly. The sprite shader still
combines the result with its texture and existing opacity. Local and world
particles use the same age, including detached sprites restored from saves.
The gradient is available for billboards. Ribbon color stays constant.

With a gradient, `runtime.particles.inspect` reports the evaluated
`presentation.linear_rgb` before texture and spotlight contributions.
The particle's `linear_rgba` remains its birth value. Omission keeps the
previous presentation. Exports require `features.scene_particle_tint_gradients`.
Use the [Cooling embers recipe](../examples/vfx/cooling-embers.json) or
run `tests/sprite_lifetime_capture.py --tint-gradient` with the usual
runtime and output arguments to verify authoring and native continuation.

Sprite-sheet frames are numbered from zero, left to right and then top to
bottom. The source image must divide evenly into the grid, which can have up
to 32 columns and 32 rows. `first_frame` defaults to 0. The active range must
fit inside the sheet. `ticks_per_frame` sets the hold time at 60 Hz. Looping is
on by default. With looping off, the sprite holds its last frame until expiry.
Bilinear taps stay inside the selected cell, including one-texel cells.

## Trigger a burst from gameplay

Implement `IParticleBurstGame` on a C# game module to declare the optional
`particle_burst_v1` service. Inside `Tick`, call
`context.BurstParticles(emitter, count)` with the entity ID of a
`ParticleEmitter`. This also accepts an emitter created by a template spawn
earlier in the callback. Use this for effects tied to gameplay, such as dust
when a character lands or sparks when a moving switch reaches its stop.

Requests take effect after motion, physics, and attachment updates. A burst
uses the emitter's final world pose for that tick. If its target is removed
before then, the entire step batch rolls back. A failed tick also rolls back
particles created on earlier ticks of the same batch.

Each request takes 1 to 1,024 particles. The engine accepts up to 32 callback
attempts per tick. Each emitter's gameplay requests and named input burst
share the 1,024-particle burst limit. Exceeding the combined limit rejects
the batch. Global and per-emitter live-particle limits still apply, and
`runtime.particles.inspect` counts births dropped at capacity. Query
`gameplay_particle_bursts` in `world.describe` for these limits.

The callback uses a 32-byte request and the optional 536-byte epoch-7
service prefix. Earlier gameplay modules keep their negotiated service
views. Pending gameplay requests exist only during a tick. Committed
particles continue through the same replay and save format.

To reproduce the compiled fixture, publish it with a serviced .NET 10 SDK
on the target operating system. Set `$dotnet` to that SDK's executable.
The build and test paths below run on Linux.

```sh
python3 scripts/publish_native_gameplay.py \
  --project tests/managed_particle_burst_gameplay/Poima.ManagedParticleBurstGame.csproj \
  --type Poima.Tests.ManagedParticleBurstGame --dotnet "$dotnet" \
  --output build/press-native
python3 tests/gameplay_particle_burst_contract.py build/linux-game/poima \
  --native-descriptor build/press-native/native-gameplay.json --output build/press-checks
```

The fixture also accepts `--hostfxr`, `--bridge`, and `--assembly` for the
CoreCLR route. Pass an installed Windows `--runtime-root` to check a
relocated Native AOT build and `--gpu` to capture its output.

## Observe and verify

After a completed tick, call `runtime.particles.inspect` with that tick and
the runtime session ID. The reply reports source poses, draining status,
spawn/expiry/removal counts and live positions and velocities in world space.
Read up to 64 particles per page. To continue, send the decimal-string
`next_after` value as `after` and keep the same session and tick. A changed
tick fails the guard. The counts distinguish capacity drops from particles
that expired or were removed.

Sprite observations include a `presentation` object with the cooked texture,
sampled size and opacity, `texel_rect` as `[x, y, width, height]`, and
`visible` for nonzero size and opacity. The `frame` field is null when the
sprite uses the entire image. These values derive from the frozen emitter
and saved particle age.

The simulation carries source identities, seeds, positions, velocities and
remaining lifetimes through rollback and durable saves. Use replay to compare
the attached and detached centers at the same completed ticks, then use
`game verify` and a Vulkan capture to verify the shipped game. The fixture
tests both spaces in motion, template removal, world-space draining and
byte-identical continuation across fresh processes.

```sh
python3 tests/world_particles_contract.py build/linux-game/poima
python3 tests/world_particles_contract.py "$runtime/bin/poima.exe" \
  --windows-interop --runtime-root "$runtime" --capture-output build/particles --gpu 0
```

Run the standalone sprite fixture to check overlap, depth occlusion, fade,
texture fringes, and the final color at the selected pixels.

```sh
python3 tests/sprite_particles_capture.py "$runtime/bin/poima.exe" \
  --windows-interop --runtime-root "$runtime" --output build/sprite-captures --gpu 0
```

Run the lifetime fixture to verify curve samples, atlas boundaries, and
fresh-process continuation at specific particle ages.

```sh
python3 tests/sprite_lifetime_capture.py build/linux-game/poima \
  --headless --output build/sprite-lifetimes
python3 tests/sprite_lifetime_capture.py "$runtime/bin/poima.exe" \
  --windows-interop --runtime-root "$runtime" --output build/sprite-lifetimes --gpu 0
```

Surface deposition, mesh particle rendering, general VFX graphs, translucent
MSAA and temporal reconstruction, and production-scale frame budgets are
further work.

## Stop particles at surfaces

Use `surface_collision: "expire"` on a `ParticleEmitter` for drops, sparks
or small debris that should disappear on contact. Set `simulation_space` to
`world` and an explicit `live_limit` from 1 to 64. Local and world spawn axes
both work. The same setting can be used on a weather-driven rain emitter.

```json
{
  "spawn_space": "local",
  "simulation_space": "world",
  "surface_collision": "expire",
  "live_limit": 32,
  "lifetime_ticks": 45,
  "particles_per_second": 48,
  "size_m": 0.055,
  "linear_rgb": [1, 0.38, 0.045],
  "velocity_m_s": {
    "minimum": [-1, -9, -1],
    "maximum": [1, -5, 1]
  },
  "acceleration_m_s2": [0, -9.81, 0]
}
```

At each fixed tick, Poima tests the segment from the previous particle
centre to its integrated next position against the final poses of static
and kinematic colliders. This includes terrain triangle meshes. It ignores
the source's own body. An age-zero birth starts moving at the next tick.
Lifetime expiry takes precedence when the particle reaches its last tick.
A contact removes the particle before publishing render instances and
frees its capacity for births on the same tick.

The surface test uses the centre of the particle and two-sided triangle
queries. It costs at most one sweep per moving candidate and 1,024 sweeps
per world tick. Segments shorter than 1 mm or longer than 10 km and endpoints
beyond ±1,000 km count as skipped. [Native ray query reference](https://jrouwe.github.io/JoltPhysicsDocs/5.7.0/class_narrow_phase_query.html)

Read `runtime.particles.inspect` at the committed tick. An opted-in source
reports `surface_collision.last_step` with its `tick`, `tested`, `skipped`
and `hits`. `first` identifies the first contact in particle ID order when
one occurred, including the receiver, hit position, nullable normal and
nullable mesh triangle. `last_step` starts empty after opening a save.
The cumulative `collided` counter persists with the usual particle state.
A zero collision count is omitted. The counts balance as
`spawned = live + expired + removed + collided`.

An installed runtime needs `features.particle_collisions` for an export
that uses the feature. Run the [native contact fixture](../tests/particle_collision_capture.py)
against a simulation build, or add `--gpu` for Vulkan image checks. With
`--runtime-root`, the fixture runs a relocated export and opens its save in
a separate process. From WSL, use `--windows-interop` and a local Windows
drive for the fixture's save directories.

## Spawn a burst at contact

Add `impact_burst` to a source that uses `surface_collision: "expire"`.
Name another `ParticleEmitter` and choose 1–8 births per contact.

```json
{
  "impact_burst": {
    "emitter": "00000000000000000000000000000384",
    "count": 3
  }
}
```

Give the receiving emitter `simulation_space: "world"`. A receiver can
serve multiple sources. To use it only for contact bursts, leave the
continuous rate at zero and omit its input burst. Keep weather-driven
emission on the source. Members of a hierarchical template can reference
another emitter in that template. Each spawned instance resolves the link
to its own receiver.

The impact point is the receiving particle's birth origin. For
`spawn_space: "local"`, local +Y points out of the surface and opposes the
incoming sweep. A splash can use an upward velocity and a small positive
Y offset to clear the surface. `spawn_space: "world"` keeps the authored
axes. The target's own entity pose and the trajectories of existing particles
stay intact. Contact bursts use the receiver's color, sprite, size, velocity
range, lifetime and acceleration. A hit with no surface normal retires the
source particle without offering a burst.

Births appear at age zero on the contact's simulation tick. They start
moving on the next tick. Within each receiving slot, ordinary births take
space first. Contact bursts follow in incoming particle ID order and share
the slot's 1,024-burst tick budget, live capacity and seeded random sequence.
The pool counts attempts that reach the live-capacity check. Requests beyond
the burst limit are skipped before consuming random samples.

In `runtime.particles.inspect`, the source's `impact_burst` includes its
receiver and `requested_last_step`. Compare the requested count with the
receiver's age-zero particles and its `spawned` and `dropped` totals. Saves
retain the spawned world positions, velocities, ages and counters. A restored
source begins with an empty last-step trace. Sources already draining after
instance retirement continue to collide with surfaces.

Exports require the `particle_impact_bursts` runtime feature. The
[impact fixture](../tests/particle_impact_burst_capture.py) uses the same
arguments as the surface contact fixture. It checks a sloped ledge, rain
on terrain, capacity ordering, a remapped template and relocated save
continuation. [Qualification results](evidence/m2-particle-impact-432.json)

### Vary a burst by surface

Give each receiving [collider a surface name](PHYSICS_INTERACTIONS.md#name-a-collision-surface).
`impact_burst.by_surface` accepts up to eight names. A matching entry replaces
the fallback. Use `null` to suppress a burst on that surface. Untagged and
unmatched hits use the fallback when it is supplied. Authors can omit both
top-level `emitter` and `count` to respond only to named entries.

```json
{
  "impact_burst": {
    "emitter": "00000000000000000000000000000384",
    "count": 2,
    "by_surface": {
      "metal": {"emitter": "000000000000000000000000000003b6", "count": 4},
      "stone": null
    }
  }
}
```

Contact expiry still occurs on a suppressed hit. Tagged samples in
`runtime.particles.inspect` include `surface` on the first contact. A source
with named routes also reports `impact_emitter` on its first contact. A null
value means that contact offered no burst. Follow the chosen pool's counts
and new particles to see which offers were admitted.

The [surface fixture](../tests/collision_surfaces_capture.py) checks a tagged
moving box, a tagged cooked terrain mesh, suppression, fallback and a local
route inside a spawned template. Use the same arguments as the contact
fixture for headless or Vulkan checks. [Qualification results](evidence/m2-collision-surfaces-433.json)

### Splash on the water surface

Add `water_contact: true` to a world emitter with
`surface_collision: "expire"`. Each moving drop can hit the committed
[water surface](SHALLOW_WATER.md#trace-entry-into-water) as well as solid
colliders. The earliest contact wins, with a solid taking precedence if
the two hits are within one micrometre. A roof or ledge can catch a drop
before it reaches water. In a scene without a bound region only solid
contacts are available.

Use the `water` route in `impact_burst.by_surface` to select a splash pool.
For liquid contacts, `surface_collision.last_step.first` reports
`surface: "water"`, a null `receiver` and `triangle`, and the point and
normal of the water surface. The burst uses that pose, so a local spawn
offset can lift the sprite above the surface. These visual impacts leave
the simulated water volume and wave phase intact. Precipitation that feeds
the grid continues to use the existing authored rain catchment rules.

Export with a runtime that advertises `features.particle_water_contact`.
The [water contact fixture](../tests/particle_water_contact_capture.py)
checks the change from a solid impact to a rendered water splash when cover
moves, including after opening a save in a relocated game.

### Drive spray from committed water flow

Add `water_flow` to a `ParticleEmitter` and bind `port` to a named port in
the world's [water storage network](SHALLOW_WATER.md#fill-and-drain-connected-reservoirs).
Place and orient the emitter where the spray should begin. Its existing
spawn and simulation spaces, sprite, velocity range, acceleration, lifetime
and impact settings still define the effect.

```json
{
  "water_flow": {
    "port": "cistern.spill",
    "direction": "forward",
    "microlitres_per_particle": 300000,
    "max_particles_per_tick": 24
  }
}
```

Choose `forward` for positive transfers in the port's authored `from` to
`to` direction, `reverse` for negative transfers, or `both` for either.
`forward` is the default. Each fixed tick uses the volume that actually
moved, rounded to the nearest microlitre. One litre equals 1,000,000
microlitres. The volume per particle can be 1–1,000,000,000 microlitres,
with a limit of 1–64 flow particles per emitter per tick. Fractional credit
carries across ticks, including while the port is closed. Excess whole births
above the limits are discarded for that tick.

Use a zero continuous rate and omit `rain`. Input and gameplay bursts can
still use this emitter. Those requests reserve their shared burst budget
first. `emitting: false` disables the flow driver. Sealing the port stops
flow births on the same tick, while live droplets continue moving until they
expire or hit a surface. The effect consumes no liquid from the water ledger.

`runtime.particles.inspect` reports the sampled tick, volume, fractional
phase and scheduled births for each linked source. The ordinary particle
counters report actual births, drops and live particles. Missing ports are
rejected when resolving world dependencies, mounting the runtime or building
a game. An authoring session can reopen an unfinished binding and replace
the port or bind the water asset. Exports require `features.particle_water_flow`. Saves retain the
fractional phase and validate the last sample against the restored port.

The [flow fixture](../tests/water_flow_particles_capture.py) checks sprayer
births, reverse flow, clamping, an interrupted spill and fresh save replay.
Supply `--runtime-root` and `--gpu` for the Vulkan export check.

## Native particle API

The native [`poima::particles::System`](../include/poima/particles.hpp) advances
temporary visual effects at 60 ticks per second. It takes emitter definitions,
rigid poses and explicit bursts, and writes world-space instances into
caller-owned memory. The headless test uses a moving source to show the
difference between attached particles and a detached trail.

### Run an emitter

An owner registers an emitter with a nonzero ID, its seed and its initial pose.
Set the source pose and queue any gameplay-triggered bursts before calling
`step()` for the next tick. `write_instances()` emits live positions, velocities,
stable particle IDs, emitter IDs, age, lifetime, size and linear RGBA. The output
is in spawn order. The receiving renderer can associate an emitter ID with its
own presentation resources.

```cpp
#include "poima/particles.hpp"
#include <array>

using namespace poima::particles;

System particles({2, 64});
EmitterConfig sparks;
sparks.seed = 7;
sparks.simulation_space = Space::World;
sparks.velocity_m_s = {{-1, 2, -1}, {1, 4, 1}};
sparks.acceleration_m_s2 = {0, -9.81, 0};
sparks.lifetime_ticks = 36;
sparks.size_m = 0.035f;
sparks.linear_rgba = {4, 0.6f, 0.1f, 1};
particles.add_emitter(1, sparks);
particles.set_pose(1, {{2, 1.5, 0}});
particles.burst(1, 12);
particles.step();

std::array<Instance, 64> storage;
const auto live = particles.write_instances(storage);
```

### Spaces and tick order

`spawn_space` chooses the axes for the spawn offset and initial velocity. Local
axes use the emitter rotation at birth. World axes align with the world. Both
use the current emitter position as the origin of the spawn offset. Positions,
velocities and acceleration use metres, metres per second and metres per
second squared. The pose is a translation and an `x, y, z, w` unit quaternion.

`simulation_space` chooses whether particles follow the emitter's subsequent
translation and rotation. Local particles integrate in emitter coordinates and
project through the latest tick's pose. World particles integrate independently
after spawning. Acceleration is expressed in simulation axes. Reported velocity
describes particle motion within its simulation frame projected into world axes.

Each step increments existing ages, expires particles at their lifetime, and
updates the survivors with semi-implicit Euler (`v += a / 60`, then
`p += v / 60`). It then applies queued poses and spawns age-zero particles.
Pausing continuous emission keeps its fractional phase. Queued bursts still
run and existing particles age. Emitters can drain this way before removal.
Removing an emitter immediately retires its live particles and releases its
slot. Queued bursts for that emitter retire with the slot.

### Capacity and replay

- One system supports up to 128 emitters and 65,536 live particles. The
  constructor reserves its chosen capacities. A definition can set a lower live
  limit for its own emitter.
- Continuous emission uses an integer `particles_per_second` rate from 0 to
  61,440 and retains its remainder across ticks. Up to 1,024 burst particles can
  be queued per emitter per tick. Lifetime ranges from 1 to 36,000 ticks.
- Authored pose, offset, velocity and acceleration components must be finite
  and within ±10⁹. Each random range must be ordered. Size is positive and at
  most 10⁹ metres. Linear RGB is in [0, 10⁹] and alpha is in [0, 1].
- Existing particles keep their places when capacity is full. Spawns are
  admitted in emitter slot order using each emitter's live limit and remaining
  shared capacity. New emitters take the first free slot. Excess attempts are
  counted as dropped and are not queued for a later tick.
- Each emitter has a seeded SplitMix64 stream. Every spawn attempt occupies six
  samples including dropped attempts. Reconstruct a system and submit the
  same definitions, poses and emission actions in the same order for a repeatable
  replay in the same build and floating-point environment.
- `status()` reports the completed tick, configured capacities and counts.
  `emitter_status()` reports per-emitter counts, its sampled pose and pending
  emission. System counts satisfy `spawned = live + expired + removed + collided`.
- `step(ContactTest)` queries world-space centre segments for contact-enabled
  sources before mutating particle state. Worlds without such sources can
  continue to call `step()`.
  `write_instances()` rejects an undersized output before writing.

### Headless check

Compile and run the standalone native fixture from the repository root.

```sh
mkdir -p build
c++ -std=c++20 -Iinclude src/particles.cpp tests/particles_native.cpp -o build/poima-particles-test
build/poima-particles-test
```

The fixture checks both spawn axes against a rotating emitter, attached and
detached trajectories, expiry, same-seed replay, random sequence continuity
under overflow, capacity ordering, removal and invalid inputs.

## Draw a moving beacon's ribbon

Set `ribbon` on a world-space `ParticleEmitter` to sample the entity's
committed position as it moves. A child of the beacon carriage follows the
carriage, and an attached source follows its resolved anchor. The previous
points stay where they were recorded in the world. For example, the following
component draws a cyan trail with a narrowing, fading tail. Replace the texture
with a cooked image digest from `asset.image.import`.

```json
{
  "spawn_space": "world",
  "simulation_space": "world",
  "lifetime_ticks": 12,
  "size_m": 0.35,
  "linear_rgb": [0.08, 0.9, 1],
  "ribbon": {
    "sample_limit": 8,
    "min_spacing_m": 0.05,
    "break_distance_m": 0.9
  },
  "sprite": {
    "texture": "0000000000000000000000000000000000000000000000000000000000000000",
    "opacity": 0.85,
    "depth_fade_m": 0.1,
    "size_over_life": [[0, 1], [1, 0]],
    "opacity_over_life": [[0, 1], [1, 0]]
  }
}
```

At the end of a tick, expired points are removed and an emitting source may
append one point. The first point starts a strip. Later points are sampled
at least `min_spacing_m` from the last retained point. A move greater than
`break_distance_m` starts a separate strip, leaving the earlier strip to age
out. The threshold measures distance from the last recorded sample. The
oldest point is discarded at the sample limit. Tick zero and same-tick
attachment edits take no samples. Despawned template sources drain in world
space, holding one of the 16 scene emitter slots until their histories expire.
Reset a live attachment before despawning its item. Use `emitting: false`
for an authored dormant source.

Set the limit from 2 to 64 points and the lifetime from 2 to 36,000 ticks.
Spacing starts at 0.001 m. Break distance must exceed spacing and is capped at
100 m. The source needs a proper rigid transform, with its origin inside
±1,000,000 m per world axis. A ribbon uses the source origin and the sprite's
full texture. Continuous and burst emission, randomized offsets, acceleration,
collision, rain, water flow, spotlight and flipbook options belong to
billboard emitters.

At a steady positive speed `v` in metres per second, accepted points are
roughly `k = max(1, ceil(60 * min_spacing_m / v))` ticks apart. Allow
`ceil(lifetime_ticks / k)` samples so age drives the tail. If the point cap
evicts a point while its width and opacity are positive, the strip ends
abruptly. To fade the tail before it drops out, bring the width or opacity
curve to zero by age `lifetime_ticks - k` when `k < lifetime_ticks`. Use
smaller spacing for tighter turns because the strip draws straight segments
between samples. Shorten the lifetime if the resulting history needs more
than 64 points.

`size_m` controls the strip's full width. The sprite curves sample each
endpoint at its own age. The texture's horizontal coordinate runs across the
strip and its vertical coordinate is normalized age. Neighboring segments
share bounded miter joins. Sharp reversals use separate caps. The renderer
skips segments parallel to the camera axis and clips visible crossings against
the active lens. Segments blend in back-to-front midpoint order with the
sprite pass's per-fragment opaque depth and HDR color. Intersecting
translucent surfaces inherit the limits of segment-level sorting. Ribbon
presentation uses the single-sample Vulkan sprite pass. Billboards retain
their 64-byte GPU record and independent 4,096-card limit. Up to 1,008
ribbon segments share the sorted pass and the frame-slot allocation, which
is capped at 319 KiB. Ribbon endpoints use camera-relative float positions,
with 16-bit endpoint opacity and 15-bit normalized texture age.

`runtime.particles.inspect` returns ordered points on each ribbon source,
including its tick, world position and strip start flag. Billboard counts and
paging continue to report billboard particles. Saves retain the history,
including draining sources. Export requires an installed runtime whose
`features.scene_particle_ribbons` is true.

```sh
python3 tests/ribbon_trails_capture.py build/linux-game/poima /tmp/beacon-headless \
  --mixed --legacy-binary "$previous_linux_cli"
python3 tests/ribbon_trails_capture.py "$runtime/bin/poima.exe" build/beacon-vulkan \
  --windows-interop --runtime-root "$runtime" --legacy-binary "$previous_windows_cli" \
  --mixed --capture --gpu 0 --lighting-path forward
```

Use fresh output directories and the corresponding 0.0.493 CLI for each
compatibility check. The [qualification record](evidence/m2-particle-ribbons-494.json)
includes both Windows Vulkan routes and the headless packaging scope.

### Place a timed mark from the same impact

Add `impact_mark` to a world-simulated emitter with
`surface_collision: "expire"`. The original swept contact can place a mark
and offer an independent `impact_burst` during the same committed tick.
For example, add a scorch to embers from a moving lantern. An attached
glow or ribbon can follow the lantern while detached embers remain in
world space and the scorch follows its receiver.

```json
{
  "impact_mark": {
    "fallback": {
      "half_extent_m": [0.18, 0.09],
      "half_depth_m": 0.04,
      "minimum_normal_dot": 0.85,
      "edge_fraction": 0.35,
      "linear_rgb": [0.14, 0.055, 0.02],
      "opacity": 0.8,
      "roughness": 0.9,
      "lifetime_ticks": 180
    },
    "by_surface": { "water": null }
  }
}
```

Name up to eight surfaces using the same syntax as impact bursts. A named
style overrides the fallback. A named `null` suppresses the mark. Each style
accepts an optional cooked surface mark `profile` and `relief_depth_m`.
The required lifetime is 1–216,000 ticks. The projection uses the original
hit and projected direction of the sweep, with stable receiver-local axes
for a normal-incidence hit. See the [receiver rules](SURFACE_MARKS.md).
A liquid surface hit has no rigid receiver. Draining sources retain their
collision behavior and stop offering new marks.

Caller and gameplay commands and newly acquired footprints use the shared
16-command tick budget first. Particle contacts use the remaining slots in
incoming particle ID order. The world retains at most 256 marks and four
per receiver. A particle mark can replace the oldest eligible timed mark
from an earlier tick. If the receiver is full, replacement is limited to
its own marks. When only the world is full, replacement can use an older
timed mark elsewhere. Existing permanent marks and this tick's marks are
protected. Particle retirement and burst selection continue when a mark
cannot be placed.

Inspect the opted-in source's `impact_mark.last_step` in
`runtime.particles.inspect`. It reports counts for placed, unmapped,
unsupported receiver, command budget, and capacity, and includes the first
contact's mark ID when placement succeeds. Match the ID in
`runtime.surface_marks.inspect` to see the receiver-local projection and
expiry. A restored runtime keeps live marks and deadlines and clears the
last-step contact diagnostics. Standalone exports require the
`particle_impact_marks` runtime feature.
