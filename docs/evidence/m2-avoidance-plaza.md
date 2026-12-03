# Avoidance Plaza native replay

The [Avoidance Plaza verifier](../../examples/avoidance-plaza/README.md#replay)
authored five open-floor projects and followed actual compiled gameplay
on retained Windows Poima 0.0.523 with hostfxr 10.0.15. The managed bridge and
game used the current SDK with Windows .NET 10.0.404. Six headless
processes exited zero after 18,005 native service requests. Each original
scenario observed 400 committed ticks.

| Scenario | Requests | Ticks with adjusted velocities | Minimum center distance |
|---|---:|---:|---:|
| Solo | 2,010 | 0 | No other pedestrian |
| Opposed | 7,564 | 80 | 0.79090 m |
| Crossing | 2,810 | 85 | 0.79024 m |
| Near miss | 2,810 | 0 | 0.90018 m |
| Stopped | 2,811 | 86 | 0.79173 m |

Both capsules have a 0.3 m radius. All moving actors reached their
destinations on their original stored routes. The solo and near-miss
cases kept Mara's straight path. Each stopped-case pose retained Ivo's
initial horizontal position. At tick 0 a native Jolt ray from Mara
hit Ivo's capsule at about 4.50 m. The same-tick Detour query still
returned a straight two-corner route and no declared navigation obstacle.
Mara passed the capsule through compiled local steering.

The opposed case saved at tick 62 after steering began, with actual
horizontal speeds of about 2.398 and 1.7985 m/s. The verifier hashed the
published archive and checked that it carried the contact-preserving
profile. Same-process and fresh-process loads each reproduced all 339
selected observations exactly through tick 400. The comparisons include
complete selected game fields, both route components, both actor world
matrices and native velocities, and the logical UI.

Managed checks separately verified stable actor ordering, an unchanged
near miss, steering around a stopped actor, and fallback on an initially
overlapping pair. This record covers one pair on an open baked floor.
General crowds, static boundary-aware avoidance, physical input, interactive
presentation and cross-runtime determinism need separate qualification.

| Artifact | SHA-256 |
|---|---|
| Windows native executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Windows hostfxr | `2c14e9b4a540d98971b60cbaffcdde4f22328bd24bf75b68aa9e6bee13c2ca25` |
| Managed bridge | `86b9aaf68d936482e8f7c095f1fc8000875aecde596a6a45cf0c36982d309539` |
| Avoidance Plaza assembly | `fb00543e4ae706ca67a837f9d6d8a206088bf2b371461accd11e153910567732` |
| Component manifest | `0cb05f671dcbfeda66fcb7612a885117b67d966d742d1842f47dab3552d56402` |
| Replay runner | `199a5c6d6e2bc5458fa3c874b170bbcff593615b91c86d02646104dc9d8d8ee9` |
| Opposed checkpoint | `73204722bead83394b60d637e2075081d406356a9c2e6bd54b6129ce909f153f` |
