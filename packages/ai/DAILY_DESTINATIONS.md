# Schedule a character's daily destinations

Use `DailyDestinationSchedule` to pair named activities with stable entity
IDs and explicit opening and closing times. It builds on `DailyRoutine`.
From a source checkout, reference the AI project or include
`DailyRoutine.cs` and `DailyDestinationSchedule.cs` in the game project.

```csharp
var schedule = new DailyDestinationSchedule(
    [new(Home, homeMarker), new(Market, stallMarker)],
    fallbackActivityId: Home,
    windows: [new(23 * 60 + 58, 2, Market)]);

var selection = schedule.Resolve(state.ClockMilliseconds / 60_000,
                                 state.InterruptionActivity);
```

Both endpoints are whole minutes on a local 24-hour clock, from 0 through
1439. Opening is inclusive and closing is exclusive. An end earlier than
its start wraps through midnight. Use 0 for midnight. An empty window list
uses the fallback all day. The constructor rejects overlapping windows,
equal endpoints, duplicate activities and unknown activity references.
The fallback covers every unassigned minute. Window order in the script
does not set priority.

Resolve against a nonnegative absolute game minute. The same minute and
interruption produce the same destination across runs. A nonzero
interruption chooses a known activity while the scheduled activity
continues to use the clock. Set interruption back to zero to resume the
activity scheduled at the current minute.

## Author and verify a vendor shift

1. Author a stable marker at each task's standing location. Keep the
   markers distinct from props that open or move during the scene. Add
   the character controller and bake the walkable collision geometry.
2. Choose an activity ID for each marker, specify the windows, and pick
   a fallback. Log the intended local times and marker IDs. Resolve once
   per gameplay tick using the game's saved clock.
3. When the effective activity changes, clear the old path and query
   the new marker from the actor's current native pose. Admit complete
   routes with suitable endpoint projection and advance saved corners
   through the [navigation follower](NAVIGATION_FOLLOWER.md).
4. Apply an activity's effect when the actor arrives. Move a shutter
   once when the stall opens and again when it closes. Keep its command
   state with the clock, effective activity and route cursor.
5. Verify one minute before and at each boundary, including midnight.
   Record the destination, route plan count, actor pose and shutter pose.
   Save while the shift is active and compare selected observations after
   a fresh-process restore.

The [Night Market example](../../examples/routine-yard/market/README.md)
has a short off-hours market shift that stays active across midnight.
