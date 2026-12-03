# Windows launcher

Open `Poima.Launcher.exe` on Windows x64 and select **Install Poima**.
Use the **Installation options** icon to change the install location or
release channel. If you have a Poima engine ZIP and its matching `.manifest.json`,
keep them side by side and choose **Install from ZIP…** in that panel.
The launcher verifies the archive and every extracted file before activation.
After installation, select **Open Poima**. The launcher includes its own runtime.
See the [Windows engine guide](WINDOWS_PREVIEW.md) for projects and agent sign-in.
The launcher and project picker bundle the website's landscape and wine tint
for offline startup. [Landscape credit](../desktop/Branding/Landscape-NOTICE.md)

**Preview** selects tagged `0.x.x`, alpha, beta and release candidate builds.
**Stable** selects final builds from `1.0.0` onward. After the first install,
the launcher checks the selected channel on startup. Checking an installed
version requires the release list only. Installing a new version verifies
the archive and every file against the release inventory before switching
the active version. The previous engine remains available if an update
fails or is cancelled. Only published releases with both matching engine
assets are eligible for automatic installation. If the selected channel
has no release package, use **Install from ZIP…** with a supplied engine
ZIP and its matching inventory. On a fresh install, an empty **Preview**
feed opens the installation options and shows **Windows preview waitlist**.
Select the waitlist button to open the site in your browser.

Engine downloads and extraction use the selected install drive. Before
downloading, the launcher checks space for the ZIP and the expanded package
on that drive. It checks again before extraction in case available space
has changed. **Install from ZIP…** reads the existing archive in place, so
it needs space for extraction even when the ZIP is stored on another drive.
If space runs short, the launcher opens **Installation options** so you can
free space on the indicated drive or choose a different install location
and retry. The preflight estimates a minimum from the allocation units used
by package files. The filesystem accounts for small resident files and its
own metadata during writes. Install locations without a reliable estimate,
including compressed folders, use the filesystem's write-time checks.
If extraction completed before activation ran out of space, retrying can
reuse the verified engine already on disk.

Under **Installation options**, **Use previous version** switches back to the
prior install. An automatic check skips the version you just rolled back from.
Use **Check for updates** to reselect it.

Run `Poima.Launcher.exe --portable` from a writable folder to put launcher
settings, default engine installs, and the new-project folder in
`PoimaData` beside the executable. This can be used for a separate preview
installation.

## Reopen a project

