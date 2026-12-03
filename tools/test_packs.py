#!/usr/bin/env python3
"""Contract tests for the language packs (the data rails the gate leans on).

These assert the pack *contract*, not the prose:

  * every pack defines every option label and tip (no silent English fallback),          #19
  * every pack has the same key set, and the same `{placeholder}` names for each key,    #20
  * every tip is >= 2 non-empty, non-repeated paragraphs,                                 #21
  * every enum option's English tip names each of its choices,                           #18
  * labels/phases may span lines, but a one-paragraph tip is still rejected,        #22
  * `ui:sec_tip:*` and `dlg:*` values may also span lines,                          #22
  * a valid two-paragraph tip still passes (positive control),                       #22

check_packs.py enforces the same rules for the gate; this module is the unit-test entry point
(so a failing assertion names the exact broken key).  Run:  python tools/test_packs.py
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import check_packs  # noqa: E402
import options  # noqa: E402


def option_keys() -> set[str]:
    keys: set[str] = set()
    for o in options.OPTIONS:
        keys.add(f"opt:{o.key}:label")
        keys.add(f"opt:{o.key}:tip")
    return keys


def structure_regression_problems() -> list[str]:
    """#22: lock the structure rule — labels/phases may span lines, tips may not.

    A multi-line label and a multi-line phase name must pass `check_pack`, while a tip
    reduced to a single paragraph must still be flagged.  This guards both directions: a
    future check that rejects newlines in labels, and any loosening of the tip paragraph rule.
    Latin suffixes are used so the assertion holds for a non-CJK reference pack too.
    """
    packs = check_packs.load_packs()
    if not packs:
        return ["no packs to test"]
    import phases

    reference: set[str] = set()
    for table in packs.values():
        reference |= set(table)
    code = next(iter(packs))
    base = packs[code]
    min_tip = 120
    min_tip_cjk = 48 if code in check_packs.DENSE_SCRIPTS else min_tip
    label_key = next(k for k in base if k.endswith(":label"))
    phase_key = "phase:" + phases.PHASES[0]
    tip_key = next(k for k in base if k.endswith(":tip"))
    problems: list[str] = []

    multiline = dict(base)
    multiline[label_key] = multiline[label_key] + "\nsecond line"
    multiline[phase_key] = multiline[phase_key] + "\nphase two"
    for prefix in ("ui:sec_tip:", "dlg:"):
        key = next((k for k in base if k.startswith(prefix)), None)
        if key:
            multiline[key] = multiline[key] + "\nsecond line"
    probs, _ = check_packs.check_pack(code, multiline, reference, min_tip, min_tip_cjk)
    if probs:
        problems.append(f"multi-line label/phase/sec_tip/dlg rejected: {probs[:3]}")

    single = dict(base)
    single[tip_key] = "Only one paragraph with no blank line."
    probs, _ = check_packs.check_pack(code, single, reference, min_tip, min_tip_cjk)
    if not any("paragraph" in p for p in probs):
        problems.append("one-paragraph tip was not flagged")

    two = dict(base)
    two[tip_key] = ("First paragraph with enough words to comfortably clear the one hundred twenty "
                    "character threshold.\n\nSecond paragraph with distinct content that also clears "
                    "the length bar without any trouble at all.")
    probs, _ = check_packs.check_pack(code, two, reference, min_tip, min_tip_cjk)
    if any("paragraph" in p for p in probs):
        problems.append("valid two-paragraph tip was flagged")
    return problems


def main() -> int:
    packs = check_packs.load_packs()
    if not packs:
        print("FAIL - no packs found")
        return 1
    problems: list[str] = []

    # #19: per-pack option coverage
    want = option_keys()
    for code, table in sorted(packs.items()):
        missing = sorted(want - set(table))
        if missing:
            problems.append(f"{code}: missing {len(missing)} option key(s): {missing[:4]}")

    # #20a: identical key sets (compare every pack against the first)
    first_code = next(iter(packs))
    first_keys = set(packs[first_code])
    for code, table in sorted(packs.items()):
        if set(table) != first_keys:
            problems.append(f"{code}: key set differs from {first_code}")

    # #20b: placeholder parity
    problems += check_packs.placeholder_parity_problems(packs)

    # #21: paragraph structure
    for code, table in sorted(packs.items()):
        for key, value in table.items():
            if key.endswith(":tip"):
                problems += [f"{code}: {p}" for p in check_packs.paragraph_problems(key, value)]

    # #18: English choices named
    problems += check_packs.choices_problems(packs)

    # #22: multi-line labels/phases accepted, single-paragraph tips rejected
    problems += structure_regression_problems()

    if problems:
        print(f"FAIL - {len(problems)} problem(s)")
        for problem in problems:
            print("  -", problem)
        return 1
    print(f"PASS - {len(packs)} packs, {len(want)} option keys each, "
          f"{len(first_keys)} total keys, placeholders and paragraphs consistent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
