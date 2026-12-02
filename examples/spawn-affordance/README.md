# Check the first interaction at spawn

Use this check when a camera-centred interaction should work immediately from
the authored spawn. It measures one selected point and two native collider
rays at tick zero. A simulation-enabled CLI and the repository Python client
are enough. To inspect a game that needs walking or aiming first, use the
reported failures to decide which setup the playtest needs.

Find the target collider's entity ID using
[entity queries](../../docs/WORLD_SERVICE.md#operations). Choose a sample point
inside that collider. The example defaults to the entity's local origin.
Supply the aspect ratio of the intended viewport and the range from the game's
Use code. Set `TARGET` to the selected collider ID. For an authored project with a Camera and CharacterController:

```sh
python3 examples/spawn-affordance/check.py /path/to/poima \
  --project /path/to/project.poimaproject --target "$TARGET" \
  --aspect 1.7777777777777777 --reach 2.5
```

The example runs project inspection, then starts a dedicated
`world --project` owner pinned to the inspected revision. For live method
schemas, use these focused requests on a supporting owner:

```json
{"jsonrpc":"2.0","id":1,"method":"world.describe","params":{"view":"method","name":"entity.get"}}
{"jsonrpc":"2.0","id":2,"method":"world.describe","params":{"view":"method","name":"runtime.camera_pose"}}
{"jsonrpc":"2.0","id":3,"method":"world.describe","params":{"view":"method","name":"runtime.entity"}}
{"jsonrpc":"2.0","id":4,"method":"world.describe","params":{"view":"method","name":"runtime.raycast"}}
```

The authored Camera supplies the vertical field of view and clip distances.
The committed base pose accounts for the camera's parent transform. The
example projects the selected target point and reports both first hits with
the session and tick. Both rays ignore the player capsule, matching the
illustrated camera-centred Use policy.

- **Behind camera or outside the frustum** means the selected point falls
  outside the authored view. Check the evaluated camera pose and the target
  point before moving either entity.
- **Occluded** identifies another collider along the point ray. Inspect that
  ID and decide if it should block interaction.
- **Out of Use range** means the ray toward the point found the intended
  collider beyond the supplied range and the forward ray did not reach it.
- **Forward Use ray missed the target** can occur when the point is in frame.
  A player may need to aim even with a clear path to the object.

A passing result establishes this point's frustum and collision checks at the
unadvanced authored spawn. Check a presented frame separately for appearance.
The render mesh, transparent surfaces and collider coverage can differ.
Camera effects, aspect-dependent presentation, gameplay initialization,
different input filters and interactions from other origins need checks in the
game's actual startup and Use path. Add an input-driven
[playtest](../../docs/GAME_VERIFICATION.md) that observes the intended pickup
or prompt change. Reopen or re-inspect after editing before comparing results.

Run the focused headless fixture on a simulation build:

```sh
python3 tests/spawn_affordance.py /path/to/poima --output /path/to/new-evidence
```
