---
name: cairn
description: >
  Percona's MCP server builder and doctrine (CAIRN). Use whenever you create,
  add, change or debug an MCP server, in a new repo or inside an existing
  project; expose functions or a REST API as MCP tools; pick an MCP transport
  (stdio, Streamable HTTP, HTTPS, SSE) or auth; write MCP client config for
  Claude Code, Claude Desktop, OpenAI Codex, GitHub Copilot / VS Code, Cursor
  or Grok; or package a .mcpb bundle.
when_to_use: >
  Example requests: "create an MCP server for X", "add an MCP server to this
  project", "expose these functions as MCP tools", "wrap this API as MCP
  tools", "make this work with Codex / Copilot / Cursor / Grok", "serve this
  MCP server over HTTPS", "register it with claude mcp add", "fix .mcp.json",
  "migrate off SSE", "build a .mcpb", "like percona-dk but for", "cairn".
  Not for calling tools of an MCP server that is already set up, or for
  questions about MCP-unrelated APIs.
---

# CAIRN — Create Any Integration, Run Naturally

Doctrine and tooling for Percona MCP servers. Source:
https://github.com/Percona-Lab/CAIRN (this skill's version: 0.4.0).

Read the doctrine below before writing any MCP code. Then use the decision
table, and open a reference file only when the task needs it.

## Decision table

| Situation | Do this | Read |
|---|---|---|
| New MCP server project | `cairn init --config spec.json` (see "Running CAIRN") | — |
| Add an MCP server to an existing Python project | `cairn add-server <dir> --from <module.py>` | — |
| Existing Node project | Hand-write from `templates/starter/nodejs` | — |
| Wrap a REST API | api-integration type; get the OpenAPI spec first (API-First Doctrine) | — |
| Read-only database access (ClickHouse, Elasticsearch, Postgres) | Data-connector **manual pattern**: no CLI template | [references/data-connector.md](references/data-connector.md) |
| Register with Claude Code, Desktop, Codex, Copilot, Cursor, Grok | Use each client's CLI or file | [references/clients.md](references/clients.md) |
| Serve over the network, remote proxy, SSE migration | HTTPS Doctrine below | [references/transports.md](references/transports.md) |
| Write or fix an installer | Installer rules | [references/installers.md](references/installers.md) |
| One-click install for Claude Desktop | `.mcpb` bundle | [references/mcpb.md](references/mcpb.md) |

## Framework (pinned)

- **Python:** the official MCP SDK, `mcp>=2.4,<3`.
  `from mcp.server.mcpserver import MCPServer`; `MCPServer("name", instructions="...")`;
  `@mcp.tool()`. In mcp 2.x, `mcp.server.fastmcp` no longer exists and FastMCP
  is called `MCPServer`. Do not add the standalone `fastmcp` package.
- **Node:** `@modelcontextprotocol/sdk` `^1.32` (v1 is the current major on npm),
  Node 20+, bundled with esbuild into `dist/`.
- Cap the major version of every dependency (`>=x.y,<N`).
- Tools need named, typed parameters. `**kwargs` tools are rejected.
- A stdio server must never print to stdout: log to stderr.

## Security Doctrine (mandatory)

1. **Credentials never leave the machine.** No secrets in MCP config files
   (`~/.claude.json`, `.mcp.json`, `claude_desktop_config.json`,
   `~/.codex/config.toml`, `mcp-config.json`, `~/.cursor/mcp.json`), in command
   arguments, in inline env vars on a command line, or in source files. Config
   files are synced, logged and shown in client UIs.
