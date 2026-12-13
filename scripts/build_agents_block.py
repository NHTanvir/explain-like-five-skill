#!/usr/bin/env python3
"""Build dist/AGENTS.block.md from SKILL.md; --check exits 1 when the file is stale."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "explain-like-five" / "SKILL.md"
BLOCK = ROOT / "dist" / "AGENTS.block.md"
START = "<!-- explain-like-five:start -->"
END = "<!-- explain-like-five:end -->"


def build() -> str:
    text = SKILL.read_text(encoding="utf-8")
    _, front, body = text.split("---", 2)
    desc = next(ln.split(":", 1)[1].strip() for ln in front.splitlines() if ln.startswith("description:"))
    body = body.strip().replace("`audiences.json` (next to this file)", "`<skill-dir>/audiences.json`")
    body = body.replace("# Explain like five", "## Explain like five (ELI5 skill)", 1)
    body = body.replace("\n## ", "\n### ").replace(
        "### Explain like five (ELI5 skill)", "## Explain like five (ELI5 skill)"
    )
    intro = (
        "Paste this block into AGENTS.md (Codex, Cursor, Gemini CLI, Copilot). Copy the "
        "`skills/explain-like-five` folder into your repo and read `<skill-dir>` as that folder's path."
    )
    body = body.replace("Say what you left out.", "Say what you left out.\n\n" + desc, 1)
    note = "<!-- Generated from skills/explain-like-five/SKILL.md. Do not edit by hand. -->"
    return f"{START}\n{note}\n{intro}\n\n{body}\n{END}\n"


def main() -> int:
    content = build()
    if "--check" in sys.argv:
        if not BLOCK.exists() or BLOCK.read_text(encoding="utf-8") != content:
            print("dist/AGENTS.block.md is stale; run: python3 scripts/build_agents_block.py")
            return 1
        return 0
    BLOCK.parent.mkdir(exist_ok=True)
    BLOCK.write_text(content, encoding="utf-8")
    print(f"wrote {BLOCK.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
