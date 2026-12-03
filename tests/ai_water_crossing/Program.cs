// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

Vector3d start = new(0, 0, 0), corner = new(1, .75, 0), end = new(1, .75, .5);
Vector3d[] route = [start, start, corner, end];
var probes = new Vector3d[7];
Check(WaterCrossing.PlanProbes(route, .25, probes) == 0, "A partial plan was accepted.");
Check(probes.All(point => point == default), "A short plan wrote partial observations.");
probes = new Vector3d[8];
Check(WaterCrossing.PlanProbes(route, .25, probes) == 8, "Expected protected corners and uniform interior probes.");
Check(probes[0] == start && probes[5] == corner && probes[7] == end, "Authored corners changed.");
Check(probes.Zip(probes.Skip(1)).All(pair => Distance(pair.First, pair.Second) <= .25 + 1e-12),
    "Three-dimensional probe spacing changed.");

var sentinel = new Vector3d(42, 42, 42);
Vector3d[] untouched = [sentinel, sentinel];
Check(WaterCrossing.PlanProbes([start, new(50, 0, 0)], .25, untouched) == 0 && untouched.All(p => p == sentinel),
    "The probe bound clipped a long route or wrote data.");
Check(WaterCrossing.PlanProbes([start], .25, []) == 0, "An empty budget accepted a probe.");
Check(WaterCrossing.PlanProbes([start], .25, untouched) == 1, "A point-only route lost its sample.");
Check(WaterCrossing.PlanProbes([start, new(63, 0, 0)], 1, new Vector3d[64]) == 64, "Exact maximum budget failed.");
Check(WaterCrossing.PlanProbes([start, new(64, 0, 0)], 1, new Vector3d[65]) == 0, "Native read cap was exceeded.");
Reject(() => WaterCrossing.PlanProbes([start, new(double.NaN, 0, 0)], .25, untouched));
Reject(() => WaterCrossing.PlanProbes([new(1_000_001, 0, 0)], .25, untouched));
Reject(() => WaterCrossing.PlanProbes(route, double.NaN, untouched));
Reject(() => WaterCrossing.PlanProbes([], .25, untouched));
Reject(() => WaterCrossing.PlanProbes(route, .25, route));
Reject(() => WaterCrossing.IsBlocked(false, .12, .10, .10));
Reject(() => WaterCrossing.IsBlocked(false, double.PositiveInfinity, .07, .10));

WaterCrossingAssessment shortBudget = WaterCrossing.Evaluate(default, route, .25, 7, false, .07, .10);
Check(shortBudget is { Status: WaterCrossingStatus.ProbeBudgetExceeded, Reads: 0 }, "Short budget issued a read.");
Reject(() => WaterCrossing.Evaluate(default, route, .25, 65, false, .07, .10));
var partial = default(NavigationPathResult) with { Status = NavigationPathStatus.Partial, CornerCount = 2 };
NavigationPoint[] nativeCorners = [new(0, 0, 0), new(1, 0, 0)];
Check(WaterCrossing.Evaluate(default, partial, nativeCorners, .25, 8, false, .07, .1)
    is { Status: WaterCrossingStatus.UnusableNavigationPath, Reads: 0 }, "Partial route issued a read.");
var complete = partial with { Status = NavigationPathStatus.Complete };
Check(WaterCrossing.Evaluate(default, complete, nativeCorners, .25, 4, false, .07, .1)
    is { Status: WaterCrossingStatus.ProbeBudgetExceeded, Reads: 0 }, "Navigation corners bypassed budget.");
Reject(() => WaterCrossing.Evaluate(default, complete, nativeCorners.AsSpan(0, 1), .25, 8, false, .07, .1));

bool closed = WaterCrossing.IsBlocked(false, .105, .07, .10);
Check(closed, "Flooding did not close the route.");
Check(WaterCrossing.IsBlocked(closed, .09, .07, .10), "A receding route reopened inside the hysteresis band.");
Check(!WaterCrossing.IsBlocked(false, .09, .07, .10), "The hysteresis band closed an otherwise open route.");
Check(!WaterCrossing.IsBlocked(closed, .07, .07, .1), "The route did not reopen at the lower bound.");
Check(!WaterCrossing.IsBlocked(false, .1, .07, .1), "The route closed at its allowed maximum.");
Console.WriteLine("Probe limits, interior spacing, rejection, and open/close hysteresis passed.");

static double Distance(Vector3d a, Vector3d b) =>
    Math.Sqrt(Math.Pow(a.X - b.X, 2) + Math.Pow(a.Y - b.Y, 2) + Math.Pow(a.Z - b.Z, 2));

static void Check(bool condition, string message)
{
    if (!condition)
        throw new InvalidOperationException(message);
}

static void Reject(Action action)
{
    try { action(); }
    catch (ArgumentException) { return; }
    throw new InvalidOperationException("Expected input rejection.");
}