**Open project…** remembers the engine version and, when recorded by the
installer, the archive checksum used to open that manifest path.
If that engine is missing, select **Install and open** to look up its
exact release tag or **Use engine ZIP…** to choose the matching archive
with its inventory beside it. **Back** returns to the launcher.
[GitHub release lookup by tag](https://docs.github.com/en/rest/releases/releases#get-a-release-by-tag-name)

The recovered engine opens the project. The active version, rollback
selection and update channel stay in place. Projects with earlier
version-only settings record the archive checksum the next time they open
with an identified package. If an incomplete installation already occupies
the version's folder, use **Installation options** to select a separate
install location before restoring the package.

## Prepare release assets

From the configured WSL checkout, use the pinned WSL .NET SDK, Windows x64
.NET SDK and C++ build tools. Supply the official embedded Python archive
used by the [Windows preview](DESKTOP_EDITOR.md#build-and-launch).

```sh
python3 scripts/build_windows_release.py \
  --windows-dotnet '/mnt/c/Program Files/dotnet/dotnet.exe' \
  --python-embed /path/to/python-3.13.17-embed-amd64.zip \
  --work build/windows-release-work --output build/windows-release-assets
```

The command builds the engine and authoring tools, compiles Collection Room
from its tracked source, then assembles the engine ZIP, its companion inventory
and the self-contained launcher ZIP. The local `release.json` identifies
the tag, archive hashes and sample build. Use new work and output directories.
The work directory can be on a different drive from the checkout.
During an incremental build, `--skip-native` uses the current native targets
from the configured Windows build. ZIP assembly gives the same bytes for the
same inputs and ZIP tooling, independent of file timestamps.

Managed release builds map checkout and intermediate paths to stable
debugger roots under `/_/poima/` and `/_/work/`. The distribution Editor
omits debug symbols because its XAML compiler rewrites the PDB reference
after Roslyn. Local Editor builds retain their symbols. The Windows Native AOT
sample uses a filename-only PDB reference and writes MSBuild intermediates
under the release work directory so Windows .NET can use a WSL checkout with
existing Linux .NET build files. These settings apply to the
distribution producer. Creating a fresh Collection Room world still gives
the world a new identity, so two fresh releases can have different ZIPs.

If the native Windows build was already qualified in a separate checkout, use
its complete CMake install and the expected file hashes retained during that
qualification. The hash file is a JSON object mapping install-relative paths
to lowercase SHA-256 digests. Capture it from the verified installation and
keep it with the build identity and source revision. Keep the file outside
the install directory.

```sh
PYTHONPATH=scripts python3 - /path/to/qualified-runtime > qualified-runtime-sha256.json <<'PYTHON'
import json
from pathlib import Path
import sys
from build_desktop import inventory

print(json.dumps(inventory(Path(sys.argv[1])), indent=2))
PYTHON

python3 scripts/build_windows_release.py \
  --windows-dotnet '/mnt/c/Program Files/dotnet/dotnet.exe' \
  --python-embed /path/to/python-3.13.17-embed-amd64.zip \
  --prebuilt-runtime /path/to/qualified-runtime \
  --runtime-hashes qualified-runtime-sha256.json \
  --work /mnt/c/PoimaReleaseWork --output build/windows-release-assets
```

Run from the matching source checkout. The prebuilt route checks the complete
install inventory, required native files and features, and the installed
CLI's actual version and architecture. The expected hashes bind the selected
bridge and dependencies to the qualification record. Keep the runtime
unchanged while assembling the release. The desktop and Collection Room must
both match the selected runtime before the release archives are published.
Native compilation and installation are skipped. Managed desktop, authoring,
Collection Room and launcher publication still run from the selected source.
The release-only desktop stage contains the managed files. ZIP assembly
streams the desktop native files and engine notices from the pinned runtime
and verifies the archived bytes against the expected hashes. The verified
Collection Room export remains a complete standalone bundle in the work
directory. The large ZIPs stage on the destination filesystem and use hard
links for final publication. A desktop-only publication through
`scripts/build_desktop.py` with the same pair of prebuilt options still
creates a complete runnable desktop directory. The [assembly comparison](evidence/m2-windows-direct-zip-inputs.json)
records the matching ZIP and manifest hashes. On the measured filesystem,
direct input avoided 143,138,816 bytes of duplicate staging across 54 files.

Run `python3 tests/desktop_native_payload.py` to check payload selection,
hash and version rejection, and release staging without invoking CMake.

Attach the three named assets to the same GitHub release under the tag in
`release.json`. Mark preview releases as prereleases. The launcher reads
the public release list for `OvershockStudios/poimaengine` and uses the
highest matching version with the engine ZIP and inventory uploaded. The
launcher checks the GitHub SHA-256 digests for that pair.
[GitHub Releases API](https://docs.github.com/en/rest/releases/releases) ·
[Release asset integrity](https://docs.github.com/en/rest/releases/assets)

The launcher ZIP includes Poima's license, wordmark font and landscape notices,
and notices from the actual .NET runtime packs selected for the launcher.

The prebuilt release workflow was qualified with Windows 0.0.485 and the
later packaging and CodeView tooling changes. All 515 engine archive members
matched the installed inventory, including the sample's 54 pinned runtime
files. The control archive contained 11 producer-path references. The new
archive had none in the checked paths and PE records. The production installer
activated the local ZIP, and the relocated sample completed from a fresh
process after saving. Live GitHub release downloads and clean-machine
installation remain unqualified for this run.
[0.0.485 prebuilt release and path audit](evidence/m2-windows-prebuilt-release-485.json)

## Qualification

The Windows UI regression drives the same Launcher form with a local test
handler. It checks empty Preview, empty Stable and a release service failure.
A small synthetic receipt also checks that the installed-engine action stays
available when the feed is empty. The trial keeps the waitlist unopened and
uses no public feed or engine package.

```powershell
dotnet build .\tests\windows_launcher_ui -c Release
.\tests\windows_launcher_workspace.ps1 -EmptyPreviewFeedHost .\tests\windows_launcher_ui\bin\Release\net10.0-windows\win-x64\Poima.Launcher.TestHost.exe -Output "D:\Launcher Workspace Test"
```

Run the installer regression with the original 0.0.296 and 0.0.297 ZIPs
and their matching inventories in one directory. Use an empty install root.

```powershell
dotnet run --project tests/windows_launcher -c Release -- D:\ReleaseAssets "D:\Empty Test Install"
```

The Windows test drives the production installer with a controlled HTTP feed
and starts each installed native engine to read its version. To qualify an
intended update pair before publication, pass the two original ZIP paths
in increasing Preview order. The archives may stay in separate directories.
The test starts from an empty feed and installation, then covers failed
downloads, activation, rollback and exact-version recovery.

```powershell
dotnet run --project tests/windows_launcher -c Release -- --feed D:\Previous\Poima-0.0.485-Windows-x64.zip D:\Candidate\Poima-0.0.520-Windows-x64.zip "D:\Empty Feed Test"
```

To test the local route, pass `--local` followed by two original Windows engine ZIPs
with their companion inventories, then a new install root. To use the
actual launcher and create a project from a blank portable installation,
run the Windows UI Automation check in an interactive session.

```powershell
dotnet run --project tests/windows_launcher -c Release -- --local D:\Releases\Poima-0.0.306-Windows-x64.zip D:\Releases\Poima-0.0.307-Windows-x64.zip "D:\Empty Local Test"
.\tests\windows_launcher_workspace.ps1 -Launcher D:\Releases\Poima.Launcher.exe -EngineZip D:\Releases\Poima-0.0.307-Windows-x64.zip -Output "D:\Launcher Workspace Test"
```

For 0.0.310 or later, add `-WithBuildCheck` to exercise **Test gameplay
build** before creating the project. This check uses the installed Microsoft
toolchain with an empty .NET package directory and the system PATH. It runs
the starter, cancels an active second build, retries through the dialog, and
checks the project received its own build profile. For earlier packages with a
setup dialog during project creation, use `-ExpectBuildSetup` on a machine with
missing tools to check that **Back**
keeps the draft project name and that **Create without build tools** opens
the project with setup still available. With current packages, use
`-ExpectToolsOptional` on a Windows machine without the x64 .NET 10 SDK.
It checks that the explicit setup dialog can be opened and dismissed, then
creates a project directly from Home and checks the compiler-free profile.
The switch also supports `-Editor` with a prepared desktop candidate.
Add `-WithStarterVerification` to export the new project and check the three
authored starter groups using its bundled native verifier.

For a Windows package with `poima-vfx.cmd`, run
`tests/windows_installed_vfx.ps1 -Engine <installed-engine-folder> -Output <new-folder>`
to exercise the offline sample, preview, guarded apply, replay and stale rejection.
The test runs the installed tools with no Python on PATH and saves the native
receipts to the output folder. Add `-WithSpillway` to verify the bundled
Spillway sample plan on packages that include it.

For 0.0.331 or later, add `-ExpectCompactStart -WithFirstPlay` to check the
first-run actions, local package install, accessible icon names and first
presented game frame from the installed creator.
For 0.0.333 or later, `-WithSplashSettings` checks the default game splash
setting, saving a change, and canceling further edits.
For 0.0.453 or later, `-WithProjectRecovery` opens a project through the
launcher, makes its engine temporarily unavailable in the test profile,
and restores the engine from its ZIP. It checks that the original project
and launcher selection survive the recovery. The installer regression
also exercises exact-tag recovery against a controlled HTTP feed.

Qualification with a public release, a fresh Windows machine and a first-time
creator remains open.
[0.0.298 HTTP installation](evidence/m2-windows-launcher-298.json),
[0.0.308 local installation and creator tests](evidence/m2-launcher-local-install-308.json),
[0.0.309 release build and packaged sample](evidence/m2-windows-release-set-309.json),
[0.0.310 first gameplay build and cancellation](evidence/m2-windows-first-build-310.json),
[0.0.331 first play and compact launcher](evidence/m2-launcher-first-run-331.json),
[0.0.485 to 0.0.520 controlled-feed update](evidence/m2-launcher-release-pair-520.md),
[0.0.520 to 0.0.548 package audit and installed checks](evidence/m2-windows-preview-548-package.md),
[0.0.602 Windows package build and independent archive audit](evidence/m2-windows-preview-602-package.md).