2. **DOTENV_PATH is the only credential flow.** Secrets live in a `.env` file
   with mode `0o600`, listed in `.gitignore`. MCP config passes only its path:
   `"env": {"DOTENV_PATH": "/abs/path/.env"}`. The server loads that file at
   startup (fallbacks: `./.env`, then the project's `.env`).
3. **Hidden prompts.** Installers read secrets with `getpass.getpass()`, never `input()`.
4. **Absolute paths.** MCP hosts run with a minimal PATH. Every config entry
   uses the absolute path of `uv`, `node` or `python` (resolve with
   `shutil.which` plus common install locations).

## HTTPS Doctrine (mandatory when a server listens on the network)

1. **stdio by default.** Network serving is opt-in (`--http` / `--https`).
2. **Bind to localhost by default** (`127.0.0.1`). Plain HTTP is localhost only.
3. **Off localhost, require all three:** TLS (`--cert`, `--key`), a bearer
   token on every request (constant-time compare), and a Host allowlist
   (`--public-name`, enforced with `TransportSecuritySettings`) against DNS rebinding.
4. **The token lives in the DOTENV_PATH `.env`** (mode 600; refuse to start if
   group or others can read it). Create it with `--new-token`, which never
   prints it. Never accept a token from argv or MCP config.
5. **Remote callers cannot make the server read local files.** Over HTTP,
   tools that take a path refuse it and ask for inline content
   (`refuse_local_path()` in the templates).
6. Transport is **Streamable HTTP** at `/mcp`. SSE is deprecated: keep it only
   for existing clients.

Every CAIRN Python server already implements this (`mcp_server.py --help`).
Details and code: [references/transports.md](references/transports.md).

## Remote Proxy Doctrine (servers with a shared remote mode)

1. **Startup never contacts the remote.** Tools register instantly, even off
   VPN; the connection is made lazily inside each tool call. Never use
   `uvx mcp-proxy <url>` as the MCP entry: it dies at startup when DNS fails,
   and the client shows "Server disconnected".
2. **Both modes run the same local server.** Local mode sets `DOTENV_PATH`;
   remote mode sets `REMOTE_MCP_URL` (Streamable HTTP) and keeps
   `REMOTE_MCP_TOKEN` in the `.env`. `REMOTE_SSE_URL` is the legacy SSE variant.
3. **Every remote failure returns friendly markdown** ("Cannot reach the
   server. Connect to VPN and try again."). Never raise, never exit.
4. **The installer clones and installs in both modes.**
5. **Fallback chain in every tool:** local credentials → `_call_remote()` →
   "not configured" message with install instructions.

## API-First Doctrine (mandatory for REST API wrappers)

1. Get the real OpenAPI/Swagger spec before writing connector code (ask for
   the URL, download it, or ask for curl samples). Never guess endpoints.
2. Take base URL, auth scheme, paths and exact parameter names from the spec.
3. Commit the spec (`spec.yaml` / `openapi.json`) to the repo.

(Learned the hard way: the Clari Copilot connector was written from guesses
and had to be rewritten after the spec was downloaded.)

## Running CAIRN

Requires [uv](https://docs.astral.sh/uv/). Check with `command -v uv`; if
missing, ask the user before installing it.

**New project, without prompts** (preferred when you drive it): write a spec
file, then run:

```bash
uvx --from git+https://github.com/Percona-Lab/CAIRN@v0.4.0 cairn init --config spec.json -o ./my-server
```

```json
{"project_type": "api-integration", "project_name": "Acme MCP", "language": "python",
 "service_name": "Acme", "base_url": "https://api.acme.com", "auth_method": "bearer",
 "tools": [{"name": "list_items", "description": "List items"}]}
```

`project_type`: `api-integration`, `doc-search` or `starter`. `language`:
`python` (default) or `nodejs`. Doc search takes
`"stacks": [{"name": "...", "sources": [{"slug": "owner/repo", "keywords": [...]}]}]`.
Run `cairn init` without `--config` for the interactive prompts (needs a TTY).

**Existing Python project:**

```bash
uvx --from git+https://github.com/Percona-Lab/CAIRN@v0.4.0 cairn add-server . --from src/pkg/module.py --functions a,b
```

It reads the module with `ast` (never runs it), writes `mcp_server.py`, runs
`uv add mcp python-dotenv`, and appends a README section. Review the
generated wrappers: arguments it could not expose safely are noted in comments.

## After scaffolding

1. Review the code. API integration: replace each tool's `params` dict with
   typed arguments named exactly as in the spec, and implement the connector.
   Doc search: tune `source_registry.py` and `_build_page_url()`. Starter: add tools.
2. Python: `uv sync`, then run the server once: `uv run python -m <package>.mcp_server`.
   Node: `npm install && npm run build` (commit `dist/`).
3. Register it with the user's clients: [references/clients.md](references/clients.md).
4. `git init && git add -A && git commit -m "Initial scaffold from CAIRN"`.

## Pointing other AI tools at this doctrine

Codex, Copilot and Cursor never see Claude skills. Suggest adding this line to
the repo's `AGENTS.md` or `CLAUDE.md`:

> MCP servers in this repo follow CAIRN (https://github.com/Percona-Lab/CAIRN).
> Use its doctrine for credentials, transports and client config.
