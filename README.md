# Elden Ring Super Randomizer

[![static analysis](https://github.com/Eratas/elden-ring-super-randomizer/actions/workflows/static-analysis.yml/badge.svg)](https://github.com/Eratas/elden-ring-super-randomizer/actions/workflows/static-analysis.yml)

A window and a command line tool for **`regulation.bin`** — the single parameter file that holds every
item, weapon, spell, enemy drop, shop price, buff duration and flask location in Elden Ring. It rewrites
that file into a new mod folder, with a plain-text report of every change.

Written for game version **1.17.1** (Shadow of the Erdtree included) and the
[Mod Engine 2](https://www.nexusmods.com/site/mods/617) **1.4** / **ERR** mod loaders. Vanilla, the
[Item and Enemy Randomizer](https://www.nexusmods.com/eldenring/mods/12) and
[Elden Ring Reforged](https://www.nexusmods.com/eldenring/mods/11542) output all work as input, so you
can stack this on top of them.

> **What's new in v1.1.0** — **a lighter, simpler window and more presets.** A clean two-pane layout
> (a section list with live counts, one section at a time), a lighter and more vibrant palette, and
> eight new focused presets (25 in total). The start banner and the per-section bulk buttons are gone —
> presets are the way to switch things on. Full notes in the [Changelog](#changelog).

> **Previously in v1.0.17** — **two Portuguese variants.** The single Portuguese pack is split into
> **Português (Brasil)** and **Português (Portugal)**, so each reads naturally to its speakers, and a
> broken language pack now falls back to English cleanly instead of masking the error.

> **Previously in v1.0.16** — **fully translated and hardened.** Every window and dialog string, the
> Loot simulator included, is now translated in all 14 languages, and `check_packs.py --en` prints the
> English source and verifies it is healthy before a translator starts.

**Nothing is switched on when it starts.** You tick what you want, every control explains itself on
hover, options that cannot be used are greyed out, and the window remembers its size, its paths and
every setting. Current version: **1.1.0**, last updated **2026-12-03**.

```
Files and output
  Input   C:\Games\ELDEN RING\Game\regulation.bin
  Output  D:\mods\my-randomizer\regulation.bin
  Compression  kraken      Effort  max

Consumables and buffs
  [ ] Shuffle consumable effects
  [ ] Shuffle buff durations

Weapons
  [ ] Make somber weapons infusable
  [ ] Shuffle movesets
  [ ] Random default skill and affinity
  [ ] Randomize weapon stats

[Preview]  [Repack only]  [Randomize]
```

---

## Quick start

### Windows

Double-click **`randomize_gui.bat`**. It creates `%USERPROFILE%\.venvs\er_mod` on first run, installs
the two dependencies, and opens the window. A console stays behind it to show errors.

Command line:

```
randomize.bat --input "C:\Games\ELDEN RING\Game\regulation.bin" --output "D:\mods\my-mod\regulation.bin" --seed 12345 --weapons --random-loot-levels
randomize.bat --help
```

### Linux / macOS

```bash
./randomize_gui.sh                  # the window (needs python3-tk)
./randomize.sh --help
./randomize.sh --seed 12345 --weapons --dry-run
```

The venv lives at `~/.venvs/er_mod` (the project drive is exFAT and cannot hold a venv's symlinks).

### Requirements

* **Windows 10/11** for the window; Linux and macOS work through the `.sh` launchers.
* **Python 3.10 – 3.14** (the dependencies publish no wheels for 3.15 yet). The launchers find a
  suitable Python themselves; no `uv` needed.
* **tkinter** for the window — included in the python.org Windows installer, `sudo apt install
  python3-tk` on Ubuntu/WSL.
* Two dependencies only: `zstandard` (zstd output) and `cryptography` (the file's AES-256-CBC
  encryption). **`oo2core_6_win64.dll` is not a dependency** — it is RAD Game Tools' and ships with
  the game; without it the tool writes zstd instead of kraken.

### The output

A **mod folder**, not a single file:

```
D:\mods\my-mod\
  regulation.bin          <- load with Mod Engine 2 (or copy over the game's, backup first)
  msg\engus\...           <- only when weapon names are patched: ship it next to regulation.bin
  mapping.txt             <- item <- effect taken from, shop prices, sell prices, durations, flasks, start items
  weapons.txt             <- movesets, default skills, per-row stats
  gear.txt                <- armour columns, talisman rows
  loot.txt                <- which drop/chest/shop weapon got which upgrade level
  spells.txt              <- spell effects, spell stats
  drops.txt               <- enemy drop tables
  hp.txt, runes.txt       <- enemy hit points and rune drops
  loot_variants.txt       <- CONTENT: used by the runtime DLL; auto-copied beside regulation.bin with
                             Backup and replace, and next to the DLL when a Mod Engine folder is set
                             (--mod-loader / the remembered Install DLL folder); otherwise copy it there
  shops_periodic.txt      <- CONTENT: same, for the shops DLL
  variants.txt            <- the human-readable report of the same data (do NOT copy this one)
```

A run without Backup and replace prints a warning naming the manifests that were generated but not
copied. That warning is the difference between a working runtime mod and a log that says `inert`.

With Mod Engine 2:

```toml
[extension.regulation]
priority = 2               # higher than Fog Gate Randomizer, so it loads after it
```

Stacking with the Item and Enemy Randomizer / Fog Gate Randomizer: run their configured
`regulation.bin` through this tool. The last loaded file wins per row, and a row this tool *added* (a
synthesized somber affinity) does not exist in theirs, so their pass cannot see it.

---

## What it changes

| Area | Options |
|---|---|
| **Consumables** | every usable item (pots, greases, meats, boluses, tools, usable key items) receives another item's use effect; `shuffle` (every effect used exactly once) or `random` (repeats allowed); the use **animation** can stay with the effect, come from another item of the same class, or from any item; flasks and remembrances can join the pool; **stack sizes** shuffled; buff **durations** shuffled separately |
| **Spells** | every sorcery and incantation receives another spell's effect (one pool for both); the cast animation can stay, come from a spell with the same signature, or from any spell; **spell stats** (FP / stamina cost and requirements) randomized independently of the weapon stats |
| **Prices** | shop prices (`ShopLineupParam.value`) and sell prices (`EquipParamGoods.sellValue`) shuffled, or redrawn inside a range; sell prices optional; weapons, armour and Ashes of War can join the sell pool |
| **Shops** | every merchant slot is refilled from a curated pool of real items (no debug rows, no "Type N" armour, no Depleted Ash); a shop never repeats an item in one run, and small general shops are filled to the `--shop-stock-target` (40 by default) when the pools allow it — prices untouched |
| **Weapons** | somber/unique weapons become infusable (12 affinities + Ashes of War, rows named in the game's own text); movesets shuffled (melee ↔ shields, bows among bows); default skill rolled so it animates with the row's moveset; every affinity row gets its own randomized attack, guard, requirements, scaling, status build-up and stamina cost — each group tickable on its own; **requirements are derived from the scaling the row actually received**, so a Strength/Arcane split asks for both and a 20-Strength requirement never lands on an S-Arcane weapon; **Chaotic weapon effects** has its own section: **Shuffle on-hit bundles** and **Shuffle held bundles** move the complete effect bundle (including its text ids) inside a class, **Roll chaotic statuses** gives each row 0–2 real statuses from the input's own SpEffect table with matching text and no repeated family, and **Chaotic statuses on loot only** limits that roll to weapons that appear in loot. The stamina multiplier defaults to 0.8–1.2; Reset restores that range. |
| **Ashes of War** | every Ash of War can receive another ash's **skill** (Lion's Claw becomes Sky Shot) and/or another ash's **on-hit effects**; donors come only from ashes that fit the same weapon types, and the two switches are independent |
| **Loot** | enemy drop tables rerolled (choose the kinds); N independent rolls per enemy at P% each (default 3 at 25%, so a kill drops 0–3 items and 0.75 on average; 0 rolls = one guaranteed item); weapons in drop tables, chests, boss rewards and shops get a random upgrade level (+0…+25, somber +0…+10) with a **rarity curve**, and **bosses roll a better curve**; **rare unique weapons** and **upgrade materials** can turn up; every category can be **moved between enemies**, armour sets as a set. **Loot variants** (`--loot-variants`) writes a small manifest for the optional runtime DLL, which rerolls affinity, level and Ash on every weapon pickup and rerolls armour's reinforcement level (with optional stat clones and a weak resident effect). `--ash-chance` sets how often a rerolled pickup also mounts an Ash (default 50%). |
| **Armour & talismans** | swap the stat columns between pieces of the same slot, roll each piece's numbers again (optionally **keeping each set coherent**), or move armour to different enemies; talismans shuffle whole rows and can move between enemies. **Stat variants** (`--armor-variants`) clones rows with the same look and chosen stat columns for the runtime to hand out; `--rarity-labels` tags item names. |
| **Enemies** | rune drops (`NpcParam.getSoul`) and hit points (`NpcParam.hp`) shuffled, redrawn in a range, or scaled per band; bosses can be scaled back up and their runes coupled to their hit points |
| **World** | the Flask of Crimson Tears and the Flask of Cerulean Tears move to a random pickup / boss reward / gift / merchant, and what was there goes to the first Site of Grace; start with the Spirit Calling Bell and/or the Lantern |
| **Checking a seed** | a **loot simulator** builds the tables in memory and shows what N random kills dropped, without writing or compressing anything |
| **Safety** | **backup and replace** copies `regulation.bin` **and the whole `msg` folder** aside before overwriting them; **Revert** restores the newest backup and **Rollback** picks any backup, checks its checksums and restores it. **Install DLL** copies the optional native mod into Mod Engine. |
| **Output** | kraken (the game's own Oodle format, needs the game's `oo2core_6_win64.dll`), leviathan, zstd (no DLL, larger), or auto; fast or maximum effort; `--repack` repairs a regulation.bin another tool wrote in a form the game rejects |

**Not included**: a character-creation / starting-class randomizer, a `regulation.bin`
**enemies-and-bosses** randomizer (that is the
[Item and Enemy Randomizer](https://www.nexusmods.com/eldenring/mods/12)'s job), connectivity / seamless
co-op, an Elden Ring installation, an unpacked game, the game's own Oodle DLL (not shipped).

### Static file vs. runtime mod — what "random" can mean here

`regulation.bin` is one table shared by the whole game: every copy of a Longsword reads the same rows,
so **per-pickup variety needs a runtime mod**. This tool ships both halves:

* the **static rewrite** gives every affinity row its own stats, rerolls the affinity and upgrade level
  of dropped weapons, scrambles armour columns, and rolls the drop table again on every kill;
* `--loot-variants` writes `loot_variants.txt`, a small manifest the optional `loot_variants.dll` reads
  at pickup time. The DLL draws a fresh affinity, level and Ash for weapons and a fresh reinforcement
  level for armour, plus an optional stat clone and an optional **weak resident effect** (a small
  stamina/HP/FP regen or resistance, Diablo-style) when *Armour can carry a weak effect* is on, while
  the model and moveset stay recognisable;
* without the DLL the regulation is still a complete random run — the manifest is simply unused.

`--install-runtime` (or the window's **Install DLL** button) copies the DLL into the Mod Engine folder.
That is the Borderlands-style layer; the static file alone cannot do it. `--random-shop-stock` also
writes `shops_periodic.txt`, the manifest for the optional **shops DLL** that rerolls merchant stock
periodically in game (ini `every_minutes`, default 15); install it with the window's **Install shops
DLL** button or `python tools\install_runtime.py --kind shops_periodic`. For the roll rules, the
`E8` call-site hook, the AOB check to run after a game update, and the shops DLL's probe step, see
[DEVELOPMENT.md — Runtime mod](DEVELOPMENT.md#runtime-mod-loot-variants).

---

## The window

Twelve collapsible sections, ordered by what most runs need first: **Files and output · Loot and
upgrade levels · Prices and shops · Weapons · Chaotic Weapon Effects · Ashes of War · Armour and
talismans · Enemies: health and runes · Consumables and buffs · Spells · Flasks and starting items ·
Advanced.** Everything that decides *what* an enemy leaves behind sits in **Loot and upgrade levels**;
the **Enemies** section is only health and runes.

* **Presets** — a dropdown in the title bar loads a whole coherent set of options in one click; any
  manual change turns the box into **Custom**. Save your own with *Save preset*, move them between
  installs with *Export / Import* in the Advanced section, delete them with *Delete* (built-ins cannot be
  deleted).
* **Backup and replace** (Files and output, on by default) — before the generated file replaces your
  input, the tool copies every file it is about to overwrite into a timestamped
  `backups\<date-time>\` folder next to the program, with a `manifest.json` recording where each file
  came from. **Revert** restores the most recent one; the twenty newest are kept. Turn the option off to
  write only to the output folder and leave your files alone. Details below.
* **Open output folder** — opens the output folder in Explorer.
* **Backup / Revert / Rollback** — copy the input files (including the whole `msg` tree) aside, restore
  the newest backup, or choose any backup and check its checksums before restoring it.
* **Install DLL** — copies the optional loot-variants native mod into the Mod Engine `dll/offline`
  folder. The folder is detected automatically (and the choice is remembered); say no at the prompt to
  pick a different one with the folder browser. It writes no game data and can be used before or after
  a run. After a run the tool also drops `loot_variants.txt` / `shops_periodic.txt` next to the DLL.
* **Loot simulator** — pick how many kills (1–200) and a seed to list what those kills dropped (weapon
  affinity and upgrade level included), or choose **Preview full run** to run every pass and read the
  whole console summary (the log) without writing or compressing anything. Both use the settings
  currently ticked, cost seconds, and write nothing — the safe way to judge a seed or a set.
* **Find** next to the input field, the Oodle DLL and the text-archive folder searches this machine
  (Steam library, the usual Games folders, mod folders) and fills the field with the first hit; the
  others land in the dropdown.
* **Language** — the **Aa** dropdown, top right. It changes the window only: reports, console output and
  the game text stay in English. English plus fourteen complete packs: German, Spanish, French, Italian,
  Dutch, Polish, Portuguese (Brazil), Portuguese (Portugal), Swedish, Finnish, Russian, Japanese, Korean,
  Simplified Chinese.
  Adding one more is a single file, `tools/lang_<code>.py` — anything missing falls back to English per
  string, so a half-finished pack still runs. Start in a given language with
  `python tools/gui.py --lang pt`.
* **Log** — a toggle in the title bar; the log costs no height until you ask for it. *Copy log* copies
  everything the run printed.
* **Hover help** on every control: what it does in plain language, an example, then what it does under
  the hood (tables, fields, limits). It appears instantly and stays while the pointer is on it.
* **While a run is going**: a progress bar through every pass, the current pass, an elapsed clock.
  A two-minute maximum-effort compression looks like work, not a freeze.
* **The command line** the window will run is shown at the bottom — click it to copy. What you see is
  exactly what runs.
* **Preview** runs everything and shows the reports without writing a file; **Repack only** rewrites the
  input unchanged. Pressing *Randomize* with nothing ticked asks first, because the result would be a
  recompressed copy of the input.
* Size, position, open sections, the last paths and every option value are saved in `settings.json`
  next to the program. The window opens **centred** on the screen; the output folder you last used for an
  input file is offered again when you pick that input.
* The page scrolls, but the progress bar, command line, status line and buttons are packed **below** the
  scrolling area, not inside it, so nothing can end up behind the taskbar however the window is resized
  or maximized.

---

## Presets

| Preset | What it is for |
|---|---|
| **Gentle start** | consumables, spells, prices and buffs only. The safest first run. |
| **Classic randomizer** | the traditional set: effects and prices. Weapons stay as they are. |
| **Borderlands loot** | any enemy drops any weapon at a random affinity, upgrade level and stat roll, three rolls per kill at 100%, so every kill drops three things. With the runtime DLL, each pickup rolls its own affinity, level and Ash. |
| **Borderlands armory** | the gear version: armour and talismans drop everywhere, each piece gets fresh stats, and the runtime DLL rolls a new reinforcement level (and optional stat clone) per pickup. |
| **Loot and stats** | weapons get new movesets, skills and stats, and every weapon can drop anywhere. |
| **Armor and talismans** | armour numbers shaken and rolled, sets coherent, armour and talismans lootable anywhere. |
| **Ashes of War** | every ash gets another ash's skill and effects, and ashes drop from any enemy. |
| **Prices only** | what shops charge and pay. Nothing else. |
| **Boss rush** | runes and hit points redrawn, bosses roll the best upgrade curve, every enemy always drops. |
| **Boss hunt** | enemy HP redrawn but bosses scaled back up (1.5–2× HP and runes), runes coupled to HP. |
| **Level 1 run** | level 1 beginnings: every weapon and where it drops is random, but nothing is cruel. |
| **Balanced** | weapons and enemies tuned for an even, playable run. |
| **Glass cannon** | enemies have very little HP, so they die much faster. |
| **Full chaos** | every pass on. Expect a very different game and a slow compression. |
| **Vanilla-ish loot texture** | a thin texture: 3 rolls per enemy at 10%, so roughly one kill in three drops something, and a rare unique occasionally comes along with the ordinary loot. |
| **Event loot texture** | bigger drops: every enemy gets 5 rolls at 25%, and uniques are more common. |
| **Generous loot texture** | very rich loot: every enemy gets 8 rolls at 30%, and uniques are common. |

The bundles live in `presets.py`.

---

## How a run works

1. Decrypt `regulation.bin` (AES-256-CBC; the key is published by the modding community and a new key
   per version is added in `tools/erreg.py`), decompress the DCX (KRAK/zstd/DFLT) and read the BND4 of
   param files.
2. Parse only the tables it needs, from the paramdef XMLs in `tools/paramdef/`.
3. Run the passes in a fixed order — the random generator is shared, and some passes read what another
   is about to change: buff durations → consumable effects → stack sizes → prices → enemy runes → enemy
   hit points → enemy drops → shop stock → weapons → ashes of war → armour and talismans → loot shuffle →
   loot levels → weapon names → spells → flasks → starting items → boss scaling. The full table, with the
   tables and flags each pass touches, is below.
4. Rebuild the BND4, recompress (kraken via the game's own `oo2core_6_win64.dll`, or zstd) and
   re-encrypt with the same AES IV the file had.

The reports are generated from the same data structures, so `mapping.txt` is the exact list of what was
changed. **One seed, reproducible**: the seed is printed at the top of every report, and the same seed
with the same options produces a byte-identical file.

### The passes in detail

The order below is `tools/phases.py`; `tools/test_phases.py` fails if the engine or the window ever drifts
from it. Keep this table in step with that file.

| # | Pass | Table(s) | Option |
|---|---|---|---|
| 1 | buff durations | `SpEffectParam` | `--random-durations`, `--duration-mode`, `--duration-min/max` |
| 2 | consumable effects | `EquipParamGoods` | `--goods` / `--no-goods`, `--mode`, `--split-anim`, `--include-flasks`, `--include-remembrances` |
| 3 | stack sizes | `EquipParamGoods` | `--goods-quantity` |
| 4 | prices | `ShopLineupParam`, `EquipParamGoods` | `--random-prices`, `--price-mode`, `--price-min/max`, `--sell-prices`, `--sell-min/max`, `--sell-equipment` |
| 5 | enemy runes | `NpcParam.getSoul` | `--random-runes`, `--rune-mode`, `--rune-min/max` |
| 6 | enemy hit points | `NpcParam.hp` | `--random-enemy-hp`, `--hp-mode`, `--hp-min/max` |
| 7 | enemy drops | `ItemLotParam_enemy` (+ map, shops, goods, equipment for the pool) | `--random-enemy-drops`, `--enemy-drop-rolls`, `--enemy-drop-chance`, `--enemy-drop-kinds` |
| 8 | shop stock | `ShopLineupParam` | `--random-shop-stock`, `--shop-stock-kinds`, `--shop-stock-target` |
| 9 | weapons | `EquipParamWeapon` (+ Gem, SwordArts, Reinforce, AttackElementCorrect) | `--somber-infusable`, `--random-movesets`, `--random-default-ash`, `--random-stats`, `--random-weapon-onhit-shuffle`, `--random-weapon-holder-shuffle`, `--random-weapon-status-roll`, `--random-loot-effects` |
| 10 | ashes of war | `EquipParamGem` | `--random-gem-skills`, `--random-gem-effects` |
| 11 | armour, talismans | `EquipParamProtector`, `EquipParamAccessory` | `--random-armor`, `--random-armor-fresh`, `--armor-keep-sets`, `--random-talismans`, `--armor-variants`, `--armor-variant-stats` |
| 12 | loot shuffle | `ItemLotParam_enemy` + map, `ShopLineupParam` | `--random-weapon-drops`, `--random-goods-drops`, `--random-armor-drops`, `--random-talisman-drops`, `--random-ashes-drops`, `--armor-drop-sets` |
| 13 | loot levels | `ItemLotParam_enemy`, `ItemLotParam_map`, `ShopLineupParam` | `--random-loot-levels`, `--loot-rarity`, `--loot-boss-bonus`, `--loot-max-level`, `--zone-loot-levels` |
| 14 | weapon names | `item_dlc02.msgbnd.dcx` | `--weapon-names`, `--no-weapon-names`, `--rarity-labels` |
| 15 | spells | `Magic` | `--spells` / `--no-spells`, `--mode`, `--split-anim`; `--spell-stats` runs inside this pass |
| 16 | flask locations | `ItemLotParam_map`, `ItemLotParam_enemy`, `ShopLineupParam` | `--random-flask-locations`, `--flask-where` |
| 17 | starting items | item lot 2000 (`ItemLotParam_map`) | `--start-with-bell`, `--start-with-lantern` |
| 18 | boss scaling | `NpcParam` | `--boss-scale`, `--boss-hp-scale`, `--boss-rune-scale`, `--couple-runes-to-hp`, `--boss-min-runes` |
| — | loot simulation | reads the tables, writes nothing | `--simulate N` |

`--repack` runs none of them: it rewrites the input unchanged, which repairs a file another tool wrote in
a form the game rejects. **Everything is off by default** — every pass has to be asked for — and the only
defaults are the paths and `kraken` + `max` compression.

---

## Reference

### Consumables and spells

`EquipParamGoods` rows are eligible when they are usable from the inventory:

* `goodsType` 0 (consumable) or 1 (key item), and 3 (remembrance) only with `--include-remembrances`;
* `refCategory` 1 (bullet) or 2 (SpEffect) and a real `refId_default`;
* `opmeMenuType` 0 or 1 (using it does not open a menu — this removes fingers, effigies, whistles);
* `disable_offline` clear (multiplayer-only items are skipped);
* `isSummonHorse` clear (the Spectral Steed Whistle keeps its lit / unlit pair);
* an icon and a sort id (removes unused and placeholder rows);
* `suppleType` 0 (flasks) only with `--include-flasks`.

Excluded by id: 2070 (Lantern — its two states are two SpEffects, not one effect).

**What moves.** The "effect" of an item is a bundle of 56 fields: the reference (`refCategory`,
`refId_default`, `refId_1`, `spEffectCategory`, `refVirtualWepId`), the behaviour and effects
(`behaviorId`, `sfxVariationId`), the item's own animation and sounds, and every consumption /
restriction / multiplayer flag. The bundle moves as a whole, so a pot that receives "spit out a crystal
tear" also receives the animations and restrictions that belong to that effect.

`--split-anim` splits the animation out of the bundle (`goodsUseAnim`, `castSfxId`, `fireSfxId`,
`sfxVariationId`, `isEnableFastUseItem` come from a second donor):

* `none` — no split, the animation travels with the effect.
* `same` — the donor's `refCategory` equals the effect donor's. Thrown items release a bullet, applied /
  eaten items apply a SpEffect; the two have different TAE events, so the animation has to come from the
  same class. If a category has fewer donors than receivers, the donors are reused — a graceful
  degradation, not an error.
* `any` — any pool item can donate the animation. A pot may then be eaten, a fist thrown, a grease
  swallowed. **Untested in game**: the item may play no animation, or refuse to be used.

**Assignment: `shuffle` vs `random`.**

* `shuffle` builds a permutation of the pool with no fixed point: every effect is used exactly once and
  no item keeps its own. The *multiset* of effects is preserved, so the game remains winnable and no
  effect is duplicated.
* `random` lets every item draw a donor independently, so effects repeat and some items keep what they
  had.

Spells share the pool: sorceries and incantations are one list (`Magic` rows with `charaInit` 1 or 4,
effects excluded by `quality = 255` / `isForceMagic = 2`), so a glintstone spell can end up as an
incantation and vice versa. They are a section of their own: `--spells` moves what a spell *does*
(a shuffle: one derangement of the pool, so every effect is used exactly once and no spell keeps its
own), and `--spell-stats` re-rolls what it *costs* (FP, stamina, requirements). The two are independent:
a spell whose effect was shuffled can keep its vanilla cost, and `--spell-stats` works on its own,
without the shuffle. `--stat-groups spells` is still accepted for old command lines.

**Stack sizes (`--goods-quantity`).** `EquipParamGoods.maxNum` is how many of an item a pickup or a
purchase gives, `maxRepositoryNum` how many you can carry. Both move together from one stackable item to
another, so the pair stays consistent and no item asks for more than it can hold. Only rows that already
stack take part.

**Buff durations.** `SpEffectParam.effectEndurance` (seconds) of every effect that is a timed buff:
greases, meats, blessings, buff spells. An effect below 5 seconds is treated as a mechanic (holy water
pots, the frenzy seal, cures) and never touched, whatever its id.

### Prices

* **Buy prices** — `ShopLineupParam.value` of every goods slot priced in runes (`equipType` 3,
  `costType` 0), whatever the slot sells. Because the *slot* is priced, not the item, shops another
  randomizer filled are included.
* **Sell prices** — `EquipParamGoods.sellValue` of every named row that can be sold (`sellValue > 0`;
  -1 is unsellable and stays). Buy and sell prices are drawn independently, so an item may sell for more
  than a shop asks. `--no-sell-prices` keeps sell prices vanilla.
* **`--sell-equipment`** — one pool each for weapons (`EquipParamWeapon`, base rows only, every affinity
  row of a weapon gets the same new price), armour (`EquipParamProtector`) and Ashes of War
  (`EquipParamGem`). Rows with `sellValue <= 0` stay.

`shuffle` permutes the prices that exist; `range` draws log-uniform values between the limits, rounded to
two significant digits so they still look like shop prices.

### Weapons

**Somber weapons become infusable (`--somber-infusable`).** A somber or unique weapon has one row; a
normal weapon has 13 (no affinity + 12 affinities). The pass adds the missing 12 rows with fresh ids
(`base + 100 … base + 1200`, or `+10000 …` when that range is taken), copies the base row's model, icon,
behaviour, materials, price and skill mount, and sets the affinity fields (`gemMountType` 0,
`materialSetId` -1, `disableMultiUse` 0). The new ids are named in the game's text (`--weapon-names`) and
appear at smithing tables (gem effect 600 = "affinity unchanged"). Masterwork armour goes through
`ReinforceParamProtector`. Rows that already have 13 variants are left alone (DLC somber weapons such as
the Milady's Sword), so running the tool twice on the same file is safe.

**Movesets (`--random-movesets`).** Every randomized melee row takes another row's `wepType`,
`atkParamId` and `behaviorVariationId` — the moveset and the attack behaviour. Shields only swap with
shields and never take a weapon moveset, because a left-hand shield must keep `isShield` / the guard
behaviour or it attacks instead of blocking. Bows swap among bows / crossbows / ballistas, with the ammo
fields (`atkParamId` + 10000 / 20000) and the arrow rows left alone.

* `affinity` — every affinity row draws its own moveset; Standard can keep the weapon's own
  (`--keep-standard-moveset`).
* `bound` — movesets are grouped by attack category into per-affinity clusters (sword / thrust / axe /
  hammer / spear / fist); each cluster owns `--moveset-variety` categories and rows of that affinity draw
  from them. Every Ash of War lists 12 affinities it can animate, so a row only gets a moveset the Ash can
  animate.
* `weapon` — one moveset per weapon, chosen from the pool that suits its attack category.

`wepType follows` also works in the other modes: the row takes the donor's `wepType`, which is what the
smithing table reads. It is untested against the game's save checks.

**Default skill (`--random-default-ash`).** Every weapon row gets a random default skill
(`gemMountType` 3, gem effect 500) chosen from the Ashes of War that animate with the row's moveset — 115
ashes across 22 weapon types. It also rerolls the **affinity** of the weapons handed out by item lots, map
lots, shops and starting classes, which is what makes two copies of the same weapon play differently.

**Stats (`--random-stats`).** Every weapon and affinity row (bows and catalysts included) is randomized
per group:

* **attack** — physical plus the four elemental attacks, each a roll around the original share of the row
  (Element Correct rows are added when a row starts using an element, ids from 90000000);
* **guard** — the guard damage the weapon takes when it blocks;
* **requirements** — STR/Dex/Int/Fai/Arc, including the negative requirements DLC weapons use;
* **scaling** — the five saturations, with weapon types restricted to the stats they can use (an int
  weapon never gets STR/DEX scaling);
* **effects** — critical, stance, stamina and guard damage, status build-up;
* **stamina** — the stamina multiplier, normalized so the first light attack costs the weapon's base cost
  times the multiplier whatever moveset the row carries;
* **spells** — FP and stamina cost and the requirements of sorceries and incantations.

Only the groups you list (`--stat-groups`, empty = all) are rolled. `--req-mode` bounds how far
requirements may drift from vanilla: `tight` (default), `normal`, `wild`. `--stamina-rate lo,hi` sets the
multiplier range.

**Ashes of War (`EquipParamGem`).** Two fields matter in play: `swordArtsParamId` — the **skill** itself
(Lion's Claw, Sky Shot, …) — and `spEffectId0..2` — the **on-hit effects** (bleed, frostbite, a buff).
Both are permuted *inside groups of gems that accept the same weapon types*: the group key is the
`configurableWepAttr` bitfield (24 bits), so a skill never lands on a weapon that could not use it. The
effect triple moves as a unit (slot 0 is the primary effect) and the skill moves on its own, so the two
switches are independent.

### Armour and talismans

* **`--random-armor` (Shuffle armor stats)** permutes 18 columns of `EquipParamProtector` *inside each
  slot* (head / body / arms / legs never mix): the eight damage-negation rates the equipment screen shows,
  the seven status resistances, `saDurability`, `toughnessCorrectRate` and `weight`. Only values the game
  already uses are dealt out, so nothing becomes absurd. Elden Ring armour has no flat defence
  (`defensePhysics` is zero in 1.17.1), so those fields are not touched.
* **`--random-armor-fresh` (Randomize armor stats)** rolls each piece's numbers again instead of swapping
  them: every column is drawn uniformly between the lowest and highest value that column has inside the
  piece's own slot.
* **`--armor-keep-sets` (Keep armor sets together)** makes that roll coherent: the four pieces of a set
  (found from the name without its trailing piece word — Knight Helm, Knight Armor, Knight Gauntlets,
  Knight Greaves) are scaled by one factor per column instead of being rolled separately.
* **`--random-armor-drops` (Move armor to random enemies)** changes only *where* armour drops. One-time
  flag drops are never moved. **`--armor-drop-sets`** moves the pieces of a set as a unit.
* **`--random-talismans` (Shuffle talismans)** permutes whole `EquipParamAccessory` rows: every talisman
  keeps its name and icon and receives another one's effect and numbers. There is no paramdef for that
  table here, so whole rows move rather than single fields — which is why the icon can belong to a
  different talisman than the name.
* **`--random-talisman-drops`** is the talisman version of the drop shuffle.

### Loot upgrade levels (`--random-loot-levels`)

A weapon id is `base + affinity * 100 + upgrade`. In vanilla every weapon in a drop table, chest or shop
is +0. This pass rewrites only the upgrade digits, in enemy drop tables (the lots an
`NpcParam.itemLotId_enemy` points at, plus their consecutive rows), map lots (the rows in
`names/item_locations.txt`), and weapon shops.

The level is drawn between 0 and the ceiling read from the **pristine** weapon table: 25 for a weapon with
affinity rows, 10 for a somber weapon (one row and `materialSetId != -1`), 0 for a unique weapon that
cannot be reinforced. Because the ceiling is read before the weapon pass adds its rows,
`--random-loot-levels` must be combined with a pristine input to be exact.

**Rarity (`--loot-rarity`).** Drawing every level with the same probability makes +25 a one-in-26 event.
A tier is picked first, then the level is drawn uniformly inside that tier, as a fraction of the weapon's
own ceiling:

| Curve | +0..+3 | +4..+9 | +10..+15 | +16..+20 | +21..+25 |
|---|---|---|---|---|---|
| `even` | 100% spread evenly | | | | |
| `common` (default) | 55% | 28% | 12% | 4% | 1% |
| `legendary` | 70% (+0..+2) | 20% (+3..+8) | 7% (+9..+14) | 2.5% (+15..+20) | 0.5% (+21..+25) |

A drop at 80% or more of its weapon's ceiling is marked with a star in `loot.txt`, a drop at 90% or more is
announced as `LEGENDARY` at the top of the report, and the best twelve of the seed are listed at the end.
Because the tiers are fractions, the same curve works for a +25 weapon and a +10 somber one.

**Bosses (`--loot-boss-bonus`).** Bosses roll from a better curve. An enemy counts as a boss when its
`NpcParam.isSoulGetByBoss` flag is set; `--boss-min-runes N` additionally treats every enemy worth N runes
or more in the unmodified game as one. In the window this field needs Scale boss HP and runes ticked;
with that switch off the saved threshold is ignored by loot levels too.

| Setting | Ordinary enemies | Bosses |
|---|---|---|
| `same` | chosen curve | chosen curve |
| `better` (default) | chosen curve | the next curve up (even → common → legendary) |
| `best` | chosen curve | always legendary |

Map lots and shops always use the chosen curve. `--zone-loot-levels` scales the ceiling by area, so an
early chest is not a +25 weapon: Limgrave / Weeping Peninsula stay low, Liurnia / Caelid / Altus mid,
Mountaintops / Haligtree / Farum Azula high, the Land of Shadow at the full ceiling. `--loot-max-level N`
caps every drop at +N (0 = no cap).

### Loot and upgrade levels

* **`--random-enemy-drops`** — give every enemy extra random loot. By default this is an **addition**:
  vanilla rows are never written, so every original item, weight and one-time flag survives exactly as
  it was, and the extra dice go into new rows after the lot. Each die lands at `--enemy-drop-chance`
  percent (default 25), so a kill gives its usual loot plus 0–N extras (0.75 on average at the defaults).
  A lot that runs into the next one has no free id; the tool leaves it alone and says so in drops.txt
  instead of deleting a vanilla drop. `--enemy-drop-mode replace` restores the old behaviour of
  rewriting every unprotected drop table to exactly N dice — use it to reproduce an older seed. In
  either mode `--enemy-drop-rolls 0` (or an empty field in the window) means one guaranteed item per
  die. The categories are weighted (goods 40, weapons 25, armour 20, talismans 10, Ashes of War 5) and
  the same item never appears twice in one lot. The pool is every item the input hands out somewhere:
  pickups, rewards, gifts, shops and its own drop tables, with key items, Great Runes, letters and the
  flasks excluded. One-time flag awards and rows with key items are left alone. `--enemy-drop-kinds`
  restricts the categories.
* **`--enemy-drop-mode add|replace`** — `add` (the default) appends dice without touching the vanilla
  table; `replace` fills, empties and truncates lots until each has exactly `--enemy-drop-rolls` rows.
  Because `add` appends, running it twice on an already-randomized input adds another set of dice.
* **`--enemy-drop-rolls N` / `--enemy-drop-chance P`** — N dice per enemy, each landing at P%. Added
  rows take ids above every existing one; the game caps a lot at 64 rows, and the tool refuses to add
  a row that would cross that cap. The two settings are independent of `--random-loot-levels`, which
  then sets the upgrade level of any weapon that drops.
* **`--unique-drops` / `--unique-rate`** — `--unique-drops` is the switch: off (the default), no random
  drop is ever a unique weapon. On, every item that actually drops rolls the rate: a whole percent from
  1 to 20 (default 3). The rate is per dropped item, not per roll, so at the default 3 × 25% settings
  it yields about 2.25 uniques per 100 kills. Upgrade material drops roll first, so with both on
  the effective unique rate is slightly lower.
* **`--random-enemy-hp`** — `NpcParam.hp` of every enemy with hit points: `shuffle`, `range`, `bands`
  (weak / normal / strong tiers), or `balanced` (every enemy stays within 0.75–1.5× vanilla).
* **`--random-runes`** — `NpcParam.getSoul`: `shuffle`, `range`, or `bands`.
* **`--boss-scale`** — turns boss HP and rune scaling on in the window. The two range fields and the boss
  rune threshold are greyed out until it is ticked; it is off by default, so a fresh install never changes
  boss values. On the command line an explicit `--boss-hp-scale` / `--boss-rune-scale` /
  `--boss-min-runes` flag enables it automatically, so older command lines keep working.
* **`--boss-hp-scale lo,hi` / `--boss-rune-scale lo,hi`** — multiply boss HP / rune bounties by a factor
  drawn from the range (1.0,1.0 = off), so bosses stay worth the fight after a shuffle.
* **`--couple-runes-to-hp`** — recompute rune bounties from the (randomized) HP, keeping each enemy's
  original rune-per-HP ratio. Runs after the rune pass, so it overrides it.

### Flasks and starting items

* **`--random-flask-locations`** — the Flask of Crimson Tears (lot 2000) and the Flask of Cerulean Tears
  (lot 2001) move to a random real location: a boss / field boss / evergaol reward, an NPC gift or
  corpse, a legacy dungeon or overworld pickup, or a merchant slot. What was there goes into the flask's
  own lot, which is what the first Site of Grace hands out. Chance drops, map fragments, one-time-flag
  rows and DLC map areas are never used. `--flask-where` restricts them to `overworld` or `early`.
* **`--start-with-bell` / `--start-with-lantern`** — add the Spirit Calling Bell / the Lantern to lot
  2000, which the game hands out at the start.

### Weapon names

`--somber-infusable` adds 12 rows per somber weapon. Without names the game shows "?" for them, so the
pass writes a name and a description into `msg/<language>/item_dlc02.msgbnd.dcx` for every row that has
none: the name is the base weapon's name with the language's own affinity affix (learned from the archive
itself, "Heavy " in English), and the description is the base row's. Ids already in the archive are never
overwritten. With Mod Engine 2 the `msg` folder goes next to `regulation.bin`; the file is written next to
the output, never over its source. If the text archive is missing the rows are named "?" and the tool says
so — a missing vendor degrades, it never crashes.

---

## Backups, revert and rollback

When **Backup and replace** is on (the default), a run that would overwrite your files first copies them
aside:

```
<program>\backups\20261119-204453\
  00_regulation.bin
  01_item_dlc02.msgbnd.dcx
  02_menu_dlc02.msgbnd.dcx
  ...                    <- every file in every msg/<language> folder
  manifest.json          <- where each file goes, its size and SHA-256
```

The originals keep their bytes and timestamps. A backup is assembled in a staging folder and renamed into
place only once its manifest is complete, so an interrupted run cannot leave a half-built restore point.

- **Backup** copies the input regulation and the *whole* msg tree on demand, using the same archive
  discovery a real run uses.
- **Revert** restores the most recent backup.
- **Rollback** lets you pick any saved backup, checks its checksums first, then restores every file in it.

The 20 newest backups are kept, older ones are pruned automatically. A restore with a missing, partial or
tampered manifest fails softly and says so rather than guessing.

Turn the option off (**--no-backup-replace**) to write only to the output folder and leave your input
files untouched. The tool never writes into the input's own folder unless you asked it to replace it.

## Building a release zip

`pwsh -NoProfile -File pack_release.ps1` builds the native DLL, builds the one-file exe, then writes
`<repo>\dist-<version>.zip`. The zip is an additive whitelist: the exe, the shipped `msg` archives,
`loot_variants.dll`, its sample ini and the docs. `settings.json`, `randomized/`, `backups/` and test
results are never included. Use `python tools\pack_release.py --check` to see the exact file list
without building anything.

---

## Compression and the size limit

* **kraken / leviathan** — the game's own Oodle format, written through `oo2core_6_win64.dll` (RAD Game
  Tools', shipped with the game, never with this tool). `leviathan` writes an Oodle Leviathan stream under
  the same KRAK tag; `OodleLZ_Decompress` detects the codec from the stream.
* **zstd** — no DLL needed, but the game only accepts a 64 KB window (`--zstd-window 16`; other values are
  kept for experiments and can crash it), which makes the file about 35% larger.
* **effort** — `max` (Oodle level 9) is the default and the only safe one for a file that starts big.
  `fast` (level 3) costs seconds and gives a noticeably larger file.
* **auto** — kraken when the DLL is found, zstd otherwise. If the DLL is missing and stdin is a terminal,
  the tool asks for the path instead of silently falling back.

The game refuses a `regulation.bin` above **2,359,296 bytes** (`0x240000`) and reports corrupted save
data. The tool refuses to write one and tells you how far over it is.

Measured on this machine (2026-11-19, kraken, `--oodle-dll` set, limit 2,359,296 B):

| Input | Passes | Effort | Output | Time |
|---|---|---|---|---|
| vanilla (2,045,728 B) | none (`--repack`) | max | **1,365,104 B** | 159.1 s |
| vanilla | none (`--repack`) | fast | 1,631,424 B | 0.7 s |
| vanilla | all, seed 999 | max | **1,629,936 B** | 159.3 s |
| vanilla | all, seed 999 | fast | 1,968,528 B | 6.8 s |
| ERR (3,031,632 B) | none (`--repack`) | max | **2,011,824 B** | 220.8 s |
| ERR | none (`--repack`) | fast | 2,408,048 B — **refused**, 48,752 B over | 0.8 s |
| ERR | all, seed 999 | max | **2,327,328 B** | 227.7 s |

Two things follow. A maximum-effort run costs **two to four minutes**, and the progress bar, current pass
and elapsed clock show that it is working. And on a file that starts big, `fast` can produce something the
game will not load — which is why the window ships with **kraken + maximum effort**.

### Elden Ring Reforged (ERR)

[ERR](https://www.nexusmods.com/eldenring/mods/11542) is a total conversion mod: new enemies, weapons,
items and bosses. It ships as a Mod Engine 2 mod folder, and like every mod of that kind it carries its own
`regulation.bin` — **3,031,632 B**, which is 963 KB bigger than vanilla and already **672 KB over the
game's 2,359,296-byte limit** before this tool touches it. That is why the size of the file matters so
much here.

Stacking it on ERR:

1. Point **Input** at `C:\Games\ERR\mod\regulation.bin` (keep a copy of that folder first, or leave
   *Backup and replace* on).
2. Leave **Output** in its own new folder.
3. Either replace `mod\regulation.bin` with the new file, or add the new folder as a second mod in Mod
   Engine 2 with a **higher priority** than ERR's entry — the last one loaded wins per row.
4. If you ticked *Make somber weapons infusable*, copy the generated `msg\engus` folder next to the
   `regulation.bin` you load, or the added affinity rows show a placeholder name.

---

## Command line

Every option is documented by `randomize.bat --help` / `randomize.sh --help`. The flags, the window's
labels, its defaults and its dependencies all come from one table (`tools/options.py`), so the window
cannot offer a switch the CLI does not have. The shape:

```
randomize.py --input <regulation.bin> --output <regulation.bin>
             [--seed N] [--compression {auto,kraken,zstd,leviathan}]
             [--compression-level {fast,max}] [--oodle-dll PATH]
             [--repack] [--dry-run] [--no-reports] [--brief-reports]
             [--backup-replace | --no-backup-replace]
             [--max-size BYTES] [--simulate N] [--zstd-window 16..22]
             <pass switches>
```

Useful combinations:

```
randomize.bat --repack --input <broken.bin> --output <fixed.bin>     # repair a file the game rejects
randomize.bat --seed 12345 --weapons --dry-run                       # try a seed, write nothing
randomize.bat --goods --spells --random-prices --sell-prices         # the classic set
randomize.bat --simulate 200 --random-loot-levels --seed 999         # what would 200 kills drop?
```

`--dry-run` runs every pass and prints the reports but writes no file; `--simulate N` builds the tables
and prints N random kills.

---

## Building the executable

```bat
build_exe.bat
```

Needs PyInstaller (installed automatically into the same venv). The result is
`dist\EldenRingSuperRandomizer.exe` (Linux/macOS: `dist/EldenRingSuperRandomizer`) plus `dist\msg\` next
to it — ship both, and the user adds the game's `oo2core_6_win64.dll`.

The build embeds PE version metadata from `tools/version_info.txt` (company, product name, file/product
version). Keep its version tuple in step with `tools/version.py`: `tools/test_logic.py` fails if the two
drift.

---

## Antivirus notes

Antivirus engines and Microsoft SmartScreen flag unsigned PyInstaller executables more than almost any
other kind of file, because the packer's runtime behaviour (a one-file binary unpacking itself into a
temporary folder and running from there) looks like a dropper. The result is a false positive, not a real
detection — but it still stops users from running the tool. What lowers the risk, cheapest first:

1. **Code signing (the real fix).** Sign `EldenRingSuperRandomizer.exe` with an Authenticode certificate
   (`signtool sign /fd sha256 /a EldenRingSuperRandomizer.exe`). A valid signature, especially with a
   reputation-building EV certificate, clears SmartScreen and most AV heuristics.
2. **The build already embeds PE version metadata.** A generic binary with no version resource looks
   machine-generated and is flagged hardest; a file that declares who built it and what it is gives
   reputation systems something to key on.
3. **`--noupx` is already set.** UPX-packed executables are a classic AV trigger; leaving it off is
   correct. Do not add it back.
4. **Consider `--onedir` for distribution.** A one-*folder* build does not unpack itself into `%TEMP%` at
   run time, so it avoids the dropper heuristic entirely and is markedly friendlier to AV than the
   current `--onefile`. The trade-off is that you ship a folder instead of a single file.
5. **If a specific engine still flags it**, submit the file as a false positive to that vendor (Microsoft:
   the Security Intelligence / Defender submission portal). Do not disable AV or add exclusions to work
   around a detection — sign the binary instead.

The tool is fully offline: it makes no network requests, downloads nothing, and runs nothing but the
game's own `oo2core_6_win64.dll` that the user already has.

---

## Compatibility and limits

* Param layout of game **1.17.1** (format2D 0x85). Another version fails loudly with
  `row size … != paramdef row size …` instead of writing garbage.
* `oo2core_6_win64.dll` (kraken) is RAD Game Tools' and is never shipped.
* The output must stay under `0x240000` bytes (2,359,296); the tool reports the remaining bytes and
  refuses to write more.
* Adding param rows (`--somber-infusable`) keeps ids and names consistent; the rows it adds are named in
  the game's own text archives (`--weapon-names`, on by default with that option).
* `--split-anim any`, `wepType follows` and the per-affinity movesets are **untested against the game's
  own save checks** — they are the parts most likely to need a save-file test before a long playthrough.
* Only as lawful as your use of the game: randomizing single-player content you own is fine; do not
  redistribute the game's files or DLL.

## Changelog

**1.1.0** — 2026-12-03 — **a lighter, simpler window and more presets.** The window is now a clean
two-pane layout: a section list with live counts on the left, one section at a time on the right, and a
lighter, more vibrant palette. The dismissible start banner and the per-section bulk buttons are gone —
presets are the way to switch things on — and the bottom bar shows how many switches are on. Eight
focused presets join the set (Weapons only, Armour only, Spells only, Consumables only, Enemy HP only,
Runes and HP, Flasks and starting items, Shop stock), for 25 in total.

**1.0.17** — 2026-11-30 — **two Portuguese variants.** The single Portuguese pack is split into
`pt_br` (Brazil) and `pt_pt` (Portugal), generated from one source with European usages (ficheiro,
guardar, procurar, ecrã, eliminar, registo). A missing or broken language pack now falls back to
English cleanly, and a genuine pack bug surfaces instead of being swallowed.

**1.0.16** — 2026-11-30 — **fully translated and hardened.** All window and dialog strings, the Loot
simulator included, are translated in the 14 packs, and `check_packs.py --en` reports the English source
and verifies it is healthy before translating. The longest option tips and the window tooltips were
tightened without dropping facts. Robustness: `load_names` skips a malformed id line, `discover` skips an
unreadable root, `verify_aobs` raises a clear error on an all-wildcard pattern, `backup` pid-suffixes its
staging dir, `findpython.bat` falls back to `python3.X`, and the shops-periodic manifest caps the shop
block index and fails closed.

**1.0.15** — 2026-11-29 — **polish, additive drops and honest tooltips.** The window's bottom row is a
fixed four-column grid, so a long status message can no longer push the run buttons off the edge; long
messages are shortened with an ellipsis and keep their full text on hover. *Extra stat variants per
armour piece* and *Which armour stats vary* moved to **Armour and talismans**, are enabled by *Different stats on
every pickup*, and say so when the count is blank. `--somber-infusable` now completes partially patched
blocks (the Sword of Milos pattern) without replacing existing ids, and clears `disableGemAttr` as well
as setting `gemMountType`. `--req-mode` uses tier-relative bands over 1–4 attributes instead of lifting
every row to a 12/20/40 floor: on a synthetic dagger fixture the wild median fell from 60 to 30 while a
colossal stayed at 59. Boss HP and rune scaling now have an off-by-default `--boss-scale` switch; its
child values are neutralised in the engine when it is off, while old command lines keep working.

`--random-enemy-drops` is now additive by default: `--enemy-drop-mode add` appends dice after a lot and
never writes a vanilla row, while `replace` keeps the old behaviour and is pinned explicitly on the
built-in presets and migrated saved ones. On the installed ERR regulation, 0 of 7,258 vanilla rows
changed, 3,318 dice were appended at the default 3 rolls, and the compressed output was 2,314,032 bytes
with 45,264 bytes to spare under the game's limit. Lots with no free id are reported, never evicted;
guaranteed, one-time and key-item drops stay untouched.

The English hover text was audited against the code: 22 tooltips were rewritten, the missing
`goods_name_gaps` tip was added, and the pack gate now requires a real English tip with two paragraphs
for every option — 108 of 108 are covered. The new option labels were added to all 14 language packs;
a full prose translation refresh is still pending. `DEVELOPMENT.md` documents how the three optional
DLLs coexist, and both Nexus descriptions were regenerated. The local gate passes with 20,436 logic and
325 synthetic checks; in-game behaviour of the DLL hooks and the longer drop lots remains unverified.

**1.0.14** — 2026-11-27 — **nits.** `shops_periodic.txt` is written as content after compression and
bound to the written regulation's bytes (so `--no-reports` no longer drops it and the bind cannot
point at the input instead of the output). The DLL's ini parser strips inline comments, so
`enabled = 0 ; disabled` really disables it; the host test now checks the FNV bind and the ini rules;
dead constants in `install_runtime.py` and `pack_release.py` removed.

**1.0.13** — 2026-11-24 — **periodic shops DLL (staged).** `--random-shop-stock` writes
`shops_periodic.txt` (bind + pools + shop slots). The optional `mods/shops-periodic/` DLL parses it,
runs a 15-minute tick from `shops_periodic.ini`, and installs via `--install-runtime --kind
shops_periodic` or the GUI's **Install shops DLL** button; 4 new UI keys are translated in all 14
packs. The in-memory `ShopLineupParam` write is deliberately gated behind an AOB probe and stays
inert until a play session verifies it — see DEVELOPMENT.md. No in-game behaviour is claimed.

**1.0.12** — 2026-11-24 — **bigger shops.** New `--shop-stock-target N` (default 40) sets how many slots
a filled-up small general shop gets; five of the vanilla small shops (3/1/8/3/8 slots) rise to the
target when the pools allow it. `--shop-stock-target 0` or negative turns the fill off. The tip ships
in all 14 languages; the argv fuzz round-trips the value.

**1.0.11** — 2026-11-24 — **docs consolidation.** One README: the stale copy in `dist/` and the
two native-mod specs under `mods/` are removed, and their unique technical content (the loot roll,
the `E8` call-site hook, the post-update AOB check, and the optional FP-regen mod) is merged into
[DEVELOPMENT.md](DEVELOPMENT.md). The release zip still ships one current README, generated from
this file; no behaviour changed.

**1.0.10** — 2026-11-24 — **polish.** Reset reads pair defaults from the option table, so the
stamina multiplier goes back to 0.8–1.2; its tip now states that in all 14 languages.
`gui.py --self-test-headless` skips the modal message box and writes the result file with a
proper exit code for scripted runs. `goods_gaps.txt` again contains the name warnings rather than the
Ash-of-War report.

**1.0.9** — 2026-11-24 — **backup and rollback hardening:** whole-`msg` backups, a list-based
Rollback picker, post-restore checksum verification, and Mod Engine discovery from the game path.
Adds `--ash-chance`, `tools\verify_aobs.py` for post-update AOB checks, and complete translations
for the new safety dialogs.

**1.0.8** — 2026-11-24 — **per-pickup loot with an optional runtime DLL.** `--loot-variants` writes a
manifest the DLL uses to roll a fresh affinity, level and Ash per weapon pickup, and a fresh +0..+10
level (plus `--armor-variants` stat clones) per armour pickup. Adds `--rarity-labels`, a Borderlands
armory preset, a full-msg backup with checksums and a Rollback button, an Install DLL button, and
`pack_release.ps1` for a player-ready zip.

**1.0.7** — 2026-11-22 — **enemy drops are a chance roll again**: each kill rolls *Rolls per enemy*
independent dice and every die lands at *Chance per roll* (default 3 at 25%), so a kill can give
nothing, one item or several, and `0` is the only way to ask for a guaranteed item. The drop passes,
`--random-loot-levels` and the four "move to another enemy" passes now share one **Loot and upgrade
levels** section, the remaining section is **Enemies: health and runes**, and *Move armor sets as a set*
sits under its parent. **Every tooltip was rewritten** as at most three plain paragraphs of facts plus
an example, with no references to earlier builds of the tool; the 14 language packs carry the new drop
and size-limit tips. `--enemy-drop-chance` defaults to 25 and the drop presets were rebalanced for the
new model.

**1.0.6** — 2026-11-22 — the weapon-effect section is now **Chaotic weapon effects**: bundle
permutations move the complete on-hit or held bundle with its text ids, status rolls draw only ids that
exist in the loaded regulation and write the matching passive text (the old zero-value "(0)" rows are
gone), and a loot-only switch limits the status roll to loot weapons. **Attribute scaling and
requirements are learned from the row's delta over Standard** and the requirement is derived from the
actual scaling share, so they can no longer disagree. Shops use curated pools (real goods, base weapon
rows, no debug/NPC/"Type N" rows, no Depleted Ash), never repeat an item in one run, and fill small
general shops to 40 rows; enemy drops use weighted categories (the model was changed to independent
rolls in 1.0.7), dedupe each lot and sanitize rare draws; the backup copies the text archives it replaces
(and auto-detects them under `<input>/msg/*/item_dlc02.msgbnd.dcx`); missing affinity names fall back to
Paramdex names and canonical English affixes instead of `?WeaponItem? +5`; and every option label and
tip was revised in all 14 language packs.

**1.0.5** — 2026-11-22 — the weapon effects moved into a section of their own with unambiguous names
(Shuffle on-hit effects, Shuffle holder effects, Roll statuses on hit) and gained a fourth, Random
effects on loot weapons; on-hit statuses can be **rolled true-randomly** inside their own family
instead of permuted; dropped items can now roll a **rare unique weapon** at a whole-percent rate
(`--unique-drops`, `--unique-rate` 1–20) and three **loot-texture presets** bundle the drop rates;
`--spell-stats` stands on its own without the spell shuffle; a missing or mistyped `--input`, an
unreadable file and a `regulation.bin` of another game version now fail with one line (`# error: …`,
exit 1) instead of a raw Python traceback, and the window shows that line in its log; `--oodle-dll`
says when the path is a directory rather than "does not exist"; empty pools (no timed buffs, no flask
lot) report "nothing changed" instead of raising; the Nexus callout renders as a quote block instead
of leaking the Markdown `>` markers, and the strict render keeps its quote tag for code blocks only;
`--version` prints the build; and the exe is rebuilt (PE metadata 1.0.5).

**1.0.4** — 2026-11-20 — loot upgrade caps no longer overshoot when `--loot-max-level` meets
`--zone-loot-levels`; one-time and key-item drops are protected in the loot shuffle; backups are
written atomically (a crash can no longer leave a half-written file over your original); the window
wears a dark, gold-trimmed Elden Ring palette; and a synthetic pass test suite plus a stricter ruff
gate (F, E9, I, UP, E402, W, B, C4, SIM) guard all of it.

**1.0.3** — 2026-11-19 — the thirteen boss tips, the KRAK decode fix, and three new test groups.

**1.0.2** — 2026-11-19 — rebuild with the corrected boss tooltip.

## Development

Source layout, the option table, the gate and the checks that keep it honest: see
[DEVELOPMENT.md](DEVELOPMENT.md). It also carries the native-mod internals — the loot roll and hook,
the post-update AOB check, and the optional FP-regen mod — so this stays a single README.

Every option tooltip is written to the pattern in [TOOLTIPS.md](TOOLTIPS.md): what it does, what you
see in game, and the risk — plain text, no implementation detail.

The short version:

```bat
python tools\gate.py        rem byte-compile + packs + phases + nexus description + logic tests
python tools\test_logic.py --fuzz <regulation.bin>   rem the same tests against a real file
```

`gate.py` runs, in order: byte-compile every `tools/*.py`, `check_packs.py --min-tip 120
--strict-structure`, `test_phases.py`, `test_packs.py`, `md2nexus.py --check`, and `test_logic.py`. Exit
code 0 means all green.

**Nexus Mods takes BBCode, not Markdown** — it has no Markdown support and none is planned — so the mod
page is generated from this file:

```bat
python tools\md2nexus.py    rem rewrite NEXUS_DESCRIPTION.txt
```

Never edit `NEXUS_DESCRIPTION.txt` by hand. It is generated from this README: fenced blocks are wrapped
in the `code` tag (what Nexus's own converters emit). The gate re-renders it and fails if it drifts, so
the description on the mod page cannot silently go stale. For a zero-risk first paste you can render a
wiki-safe variant (fenced blocks become quote blocks) with `python tools\md2nexus.py --stdout --strict-tags`;
only the normal render is written and checked.
