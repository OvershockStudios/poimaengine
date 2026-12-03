# Windows Creator standalone agent connection

An automated Windows desktop trial used the installed 0.0.548 native engine
and desktop bridge with the updated managed Creator. It created a fresh project
from Home and opened **Connect a standalone agent** in **Connection settings**.
The bundled executable path contained a space and a non-ASCII character.

The trial read the Codex TOML and the Claude Code and Antigravity JSON from
the dialog. Independent parsers recovered the same absolute executable path
and `mcp --endpoint` arguments from all three snippets. For each snippet a
separate Windows MCP client negotiated protocol 2025-11-25, listed the tools,
and called `world.inspect`. Every client observed the open project's world ID
at revision 1. The three client processes and Creator exited normally. A new
attempt against the same endpoint after Creator closed failed with a bounded
local connection timeout.

The project manifest and world remained byte-identical, and no Antigravity
configuration file was created. The trial exercised the displayed configuration
and native connection. It used a local MCP test client and did not exercise a
provider account, model turn, or the system clipboard.
