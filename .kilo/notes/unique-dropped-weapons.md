# Dropped-weapon semantics: stats-unique, appearances repeat — accepted 2026-11-23

The user wanted: when you loot, weapons are unique per instance — the same weapon
(appearance/id) can appear again, but its stats must differ. The other mod
`Game mods/elden-ring-item-randomizer-new-2-main` (elden_ring_item_randomiser_new, C++) shows
this model: per-pickup randomization via a runtime item-give hook. The tool
`--random-dropped-weapons` ("Randomize dropped weapons") implements the static-model
equivalent: distinct weapon rows per rerolled slot.

## Implemented design

- `EnemyDrops.world_weapons()` (new, `enemy_drops.py`): `[r.id for r in self.W.rows]` — all
  `EquipParamWeapon` rows, the weapon rows the world can drop. Rows of one appearance are
  different instances (different stats).
- `randomize_dropped_weapons()`: `world = self.world_weapons()`; `used = {L.get(r,
  "lotItemId0{i}") for r, i in slots}` (the old ids of all weapon slots); per slot:
  `fresh = [w for w in world if w not in used]`,
  `new = rng.choice(fresh) if fresh else rng.choice(world)`, `used.add(new)`.
  So the same weapon row is not handed to two slots when the world has distinct rows; the
  same appearance shows up in two loot spots with different stats when the world has variants
  of it; when the world runs out of distinct rows, repeats are forced ("appearances repeat").
  The synthetic fixture (`build()` in `test_passes_synthetic.py`) models variants as the 13
  rows per base (`base + a*100`).
- `_reroll_shop_weapons(rng, world)`: same rule per weapon-shop slot; `used` starts with the
  shop rows' old ids.
- Guard: `len(pool) < 2 or not slots or not world`.

## Semantics accepted as-is (2026-11-23)

- "Stats-unique, appearances repeat": distinct rows per rerolled slot; appearance repeats
  happen where the world has multiple rows of an appearance. Real ER table evidence
  (`names/EquipParamWeapon.txt`, read this session): 3530 rows / 3526 names — ~1 row per
  appearance. The four multi-row appearances: `[NPC] Falx` (7670000, 7690000), `[NPC] Sword
  of Night` (9680000, 9690000), `[NPC] Dragon Communion Seal` (34670000, 34690000), `[NPC]
  Dryleaf Seal` (34620000, 34640000). For the other ~3526 appearances the two pickups are
  distinct instances (≈ distinct appearances) — the same weapon twice is not possible there.
- Interplay observation: with `--random-enemy-drops` AND `--random-dropped-weapons`, enemy
  lots' weapon slots are written by the enemy pass (`lotItemBasePoint = weight`,
  `enemy_drops.py:268-271`) and then rerolled by the pickup pass — the pickup draw wins and
  the enemy pass's choices on weapon slots are overwritten (visible as "old -> new").
  Document, don't change (no reliable marker of "already rerolled").
- Out of scope: per-pickup reroll (the other mod is a DLL with item-give hooks; our tool is
  a static regulation.bin rewriter).

## Verification

- `tools\gate.py` → `GATE PASS - all checks green` (synthetic 135, lint)
- Synthetic suite: `tools\test_passes_synthetic.py` → `PASSES SYNTHETIC PASS - 135 checks
  green` — the reroll tests assert distinct world rows and that no slot kept its old weapon.

## Live play

- `tools\randomize.py --input <vanilla>\Game\regulation.bin --output <mod>\regulation.bin
  --random-dropped-weapons`

## Notes

- The 13 translation packs (`tools/lang_*.py`) were refreshed on 2026-11-24: the two updated
  tooltips (`random_dropped_weapons`, `random_dropped_shop_weapons`) were re-translated to
  match the new English semantics ("distinct weapon rows per slot; the same appearance
  shows up twice with different stats where the world has variants"). Re-review before
  trusting them; Finnish is the lowest-confidence translation here.
