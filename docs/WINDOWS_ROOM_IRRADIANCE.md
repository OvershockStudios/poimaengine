# Bake room irradiance from Windows

Run `poima-room-bake.cmd` from the authoring-enabled Windows preview. It
uses the bundled Python and reads a saved world, so it can run from a
project folder without a source checkout, .NET SDK, or GPU. The command
prints one revision-guarded `world.transact` request and leaves the world
unchanged until you submit that request to Poima.

## Try a warm alcove and a shaded alcove

In PowerShell, set `$Poima` to the engine install directory that contains
`poima.exe`. Run these commands from an empty working directory. The
example adds an emitting panel and a thin divider to a new starter.
It uses fixed entity IDs and the starter's first revision.

```powershell
$engine = Join-Path $Poima 'poima.exe'
$bake = Join-Path $Poima 'poima-room-bake.cmd'
$project = Join-Path $PWD 'Irradiance Room'
& $engine project create $project --name 'Irradiance Room'
if ($LASTEXITCODE -ne 0) { throw 'Could not create the sample project.' }

$world = Join-Path $project 'world.json'
$scene = Join-Path $Poima 'lighting\examples\two-zone-starter.jsonl'
$arranged = Get-Content -Raw $scene | & $engine world $world | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or !$arranged.result.committed) { throw 'Could not arrange the sample room.' }

$environment = '00000000000000000000000000000004'
$floor = '00000000000000000000000000000001'
$panel = '00000000000000000000000000000006'
$divider = '00000000000000000000000000000007'
$request = & $bake $world --environment $environment --box $floor --box $panel --box $divider `
    --zone -4 0 -6 -0.15 3 -0.8 --zone 0.15 0 -6 4 3 -0.8 --report-probes
if ($LASTEXITCODE -ne 0) { throw 'Could not bake room irradiance.' }

# Review the two volumes and the guarded revision before applying.
($request | ConvertFrom-Json).params | ConvertTo-Json -Depth 12
$applied = $request | & $engine world $world | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or !$applied.result.committed) { throw 'Could not apply the irradiance transaction.' }
$applied.result
```

The probe on the panel side receives red-biased irradiance. The divider
blocks the panel from the other probe. Open `project.poimaproject` in Creator
to inspect the applied `LightingEnvironment` and play the scene. The
headless example verifies the stored bake; visual appearance depends on
the scene's direct lights and exposure.

## Bake a saved project

1. Inspect the current saved world, then identify its `LightingEnvironment`,
   visible opaque static box geometry, and any unparented static point lights.
   Pass the relevant boxes with repeatable `--box` and the lights with
   repeatable `--point`. Include occluders even when they lie outside the zones.
2. Supply world-space bounds with repeatable
   `--zone X_MIN Y_MIN Z_MIN X_MAX Y_MAX Z_MAX`. Automatic placement chooses
   one free probe near each center. For one manually placed probe, use
   `--probe`, `--minimum`, and `--maximum` instead. The world supports up to
   four non-overlapping volumes on its lighting environment.
3. Inspect the emitted JSON before applying it through the current world
   owner. If no Editor or agent session owns the scene, pipe the request to
   `poima.exe world <world.json>`. A request for an older revision fails.
   Regenerate from the latest saved scene before retrying.

Run `poima-room-bake.cmd --help` for options. `--report-probes` writes
diagnostics to standard error and leaves only the transaction on standard
output. Increasing `--samples-per-axis` above 96 can improve small-emitter
sampling and takes longer. Rebaking matching bounds replaces that volume
and retains its neighbors. The bake does not update when scene geometry
or lighting changes.

Use `--point ENTITY_ID` for an authored point light or `--spot ENTITY_ID`
for a spot light. The bake uses the spot’s world orientation, cone half-angles,
range and candela intensity. Select the opaque boxes that can occlude its light.

Use `--mesh ENTITY_ID` for a visible static imported primitive with an
opaque material. Keep the committed world and its adjacent asset store
together for cooked RGBA8 base-color, emissive, and metallic-roughness maps.
Use `--mesh-occluder ENTITY_ID` for an opaque primitive that only blocks
bake rays.

Textured primitive boxes also use `--box`. For a textured box with
`SurfaceWetness`, add `--box-wetness ENTITY_ID FRACTION` for the static
film you intend to bake. Use zero for dry or supply the fraction from the
chosen native runtime snapshot.
