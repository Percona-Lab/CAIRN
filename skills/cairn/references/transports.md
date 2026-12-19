# Transports: stdio, Streamable HTTP, HTTPS, SSE, remote proxy

Every CAIRN Python server inlines the same runtime
(`templates/_partials/python_runtime.py.j2`). This file explains it; copy it
rather than rewriting it.

## Command line

```
mcp_server.py                      stdio (what MCP clients launch)
mcp_server.py --http [--port N]    Streamable HTTP at http://127.0.0.1:N/mcp, localhost only
mcp_server.py --https --cert C --key K --host 0.0.0.0 --public-name mcp.example.com
mcp_server.py --new-token          append MCP_HTTP_TOKEN to the DOTENV_PATH .env (mode 600)
```

Refusals (the server exits with a message):

- `--http` with a non-loopback `--host`.
- `--https` without `--cert` and `--key`.
- Off localhost without `MCP_HTTP_TOKEN` in the `.env`.
- Off localhost without `--public-name`.
- A `.env` that group or others can read (`chmod 600` it).
- `--new-token` when a token already exists (remove the line to rotate).

## How it works (mcp >= 2.4)

```python
from mcp.server.transport_security import TransportSecuritySettings
security = TransportSecuritySettings(
    enable_dns_rebinding_protection=True,
    allowed_hosts=[name, f"{name}:*"],
    allowed_origins=[f"https://{name}", f"https://{name}:*"],
)
app = mcp.streamable_http_app(transport_security=security, host=host)
app = BearerAuth(app, token)           # ASGI middleware, hmac.compare_digest
uvicorn.run(app, host=host, port=port, ssl_certfile=cert, ssl_keyfile=key)
```

Tested behaviour: no token or a wrong token → 401; a Host header outside the
allowlist → 421; the right token → normal MCP responses.

The token is read from the `.env` file only. Do not accept it from argv,
from MCP config, or from a process environment set on a command line.

## Local files and remote callers

Over stdio the caller is the local user. Over HTTP it is whoever reaches the
port. A tool that accepts a file path must call `refuse_local_path(path)` and
return its message when it is not `None`; ask for inline content instead.
Reading files the server owns (its own index, its own cache) is fine.

## Remote proxy (lazy client)

```python
_REMOTE_URL = os.getenv("REMOTE_MCP_URL") or os.getenv("REMOTE_SSE_URL")

async def _call_remote(tool_name: str, arguments: dict) -> str:
    try:
        async with Client(_REMOTE_URL, auth=_remote_auth(), read_timeout_seconds=60) as client:
            result = await client.call_tool(tool_name, arguments)
        ...
    except Exception as e:           # includes ExceptionGroup from anyio
        return friendly_markdown(e)  # unreachable / refused token / other
```

- `mcp.Client(url)` speaks Streamable HTTP. `auth` is an `httpx2.Auth` that adds
  `Authorization: Bearer $REMOTE_MCP_TOKEN` (read from the `.env`) and records
  the response status, because the SDK's error does not include it.
- Errors arrive as nested `ExceptionGroup`s. Flatten them before matching
  "connection refused", "name or service not known" and so on.
- Tested: success, wrong token (friendly "check REMOTE_MCP_TOKEN"), DNS
  failure (friendly "cannot reach"), legacy SSE.

## SSE (deprecated) and migration

Claude Code's docs mark SSE deprecated and prefer HTTP. CAIRN keeps SSE only
for clients that already use it:

1. Remote server: keep serving `/sse` and add Streamable HTTP at `/mcp`
   (`MCPServer.streamable_http_app()`, or `--transport streamable-http` in
   servers that have it). Put both behind the HTTPS Doctrine.
2. Installers: write `REMOTE_MCP_URL=https://host/mcp` instead of `REMOTE_SSE_URL`.
3. Clients that still have `REMOTE_SSE_URL` keep working: the runtime uses the
   SSE client (`mcp.client.sse.sse_client`) when only that variable is set.
4. Remove `/sse` once no installs use it.
