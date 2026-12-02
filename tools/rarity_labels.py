"""Append a coloured rarity tag to item names in the patched msg archives.

The game's FMG strings carry no verified colour markup of their own, but the game does render the
FromSoftware ``<font color="#RRGGBB">…</font>`` tag (the same tag the "Detailed Item Descriptions"
mods use for coloured speaker names).  This pass uses that tag to colour a rarity label, so a row
reads ``Iron Helmet (Rare)`` with the word *Rare* in the tier colour, or - with the whole-name
option - the entire name in that colour.

Seven tiers, not the four the vanilla ``rarity`` field holds, so the label is worth reading:

    Common (white) · Masterwork (green) · Rare (blue) · Epic (violet) ·
    Legendary (yellow) · Mythic (orange) · Unique (pink)

The tier is derived from the row's own ``rarity`` field (0..3) and, for weapons, the weapon's
upgrade ceiling: a fully infusable (+25) standard weapon is promoted one tier (Common→Masterwork,
Rare→Epic), and a weapon that cannot be reinforced at all (ceiling 0) is Unique.  Armour has no
upgrade ceiling, so it uses the four base anchors.  The tag is only added to names that already
exist in the archive, so it composes with the affinity names weapon_names.py generates in the same
run, and it is idempotent: a second run strips the old tag (bracketed or coloured) and writes the
new one instead of stacking labels.

The glow the game draws on the floor under a dropped item is chosen by the game from the item's own
type/rarity parameters, not from its name text, so this pass cannot recolour it; changing that would
mean rewriting per-row game parameters, which is a separate, version-specific job.
"""
from __future__ import annotations

import re
from pathlib import Path

import erreg
import loot
import talkmsg

HERE = Path(__file__).resolve().parent
# (label, colour) per tier, index 0..6.  Colours are readable on the game's dark inventory panels.
TIERS: tuple[tuple[str, str], ...] = (
    ("Common", "#FFFFFF"),      # white
    ("Masterwork", "#3FBF5F"),  # green
    ("Rare", "#3B82F6"),        # blue
    ("Epic", "#9B59F6"),        # violet
    ("Legendary", "#FFD23F"),   # yellow
    ("Mythic", "#FF7A1A"),      # orange
    ("Unique", "#FF5FA2"),      # pink
)
# Weapon and protector ids overlap in the shipped tables, so the tier map must stay per FMG.
TABLES = {"WeaponName": "EquipParamWeapon", "ProtectorName": "EquipParamProtector"}
PREFIXES = tuple(TABLES)
# The four vanilla rarity anchors: 0 Common, 1 Rare, 2 Legendary, 3 Mythic.
_RARITY_ANCHOR = {0: 0, 1: 2, 2: 4, 3: 5}
# A trailing rarity tag in any form this or an older run wrote: "(Rare)", "[RARE]", "Uncommon",
# each optionally wrapped in a <font> tag.
TAG_RE = re.compile(
    r"\s*(?:<font[^>]*>)?\s*[\(\[]\s*(?:"
    + "|".join(label for label, _ in TIERS)
    + r"|UNCOMMON)\s*[\)\]]\s*(?:</font>)?\s*$",
    re.IGNORECASE,
)
FONT_OPEN_RE = re.compile(r"^\s*<font[^>]*>", re.IGNORECASE)
FONT_CLOSE_RE = re.compile(r"</font>\s*$", re.IGNORECASE)


def weapon_tier(rarity: int, max_level: int) -> int:
    """0..6 tier for a weapon row from its rarity field and upgrade ceiling (0 unique, 10 somber, 25 standard)."""
    if max_level == 0:
        return len(TIERS) - 1
    tier = _RARITY_ANCHOR.get(int(rarity), 0)
    if max_level >= loot.STANDARD_MAX and tier in (0, 2):
        tier += 1
    return tier


def armor_tier(rarity: int) -> int:
    """0..6 tier for an armour row: the four base anchors, no upgrade promotion."""
    return _RARITY_ANCHOR.get(int(rarity), 0)


