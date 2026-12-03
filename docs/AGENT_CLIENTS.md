# Connect a coding agent

Poima's native MCP server works with Codex, Claude Code and Antigravity. The engine remains the authority for schemas, revisions, edits, receipts and runtime state. The clients supply the agent and their own authentication.

Bounded authoring exercises pass with Codex CLI **0.160.1** on Linux and Claude Code **2.1.290** on Windows. Both agents discovered schemas, created an entity, replayed the exact transaction, observed stale-revision rejection, queried state, then undid and redid the edit. A separate trace verifier checked the actual tool calls and persisted world. These exercises do not qualify general game creation or cancellation; the separate desktop check below covers one embedded chat edit. A separate simple rendered-observation exercise also passes for both clients; see below. [Evidence](evidence/m2-agent-authoring.json).

For custom automation and evaluation scripts, the [Python client](PYTHON_CLIENT.md)
uses the same native API through an owned world process or shared endpoint.
It does not authenticate providers or replace their MCP clients.

Once connected, follow the [agent iteration guide](AGENT_ITERATION.md) to combine
focused discovery, coherent reads, guarded changes, compilation and verification.

Two separate game-authoring exercises extend these bounded checks: a
[Codex escape room](evidence/fixtures/agent-escape/README.md) and a
[Claude wave-defense game](evidence/fixtures/agent-defense/README.md). Their
retained C# source and public replay runners check actual controller gameplay,
compiled UI callbacks and checkpoint continuation in fresh native processes.
These fixtures do not establish broad autonomous-development success rates or
physical-device qualification; rendered evidence is separate.

## Connect a project

