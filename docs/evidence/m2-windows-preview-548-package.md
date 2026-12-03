# Windows Preview 0.0.548 package and installed checks

<!-- SPDX-License-Identifier: Apache-2.0 -->

The internal Windows x64 package used exact source
`061003bec63427b70a25aa810025ed3bcb38eccd` and its prebuilt native install.
An independent audit verified all 519 engine archive members, the launcher
archive and the bundled Collection Room runtime against their inventories.
The Editor, Launcher, C# SDK and managed bridge carry the same source commit.
The native CLI reported 0.0.548 and the installed descriptor advertises
600-byte gameplay services. The source-built Native AOT Collection Room
export passed native inspection.

| Artifact | SHA-256 |
| --- | --- |
| Original 0.0.520 engine ZIP | `8447907a141bbd6e44ac6ffe7dff0ff0275028d9fb8652854152c6e0bb9d4e8e` |
| Candidate 0.0.548 engine ZIP | `75ec40c1189ee094756ec959e8928f32d3e2af43b41fb5e1db896a6de9bc3518` |
| Candidate 0.0.548 engine inventory | `3d16b964e832d67764cc08e5e1dc49d9e1e03cdd50e78ad512747398c59e169e` |
| Candidate 0.0.548 launcher ZIP | `bb4007670e3d3beb0520c788eb54ded978f0c7435f1b39cba832ba4a3fb4d8d7` |

The first producer failed before Native AOT when WSL refused to launch
the embedded publisher executable extracted without owner execute
permission on ext4. Granting that permission preserved its SHA-256.
The next attempt reached Windows MSBuild but failed with CS0006 for the
missing gameplay reference assembly on the UNC path. The identical tracked
sources built the sample successfully with fresh NTFS intermediates. The
remaining frozen release functions verified the original native install,
exported the sample and assembled the ZIPs. The independent audit also
needed owner execute permission on its staged CLI copy to query the
Windows version. The archive and executable bytes stayed unchanged.

The [controlled-feed test](../WINDOWS_LAUNCHER.md#qualification) passed
13 cases with the original 0.0.520 archive and this 0.0.548 candidate. It
launched both native CLI versions and exercised interruption, corrupt
archives, member hash rejection, activation, rollback hold, reactivation
from cache and exact-version project recovery. The final active engine
was 0.0.548 with 0.0.520 retained as the previous version.

The installed Creator backend compiled an edited starter through the
Windows SDK. Two independent 16-tick headless runs used the same prepared
assembly and initialized `Uses` to 43. Idle preserved that value and
horizontal position. Move-and-use advanced `Uses` to 45 and moved the
player 1.066 m forward. The project revision and world and manifest
hashes matched before and after. The first headless harness failed to
resolve an overloaded method by name. Selecting its actual signature
allowed the same installed backend to run without changing the package.

The exact installed Editor opened a starter on a WSL share in a
windowed check. Creator reported that C# gameplay source changed during
the preview build and did not start a CoreCLR preview within 150 seconds.
The checked source retained its intended contents, and the trigger for
the guard remains unverified. A separate Windows-local NTFS starter
with matching C# source and project file bytes passed with the same
installed Editor. The windowed **Build C# and play** action started a
live CoreCLR session with `Uses` initialized to 43. The native Vulkan
game view reported five presented frames. Stopping preview preserved
the saved project revision and world, manifest and C# source hashes.
The Editor exited normally. This check covered human-initiated preview
on the tested NTFS volume. Agent-driven preview and frame timing were
outside its scope.

The feed, installed backend and archive checks ran on an existing
Windows development machine. Public download, clean-machine installation
and first-time Creator use remain separate qualification.
