# Optional gameplay source over Windows MCP

<!-- SPDX-License-Identifier: Apache-2.0 -->

The Launcher-installed Windows x64 0.0.602 executable listed optional AI
and weather source in a fresh project over stdio MCP. The installed
executable came from the 0.0.602 engine ZIP, and its SHA-256 matched the
release inventory. The Windows process PATH contained only the system
directories. Probes found no `dotnet`, `cl`, `msbuild`, `python`, `node` or
`git` on that PATH. A scripted client supplied MCP requests directly.
It used an owner-configured `precompiled_only` profile with the shipped
Collection Room runtime.

The installed executable returned the AI guide pages, then refused its
optional source install with `-32004` and “C# gameplay authoring requires
a build tools profile.” A follow-up ran the byte-identical Windows CLI
from its retained native installation. It reconstructed all three
package-linked guides from 41 pages, matched their SHA-256 to the frozen
0.0.602 source and reproduced the install refusal for both packages with
fresh guards. The MCP process closed normally and the package directories
remained absent.

| Catalog package | Files | Guide | Pages |
| --- | ---: | --- | ---: |
| `poima.ai` | 11 | `ai-gameplay` | 21 |
| `poima.ai` | | `ai-behavior-tree` | 6 |
| `poima.weather` | 4 | `weather-cycle` | 14 |

The source fix admits embedded package installation in an existing
precompiled profile. The service still checks ownership, the manifest
and world guards, the exact package identity, and conflicts with creator
files. Other gameplay source editing and compilation continue to use
their existing profile permissions.

The fixed behavior was checked through native stdio MCP on a Linux
0.0.592 water-sample build from `795160d5` relinked with the changed
`development_service.cpp` object. The original binary failed the new
precompiled-profile regression with the same error. The relinked binary
installed both packages under the precompiled profile, rejected a wrong
package digest and conflicting files, and left the exact retry inert.
The regression also checked that arbitrary source reads and writes,
compilation and publishing remained blocked in that profile. The existing
configured build-profile MCP test passed on the same relinked binary.
Run those two cases from `tests/mcp_contract.py` on a build containing the
fix to repeat the checks. The original Windows ZIP predates this fix.

| Artifact | SHA-256 |
| --- | --- |
| Windows 0.0.602 engine ZIP | `e114377b723f27639ee857f574ecffd94f906270e7aaf12b2a5bd47a626cbf91` |
| Windows 0.0.602 native CLI | `9c94931ab4a65fb2dee3f0de874307be712d3945bbdd7e419ffc9aaadea0602e` |
| Linux relinked regression CLI | `ab2ab77257fb960d3ff55a4706408ad91d154db313366899f9cbeaa424f699af` |

## 2026-12-03 Windows 0.0.607 follow-up

Both source-package cases in [the MCP contract suite](../../tests/mcp_contract.py)
passed against the exact Windows x64 0.0.607 headless CLI from
`7b7eb8b8a3ed387ece8a6f0c5748e4c67d819c38`. The build used LLVM MinGW
Clang 23.1.2 in Release mode with `-O0 -g0 -DNDEBUG`, one Ninja worker,
and link-time optimization disabled. The test client used fresh NTFS
projects and real stdio MCP. Both cases completed in 2.45 seconds.

In the precompiled profile, `poima_source` installed the pinned
`poima.ai` and `poima.weather` bytes. The tests verified each file hash,
rejected a wrong package digest and conflicting creator source, and
checked that an exact retry left file timestamps unchanged. Source reads,
source writes, compilation, and publishing remained unavailable in that
profile. The build-tools profile passed the guarded source and package
operations, including stale revision and conflict rejection. Its tool
slots used fingerprint fixtures.

The tested executable SHA-256 was
`33db42f21699195714c2093920da0663dd3d1e529e3af48836a534760771ade7`.
This follow-up covers headless Windows authoring. Launcher installation,
Creator UI, and gameplay compilation were outside the 0.0.607 run.
