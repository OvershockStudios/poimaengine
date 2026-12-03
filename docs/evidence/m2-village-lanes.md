# Village Lanes native replay

The [Village Lanes verifier](../../examples/village-lanes/README.md#replay)
ran three pedestrians on overlapping routes between two solid doorway
walls. Both variants used the same retained Windows 0.0.523 runtime,
compiled game and geometry. The original variant ran 263 requests and
the coordinated variant ran 667. All three native process lifetimes
ended naturally with code zero.

In the original variant each pair saw the same committed observations,
then later pairs overwrote earlier outcomes. At callback tick 40 the
combined command first predicted less than the configured 0.79 m
separation, between Mara and Nell. Later, native committed centers
came within 0.6000118 m. The two capsule radii sum to 0.60 m. This is
a clearance failure and near contact.

The coordinated variant selected one assignment per group. It recorded
zero predicted peer violations and no tick without a clear assignment.
The minimum observed center distance was 0.792442 m. Minimum measured
center-to-wall distance was 0.643747 m for a 0.30 m capsule and 0.04 m
wall padding. The group rejected 3,954 candidate sweeps against the
four actual wall bounds. The selected moves passed the native
one-tick horizontal capsule checks. Native rays through the center
of the opening and through a wing independently confirmed the gap
and solid geometry. All three pedestrians reached their original
goals with the same stored route corners and plan counts.

The coordinated variant saved at tick 105 while each actor had committed
horizontal speed greater than 1.5 m/s. The durable payload matched its
slot SHA-256 and contained the contact-preserving checkpoint extension.
The same-process and fresh-process restores matched 22 snapshots each
through tick 420, including all three observed world matrices, velocities,
route components, logical UI and the per-tick clearance counters.

The managed checks exercise a four-actor assignment, input permutation,
wall filtering and atomic rejection of malformed input. The native
sample covers three actors, four axis-aligned wall bounds and a flat
navigation surface. General crowd behavior, recovery from a blocked
group, arbitrary geometry and interactive presentation remain separate.

| Artifact | SHA-256 |
|---|---|
| Windows native executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Managed bridge | `86b9aaf68d936482e8f7c095f1fc8000875aecde596a6a45cf0c36982d309539` |
| Village Lanes assembly | `4864927d4861da942a8ced1fe67e98c748b3a681c2616d5fbdf7af7ff8af2dbf` |
| Component manifest | `b882f06d5b1da41391b84fec0e32be7382003d61c32f08f145bda2df9c66a433` |
| Replay runner | `b474d8ab14514eabaef92e274320ebcbf7792e681d3055bde4527abb9472b6f7` |
| Saved checkpoint | `a4a177e38166374c63258e870a12beb444c23d12a8937251a030df4775d9e492` |
