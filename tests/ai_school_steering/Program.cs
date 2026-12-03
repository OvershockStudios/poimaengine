// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

var profile = new SchoolProfile(1.6, 1.05, 2.1, 5);
var a = new SchoolMember(new(0, 10), new(-.2, -2, 0), default);
var b = new SchoolMember(new(0, 20), new(.2, -2, 0), default);
Span<Vector3d> current = stackalloc Vector3d[2];
SchoolSteering.Choose([a, b], Math.PI / 2, -4, 0, .35, profile, current);
Check(current[0].X < 0 && current[1].X > 0 && current[0].Z > 0 && current[1].Z > 0,
    "Neighbors failed to separate while keeping a common heading.");
var originalA = current[0];
var originalB = current[1];
SchoolSteering.Choose([b, a], Math.PI / 2, -4, 0, .35, profile, current);
Check(current[0] == originalB && current[1] == originalA, "Reordering changed the result.");

var deep = a with { Position = new(-1, -3.64, 0), Velocity = new(0, -.3, 0) };
SchoolSteering.Choose([deep, b], 0, -4, 0, .35, profile, current);
Check(deep.Position.Y + current[0].Y / 60 >= -3.65, "The next sample would cross the bottom margin.");

var untouched = new Vector3d[] { new(1, 2, 3), new(4, 5, 6) };
Reject(() => SchoolSteering.Choose([a, a], 0, -4, 0, .35, profile, untouched));
Reject(() => SchoolSteering.Choose([a, b], 0, -4, 0, .35, profile with { Acceleration = double.NaN }, untouched));
Reject(() => SchoolSteering.Choose([a, b with { Position = new(0, .01, 0) }], 0, -4, 0, .35, profile, untouched));
Check(untouched.SequenceEqual(new Vector3d[] { new(1, 2, 3), new(4, 5, 6) }),
    "A rejected school input changed the output.");
Console.WriteLine("School heading, separation, order, depth bound and atomic rejection passed.");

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
    throw new InvalidOperationException("Expected an invalid school request to be refused.");
}
