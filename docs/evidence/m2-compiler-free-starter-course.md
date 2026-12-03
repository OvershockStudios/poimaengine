# Compiler-free starter course qualification

<!-- SPDX-License-Identifier: Apache-2.0 -->

On 2026-12-03, a local stdio MCP client applied the
[jump-and-finish recipe](../CREATOR_GAMEPLAY.md#add-a-jump-and-finish-course-without-a-compiler)
to a fresh NTFS project using the Windows x64 0.0.602 runtime from the
[internal package](m2-windows-preview-602-package.md). The project had the
starter C# files and no attached gameplay module. The configured
`precompiled_only` profile advertised candidate verification and omitted C#
source editing and publishing.

The test sent the guide's actual edit and suite payloads. The native owner
rejected a stale world revision, previewed the complete edit without saving,
and committed it in one revision. The client saved the suite through
`poima_checks`, then used `poima_build` to export and verify a candidate. Both
groups passed all six observations. The candidate retain operation saved the
same report bytes beside the kept checkpoint. The manifest and all starter
C# bytes matched their original hashes.

| Observation | Tick | Actual |
| --- | ---: | --- |
| Walking stops at the barrier, Z in metres | 78 | 0.46794 |
| Jump rises above the barrier, Y in metres | 61 | 0.54634 |
| Arrival past the gate, Z in metres | 114 | −2.92922 |
| Arrival on the pad, Y in metres | 114 | 0.11069 |
| Arrival between the posts, X in metres | 114 | 0 |
| Collider under the arrival point | 114 | Authored finish pad, entity `00000000000000000000000000000069` |

An independent Linux 0.0.599 headless owner replayed the two input sequences
and matched these six selected observations exactly. Its candidate export was
rejected because that Linux build lacks a renderer. The Windows candidate
export and verification used the retained Windows runtime.

| Windows artifact | SHA-256 |
| --- | --- |
| Native CLI | `9c94931ab4a65fb2dee3f0de874307be712d3945bbdd7e419ffc9aaadea0602e` |
| Saved suite | `383f72d6bfaf9720033eb9dc002ed73d1f44d8e33075bf924666ecb9baee4ebe` |
| Candidate manifest | `cdd4adfc0b4f9e0fb95f39d68bc41dd32828ddab0996d3d62d3ed8a787d07df4` |
| Candidate report | `e6a915a3ddda56f0ca537e7aea38b66b9042d1d752f240b57770970dda13cde5` |

The scripted client exercised the shipped authoring routes without invoking a
compiler. A [separate Creator trial](m2-creator-standalone-agent.md) qualified
the connection settings shown for Codex, Claude Code and Antigravity. This
course trial covered the native edit, physical arrival, export, verification
and retention. Live provider turns, new-machine setup, rendered play, and an
automatic win state were outside its scope.
