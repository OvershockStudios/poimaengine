# Poima AI gameplay helpers

[Follow a navigation route](NAVIGATION_FOLLOWER.md) to steer a character through Detour corners and keep its progress across saves.

[Assess water along a route](WATER_CROSSING.md) with bounded gameplay queries before committing to a crossing.


This optional compiled C# package provides [behavior trees](BEHAVIOR_TREE.md),
bounded sight cones, line-of-sight through the native `Raycast` service,
explicit last-seen target memory and acceleration-limited yaw steering.
The game chooses targets, sample points, budgets and responses. Behavior
trees execute the game's authored conditions and actions in a fixed order.

The native engine does not install this package for unrelated games. It adds no
native ABI, service marker or state-field type.

## Sight

```csharp
var observer = new SightObserver(eye, forward, new Vector3d(0, 1, 0));
var settings = SightSettings.YawPitch(horizontalHalfAngle: 0.70,
    verticalHalfAngle: 0.45, minRange: 0.25, maxRange: 12);
ReadOnlySpan<Vector3d> points = [torsoCenter, headCenter];   // 1..8, evaluated in order
ReadOnlySpan<EntityId> target = [torsoCollider, headCollider]; // every target collider
ReadOnlySpan<EntityId> self = [postCollider, visorCollider];   // every self collider
Span<SightSample> samples = stackalloc SightSample[2];
SightResult sight = Sight.Evaluate(observer, settings, points, target, self,
    rayBudget: 4, samples, context);
```

Units are metres and radians. `Forward` and `Up` must be unit vectors within
`1e-6` and not parallel. `Up` is a reference that is orthogonalized against
`Forward`. Angles are relative to the supplied gaze. To measure elevation from
the horizon, pass a level heading. Each sample must satisfy all of these:

- an inclusive range from `MinRange` to `MaxRange`, where
  `.001 <= MinRange <= MaxRange <= 10000`;
- `Angle <= HalfAngle`, where Angle is the cone angle off `Forward`, from 0 to π;
- `|Azimuth| <= HorizontalHalfAngle`, from 0 to π. Positive azimuth is toward
  the observer's right (`Forward × Up`);
- `|Elevation| <= VerticalHalfAngle`, from 0 to π/2.

`Cone(...)` disables the yaw/pitch limits by setting them to π and π/2, and
`YawPitch(...)` disables the cone by setting it to π. Rejections are
reported in this order: `Coincident`, `TooClose`/`TooFar`, `OutsideCone`,
`OutsideHorizontal`, `OutsideVertical`. A point that coincides with the eye is
always rejected and all of its diagnostics are 0. Directly along local up or down,
azimuth is defined as 0. Angles use `atan2`, so they have no tangent singularity
at 90°. `Sight.Classify` performs the same validation and measurement for one
point without making any query.

Each accepted sample casts one ray from the eye exactly to the point, while
budget remains. The closest collider determines the result:

| Sample status | Meaning |
| --- | --- |
| `TargetHit` | First collider is one of the declared target colliders. |
| `Clear` | No collider through the point, endpoint included. |
| `Occluded` | Any other collider, including an undeclared part of a compound target. A hit at distance 0 means that the eye starts inside a collider, typically an unignored self collider. |
| `Rejected` | Geometry rejected the sample (see `Geometry.Reject`); no ray. |
| `BudgetExhausted` | The sample was accepted, but `rayBudget` was spent; no ray and no visibility claim. |
| `Skipped` | `FirstVisible` sampling had already established sight; no ray. |

`SightStatus` is `Visible` if any sample is Clear or TargetHit. `OutOfView`
means every sample was geometrically rejected, so no ray was cast. `Occluded`
requires every accepted sample to have been cast. If any accepted sample went
unchecked and none is visible, the status is `Inconclusive`. Clear and
TargetHit both establish sight. For a stricter policy, inspect
`ClearSamples`/`TargetHitSamples`. Visibility is tested at the authored
points; it is not silhouette coverage.

Limits: 1–8 samples, at most 32 target IDs and 128 ignored IDs (nonzero, unique
and disjoint), a ray budget of at least 0, and positions within ±100,000 m. All
inputs are validated before the first query. Invalid inputs throw
`ArgumentOutOfRangeException` or `ArgumentException`. The native overload also
requires every listed ID to pass `IsAlive` before any ray is cast. The destination is
written only after every query succeeds. Provider exceptions, or a hit with a
zero/ignored entity or an out-of-segment distance, therefore leave the
destination unchanged.

