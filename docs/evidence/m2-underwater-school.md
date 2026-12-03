# Underwater School native replay

The [Underwater School verifier](../../examples/underwater-school/README.md#replay)
ran five primitive swimmers in a surveyed flat basin on retained Windows
Poima 0.0.523 with hostfxr 10.0.15. The bridge and game used the current
managed SDK and Windows .NET 10.0.404. The run completed 1,261 requests
with two natural zero process exits.

A native water survey found the same −4 m floor and 0 m surface at five
locations and a dry point beyond the basin. The runner authored those
measured levels into gameplay state. The bound water plan stayed the same
throughout the replay, and native observations at all five swimmers
confirmed they stayed submerged. The school used 3,314 forward sphere
casts and 3,600 one-tick movement casts over 720 simulation ticks.
Native sphere hits at four separate solid walls initiated four turns.
No committed movement tick needed a hold.

All five swimmers followed the shared heading in four directions.
The verifier required each measured horizontal displacement to have
a direction dot product above 0.94 with the settled heading in at least
one observation per direction. Minimum committed center separation was
0.85163 m against a 0.48 m combined sphere radius. Maximum center
separation was 2.42745 m. The closest observed center margin to the
surveyed top or bottom was 1.45 m against the 0.35 m authored depth clearance.

The save was made at tick 208 while the first turn was still active.
The archive matched the native slot hash and contained the
contact-preserving checkpoint extension. Same-process and fresh-process
loads each reproduced 27 selected observations through tick 720 exactly.
The comparison includes observed world matrices, native velocities,
stored preceding positions, heading and counters, native water samples
and logical UI.

An initial snap to the travel direction exceeded the native 20 rad/s
angular target limit. The corrected sample turns the diagnostic bodies
toward their desired rotations with a 0.25 rad per-tick limit. A later
attempt used the reported velocity of completed one-tick kinematic targets
and traveled too slowly to reach a wall. The corrected game measures
actual displacement from the preceding committed position, which it
retains in each swimmer's typed component. Managed checks separately cover
order independence, separation, depth clearance and atomic validation.

The test covers a stationary surveyed water envelope and native
solid boundaries. The visual implementation uses stock box markers.
Dynamic water adaptation, animal animation, interactive presentation and
larger schools need separate qualification.

| Artifact | SHA-256 |
|---|---|
| Windows native executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Managed bridge | `86b9aaf68d936482e8f7c095f1fc8000875aecde596a6a45cf0c36982d309539` |
| Underwater School assembly | `90c6f6a573e9847d2e237749a717f13906aafeb9fa6774be30f6691cef82b55f` |
| Component manifest | `5dcf8a8f71e776426a4a1dba2f8f2b59134d6c62f0f2e7ff07d279e543a29ea9` |
| Replay runner | `0203212bb8b778ec693ef565b49ecf41a62b94e2f97c92df100589c5e2e3a960` |
| Saved checkpoint | `6ffe01106fd18d1cb8184ac95c57f7402b2265b37a0645624ea3beef88c2f83c` |
