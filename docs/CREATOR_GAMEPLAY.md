# Build and verify gameplay from the creator

Use the approved brief to decide what the first build must do. Query Poima's
native schema through `poima_discover`. When the catalog offers
`world.describe.select`, fetch related schemas together, for example
`{"selection":{"methods":["development.publish","project.gameplay.adopt","development.inspect"]}}`.
For a scene edit, select the operations and component types you need through
`selection.mutations`. Reuse a schema you already read for this owner and
schema revision. Inspect the current world and use revision guards for scene edits.
Keep the player's controls and authored entity IDs available for replay tests.
When the mutation selector advertises `variant`, request one UI kind at a time.
For a label, pass
`{"selection":{"mutations":[{"operation":"ui.element.set","variant":"label"}]}}`
to `poima_discover`. For older owners use the individual mutation view with
`{"view":"mutation","operation":"ui.element.set"}`.

Read the section that matches the current task with `poima_reference`. Pass the
guide name and exact heading title:

```json
{"guide":"creator-gameplay","section":"Write compiled C# gameplay"}
```

For publication or verification, select **Publish and attach** or **Check the
playable build**. Fetch specialist material as needed. For example, select
**Write a suite** in `game-verification` when adding checks. A guide name
alone lists its headings, and empty parameters list the bundled guides.
Keep the same guide and section when passing `next_line` as the next
`line`. Each page contains at most 8192 UTF-8 bytes of complete lines.
The text and SHA-256 come from the running engine build.
Clients on earlier builds can send the same arguments as `params` in a
`poima_call` for `world.reference`.


## Add a jump-and-finish course without a compiler

Create a standard starter project. Agree with the creator that the goal is
to jump the low orange barrier and stop on the green pad under the finish
gate. The starter's camera looks down the route. The floor, collision and
player controls use native components. The pad is a visible, solid finish
marker. The checks below verify arrival on it. Add an optional finish
message after the physical course passes its checks.

Use the normal Creator connection, or connect an external agent to the
open Creator project. Through `poima_call`, read `world.inspect`,
`project.inspect` and `development.profiles`. A compiler-free installation can report
`precompiled_only: true` and `candidate: true`. The recipe assumes the
fresh player's entity ends in `02` and starts at `[0,1,2]` on the standard
starter floor. Stop and inspect the scene if it has already changed.

Preview the following batch with `world.transact` through `poima_call`.
Use the inspected world revision as `base_revision`, a fresh 32-digit
lowercase hexadecimal `request_id`, and `preview: true`. The code block
contains the `ops` array. After the creator approves the change, submit the
same operations with the current revision, a fresh request ID, and no
`preview` flag. The five IDs below are reserved for this recipe in the
fresh starter.

```json
[
  {"op": "entity.create", "id": "00000000000000000000000000000065", "name": "Jump barrier"},
  {"op": "component.set", "id": "00000000000000000000000000000065", "type": "Transform", "value": {"position": [0, 0.225, 0], "rotation": [0, 0, 0, 1], "scale": [1.8, 0.45, 0.35]}},
  {"op": "component.set", "id": "00000000000000000000000000000065", "type": "MeshRenderer", "value": {"primitive": "box", "visible": true, "albedo": [0.88, 0.22, 0.04]}},
  {"op": "component.set", "id": "00000000000000000000000000000065", "type": "BoxCollider", "value": {"half_extents": [0.5, 0.5, 0.5], "motion": "static", "mass": 10, "friction": 0.5, "restitution": 0}},
  {"op": "entity.create", "id": "00000000000000000000000000000066", "name": "Finish gate, left"},
  {"op": "component.set", "id": "00000000000000000000000000000066", "type": "Transform", "value": {"position": [-1.02, 0.85, -2.5], "rotation": [0, 0, 0, 1], "scale": [0.14, 1.7, 0.14]}},
  {"op": "component.set", "id": "00000000000000000000000000000066", "type": "MeshRenderer", "value": {"primitive": "box", "visible": true, "albedo": [0.1, 0.8, 0.25]}},
  {"op": "entity.create", "id": "00000000000000000000000000000067", "name": "Finish gate, right"},
  {"op": "component.set", "id": "00000000000000000000000000000067", "type": "Transform", "value": {"position": [1.02, 0.85, -2.5], "rotation": [0, 0, 0, 1], "scale": [0.14, 1.7, 0.14]}},
  {"op": "component.set", "id": "00000000000000000000000000000067", "type": "MeshRenderer", "value": {"primitive": "box", "visible": true, "albedo": [0.1, 0.8, 0.25]}},
  {"op": "entity.create", "id": "00000000000000000000000000000068", "name": "Finish gate, top"},
  {"op": "component.set", "id": "00000000000000000000000000000068", "type": "Transform", "value": {"position": [0, 1.77, -2.5], "rotation": [0, 0, 0, 1], "scale": [2.18, 0.14, 0.14]}},
  {"op": "component.set", "id": "00000000000000000000000000000068", "type": "MeshRenderer", "value": {"primitive": "box", "visible": true, "albedo": [0.1, 0.8, 0.25]}},
  {"op": "entity.create", "id": "00000000000000000000000000000069", "name": "Finish pad"},
  {"op": "component.set", "id": "00000000000000000000000000000069", "type": "Transform", "value": {"position": [0, 0.06, -3], "rotation": [0, 0, 0, 1], "scale": [1.8, 0.12, 1]}},
  {"op": "component.set", "id": "00000000000000000000000000000069", "type": "MeshRenderer", "value": {"primitive": "box", "visible": true, "albedo": [0.1, 0.8, 0.25]}},
  {"op": "component.set", "id": "00000000000000000000000000000069", "type": "BoxCollider", "value": {"half_extents": [0.5, 0.5, 0.5], "motion": "static", "mass": 10, "friction": 0.5, "restitution": 0}}
]
```

