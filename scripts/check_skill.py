#!/usr/bin/env python3
"""Lint the CAIRN skill: frontmatter, listing length, links, size."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "cairn" / "SKILL.md"
LISTING_CAP = 1536  # description + when_to_use, per Claude Code docs
MAX_LINES = 500     # Claude Code docs: keep SKILL.md under 500 lines

text = SKILL.read_text()
errors = []
m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
if not m:
    sys.exit("SKILL.md has no frontmatter")
front = m.group(1)


def folded(key: str) -> str:
    block = re.search(rf"^{key}: >\n((?:  .*\n?)+)", front + "\n", re.M)
    if block:
        return " ".join(line.strip() for line in block.group(1).splitlines())
    line = re.search(rf"^{key}: (.+)$", front, re.M)
    return line.group(1).strip() if line else ""


desc, when = folded("description"), folded("when_to_use")
if not desc:
    errors.append("description is missing")
total = len(desc) + len(when)
if total > LISTING_CAP:
    errors.append(f"description + when_to_use is {total} chars (cap {LISTING_CAP})")
if re.search(r"[<>]", desc + when):
    errors.append("angle brackets show as &lt; / &gt; in the skill listing; use [brackets]")
if not re.search(r"^name: cairn$", front, re.M):
    errors.append("name must be 'cairn'")
if re.search(r"^paths:", front, re.M):
    errors.append("'paths' hides the description until a matching file is touched, "
                  "so the skill stops triggering for new projects; leave it out")

lines = text.count("\n")
if lines > MAX_LINES:
    errors.append(f"SKILL.md has {lines} lines (keep under {MAX_LINES}; move detail to references/)")

for md in [SKILL, *sorted((SKILL.parent / "references").glob("*.md"))]:
    for target in re.findall(r"\]\(((?!https?:)[^)#]+)\)", md.read_text()):
        if not (md.parent / target).exists():
            errors.append(f"{md.relative_to(ROOT)} links to missing {target}")

if errors:
    print("Skill check failed:\n  " + "\n  ".join(errors))
    sys.exit(1)
print(f"Skill check ok: {lines} lines, listing text {total}/{LISTING_CAP} chars")
