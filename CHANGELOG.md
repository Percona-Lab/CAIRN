# Changelog

## 0.4.0 (unreleased)

Fixes from the December 2026 audit (done while building Percona-Lab/MARMOT).
Every finding was checked against the code, the live registries and each
client's current docs before changing anything.

### Breaking changes

| Change | Who is affected | What to do |
|---|---|---|
| Python templates use the official MCP SDK 2.x (`mcp>=2.4,<3`, `from mcp.server.mcpserver import MCPServer`) instead of the standalone `fastmcp` package. | New scaffolds. Existing servers keep working until they re-resolve dependencies (see below). | Nothing for new projects. For existing ones, see "Existing servers". |
| Remote proxy env var is now `REMOTE_MCP_URL` (Streamable HTTP, e.g. `https://host:8443/mcp`), with the bearer token in `REMOTE_MCP_TOKEN` in the `.env` file. | Installs that set `REMOTE_SSE_URL`. | Nothing yet: `REMOTE_SSE_URL` still works through the SSE client. Move when the remote server serves Streamable HTTP. |
| Installers register Claude Code with `claude mcp add --scope user` (stored in `~/.claude.json`), not by editing `~/.claude/settings.json`. | Anyone installed by an older installer. Claude Code does not load `mcpServers` from `settings.json`, so these servers were already missing from Claude Code. | Re-run the installer, or run the `claude mcp add` line from the README. The installer offers to remove the old `settings.json` entry (backup kept). |
| Python api-integration tools take one `params` dict instead of `**kwargs`. | Nobody: the old template never started (`**kwargs` tools are rejected by every FastMCP version). | Replace `params` with typed arguments named as in the OpenAPI spec. |
| Node templates need Node 20+ and `@modelcontextprotocol/sdk` `^1.32`. | New Node scaffolds. | None. |
| Node doc-search reads `CHROMA_URL` (default `http://localhost:8000`). | Nobody: the old template passed a directory to `ChromaClient`, which only talks to a Chroma server, so it never returned results. | Run a Chroma server (`uvx --from chromadb chroma run --path data/chroma`). |
| Publishing to PyPI and npm is manual (`workflow_dispatch` with a confirmation), not on every `v*` tag. | Maintainers. | Run the workflow by hand. The PyPI name `cairn-mcp` belongs to an unrelated project, so pick a free name before publishing to PyPI. |

### Existing servers built from CAIRN

- **vista-data-mcp** and **relay-bridge** depend on `mcp[cli]>=1.x` with no
  upper bound and import `mcp.server.fastmcp`, which `mcp` 2.x removed
  (`ModuleNotFoundError: No module named 'mcp.server.fastmcp'`). vista-data-mcp
  has a `uv.lock`, so existing installs keep 1.x until someone upgrades the lock.
  relay-bridge has no lock file, so a fresh install resolves `mcp` 2.x and fails
  at startup. **Do now:** pin `mcp[cli]>=1.2,<2` in both. **Later:** move to
  `mcp>=2.4,<3` (`MCPServer`, same decorators; see the SDK migration guide).
- **percona-dk** pins `fastmcp>=2.0,<4` and keeps working. No change needed;
  moving to the official SDK is optional.
- **All three installers** write `mcpServers` into `~/.claude/settings.json`,
  which Claude Code does not read. Switch them to `claude mcp add --scope user`
  (copy `configure_claude_code` and `cleanup_legacy_claude_code_entry` from
  `templates/_partials/client_config.py.j2`). Claude Desktop config is unchanged.
- **Remote servers on SSE** (vista-data, relay-bridge on SHERPA): keep serving
  `/sse` for current installs and add Streamable HTTP at `/mcp`
  (`--transport streamable-http`). Then switch installers to `REMOTE_MCP_URL`.
  relay-bridge's documented remote command listens on `0.0.0.0` without TLS or a
  token; under the new HTTPS doctrine that needs `--https`, a bearer token and
  a Host allowlist, or must stay reachable only inside the VPN.

### Added

- `cairn init --config spec.json`: scaffold without prompts (CI, Claude).
- `cairn add-server <dir> --from module.py`: add an MCP server to an existing
  Python project. Wraps existing functions as tools (read with `ast`, never run).
- HTTPS doctrine and template support in every Python server: `--http`
  (localhost only), `--https` (TLS; off localhost needs a bearer token and
  `--public-name` for the Host allowlist against DNS rebinding), `--new-token`
  (writes `MCP_HTTP_TOKEN` to the `.env` with mode 600 and never prints it),
  `refuse_local_path()` for tools that take file paths.
- Installers also configure OpenAI Codex (`codex mcp add`), GitHub Copilot
  (`~/.copilot/mcp-config.json`) and Cursor / Grok Build (`~/.cursor/mcp.json`).
- CI: unit tests, version agreement, skill checks, and a smoke test that
  scaffolds every project type in Python and Node, installs dependencies,
  starts the server over stdio, runs `initialize` and `tools/list`, and calls a
  tool. The Python starter is also tested over HTTP with a bearer token.
- `scripts/build_release.sh` builds the release files into `dist/` and publishes nothing.
- `scripts/sync-marketplace.sh` copies the skill and README into a Percona-Lab/claude-plugins
  checkout, or checks it for drift with `--check`.
- README snippet for a repo's `AGENTS.md` / `CLAUDE.md`.

### Changed

- Install line no longer hard-codes a wheel that 404s:
  `uvx --from git+https://github.com/Percona-Lab/CAIRN@v0.4.0 cairn init`.
  `scripts/check_versions.py` fails CI when versions or install lines disagree.
- `.claude-plugin/plugin.json` was 0.2.0 while the package was 0.3.0; all
  version fields now agree.
- The npm wrapper ran `uvx easymcp`, which is an unrelated PyPI package. It now
  runs `uvx --from git+https://github.com/Percona-Lab/CAIRN@v<its version> cairn`.
- Skill: new frontmatter that also triggers on existing projects, transports,
  auth, client config and `.mcpb`. `SKILL.md` keeps the doctrine and a decision
  table; MCPB, installer pitfalls, client config and transports moved to
  `skills/cairn/references/`.
- "Data connector" is documented as a manual pattern (vista-data-mcp), not a
  CLI type.

## 0.3.0 (2026-04-08)

Security doctrine, esbuild bundling, installer fixes.

## 0.2.0 (2026-03-31)

Renamed to CAIRN.

## 0.1.0 (2026-03-31)

Initial release.