In the Windows creator, **Connect Codex** checks the account reported by the
installed client. If it needs sign-in, **Open sign-in page** starts the
browser step. **Cancel** leaves the conversation disconnected. After Codex
confirms the matching sign-in, Poima rechecks the account and opens the
conversation. Codex handles the callback and stores its own credentials.
[Codex app-server authentication](https://learn.chatgpt.com/docs/app-server#authentication)

After a completed Codex turn, the creator remembers the thread ID in your
local Poima preferences, keyed by the project’s identity and location. Choose
**Continue Codex chat** to reconnect and see up to three recent turn summaries
from Codex. A new conversation becomes the default after its first completed
turn. Project copies and relocated manifests each start with their own local
selection. The Codex client holds the history and the account. [Thread history](https://learn.chatgpt.com/docs/app-server#threads)

The editor formats Markdown in agent replies, specialist findings, and
worker reports. Right-click the transcript and choose **Copy source text**
to copy the original content. Links and image captions are displayed as text.

When Codex asks to use a Poima tool, its chat card shows the tool and exact
arguments. Select **Approve once** to run the operation or **Decline** to
leave it unapproved. These choices apply to the pending call. The existing
connection settings can authorize specific groups of Poima calls for the
whole connection. Command and file approvals stay separate.

The creator shows Codex tool-approval forms for its `poima` server and active
turn. If the form asks for other input or its formatted arguments exceed
1,048,576 UTF-16 code units, Poima cancels the request. Use smaller operations
if the arguments exceed that limit.

On Windows x64, **Install Codex** appears when the executable cannot be found.
Poima downloads OpenAI’s Codex 0.171.0 release, verifies its pinned SHA-256 and
installs it under `%LOCALAPPDATA%\Poima\agents\codex\0.171.0`. Allow about
800 MiB during installation and 600 MiB for the installed client. The managed
client lives alongside any existing CLI. **Connection
settings** can select another executable. [Official Codex release](https://github.com/openai/codex/releases/tag/rust-v0.171.0)

### Delegate scene work from Codex

In the Windows creator, enable **Allow Codex to assign scene workers** in
**Connection settings** before starting a new chat. The main Codex thread
gets a `poima_workers` tool. The permission applies to that connection. Each
worker uses the same configured client and model in a separate draft.
The lead and workers use Poima tools without a local command or file editing
environment. Their Codex threads must confirm that scope before Poima sends
work. The lead keeps its selected Poima tool permissions. The creator opens
Codex chats without a shell by default, including when reconnecting. For an
individual chat, you can enable **Allow Codex shell access** before connecting.
Enabling scene delegation turns off that option. Windows can require sandbox
setup when shell access is enabled. If Codex cannot confirm the requested
scope, choose **Install Codex** or select a compatible executable in
**Connection settings**.
[Scene worker checks](evidence/m2-codex-draft-scope-342.json)

Use the revision from `world.inspect` to start a parallel assignment.
Each action accepts a 32-character lowercase hex request ID.

```json
{"action":"assign","request_id":"2f1db5130cee4f81889a55b19f850ff5","expected_revision":2,"tasks":["Light the courtyard entrance.","Place benches along the dock."]}
```

Inspect the same request. `wait_ms` is optional and waits for a change for
up to ten seconds.

```json
{"action":"inspect","request_id":"2f1db5130cee4f81889a55b19f850ff5","wait_ms":10000}
```

Poima returns preparation and turn states, draft manifests and completed
reports. An exact assignment retry returns the original batch's current
state. Changing the tasks or revision under an existing ID fails. One round
can hold ten workers, including manually added workers. Up to five tasks run
at a time in the creator workspace. The rest are `queued` and start as slots
become available. Use **Stop worker** on a queued tab to cancel its task.
Queued and running tasks are interrupted after an unexpected close.
A task can use up to 4,000 characters. Worker reports in tool replies are
limited to 4,000 characters each. Read the full report in its worker tab. A round retains up
to 64 assignment request IDs and the scene hashes returned with completed work. Reopen
the project and use `inspect` or replay the exact `assign` to get the saved
receipt. Reopening restores the reports and draft files. Worker processes
start when a task is sent and close before Poima reports successful
completion. A follow-up opens a fresh scoped connection to the same draft.
Poima includes the previous completed task and report when they are
available. The worker can check the current scene through native tools.

A completed worker turn supplies a report and pins its `draft_id` and
`world_sha256`. After a failed or stopped turn or another edit, the lead can
read the draft directly through the same tool.

```json
{"action":"inspect_draft","request_id":"8bd855c2bd784de4aa028932e641a8a0","draft_id":"8ee6b99412f04b7eb54227a25622f1f2"}
```

This read returns the current revision and scene hash, the latest turn
state, and whether a completed worker report matches the current scene.
It always reads the current draft and leaves the assignment receipts intact.
Use the current hash in a guarded `revise` with a new request ID.

```json
{"action":"revise","request_id":"b6d227aded0b444b808c58a5f2952814","draft_id":"8ee6b99412f04b7eb54227a25622f1f2","world_sha256":"a2e67aa65f4e7a699f28d1098bdca2f278ecfc320f505c56b68c7a8ea54e9204","task":"Add the missing lantern brace, then check its position."}
```

Inspect the follow-up ID for its state and new scene hash. The next
verification uses the revised draft's new hash and the unchanged hashes of
the other selected drafts. The first assignment receipt keeps its original
reports. An exact `revise` retry returns the saved result without sending
another task. A round keeps up to 64 follow-up receipts. A stale hash
returns a failed receipt before the worker gets the prompt.

With a playtest suite saved before starting the round, the lead can send
`verify` with a fresh request ID and one to ten selected drafts.

```json
{"action":"verify","request_id":"a0c9340c357a4df8a57b8fbf907c1fed","drafts":[{"draft_id":"8ee6b99412f04b7eb54227a25622f1f2","world_sha256":"a2e67aa65f4e7a699f28d1098bdca2f278ecfc320f505c56b68c7a8ea54e9204"}]}
```

Use `inspect` on the verification ID to read its state, passed group counts,
the exact build and report hashes, and up to twelve failed-group summaries.
The round saves up to 64 verification receipts. Retrying the same ID with the
same set of draft IDs and hashes reuses that receipt. A different selection
requires a new ID. A passing result appears in **Review proposed build**.
The creator approves its exact verified build before it becomes playable.
[Combine and play the selected scenes](PROJECT_RECOVERY.md#check-selected-scenes-in-the-creator)

### Connect a standalone agent to open Creator

In Windows Creator, open **Connection settings** and select **Connect a
standalone agent**. Choose Codex, Claude Code, or Antigravity and select
**Copy configuration**. The dialog shows where to use the snippet in your
agent. It uses the bundled Windows engine and the active project's endpoint.

Keep Creator open while the external agent works. Review tool approvals
in the external agent and remove or update the copied configuration when
you finish. Creator displays the snippet and can copy it to the clipboard.
You decide which agent settings to edit.

The [Windows connection trial](evidence/m2-creator-standalone-agent.md)
checked the three configuration formats against the live Creator project.
For a compiler-free first edit, ask the connected agent to follow the
[jump-and-finish starter recipe](CREATOR_GAMEPLAY.md#add-a-jump-and-finish-course-without-a-compiler).

### Connect from a CLI

Use absolute paths to the engine executable and the project's manifest. With
Poima 0.0.278 or later, `mcp --project` opens the entry world and owns its
writer lock. To work alongside an open editor or shared headless host,
connect to its endpoint. A Windows host requires a Windows Poima executable.
[MCP launch options](MCP.md#launch) · [Shared sessions](SHARED_SESSIONS.md)

Codex accepts a stdio server in its MCP configuration:

```toml
[mcp_servers.poima]
command = "/absolute/path/to/poima"
args = ["mcp", "--project", "/absolute/project/project.poimaproject"]
required = true
```

For an existing host, replace `args` with `["mcp", "--endpoint", "your-host"]`. Poima advertises its general operation tool as potentially mutating. Consequently, even a read operation through `poima_call` can require client approval. `approval_policy = "never"` alone does not authorize those calls: it can reject them instead. For an explicitly trusted autonomous project, Codex supports a per-tool authorization:

```toml
[mcp_servers.poima.tools.poima_call]
approval_mode = "approve"
```

That authorizes all operations exposed through this tool, with the engine process's file access. Interactive use can retain approval prompts. Revision guards still apply regardless of client approval settings.

Claude Code accepts a server definition in a JSON configuration file:

```json
{
  "mcpServers": {
    "poima": {
      "type": "stdio",
      "command": "C:/absolute/path/poima.exe",
      "args": ["mcp", "--project", "C:/absolute/project/project.poimaproject"]
    }
  }
}
```

Launch the official CLI with `--mcp-config PATH`. For an isolated test, `--strict-mcp-config` restricts servers to that configuration, and `--allowedTools mcp__poima__poima_discover,mcp__poima__poima_call` pre-authorizes Poima's tools. These options do not sign the user in; use the provider's normal authentication flow separately. Use an executable built for the platform running it, especially when switching between WSL and Windows.

### Verify starter gameplay from a Windows shell

New projects include a suite for standing, walking and jumping. Use the
installed engine to export the saved project and have the exported
executable run those checks. It prints a JSON verdict without a report
path. [Installed starter verification](GAME_VERIFICATION.md#run-starter-checks-from-an-installed-windows-package)

### Build and playtest starter C# from a Windows shell

From the folder containing the starter project's `project.poimaproject`,
call `poima-starter.cmd` from the installed Windows Creator package with
the authoring pack. Codex, Claude Code and Antigravity can use it through
their local Windows shell permissions. Creator can be closed. Use
`poima-starter.cmd --describe` to discover the Windows x64 command and
its bounded JSON parameters. Builds and playtests use the installed x64
.NET 10 SDK. Playtests run headlessly with your Windows account permissions.

Pass a UTF-8 JSON request file. The command prints one JSON reply and exits
zero when the action completes. A failure returns diagnostics and exits 4.
`read` returns the starter source and its digest. To replace it, use
`write` with `expected_source_sha256` and `text`. The command selects
`gameplay-src/Game.cs` and the installed starter target. A successful build
prepares the assembly for subsequent commands and reports `playtest: not_run`.

```powershell
$tool = 'C:\Poima\poima-starter.cmd'
$request = [IO.Path]::GetTempFileName()
@{ action = 'read' } | ConvertTo-Json -Compress | Set-Content -Encoding utf8 $request
$source = (& $tool $request | ConvertFrom-Json).result
@{ action = 'build'; expected_source_sha256 = $source.source_sha256 } |
  ConvertTo-Json -Compress | Set-Content -Encoding utf8 $request
$build = (& $tool $request | ConvertFrom-Json).result
@{ action = 'playtest'; expected_assembly_sha256 = $build.assembly_sha256
   steps = @(@{ ticks = 15; move = @(0, 1); use = $true }) } |
  ConvertTo-Json -Depth 6 -Compress | Set-Content -Encoding utf8 $request
& $tool $request
Remove-Item -LiteralPath $request
```

The prepared assembly and its receipt live in the project's sibling
`.poima-build/<project-id>/starter-preview` directory. A failed compile
leaves the previous preparation available. Playtest requires the selected
assembly digest and the original saved source and project identity. It
reports observed values and player positions separately from compilation.
For standalone delivery use the [Native AOT workflow](CREATOR_GAMEPLAY.md).
The [Windows command regression](../tests/starter_preview_cli.py) runs an
installed `poima-starter.cmd` with `--launcher` and a new `--output` directory.

### Author layered particles from a Windows shell

Point your local agent at `poima-vfx.cmd` in the authoring-enabled Poima
installation and give it the intended `project.poimaproject` path. The
command uses the bundled Python and the installed native world service.
Start with `sample --project <manifest>` to cook the bundled texture and get
the recipe path, texture binding and authored revision. Preview the resulting
operations before applying them.
[Windows recipe walkthrough](WINDOWS_VFX.md)

### Bake room irradiance from a Windows shell

Use `poima-room-bake.cmd` beside `poima.exe` in an authoring-enabled install.
It reads the saved world and emits a guarded transaction for review. See
the installed `lighting/README.md` for a working two-zone starter and project
instructions. [Windows room irradiance walkthrough](WINDOWS_ROOM_IRRADIANCE.md)

### Inspect imported hand poses from a Windows shell

Point your local agent at `poima-hand.cmd` beside `poima.exe` in the
authoring-enabled installation. Give it the saved world path and a JSON
profile naming the cooked asset, wrist and finger joints. Use
`measure --require-complete` to stop on missing joints before authoring a
grip. The command starts its own native world service, so close Creator
or use a separate project copy. [Installed hand authoring commands](WINDOWS_HAND_AUTHORING.md)

## Claude Code in Poima

Select **Claude Code** in the Windows creator or the editor’s Agent window
and choose **Connect Claude Code**. When the adapter is missing, select
**Install Claude Code**. On Windows x64, Poima downloads the pinned
Claude ACP 0.106.0 release, verifies its SHA-256 and installs the adapter
and the bundled Claude CLI together under
`%LOCALAPPDATA%\Poima\agents\claude\0.106.0`. The download is 209 MiB and
the final installation uses about 444 MiB.
[Official Windows release](https://github.com/agentclientprotocol/claude-agent-acp/releases/tag/v0.106.0)

If prompted, select **Sign in to Claude Code**. Finish in the Claude Code
window or your browser. Poima checks sign-in again and opens the conversation
when the login command completes successfully. If you close sign-in early,
you can retry from the same project.

You can also extract a release yourself and keep its executables together.
Sign in through Claude Code, then choose `claude-agent-acp.exe` in
**Connection settings**. Poima also looks in
`%LOCALAPPDATA%\Poima\agents\claude` and on PATH.

The adapter uses the Claude Agent SDK and its configured account and model.
Poima supplies the open project's native MCP endpoint over ACP v1, streams
responses and shows tool approval cards. Each Connect opens a new
conversation. [Claude ACP adapter](https://github.com/agentclientprotocol/claude-agent-acp)

In a guided Creator interview, Poima uses the pinned Claude ACP 0.106.0
adapter's session options to start Claude Code without its built-in tools,
user and project tool settings, or hooks. The registered Poima MCP server
exposes only discovery, references, and revision-pinned inspection, and
Creator declines permission requests during the interview. Approval opens
a new Claude Code authoring session. The first message carries the exact
approved brief and its hash. [Claude ACP 0.106.0 session options](https://github.com/agentclientprotocol/claude-agent-acp/blob/v0.106.0/src/new-session-meta.ts)

## Antigravity in Poima

Select **Antigravity**, then **Connect Antigravity**. If the CLI is missing,
choose **Install Antigravity**. On Windows x64, Poima downloads the official
Antigravity CLI 1.5.13, matches Google's SHA-512 and installs it under
`%LOCALAPPDATA%\Poima\agents\antigravity\1.5.13`. The download and installed
executable each use about 225 MiB. Poima also discovers a CLI installed with
Google’s installer. **Connection settings** can select another `agy.exe` with ACP
support (1.5.0 or newer).

Choose **Sign in to Antigravity** in the workspace. Pick **Sign in with Google**
or **Gemini Enterprise** when the installed CLI offers those options.
Antigravity handles sign-in in your browser and stores the account. When the
CLI confirms sign-in, Poima opens the conversation. You can close the sign-in
window and try again. Selecting sign-in during a conversation starts a new
conversation and keeps your draft and attachments.
[Google's installation and ACP setup](https://antigravity.google/docs/ide/extensions/acp)

Poima runs the installed client with your project as its working directory
and supplies an MCP connection to the open native world. The chat streams
text, displays once-only tool approval choices, and can request cancellation.
For a fresh Creator project with Antigravity, write and approve a brief
before connecting, or choose **Build without interview**. Your first sent
message includes the approved brief when one is saved. Antigravity uses its
own credentials, model and permission settings. It starts a new conversation
each time you connect. [ACP v1](https://agentclientprotocol.com/protocol/v1/session-setup)

To use the standalone Antigravity App, IDE or CLI, add a server to the
project's `.agents/mcp_config.json`.

```json
{
  "mcpServers": {
    "poima": {
      "command": "C:/absolute/path/poima.exe",
      "args": ["mcp", "--project", "C:/absolute/project/project.poimaproject"]
    }
  }
}
```

Use `--project` with a closed project or `--endpoint` with a running Poima
owner. The CLI's `/mcp` panel shows connection status.
[Antigravity MCP configuration](https://antigravity.google/docs/mcp/)

## Authoring exercise

In an empty temporary project, ask the agent to:

1. Discover the catalog, invariants and relevant method schemas.
2. Inspect the world, then create one entity named `Agent integration probe` with a guarded transaction.
3. Repeat the identical transaction and verify its replay receipt.
4. Submit a new request ID with the original stale revision and observe rejection.
5. Query the single entity, undo to an empty world, then redo to one entity at revision 3.

Capture Codex's `--json` events or Claude Code's `--output-format stream-json --verbose` events. The optional verifier performs no inference and does not call a provider:

```text
python tests/agent_authoring_trace.py codex EVENTS.jsonl WORLD.json
python tests/agent_authoring_trace.py claude EVENTS.jsonl WORLD.json
```

Provider-backed exercises are explicit integration checks, not part of the default test suite. Raw transcripts and account data do not belong in the engine repository. Qualification records contain bounded results and hashes.

## Rendered observations

For live game UI, [displayed-control inspection](PLAYER_UI_OBSERVATION.md)
provides physical bounds, clipping, effective font pixels and presentation tags
from the actual native layout, alongside `runtime.ui.inspect` for text and
logical state. Omit optional Tick/UI guards for running reads; use the documented
pause/capture recipe when matching a screenshot to a committed UI boundary.

Both tested clients receive Poima's MCP PNG image blocks. In a separate exercise, each identified the left/right colors of two rendered objects without being told the colors. A verifier checked that only discovery and one capture occurred, that the receipt hash matched the fresh BMP, that a PNG image block reached the client, and that the answer matched independently measured source pixels. [Observation evidence](evidence/m2-agent-observation.json).

The exercise uses a camera at `(0, 0, 5)` looking along local `-Z`, with two unit boxes at `(-1, 0, 0)` and `(1, 0, 0)`. Object names are neutral; choose two distinct dominant RGB albedos independently of the agent prompt. Ask for one `world.capture` at 640×400 with four samples and the adapter option `"image": {"max_edge": 640}`. Restrict this exercise to discovery and capture, then request a JSON answer containing `left` and `right` colors.

```text
python tests/agent_observation_trace.py codex EVENTS.jsonl CAPTURE.bmp
python tests/agent_observation_trace.py claude EVENTS.jsonl CAPTURE.bmp
```

This is one simple image per client on the NVIDIA development GPU. It establishes delivery and bounded interpretation, not a general vision benchmark, reduced-image accuracy or autonomous game creation. Poima's optional [MCP image parameter](MCP.md#image-observations-development) retains the native capture receipt alongside the image.

Official references: [Codex MCP configuration](https://learn.chatgpt.com/docs/extend/mcp), [Codex app-server](https://learn.chatgpt.com/docs/app-server), [Claude Code programmatic use](https://code.claude.com/docs/en/headless). CLI options can change; the recorded versions above identify what was exercised.

## Embedded workspace transport (development)

The Windows creator can open two independent Codex specialist tabs beside
the main Codex conversation. Both use revision-pinned MCP connections with
read-only scene and reference tools. Follow-ups keep their own specialist
context. Completed findings can be added to the main chat draft for review
and explicit submission. See
[the creator workflow](WINDOWS_PREVIEW.md#ask-specialists-to-review-the-scene).

`desktop/Poima.AgentHost` provides a reusable .NET 10 stdio JSON-RPC process transport with no external packages. It correlates concurrent requests, forwards provider notifications and approval requests, preserves server request IDs in replies, and bounds incoming frames and retained diagnostics. The owner must continuously consume its bounded event stream and explicitly handle approvals. Event overflow closes the connection explicitly instead of blocking response dispatch. A failed or canceled partial write also closes the connection, and concurrent disposal waits for the writer and process cleanup. Transport cancellation does not imply that a provider or engine mutation was rolled back; a missing response after sending is reported as an unknown outcome and is never automatically retried.

`CodexSession` adds official app-server initialization, persistent thread creation/resume, text turns, interrupt requests, paginated history and Poima MCP discovery. Its process-local MCP configuration attaches to an existing shared endpoint. Codex retains account ownership and its existing user configuration; Poima does not manage credentials or write global provider configuration. Approval requests remain explicit events for the caller to handle.

When Codex requests input during a desktop turn, the creator displays the
questions and replies to the pending request after the creator selects
**Send answers**. No option is selected automatically. Custom answers appear
when the provider offers them. Closing the turn or resolving the request
removes its card. [Game-brief workflow](GAME_BRIEF.md) · [Codex app-server protocol](https://learn.chatgpt.com/docs/app-server#toolrequestuserinput)

Build `tests/fixtures/agent_rpc` on Windows and pass its
`Poima.AgentRpc.Contract.exe` to `tests/creator_workspace.ps1 -CodexQuestions`
alongside the packaged editor and a new output directory. This uses a
scripted peer and checks both the native reply and the desktop controls.
[Qualification](evidence/m2-creator-questions-300.json)

For gameplay authoring, use `poima_reference` to read the guides bundled in
the running host's engine without granting world edit or build permissions.
List guides with empty
parameters or pass a `guide` to see its headings. For a focused read, pass
the exact heading title as `section`. The section includes its subheadings
and ends before the next heading at the same or higher level. Titles are
case-sensitive and contain 1–128 UTF-8 bytes. If the same title appears
twice, use the index and explicit line ranges. Clients on earlier builds can
send the same arguments as `params` in a `poima_call` for `world.reference`.

Replies identify the exact guide hash and, for a section, its inclusive
line range. Keep `guide` and `section` when passing `next_line` as `line`
to continue a section. `next_line: null` marks the end. Use only `guide`
and `line` for arbitrary pages. An optional `lines` limits the page to
1–180 lines, with a default of 120. Both paths cap text at 8192 UTF-8
bytes of complete lines. [Creator gameplay guide](CREATOR_GAMEPLAY.md)

A Linux integration check with Codex CLI 0.160.1 discovered both Poima tools, completed one short text turn, restarted the app-server process, resumed the same thread and retrieved the exact saved assistant response. Streaming notifications were received. The development desktop integration below separately qualifies one Windows chat edit. Approval-card interaction, interrupt completion and Claude's persistent adapter remain unqualified or unfinished. The interrupt response alone does not establish that a turn finished or an engine edit was undone.

The process-level contract fixture launches a synthetic peer and exercises concurrent correlation, Unicode, RPC errors, approval replies, cancellation, late responses, bounded diagnostics, truncated output, malformed responses, oversized frames, event overflow, cancellation during a blocked pipe write and concurrent disposal. It checks that disposal leaves no live peer process:

```text
dotnet run --project tests/fixtures/agent_rpc/Poima.AgentRpc.Contract.csproj
```

The fixture requires .NET 10. Its synthetic peer does not establish provider compatibility; the real-client qualifications above cover the separate MCP integration.

For the explicit provider-backed session check, first start a disposable shared host, then run:

```text
dotnet run --project tests/fixtures/agent_rpc/Poima.AgentRpc.Contract.csproj -- --codex CODEX_EXECUTABLE ABSOLUTE_POIMA_EXECUTABLE ENDPOINT WORKING_DIRECTORY
```

This uses the installed Codex account, performs one short model turn and creates provider-owned conversation history. It rejects server approval requests during the check. Raw provider history stays outside the repository.
Use `--codex-no-shell` for the same check with local execution disabled,
including verification of the restored thread after restarting the provider.

## Desktop Agent window (development)

Open **Window → Agent** in the development editor. Select the Codex executable and matching Poima executable, optionally select an advertised model, then Connect. An empty conversation ID starts a conversation; an existing ID requests resume. The ID remains readable and copyable while connected. Send starts one turn at a time and Stop requests interruption; already-applied world edits remain.

The client attaches its Poima MCP server to the editor's existing endpoint. **Allow Poima world edits in this session** explicitly authorizes that operation tool for the process; shell and file approvals remain separate. Supported command/file approval requests display accept/decline controls. Startup failures allow reconnect; an uncertain send disconnects instead of automatically repeating the prompt. No global provider configuration or credentials are written by Poima.

Compile, native publish and export requests use the separately authorized `poima_build` tool
and [host-selected profiles](DEVELOPMENT_PROFILES.md). The existing world-edit
toggle does not grant that tool or configure a compiler/linker. Allow build
execution explicitly in the provider client when working with trusted projects.

A candidate Windows package with Codex CLI 0.160.1 and `gpt-6.1-sol` passes 17 semantic actions: recovery from a missing executable, model discovery, a completed chat turn, one guarded entity creation and clean completion controls. Persisted state advances exactly one revision and preserves every existing entity. An attached-window render was visually inspected. This is one small authoring exercise on the NVIDIA development GPU; physical mouse input, approval-card interaction, interruption completion, broad game creation and Claude chat remain unqualified. [Evidence](evidence/m2-agent-workspace.json).

To reproduce with a logged-in official CLI and Windows Python:

```text
python tests/desktop_agent_frontend.py --editor EDITOR_EXE --binary POIMA_EXE --codex CODEX_EXE --model ADVERTISED_MODEL --output PRIVATE_OUTPUT_DIRECTORY
```

This opt-in check performs one model turn in a disposable project. Raw conversation reports and the render stay in the chosen output directory; they are not public evidence files. Automation windows label themselves **Automated check (viewport input disabled)** because physical viewport input is deliberately excluded during scripted qualification.

### Revise a game during verified play

Use an extracted Poima Windows package, its gameplay tools, and a signed-in
Codex executable on the interactive Windows desktop.

```powershell
powershell -NoProfile -File tests/creator_workspace.ps1 -Editor EDITOR_EXE `
  -Output PRIVATE_OUTPUT_DIRECTORY -CodexExecutable CODEX_EXE `
  -VerifiedPlayWithCodex -WithShareZip
```

This run uses one live model turn. The harness opens an earlier passing game
after the turn starts. Codex edits the project and retains a new candidate
through MCP. An independent replay checks the change, and the exported ZIP
plays from a separate location with the original project moved aside.
[0.0.318 results](evidence/m2-live-verified-iteration-318.json)

In 0.0.319 or later, add `-ObserveVerifiedPlayback` to check progress and
closure through `desktop.verified.inspect`. The call observes the pinned
standalone build while the project and its check results advance.
[Playback observation contract](PROJECT_RECOVERY.md#inspect-the-verified-player)

## Agent-built game exercise (development)

One external Codex CLI 0.160.1 session using `gpt-6.1-sol` authored a fresh three-key escape room through guarded transactions, compiled its own C# gameplay, corrected UI input and camera placement, and completed native movement/interaction and checkpoint checks. It used 121 MCP calls, including 102 operation calls, and corrected two rejected contract inputs. This count is neither a token-efficiency target nor a performance measurement.

An independent replay started a fresh runtime, rejected an early exit, collected all three keys through controller input and raycasts, invoked compiled pause/resume/save/load controls, restored the exact player matrix and remaining keys at tick 52, and completed again at tick 340. No runtime gameplay-field patching or teleportation was used. Provider and host exited cleanly. This covers one headless game with logical UI; rendering, physical input, fresh-process checkpoint continuation and broad autonomous development remain separate qualifications. [Evidence and source fixture](evidence/m2-agent-game.json).

The [public fixture runner](evidence/fixtures/agent-escape/README.md#reproduce-the-headless-check) separately passes Windows CoreCLR replay using the portable project's rebuilt assembly, including checkpoint continuation and completion in a second native process. It records input hashes and actual native results, and requires clean process exits. Linux/Native AOT fixture replay, graphics and physical input remain unqualified. [Replay evidence](evidence/m2-agent-game-replay.json).

The exercise also exposed workflow gaps: code compilation and SDK lookup still required external tools. The development [native build-worker foundation](DEVELOPMENT_JOBS.md) addresses background process ownership; world-service integration and packaged qualification are recorded separately.

The later [Pump House workflow](evidence/fixtures/agent-pumphouse/README.md)
qualifies one fresh Claude Code session through native publication, adoption and
export. It uses file tools and an owned Python-script MCP executor forwarding the
actual CLI/JSON-RPC, with frozen general documentation and no supplied game code.
Independent source and relocated bundled services verify inventory, mechanisms,
full checkpoint restoration, cold Welcome Load and reset without losing saves.
This does not qualify Claude chat in the desktop editor, a security sandbox,
physical input or a general agent success rate. [Evidence](evidence/m2-agent-pumphouse.json).
