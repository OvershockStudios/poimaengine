# Logical audio verification on Windows 0.0.639

<!-- SPDX-License-Identifier: Apache-2.0 -->

On 2026-12-03, the Windows x64 native install from
`f906a2725e8bb62f22008c12235c29cd88cff9ac` verified the Signal game with the
original Windows 0.0.602 Native AOT gameplay module. The test used guarded
`project adopt-gameplay` and repeated the request against the same project.
The retry reported the same attachment and left the manifest and authored world
byte-identical. The exported descriptor and DLL matched the original publication.

The test ran the relocated bundle's own executable with `game verify`, a
detached suite, and pinned bundle and suite hashes. The original authored
project path was unavailable during verification and was restored afterward.
All 34 assertions in the passing suite succeeded through tick 119.

- At close range, the camera ray hit the screen first. Ignoring the player and
  screen exposed the signal within the same two-metre range. The blocked Use
  action left the voice list empty.
- At tick 106, Use on the unobstructed signal produced one emitting voice with
  handle 1, the expected emitter, and the expected cooked clip SHA-256.
  Repeated observations left the tick and next voice handle unchanged.
- At tick 118, the same voice was retained with zero emitting voices and no
  active clip frame. Another Use at tick 119 did not allocate another voice.
- The wrong-emitter suite exited 4 and wrote a failed verdict with the actual
  emitter. Suites requesting `runtime.audio.replay` or `runtime.audio.capture`
  exited 4 during admission and wrote no verdict.

The independent Windows [verification CLI suite](../../tests/game_verification_cli.py)
passed both groups. The [stdio MCP contract](../../tests/mcp_contract.py)
passed all 21 tests, including equality between the advertised observer list
and admitted methods. The initial MCP attempts exposed two issues in the
qualification wrapper and a stale expectation about the guide section boundary.
The wrapper was corrected, and test-only commit `68b3a1e7` checks the text and
paging of both adjacent guide sections.

These checks cover logical audio state returned by `runtime.audio.voices` at
the recorded ticks. They did not measure device playback, audibility, or rendered
frames. The later renderer-corrected `c38c97dc4eb898bb2af73953c6075c7e4bd08b29`
install has a separate qualification identity.

| Artifact | SHA-256 |
| --- | --- |
| Windows native executable | `6a0dbf5285461de39757b69430b2686e2b0667c8970e60d821b0ebfb6ef3fd2b` |
| Relocated Signal `game.json` | `e07be9dbc8598d201875a69c2960522b67e22494ee7348bce6f2c4da5740d821` |
| Signal `gameplay/native-gameplay.json` | `7eeb20ca855032acf16e79ddafd1c95bc77e6a38f36a682e0b6e47f18c22dd68` |
| Signal `gameplay/Poima.NativeGame.dll` | `a386d5dca154e96ac9b4160b6e5423d8ecc19f5f1523fcbd20c95076ec470ca8` |
| Signal lifecycle suite | `fcfad2d8a7c20109052a8b5c62c042a67b464f427f091b0504a2f44ff3a2f806` |
| Signal lifecycle report | `24e792ba05fd54b65208195243c54698d14d8898e9c3a4203928e2bd08a17772` |
| Signal wrong-emitter report | `c4bf7f7dda1c9c2e7ccdacb8f8949f397ab3bbc86cf905b20b3a295dc79eebe0` |
| Independent verification CLI report | `b9973e071f9d68ad3143ed7f1466f23f2503c3bc7c2d119ffaff7ae4584c8b28` |
| Passing MCP test log | `05c03bbc62c7a1e094e05ed8111dde39905852242ec78aec72370f54ead593a5` |
