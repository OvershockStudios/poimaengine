# Cooked animation channel metadata qualification

Poima 0.0.496, schema 266, adds the
[cooked channel metadata page](../ANIMATION_ASSETS.md#read-cooked-channel-membership).
A page returns up to 64 rows for the exact cooked model hash and resolved
clip index. Each row gives its channel index, target node, TRS path,
interpolation, and key count. Page construction scales with the requested
rows. Each call still validates and decodes the existing cooked package.

## Ubuntu headless

The native contract passed after removing the source from a fixture with
two newly authored takes. It verified cooked hash and clip selection,
continuation and empty pages, exact row parity with detailed channel reads,
and rejection of invalid selectors, missing assets and tampered packages.
The adjacent `asset_references_contract` and `contact_shadow_contract`
tests also passed.

The larger fixture added 15 analytic finger nodes to the
[pinned CC0 Knight](../CHARACTER_LIBRARY.md#original-source). Its cooked
package had 72 nodes, 76 takes and 8,467,348 bytes. Four pages matched
all 246 detailed channel rows field for field. The resolved takes were
`Idle` at index 36 and `Walking_A` at index 72, each with 123 channels
split across pages of 64 and 59 rows.

| Stage on the same .496 executable and Ubuntu host | RPCs | Fresh derived output | Repeated stage |
| --- | ---: | ---: | ---: |
| Previous recipe using detailed channel reads | 251 | 131.551 s | — |
| Recipe using discovered metadata pages | 8 | 4.346 s | 4.792 s |

The timer covers the grip stage, excluding process launch and source import.
Both fresh runs used the existing cooked input and created the same derived
package. The repeated run reused the derived package in the same service
session. The 251-call replay captured native requests and responses. The
8-call measurement recorded the calls and replies in the staging harness.
The parity checks after the legacy timer add six calls outside the measured
stage. These times describe the measured fixture and operation.
[Hand-grip validation and earlier baseline](static-hand-grip.md)

## Windows headless

The Windows x64 .496 build from `b14bd3c8` passed the same three
contract tests. The source-free metadata fixture verified two authored
takes with two channels and one channel respectively. Page rows matched
the detailed API. A modified package under the expected hash was rejected,
and restoring its exact bytes restored the original result. The larger
fixture and timing table above describe the Ubuntu run.

The Windows executable also staged and replayed the segmented grip through
75 service requests. Seven sampled poses and two byte-identical archive
pairs reproduced the [grip fixture](static-hand-grip.md). An initial
wrapper invocation stopped before launching Poima because its staged tree
lacked the expected CMake root marker. The rerun used the same executable.

## Artifact identities

| Artifact | SHA-256 |
| --- | --- |
| Ubuntu x86-64 CLI, Clang 21.1.8 | `66e01753586c96aee61cfec507ca80dbd5b37b117edfd3a5eac065fc6a2d83b9` |
| Windows x64 CLI | `c30f850c737279d35d023e45e1b24852d332cba3e163cfa85c2f4fcf94d7d4f3` |
| Larger cooked input | `5ed749ff3a81000c1c144b68a3d2fb85fa435d0be949ef42eee7e1a527700976` |
| Derived cooked grip, both routes | `da93a5ae3e38abbb73f4f0262cabd16e4ff8845a640a810058ab670631b5e5e0` |

Run the source-free contract against a native build with
`ctest --test-dir <build> -R '^asset_animation_channel_metadata$' --output-on-failure`.
