# Verify gameplay in an exported game

A verification suite describes fixed ticks, semantic player inputs and expected
native observations. Run it with the executable inside a bundle exported using
Poima 0.0.287 or later.
The report records SHA-256 for the exact game manifest and suite. The manifest
covers the world, cooked assets, input profile, compiled gameplay and packaged
runtime. The verifier checks that inventory before and after the test.

## Write a suite

An agent connected to a host with a configured development profile can read
the project's `game.verify.json` with `project.verification.read` through
`poima_call`. Pass `profile` and the profile-relative `project` manifest.
To create or replace the suite, call `project.verification.write` through
`poima_checks` with the same selectors, the complete suite JSON in `text`
and the returned `sha256` as `expected_sha256`. Use a null guard if the file
is absent. The service validates the suite format before publishing it.
Read the file again if a concurrent edit changes its hash. In the creator,
Codex's **Allow gameplay check edits in this session** authorizes these
writes. Run **Export build** to execute the saved suite.

Use `poima_discover` with `{"view":"method","name":"project.verification.write"}`.
When present, `properties.text.x-observation-methods` lists the current
owner's allowed `expect.method` values. The suite still goes in `text` as
a complete JSON string. Use the matching installed runtime when exporting.

Fresh projects created by Creator Home or `poima project create` include
a starter suite for native landing, idle position, movement and jump.
Update the suite when changing the spawn, controller or game rules.

Use `poima.game-verification` version 1. A group starts in its own fresh game
session with the bundle's normal initial gameplay values. Groups may share the
same conditions or exercise different paths from the start. Each group needs
at least one expectation. Name groups and expectations so the outcome can be
read in the workspace. Replace this sample controller ID with the controller
from `game inspect` when using a different project.

```json
{
  "format": "poima.game-verification",
  "version": 1,
  "groups": [
    {
      "name": "The player can walk forward",
      "sequence": [
        {"step": {"ticks": 15, "inputs": [{"entity": "00000000000000000000000000000002", "move": [0, 1]}]}},
        {"expect": {
          "label": "The starter player moved toward the far end of the room",
          "method": "runtime.entity",
          "params": {"id": "00000000000000000000000000000002"},
          "path": "/world_matrix/14",
          "between": [0.5, 1.8]
        }}
      ]
    }
  ]
}
```

