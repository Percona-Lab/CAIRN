#!/usr/bin/env bash
# Scaffold a project with CAIRN, install it, start it, and smoke-test it.
#
#   scripts/ci_smoke.sh <starter|api-integration|doc-search> <python|nodejs>
#   scripts/ci_smoke.sh http          # Python starter over HTTP with a bearer token
#   scripts/ci_smoke.sh add-server    # cairn add-server on tests/fixtures/sample_engine
#
# Needs uv (and node/npm for nodejs). Works locally and in CI.
set -euo pipefail

repo="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d "${TMPDIR:-/tmp}/cairn-smoke.XXXXXX")"
smoke=(uv run --quiet "$repo/scripts/smoke_test.py")
cairn=(uv run --quiet --project "$repo" cairn)

package_of() { python3 -c "import json,sys; from pathlib import Path; sys.path.insert(0,'$repo/src'); from cairn.prompts import complete_config; print(complete_config(json.loads(Path('$1').read_text()))['package_name'])"; }

mode="${1:?usage: ci_smoke.sh TYPE LANGUAGE | http | add-server}"

if [[ "$mode" == "http" ]]; then
  proj="$work/starter"
  "${cairn[@]}" init --config "$repo/tests/specs/starter.json" -o "$proj" > /dev/null
  (cd "$proj" && uv sync --quiet)
  py="$proj/.venv/bin/python"
  (cd "$proj" && "$py" -m smoke_starter.mcp_server --new-token)
  if [[ "$(uname)" != MINGW* ]] && [[ "$(stat -c %a "$proj/.env" 2>/dev/null || stat -f %Lp "$proj/.env")" != "600" ]]; then
    echo "SMOKE FAIL: .env is not mode 600" >&2; exit 1
  fi
  if (cd "$proj" && "$py" -m smoke_starter.mcp_server --http --host 0.0.0.0 2>/dev/null); then
    echo "SMOKE FAIL: --http on 0.0.0.0 was not refused" >&2; exit 1
  fi
  port=18765
  (cd "$proj" && exec "$py" -m smoke_starter.mcp_server --http --port "$port") &
  pid=$!
  trap 'kill $pid 2>/dev/null || true' EXIT
  for _ in $(seq 30); do curl -s -o /dev/null "http://127.0.0.1:$port/mcp" && break; sleep 1; done
  "${smoke[@]}" http --url "http://127.0.0.1:$port/mcp" --expect-401
  "${smoke[@]}" http --url "http://127.0.0.1:$port/mcp" --token-file "$proj/.env"
  echo "SMOKE OK: http"
  exit 0
fi

if [[ "$mode" == "add-server" ]]; then
  proj="$work/sample_engine"
  cp -R "$repo/tests/fixtures/sample_engine" "$proj"
  "${cairn[@]}" add-server "$proj" --from "$proj/src/engine/checks.py" --name "Engine MCP"
  grep -q "mcp>=2.4,<3" "$proj/pyproject.toml"
  grep -q "cairn:mcp-server" "$proj/README.md"
  (cd "$proj" && uv sync --quiet)
  "${smoke[@]}" stdio --tool run_check --args '{"name": "x", "level": 3}' -- "$proj/.venv/bin/python" "$proj/mcp_server.py"
  "${smoke[@]}" stdio --tool slow_check --args '{"name": "y"}' -- "$proj/.venv/bin/python" "$proj/mcp_server.py"
  echo "SMOKE OK: add-server"
  exit 0
fi

type="$mode"
lang="${2:?language: python or nodejs}"
spec="$work/spec.json"
python3 -c "import json; d=json.load(open('$repo/tests/specs/$type.json')); d['language']='$lang'; json.dump(d, open('$spec','w'))"
proj="$work/$type-$lang"
"${cairn[@]}" init --config "$spec" -o "$proj" > /dev/null

tool_args=()
if [[ "$type" == "doc-search" ]]; then tool_args=(--tool search_docs --args '{"query": "install"}'); fi

if [[ "$lang" == "python" ]]; then
  (cd "$proj" && uv sync --quiet)
  pkg="$(package_of "$spec")"
  "${smoke[@]}" stdio ${tool_args[@]+"${tool_args[@]}"} --cwd "$proj" -- "$proj/.venv/bin/python" -m "$pkg.mcp_server"
else
  (cd "$proj" && npm install --no-audit --no-fund --silent && npm run --silent build)
  "${smoke[@]}" stdio ${tool_args[@]+"${tool_args[@]}"} --cwd "$proj" -- node "$proj/dist/mcp-server.js"
fi
echo "SMOKE OK: $type $lang"
