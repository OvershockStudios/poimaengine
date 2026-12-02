# Cinematic camera paths

Use `Poima.Camera.CinematicCameraPath` from compiled gameplay to drive one
dedicated native camera at fixed ticks. An agent can locate the optional
`poima.cinematic_camera` source in the engine package catalog when its runtime
advertises that entry. Use the [guarded source installer](../../docs/CREATOR_GAMEPLAY.md#install-built-in-gameplay-source)
to copy `CinematicCameraPath.cs` into the project's gameplay source.

## Stage a shot

Create a camera with the final lens settings and place its authored Transform
at the first shot. Leave it unparented for a world-fixed path. Its orientation
sets the frame for all key positions. Position a shot origin near the middle
of a larger region if the track needs more room. A moving parent moves the
entire local path with it. Use a dedicated camera with unit scale and no
physical children so gameplay owns its world-pose channel.

A path has 2–64 keys starting at tick zero. Each key stores a local position
in metres and an XYZW unit quaternion. Local offsets on each axis are bounded
to ±10 m by the native [camera pose service](../../docs/CAMERA_POSES.md).
Author strictly increasing ticks. At 60 Hz, 120 ticks is two seconds.

```csharp
using Poima;
using Poima.Camera;

// Stage this camera at the first composition in the authored scene.
var path = new CinematicCameraPath([
    new(0, CameraPoseOffset.Identity),
    new(120, new CameraPoseOffset(new(0.7, 0.15, -0.5),
        new Quaterniond(0, -0.08715574274765817, 0, 0.9961946980917455)))
]);
```

Declare `ICameraPoseGame` and call `path.Apply(context, camera, pathTick)` from
the game callback. Use a held primitive tick for scrubbing, or compute elapsed
ticks from the shot's saved start. `Sample(tick)` returns the pose without
accessing the runtime. Sampling an earlier tick produces the same value.
Sampling beyond the last key holds the final pose.

Each segment eases in and out. Translation follows the straight segment and
rotation follows the shortest quaternion arc. The camera comes to rest at
every key, including interior keys. Use one segment for a continuous sweep
between two compositions. The helper changes the world camera channel. Lens,
foreground offset, active-camera selection and collision checks use their
existing controls.

## Fly through an interior key

The constructor defaults to `CameraPathMotion.StopAtKeys`. For a shot that
should keep travelling across interior compositions, select
`new CinematicCameraPath(keys, CameraPathMotion.FlyThrough)`. Both modes
use the same authored ticks, exact key poses and end hold.

Fly-through estimates a shared velocity at each interior key from the two
neighboring segments and their durations. The resulting position and
orientation are continuous through the key, with matching incoming and
outgoing velocity. The start and end remain at rest. The mode does not
constrain acceleration across keys or retime segments to constant speed.

Each position axis follows a bounded cubic within its two endpoint values.
An axis stops at its local extremum or across a constant segment. A full
position hold stops all translation. Rotation aligns neighboring quaternion
signs and follows a normalized cubic. It can turn across multiple axes
through a key. Angular velocity stops at a repeated orientation or where
the incoming and outgoing angular directions are at least 90° apart.
Translation and rotation can stop independently. At an exact 180° step,
the rotation branch is selected deterministically. Negating stored unit
quaternions preserves the physical path; an exact key still returns its
authored XYZW values.

The position bound is the local per-axis endpoint box. A curved path can
cross different geometry from the straight segments through the same keys.
Review clearance and composition before substituting it into a shot.

## Update an earlier installed camera source

Read the newer engine's package catalog before choosing a digest. The
original 0.0.501 camera helper used SHA-256
`ca79c4d059a0bbbe492bab6baac9252bc33ca4e8cb720ad67d3817b22f1972c3`.
An install guarded by that previous digest rejects after the package changes.
An install guarded by the newer digest also rejects if the existing file
has different bytes. Both refusals preserve the file.

Use `project.source.read` to retain the current file and its SHA-256.
Obtain the new helper from the matching source revision or from a guarded
install into a separate scratch creator project. When the current file
matches the previous package digest and you want the upgrade, replace it
with `project.source.write` using the exact current file SHA-256. If the
current file contains custom edits, reconcile it against the previous copy
and the newer helper before writing the merged text. Keep those edits in a
project checkpoint and use the current digest as the write guard. A change
between read and write rejects. Build again and verify the existing camera
callback before opting into fly-through.

## Check the shot

Use `runtime.entity` and `runtime.camera_pose` at the same committed tick.
Verify the first, interior and last compositions, and inspect the world forward
vector through the joins. Compare a seek with the same tick from uninterrupted
playback. Test line of sight or clearance separately for the camera and subject.
Render a matched take to judge framing and timing at normal playback speed.

The [Tidebreak fixture](../../tests/fixtures/cinematic_camera/README.md) traces
the actual committed camera across the move through native CoreCLR gameplay.

[Fly-through native pose and velocity verification](../../docs/evidence/m2-cinematic-camera-fly-through.md)
