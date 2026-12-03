# Source-free goal label qualification

The [goal label contract](../GAME_UI.md#show-a-goal-message-without-gameplay-code)
extends the existing authored UI and its saved visibility. The native fixture
uses a player linked to a camera, an unlinked character, a floor, and a hidden
label carrying the literal text `Course complete!`.

The candidate ran with Linux headless native objects from Poima 0.0.572
(`a34ffce54daaa686d1db7817611a3ce1cfea5e31`) and the goal-label patch. The
relink rebuilt the dependent objects and reused the remaining vendor and
engine objects. The CLI SHA-256 was
`5049a757c397ca7d8c178152e4cf49c12eabfdb7b17bcaf3378f751a3271c95f`.
The final `poima-runtime-ui-test` SHA-256 was
`440a821a74b62d1383734f6436c949317fd36193d8f7538f66639ef9eaf9c417`.
Both the native runtime UI suite and direct UI model suite passed.

- At tick 40 the player was outside and the unlinked character was inside.
  The label remained hidden at UI revision zero. Sixteen forward ticks
  brought the player inside and revealed the authored text at UI revision one.
- Replaying those 16 ticks from the pending save produced identical serialized
  UI and tick. A completed save loaded the exact UI state. Hiding its label
  while inside revealed it again on the next tick. Leaving preserved visibility.
  A new runtime started hidden.
- A later structural failure in a two-tick request rolled back the earlier
  goal reveal. Full snapshot bytes before and after the failed request
  matched. Retrying one tick matched the full snapshot of an independent
  successful one-tick run.
- The direct model test checked exact legacy canonical UI bytes for definitions
  without a goal. The native suite exercised legacy UI-free snapshot versions
  and the current UI-bearing snapshot.

An initial native assertion compared full post-reload character snapshots.
The saved body and local Y coordinates for two characters differed by about
`8.94e-8` metres and `1.15e-14` metres, and the payload SHA changed.
An otherwise identical control with the goal field omitted produced the
same four coordinate deltas. The final native replay test checks exact
serialized UI and matching tick. The failed-request rollback still checks
complete saved bytes.

Re-run a simulation-enabled build with `poima-runtime-ui-test` and
`poima-ui-model-test`. This candidate covers native headless execution.
Rendered presentation and a UI-enabled standalone export remain unqualified.
