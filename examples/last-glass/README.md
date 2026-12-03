# Last Glass

You are the last person in a closed greenhouse. Try the amber power shutter
on the left. If it jams, back away past the low divider, move into the mint
bay, and push its loose cover outdoors. Color marks the two routes, and the
on-screen messages explain the jam and confirm that the manual vent reopened.

This editable project uses native physics, primitive geometry, and
[goal labels](../../docs/GAME_UI.md#show-a-goal-message-without-gameplay-code).
Walking into the loose cover moves its dynamic collider. Reaching the
outdoor apron reveals the success label. The project requires no gameplay
compiler, imported assets, or Use action.

## Export and play on Windows

Use an installed Windows runtime with native simulation, game UI, goal labels
and Vulkan presentation. The authoring executable and export runtime must
match. Windows 0.0.637 is the tested version. From the repository root in
PowerShell, point `$runtime` to the installed runtime folder containing
`runtime.json`. Select a fresh output directory for `$out`.

```powershell
$runtime = 'C:\path\to\Poima\runtime'
$out = "$env:TEMP\last-glass"
$project = (Resolve-Path '.\examples\last-glass\project.poimaproject').Path
$suite = (Resolve-Path '.\examples\last-glass\game.verify.json').Path
& "$runtime\bin\poima.exe" project build "$project" --output "$out" --runtime "$runtime"
& "$out\runtime\bin\poima.exe" game verify "$out\game.json" --suite "$suite"
& "$out\runtime\bin\poima.exe" game run "$out\game.json"
```

Move with **WASD** and look with the mouse. Hold forward while pushing
the cover. In Creator, open a working copy of
[`project.poimaproject`](project.poimaproject) to change the enclosure,
controller, or feedback. Keep [the verification suite](game.verify.json) next
to the project manifest so Creator can run it during export.

## Verification

The supplied suite has two fresh-game groups. Holding forward against the
jam checks the blocker, the explanatory message, and the unopened manual
bay. Taking the alternate route checks that the originally blocking cover
moves, a ray now clears the opening, the player reaches the apron, and the
success message appears. It also checks footing after continued forward input.

Stock Windows 0.0.637 passed all 24 checks on a relocated standalone export
at authored revision 3 after its source directory was removed from staging.
This editable world's bytes and input profile match the exported content,
and the suite is the one used for that verification. The editable world
omits the original authoring transaction history. Replaying the two routes
through `world --project` on both the original and the editable snapshot
produced 51 byte-identical native replies. These headless runs checked
physics and logical UI. Window presentation and physical keyboard or mouse
input were outside the trial.
