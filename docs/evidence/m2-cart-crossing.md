# Cart Crossing native replay

The [Cart Crossing verifier](../../examples/cart-crossing/README.md#replay)
ran a moving kinematic cart and three pedestrians on crossing routes using
retained Windows Poima 0.0.523 and hostfxr 10.0.15. The managed bridge and game
used the current managed SDK and Windows .NET 10.0.404. Two native processes
exited zero after 779 requests.

The cart entered the crossing and stopped. At tick 150 its committed
velocity was zero. Native Jolt raycasting hit the cart's collider while
the same-tick Detour query still returned a complete straight route with
two corners. All three pedestrians held their position, original route and
cursor. The game observed 61 committed ticks with a stationary cart in the
crossing and at least one pedestrian yielding.

At tick 200 the cart was moving again with 80 native target ticks
remaining. All three pedestrians were still yielding. The saved archive
matched its published slot SHA-256 and contained the contact-preserving
extension. Same-process and fresh-process restores each reproduced 21
selected observations exactly through tick 500. These include all
pedestrian transforms, velocities, route fields and logical UI, plus the
cart transform, velocity and remaining native kinematic target.

The rear bumper cleared the release margin between observations 230 and 245.
By tick 245 all three pedestrians had resumed at horizontal speeds above
1.5 m/s. Each resumed once and arrived at the same original goal with one
navigation plan. Mara, Nell and Ivo were first observed at their goals at
ticks 410, 425 and 440 respectively. Individual yields lasted 172, 162
and 148 ticks respectively.

Minimum committed pedestrian center distance to the cart's planar box was
1.22894 m against a 0.30 m capsule radius. Minimum peer center separation
was 1.05002 m against 0.60 m combined capsule radii. These checks measure
the authored passage at committed native ticks. They cover one cart with
a finite crossing, a stationary interval and three lane-separated
pedestrians. Rotating obstacles, competing carts and a crossing that stays
blocked need separate qualification.

| Artifact | SHA-256 |
|---|---|
| Windows native executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Managed bridge | `86b9aaf68d936482e8f7c095f1fc8000875aecde596a6a45cf0c36982d309539` |
| Cart Crossing assembly | `aedd54c11642259573bbb011b7a608b802f5e3d6af88a05a327fd52ec81cdfda` |
| Component manifest | `9af84542903070ae186f2e61489637cbd2fedf4f6429728670b8a8cac90603cd` |
| Replay runner | `d4f80c465236c8d4cc45c7dad0efcb15c24b39880f9f7b9c45daaa74d3e7d140` |
| Saved checkpoint | `85b61f5a368be71cb8112fae45c6ba6948119410462b65685a351eb1a1f3fba2` |

## Source package and guide discovery

The retained Linux 0.0.572 host was relinked with the combined source-package
catalog and native guides. The native installer and a Windows authoring ZIP
projection agreed with all ten AI and four weather C# files in the checkout.
The projection used retained authoring tools and placeholder native Windows
binaries. All thirteen files shared with the [earlier projection](m2-source-package-authoring-parity.json)
kept their original bytes. The new `CrossingYield.cs` was the only added C# file.

The earlier AI digest was rejected with `-32009` on a fresh project. No
destination or staging directory appeared. The new digest installed all ten
AI files, and the project manifest and world matched their original bytes.
The catalog's `ai-gameplay` link led to the **Moving-obstacle crossings**
section through the native reference service.

| Package artifact | SHA-256 |
|---|---|
| AI source inventory, ten files | `827f9c19d0c73e815b4b72039fe30af63c680d44b70d7f97d5820f090f9e50a2` |
| `CrossingYield.cs` | `06f1ddc5a9ced7d01d5b57ffa2fadbb5721cd181a51838f25766735ce279c88f` |
| Linux project-tool overlay | `78715b7217eef4f7197899cc13aada9bd97c1372bf5c738ed5fae8efb5b978f5` |
| Windows authoring ZIP projection | `8aa920533c4933001ad9446c303ec7f1a50e6f5bd9450aabf188aec7919d85eb` |
