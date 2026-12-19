# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp>=2.4,<3"]
# ///
"""Smoke-test a scaffolded MCP server.

Starts the server over stdio (or connects over HTTP), then runs
initialize, tools/list and one tools/call. Exits non-zero on any failure.

  uv run scripts/smoke_test.py stdio -- <command> [args...]
  uv run scripts/smoke_test.py http --url http://127.0.0.1:8765/mcp --token-file .env
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys

from mcp import Client, StdioServerParameters


def _fail(msg: str) -> None:
    print(f"SMOKE FAIL: {msg}", file=sys.stderr)
    raise SystemExit(1)


async def _exercise(target, auth=None, tool: str | None = None, tool_args: dict | None = None) -> None:
    kwargs = {"auth": auth} if auth else {}
    async with Client(target, read_timeout_seconds=60, **kwargs) as client:
        info = client.server_info
        print(f"initialize ok: {info.name if info else '?'}")
        tools = (await client.list_tools()).tools
        names = [t.name for t in tools]
        print(f"tools/list ok: {names}")
        if not names:
            _fail("server exposes no tools")
        name = tool or names[0]
        result = await client.call_tool(name, tool_args or {})
        text = " ".join(getattr(b, "text", "") for b in result.content)
        print(f"tools/call {name} ok (isError={result.is_error}): {text[:200]!r}")
        if result.is_error:
            _fail(f"tool {name} returned an error: {text[:500]}")


class _Bearer:
    """Minimal httpx2-compatible auth that sets a bearer header."""

    def __new__(cls, token: str):
        import httpx2

        class Bearer(httpx2.Auth):
            def auth_flow(self, request):
                request.headers["Authorization"] = f"Bearer {token}"
                yield request

        return Bearer()


def _token_from_env_file(path: str, var: str) -> str:
    for line in open(path):
        key, sep, value = line.strip().partition("=")
        if sep and key == var:
            return value.strip().strip('"').strip("'")
    _fail(f"{var} not found in {path}")
    return ""


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="mode", required=True)
    s = sub.add_parser("stdio")
    s.add_argument("--tool")
    s.add_argument("--args", default="{}", help="JSON arguments for the tool call")
    s.add_argument("--cwd")
    s.add_argument("cmd", nargs=argparse.REMAINDER)
    h = sub.add_parser("http")
    h.add_argument("--url", required=True)
    h.add_argument("--tool")
    h.add_argument("--args", default="{}", help="JSON arguments for the tool call")
    h.add_argument("--token-file")
    h.add_argument("--token-var", default="MCP_HTTP_TOKEN")
    h.add_argument("--expect-401", action="store_true", help="expect the request to be refused")
    args = ap.parse_args()

    if args.mode == "stdio":
        cmd = [c for c in args.cmd if c != "--"]
        if not cmd:
            _fail("no server command given")
        params = StdioServerParameters(command=cmd[0], args=cmd[1:], cwd=args.cwd,
                                       env={**os.environ})
        asyncio.run(_exercise(params, tool=args.tool, tool_args=json.loads(args.args)))
        return

    auth = None
    if args.token_file:
        auth = _Bearer(_token_from_env_file(args.token_file, args.token_var))
    if args.expect_401:
        import httpx2
        r = httpx2.post(args.url, json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
                        headers={"Accept": "application/json, text/event-stream"})
        if r.status_code != 401:
            _fail(f"expected 401 without token, got {r.status_code}")
        print("unauthenticated request refused with 401: ok")
        return
    asyncio.run(_exercise(args.url, auth=auth, tool=args.tool, tool_args=json.loads(args.args)))


if __name__ == "__main__":
    main()
