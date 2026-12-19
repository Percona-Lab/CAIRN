---
max_turns: 3
timeout_seconds: 300
tags: [should-trigger]
---
Our MCP server's remote proxy uses SSE and Claude Code says SSE is deprecated. Move it to Streamable HTTP and serve it over HTTPS so Grok can reach it.
