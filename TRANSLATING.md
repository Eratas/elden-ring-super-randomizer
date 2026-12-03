# Translating the Super Randomizer

The window, the dialogs and the tooltips are translated; the reports and the game text stay English.
English is the source of truth and the fallback — a key a pack omits silently shows English, so a pack
must define **every** key the reference pack defines.

## Key prefixes

| Prefix | What it is | Where the English lives |
|---|---|---|
| `opt:<key>:label` | an option's checkbox label | `tools/options.py` |
| `opt:<key>:tip` | an option's tooltip (2–3 paragraphs) | `tools/tips.py` |
| `ui:<name>` | window chrome (buttons, titles, status) | `tools/ui/app.py` (the `self.t(...)` fallback) |
| `dlg:<name>` | dialog strings (Loot simulator, popups) | `tools/ui/app.py`, `tools/ui/lootdialog.py` |
| `ui:sec_tip:<section>` | a section header's tooltip | `tools/ui/app.py` (`SECTION_TIPS`) |
| `phase:<name>` | a phase name in the progress bar | `tools/phases.py` |
| `ui:tok:<value>` | enum display labels (comboboxes) | left English on purpose — the translated tips keep the English mode names, so translating these would desync |

Every English `opt:*:tip` is written to the pattern in [TOOLTIPS.md](TOOLTIPS.md). Translate the
meaning and keep the shape: the same paragraph count, plain text, no added detail.

## Rules a pack must satisfy (the gate enforces them)

- Same key set as the reference pack; no empty values.
- Placeholders in braces (`{name}`, `{n}`, `{path}`, `{error}`, `{good}`, `{what}`, `{first}`, `{others}`) must match the English exactly.
- Every `opt:*:tip` is at least 120 characters (Japanese/Chinese at least 48) and at least two paragraphs (blank-line separated).
- Numeric ranges use an en-dash (`1–3`), asides use an em-dash (`—`) in Russian; a hyphen between digits is rejected.
- Straight double quotes must balance within a pack; use the locale's quote style.
- No CJK in a non-CJK pack; Japanese/Chinese must use `。` or `、`.
- A tip must not be byte-identical to the English one.
- Tips carry no markdown, emoji, arrows or reasoning bleed (`tools/lint_tips.py`).
- Labels (`opt:*:label`) and phase names (`phase:*`) may contain newlines for soft wrapping; only
  `opt:*:tip` is paragraph-checked (at least two blank-line-separated paragraphs).

## Workflow

```bat
python tools\check_packs.py --en                          rem the full English source + a health check
rem   ... translate the keys ...
python tools\check_packs.py --min-tip 120 --strict-structure   rem what the gate runs
python tools\lint_tips.py                                 rem style: no markdown, emoji or reasoning bleed
python tools\gate.py                                      rem the whole gate
```

## Supported languages

English is the source. Fourteen complete packs ship today: German, Spanish, French, Italian, Dutch,
Polish, Portuguese (Brazil), Portuguese (Portugal), Swedish, Finnish, Russian, Japanese, Korean,
Simplified Chinese (简体中文).

## Adding a language

1. Copy `tools/lang_fr.py` to `tools/lang_<code>.py` and translate every value.
2. Register it in `tools/i18n.py` (`LANGUAGES`). `check_packs.py` reads that same list, so there is no
   second place to edit.
3. Run `python tools\gate.py` — it fails until the new pack is complete and in step.