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
