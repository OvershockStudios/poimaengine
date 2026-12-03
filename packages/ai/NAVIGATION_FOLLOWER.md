# Follow copied Detour corners

`NavigationFollower` admits complete routes with endpoint projections within
a caller-set allowance. It copies up to 32 finite corners into caller-owned
storage. A partial, unreachable, budget-limited or oversized result returns
zero and leaves the destination unchanged.

Keep the accepted count, ordered corner coordinates and cursor together in
saved gameplay state. A game that uses native queries implements
`INavigationGame`. To send native movement input, it also implements
`ICharacterInputGame`. The follower can consume fewer corners when the
game's storage is smaller than 32. Flood Navigation stores ten XYZ corners
in a typed per-actor component.

```csharp
int count = NavigationFollower.Accept(result, queriedCorners, ownedCorners, .20);
if (count != 0)
{
    // Replace the previous route and reset the cursor in the same state update.
    cursor = 0;
    NavigationFollowStep step = NavigationFollower.Advance(
        ownedCorners[..count], ref cursor, controllerFoot, .10, .06, .20);
    // Send movement toward step.Target only when step.Status is Moving.
}
```

The intermediate and final horizontal radii are independent. Both also
require the controller foot within the vertical tolerance of the corner.
An empty route returns `Idle`. After consuming the final
corner, it returns `Arrived`. The cursor advances in order, and malformed
persisted route data fails before changing the cursor.

The caller decides when to interrupt or replan. On interruption, discard
the prior route and cursor before admitting the replacement. Keep the
engine's native controller and live obstacle queries in the movement and
planning loop. The follower advances a supplied route. It does not
predict moving obstacles, automatically replan or change an actor's pose.

[Existing Flood Navigation example](../../examples/filling-habitat/README.md#detour-route-trial)

```sh
dotnet run --project tests/ai_navigation_follower/Poima.NavigationFollower.Tests.csproj -c Release
```
