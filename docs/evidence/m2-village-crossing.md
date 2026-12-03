# Village Crossing native replay

[Village Crossing](../../examples/village-crossing/README.md#replay-the-encounter)
ran from empty projects on the retained Windows 0.0.523 executable with
hostfxr 10.0.15 and the 0.0.529 managed SDK. Windows .NET SDK 10.0.404 built
the bridge, manifest generator and compiled gameplay. All six headless
native processes exited zero. The logical early replay returned a failing
verifier exit status after reporting exact continuation differences.

| Replay | Checkpoint tick | Native requests | Same-process and fresh-process continuation |
|---|---:|---:|---|
| Logical, settled greeting | 124 | 234 | Exact selected observations at all seven checks per owner |
| Logical, early greeting | 82 | 618 | Immediate restore exact. A later Ivo Y-coordinate difference at all 22 continuation checks per owner |
| Contact-preserving, early greeting | 82 | 618 | Exact selected observations at all 23 checks per owner |

Each comparison includes the selected game fields, both complete route
components, all three observed world matrices and the native logical UI.
The verifier checks the durable payload against the native slot's SHA-256
and checks the saved native positions against the observed matrices.

Mara and Ivo followed separate routes from opposite sides of the green.
The exact tick-1 captions show the orchard and workshop destinations. During
the greeting they stopped about 2.39 m apart and faced toward one another
with horizontal direction dot products greater than 0.99 at the save
observations. Advancing the clock to 08:10 changed Mara's scheduled
destination from the orchard to the well while both routes and cursors held.
Ivo resumed his original route to the workshop while Mara took a fresh route
to the well. The visitor crossed Ivo's proximity thresholds with native
character input. The caption changed on the tick that registered each
crossing. Ivo later followed his separate 08:20 schedule to the storehouse.

## Early greeting comparison

On a fresh project use `--verify --early-turn` for the logical baseline.
Repeat on another fresh project with
`--verify --early-turn --contact-checkpoint`. Both runs use the same sample,
inputs, executable and observation schedule. The world binding is the sole
authored configuration difference. Each compares the restored tick-82
checkpoint, each of the next 16 ticks, and six subsequent observations
through tick 1188.

At tick 82 the two archives held identical Ivo native body and controller
records. Ivo had recently turned toward Mara, with a committed vertical
velocity of −5.960441917807202 × 10⁻⁹ m/s. The vertical position
−2.998548276345048 × 10⁻⁸ m survived the logical load exactly. At tick 83 the
original run reached −3.003515347543839 × 10⁻⁸ m and both logical restores
reported −2.998548276345048 × 10⁻⁸ m. The first difference was
4.967071198791473 × 10⁻¹¹ m. The largest subsequent difference was
9.934120193122453 × 10⁻¹¹ m. All reported differences were Ivo's vertical
matrix translation.

Ordinary restore rebuilds support from geometry. The contact-preserving
archive recorded two floor contact pairs, including a cached upward normal
and normal impulse for Ivo. Its restore installs joined Jolt global, body and
contact state after normal support setup. The matching native runs place the
difference after restore, during contact continuation in finite-precision
physics. The result isolates the profile choice. It does not isolate a
particular Jolt field within that profile. [Checkpoint contract](../RUNTIME.md#contact-preserving-checkpoints)

The original 180-request settled replay remains available through the
earlier implementation. Its first tick captions read as waiting for a path
to activity 0 even though the routes had been planned. The game now presents
the actor state updated in the current callback. The original logical
tick-82 failure had the same later vertical difference seen in this report.

Interactive presentation, physical input, Native AOT, and larger populations
require separate qualification.

| Artifact | SHA-256 |
|---|---|
| Windows native executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Windows hostfxr | `2c14e9b4a540d98971b60cbaffcdde4f22328bd24bf75b68aa9e6bee13c2ca25` |
| Managed bridge | `a8ca21ab3caf6a5d3c31d2416410c3fefaaecb5013f026a0b2a411209aa7019d` |
| Village Crossing game assembly | `0c548a96af46ce7ea53dce32b77a555bad85e3188d91aca455e0c19323da9f83` |
| Generated component manifest | `2441b35d83a43821c822a941d97d0e0d5b6da1f34f600bdff18538915a190c7a` |
| Replay runner | `49d0d3ca2720c98145b46cdacfc743b0ca9c56aee579d557808e5f5a96594ee8` |
| Logical settled checkpoint | `d5cb959cae2f26b32931d70cf4870299e4b4faa67fc5694d9ec76abeb65070a1` |
| Logical early checkpoint | `1eeca0695631fda72b8b2dd6d2eb78c0caeddedc1938a3fcf529df12b44573c0` |
| Contact-preserving early checkpoint | `c04741c6a98ff5ded8a49dd951eae8d1c9eb795d64ded3eeb222c41b2e74c3d5` |