Native notes: `ignore` excludes bodies, not descendants, so list every self
collider. Queries see committed geometry, not motion staged earlier in the same
Tick. Exactly equal hit distances resolve to the smallest entity ID. The budget
covers one call; callers own any aggregate per-Tick budget shared by several
NPCs. Use the generic `Evaluate<TQuery>` overload with an `ISightQueries` struct
to test math without the engine.

## Last-seen memory

```csharp
var memory = Load(state);                                 // rebuild from saved scalars
var step = SightMemory.Update(memory, intruder,
    sight.Visible ? intruderRoot : null, SightMemory.Tick(context.Tick), retainTicks: 90);
Store(ref state, step.State);                             // persist every scalar
```

A `SightMemoryState` slot is `Empty`, `Seeing`, `Remembering` or `Expired`. It
stores `Target`, `LastKnownPosition`, `FirstSeenTick`, `LastSeenTick`,
`RetainUntilTick` (= last sighting + retention), `LastUpdateTick` and
`Reacquisitions`. An unseen update after `RetainUntilTick` expires the memory.
`FirstExpiredTick` and `TicksSinceSeen` expose that timing. Expired memory retains its
data for inspection until the game assigns `SightMemoryState.Empty`. A sighting
from Remembering or Expired is reported as `Reacquired`. A `Seeing` slot that is not
seen produces `Lost`. With zero or sparse retention, `Lost|Expired` can occur together.

A non-Empty slot accepts only its own target and strictly increasing ticks.
Combine sensors into one update per tick, and forget the slot before tracking another
target. Ticks run from 0 to 2^53−1 and retention from 0 to 10^9 ticks (at 60 Hz,
90 ticks is 1.5 s). The game chooses the stored position, for example the target
root. An `Inconclusive` sight result is simply "not seen". Corrupt or inconsistent
states, mismatched targets, non-increasing ticks and out-of-domain values throw
before a result is produced. Retention deadlines may extend beyond `MaxTick`;
`FirstExpiredTick` then reports a mathematical deadline outside the supported
update domain. No updates or expiry transitions are available past `MaxTick`.

## Yaw steering

Advance once per committed 60 Hz tick for an upright actor whose local forward
is −Z. This example keeps a kinematic body at its committed position while
turning toward a game-selected target.

```csharp
var actor = context.Get(self).Transform;
var origin = actor.Position;
Vector3d direction = new(target.X - origin.X, 0, target.Z - origin.Z);
var profile = new YawTurnProfile(2.1, 8, 0.035);
var yaw = new YawSteeringState(state.AngularVelocity, (YawHalfTurn)state.HalfTurn);
var turn = YawSteering.Step(actor.Forward, direction, yaw, profile);
if (turn.AppliedRadians != 0)
    context.MoveKinematic(self, origin, turn.Rotation, ticks: 1);
state.AngularVelocity = turn.State.AngularVelocity;
state.HalfTurn = (int)turn.State.HalfTurn;
```

The profile accepts speed from 0.01 to 19 rad/s, acceleration from 0.01 to 600
rad/s² and dead zone from `1e-5` to π/4 radians, inclusive. The saved velocity
must be within the profile's speed limit. Every component of both vectors must
be finite and within ±2,000,000. Y is ignored for heading. Committed forward
must have XZ length greater than `1e-6`. A desired displacement with XZ length
at most `1e-6` has `HasDirection == false` and reports zero angular error.
Invalid inputs throw `ArgumentException` or `ArgumentOutOfRangeException`.

Positive yaw goes toward −X from −Z. The signed error follows the shortest
arc. Within `1e-12` of an exact half turn, `YawHalfTurn.Positive` (0, the
default) selects +π and `YawHalfTurn.Negative` (1) selects −π. The helper
limits speed with the distance available to stop. A missing direction, an
error inside or on the dead zone, or a reversed target while the actor is
turning requests braking to zero. Each tick changes speed by at most
`MaxAcceleration / 60` and applies `AngularVelocity / 60` at the updated speed.
`CommittedYaw` and `CommandedYaw` are in (−π, π]. A moving target or rounding
in the committed pose can cause a crossing while braking.

