# Task playbooks

Choose the result you want and open its guide for prerequisites and completion
checks. Run the examples from the repository root. Discover the installed
build’s capabilities and [focused schemas](WORLD_SERVICE.md) before making
changes. Check the installed engine, [authoring contract](AUTHORING_API_COMPATIBILITY.md),
gameplay service prefix and features, cooked asset formats and renderer against
the guide’s prerequisites and evidence.

## Choose a discipline

Use [quality observation](QUALITY_OBSERVATION.md) to define expected behavior,
record correlated evidence and choose an impossibility check.

| To work on | Open |
| --- | --- |
| Brief, intended player experience and creator decisions | [Game brief interview](GAME_BRIEF.md) |
| Rig import, retargeting, physical rigs, IK or planted feet | [Characters and animation](playbooks/character.md) |
| Grip, blocked reach, viewmodel or third-person motion | [Character motion review](playbooks/character-motion.md) |
| Cues, mixing, reverb, doorways or early reflections | [Audio](playbooks/audio.md) |
| Player input, camera, combat, NPCs, saves or settings menus | [Gameplay and UI](playbooks/gameplay.md) |
| Lighting, shadows, materials, particles or surface marks | [Rendering and effects](playbooks/rendering.md) |
| Terrain, snow, foliage, placement, atmosphere or weather | [Terrain and weather](playbooks/terrain-weather.md) |
| Buoyancy, currents, reservoirs, spray, spillways or foam | [Water](playbooks/water.md) |
| Native timing, frame hitches, memory or sustained play | [Performance](playbooks/performance.md) |

## Start with a complete example

The game examples use small fixtures with scripted input and renderer readbacks.
Physical device behavior and game-scale performance require separate checks.

- [Guarded scene edits, compiled components, publication or export](playbooks/projects.md#start-with-a-complete-example)
- [Playable games, NPCs, interactions and player settings](playbooks/gameplay.md#start-with-a-complete-example)
- [Imported characters, locomotion and physical takeover](playbooks/character.md#start-with-a-complete-example)
- [Rendered blockout, sky lighting and fog](playbooks/rendering.md#start-with-a-complete-example)
- [Performance Yard, checkpoint reliability and memory sampling](playbooks/performance.md#start-with-a-complete-example)

## Continue an existing project

Supply the project, entity IDs, revisions and assets required by the guide.
For guarded iteration, asset references, native player sessions and export,
start with [project workflows](playbooks/projects.md#continue-an-existing-project).
For native jobs and profiling, open [performance workflows](playbooks/performance.md#continue-an-existing-project).
For a change to one game system, [choose its discipline](#choose-a-discipline).
The [coverage inventory](DOCUMENTATION_COVERAGE.md) tracks manual, reference,
task and human workflow coverage.

## Compose and recover

Read the [authoring-core contract](AUTHORING_API_COMPATIBILITY.md) and
[deliberate recovery rules](PYTHON_CLIENT.md#failure-and-deliberate-recovery)
before handling stale edits or unknown outcomes. Retain the original request
and receipt when recovering an interrupted mutation. A successful command
acknowledgement is not always completion of a background operation.

Longer workflows should compose these guides and verify both semantic state
and the relevant image, sound or gameplay outcome. Future terrain, FPS and
other capability plans are in the [roadmap](ROADMAP.md); they are not runnable
instructions. Codex and Claude skills will serve as compact entry points to
qualified workflows under the [documentation standard](DOCUMENTATION.md).

## Review character motion

[Character motion review](playbooks/character-motion.md) covers static poses,
normal-speed playback, contact and recovery.

### First person

[First-person pose and action checks](playbooks/character-motion.md#first-person).

#### Review a grip through an interrupted action

[Record and review interrupted grip motion](playbooks/character-motion.md#review-a-grip-through-an-interrupted-action).

#### Review a blocked reach

[Record and review a blocked reach](playbooks/character-motion.md#review-a-blocked-reach).

### Third person

[Third-person weight shift, contact and gait checks](playbooks/character-motion.md#third-person).

## Measure native frame cadence

[Record native frame intervals and process-memory samples](playbooks/frame-cadence.md).

## Change a running material

[Apply a guarded scalar material edit and verify its save](playbooks/live-material.md).

### Review player-camera framing from sampled vertices

`scripts/review_camera_framing.py samples.json --output report.json` checks
labeled world-space points against the actual perspective camera at each
sampled tick. Supply `format: "poima.camera-framing.samples.v1"` and a
`samples` array. Each sample has a unique integer `tick`, nonempty `phase`,
column-major rigid `camera_world` matrix, `lens` (`vertical_fov_degrees`,
`aspect`, `near`, `far`), and `groups`, an object mapping labels to nonempty
arrays of world-space `[x,y,z]` points. Use the effective player or viewmodel
lens and same-boundary camera and deformed vertex observations; retain their
native request, response, session and revision identities separately. For
example:

```json
{"format":"poima.camera-framing.samples.v1","samples":[{"tick":1,"phase":"draw","camera_world":[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1],"lens":{"vertical_fov_degrees":60,"aspect":1.7777777778,"near":0.02,"far":100},"groups":{"hand":[[0,0,-1]]}}]}
```

The report counts points outside each plane and the fraction inside all
planes for each group and phase-labeled tick. Plane counts overlap. Point
coverage is not pixel coverage: triangles can cross a plane when their
vertices do not all lie inside, and sampling density affects the fraction.
Frustum inclusion does not establish visibility through other geometry,
backface culling or material transparency. Inspect matching native rendered
frames and normal-speed action separately, and check sampling and observation
identity before comparing takes.
