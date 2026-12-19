# Data connector (manual pattern)

There is no `data-connector` type in the CAIRN CLI. Build it by hand from
the starter (`cairn init` with `"project_type": "starter"`), following
vista-data-mcp (https://github.com/Percona-Lab/vista-data-mcp), which serves
ClickHouse and Elasticsearch to Percona users.

## Shape

- One connector module per data source (`ch_connector.py`, `es_connector.py`)
  with connection setup, safety guards and Markdown formatting.
- `mcp_server.py` with tools per source: list/describe (databases, tables,
  indices, mappings), sample rows, and one guarded query tool.
- Results as Markdown tables, which models read well.

## Rules

- **Each source is optional.** Its tools return a "not configured" message when
  its env vars are missing; the server still starts.
- **Lazy imports.** Import a connector inside the tool on first use, so a
  missing driver or bad config never breaks startup.
- **Read-only enforcement.** Allow only known-safe statement prefixes
  (`SELECT`, `SHOW`, `DESCRIBE`, `EXPLAIN`, `WITH`) and block mutation keywords
  (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `TRUNCATE`, `GRANT`).
  Prefer a read-only database user as well; the keyword check is a second line.
- **Limits.** Cap rows/hits and set query timeouts, configurable in the `.env`.
- **Credentials** in the DOTENV_PATH `.env` only (Security Doctrine).
- **Pin drivers' major versions** (for example `elasticsearch>=8,<9`: v9 changed the client API).
- Remote proxy and HTTPS serving come from the CAIRN runtime, as in every template.
