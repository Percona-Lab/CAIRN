#!/usr/bin/env bash
# Build the files a CAIRN GitHub release carries, into dist/. Publishes nothing.
#
#   scripts/build_release.sh
#
# Produces, for version X.Y.Z (read from pyproject.toml):
#   dist/cairn_mcp-X.Y.Z-py3-none-any.whl and .tar.gz   (uv build)
#   dist/cairn-plugin.zip    Claude Code plugin: .claude-plugin/, skills/cairn/, README.md, LICENSE
#   dist/RELEASE_NOTES.md    the CHANGELOG section for X.Y.Z plus install lines
#
# Then, after review, the maintainer runs the gh release command it prints.
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

python3 scripts/check_versions.py
python3 scripts/check_skill.py

version="$(python3 -c 'import tomllib;print(tomllib.load(open("pyproject.toml","rb"))["project"]["version"])')"
out="$root/dist"
mkdir -p "$out"
# Only this version's files are rebuilt; older ones in dist/ are left alone.
rm -f "$out/cairn_mcp-$version"* "$out/cairn-plugin.zip" "$out/RELEASE_NOTES.md"

uv build --out-dir "$out" >/dev/null

stage="$(mktemp -d)"
trap 'rm -rf "${stage:?}"' EXIT
mkdir -p "$stage/skills"
cp -R .claude-plugin "$stage/"
cp -R skills/cairn "$stage/skills/"
cp README.md LICENSE "$stage/"
find "$stage" -name '.DS_Store' -delete
(cd "$stage" && zip -qrX "$out/cairn-plugin.zip" .claude-plugin skills README.md LICENSE)

# CHANGELOG section for this version: from "## X.Y.Z" up to the next "## ".
notes="$(awk -v v="$version" '
  /^## / { if (found) exit; if (index($0, "## " v) == 1) { found=1; next } }
  found { print }' CHANGELOG.md)"
[[ -n "$notes" ]] || { echo "CHANGELOG.md has no section for $version" >&2; exit 1; }
# GitHub release bodies keep single newlines as line breaks, so join the
# CHANGELOG's hard-wrapped lines back into their paragraph or list item.
notes="$(printf '%s\n' "$notes" | python3 -c '
import sys
out = []
for line in sys.stdin.read().splitlines():
    s = line.strip()
    starts_block = not s or s.startswith(("#", "|", "- ", "* ", "```")) or s[:1].isdigit() and ". " in s[:4]
    if out and out[-1].strip() and not starts_block and not out[-1].lstrip().startswith(("#", "|", "```")):
        out[-1] = out[-1].rstrip() + " " + s
    else:
        out.append(line)
print("\n".join(out).strip())
')"

cat > "$out/RELEASE_NOTES.md" <<EOF
## Install

**Claude Code plugin:** install \`cairn\` from the Percona-Lab/claude-plugins marketplace, or download \`cairn-plugin.zip\` below.

**CLI** (needs [uv](https://docs.astral.sh/uv/)):

\`\`\`bash
uvx --from git+https://github.com/Percona-Lab/CAIRN@v$version cairn init
\`\`\`

$notes
EOF

echo "Built in $out:"
ls -1 "$out" | grep -E "cairn_mcp-$version|cairn-plugin.zip|RELEASE_NOTES.md"
cat <<EOF

To release (after the PR is merged and you have checked these files):
  git tag -a v$version -m "CAIRN $version" && git push origin v$version
  gh release create v$version --title "v$version" --notes-file dist/RELEASE_NOTES.md \\
    dist/cairn-plugin.zip dist/cairn_mcp-$version-py3-none-any.whl dist/cairn_mcp-$version.tar.gz
EOF
