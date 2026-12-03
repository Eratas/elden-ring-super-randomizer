#!/usr/bin/env python3
"""Style lint for option tooltips: no reasoning bleed, no program jargon, no markdown.

`check_packs.py` enforces the mechanical shape (paragraphs, length, quotes, dashes).
This closes the style half of TOOLTIPS.md that a machine can see:

  * English tips must not name the program's own machinery (row, column, table,
    field, id, pass, script, manifest, ini) or explain a choice ("unlike", "note
    that", "in earlier versions", first person);
  * no tip, in any language, may use markdown syntax, a Unicode arrow or check
    mark, an emoji, or a leading space or tab.

    python tools/lint_tips.py
    python tools/lint_tips.py --json      machine-readable report for CI

Exit code 0 when clean, 1 when a tip breaks a rule.  A failure here is a real
content problem, not a missing dev tool, so it never skips.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Iterator
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import check_packs  # noqa: E402
from tips import TIPS  # noqa: E402

# Program machinery and reasoning bleed, checked against the English source only:
# a translation carries the meaning, so these English words are the tell.
BANNED_EN = [
    "row", "column", "table", "field", "id", "pass", "script", "manifest", "ini",
    "under the hood", "the tool writes", "unlike", "in earlier versions",
    "note that", "this was changed because",
]
BANNED_EN_RE = re.compile(
    r"\b(" + "|".join(re.escape(w) for w in BANNED_EN) + r")\b", re.IGNORECASE
)
FIRST_PERSON_RE = re.compile(r"\b(i|we)\b", re.IGNORECASE)

# Formatting that a plain label must not carry, checked in every language.  A table row is a
# line with two pipes; a lone pipe (e.g. "low | high") is prose, not markdown, and is allowed.
MARKDOWN_RE = re.compile(r"`|^[ \t]*#{1,6}[ \t]|^[ \t]*[>*+][ \t]|^[ \t]*\|.*\|", re.MULTILINE)
LEADING_SPACE_RE = re.compile(r"^[ \t]", re.MULTILINE)
SYMBOL_RE = re.compile(
    "[\u2190-\u21ff\u2300-\u27bf\u2b00-\u2bff\ufe0f\u2705\u274c"
    "\U0001f000-\U0001faff\U0001f1e6-\U0001f1ff]"
)


def load_packs() -> dict[str, dict[str, str]]:
    # Reuse the pack loader so the style lint and the pack gate agree on what a pack is.
    return check_packs.load_packs()


def tip_items(packs: dict[str, dict[str, str]]) -> Iterator[tuple[str, dict[str, str]]]:
    yield "en", {f"opt:{k}:tip": v for k, v in TIPS.items()}
    for code, table in packs.items():
        yield code, table


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Style lint for option tooltips.")
    parser.add_argument("--json", action="store_true",
                        help="emit machine-readable JSON to stdout instead of the text report")
    args = parser.parse_args(argv)

    packs = load_packs()
    problems: list[dict[str, str]] = []
    for code, table in tip_items(packs):
        for key, value in table.items():
            if not (key.startswith("opt:") and key.endswith(":tip")):
                continue
            if code == "en":
                for word in BANNED_EN_RE.findall(value):
                    problems.append({"code": code, "key": key, "rule": "program/reasoning term",
                                     "detail": word})
                if FIRST_PERSON_RE.search(value):
                    problems.append({"code": code, "key": key, "rule": "first person",
                                     "detail": "I/we"})
            md = MARKDOWN_RE.search(value)
            if md:
                problems.append({"code": code, "key": key, "rule": "markdown syntax",
                                 "detail": md.group(0)})
            if LEADING_SPACE_RE.search(value):
                problems.append({"code": code, "key": key, "rule": "leading space or tab",
                                 "detail": ""})
            symbol = SYMBOL_RE.search(value)
            if symbol:
                problems.append({"code": code, "key": key, "rule": "arrow/symbol/emoji",
                                 "detail": symbol.group(0)})

    if args.json:
        print(json.dumps({"ok": not problems, "count": len(problems), "problems": problems},
                         ensure_ascii=False, indent=2))
        return 1 if problems else 0

    if problems:
        print(f"TIPS LINT FAIL - {len(problems)} problem(s)")
        for p in problems:
            detail = f" {p['detail']!r}" if p["detail"] else ""
            print(f"  - {p['code']}: {p['key']}: {p['rule']}{detail}")
        return 1
    print("TIPS LINT PASS - no reasoning bleed, jargon, markdown or emoji in tips")
    return 0


if __name__ == "__main__":
    sys.exit(main())