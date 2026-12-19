# MCP client configuration

Checked against each client's own docs in December 2026. Re-check a client's
docs when its behaviour looks different: these formats change.

Every example registers the same stdio entry. Only `DOTENV_PATH` (or
`REMOTE_MCP_URL`) goes in `env`, never a secret. Use absolute paths.

```
command: /abs/path/to/uv
args:    run --directory /abs/path/to/project python -m my_pkg.mcp_server
env:     DOTENV_PATH=/abs/path/to/project/.env
```

`templates/_partials/client_config.py.j2` implements everything below for
installers.

## Claude Code

Use the CLI; do not edit JSON by hand.

```bash
claude mcp add --scope user --env DOTENV_PATH=/abs/project/.env --transport stdio my-server -- \
  /abs/path/to/uv run --directory /abs/project python -m my_pkg.mcp_server
claude mcp get my-server        # check
claude mcp remove --scope user my-server
```

- Put another option (such as `--transport stdio`) between the last `--env` and
  the server name, or the CLI reads the name as another `KEY=value` pair.
- Everything after `--` is passed to the server unchanged.
- Scopes: `local` (default; this project, only you), `user` (all projects, only
  you) are stored in `~/.claude.json`. `project` writes `.mcp.json` at the repo
  root, which is committed and shared.
- `.mcp.json` supports `${VAR}` and `${VAR:-default}` expansion.
- HTTP server: `claude mcp add --transport http my-server https://host/mcp --header "Authorization: Bearer ${TOKEN}"`
  (in `.mcp.json`, reference an env var; never paste the token).
- **`~/.claude/settings.json` is not an MCP server location.** Older CAIRN
  installers wrote `mcpServers` there; Claude Code does not load them (they are
  missing from `claude mcp list`). Installers must remove `<name>` and
  `DISABLED-<name>` from that file (ask first, keep a backup) and re-register
  with `claude mcp add`.

## Claude Desktop

Edit the JSON file; restart Claude Desktop afterwards.

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

```json
{"mcpServers": {"my-server": {"command": "/abs/uv", "args": ["..."], "env": {"DOTENV_PATH": "/abs/project/.env"}}}}
```

Keep every other key (`config.setdefault("mcpServers", {})`). If the file does
not parse, ask before overwriting it. For no-terminal installs, ship a `.mcpb`
([mcpb.md](mcpb.md)).

## OpenAI Codex (CLI and IDE extension)

```bash
codex mcp add my-server --env DOTENV_PATH=/abs/project/.env -- /abs/uv run --directory /abs/project python -m my_pkg.mcp_server
codex mcp list
```

Stored in `~/.codex/config.toml` (project: `.codex/config.toml`, trusted projects only):

```toml
[mcp_servers.my-server]
command = "/abs/uv"
args = ["run", "--directory", "/abs/project", "python", "-m", "my_pkg.mcp_server"]
[mcp_servers.my-server.env]
DOTENV_PATH = "/abs/project/.env"
```

Streamable HTTP: `url = "https://host/mcp"` and
`bearer_token_env_var = "MY_TOKEN"` (the *name* of an env var, not the token).
`codex mcp add <name> --url https://host/mcp` adds one from the CLI.

## GitHub Copilot (VS Code agent mode, Copilot CLI)

VS Code now documents a portable format with a top-level `"mcpServers"` key:

- User: `~/.copilot/mcp-config.json` (or `$COPILOT_HOME/mcp-config.json`)
- Workspace (shared with the team): `.mcp.json` at the repo root, the same file
  Claude Code uses for project scope

```json
{"mcpServers": {"my-server": {"type": "stdio", "command": "/abs/uv", "args": ["..."],
  "env": {"DOTENV_PATH": "/abs/project/.env"}, "tools": ["*"]}}}
```

HTTP: `{"type": "http", "url": "https://host/mcp", "headers": {"Authorization": "Bearer ${MY_TOKEN}"}}`.
Env references are `${NAME}` or `${NAME:-default}`.

The older `.vscode/mcp.json` with a top-level `"servers"` key (with `inputs`
and `envFile`) is deprecated (VS Code says removal in February 2027). Read it
when migrating, but do not write new entries there.

## Cursor / Grok Build

Cursor's docs now describe the editor as Grok Build.

- User: `~/.cursor/mcp.json`; project: `.cursor/mcp.json`

```json
{"mcpServers": {"my-server": {"type": "stdio", "command": "/abs/uv", "args": ["..."],
  "env": {"DOTENV_PATH": "/abs/project/.env"}}}}
```

`envFile` works for stdio servers only. Interpolation: `${env:NAME}`,
`${workspaceFolder}`. Remote: `{"url": "https://host/mcp", "headers": {...}}`.

The Grok Build terminal UI uses `grok mcp add` (same shape as `claude mcp add`)
and `~/.grok/config.toml` `[mcp_servers.<name>]`. **It also loads
`~/.claude.json`, `.cursor/mcp.json` and project `.mcp.json`**, so a server
registered with `claude mcp add --scope user` already shows up there.

## Remote-only clients (Grok API, claude.ai connectors)

These cannot launch a local stdio process. They need the server served over
the network: `mcp_server.py --https` with a token and `--public-name`
([transports.md](transports.md)). The Grok API's remote MCP tool takes
`server_url` (Streamable HTTP or SSE), `server_label`, and `authorization`
(sent as the Authorization header). Never expose a server to the internet
without the HTTPS Doctrine.
