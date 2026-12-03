# Windows Creator approved brief recovery

An automated Windows desktop trial used the installed 0.0.548 native engine
and desktop bridge with updated managed Creator assemblies. The baseline
included the [missing-provider setup fix](m2-creator-missing-provider-setup.json).
The candidate included the managed change in `578b2b00`, carried into 0.0.586.
The trial used local protocol peers and covered Creator UI, reconnection and
brief dispatch. Provider authentication, installation and gameplay were
outside its scope.

For each provider, the trial created a project in Creator, approved a brief,
and tried to connect with a missing executable. It corrected the path in
**Connection settings**, connected, and sent the approved brief in the same
window. That recovery worked on both the baseline and candidate.

After closing and reopening the project, the trial manually selected the
intended provider and local executable in **Connection settings** and
connected again. The baseline retained the approval but left the request box
empty. **Send** produced no provider request until the request was typed.
On the candidate, **Use approved brief** filled the empty box with
`Build the approved game brief.` and left an existing draft intact.
The trial then selected **Send**.

| Local peer | Request observed after reopening |
| --- | --- |
| Codex app-server | `turn/start` after reading and resuming the stored thread |
| Claude Code ACP | `session/prompt` in a new session |
| Antigravity ACP | `session/prompt` in a new session |

All three peers received the exact approved brief text and SHA-256.
The manifest, world and brief file remained byte-identical across recovery.
All Creator processes exited normally. The optional `-CodexBrief` path in
the [Creator workspace test](../../tests/creator_workspace.ps1) also checks
the reopened prompt action and the retained brief hash.

## Remembered connection

A follow-up Windows trial used the same installed 0.0.548 native engine and
desktop bridge with the managed change from `6ea8ff1e`. After the first
successful connection, each fresh Creator process restored the selected
provider and the corrected absolute executable path from the Windows user
preferences. There was no peer traffic on reopen. **Connect** reached the
local peer without changing the selector or executable field. The same
three protocol requests in the table reached their peers with the approved
brief hash intact and byte-identical manifest, world and brief files.

For Antigravity, the trial also temporarily moved the saved executable out
of place. **Connect** opened **Connection settings** and exposed
**Install Antigravity**. The successful preference survived the failed
connection, and **Connect** worked again when the file was restored.
All Creator processes closed normally. The local peers exercised the
connection and dispatch flows without provider accounts.
