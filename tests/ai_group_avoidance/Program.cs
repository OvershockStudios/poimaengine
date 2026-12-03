// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

var a = new AvoidanceAgent(new(0, 10), new(-2, 0, 0), new(2.4, 0, 0), .3);
var b = new AvoidanceAgent(new(0, 20), new(2, 0, 0), new(-1.8, 0, 0), .3);
var c = new AvoidanceAgent(new(1, 10), new(0, 0, -2), new(0, 0, 2.1), .3);
var d = new AvoidanceAgent(new(1, 20), new(0, 0, 2.8), new(0, 0, -1.6), .3);
Span<Vector3d> output = stackalloc Vector3d[4];
var selected = GroupAvoidance.Choose([a, b, c, d], [], 1.1, .19, .04, output);
Assert(selected.HasClearCandidate, "A four-actor group did not find a clear candidate.");
var reference = output.ToArray();
GroupAvoidance.Choose([d, b, a, c], [], 1.1, .19, .04, output);
Assert(output.SequenceEqual(new[] { reference[3], reference[1], reference[0], reference[2] }),
    "A reordered actor group changed its choices.");

var wall = new AvoidanceWall(-.2, -.5, .2, .5);
c = c with { Position = new(0, 0, 8), Velocity = default, CanSteer = false };
var filtered = GroupAvoidance.Choose([a, c], [wall], 1.1, .19, .04, output);
Assert(filtered.HasClearCandidate && filtered.WallVetoes > 0, "No wall trajectory was rejected.");
Assert(output[0] != a.Velocity && output[1] == default, "A wall-bound velocity or fixed actor was modified incorrectly.");
var inside = a with { Position = default };
Assert(!GroupAvoidance.Choose([inside, c], [wall], 1.1, .19, .04, output).HasClearCandidate &&
    output[0] == default, "An included wall had no effect at the actor's starting position.");

var untouched = new Vector3d[] { new(1, 2, 3), new(4, 5, 6) };
Reject(() => GroupAvoidance.Choose([a, a], [], 1.1, .19, .04, untouched));
Reject(() => GroupAvoidance.Choose([a, c], [new(0, 0, -1, 1)], 1.1, .19, .04, untouched));
Assert(untouched.SequenceEqual(new Vector3d[] { new(1, 2, 3), new(4, 5, 6) }),
    "An invalid request overwrote caller output.");
Console.WriteLine("Group avoidance bounds, permutation, wall filtering and atomic validation passed.");

static void Assert(bool x, string reason)
{
    if (!x)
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
    throw new InvalidOperationException("Expected the invalid group request to be refused.");
}
