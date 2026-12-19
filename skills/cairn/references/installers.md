# Installer rules and pitfalls

Real bugs from Percona MCP servers built with CAIRN. Every installer must
avoid them. The doc-search template's `installer.py` is the reference
implementation; its client setup is `templates/_partials/client_config.py.j2`.

## Configure every client the user has

Register the server with each client found on the machine, using the formats
in [clients.md](clients.md): Claude Code (`claude mcp add --scope user`),
Claude Desktop (JSON), Codex (`codex mcp add`), Copilot
(`~/.copilot/mcp-config.json`), Cursor / Grok Build (`~/.cursor/mcp.json`).
Ask before adding to clients other than Claude. All entries use the same
absolute `command`, `args` and `env`.

## Clean up previous installs

1. Remove this server's old entries from `~/.claude/settings.json`
   (`<name>` and `DISABLED-<name>`): Claude Code never loaded them. Ask first and
   keep a backup.
2. Run `claude mcp remove --scope user <name>` / `codex mcp remove <name>`
   before adding, so re-running the installer is safe.
3. Find old install directories from the command path or `DOTENV_PATH` of old
   entries; offer to back up their `.env` before removing them.

## Config file safety

- Never silently overwrite a config file that fails to parse: ask
  ("Could not parse {path}. Overwrite? (y/N)").
- Keep every existing key: `config.setdefault("mcpServers", {})`, then set one entry.

## Credentials

- Secrets go in the `.env` (mode `0o600`, in `.gitignore`), never in MCP config.
- Prompt with `getpass.getpass()`, never `input()`.
- Never show secrets in commands you print or run.
- Credential validation must warn and offer to continue, not fail hard: paste
  errors are common. Show troubleshooting tips.

## Piped execution (`curl ... | bash`, `curl ... | python3 -`)

stdin is the pipe, so prompts hit EOF. At the top of `main()`:

```python
def _reopen_tty() -> None:
    if not sys.stdin.isatty():
        try:
            sys.stdin = open("/dev/tty", "r")
        except OSError:
            pass  # Windows or no TTY
```

The bash bootstrap should stay non-interactive and hand prompts to the Python
installer (`uv run --python 3.12 installer.py < /dev/tty`). Do not use
`exec bash <(curl ...) </dev/tty`.

## Python dependencies

- Wrong: `uv pip install -e .` (fails without an active venv).
- Right: `uv sync`, or `uv venv .venv && uv pip install -e . --python .venv/bin/python`,
  or no install step at all with `uv run --directory <path> ...` as the MCP entry.
- Pin major versions (`mcp>=2.4,<3`). An unpinned `mcp>=1.0` broke when mcp 2.0
  removed `mcp.server.fastmcp`; an unpinned `elasticsearch` breaks on v9.

## DOTENV_PATH loading in server code

MCP hosts start servers in arbitrary working directories, so a relative `.env`
(for example `pydantic-settings` `env_file=".env"` alone) fails silently.
Load `DOTENV_PATH` first, then fall back to `./.env` and the project's `.env`.
This needs `python-dotenv` as an explicit dependency. The CAIRN runtime does
this (`_find_dotenv()`).

## Remote mode

Offer "Remote (shared server, needs VPN)" or "Local (own credentials)". Both
clone and install the code. Remote writes `REMOTE_MCP_URL` (and the token to
the `.env`); local writes credentials to the `.env`. Never use
`uvx mcp-proxy <url>` as the MCP entry ([transports.md](transports.md)).
