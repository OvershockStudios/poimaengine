// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

var gate = new CrossingArea(-.5, -1.5, .5, 1.5);
var approaching = new CrossingArea(-.55, -3.7, .55, -2.5);
var parked = new CrossingArea(-.55, -.6, .55, .6);
var edge = new CrossingArea(-.55, 1.75, .55, 2.95);
var clear = new CrossingArea(-.55, 1.81, .55, 3.01);
var walker = new Vector3d(-1.8, 0, 0);
var walking = new Vector3d(2.4, 0, 0);
var rolling = new Vector3d(0, 0, 2.3);

CrossingYieldState Advance(CrossingYieldState previous, Vector3d actor, Vector3d motion,
    CrossingArea cart, Vector3d velocity) =>
    CrossingYield.Advance(previous, gate, actor, motion, .3, cart, velocity, .5, 1.2, .15, .3);

Check(Advance(default, walker, walking, approaching, rolling).Waiting, "An approaching cart did not reserve the crossing.");
Check(Advance(new(true), walker, walking, parked, default).Waiting, "A stopped cart released its occupied crossing.");
Check(!Advance(default, walker, walking, edge, rolling).Waiting, "A clear outbound cart asserted the entry margin.");
Check(Advance(new(true), walker, walking, edge, rolling).Waiting, "A previously waiting actor skipped the exit margin.");
Check(!Advance(new(true), walker, walking, clear, rolling).Waiting, "A cleared cart retained the reservation.");
Check(!Advance(new(true), walker with { Z = 3 }, walking, parked, default).Waiting, "A parallel traveler was stopped.");
Check(!Advance(new(true), default, walking, parked, default).Waiting, "An actor could not leave the crossing.");
Reject(() => Advance(default, walker, walking, new(double.NaN, 0, 1, 1), rolling));
Reject(() => Advance(default, walker, walking, parked, new(0, 1, 0)));
Console.WriteLine("Crossing yield approach, parked occupancy, release margin and unaffected routes passed.");

static void Check(bool condition, string message)
{
    if (!condition)
        throw new InvalidOperationException(message);
}

static void Reject(Action action)
{
    try
    {
        action();
    }
    catch (ArgumentException)
    {
        return;
    }
    throw new InvalidOperationException("Expected a rejected crossing input.");
}
