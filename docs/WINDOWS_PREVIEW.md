# Poima for Windows

This guide covers running the engine ZIP directly.
The [Windows launcher](https://github.com/OvershockStudios/poimaengine/blob/main/docs/WINDOWS_LAUNCHER.md)
installs tagged engine packages, or installs a local engine ZIP and matching
manifest through **Install from ZIP…**.

Extract the full ZIP to a writable folder on Windows x64 and open
`Poima.Editor.exe`. Install an up-to-date GPU driver that provides the
Windows Vulkan runtime. The native executable and desktop bridge load
`vulkan-1.dll` at startup, including for headless commands and software
desktop controls. If Creator cannot load it when opening or creating a
project, update the Windows graphics driver and try again. The distribution
launcher can still manage engine installations. The driver supplies this runtime. Building the engine
from source uses the Vulkan SDK toolchain. If Vulkan UI startup fails
after the loader is available, the desktop controls can use software.
[Khronos Vulkan loader documentation](https://github.com/KhronosGroup/Vulkan-Loader/blob/main/docs/LoaderApplicationInterface.md#directly-linking-to-the-loader)

- **Play Collection Room** opens the bundled game. Use WASD and the mouse
  to move and aim, E to collect the three green cells, and Esc to exit.
- **Create project** starts with a name in **Documents → Poima Projects**.
  Previews with the authoring pack include editable C# gameplay source in
  new projects. Each new Home project also has a starter playtest suite.
- **Open selected project** reopens a project from that folder.
  **Open project from disk…** accepts a `.poimaproject` or an existing `project.json`.
- The creator workspace puts game chat beside Play and Stop. On Creator Home,
  select **Edit scenes in the full editor** before creating or opening a
  project to use Scene and Inspector without connecting an agent.
  [Creator guide](https://github.com/OvershockStudios/poimaengine/blob/main/docs/DESKTOP_EDITOR.md#creator-workspace)
- **Export build** in the creator workspace makes a standalone copy of the
  saved project. Stop Play and finish the agent turn first. Creator runs the
  project's saved playtest suite against the export. Use **View playtest
  results** to inspect the checks. A passing manual export is kept
  automatically and enables **Save game ZIP**. If Creator offers
  **Keep tested build** for a passing candidate, choose it before sharing.
  Select **Show ZIP in Explorer** to locate the saved archive. Extract the ZIP
  and run `launch.cmd`.
  Existing projects without a suite still export and can be opened with
  **Open build folder**.

You can also open a project directly from PowerShell.

```powershell
.\Poima.Editor.exe "D:\My Projects\MyRoom\project.poimaproject"
```

The included editor, CLI, sample, and Windows exporter run without compiling
Poima or installing a separate .NET runtime.
For a direct CLI export, use the [runtime included with Collection Room](PROJECTS.md#use-the-windows-creator-package).

**Play** waits for the first Vulkan frame before resuming gameplay. If the
renderer fails during startup, the creator stops that preview and shows the
driver error. `Poima.Editor.exe --software-ui` opens the home screen with
software controls. Scene, Game and standalone play require Vulkan.
The [embedded preview regression checks](evidence/m2-windows-creator-embedded-preview.md)
track initial presentation and subsequent simulation in the same Play session.

If the first frame fails and the saved project has a check suite, choose
**Check game without graphics**. Creator builds a checkpoint of the saved
project and runs its suite headlessly. Open **View playtest results** to see
which checks passed or failed. Use **Play** to try the rendered preview again
after restoring Vulkan support. [Windows recovery trial](evidence/m2-creator-first-play-headless.md)

## Verify the starter

New projects made from Creator Home or `poima project create` include
`game.verify.json`. The checks
run the native game headlessly and exercise landing, idle position, forward
movement, and jumping. You can export and verify an unmodified starter
without installing the .NET SDK, compiling C# gameplay, or connecting an
agent. The editable C# template becomes game behavior after you build and
attach or preview it.

If a check fails after you have kept a passing build, open **View playtest
results**. Choose **Play verified revision …** to play the earlier build
while keeping the failed edits in your project. Choose **Restore revision …
as copy** and then **Open recovered project** to work from the earlier
source. In the recovered copy, use **Export build** to verify the new project
and **Save game ZIP** once it passes.

As your design changes, update the saved suite to reflect its new spawn,
movement and game rules. Opening an existing project preserves its suite
and leaves projects without a suite as they are.
[Write game checks](https://github.com/OvershockStudios/poimaengine/blob/main/docs/GAME_VERIFICATION.md#write-a-suite)

## Build C# gameplay

After you approve a brief, Creator shows which gameplay work is available
with your current tools. You can edit scenes, play, export, and verify
built-in gameplay. Use **Build C# and play** for local C# preview when it
is available. Choose **Set up gameplay builds** to add C# compilation or
set up standalone C# publishing. You can open setup and return to your
approved brief and current request. [Windows build setup trial](evidence/m2-creator-approved-brief-build-tools.md)

The creator package includes Poima's C# authoring SDK and its Python publisher.
A project created with the package includes `gameplay-src/Game.cs` and
`gameplay-src/Game.csproj`. Install the x64 .NET 10 SDK, edit the starter C# in
your editor, and choose **Build C# and play** in Creator. Poima compiles the
project with the installed SDK and opens a local CoreCLR preview. Stop and
choose **Build C# and play** again after a source edit. The starter project and
its build targets execute with your account. Build projects you trust.

Poima checks the files under `gameplay-src` before compiling and again before
Play. If you save a change during the build, run **Build C# and play** again.

After playing a C# preview, stop it and choose **Export C# development
build**. A completed agent headless playtest also makes this action available.
The export checks the prepared starter assembly and saved scene, then creates
a portable folder beside the project. Custom C# dependencies require a separate
publication workflow. Move or share the entire folder and open
**Play.cmd**. The receiving PC needs Windows x64, the x64 .NET 10 Runtime and a
Vulkan driver. Install the runtime in its default location or point
`DOTNET_ROOT_X64` to a custom runtime location. Each launch starts a fresh
session and uses writable temporary space approximately the size of the build
folder. Bundled C# runs with the recipient's Windows account permissions. Standalone release
export still uses Native AOT.

The C# preview is local to the open Creator window. A failed compile shows a
diagnostic and leaves the last standalone build available. **Play** leaves
the managed preview and opens the saved project, including any published
Native AOT gameplay already attached to it.

With the x64 .NET 10 SDK installed, finish the game brief
and enable **Allow Codex to edit, build and run C# gameplay** in **Connection
settings** before starting a new Codex chat. The tool reads and replaces only
`gameplay-src/Game.cs` and builds that exact source with the installed SDK.
The agent can playtest the exact prepared assembly in a separate headless
session on a temporary project checkpoint. It can send up to 16 semantic
steps and 120 ticks in total using movement and Use, then read the initial
and final gameplay values, committed player positions and the assembly hash.
These semantic inputs drive simulation independently of keyboard and
controller bindings. The development export uses the input profile from the
playtest checkpoint or the profile captured for manual Play. The game code runs with
your Windows account permissions. Choose **Play C# preview** to see and
control the game, or **Play** to open the saved project. If the source or
saved project changes, ask the agent to build a fresh preview.
After playing or headless-testing an agent-built starter, use **Keep tested
C# preview** before continuing to edit. The kept build preserves the
tested assembly and the exact source, scene and input checkpoint after
Creator closes. Choose **Play kept build** in the original workspace to
continue playing that checkpoint after a failed edit or restart. Creator
checks the kept assembly, checkpoint and matching installed runtime before
opening a separate game window. Use **Stop** to return to your project.
Your current edits stay in place.

To resume editing from the kept checkpoint, choose **Recover kept C# copy**
and **Open recovered project**. The editable copy has a new project identity.
Choose **Play C# preview** in the copy to run its kept assembly.

If a write is interrupted between moving the original and installing the
replacement, the tool restores its sole recovery copy on the next read when
the source path is empty. If both files exist, it keeps both and asks you to
reconcile their contents before continuing.

For **Build C# and play**, Creator watches the gameplay source while the
compiler runs, including edits that are reverted during the build. If
Windows cannot monitor a shared folder such as a WSL project directory,
copy the project to a local NTFS folder, reopen it and build again.

For a shell-based agent working in the project folder, the package includes
`poima-starter.cmd`. It builds a local snapshot of the guarded starter
source with the fixed starter target and can playtest it headlessly. [Run starter previews from a Windows shell](https://github.com/OvershockStudios/poimaengine/blob/main/docs/AGENT_CLIENTS.md#build-and-playtest-starter-c-from-a-windows-shell)

Use **Set up gameplay builds** to install MSVC and a Windows SDK when you
want to publish new C# gameplay for standalone export. The full build tools
profile also enables agent C# source editing and attachment of published
modules. The managed starter preview and Native AOT publishing have separate
permissions when both workflows are available. **Create project** opens the
starter directly, including on a machine without the .NET SDK or C++ build
tools. You can play, edit scenes, verify gameplay and export a standalone game
using the engine components and any already attached Native AOT module. Open
**Set up gameplay builds** from Home or from your project when you want to
compile C# changes.

If Visual Studio Installer opens, add **Desktop development
with C++** with x64 MSVC and a Windows SDK, then return to Poima and select
**Check again**. The setup window also has Microsoft download links.
[Native AOT prerequisites](https://learn.microsoft.com/en-us/dotnet/core/deploying/native-aot/#prerequisites)

Once the tools are installed, choose **Test gameplay build**. Poima creates a
temporary starter, compiles its packaged C# to Native AOT, and checks that
the compiled game responds to Use in the native engine. The first build can
download .NET packages. You can cancel the check and retry from the same
window. The test leaves your projects untouched and uses your ordinary .NET
package cache for future builds.

If you already opened a project, select **Set up gameplay builds** in the
creator, then **Reopen with build tools** after installing the SDK or full toolchain. The reopened
workspace keeps your unsent message, attached reference images, and agent
selection in memory. Reconnect to use the new project build profile. The
new connection asks for its own tool approvals.

Gameplay compilation packages include a [local gameplay guide](reference/CREATOR_GAMEPLAY.md).
[Complete gameplay tools guide](https://github.com/OvershockStudios/poimaengine/blob/main/docs/AUTHORING_TOOLS.md)

## Connect an agent

In the creator workspace, select **Codex**, **Antigravity**, or **Claude Code**.
If the executable field is empty or the selected file is missing, Creator
opens **Connection settings**. Choose the installed executable there, or
use the provider’s install button.

After a successful connection, Windows Creator remembers the last provider
and any absolute executable path in your Windows user preferences. On reopen,
choose **Connect** when you are ready. If the saved executable is missing,
**Connection settings** lets you choose a replacement. Provider selection and
path come from local preferences. Connection permissions are set per session.

To send an existing approved brief after reopening a project, connect, then
choose **Use approved brief** and **Send**. The action fills an empty request box. [Windows restart qualification](evidence/m2-creator-approved-brief-restart.md)

For an installed Codex client, choose **Connect Codex** and use **Open sign-in
page** if prompted. Once your browser finishes, the conversation opens in
Poima. If the client is missing, choose **Install Codex**. Windows x64 downloads
the official client with checksum verification and then starts the connection.
For Claude Code, select **Connect Claude Code**, then **Install Claude Code**
if the adapter is missing. Select **Sign in to Claude Code** when prompted
and finish in the Claude Code window or browser. For Antigravity, select
**Connect Antigravity**, install the CLI if prompted, then use
**Sign in to Antigravity** if you need to add or change your account.
[Agent setup](https://github.com/OvershockStudios/poimaengine/blob/main/docs/AGENT_CLIENTS.md)

To use a standalone agent alongside Creator, choose **Connect a standalone
agent** in **Connection settings**. You can copy the configuration for the
currently open project and keep working in Creator. [Standalone agent setup](AGENT_CLIENTS.md#connect-a-standalone-agent-to-open-creator)

If Codex asks to use a Poima tool, review the operation in chat and select
**Approve once** or **Decline**. The card shows the tool and its arguments.
Open **Connection settings** for model selection, executable paths and
session-wide approvals. The conversation and game preview stay visible
beside each other while the agent works.

Codex creator chats use Poima tools without a local shell by default. To
give an individual chat a local command and file editing environment, enable
**Allow Codex shell access** before connecting. That mode may require Windows
sandbox setup. Scene delegation turns off the shell option.

Use the bundled `poima.exe` with an installed Codex or Claude Code client.
Point the client's MCP configuration at the full path to the executable
with arguments `mcp --project <full path to project.poimaproject>` in Poima
0.0.278 or later. Earlier previews accept `mcp --world <full path to world.json>`.
If the project is open in the editor, use `mcp --endpoint poima-<project_id>`
with the ID from its manifest.
[Client setup](https://github.com/OvershockStudios/poimaengine/blob/main/docs/AGENT_CLIENTS.md#connect-a-project)

New projects include instructions for the agent to ask you about your game
before building it. Describe the experience you want to play. If your agent
supports image input, choose **Add images** to send a sketch or screenshot
with your message. For an attached image, select **Select region**, drag a
rectangle on the original, and check **Region to send** before choosing
**Use region**. The selected crop replaces that image in the outgoing
message. **Remove region** restores the whole image in the draft.
[Plan a game](https://github.com/OvershockStudios/poimaengine/blob/main/docs/GAME_BRIEF.md)

## Ask specialists to review the scene

Connect the main **Codex** chat, then choose **Specialist reviews** to add
two tabs beside **Main chat** in the creator. Enter a task such as checking
point-light intensity or looking for objects that block a route. Both
specialists can work at the same time. Switch tabs to see replies as they
arrive, send a follow-up, or choose **Stop review** to close that specialist's
active connection.

The window assigns both reviewers the same authored scene revision. If the
scene changes, choose **Review current revision** to open fresh reviews.
Reviewers read the scene through their scoped Poima tools without a shell.
**Use findings in chat** adds completed suggestions to the draft and returns
to **Main chat**. Review the draft and send it when you want the lead to
verify the proposals. Closing the creator ends the specialist sessions.
[Review tools and revision scope](https://github.com/OvershockStudios/poimaengine/blob/main/docs/MCP.md#review-a-shared-revision)

## Assign scene work to a draft

To let the main Codex chat assign work, open **Connection settings**, enable
**Allow Codex to assign scene workers**, and start a new chat. Describe the
scene work you want delegated. Each worker gets a tab that you can open to
follow its work, send a follow-up, or stop its current turn. The main Codex
chat can collect the reports itself. Both the lead and workers use scoped
Poima tools for their work.
[Worker tool](https://github.com/OvershockStudios/poimaengine/blob/main/docs/AGENT_CLIENTS.md#delegate-scene-work-from-codex)

Connect **Codex** and choose **Add build worker**. Poima captures the
current project when you add the first worker. Each worker gets a separate
editable copy of that checkpoint. Add up to ten workers and switch between
their tabs and **Main chat** while tasks run. The first five active tasks
take the available slots. Later tasks wait in their worker tabs.

Assign a scene change such as placing a lantern or lighting an entrance. Use
**Stop worker** to cancel a queued or running task. The draft files stay in the
project's sibling `.poima-drafts` folder. Closing the workspace retires its
worker sessions and chat tabs.

When a worker finishes, **Add report to main chat** adds its report, draft path
and checkpoint hash to the unsent message. If the round started with a
playtest suite, choose **Review worker scenes** to select finished scenes for a
combined build. After the checks pass, you can play the build or open an
editable copy of its source.
[Review and combine worker drafts](https://github.com/OvershockStudios/poimaengine/blob/main/docs/PROJECT_RECOVERY.md#check-selected-scenes-in-the-creator)

## Import assets

Stop Play and choose **Import assets…** in the creator. Pick a file type and
choose local files. Use **Color textures** for base color or emission and
**Data textures** for normal, roughness, or metallic maps. For an FBX with old
texture paths, choose **FBX geometry** and import the textures separately.

Select imported items and choose **Add to chat draft** to give your agent the
asset names and cooked IDs. You can edit the text and ask how to place or use
each item before sending. The imported assets are available in the project
as soon as cooking succeeds. The library is available when you reopen the project.
New imports keep their names. Older unnamed assets appear by short ID.
Use **Load more** for additional entries and **Refresh** to pick up imports
made by another client.
[Supported formats and asset handoff](https://github.com/OvershockStudios/poimaengine/blob/main/docs/ASSETS.md#bring-assets-from-an-existing-library)

## Add a layered particle effect

Run `poima-vfx.cmd` from a Windows shell with the target project manifest.
The authoring-enabled preview includes the Beacon pulse and Spillway spray
recipes, a sample texture and an offline particle recipe guide at `vfx/README.md` in the
installation.

## Bake indoor lighting

Run `poima-room-bake.cmd` from the installed authoring-enabled preview to
prepare room irradiance for one or more zones in a saved scene. The bundled
walkthrough at `lighting/README.md` sets up a warm alcove and a shaded alcove
and shows how to review and apply the revision-guarded edit.

## Measure an imported hand pose

Run `poima-hand.cmd measure` from the authoring-enabled preview on a saved
world and a profile that names its imported hand joints. The command uses the bundled
Python and native model inspection service. See `hand/README.md` for the
profile and the commands to stage a calibrated grip or fit planar contacts.

## Change the game splash

Open the **Project settings** icon to choose whether exported games open with
the Poima wordmark. Save the choice before exporting a new build. In-editor
Play starts at the game scene.
[Startup splash settings](PROJECTS.md#change-the-startup-splash)
