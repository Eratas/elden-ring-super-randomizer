#!/usr/bin/env python3
"""Contract tests for the language packs (the data rails the gate leans on).

These assert the pack *contract*, not the prose:

  * every pack defines every option label and tip (no silent English fallback),          #19
  * every pack has the same key set, and the same `{placeholder}` names for each key,    #20
  * every tip is >= 2 non-empty, non-repeated paragraphs,                                 #21
  * every enum option's English tip names each of its choices,                           #18
  * labels/phases/`ui:sec_tip:*`/`dlg:*` may span lines, while tips stay paragraph-  #22
    checked (one paragraph rejected, two distinct paragraphs pass, repeats rejected),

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
import phases  # noqa: E402

# Mirror the gate's thresholds (tools/gate.py MIN_TIP, check_packs CJK_DIVISOR) so the
# regression cases exercise the same limits the gate runs with.
MIN_TIP = 120
MIN_TIP_CJK = 48


def option_keys() -> set[str]:
    keys: set[str] = set()
    for o in options.OPTIONS:
        keys.add(f"opt:{o.key}:label")
        keys.add(f"opt:{o.key}:tip")
    return keys


def structure_regression_problems(packs: dict[str, dict[str, str]]) -> list[str]:
    """#22: lock the structure rule — non-tip values may span lines, tips may not.

    Each case mutates one value in a copy of the reference pack and asserts the expected
    `check_pack` verdict: a multi-line label/phase/`ui:sec_tip:*`/`dlg:*` passes, a
    one-paragraph tip is flagged, a valid two-paragraph tip passes, and a repeated-paragraph
    tip is flagged.  Latin text keeps the cases valid for a non-CJK reference pack.
    """
    reference: set[str] = set()
    for table in packs.values():
        reference |= set(table)
    code = next(iter(packs))
    base = packs[code]
    min_tip_cjk = MIN_TIP_CJK if code in check_packs.DENSE_SCRIPTS else MIN_TIP
    label_key = next(k for k in base if k.endswith(":label"))
    phase_key = "phase:" + phases.PHASES[0]
    tip_key = next(k for k in base if k.endswith(":tip"))
    sec_key = next((k for k in base if k.startswith("ui:sec_tip:")), None)
    dlg_key = next((k for k in base if k.startswith("dlg:")), None)

    multiline = dict(base)
    multiline[label_key] += "\nsecond line"
    multiline[phase_key] += "\nphase two"
    if sec_key:
        multiline[sec_key] += "\nsecond line"
    if dlg_key:
        multiline[dlg_key] += "\nsecond line"

    para = "Repeated paragraph content that is long enough to clear the length threshold with room."
    two = ("First paragraph with enough words to comfortably clear the length threshold.\n\n"
           "Second paragraph with distinct content that also clears the length bar.")
    cases = [
        ("multi-line label/phase/sec_tip/dlg", multiline, lambda p: bool(p)),
        ("one-paragraph tip", {**base, tip_key: "Only one paragraph with no blank line."},
         lambda p: not any("paragraph" in x for x in p)),
        ("valid two-paragraph tip", {**base, tip_key: two},
         lambda p: any("paragraph" in x for x in p)),
        ("duplicate-paragraph tip", {**base, tip_key: para + "\n\n" + para},
         lambda p: not any("repeated" in x for x in p)),
    ]
    problems: list[str] = []
    for name, table, is_bad in cases:
        probs, _ = check_packs.check_pack(code, table, reference, MIN_TIP, min_tip_cjk)
        if is_bad(probs):
            problems.append(f"{name}: {probs[:3]}")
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

    # #22: non-tip values may span lines; tips stay paragraph-checked
    problems += structure_regression_problems(packs)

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
