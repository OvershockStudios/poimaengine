# Cinematic camera fly-through verification

<!-- SPDX-License-Identifier: Apache-2.0 -->

The optional [camera path mode](../../packages/camera/README.md#fly-through-an-interior-key)
was compiled against the installed gameplay SDK and exercised in the
Windows 0.0.501 native runtime through CoreCLR. The eight-key course changes
direction across three axes, has uneven key intervals from 34 to 57 ticks,
touches local position bounds at ±10 m, includes a full pose hold, and
contains an angular reversal with continued translation.

The [fixture](../../tests/cinematic_camera_fly_through.py) retained the
world matrices and camera offset at all 304 consecutive ticks in each
mode. It differentiated those matrices independently of the C# sampler.
Translation uses four-point one-sided differences. Rotation uses the
logarithm of the relative basis in the key's frame before differentiating.
The values below use the engine's 60 Hz fixed clock.

| Measure | Stop at keys | Fly through |
|---|---:|---:|
| Peak sampled speed | 34.3071 m/s | 22.1737 m/s |
| Peak sampled angular speed | 133.7089°/s | 108.6149°/s |
| Key 34 outgoing speed | 0.0040 m/s | 9.2877 m/s |
| Key 34 outgoing angular speed | 0.0168°/s | 28.3233°/s |
| Key 91 outgoing speed | 0.0218 m/s | 10.0326 m/s |
| Key 91 outgoing angular speed | 0.1116°/s | 46.5056°/s |

The fly-through estimates from opposite sides of a key agreed within
`1e-10 m/s` for translation and 0.0044°/s for rotation. The independent
finite differences leave small residuals at poses that come to rest.
At tick 263 the heading reversed and the angular speed was near zero
while the camera retained 12.2129 m/s of estimated translation. The
position component at its local extremum stopped. The held key span kept
the same matrix. Every sampled position stayed in its segment's endpoint
box and every quaternion had unit length within `1e-12`.

Out-of-order comparisons passed at 31 requested ticks, including 24
seeded selections and a seek beyond the endpoint. Negating alternate
input quaternion signs retained the sampled matrices, and six separate
exact half-turn comparisons passed with reversed quaternion signs.
The compiled fixture made 2,127 native request/reply pairs including
scene creation and both takes.

Rebuilding the original Tidebreak consumer against the changed source
reproduced all 269 retained default-mode pose matrices and offsets,
five exact seeks, and the original unchanged input world. The original
editorial sequence and authored assets were left in place. This check
covers native committed pose, velocity estimates and bounded seeking.
It did not render frames or measure presentation cadence.

Build `tests/fixtures/cinematic_camera/Poima.CinematicCameraFixture.csproj`
with the matching gameplay SDK, then run this using native Windows Python
and a new output directory:

```sh
python tests/cinematic_camera_fly_through.py --binary <installed-poima> \
  --bridge <matching-managed-bridge> --hostfxr <runtime-host> \
  --assembly <fixture-dll> --output <new-directory>
```

| Artifact | SHA-256 |
|---|---|
| Windows 0.0.501 executable | `784c5e4a428b18255b8216e0142b39fe430a573ef7ce9725e7bfbadb5446bd72` |
| CoreCLR bridge | `d0578e072b5a9cb9e63600485a9a3b4af5ede351a23cbaa2716710eadca0e113` |
| Compiled fixture | `9022e1baa9c41599b17d65f9d6ed9a22bcd5a8ff63e96bc8dc9ed01562fa8170` |
| Complete measurement report | `4d095c2ab8932efdbcd8b04c8ac55f6751566da8d9f8641a36a66188cf48cbc9` |

## Earlier installed projects

A separate Windows 0.0.501 check seeded two ordinary creator projects via
the earlier native package installer. The configured project owner read
the installed bytes and used the guarded source writer for an explicit
update in the first project. In the second it added a local note, rejected
the stale upgrade guard, and then installed the explicitly reconciled
source with the note intact under the new guard. Both entry worlds,
manifests and starter game files stayed unchanged.

To compare two installed package versions, run
`tests/source_package_install.py <new-binary> --previous-binary <old-binary>`.
It installs the earlier source first, then checks stale package selection and
destination conflict with the newer executable. The test repeats the
destination conflict after a local edit and verifies the exact file bytes.

## Windows 0.0.504 installed creator projects

The exact 0.0.504 Windows executable and a retained 0.0.501 executable
passed all 36 cases in the two-binary package registry fixture. The
0.0.504 package contains 10,131 source bytes. The earlier package holds
3,863 bytes at the same destination.

Two ordinary projects exercised the configured native project owner. A
fresh 0.0.504 starter installed the new package with project, revision and
source hash guards. A second starter first installed the previous
package through 0.0.501. The 0.0.504 owner refused both the stale package
digest and replacement of the previous file with the current package
digest. After a creator edit, it refused both an install and a stale
source write. An explicit write using the current file digest then
installed the reconciled source and retained the timing note. Both
project manifests, authored worlds and starter files remained byte-identical
during installation and upgrade. The two editing owners made 17 exact
request/reply pairs and exited normally.

Each ordinary `gameplay-src/Game.csproj` compiled its installed or reconciled
source with the matched format-v2 authoring pack and .NET SDK 10.0.404.
The fixture's `--project` option authored the test camera and ran both takes
in each disposable creator project. The two
compiled assemblies had different hashes. Their 304 committed pose and
offset samples per mode, velocity measurements, 31 seeks and six half-turn
comparisons agreed exactly. The test made 2,127 native requests per project
and used CoreCLR to run the game. It did not open a window. The manifest and authored
world were unchanged by playback and seeks.

| Artifact | SHA-256 |
|---|---|
| Windows 0.0.504 executable | `51f8b36be6df10407f970f7071d556ddd3f8c292448b0f626d2a08c1516e5dee` |
| Retained Windows 0.0.501 executable | `784c5e4a428b18255b8216e0142b39fe430a573ef7ce9725e7bfbadb5446bd72` |
| 0.0.504 camera source | `aa33ae27ce948b12c0e7e5adcac51a14e5c5f9945676ae90be6eb9f218ced4fb` |
| Format-v2 authoring pack manifest | `43e3f9adc231f8357299e7b9126c23cd28df3d62db8c63c7eff7b9ea057ac9ed` |
| Two-binary registry report | `e72941ca970010df81f4416051d9f68659ecad6aa3ecb1d2acc4053353fa6cca` |
| Configured owner report | `9efa2348f07fe0f887b7474dcb8fdef0e7fa3fab353c20b79dd553036c64e437` |
| Fresh-project playback report | `d94101f21617d60c4b818d19f1ff00f7a28aa23d59bac1b8e267128f7401e87c` |
| Upgraded-project playback report | `ad2a55251d138362b9a95550d9751310d051395ad8ccb3349a6296cbae18a732` |
