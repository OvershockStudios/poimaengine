# Routine Yard native replay

The [Routine Yard replay](../../examples/routine-yard/README.md#inspect-and-replay)
ran from fresh authored primitive geometry on Windows with the retained 0.0.523
native executable (Clang 23.1.2), hostfxr 10.0.15, and a bridge built with the
0.0.529 SDK. The managed build used .NET SDK 10.0.404. The verifier completed
156 native service requests in two processes that both exited zero. It also
checked that the durable checkpoint payload matched the native slot's SHA-256.

The native ray hit the solid divider on the direct Garden-to-Workshop line.
The keeper followed a five-corner native path and arrived at the Workshop.
The accelerated clock crossed 22:00 through ordinary ticks and triggered the
walk to Home. During a Gate interruption the clock crossed midnight, keeping
the Gate route and the Home schedule. The run saved at tick 1,066 with the
keeper partway to the Gate. Advancing to 06:00 scheduled Garden while the
keeper continued to the Gate. Releasing the interruption made it walk to
Garden. Restoring in the same process and then in a fresh process reproduced
the checkpoint and tick 1,907 observations exactly across all gameplay
fields, the keeper world matrix, route floats/cursor and logical UI elements.
Those comparisons measure selected observations.

| Arrival | Tick | Keeper X / Z (m) | Fixed-camera coat center (px) | Teal pixels within 11 × 11 |
| --- | ---: | ---: | ---: | ---: |
| Workshop before 22:00 | 421 | 3.9199 / 0.0790 | 773 / 296 | 121 |
| Home after 22:00 | 1,020 | −3.8998 / −4.9625 | 533 / 201 | 121 |
| Gate after sunrise | 1,487 | 3.8936 / −4.9995 | 747 / 201 | 121 |
| Garden after release | 1,907 | −3.9315 / −0.0661 | 508 / 293 | 121 |

All four 1280 × 540 Vulkan readbacks used NVIDIA GeForce RTX 4070 Laptop GPU
forward rendering, with zero NVRHI errors. The other three station projections
contained zero teal pixels in each image. The original 960 × 540 framing
failed the Home color check because the UI panel covered the keeper. The
successful run used a wider capture and a narrower panel. The full reproduction
writes original requests, replies and BMPs to its chosen project directory.

The standalone managed test covered all 1,440 local minutes, same-activity
interruptions, source array ownership, dense and single-entry schedules, and
malformed inputs. Physical input, interactive window presentation, Native
AOT, and broader simulation and performance remain separate.

| Artifact | SHA-256 |
| --- | --- |
| Windows native executable | `7e7ecec9569c01bc18dd9f7225880be893f665293192be8a6c953235d08e373c` |
| Windows hostfxr | `2c14e9b4a540d98971b60cbaffcdde4f22328bd24bf75b68aa9e6bee13c2ca25` |
| Managed bridge | `ce51e785a503df51c524f7323e5d00cb5b7b7e5f12e0a52777a8046ba7384b8d` |
| Routine Yard game assembly | `6baea1054c2dca6053db5eb0a11f1677f62da9a122a9f3b88eda0d218336ee6f` |
| Generated component manifest | `6fd03ba30f7d8c135b46a4ea5e7c70125daf83e98b59dae3a6dbd238e19d3f7f` |
| Replay runner | `65508b7ad42df93eecb3ffeb0abca534726b285dcb74d8748aec41059599a2ad` |
| Saved checkpoint | `2b305a43c91ec2781dc4ba340a4d5e35211c933ce0574637c679b842914856a4` |
| Workshop BMP | `c8f224da07095dfedf24cfbcff2915b90553fbd85ea127793534221842e3067f` |
| Home BMP | `316f0d2f5ab8193d3fb115aac6bc3d0548181216b5fc04ac5dc7a1ba16f32860` |
| Gate BMP | `48270452200ef8ad225f592758989c51f829acfc687c254c8f30974a3971a881` |
| Garden BMP | `c77ab9cf687d3b51ae54ca3921b8c08df3ed8208afad9d41f15294d19807677a` |