Store angular velocity as a `double` and the tie policy as an `int` in game
state. Velocity describes the steering command. Each new step measures yaw
from the committed transform, so physics rounding or a recorded pose needn't
be reconstructed from the prior command. An actor given a different rotation
owner should reinitialize steering velocity before resuming. Inspect the next
committed transform to measure the actual movement. The helper outputs a pure
Y rotation with single-precision quaternion components for `MoveKinematic`.
The speed and acceleration limits apply to the command. The native kinematic
integrator can round very small rotations to zero. Choose a dead zone for the
actor and verify its committed heading with the actual physics runtime.
Use one owner for the actor's kinematic motion and compose translation into
the same command when needed. Same-input repeatability has the platform and
runtime scope described below.

## Ownership, saves and determinism

The package records are transient values. Store each scalar explicitly in
`Game<TState>` and rebuild the records each Tick. The sight tests show memory
fields using `int`, `long`, `double` and `EntityId`. `SightMemory.Validate`
can check edited or restored memory fields. The package has no mutable static
state, cache, clock, randomness or steady-path allocation.

For the same inputs and provider replies, the package returns identical results
within one process. The results use floating-point square roots and
trigonometry. Exact cross-platform or cross-runtime replay needs separate
verification, including the native physics path.

## Use and verification

Reference `Poima.Ai.csproj` from a trusted game project, or include the package
source files you use. It requires the same .NET 10/C# 14 toolchain and Poima
gameplay SDK as the game. The native sight overload calls the baseline
`Raycast` and `IsAlive` services. The behavior tree evaluator uses the supplied
game callbacks.

`tests/ai_perception` contains synthetic managed checks with scripted tapes and
an independent analytic box model. They cover cone/range boundaries, frames,
rejection atomicity, ray accounting, blockers, memory and allocation. **They are
not native evidence.** The compiled [Perception Yard](../../examples/perception-yard/README.md)
separately qualifies native rays, rollback and complete same/fresh-process saves
on Linux headless and Windows CoreCLR in
[0.0.217](../../docs/evidence/m2-npc-perception.json). Each run checks 55 typed
fields, 176 requests and five complete archive-byte pairs. Hearing, navigation,
general tactical decisions, Native AOT for this sample and game-scale throughput
remain separate work.

The [heading fixture](../../tests/managed_heading_contract.py) compares the
command with an independent braking calculation and reads the native
kinematic pose after each selected tick. It checks both wrap directions,
braking and reversing, rejected-tick rollback and exact fresh-process
continuation. The [qualification record](../../docs/evidence/m2-yaw-steering-387.json)
identifies the tested runtime and compiler configurations.

## Daily routines

Use `DailyRoutine` for a game-authored schedule that repeats every local day.

```csharp
var schedule = new DailyRoutine([
    new(6 * 60, gardenActivity),
    new(14 * 60, workshopActivity),
    new(22 * 60, homeActivity)
]);
var plan = schedule.Resolve(localMinute, state.RequestedActivity);
```

Construct the schedule once and share it across actors using the same hours.
It owns a copy of 1–1,440 entries. Each start is a whole minute in 0–1,439 and
must be strictly later than the previous start. Positive activity IDs are
game-owned and may repeat. A start is inclusive. Before the first start, the
previous day's last activity continues across midnight.

Sample the routine with a local minute from the game's clock. If the game uses
`Poima.Weather.WeatherClock`, divide `DateAt(worldMilliseconds).MillisecondsOfDay`
by 60,000. Minute selection is stateless, uses integer comparisons and samples
the current activity after a time jump. Games that need to account for elapsed
work or process each skipped transition should do so in their own simulation.

Pass zero for ordinary scheduling. A positive interruption selects a temporary
activity while the scheduled activity keeps following the clock. Clear the
interruption to resume whatever is scheduled at that moment. An interruption
may name the scheduled activity and will still be reported as active. Validate
the game-owned IDs when mapping them to destinations or actions. Out-of-range
minutes and negative interruptions throw `ArgumentOutOfRangeException`.
Malformed ordered entries throw `ArgumentException`, and an entry count
outside 1–1,440 throws `ArgumentOutOfRangeException`.

Persist the world clock and the interruption in named gameplay fields. If a
game plans routes only when the effective activity changes, persist that
activity, the route and its cursor as well. The compiled
[Routine Yard](../../examples/routine-yard/README.md) shows the native
navigation and save integration. The standalone managed checks run with
`dotnet run --project tests/ai_daily_routine/Poima.DailyRoutine.Tests.csproj -c Release`.

