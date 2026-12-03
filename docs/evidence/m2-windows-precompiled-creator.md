# Verify a Creator project without gameplay build tools

<!-- SPDX-License-Identifier: Apache-2.0 -->

The Windows package can edit scene content and export a standalone game
using its installed engine. Native AOT publishing of new C# gameplay
requires the Microsoft tools listed in the [Windows setup guide](../WINDOWS_PREVIEW.md#build-c-gameplay).
A creator who skips their installation still gets a profile for guarded
gameplay checks, verified builds and retention.

The [0.0.520 package trial](m2-windows-creator-package-520.md) verified the
compiler-free profile with the matching launcher, Editor and native runtime.
The sections below record the earlier 0.0.505 package and overlay trials,
including reopening Creator with the build tools available.

## Retained package baseline

The original installed 0.0.505 package created a starter after **Create
without build tools** on an inactive Windows desktop. The workflow had no
profile for the new project. Its native agent requests to read and write
a verification suite both returned `-32004`. A separate direct CLI
cohort checkpointed and exported the same starter form, with its C#
source present and no attached module. The cohort supplied a test suite
and verified its relocated bundle with the authored project hidden.
The controller reached 1.0008333 m on the scene Z axis after 15 input
ticks. The package could already execute this check.

Both cohorts ran on the development Windows host. The process PATH
contained Windows and System32 only, and did not resolve .NET, MSVC,
DXC, glslangValidator, CMake or Ninja. The isolated desktop cohort used
a fixture-owned .NET executable copy held open without sharing to
exercise discovery recovery. System installations and the graphics
driver remained in place. Import table inspection found `vulkan-1.dll`
in the native CLI and desktop bridge. Masking the Vulkan SDK kept the
system loader available. Windows hosts with the loader absent are
outside this witness. [Khronos Vulkan loader documentation](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderApplicationInterface.md#directly-linking-to-the-loader) The earlier
[0.0.505 release test](m2-windows-creator-preview-505.md) provides the
unmodified launcher install evidence separately.

## Installed 0.0.505 workspace overlay

An isolated copy of the retained installation used the 0.0.505 source
anchor `e18f79128cf3e4c4ba248d41bebb656d167d96ec` plus the feature
overlay `ab07e6d12b151a4da2561707bb87b869ce5a4f64`. The overlay replaces
the Editor assembly, native host bridge and CLI. The release launcher
and bundled runtime used for verified export stayed byte-identical.
The compile used the serial Ubuntu cross build slot and restored the
sealed source anchor after a natural exit of zero.

On a fresh inactive Windows desktop, the real Creator Home accepted
**Create without build tools** and configured the compiler-free
`creator` profile. A scripted local process called the packaged
native MCP adapter, with no provider connection. The checks tool refused
a stale suite hash, wrote the intended movement suite, and read the
matching digest. The build tool refused C# compilation and Native AOT
publication before admitting any jobs. The same tool ran a passing
candidate, replayed its guarded receipt and retained the verified
snapshot. The verification result and runtime bundle identify the
same authored revision.

After the fixture released the unavailable-tool condition, **Check
again** found the existing Microsoft tools. **Reopen with build tools**
enabled C# publishing, source access and native module attachment under
a new profile fingerprint. A new agent owner read the original suite
digest and real starter source. The detached game ran after moving the
bundle and hiding both the original project and captured source tree.
A fresh game owner observed the same forward movement and closed cleanly.

The first recovery attempt exposed a test overlay mistake. The overlay
hardlinked the authoring pack, which its native pinning rules reject.
A retry copied the inventoried pack files as regular single-link files.
The supported package validation stayed enabled. Baseline and failed
fixture receipts were retained.

| Artifact or receipt | SHA-256 |
| --- | --- |
| Baseline native verification report | `8d8a5e8f959bc558e7d06beb994bd668850081419599e918e6178d7c79568be0` |
| Baseline no-profile refusals | `14af7981569aacf612e9793bad3009236adf58ee9d300978c9287c5fe2344276` |
| Tested overlay Editor assembly | `3ff54b79545facc56d76ac4c08798a93b6af4a97fbf85a2f90c6dd1bab701924` |
| Tested overlay native CLI | `5f9506d52d8918b1698e86e6fd85095c216a2b288d8dc347786abf9c3a18aff9` |
| Tested overlay native desktop bridge | `283fc2c78e0f1340969aee40b7d0fc6ac74da171579ffd000699b52deb7d61f6` |
| Installed workspace setup and reopen | `ad1f2698f5eb8ba1ab087b098ca5c585eee5b5a79ff46fc5b3564123ab97425e` |
| Agent and detached game evidence | `6e22f6329e0488225dd840b4d6ccd33feadd0e5e1bcbe1f17f53a2fe871e1a96` |
| Complete agent wire transcript | `fa4cf6f1e5cf07a4cf49b74a8df0f1d02efb2cd8a8c8e68abac721d6a43fb748` |

The 0.0.505 overlay witness covers a masked process environment and controlled discovery
failure on the existing Windows host. It covers actual precompiled
verification and the authority restored by reopening with build tools.
A fresh Windows machine, prerequisite installation, a new C# publish,
hardware presentation and a connected provider were outside this run.

## Mixed-profile scope correction

The final 0.0.505 qualification overlay
`2949a36aec3c90802f25239874e54e1769ebd44f` checks both the current
world and the requested C# project path. The most specific configured
project root determines the capability. Equal roots use the
compiler-free restriction when one profile declares it. A creator in a
compiler-free world cannot use another root's full profile to compile
or publish. Its discovery response lists the matching compiler-free
profile. A distinct full root retains its existing compiler access.

The Windows native profile fixture passed with the full root outside
the compiler-free root and with the full root nested inside it. Both
configurations passed with the full and compiler-free names first in
turn. The test exercised refusal from each side of the boundary and
an accepted real child compile-shaped job for the full owner. This
fixture exercises process admission and dispatch. Three existing
symlink probes were skipped on the unelevated Windows host.

The first combined build exposed the focused test target's missing
link dependency on the project services. Its test-only CMake target
now links the core alongside the development library. The subsequent
production CLI and bridge build installed successfully. Its outer
wrapper tried to copy the focused executable before the separate test
link, then restored the clean source anchor. The focused Windows
executable was subsequently linked against an isolated snapshot of the
corrective core and exact development sources and ran to exit zero.
Compiler, link and failed-attempt receipts are retained separately.

The final CLI and bridge repeated the inactive-desktop test, guarded
agent checks, verification retention, and reopening with build tools.
The source-hidden relocated game again reached Z=1.0008333 at tick 15.
The editor, both MCP owners, and the detached game owner closed with
exit zero.

| Final artifact or receipt | SHA-256 |
| --- | --- |
| Corrective native CLI | `14e64efe6ba394aac4311103972cd7025363ea68b68f2c7c8bb786ad7051b8d8` |
| Corrective native desktop bridge | `678b36c2d1a58886afcb67579cbcf2ae51daafffb4102417481fe4d1f955976b` |
| Focused profile test executable | `933280c51305070bed78e2187d642ef76613a4d4bad5b881c0f9661c32849995` |
| Focused profile test output | `8f53ac8654dba2ae92d7907f1db13037e9ef2b25f6292d4efec8b781f0f98f8a` |
| Corrective workspace setup and reopen | `d698da335300d62e0f3d7a97df8f3720042bc846b5d1c9ff2193f41b3c0a662d` |
| Corrective agent and detached game evidence | `8309bb97d46983c567057b395d93075e3982970aabd85430a327804b4e15aca3` |
