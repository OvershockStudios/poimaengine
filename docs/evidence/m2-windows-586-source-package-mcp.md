# Windows 0.0.586 source packages through MCP

<!-- SPDX-License-Identifier: Apache-2.0 -->

A standalone Windows x64 CLI built from
`c4f87cad2aa69fd9ffd39d596f6f2b9504d2863e` listed and installed the
built-in AI and weather source packages through stdio MCP. The client
used `poima_call` to read the catalog, `poima_reference` to read its
guides, and `poima_source` for guarded installs. The project was fresh
and the MCP client invoked no shell tool.

| Package | Installed source | Catalog guides |
| --- | --- | --- |
| `poima.ai` | 10 files under `gameplay-src/ai` | `ai-gameplay`, `ai-behavior-tree` |
| `poima.weather` | 4 files under `gameplay-src/weather` | `weather-cycle` |

The Windows MCP checks reconstructed all eight embedded guides from
bounded pages and matched their source hashes. Installs matched the
catalog's per-file hashes, rejected stale guards and conflicting files,
and returned an inert receipt on exact retry. The CLI package suite
passed 72 cases. The retained Windows 0.0.560 control listed only the
animation and cinematic camera packages.

The test used `poima.exe` copied to a fresh folder, with the same
SHA-256 as the linked executable. The first Windows trial passed
guide retrieval on a WSL UNC share. Its package test stopped while
creating a hard-link fixture with WinError 50. The same executable
and tests passed with the project fixtures on local NTFS.

The executable is 34,670,080 bytes with SHA-256
`313e95fdb545893b71b8e2ce163d3bc135d7ef4e0050b9ad62ddbcdfebd41a51`.
The pinned LLVM-MinGW Clang 23.1.2 toolchain targeted Windows x64.
The cold Ninja build completed in 307.7 seconds with one worker.

## Reproduce the authoring checks

Configure the frozen source with `cmake/windows-llvm-mingw.cmake` and set
`POIMA_LLVM_MINGW` to the pinned toolchain directory. Use the Release
configuration with `-O0 -g0 -DNDEBUG`
for C and C++. Set `POIMA_BUILD_MODULE_LAB`, `POIMA_BUILD_TESTS`,
`POIMA_BUILD_RENDER_SMOKE`, `POIMA_BUILD_EDITOR`,
`POIMA_BUILD_DESKTOP_BRIDGE`, `POIMA_ENABLE_VULKAN_PROBE`,
`POIMA_ENABLE_SIMULATION`, `POIMA_ENABLE_AUDIO`, `POIMA_ENABLE_GAME_UI`,
`POIMA_ENABLE_NAVIGATION`, `POIMA_ENABLE_MANAGED_GAMEPLAY` and
`POIMA_ENABLE_NATIVE_GAMEPLAY` to `OFF`.

```sh
cmake --build <configured-build> --target poima -j1
```

Copy the executable to a fresh folder. From the matching checkout on
Windows NTFS, run the package contract and the two scoped MCP checks.

```powershell
$poima = 'D:\Qualified CLI\poima.exe'
python tests/source_package_install.py $poima --output .\source-package-receipts
@'
import runpy
import sys
import unittest

sys.argv = ["tests/mcp_contract.py", sys.argv[1]]
case = runpy.run_path(sys.argv[0])["McpContract"]
names = ("test_engine_reference_pages_match_built_public_guides",
         "test_project_files_are_scoped_and_guarded")
suite = unittest.TestSuite(case(name) for name in names)
raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
'@ | python - $poima
```

This covers the authoring CLI and configured native MCP tools on one
Windows machine. Launcher installation, the Creator interface, agent
provider sessions, and compiled gameplay execution have separate
qualification.