Use `DailyDestinationSchedule` when the author specifies opening and closing
times and stable destination markers. This shift opens at 23:58, closes at
00:02 and uses home for the remaining minutes.

```csharp
using Poima;
using Poima.Ai;

const int home = 1, market = 2;
var vendorSchedule = new DailyDestinationSchedule(
    [new(home, new EntityId(0, 11)), new(market, new EntityId(0, 12))],
    fallbackActivityId: home, windows: [new(1438, 2, market)]);

var atMidnight = vendorSchedule.Resolve(1440); // Market marker 12
var afterClose = vendorSchedule.Resolve(1442); // Home marker 11
```

Opening is inclusive and closing is exclusive. Windows cannot overlap.
Resolve a saved absolute game minute and plan again when the effective
activity changes. See the [agent recipe](DAILY_DESTINATIONS.md) and
[Night Market](../../examples/routine-yard/market/README.md).

## Paired greetings

Use `PairedGreeting` for one authored pair. Choose enter and exit distances
in metres, with the exit strictly farther away, and a positive duration in
fixed simulation ticks. Call `Advance` once per committed tick with the
pair's squared distance and the game's eligibility decision. At or inside
the enter distance an eligible pair starts the exchange and returns the
full duration. The greeting stays active while `TicksRemaining` is positive.
After expiry the pair must separate to at least the exit distance before it
can greet on a subsequent eligible tick. Eligibility only gates entry.

Persist both fields of `GreetingState` with the pair's stable identity. Use
the returned state to hold both actors' movement and present an authored
exchange. The game owns actor selection, eligibility, motion, dialogue and
what runs after the exchange. Use one shared result for the pair so both
actors read the same decision. [Village Crossing](../../examples/village-crossing/README.md)
shows native navigation, distinct schedules and a checkpoint during a greeting.

## Paired passage

Construct a `PairedPassage` with the stable IDs of two NPCs that use one
authored narrow passage. Pass each actor's readiness to `Advance` once per
fixed tick using the same committed observation. An actor becomes ready at
its off-lane waiting point and stops requesting once it starts crossing.
Pass `ownerCleared` once the granted actor reaches its clear point on the
far side.

One ready actor gets the passage. Among two ready actors, lower entity ID
wins the first tie and the actor who did not hold the previous grant wins
subsequent ties. A grant remains active through crossing. If the other actor
is still waiting when the current owner clears, it can take the passage
that tick. The policy depends on the owner eventually reaching the clear
point. The caller owns the geometry, clearance checks, route planning and
remediation of blocked or cancelled crossings.

Persist `PassageState.Owner` and `PassageState.LastGranted`, along with the
actors' committed routes and progress. Treat the default entity ID as an
unowned passage. Use the same pair membership after restore.
[Doorway Crossing](../../examples/doorway-crossing/README.md) demonstrates
reservation and handoff with native character controllers and a durable
checkpoint while an actor yields.

## Short-term social memory

Give each actor a caller-owned table of 1–16 `SocialMemoryEntry` values.
Use a separate table for each interaction kind whose history matters.
Call `SocialMemory.Record` only when an interaction completes. A record
refreshes the matching stable actor ID, fills the first empty slot, or
evicts the oldest completion. An eviction tie picks the lowest slot index.
`SocialMemory.Remembers` uses both halves of the actor ID and an inclusive
age window on the supplied monotonic simulation tick. A default entry
represents an unused slot.

Persist ordered IDs and completion ticks in the actor's bounded gameplay
state. Keep both columns aligned when restoring and preserve the tick
clock. Invalid, duplicate, and future entries reject before a record
changes the caller's table. The helper owns no time, state, or dialogue.
A game can latch the returned result when a conversation begins so the
authored response remains stable while the conversation completes.

[Village Crossing](../../examples/village-crossing/README.md) uses a table
of four participant records per villager and a 120-tick window.
The [managed checks](../../tests/ai_social_memory/Poima.SocialMemory.Tests.csproj)
exercise identity, expiry, eviction, and refused writes.

## Local pair avoidance

