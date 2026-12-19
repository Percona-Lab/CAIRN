#!/usr/bin/env python3
"""Fail if CAIRN's version numbers or install links disagree.

Checks pyproject.toml, src/cairn/__init__.py, .claude-plugin/plugin.json,
npm-wrapper/package.json, the CHANGELOG, and every install line in the
README, skill and skill references. Run in CI and before tagging.
"""

import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
errors: list[str] = []

version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
sources = {
    "src/cairn/__init__.py": re.search(r'__version__ = "([^"]+)"',
                                       (ROOT / "src/cairn/__init__.py").read_text()).group(1),
    ".claude-plugin/plugin.json": json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["version"],
    "npm-wrapper/package.json": json.loads((ROOT / "npm-wrapper/package.json").read_text())["version"],
}
for path, found in sources.items():
    if found != version:
        errors.append(f"{path} says {found}, pyproject.toml says {version}")

docs = [ROOT / "README.md", ROOT / "skills/cairn/SKILL.md", *sorted((ROOT / "skills/cairn/references").glob("*.md"))]
for doc in docs:
    text = doc.read_text()
    rel = doc.relative_to(ROOT)
    for pinned in re.findall(r"Percona-Lab/CAIRN@v([0-9][\w.\-]*)", text):
        if pinned != version:
            errors.append(f"{rel} installs CAIRN@v{pinned}, expected v{version}")
    if re.search(r"cairn_mcp-\d", text):
        errors.append(f"{rel} hard-codes a wheel file name; use 'uvx --from git+...@v{version}'")

changelog = ROOT / "CHANGELOG.md"
if not changelog.is_file() or not re.search(rf"^## \[?{re.escape(version)}\]?", changelog.read_text(), re.M):
    errors.append(f"CHANGELOG.md has no '## {version}' section")

if errors:
    print("Version check failed:\n  " + "\n  ".join(errors))
    sys.exit(1)
print(f"Version check ok: {version}")
