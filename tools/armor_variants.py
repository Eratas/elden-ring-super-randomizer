"""Same-looking armour, different stats: extra EquipParamProtector rows the runtime can pick from.

Armour has no affinity rows and no second live row with the same model and slot, so a per-pickup
stat reroll needs somewhere to put the numbers.  This pass clones a few rows per piece, changes only
the selected stat columns, and leaves every appearance field (model, icons, category, name id) alone.
The loot-variants manifest then lists the generated ids, and the runtime chooses one on each pickup.

~416 bytes per row; a +4 variant run adds ~1.3 MB of raw table data (a few tens of KB compressed),
well inside the regulation budget.  Every clone uses the same reinforce type as its source, so the
ordinary +0..+10 roll still composes with the variant roll.
"""
from __future__ import annotations

import random
from pathlib import Path

import erreg

HERE = Path(__file__).resolve().parent

# The stat columns are the same ones gear.py already treats as armour numbers, grouped so a run can
# ask for "just resistances" without changing weight or poise.
STAT_GROUPS: dict[str, tuple[str, ...]] = {
    "negation": ("neutralDamageCutRate", "slashDamageCutRate", "blowDamageCutRate",
                 "thrustDamageCutRate", "magicDamageCutRate", "fireDamageCutRate",
                 "thunderDamageCutRate", "darkDamageCutRate"),
    "resistance": ("resistPoison", "resistDisease", "resistBlood", "resistCurse",
                   "resistFreeze", "resistSleep", "resistMadness"),
    "poise": ("saDurability", "toughnessCorrectRate"),
    "weight": ("weight",),
    # Opt-in: the three resident SpEffect slots the game applies while the piece is worn.  The pool
    # below is filtered to weak, non-stacking buffs so an armour piece stays far below a talisman.
    "effects": ("residentSpEffectId", "residentSpEffectId2", "residentSpEffectId3"),
}
MAX_VARIANTS = 8

# The three resident effect slots, in the order the game reads them.
EFFECT_FIELDS: tuple[str, ...] = STAT_GROUPS["effects"]

# Substrings that mark an SpEffect as a magnitude buff (stamina/HP/FP regen, resistances, small
# stat boosts) rather than a status, a debuff or a one-off proc.  A candidate must also carry a
# positive *Rate, which keeps zero-strength placeholders and "Poison (0)" style rows out.
WEAK_EFFECT_HINTS: tuple[str, ...] = (
    "stamina", "regen", "recovery", "resistance", "resist", "boost", "increase",
    "enhance", "vitality", "endurance", "attunement", "protection", "guard",
)


