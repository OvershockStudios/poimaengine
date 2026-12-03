# Assess water along a route

`WaterCrossing` evaluates committed water at spaced points along a candidate
route. It can use authored world-space foot points or copied corners from a
complete native navigation query. Include `WaterCrossing.cs` or reference the
Poima AI project. Compiled games declare `IWaterSampleGame`. Games that ask the
native pathfinder for candidates also declare `INavigationGame`.

Give each candidate its own saved blocked flag. A passable candidate closes
when a sample exceeds the closing depth. A blocked candidate stays blocked
until every sample is at or below the lower reopening depth. Evaluate while
approaching a crossing so the game can respond before entering it.

```csharp
Span<NavigationPoint> corners = stackalloc NavigationPoint[24];
NavigationPathResult path = context.FindNavigationPath(actor, destination, corners);
WaterCrossingAssessment water = WaterCrossing.Evaluate(context, path, corners,
    spacingMeters: .25, queryBudget: 24, wasBlocked: state.FordBlocked != 0,
    reopenDepthMeters: .07, closeDepthMeters: .10);

if (water.Status is WaterCrossingStatus.Passable or WaterCrossingStatus.Blocked)
    state.FordBlocked = water.Status == WaterCrossingStatus.Blocked ? 1 : 0;
```

Check that the path's projected endpoints match the intended approach and
exit. The helper refuses incomplete paths. Choose spacing for the smallest
water feature the game needs to detect. Probes include vertices and evenly
spaced interior points. Each probe measures the water surface above the
route's foot height. A missing or empty water column contributes zero depth.
The maximum permitted spacing is 10 m and the minimum is 5 cm. The caller
reserves the query budget from the runtime's 64 reads per tick. An undersized
budget returns `ProbeBudgetExceeded` with zero reads.

The assessment covers sampled points on one polyline. Collision clearance,
water between probes or beside the route, and the safety of an actor already
in the crossing are game and navigation concerns. Use a separately authored
or planned alternative and assess it before selecting it.

[Flood Crossing](../../examples/filling-habitat/README.md#flood-crossing) uses
the authored-route overload and native character movement. Its
[Detour route trial](../../examples/filling-habitat/README.md#detour-route-trial)
shows how to evaluate corners returned by a navigation query. Compare the
maximum depth along the ford with the bank alternative and check that a
partial path consumes zero water reads.

## Check the policy

```sh
dotnet run --project tests/ai_water_crossing/Poima.WaterCrossing.Tests.csproj -c Release
```