Use `LocalAvoidance.Choose` once for a pair of actors on the same open
walking surface. Supply both committed world positions, capsule radii,
stable entity IDs and the horizontal velocities each actor would otherwise
request. For an actor controlled elsewhere, set `CanSteer` to false and
supply its observed horizontal velocity. Use a lookahead up to three seconds
and a nonnegative clearance margin added to the two radii.

The helper evaluates at most 13 velocity candidates per actor and at most
169 candidate pairs. It includes the original velocity, left and right
deflections, a slower velocity, and a stop. It predicts the minimum planar
separation over the supplied interval and chooses the least changed clear
pair in its finite candidate set. Exact ties use stable actor order and
fixed candidate order. When the original pair satisfies clearance, both
original velocities pass through. If no pair satisfies clearance, the
result requests a stop for controlled actors and exposes
`HasClearCandidate == false`.

Apply both outputs against the same fixed tick and keep navigation goals
and route progress in game state. The helper keeps no state or cache.
The game owns obstacle selection, clearance to static geometry, and what
happens if no candidate can proceed. Prediction uses constant horizontal
velocities. Use the physics controller for actual movement and measure the
committed result. For a full worked example with a retained moving
checkpoint, see [Avoidance Plaza](../../examples/avoidance-plaza/README.md).

## Bounded group avoidance

Use `GroupAvoidance.Choose` for two to four agents and up to 16 static
axis-aligned wall bounds on one walking level. Give it one committed
snapshot, nominal horizontal velocities, and a caller-owned output span.
Results use the original input order. The search sorts actors by stable
identity for deterministic ties. It shares the 13-candidate velocity set
with `LocalAvoidance` and searches at most 28,561 complete assignments.
Each surviving assignment meets the pairwise separation requirement for
all actors together.

The helper intersects each candidate sweep with wall boxes expanded by the
actor radius and wall margin. Expansion is conservative near corners.
The helper reports the number of wall-filtered candidates. It holds
controlled actors when no assignment satisfies the supplied constraints
and reports that outcome to the caller. Games should use appropriate
recovery when gaps are too narrow, actors already overlap, or one group
cannot make progress.

Keep the actor's navigation route and progress in gameplay state. The
helper owns neither persistent state nor a navigation mesh. It handles
one small, explicitly supplied group on a flat level. The
[Village Lanes example](../../examples/village-lanes/README.md) takes
wall bounds from native transforms and checks the selected commands
against native capsule geometry before publishing them.

## Moving-obstacle crossings

Use `CrossingYield.Advance` to give a translating obstacle priority at one
authored crossing on a shared walking level. Supply a crossing rectangle,
committed obstacle bounds and horizontal velocity, and the pedestrian's
committed position, radius, and intended walking velocity. Separate lookahead
intervals bound the pedestrian's approach and the obstacle's swept footprint.
A stopped obstacle continues to reserve the crossing while its footprint overlaps.

Persist `CrossingYieldState.Waiting` with the pedestrian's original route
and cursor. Once waiting, a larger release margin can hold the pedestrian
until the obstacle's rear clears. Existing crossing occupants keep their
walking intent to leave the crossing. Author sufficient lead time for the
obstacle and choose lookahead at the game's speed and geometry scale.

The helper covers one translating footprint and uses the same deterministic
interval intersection for stopped and moving inputs. The caller owns traffic
timing, blocked-crossing recovery, and physical motion. The
[Cart Crossing example](../../examples/cart-crossing/README.md) uses native
kinematic motion and verifies progress after the cart clears.

## School steering

Use `SchoolSteering.Choose` for two to eight members with stable IDs,
committed positions and measured velocities. Supply a shared heading,
surveyed floor and surface heights, depth clearance and a `SchoolProfile`
with cruise speed, spacing, target speed limit and acceleration. The
helper combines heading, alignment, cohesion and separation. It uses
stable ID order for aggregation and writes velocities in caller input
order. The caller supplies the output span.

Call once per fixed tick. Keep the water envelope in current game state.
Measure movement from authoritative poses and preserve whatever observed
history is needed after restore. The helper uses the depth envelope to
limit the next vertical sample. It validates every supplied member before
writing output. The game owns solid collision queries, horizontal bounds,
shared turn policy and movement publication.

[Underwater School](../../examples/underwater-school/README.md) demonstrates
a surveyed still-water basin and native wall-triggered heading changes.
The [managed checks](../../tests/ai_school_steering/Poima.SchoolSteering.Tests.csproj)
exercise stable input ordering, separation, depth clearance and validation.
