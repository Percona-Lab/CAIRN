# CAIRN

**Create Any Integration, Run Naturally.** Scaffold production-ready MCP servers for any domain, and keep them to one doctrine for credentials, transports and client config.

Named for the stacked stone trail markers that guide climbers on mountain paths. Part of the [Alpine Toolkit](https://github.com/Percona-Lab).

## What it does

CAIRN generates complete, standalone MCP server projects, or adds an MCP server to a project you already have.

| Command | What it builds | Example |
|------|---------------|---------|
| `cairn init` → **API integration** | Wrap an external REST API as MCP tools | Slack, Jira, Stripe connectors |
| `cairn init` → **Doc search** | Semantic search over GitHub repos with Markdown | percona-dk, internal docs servers |
| `cairn init` → **Starter** | Minimal MCP server with one example tool | Quick prototypes, custom tools |
| `cairn add-server` | An `mcp_server.py` that wraps functions of an existing Python project | MARMOT |

A **data connector** (read-only database access) is a documented manual pattern, not a CLI type: see [skills/cairn/references/data-connector.md](https://github.com/Percona-Lab/CAIRN/blob/main/skills/cairn/references/data-connector.md).

Every generated Python server:

- uses the official MCP SDK (`mcp>=2.4,<3`) with major versions pinned;
- reads credentials only from a `.env` file named by `DOTENV_PATH` (mode 600);
- serves stdio by default, and Streamable HTTP with `--http` (localhost) or `--https` (TLS, bearer token, Host allowlist);
- can forward tool calls to a shared remote server (`REMOTE_MCP_URL`), connecting lazily so it starts even off VPN.

Installers register the server with Claude Code, Claude Desktop, OpenAI Codex, GitHub Copilot and Cursor / Grok Build.

## Install

**As a Claude Code plugin (recommended):** in Claude Code, run

```
/plugin install cairn --marketplace Percona-Lab/claude-plugins
```

or download [`cairn-plugin.zip`](https://github.com/Percona-Lab/CAIRN/releases/latest/download/cairn-plugin.zip) from the latest release. Then ask Claude: "Create a new MCP server", "Add an MCP server to this project", or "Make this MCP server work with Codex".

**Or run the CLI directly** (needs [uv](https://docs.astral.sh/uv/)):

```bash
uvx --from git+https://github.com/Percona-Lab/CAIRN@v0.4.0 cairn init
```

Without prompts, from a JSON spec (for CI and AI agents):

```bash
uvx --from git+https://github.com/Percona-Lab/CAIRN@v0.4.0 cairn init --config spec.json -o ./my-server
```

Add an MCP server to an existing Python project:

```bash
uvx --from git+https://github.com/Percona-Lab/CAIRN@v0.4.0 cairn add-server . --from src/my_pkg/engine.py --functions check,list_checks
```

## What gets generated

### API integration (Python example)

```
slack-mcp/
  .gitignore, LICENSE, .env.example, README.md
  pyproject.toml
  src/slack_mcp/
    connector.py       # API client class with auth + methods
    mcp_server.py      # MCP server wrapping connector methods as tools
```

### Doc search (Python example)

```
acme-dk/
  install-acme-dk          # curl|bash one-liner
  install-acme-dk.ps1      # irm|iex one-liner
  installer.py             # Cross-platform interactive installer
  .gitignore, LICENSE, .env.example, README.md
  pyproject.toml
  src/acme_dk/
    mcp_server.py          # MCP server with auto-refresh
    ingest.py              # Incremental ingestion pipeline
    server.py              # FastAPI REST API
    source_registry.py     # Source suggestions
```

### Starter

```
my-tool/
  .gitignore, LICENSE, README.md
  pyproject.toml (or package.json)
  src/my_tool/mcp_server.py (or src/mcp-server.js)
```

## Language support

Python (official MCP SDK) and Node.js (`@modelcontextprotocol/sdk`, bundled with esbuild) for all three project types. HTTP/HTTPS serving and the remote proxy are in the Python templates only.

## Use CAIRN's doctrine from any AI tool

Codex, Copilot and Cursor never see Claude skills. Paste this into your repo's `AGENTS.md` or `CLAUDE.md`:

```markdown
## MCP servers

MCP servers in this repo follow CAIRN (https://github.com/Percona-Lab/CAIRN).
Use its doctrine for credentials, transports and client config:
https://github.com/Percona-Lab/CAIRN/blob/main/skills/cairn/SKILL.md
```

## Maintainers

- `uv run --with pytest pytest tests` runs the unit tests.
- `python3 scripts/check_versions.py` checks that every version field and install line agree. CI runs it.
- CI (`.github/workflows/ci.yml`) scaffolds every project type in Python and Node, installs it, starts it over stdio, and runs `initialize`, `tools/list` and one tool call (`scripts/smoke_test.py`). The Python starter is also tested over HTTP with a bearer token.
- The skill is also published in the Percona-Lab/claude-plugins marketplace. Sync it with `scripts/sync-marketplace.sh <path-to-claude-plugins>` (or check for drift with `--check`), or point the marketplace entry at this repo (see the script's header).
- Releases: bump the version in `pyproject.toml`, `src/cairn/__init__.py`, `.claude-plugin/plugin.json`, `npm-wrapper/package.json`, the install lines and `CHANGELOG.md` (replace "unreleased" with the date). Run `scripts/build_release.sh`, which checks versions and the skill and builds the wheel, sdist, `cairn-plugin.zip` and `RELEASE_NOTES.md` into `dist/` and prints the tag and `gh release create` commands. Then sync the marketplace copy. Publishing to npm or PyPI is a manual workflow run (see `CHANGELOG.md` about the PyPI name).

See [CHANGELOG.md](https://github.com/Percona-Lab/CAIRN/blob/main/CHANGELOG.md) for breaking changes and what existing servers must do.

## License

MIT
