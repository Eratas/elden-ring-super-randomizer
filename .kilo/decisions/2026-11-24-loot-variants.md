# 2026-11-24 — Borderlands-style per-pickup weapon loot

- Goal: five copies of the same sword must roll five different stat/level/Ash combinations; placement
  shuffle (`--random-weapon-drops`) and per-run weapon choice (`--random-dropped-weapons`) stay distinct.
- Decision: new `--loot-variants` writes a small text manifest; a Mod Engine 3 native DLL rerolls the
  `base + affinity*100 + level` id and mounts a random Ash at the item-give call. No param rows cloned.
- Evidence: `EquipParamWeapon` has 3,636 rows, all at `id % 100 == 0`, so affinity/level ids resolve by
  arithmetic. Regulation limit 2,359,296 bytes; randomized output 2,282,864 (~76 KB headroom) vs 664
  bytes per weapon row — cloning variants would exhaust it. AOBs verified once in
  `C:\Games\ELDEN RING\Game\eldenring.exe` (1.16.1): two AOB hits resolve to the same give function,
  four `E8 rel32` callsites in total. `EquipParamGem.configurableWepAttr00..12` is the per-affinity
  Ash gate (Blood Tax = `1111000000111`: physical + Poison/Blood/Occult) — used with `canMountWep` bits
  so every mounted Ash fits the row's type and affinity.
- Pitfall closed: upgrade ceilings must be snapshotted *before* `--somber-infusable` adds 12 rows,
  otherwise a +10 somber weapon looks like a +25 standard one (pinned by a synthetic test).
- Verification: `tools/gate.py` PASS (13 packs, 18,076 logic checks, 148 synthetic checks, lint);
  MinGW build + host tests PASS; real e2e manifest (487 weapons, 59,130 bytes) parsed and rolled by the
  C++ test harness (19,480 rolls) PASS. In-game detour UNVERIFIED (no headless item grant).
- Installed locally: `C:\Games\ERR\dll\offline\loot_variants.dll` + ini. Inert until the user regenerates
  `C:\Games\ERR\mod\regulation.bin` with `--loot-variants` so the manifest lands next to it.
