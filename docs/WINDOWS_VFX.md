# Author layered particle effects from Windows

The authoring-enabled Poima preview includes `poima-vfx.cmd` in the same
folder as `poima.exe`. It uses the bundled Python and native world service.
Run it from PowerShell or from an agent's Windows shell. Pass the
`project.poimaproject` manifest for the project you intend to edit. Use a
saved project and close any Editor session that owns it before running
preview or apply from the shell.

## Try Beacon pulse

From your project folder, set `$Poima` to your installed engine directory.

```powershell
$vfx = Join-Path $Poima 'poima-vfx.cmd'
$project = (Resolve-Path '.\project.poimaproject').Path
$sample = & $vfx sample --project $project | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Could not cook the Beacon pulse texture.' }

$arguments = @(
    $sample.recipe, '--project', $project,
    '--id', [guid]::NewGuid().ToString('N'),
    '--request-id', [guid]::NewGuid().ToString('N'),
    '--base-revision', $sample.revision,
    '--position', 0, 1.5, -4,
    '--texture', $sample.texture
)
& $vfx preview @arguments
```

Inspect the operations and native transaction receipt. To place the effect,
run `& $vfx apply @arguments` with the same arguments. Preview leaves your
world unchanged. Apply commits one guarded transaction. If the revision has
changed, prepare the sample again to get the current revision, choose a fresh
request ID, and preview again. An identical apply with the original request ID
replays its receipt.

The bundled recipe starts with a warm attached flash, sheds green flares and
leaves a drifting blue mist. It uses a procedurally generated white disc with
a transparent edge. The `sample` command imports that image into your
project's cooked assets and prints its binding, the recipe path
and the current revision as JSON.

## Add Spillway spray to a water port

The bundled Spillway spray recipe uses the volume transferred through an
existing water storage port to drive droplets and mist. Open your water
region and identify the exact authored port ID. In an agent session,
inspect the world's bound water asset with `world.inspect` and
`world.dependencies`, then read that asset's `storage.ports` table. Use
the landing position where your water sheet touches down.

From the water project's folder, select its manifest and prepare the sample
as above, adding `--recipe spillway-spray`. The command cooks the shared
soft-disc image and returns the recipe path, texture binding and revision.

```powershell
$sample = & $vfx sample --recipe spillway-spray --project $project | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Could not cook the Spillway spray texture.' }
# Set these to your authored port ID and world-space landing coordinates.
$port = 'spill'
$landing = @(2, 0.76, -4.92)
$effect = [guid]::NewGuid().ToString('N')
$arguments = @(
    $sample.recipe, '--project', $project,
    '--id', $effect,
    '--request-id', [guid]::NewGuid().ToString('N'),
    '--base-revision', $sample.revision,
    '--port', $port, '--texture', $sample.texture, '--position'
) + $landing
& $vfx preview @arguments
```

Use `& $vfx apply @arguments` after preview reports a verified flow binding.
If your project has no bound water region yet, use `plan` to inspect or stage
the operations. The port remains unchecked until preview. For a moving
landing, pass `--parent <entity-id>` and supply the position relative to
that entity. During play, a closed port stops new spray as the existing
particles finish their lifetimes.

### Diagnose a missing spray layer

Use the effect ID from apply and sample a tick of the authored setup.

```powershell
& $vfx diagnose $sample.recipe --project $project --id $effect --ticks 30
```

The command starts a fresh headless simulation from the saved project,
advances 1 to 120 ticks, and reports the last committed tick. It leaves
the project unchanged. It does not connect to an already-playing game
or replay player and gameplay input. Choose a tick at which the authored
port has started flowing.

Each expected layer is identified by its stable recipe key. A
`layer_missing`, `unexpected_parent`, or `flow_emitter_missing` result
points back to the placed effect's authored entities. For a registered
source, read its `status` alongside the native port opening and signed
discharge.

- `emission_disabled` or `transfer_opposes_direction` explains why an open
  port can have no births. `no_port_transfer` reports zero measured flow.
- `accumulating_flow_credit` means the selected volume has yet to fund a
  particle. Compare the remaining phase with the microlitres per particle.
- `per_tick_flow_cap` means the native flow volume exceeded the layer's
  authored per-tick funding limit. `births_dropped` reports native capacity
  drops on the sampled tick. The counters do not identify which capacity
  limit rejected a birth.
- `births_observed` confirms native births. If the layer is still hard to see,
  compare its world position, spawn and simulation spaces, and cooked sprite
  digest with the intended landing and texture. Check the shot in Play for
  visibility, depth fade and opacity.

## Revise a placed effect

Use `poima-vfx.cmd preview` and then `apply` with `--revise`, the original effect ID, and the edited recipe. The [revision workflow](../packages/vfx/README.md#revise-a-placed-effect) lists the revision guards, bindings and supported layer changes.

## Use your own recipe

Copy `vfx\examples\vfx\beacon-pulse.json` from the engine folder into your
project and edit it. Each layer has a stable key, birth count and emitter
settings. Every layer responds to the recipe's named action. For interactive
play, bind `pulse-beacon` or your recipe's action in your project's named
input profile. For a headless test, send a pressed edge for that action and
inspect the emitted particles using `runtime.particles.inspect`.

Use `--parent <entity-id>` to attach a placed effect to a moving object.
Use `--mode template` to save a hierarchical spawn template for gameplay
instead of placing immediate world entities. Use a new effect ID for another
placement. To bind your own textures, import them through Poima and pass each
cooked image digest as `--texture slot=sha256`.

Run `poima-vfx.cmd --help` for all options. Use `plan` for an operation batch
without opening a native session. `preview` and `apply` inspect the cooked
images and validate the operations against the selected project.
