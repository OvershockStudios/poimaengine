// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

var first = new AvoidanceAgent(new(1, 4), new(-2, 0, 0), new(2.4, 0, 0), .3);
var second = new AvoidanceAgent(new(2, 4), new(2, 0, 0), new(-1.8, 0, 0), .3);
var opposed = LocalAvoidance.Choose(first, second, 1.1, .19);
Check(opposed.HasClearCandidate, "An opposed pair could not find clearance.");
Check(opposed.FirstVelocity != first.Velocity || opposed.SecondVelocity != second.Velocity,
    "The planner kept opposed velocities on the collision course.");
var reversed = LocalAvoidance.Choose(second, first, 1.1, .19);
Check(reversed == new AvoidancePair(opposed.SecondVelocity, opposed.FirstVelocity, true),
    "Swapping actor order changed the authoritative pair.");

var offset = second with { Position = new(2, 0, .9) };
Check(LocalAvoidance.Choose(first, offset, 1.1, .19) == new AvoidancePair(first.Velocity, second.Velocity, true),
    "A clear near miss modified the nominal velocities.");

var stationary = second with { Position = default, Velocity = default, CanSteer = false };
var stopped = LocalAvoidance.Choose(first, stationary, 1.1, .19);
Check(stopped.HasClearCandidate && stopped.SecondVelocity == default && stopped.FirstVelocity.Z != 0,
    "A stopped actor received a command or the walker failed to steer around it.");
var overlapping = stationary with { Position = first.Position };
Check(LocalAvoidance.Choose(first, overlapping, 1.1, .19) == new AvoidancePair(default, default, false),
    "An already overlapping pair was reported clear.");

Reject(() => LocalAvoidance.Choose(first, first, 1.1, .19));
Reject(() => LocalAvoidance.Choose(first, stationary, 0, .19));
Reject(() => LocalAvoidance.Choose(first, stationary, 1, double.NaN));
Reject(() => LocalAvoidance.Choose(first with { Velocity = new(0, 1, 0) }, stationary, 1, 0));
Console.WriteLine("Local avoidance pair ordering, clearance, immovable peers and invalid inputs passed.");

static void Check(bool condition, string reason)
{
    if (!condition)
        throw new InvalidOperationException(reason);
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
    throw new InvalidOperationException("Expected the invalid avoidance request to be refused.");
}