`step` accepts 1 to 600 ticks and optional native [semantic input
records](RUNTIME.md#try-the-physics-room). `expect` accepts `runtime.inspect`,
`runtime.entity`, `runtime.gameplay.inspect`, `runtime.ui.inspect`,
`runtime.component.get`, `runtime.raycast`, `runtime.water.inspect`,
`runtime.snow.inspect`, `runtime.wetness.inspect`, `runtime.particles.inspect`,
or `runtime.audio.voices`. Pass the method's ordinary
parameters and let the verifier supply the current session and tick. `path`
is a JSON Pointer into the result. Use `equals` for JSON value equality or
`between` for an inclusive numeric interval. A missing path fails even when
`equals` is `null`.

Try interactions with `"use": true` in the controller input. Leave at
least one tick without Use between separate presses. To check compiled
state, read `runtime.gameplay.inspect` and make assertions on
`/module/values/<field>`. To check an instruction, pass its authored UI
element ID. The focused reply puts that label in `elements[0]` even when
other labels appear earlier in the HUD.

```json
{
  "expect": {
    "label": "The HUD shows the next instruction",
    "method": "runtime.ui.inspect",
    "params": {"id": "00000000000000000000000000000386"},
    "path": "/elements/0/text",
    "equals": "Walk toward the finish pad"
  }
}
```

Use the ID and expected text from your own project's UI. For older
runtimes, discover `runtime.ui.inspect` to check whether it accepts `id`.

The suite is limited to 1 MiB, 32 named groups, 512 operations, 36,000 total
ticks and a nesting depth of 32. Each `step` accepts up to 32 input records.
The verifier uses headless simulation with saving disabled. Use the [game
session service](GAME_SERVICE.md) for save continuation, interactive
presentation and checks beyond the suite format.

## Check logical sound feedback

Use `runtime.audio.voices` to check that a committed gameplay interaction
started the intended sound. Start with an expectation on `/emitting`, then
step with the game's normal semantic input and check the resulting voice
record. For a fresh group with one expected sound, use a small page and
assert its emitter and asset (or the handle if the game publishes it).
The verifier supplies `session_id` and the exact committed `tick`.

```json
{
  "expect": {
    "label": "The Use chime starts at the signal",
    "method": "runtime.audio.voices",
    "params": {"limit": 1},
    "path": "/voices/0/emitter",
    "equals": "00000000000000000000000000000068"
  }
}
```

Substitute the authored emitter ID. A voice page is sorted by handle and can
contain finished voices, so also check `/voices/0/emitting` when the sound
should still be active. Compare `/voices/0/asset` with the emitter's cooked
audio asset ID to verify the clip. Choose the same short tick window after
input on every run. In a scene with other voices, establish the intended
record's position in a bounded page or use an exclusive `after` cursor.
An emitter ID or handle check identifies the logical event. Audibility,
mixing, and device output need separate evidence. The observation does not
advance simulation or start capture.
[Logical audio event contract](AUDIO_EVENTS.md#logical-voice-ownership)

## Diagnose a failed Use check

For games that use a forward collider ray, add named expectations immediately
before the input at the failing tick. Supply the game's world-space aim origin,
direction, declared range, and ignore list. Follow the range-limited ray with
a longer ray from the same origin and direction. Both reads use the same
committed tick. This example uses a fixture whose game rule is 2.5 metres.

| Check label | Ray distance | Result path | Expected result |
| --- | --- | --- | --- |
| The Use ray first hits the target | 2.5 | `/hit/entity` | Target collider ID |
| The longer ray first hits the target | 5 | `/hit/entity` | Target collider ID |
| The first collider is within Use range | 5 | `/hit/distance` | Between 0 and 2.5 |

Use `runtime.raycast` and pass `origin`, `direction`, `distance` and any
`ignore` IDs in each expectation's `params`. If the short ray misses and the
longer ray first hits the target beyond the declared range, check the approach
distance. A different first collider identifies a potential blocker under
that game's ray rule. If both rays miss, review the aim, target collider,
and ignore list. A ray miss has `hit: null`, so `/hit/entity` is absent.
Use `/hit` with `equals: null` when the miss is the intended outcome.

Use **View playtest results** to compare the authored expectation and the
observation at the failed tick. The displayed range includes both endpoints.
A missing observation is distinct from an observed JSON null. In the agent
flow, inspect `development.inspect` for up to 16 failed checks and the full
report path. Reports include a bounded `expectation` object with `operator`,
`value`, and `value_omitted`. Equality values over 256 serialized bytes
are available in the authored suite. Older version-1 reports still display
their recorded observations. The full report also records passing companion
checks and their values. If the expected collider is first within reach,
run the actual Use input and check the outcome the game defines, such as
a pickup flag or a changed prompt. If the outcome still fails, check the
input binding, press edge and the game's eligibility rule before moving
the target. Other interaction rules need their own queries and checks. Renderer visibility, camera framing and the appearance
of prompts require their own observations. [Spawn affordance check](../examples/spawn-affordance/README.md)

## Reduce a failed check for replay

Use the [check reducer](../scripts/reduce_game_check.py) with the trusted
exported game, its original suite, and the completed report from that
suite. Choose the group by name and the expectation by its zero-based
position in that group's checks.

In an installed Windows Creator preview, run from the installation folder
using the included Python and diagnostic tool. Use absolute paths for the
candidate files and a new evidence directory.

For a candidate, use the report and checkpoint paths from the completed
job's `development.inspect` result. Beside the checkpoint, use
`game/game.json` and `source/game.verify.json`. The live project's suite
may have changed after that candidate ran.

```powershell
.\publisher-python\python.exe .\diagnostics\reduce_game_check.py $gameManifest --suite $suite --report $report --group Approach --check 0 --output $evidence
```

The installed `diagnostics/replay-diagnostics.json` identifies the tool and
interpreter. The reducer also records the exact tool and bundled runtime
hashes. Creator chat supplies the installed paths and agents can discover
this section with `poima_reference` using guide `game-verification`.
An authorized shell can run the command, and the creator can run it
directly. From a source checkout the same script is in `scripts/`.

The reducer confirms the original report in fresh native runs. It then
isolates the steps leading to the failure and tries removing whole semantic
input records without changing elapsed ticks. A removal must preserve the
original failed observation exactly. `reduction.json` identifies the query
parameters, method, path, and tick, and lists the retained native reports.
If fresh runs disagree, the reducer reports an unstable observation. If
they agree but differ from the retained report, it reports that the
original was not reproduced. Failed operations and omitted observations
require the full original evidence.

A successful diagnostic suite still fails the selected check. Keep using
the original suite for verification and adoption. The diagnostic starts at
tick zero and makes no claim about the shortest possible input sequence.

## Run and inspect

An agent can build a recoverable candidate from the saved project through the
connected creator workflow. Call `development.candidate` through `poima_build`
with `profile`, `project`, a fresh 32-hex `request_id` and the
`expected_suite_sha256` from `project.verification.read`. The worker captures
the source and suite, builds that snapshot and runs the tests. Inspect the
`job_id` with `development.inspect`, `include_output: false`. Once a completed
result has `passed: true`, call `project.candidate.retain` through `poima_build`
with the same profile, project and candidate `job_id`. The history then holds
the exact playable build and its editable source. The creator refreshes that
history after the turn. If the workspace closes after a passing report was
saved and before the agent keeps the build, **Keep tested build** resumes from
that report when the project reopens. [Project recovery](PROJECT_RECOVERY.md)

For an export or check run without a source checkpoint, use separate jobs.
The selected profile supplies the installed runtime and output directory.

1. Read `project.verification.read` and keep the suite's `sha256`.
2. Submit `development.export` through `poima_build` with `profile`, `project`,
   a new `output` directory, and a fresh 32-hex `request_id`. Poll the receipt's
   `job_id` with `development.inspect` until the export succeeds.
3. Submit `development.verify` through `poima_build` with the same `profile`
   and `project`, the `export_job_id`, the `expected_suite_sha256`, a new
   `request_id` and an `output` filename such as `first-checks.json`. The
   report lives beside the bundle under the profile's output root.
4. Inspect the verification job with `include_output: false`. A completed
   verdict has `state: "succeeded"`. Its `result.passed` indicates whether
   the gameplay passed. The summary includes the bundle and suite hashes,
   check counts, up to 16 failures or execution issues, and the full report
   path and hash. A failed or cancelled job publishes no verdict.

Use **Allow gameplay builds in this session** to authorize these operations
for Codex. The creator's **Export build** action also records a recoverable
checkpoint with the saved suite and editable project source.

For direct CLI use, run the executable from the exported bundle.

```powershell
.\Export\runtime\bin\poima.exe game verify .\Export\game.json --suite .\game.verify.json --report .\export.checks.json
```

Supply an existing exported bundle and suite. An optional report needs a new
file outside the bundle in an existing directory. Exit code 0 means every
group passed. Exit code 4 means a check or operation failed. A completed suite
returns group counts, simulated ticks, individual observations and issues.
Missing or invalid setup returns diagnostics. An assertion failure leaves the
other groups available to run. Review `actual` and `observed` at the check's
recorded tick. Very large observations are omitted from the report.

Use `game inspect <game.json> --expected-bundle-sha256 <sha256>` to inspect a
retained bundle using an installed engine from a different checkpoint. The
hash pins the manifest and its declared runtime inventory. Verification and
playback still use the executable packaged with that bundle.

Pass `--expected-bundle-sha256` and `--expected-suite-sha256` to pin the exact
inputs. `--completed-exit true` requires `--report` and exits zero once it
writes a complete verdict, including a failed suite. Read `result.passed`
when using that mode.

In the Windows creator, save the suite as `game.verify.json` beside the project
manifest. **Export build** runs it against the exported candidate and exposes
**View playtest results**. Expand a group to see its named checks. The latest
completed attempt stays visible after reopening, and the last verified game
remains playable after a failed attempt. The [project checkpoint](PROJECT_RECOVERY.md)
keeps the bundle, report and editable source together.

Use tests that express the agreed game brief. Coverage is visible in the named
checks and their exact input hash. Rendered appearance, audible output and
physical controls require their own observations.

## Run starter checks from an installed Windows package

A new starter includes `game.verify.json` beside `project.poimaproject`.
The suite checks standing on the floor, walking forward and jumping.
Set `$PoimaHome` to the folder containing the project’s installed
`poima.exe`. Launcher installations keep each engine under `versions` in
the install location shown in **Installation options**. From PowerShell in
the project folder, run:

```powershell
$manifest = (Resolve-Path '.\project.poimaproject').Path
$suite = Join-Path (Split-Path -Parent $manifest) 'game.verify.json'
$workspace = Split-Path -Parent (Split-Path -Parent $manifest)
$bundle = Join-Path $workspace ('starter-check-' + [guid]::NewGuid().ToString('N'))
& "$PoimaHome\poima.exe" project build $manifest --output $bundle --runtime "$PoimaHome\samples\Collection Room\runtime"
if ($LASTEXITCODE -ne 0) { throw "Project export failed with exit code $LASTEXITCODE." }
& "$bundle\runtime\bin\poima.exe" game verify "$bundle\game.json" --suite $suite
```

Read `result.passed` and the named checks in the JSON printed to stdout.
The export goes into a new folder beside the starter project. This
checks the saved scene and any attached compiled gameplay. Publish and attach
edited C# first if the changes need to be included. Use the connected
`development.candidate` workflow above when keeping a verified build with
editable source.

## Reproduce the CLI contract

Run `python tests/game_verification_cli.py --runtime <installed-runtime> --output <new-directory>`
on a matching host with a renderer-enabled runtime distribution. The test creates and exports the
starter game, relocates the bundle, executes passing and failing suites, and
checks that reports and verification preserve the bundle's exact bytes.

Run `python tests/development_verification_cli.py --runtime <installed-runtime> --output <new-directory>`
to exercise the owned jobs. It checks passing and failing verdicts, guarded
retries and refusal to start a modified bundled executable.
