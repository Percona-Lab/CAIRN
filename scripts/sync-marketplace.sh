#!/usr/bin/env bash
# Copy the CAIRN skill, plugin manifest and README into a Percona-Lab/claude-plugins
# checkout, or check that checkout for drift.
#
#   scripts/sync-marketplace.sh /path/to/claude-plugins          # copy, then review and commit there
#   scripts/sync-marketplace.sh --check /path/to/claude-plugins  # exit 1 if the copy differs
#
# Preferred long-term fix: stop copying. A marketplace entry can point at
# this repo, whose root is already a plugin (.claude-plugin/plugin.json +
# skills/). In claude-plugins/.claude-plugin/marketplace.json:
#
#   {"name": "cairn", "source": {"source": "github", "repo": "Percona-Lab/CAIRN", "ref": "v0.4.0"}, ...}
#
# Then a CAIRN release only needs that "ref" bumped.
set -euo pipefail

check=0
if [[ "${1:-}" == "--check" ]]; then check=1; shift; fi
dest_repo="${1:?usage: sync-marketplace.sh [--check] /path/to/claude-plugins}"
src="$(cd "$(dirname "$0")/.." && pwd)"
dest="$dest_repo/plugins/cairn"

[[ -d "$dest_repo/.claude-plugin" ]] || { echo "not a marketplace checkout: $dest_repo" >&2; exit 2; }

if (( check )); then
  status=0
  diff -r "$src/skills/cairn" "$dest/skills/cairn" || status=1
  diff "$src/.claude-plugin/plugin.json" "$dest/.claude-plugin/plugin.json" || status=1
  diff "$src/README.md" "$dest/README.md" || status=1
  if (( status == 0 )); then echo "marketplace copy is in sync"; fi
  exit $status
fi

mkdir -p "$dest/skills" "$dest/.claude-plugin"
# rsync --delete keeps the copy exact (files removed here are removed there).
rsync -a --delete "$src/skills/cairn/" "$dest/skills/cairn/"
cp "$src/.claude-plugin/plugin.json" "$dest/.claude-plugin/plugin.json"
cp "$src/README.md" "$dest/README.md"
echo "Copied skills/cairn, plugin.json and README.md into $dest. Review with 'git -C $dest_repo diff' and commit there."