def base_name(text: str) -> str:
    """The name with any rarity tag this or an older run added removed, so a re-run never stacks labels."""
    stripped = TAG_RE.sub("", text)
    open_tag = FONT_OPEN_RE.match(stripped)
    if open_tag:
        stripped = stripped[open_tag.end():]
        stripped = FONT_CLOSE_RE.sub("", stripped)
    return stripped.strip()


def _coloured(text: str, colour: str) -> str:
    return f'<font color="{colour}">{text}</font>'


def format_name(name: str, tier: int, colour_whole_name: bool) -> str:
    """`Name (Label)` with the label (or the whole name) in the tier colour."""
    label, colour = TIERS[tier]
    tag = f"({label})"
    if colour_whole_name:
        return _coloured(f"{name} {tag}", colour)
    return f"{name} {_coloured(tag, colour)}"


def read_names(path: Path) -> dict[str, dict[int, str]]:
    """{prefix: {id: text}} for the name FMGs, the same way weapon_names.read_fmgs works."""
    raw = path.read_bytes()
    bnd = erreg.read_bnd4(erreg.read_dcx(raw).data if raw[:4] == b"DCX\0" else raw)
    out: dict[str, dict[int, str]] = {prefix: {} for prefix in PREFIXES}
    for f in bnd.files:
        name = talkmsg.fmg_name(f)
        for prefix in PREFIXES:
            if name == f"{prefix}.fmg" or (name.startswith(f"{prefix}_") and name.endswith(".fmg")):
                out[prefix].update(talkmsg.read_fmg(bnd.datas[f.index]))
    return out


class RarityLabels:
    def __init__(self, reg: erreg.Regulation, colour_whole_name: bool = False) -> None:
        self.colour_whole_name = colour_whole_name
        self.tier: dict[str, dict[int, int]] = {prefix: {} for prefix in PREFIXES}
        # Ceilings come from the table as it is now; --somber-infusable runs before this pass, so read
        # the pristine snapshot the engine already took when it is available, else compute it here.
        ceilings = loot.weapon_ceilings(reg)
        for prefix, table_name in TABLES.items():
            table = reg.param(table_name, erreg.load_paramdef(HERE / "paramdef" / f"{table_name}.xml"))
            weapon = prefix == "WeaponName"
            for row in table.rows:
                rarity = table.get(row, "rarity")
                if rarity is None:
                    continue
                if weapon:
                    base = row.id - row.id % 10000
                    tier = weapon_tier(rarity, ceilings.get(base, loot.STANDARD_MAX))
                else:
                    tier = armor_tier(rarity)
                self.tier[prefix][row.id] = tier

    def apply_to(self, src: Path, texts: dict) -> tuple[int, int]:
        """Add tags to `texts` for one archive; returns (names tagged, total rarity rows)."""
        current = read_names(src)
        for prefix, entries in texts.items():
            if prefix in current:
                current[prefix].update(entries)
        touched = 0
        for prefix in PREFIXES:
            if not current[prefix]:             # archive has no FMG with this prefix
                continue
            target = texts.setdefault(prefix, {})
            for tid, tier in self.tier[prefix].items():
                text = current[prefix].get(tid)
                if text is None or "[ERROR]" in text or "dummy" in text.lower():
                    continue
                name = base_name(text)
                if not name:
                    continue
                tagged = format_name(name, tier, self.colour_whole_name)
                if current[prefix].get(tid) != tagged:
                    target[tid] = tagged
                    touched += 1
        return touched, sum(len(rows) for rows in self.tier.values())


def add_armor_clone_names(src: Path, texts: dict, anchor: dict, names: dict) -> int:
    """Give cloned EquipParamProtector rows a name, anchored where their base id lives."""
    current = read_names(src)
    if not current["ProtectorName"]:
        return 0
    target = texts.setdefault("ProtectorName", {})
    for clone_id, (base_id, name) in names.items():
        target[clone_id] = name
        anchor[clone_id] = base_id
    return len(names)
