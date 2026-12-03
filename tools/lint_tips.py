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

Exit code 0 when clean, 1 when a tip breaks a rule.  A failure here is a real
content problem, not a missing dev tool, so it never skips.
"""
from __future__ import annotations

import importlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import options  # noqa: E402
from tips import TIPS  # noqa: E402

# Program machinery and reasoning bleed, checked against the English source only:
# a translation carries the meaning, so these English words are the tell.
BANNED_EN = [
    "row", "column", "table", "field", "id", "pass", "script", "manifest", "ini",
    "under the hood", "the tool writes", "unlike", "in earlier versions",
    "note that", "remember", "this was changed because",
]
BANNED_EN_RE = re.compile(
    r"\b(" + "|".join(re.escape(w) for w in BANNED_EN) + r")\b", re.IGNORECASE
)
FIRST_PERSON_RE = re.compile(r"\b(I|we)\b")

# Formatting that a plain label must not carry, checked in every language.
MARKDOWN_RE = re.compile(r"`|\||^[ \t]*[#>*+][ \t]", re.MULTILINE)
LEADING_SPACE_RE = re.compile(r"^[ \t]", re.MULTILINE)
SYMBOL_RE = re.compile(
    "[\u2190-\u21ff\u2300-\u27bf\u2b00-\u2bff\ufe0f\u2705\u274c"
    "\U0001f000-\U0001faff\U0001f1e6-\U0001f1ff]"
)


def load_packs() -> dict[str, dict[str, str]]:
    packs: dict[str, dict[str, str]] = {}
    for path in sorted(HERE.glob("lang_*.py")):
        code = path.stem[5:]
        sys.modules.pop(f"lang_{code}", None)
        try:
            module = importlib.import_module(f"lang_{code}")
        except Exception as error:  # a broken pack is check_packs' job; note and skip here
            print(f"{code}: import failed - {type(error).__name__}: {error}")
            continue
        table = getattr(module, "T", None)
        if isinstance(table, dict):
            packs[code] = table
    importlib.invalidate_caches()
    return packs


def tip_items(packs: dict[str, dict[str, str]]):
    yield "en", {f"opt:{k}:tip": v for k, v in TIPS.items()}
    for code, table in packs.items():
        yield code, table


def main() -> int:
    packs = load_packs()
    problems: list[str] = []
    for code, table in tip_items(packs):
        for key, value in table.items():
            if not (key.startswith("opt:") and key.endswith(":tip")):
                continue
            if code == "en":
                for word in BANNED_EN_RE.findall(value):
                    problems.append(f"{code}: {key}: program/reasoning term {word!r}")
                if FIRST_PERSON_RE.search(value):
                    problems.append(f"{code}: {key}: first person (I/we)")
            if MARKDOWN_RE.search(value):
                problems.append(f"{code}: {key}: markdown syntax")
            if LEADING_SPACE_RE.search(value):
                problems.append(f"{code}: {key}: leading space or tab")
            symbol = SYMBOL_RE.search(value)
            if symbol:
                problems.append(f"{code}: {key}: arrow/symbol/emoji {symbol.group(0)!r}")

    if problems:
        print(f"TIPS LINT FAIL - {len(problems)} problem(s)")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    print("TIPS LINT PASS - no reasoning bleed, jargon, markdown or emoji in tips")
    return 0


if __name__ == "__main__":
    sys.exit(main())