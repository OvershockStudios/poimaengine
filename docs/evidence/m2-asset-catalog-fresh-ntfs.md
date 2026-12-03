# Fresh Windows asset catalog reads

<!-- SPDX-License-Identifier: Apache-2.0 -->

The Windows catalog reads each sidecar through one checked native file
handle. The handle supplies the file type, reparse attributes, link count,
length and bytes. The extra-byte read checks the length boundary. Catalog
entry checks and the JSON label rules still apply. Each request reads fresh
label bytes from the asset store.

## Matched timing

One Windows x64 process compiled both catalog implementations from the
baseline `e65c07d06ed16644845f53d467cfb484b7eeb801` and candidate
`8042b915410b3cb66d4b35015badb1cbc75701b0`. It read the same existing
4,096-entry NTFS store. Each query had separate warm-ups and eight matched
pairs in alternating order. The JSON results matched in every pair.

| Warm query, two-entry page | Baseline median | Candidate median |
| --- | ---: | ---: |
| Sparse first page | 1386.964 ms | 719.194 ms |
| No matching name | 1707.470 ms | 926.110 ms |
| Unfiltered first page | 13.684 ms | 13.581 ms |

These native in-process timings include enumeration, label parsing and
result construction. They exclude RPC, process startup, UI work and cooked
package decoding. The fixture uses synthetic package filenames and real
label sidecars. Cold startup and larger stores have separate costs.

A separate Windows comparison matched all 17 scratch-store cases, including
a same-size label edit with restored write time, an out-of-directory label
hard link and its removal, reparse points, invalid JSON and UTF-8, and the
exact length bound. The correctness cases compared both catalog implementations
against the same changed files.

| Timing artifact | SHA-256 |
| --- | --- |
| Thin native comparison executable | `fda8aff6cbfcf2c0b0afb68f5b50982aa372e27634b7cd270b2303b0b4a94233` |
| Raw paired timing results | `eac0a4b423b637788576466d1a26f83aeace55b9ff002d1e275fa0df9151d9e4` |
| Mutation results | `a6b53941973df2a9ddb1cdc29779f29e46337e056f313a32977f54f36a560ab4` |

## Complete Windows asset contract

The isolated 0.0.519 CLI was compiled from exact candidate
`8042b915410b3cb66d4b35015badb1cbc75701b0` with source tree
`b4cd6af8f3de2715d8637a345eeb92f0973bb2c7`. The serial cross build
installed successfully, exited zero, and restored the clean shared
source anchor. The staged Windows CLI and its audio DLL matched the
compiler owner's hashes.

Native Windows Python ran all 15 cases in the unchanged
`tests/asset_contract.py` from that revision. The suite passed, including
catalog pages, name search, a reader beside the writer, same-owner label
changes and external hard links, and the existing model, image and audio
asset contracts. The separately retained 0.0.512 CLI control passed the
same native suite. Its four recorded asset reports matched those from
0.0.519.

The first control attempt exposed an isolated staging dependency on
`phonon.dll`. The version check produced no output and the owned
processes were closed. The verified DLL enabled the control to run.
The first WSL interop run then found that DrvFS restored the test's
fractional timestamp to a whole second. The raw failure remains
retained. Native Windows Python restored the exact timestamp and
passed the original suite. A fixture-only follow-up
`5d3b179a` selects an exactly representable timestamp before the edit
and keeps the exact equality assertion. All 15 cases passed again
through WSL against the same 0.0.519 PE.

| Complete-suite artifact | SHA-256 |
| --- | --- |
| 0.0.519 Windows CLI | `ec46da9340c4ee6feda7c7d213f585307976576030287f1c67be18839fee7c32` |
| Native Windows suite receipt | `b36216d5fe3e35d3fb561e96c79cdd786aa8d878ce7a54ab9148b93dab3ba6eb` |
| Corrected WSL interop suite receipt | `6b774ecc14f7eb9180e4bad7ad3825b58baa6e62f55e98f4f4fc1cf35f9e0157` |
| Native 0.0.512 control receipt | `dedaa524fb1cad2fa08037376043a152c67ca8345707a52142283c38d6dd22c1` |
| First interop failure receipt | `a1f69b6ce76b4b9a45bbb253ce352f835a3f0301fc1d741e07a36ea6a6fbd3f8` |

## Linux regression on the integrated source

Commit `8f1d19c7de3e85a353b943d6a88a2bb7dd224eca` built and installed as
0.0.523 on Ubuntu x86-64 with Clang 21.1.8. All 33 selected tests from the
303 registered CTests passed. The installed CLI then passed all 15 cases in
`tests/asset_contract.py`, including four catalog cases. A separate installed
audio test reproduced the foliage continuation after restarting the native
process. These checks cover the Linux headless workflow. The Windows timing
measurements above used NTFS.

The installed ELF SHA-256 was
`c7fd1d9ea7c79b2e28070b76a0c037689b82a98bb428927d4fbf2072002d9a86`.
The qualification manifest covering the test receipts had SHA-256
`24dfa849527b201906fa686b36b10c673a29b79189129a26417dd075b1d6ea71`.