Through `poima_call`, read `project.verification.read` with the advertised
profile name and the project-relative manifest filename. Use that suite's
hash as `expected_sha256` in `project.verification.write` through
`poima_checks`. Use the following complete JSON document as `text`.
Authorize the gameplay check edit when the client asks.

```json
{
  "format": "poima.game-verification",
  "version": 1,
  "groups": [
    {"name": "Walking alone hits the barrier", "sequence": [
      {"step": {"ticks": 40}},
      {"step": {"ticks": 38, "inputs": [{"entity": "00000000000000000000000000000002", "move": [0, 1]}]}},
      {"expect": {"label": "Barrier stops forward progress", "method": "runtime.entity", "params": {"id": "00000000000000000000000000000002"}, "path": "/world_matrix/14", "between": [0.35, 0.75]}}
    ]},
    {"name": "Jump and cross the finish gate", "sequence": [
      {"step": {"ticks": 40}},
      {"step": {"ticks": 13, "inputs": [{"entity": "00000000000000000000000000000002", "move": [0, 1]}]}},
      {"step": {"ticks": 8, "inputs": [{"entity": "00000000000000000000000000000002", "move": [0, 1], "jump": true}]}},
      {"expect": {"label": "Player rises above the barrier", "method": "runtime.entity", "params": {"id": "00000000000000000000000000000002"}, "path": "/world_matrix/13", "between": [0.42, 0.82]}},
      {"step": {"ticks": 53, "inputs": [{"entity": "00000000000000000000000000000002", "move": [0, 1]}]}},
      {"expect": {"label": "Player crosses the finish gate on the ground", "method": "runtime.entity", "params": {"id": "00000000000000000000000000000002"}, "path": "/world_matrix/14", "between": [-3.13, -2.73]}},
      {"expect": {"label": "Player has landed", "method": "runtime.entity", "params": {"id": "00000000000000000000000000000002"}, "path": "/world_matrix/13", "between": [0.07, 0.16]}},
      {"expect": {"label": "Player stays between the gate posts", "method": "runtime.entity", "params": {"id": "00000000000000000000000000000002"}, "path": "/world_matrix/12", "between": [-0.3, 0.3]}},
      {"expect": {"label": "Finish pad is solid under the arrival point", "method": "runtime.raycast", "params": {"origin": [0, 0.43, -2.93], "direction": [0, -1, 0], "distance": 0.45, "ignore": ["00000000000000000000000000000002"]}, "path": "/hit/entity", "equals": "00000000000000000000000000000069"}}
    ]}
  ]
}
```