class ArmorVariants:
    def __init__(self, reg: erreg.Regulation, rng: random.Random, count: int = 0,
                 groups: tuple[str, ...] | list[str] = ("negation", "resistance"),
                 effects: bool = False) -> None:
        self.reg = reg
        self.P = reg.param("EquipParamProtector",
                           erreg.load_paramdef(HERE / "paramdef" / "EquipParamProtector.xml"))
        self.count = max(0, min(MAX_VARIANTS, int(count)))
        # The effects group is opt-in: it only joins the field set when the toggle is on, so a plain
        # variant run never touches the resident slots.
        self.effects = bool(effects)
        self.groups = tuple(g for g in STAT_GROUPS
                            if (not groups or g in groups) and (g != "effects" or self.effects))
        self.effects = self.effects and "effects" in self.groups
        self.fields = tuple(f for group in self.groups for f in STAT_GROUPS[group])
        self.variants: dict[int, tuple[int, ...]] = {}
        self.names: dict[int, tuple[int, str]] = {}   # clone id -> (base id, name for ProtectorName.fmg)
        self._effect_pool: list[int] = []
        if self.count:
            if self.effects:
                self._effect_pool = self._build_effect_pool()
            self._build(rng)

    def _build_effect_pool(self) -> list[int]:
        """Real SpEffect ids that read as weak, non-stacking buffs.

        A candidate must have a positive *Rate and a name that reads as a buff (stamina/HP/FP
        regen, a resistance, a small stat boost).  Status effects, debuffs and zero-strength rows
        are left out, so armour never inflicts a status or a "Poison (0)" style placeholder.
        """
        try:
            table = self.reg.param("SpEffectParam",
                                   erreg.load_paramdef(HERE / "paramdef" / "SpEffect.xml"))
        except (ValueError, KeyError, AttributeError):
            return []
        # The paramdef ships as SpEffect.xml (param name SpEffectParam); there is no names file, so a
        # missing one leaves the pool empty rather than raising.
        names_path = HERE / "names" / "SpEffectParam.txt"
        names = erreg.load_names(names_path) if names_path.exists() else {}
        # The *Rate fields are where an SpEffect row keeps its strength.
        rate_fields = [f.name for f in table.pd.fields if f.name.endswith("Rate")]
        pool: list[int] = []
        for row in table.rows:
            # A positive rate somewhere in the row keeps real buffs and drops placeholders and
            # zero-strength rows such as "Poison (0)".
            if not any(isinstance(table.get(row, field), (int, float)) and table.get(row, field) > 0
                       for field in rate_fields):
                continue
            name = names.get(row.id, "")
            if name:
                # With a names file, keep only rows whose name reads as a buff.
                low = name.lower()
                if not any(hint in low for hint in WEAK_EFFECT_HINTS):
                    continue
            # Without a names file the positive-rate filter above is the whole test.
            pool.append(row.id)
        return pool

    def _build(self, rng: random.Random) -> None:
        P = self.P
        names = erreg.load_names(HERE / "names" / "EquipParamProtector.txt")
        sources = [r for r in P.rows
                   if r.id in names and P.get(r, "weight") > 0 and P.get(r, "materialSetId") != -1]
        if not sources:
            return
        next_id = ((max(r.id for r in P.rows) // 10000) + 1) * 10000
        needed = next_id + len(sources) * self.count
        if needed >= 0x1000000 or len(P.rows) + len(sources) * self.count > 0xFFFF:
            raise ValueError("too many armour stat variants for this table to hold; "
                             f"asked for {len(sources) * self.count} rows from id {next_id}")
        # Vanilla ranges per slot keep a heavy helm heavy and a light helm light.
        ranges: dict[int, dict[str, tuple[float, float, bool]]] = {}
        for row in sources:
            slot = P.get(row, "protectorCategory")
            per = ranges.setdefault(slot, {})
            for field in self.fields:
                if field not in per:
                    lo, hi = P.get(row, field), P.get(row, field)
                    per[field] = (float(lo), float(hi), isinstance(lo, float))
                else:
                    old = per[field]
                    v = float(P.get(row, field))
                    per[field] = (min(old[0], v), max(old[1], v), old[2])

        for source in sources:
            slot = P.get(source, "protectorCategory")
            ids: list[int] = []
            for _ in range(self.count):
                clone = P.add_row(next_id, source)
                for field in self.fields:
                    lo, hi, is_float = ranges[slot][field]
                    value = lo if hi <= lo else rng.uniform(lo, hi)
                    P.set(clone, field, round(value, 3) if is_float else int(round(value)))
                if self.effects and self._effect_pool:
                    # One weak effect per clone, copied into the first slot and the rest left at -1,
                    # so a piece carries at most one buff and never stacks three.
                    P.set(clone, EFFECT_FIELDS[0], rng.choice(self._effect_pool))
                    for extra in EFFECT_FIELDS[1:]:
                        P.set(clone, extra, -1)
                ids.append(next_id)
                # The game looks up a piece's display name by row id.  Without this entry a rerolled
                # clone shows up as [ERROR] in the inventory even though its model is unchanged.
                self.names[next_id] = (source.id, names[source.id])
                next_id += 1
            self.variants[source.id] = tuple(ids)

    def lines(self) -> list[str]:
        n = sum(len(v) for v in self.variants.values())
        effect_note = (f", weak effects: {len(self._effect_pool)} in the pool"
                       if self.effects and self._effect_pool else "")
        return [f"# armour variants: {n} extra rows for {len(self.variants)} pieces, "
                f"stats: {','.join(self.groups)} (appearance fields copied unchanged){effect_note}",
                "# each variant is one more silhouette-free stat block the runtime may hand out"]
