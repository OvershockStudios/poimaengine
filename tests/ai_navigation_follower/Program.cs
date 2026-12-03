// SPDX-License-Identifier: Apache-2.0
using Poima;
using Poima.Ai;

NavigationPoint[] corners = [new(0, .1f, 0), new(1, .1f, 0), new(1, .1f, 1)];
NavigationPoint sentinel = new(50, 50, 50);
NavigationPoint[] stored = [sentinel, sentinel, sentinel];
var path = default(NavigationPathResult) with
{
    Status = NavigationPathStatus.Complete,
    CornerCount = corners.Length,
    StartProjectionDistance = .1,
    EndProjectionDistance = .1
};
foreach (var refused in new[] { path with { Status = NavigationPathStatus.Partial },
                                path with { Status = NavigationPathStatus.BufferLimit },
                                path with { EndProjectionDistance = .3 } })
    Check(NavigationFollower.Accept(refused, corners, stored, .2) == 0 && stored.All(p => p == sentinel));
Check(NavigationFollower.Accept(path, corners, stored.AsSpan(0, 2), .2) == 0 && stored.All(p => p == sentinel));
Check(NavigationFollower.Accept(path, corners, stored, .2) == 3);
corners[1] = sentinel;
Check(stored[1] == new NavigationPoint(1, .1f, 0));

int cursor = 0;
Check(NavigationFollower.Advance(stored, ref cursor, default, .1, .04, .2).Status == NavigationFollowStatus.Moving);
Check(cursor == 1);
Check(NavigationFollower.Advance(stored, ref cursor, new(.97, 0, 0), .1, .04, .2).Target == new Vector3d(1, .1f, 1));
Check(cursor == 2);
Check(NavigationFollower.Advance(stored, ref cursor, new(1, 0, .94), .1, .04, .2).Status == NavigationFollowStatus.Moving);
Check(NavigationFollower.Advance(stored, ref cursor, new(1, .5, 1), .1, .04, .2).Status == NavigationFollowStatus.Moving);
Check(NavigationFollower.Advance(stored, ref cursor, new(1, 0, .97), .1, .04, .2).Status == NavigationFollowStatus.Arrived);
Check(cursor == 3);
cursor = 0;
Check(NavigationFollower.Advance([], ref cursor, default, .1, .04, .2).Status == NavigationFollowStatus.Idle);
stored[2] = new(float.NaN, 0, 0);
try
{
    NavigationFollower.Advance(stored, ref cursor, default, .1, .04, .2);
    throw new InvalidOperationException("A malformed saved route was accepted.");
}
catch (ArgumentException)
{
    Check(cursor == 0);
}
Console.WriteLine("Route admission, owned corners, endpoint tolerances and cursor advancement passed.");

static void Check(bool value)
{
    if (!value)
        throw new InvalidOperationException("Navigation follower case failed.");
}