Submit `development.candidate` through `poima_build` using the saved
suite's hash and the same project selector. With the shipped Windows
runtime and the compiler-free profile, the approved job exports and checks
the native scene without compiling the starter's C#. Poll
`development.inspect` and read `result.passed`. The first group shows
that walking straight stops short. The second group jumps, lands on the
finish pad and finds that exact collider under the arrival point. Use
**Play** for the human run and **Keep tested build** to retain a passing
candidate. [Check and keep the playable build](#check-the-playable-build) ·
[Windows and Linux course checks](evidence/m2-compiler-free-starter-course.md).

## Show a finish message when the player reaches the pad

Start with the saved [jump-and-finish course](#add-a-jump-and-finish-course-without-a-compiler).
Ask `poima_discover` for the `ui.element.set` mutation before editing.

```json
{"view": "mutation", "operation": "ui.element.set", "variant": "label"}
```

When the tool input schema omits `variant`, leave that field out of the request.
Look under the label alternative in the returned element schema for
`properties.goal`. If the owner does not advertise it, keep the physical
finish pad and its existing checks. A guide or newer client cannot enable
a field that the running owner does not support.

Preview this additional operation with `world.transact` against the
current revision. After approval, commit it using a fresh request ID.
The goal box encloses the center of the finish pad at the player's feet.
The label starts hidden, appears on the first committed tick inside the
box, and stays visible for that play session. The scene needs no
compiled gameplay module.

```json
{
  "op": "ui.element.set",
  "id": "0000000000000000000000000000006a",
  "element": {
    "parent": null,
    "name": "Finish message",
    "kind": "label",
    "text": "Course complete!",
    "action": null,
    "visible": false,
    "enabled": true,
    "goal": {"min": [-0.7, 0.04, -3.48], "max": [0.7, 0.32, -2.7]}
  }
}
```

Add the `blocked` expectations below at the end of **Walking alone hits
the barrier**, and the `arrival` expectations at the end of **Jump and
cross the finish gate**. Discover `runtime.ui.inspect` with
`{"view":"method","name":"runtime.ui.inspect"}`. If a schema alternative advertises `id`,
pass the finish label ID as shown. The focused response returns just that
label at `/elements/0`, even when another HUD label sorts before it.

On an older goal-capable host without `id`, use empty `params` for these
checks only when `world.ui.list` confirms the finish label is the entire
UI. Keep the ID assertion. If the scene has other UI elements, keep the
physical course checks until the runtime supports focused UI inspection.

```json
{
  "blocked": [
    {"expect": {"label": "This is the finish message", "method": "runtime.ui.inspect", "params": {"id": "0000000000000000000000000000006a"}, "path": "/elements/0/id", "equals": "0000000000000000000000000000006a"}},
    {"expect": {"label": "The barrier run keeps the finish message hidden", "method": "runtime.ui.inspect", "params": {"id": "0000000000000000000000000000006a"}, "path": "/elements/0/effective_visible", "equals": false}}
  ],
  "arrival": [
    {"expect": {"label": "This is the finish message", "method": "runtime.ui.inspect", "params": {"id": "0000000000000000000000000000006a"}, "path": "/elements/0/id", "equals": "0000000000000000000000000000006a"}},
    {"expect": {"label": "Reaching the pad shows the finish message", "method": "runtime.ui.inspect", "params": {"id": "0000000000000000000000000000006a"}, "path": "/elements/0/effective_visible", "equals": true}},
    {"expect": {"label": "The finish message gives feedback", "method": "runtime.ui.inspect", "params": {"id": "0000000000000000000000000000006a"}, "path": "/elements/0/text", "equals": "Course complete!"}}
  ]
}
```

Save the updated suite with its current SHA-256 guard and run the
playable-build check again. Export with a runtime that supports the goal
field and native game UI. The checks observe the logical UI. Play the
export separately to inspect the visible message.
[Native goal label behavior](GAME_UI.md#show-a-goal-message-without-gameplay-code)

The course regression reads the exact edit and checks above and sends them
over stdio MCP. Pass a matching CMake-generated `runtime.json` with
`--runtime-descriptor` for authored-world checks. Pass `--runtime` for a matching
game-UI-enabled distribution to run the same saved suite from its standalone
exported executable.
Add `--verify-completed-save` to replay the successful arrival in the
relocated export, save it to an isolated external root, then restore it
in a fresh native process. This check uses stable UI IDs and compares the
restored HUD, controller, and camera observations with the saved tick.
[Windows course save evidence](evidence/m2-windows-goal-course-save-637.md)
On hosts with focused inspection, the regression places the instruction
before the finish label and checks both stable IDs when the transition is
available. Pass `--require-instruction-transition` when qualifying the
instruction transition itself. The check fails before editing the course
if the host does not advertise the field.
Pass `--legacy` with an older host that lacks goals to check discovery on
an unchanged starter. [Course regression](../tests/creator_goal_course.py) ·
[Native MCP goal course evidence](evidence/m2-compiler-free-goal-course.md)

## Retire the active instruction on completion

On a host that advertises `goal.properties.hide_label` under the label
schema, author the instruction below and set the finish message's
`element.goal.hide_label` to the same stable ID. Preview and commit both
edits in one `world.transact`. The active instruction and finish message
then change visibility together at the arrival tick. On an older host,
keep the original finish-label example until the field is advertised.

```json
{
  "op": "ui.element.set",
  "id": "00000000000000000000000000000001",
  "element": {
    "parent": null,
    "name": "Course instruction",
    "kind": "label",
    "text": "Jump the barrier",
    "action": null,
    "visible": true,
    "enabled": true
  }
}
```

Keep the finish-message checks and add these checks for the instruction
at the same committed ticks.

```json
{
  "blocked": [
    {"expect": {"label": "The obstacle still needs a jump", "method": "runtime.ui.inspect", "params": {"id": "00000000000000000000000000000001"}, "path": "/elements/0/effective_visible", "equals": true}}
  ],
  "arrival": [
    {"expect": {"label": "The completed course retires the jump instruction", "method": "runtime.ui.inspect", "params": {"id": "00000000000000000000000000000001"}, "path": "/elements/0/effective_visible", "equals": false}}
  ]
}
```

[Objective transition and save behavior](GAME_UI.md#replace-the-active-instruction-when-a-goal-completes)

## Make a prop complete an objective without a compiler

For a switch, bell, or other prop, use a hidden
[`use_goal` label](GAME_UI.md#reveal-a-goal-label-when-the-player-uses-a-prop).
Discover the label variant of `ui.element.set` and confirm it advertises
`use_goal`. The target is the stable ID of the prop's collider entity.
Use a reachable collider directly ahead of the player to establish a
positive check, then add a nearer blocker and verify that the same Use
press leaves the label hidden. Use `runtime.ui.inspect` with the stable
label ID to assert the outcome in both cases.

## Bake localized indoor lighting

From an authoring-enabled Windows install, use `poima-room-bake.cmd` beside
`poima.exe` and follow the offline `lighting/README.md`. Select the lighting environment, the static boxes or meshes that contribute
light, and the point lights or spotlights to bake. Use `--mesh-occluder` for
geometry that should only block light.
The command reads a saved world and emits a `world.transact` request with the
saved revision. Review the new volume bounds and submit the request through
the current world owner. If the revision changes, bake again from the latest
saved world. The bundled two-zone example can run in a separate starter
project without modifying the creator's game.

## Resolve control prompts from a saved profile

When the creator asks which button performs an action, resolve it from the
saved input profile selected for that question. For the project's default,
call `project.inspect` with the configured development profile and the
project manifest relative to that profile's project root. Pass the returned
`input_profile` path directly to `input.inspect`. This also works when the
entry world lives in a subdirectory or the project has moved. An explicit
relative path passed to `input.inspect` resolves beside the entry world.
If the creator asks about another saved profile, use its path.

Call these through `poima_call`, substituting the path returned for this project:

```json
{"method":"input.inspect","params":{"path":"<input_profile from project.inspect>","read_only":true}}
{"method":"input.describe","params":{}}
```

Read `profile` from the inspection only when `persisted` is true. Keep its
`revision` and `content_hash` with the answer. An unpersisted inspection
returns engine defaults in place of file contents. Ask for the saved path
if the profile was never written.

1. For a legacy action such as `use` or `jump`, read
   `profile.bindings[action]`. For a named action, read
   `profile.actions[action]` and any `profile.chords[action]` row. Each
   single control and each chord are separate alternatives.
2. Match every control ID to the exact `id` in `input.describe.controls`.
   Use the returned `label` and `device`. Join keys within a chord with
   **+** and present alternatives with **or**. A keyboard chord requires
   all its keys held together. Offer the relevant alternatives for the
   creator's requested device.
3. If the action exists and there are no alternatives for the requested
   device, report no digital binding for that device. Analog movement can
   still be available. If the action is absent from both `bindings` and
   `actions`, say the profile has no such action. If a control ID cannot
   be matched, report the missing ID.

For example, saved Use bindings `key.f`, `gamepad.east` and `mouse.3`
resolve to **F**, **East face button**, or **Right mouse button**. A named
Reload action can resolve to **Mouse button 4** or **Left Ctrl + R**.
The catalog gives physical keyboard positions and generic gamepad labels.
Device-specific glyphs and availability depend on the actual hardware.
This lookup covers digital action bindings. Analog stick roles and mouse
look are separate profile settings.

Describe these as bindings in the saved revision. A running player can
have built-in defaults or an earlier frozen snapshot, and replay consumes
semantic actions without applying physical bindings. When the active owner
exposes the applied profile, match its revision and content hash to the
saved read before calling those bindings active. Otherwise label the answer
as saved bindings. A saved lookup works without a compiler or a running player.
[Input profiles](INPUT_PROFILES.md) · [Named actions and chords](INPUT_ACTIONS.md)

## Choose and place an asset

List the project's cooked assets before importing another copy. Discover
`asset.catalog` with `poima_discover`, for example
`{"view":"method","name":"asset.catalog"}`. Call the native method through
`poima_call` with `{"method":"asset.catalog","params":{"kind":"model","limit":16}}`.
Use `model`, `image`, or `audio` to narrow the list. When discovery advertises
`name`, pass a literal part of the saved display label. Matching ignores ASCII
case and compares non-ASCII bytes exactly. Entries with no label remain
available through an unfiltered list. On earlier owners, leave out `name` and
compare the returned labels yourself.

Pass `next_after` back as `after` with the same filters until it is null.
A label can identify several choices. Use the full cooked `asset` ID for
selection, and ask the creator which one when the options are ambiguous.
Catalog rows list candidates. Before placement, run `asset.inspect` for a
model, `asset.image.inspect` for an image, or `asset.audio.inspect` for audio.
These calls verify the cooked asset and expose its usable details.

If the project has no suitable asset, ask the creator to stop Play, choose
**Import assets…** in the workspace, and select a local file they want to use. Then refresh the
catalog from its first page. With an explicitly supplied source, the agent
can also use `asset.import` for GLB, glTF or supported FBX, `asset.image.import`
for PNG or JPEG with a declared `color_space`, or `asset.audio.import` for a
supported WAV. Discover each exact schema first. Relative source paths resolve
from the world file's folder. For a model, when the schema offers
`expected_model_sha256`, get the source hash from `asset.source.inspect`
and pass it to the import. The source hash guards the import. The returned
cooked `asset` ID is the identity to inspect and place.

For a model, discover the `asset.instantiate` mutation and include it in
`world.transact` with a new entity ID, a stable request ID and the current
authored revision. Use the exact cooked ID you inspected as `asset`. Inspect
the result and use `world.asset.references` when available to confirm the
authored references resolve to that ID. For an image or audio clip, discover
the target material slot or audio emitter component before assigning the
cooked ID. A cooked model can reopen after its original import file is moved
if the editable project retains its cooked asset store.

## Use the optional AI and weather sources

Use [the guarded package install](#install-built-in-gameplay-source) to add
`poima.ai` or `poima.weather` through the project's tools. The
authoring-enabled Windows package also includes shell-accessible source in
`authoring-sources/ai` and `authoring-sources/weather` beside `poima.exe`.
For manual installation, copy the top-level `.cs` files into the
corresponding `gameplay-src/ai` or `gameplay-src/weather` directory.
The starter's SDK-style `Game.csproj` automatically compiles those
files. Projects that list their C# inputs explicitly need to add them.
Store changing clocks and NPC progress in the game's native-owned state.
For fixed configuration, declare immutable helpers such as
`WeatherSchedule` and `DailyRoutine` as `static readonly` fields.

Use `poima_reference` to read the API section you need.

| Guide | Start with section | Installed file |
|---|---|---|
| `ai-gameplay` | Daily routines | `authoring-sources/ai/README.md` |
| `ai-behavior-tree` | Define and step a tree | `authoring-sources/ai/BEHAVIOR_TREE.md` |
| `ai-water-crossing` | Full guide for sampling candidate routes | `authoring-sources/ai/WATER_CROSSING.md` |
| `weather-cycle` | Sample a day and its weather | `reference/WEATHER_CYCLE.md` |
| `navigation` | Bind a world | `reference/NAVIGATION.md` |

For compiled navigation, read **Query from compiled gameplay** in
`navigation`. To stage wind, read **Commit horizontal wind** in
`weather-cycle`. Follow `next_line` with the same guide and section.
Check the live owner and target runtime before using an engine service.
Native navigation requires a navigation-enabled runtime and a compatible
baked binding. C# route queries use `INavigationGame`. Games assessing water
along those routes also declare `IWaterSampleGame` and reserve enough of the
64 water reads shared by gameplay each tick. C# wind staging
uses `IWeatherWindGame` and a runtime with `weather_wind_v1`. The
weather schedule and AI decision helpers can run as ordinary C# code.

## Write compiled C# gameplay

In a new packaged creator project, start by editing `gameplay-src/Game.cs`.
The starter uses `gameplay-src/Game.csproj` and entry type
`ProjectGameplay.Game`. It counts presses of the Use action after
publication and adoption. The controller already handles movement and aim.

With a configured creator profile, read a C# source file through
`poima_call`. Use the current profile and the manifest path relative to that
profile. The source path is relative to the project directory.

```json
{
  "method": "project.source.read",
  "params": {
    "profile": "creator",
    "project": "project.poimaproject",
    "path": "gameplay-src/Game.cs"
  }
}
```

Use `project.source.write` through the separately approved `poima_source`
tool. Pass the same selectors, the replacement `text` and
`expected_sha256` from the read. A missing file returns `exists: false`
and `sha256: null`. Pass a null guard to create a file in an existing source
directory. A write whose bytes already match returns `changed: false`.
A stale hash on a different edit returns `-32009`. Read the current file
before reconciling that change.

The service accepts up to 128 KiB of UTF-8 per `.cs` file under
`gameplay-src/` in the open project. File writes complete atomically.
Wait for running development jobs to finish before changing files through
this service. Keep external file edits coordinated with the shared owner.
Compile and attach the written source through the normal publish flow.

In a project without starter source, create a C# project under its source
tree. The installed publisher supplies `PoimaAuthoringRoot` from the
selected pack. This import works when the project and preview move to
different folders.

```xml
<Project Sdk="Microsoft.NET.Sdk">
  <Import Project="$(PoimaAuthoringRoot)/build/Poima.Gameplay.props" />
  <PropertyGroup><AssemblyName>Example.Game</AssemblyName></PropertyGroup>
</Project>
```

For direct builds outside the publisher, set `PoimaAuthoringRoot` to the
installed preview's `authoring` directory before running `dotnet build`.

```csharp
using System.Runtime.InteropServices;
using Poima;

namespace Example;

[StructLayout(LayoutKind.Sequential)]
public struct State
{
    public int Ticks;
}

[GameModule("example.game")]
public sealed class Game : Poima.Game<State>
{
    public override void Initialize(ref State state) => state = default;
    public override void Tick(ref State state, GameContext context) => ++state.Ticks;
}
```

Keep mutable gameplay values in the state struct so the engine can inspect,
save and restore them. In a tick, `context.Pressed(player, GameAction.Use)`
reads the current press edge. Read a position with
`context.Get(player).Transform.Position`. This returns a vector with
`double` coordinates `X`, `Y` and `Z`. For an existing native HUD label, use
`context.SetUi(UiId.Parse(labelId), text: "Power on")` when its text changes.
See the [compiled gameplay API](MANAGED_GAMEPLAY.md#write-gameplay) and
[native UI guide](GAME_UI.md) for more operations.

For a first-person Use interaction, cast along the authored camera and
compare the hit's entity with the exact ID of your interactive collider.
Pass the controller ID in the ignore set. Call this during `Tick` after a
Use press, then use the result to update integer game state and the HUD.

```csharp
var view = context.Get(camera).Transform;
ReadOnlySpan<EntityId> ignore = stackalloc EntityId[] { player };
var hit = context.Raycast(view.Position, view.Forward, 2.5, ignore);
if (hit is RayHit surface && surface.Entity == valve)
{
    state.PowerOn = 1;
    context.SetUi(UiId.Parse(labelId), text: "Power on");
}
```

This example uses `System` for `ReadOnlySpan`. Use actual authored IDs for
the player, camera, valve and HUD. A game with a proximity interaction can
compare the player's world position with the interactive prop instead. A
focused pickup and handoff recipe uses the same aim ray for prompts,
saved carry state and a physical parcel at the receiving counter.
Use `poima_reference` with guide `focused-interaction` and section
**Build a pickup and handoff**, or open
`authoring-sources/interaction/README.md` in the Windows installation.

## Install built-in gameplay source

Call `project.package.list` through `poima_call` to find the source packages
in the installed engine. Each result gives the package ID, destination
and source SHA-256. Read the project's manifest hash and revision with
`project.inspect` using the configured profile. Then call
`project.package.install` through `poima_source` with the same `profile` and
`project`, the selected ID as `package`, and the three guards
`expected_package_sha256`, `expected_project_sha256` and `expected_revision`.

| Package | Installed source | Use |
|---|---|---|
| `poima.animation` | `gameplay-src/GripWeightMotion.cs` | Drive a static grip layer with [interruptible weight motion](../packages/animation/README.md). |
| `poima.cinematic_camera` | `gameplay-src/CinematicCameraPath.cs` | Sample a fixed-tick camera path with `Poima.Camera.CinematicCameraPath` and apply it using the [camera pose service](CAMERA_POSES.md). |
| `poima.ai` | `gameplay-src/ai/` | NPC decisions, daily routines, perception and local steering. |
| `poima.weather` | `gameplay-src/weather/` | Deterministic weather, solar time and rain integration. |
| `poima.interaction` | `gameplay-src/interaction/` | Focused Use, pickup and handoff. Guide: `focused-interaction`. |

A project created with gameplay source has a C# project that includes the
installed files. AI, weather and interaction each install as a directory. Their catalog
entries list each filename, byte count and SHA-256 under `files`. The
package digest identifies that complete inventory. Keep the returned
package identity, digest and destination in the job's evidence.

An exact matching file or directory is already installed, including a
matching manual copy. Retrying it returns `changed: false`, including
after the scene revision advances. An incomplete directory, extra file
or edited source causes a conflict and preserves the destination. Read
individual files with `project.source.read` before reconciling changes.
A new installation requires current project and package guards. Use
[publish and attach](#publish-and-attach) to compile the sources, and
keep them in the project's next checkpoint.

From a terminal, run `poima project package list` and `poima project inspect`
first. Supply the same four install fields, excluding the agent's profile and
project selectors, in a JSON file. Run this path with the project closed.

```sh
poima project package install project.poimaproject --request package-install.json
```

Use the owned service for an open project. The install copies source
compiled into the selected engine build. It makes no dependency resolution
or network requests.

To check the native CLI, run
`python3 tests/source_package_install.py <poima> --output <new-directory>`.
The test races package installs, compares the resulting source inventories
against independent installs, and checks guarded retries and creator edits.

[Installed source package checks](evidence/m2-installed-animation-source-498.md) ·
[Windows 0.0.586 MCP qualification](evidence/m2-windows-586-source-package-mcp.md)

## Publish and attach

Use `poima_call` to inspect `development.profiles`. With the creator's
automatic profile, select `creator` and confirm it reports `publish: true`.
The profile's project root is the open project directory. For a compiler-free
profile or an empty profile list, see [Check the playable build](#check-the-playable-build). In a trusted Codex project, **Allow gameplay builds in this
session** authorizes the configured build tools and artifact attachment for
that connection. A typical request to `poima_build` is:

```json
{
  "method": "development.publish",
  "params": {
    "profile": "creator",
    "project": "gameplay-src/Game.csproj",
    "type": "ProjectGameplay.Game",
    "output": "playable-1",
    "request_id": "6e7c208ab2df4ebc8aa4c09c56984900"
  }
}
```

Use a fresh lowercase 32-hex request ID and a new output directory for each
new build. Use the actual fully qualified game type if you wrote your own
module. Poll `development.inspect` with the returned `job_id` until it
reaches a terminal state. For failures, ask for output or compiler diagnostics
and correct the source. For success, retain `result.descriptor_sha256`.

Call `project.inspect` with `profile` and the project-relative manifest
filename to obtain `manifest_sha256`. Submit `project.gameplay.adopt` through
`poima_build` with the same project selector, a fresh `request_id`, and the
descriptor path relative to the output root, such as
`playable-1/native-gameplay.json`. Set `expected_project_sha256` and
`expected_artifact_sha256` to the two hashes you observed. Use **Play** to
try the attached game. Build and adoption approvals authorize running the
project's selected tools.

## Check the playable build

For a sound cue, check its logical voice with `runtime.audio.voices` after
the intended step or input. Check the expected emitter or clip, then listen
separately when the brief calls for audible feedback.
[Verify logical sound feedback](GAME_VERIFICATION.md#check-logical-sound-feedback)

Call `development.profiles` through `poima_call` with empty `params`. Inspect
the current project's `creator` entry for `verification_suite` and `candidate`.

- With `precompiled_only: true`, check scene edits, native controls and any
  compatible gameplay already attached to the project. A starter with only
  C# source has no compiled game module to test. To test new C# behavior, use
  **Set up gameplay builds**, then **Reopen with build tools** when tools
  are ready. Reconnect and check the new profile before publishing.
- With the full tools profile, [publish and attach](#publish-and-attach) any
  new C# behavior before checking the playable build. Use the checks
  flow below when `verification_suite` and `candidate` are available.
- On the original 0.0.505 preview, **Create without build tools** can leave
  the profile list empty. Ask the creator to stop Play and **Export build**,
  then save the suite separately and run the verifier inside the exported
  bundle. This path needs no profile or compiler.

  ```powershell
  .\Export\runtime\bin\poima.exe game verify .\Export\game.json --suite .\game.verify.json --report .\export.checks.json
  ```

  Use the actual export path and a new report path outside the bundle.
  Record the verdict and bundle and suite hashes. This command writes the
  report separately from Creator's verified build history.

For a profile that supports suite editing and candidates, read
`project.verification.read` through `poima_call` with `profile` and the
project-relative manifest as `project`. Call `project.verification.write`
through `poima_checks` with the same selectors, the suite JSON as `text`,
and the digest from the read as `expected_sha256`. Use null for a new suite.
Use the game's normal input and include an expected success and a failure
or boundary case from the brief. In Codex, use **Allow gameplay check edits
in this session** for suite writes and **Allow gameplay builds in this session**
for candidate jobs.

Run `development.candidate` through `poima_build` with the same profile and
project, a fresh lowercase 32-hex `request_id`, and the saved suite digest
as `expected_suite_sha256`. Poll `development.inspect` with the returned
`job_id`. Keep the report for the exact export. When the completed result
has `passed: true`, call `project.candidate.retain` through `poima_build`
with that profile, project and job ID. See [suite format and result fields](GAME_VERIFICATION.md#run-and-inspect).
Use **View playtest results** to inspect the named checks.

The revision and short build ID beside **Play verified build** identify the
retained build, including after a later playtest fails or you reopen Poima.
To edit a passing version, restore it as a copy. **Build history** lets you
choose an earlier retained version. The workspace shows the restored
revision before you open the editable copy.
[Windows recovery and build identity results](evidence/m2-windows-creator-recovery-build-identity.md)

For a failed Use check, see [Diagnose a failed first interaction](#diagnose-a-failed-first-interaction).

## Diagnose a failed first interaction

Start with the game's intended Use rule and the tick from **View playtest
results**. Ask whether the target should work from spawn or after moving and
aiming. Read the actual reach, aim origin and ignored colliders from the game
or its approved brief. Keep the failed verdict and its input sequence.

For a camera-centred collider interaction, inspect the committed aim pose
and run two named checks with the same origin and direction at the failing
tick. Use the game's declared range for the first ray and a longer diagnostic
ray that reaches the target. If the long ray finds the intended collider
beyond the declared range, check whether the route requires approaching it.
If a different collider is first, inspect that entity before changing the
range or moving the target. If the longer ray also misses, check the aim,
target's collider and ignore list. The
[verification recipe](GAME_VERIFICATION.md#diagnose-a-failed-use-check)
shows the exact ray observations to record.

For an intended immediate Use at spawn, use the
[spawn affordance check](../examples/spawn-affordance/README.md) as a second
read of the authored view and first collider before acting. Then replay the
game's Use input and check the intended state change or feedback. Physics
queries report collider hits. The game decides what can be used, what counts
as success, and what the player sees or hears.

For the full authoring and runtime reference, see the engine documentation.
[Poima documentation](https://github.com/OvershockStudios/poimaengine/tree/main/docs)
