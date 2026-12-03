#!/usr/bin/env python3
"""Elden Ring regulation.bin randomizer: the command line front end.

Every option lives in options.py (flag, label, hover text, default, rules); this file turns a value
dict into passes over the parameter tables and writes the reports.  gui.py builds its window from the
same table and runs this module in a worker thread, so the GUI and the command line can never disagree
about what an option does.

Passes, in the order they run (the order matters: the random generator is shared and some passes read
values another pass is about to change):

    goods      every usable item gets another item's use effect, stack sizes (EquipParamGoods)
    goods_name_gaps  the warning about usable goods without names (read-only)
    prices     shop prices and sell prices (ShopLineupParam, EquipParamGoods, equipment tables)
    durations  how long buffs last (SpEffectParam.effectEndurance)
    runes      the runes an enemy gives (NpcParam.getSoul)
    hp         the hit points of an enemy (NpcParam.hp)
    drops      what an enemy drops (ItemLotParam_enemy)
    dropped_weapons  enemy drop slots hold fresh random weapons (ItemLotParam_enemy)
    weapons    somber affinities, movesets, default skills, per-row stats (EquipParamWeapon ...)
    variants   per-pickup affinity/level/Ash manifest for the runtime DLL; optional armour stat clones
    ashes      skills and on-hit effects of Ashes of War (EquipParamGem)
    armour     armour stats (EquipParamProtector), talisman rows (EquipParamAccessory)
    levels     upgrade levels of the weapons in drop tables, chests and shops
    names      names for the affinity rows the somber pass added (item_dlc02.msgbnd.dcx)
    spells     spell effects and spell stats (Magic)
    world      flask locations, starting items (ItemLotParam_map, item lot 2000)
"""
from __future__ import annotations

import io
import math
import random
import shutil
import sys
from pathlib import Path
from typing import NoReturn

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armor_variants  # noqa: E402
import balance  # noqa: E402
import boss_scale  # noqa: E402
import dropshuffle  # noqa: E402
import enemy_drops  # noqa: E402
import erreg  # noqa: E402
import flasks  # noqa: E402
import gear  # noqa: E402
import gems  # noqa: E402
import goods  # noqa: E402
import loot  # noqa: E402
import loot_variants  # noqa: E402
import names_gaps  # noqa: E402
import oodle  # noqa: E402
import options  # noqa: E402
import phases  # noqa: E402
import rarity_labels  # noqa: E402
import runes  # noqa: E402
import shops  # noqa: E402
import spells  # noqa: E402
import start_items  # noqa: E402
import textarchives  # noqa: E402
import weapon_names  # noqa: E402
import weapons  # noqa: E402

HERE = Path(__file__).resolve().parent

# Fields that travel together as "the effect" of a consumable item.
EFFECT_FIELDS = [
    "refCategory", "refId_default", "refId_1", "spEffectCategory", "refVirtualWepId",
    "behaviorId", "sfxVariationId",
    "goodsUseAnim", "castSfxId", "fireSfxId", "effectSfxId", "isDisableHand", "opmeMenuType",
    "isEnableFastUseItem", "canMultiUse", "isApplySpecialEffect", "isShieldEnchant",
    "consumeMP", "consumeHP", "consumeHeroPoint", "overDexterity",
    "useLimitCategory", "useLimitSpEffectType", "useEnableSpEffectType", "useLimitSummonBuddy",
    "enable_live", "enable_gray", "enable_white", "enable_black", "enable_multi",
    "disable_offline", "disableUseAtColiseum", "disableUseAtOutOfColiseum",
    "isUseMultiPlayPreparation", "isUseMultiPenaltyOnly", "isWarpProhibited",
    "enableRiding", "disableRiding", "isSummonHorse", "isUseNoAttackRegion",
    "isBonfireWarpItem", "enable_Ladder", "enable_ActiveBigRune",
    "useLevel", *[f"useLevel_vowType{i}" for i in range(16)],
    "aiUseJudgeId", "yesNoDialogMessageId", "replaceItemId", "replaceCategory",
    "appearanceReplaceItemId",
]

# Subset of EFFECT_FIELDS that is the use *animation* (motion, hand-held / release SFX, fast cancel).
# --split-anim takes these from a second donor: `same` = one whose vanilla refCategory equals the
# effect donor's (thrown items release a bullet, applied / eaten items apply a SpEffect; the TAE events
# differ), `any` = any pool item (cross-category triggering untested in-game).
ANIM_FIELDS = ["goodsUseAnim", "castSfxId", "fireSfxId", "sfxVariationId", "isEnableFastUseItem"]

GOODS_TYPE_NORMAL, GOODS_TYPE_KEY, GOODS_TYPE_REMEMBRANCE = 0, 1, 3
MENU_NONE, MENU_YES_NO = 0, 1          # opmeMenuType: 1 is only a yes/no confirmation, the rest open real menus
REF_BULLET, REF_SPEFFECT = 1, 2
SHOP_EQUIP_TYPE_GOODS = 3
SHOP_COST_RUNES = 0

# Goods that keep their vanilla effect whatever the options (by row id).
KEEP_GOODS = {
    2070,   # Lantern: an on / off toggle (refId_default / refId_1 = lit / unlit SpEffects), stays as is
}


def utf8_stdio() -> None:
    """Never let a console code page kill a run over one character.

    The reports carry item names from the game's text archives, which are Chinese, Japanese, Korean ...
    on an English Windows console (cp1252) a plain print() raises UnicodeEncodeError half way through
    the report (found 2026-11-16).  Keep the console's encoding, but replace what it cannot show."""
    for stream in (getattr(sys, "stdout", None), getattr(sys, "stderr", None)):
        if stream is None:
            continue
        try:
            stream.reconfigure(errors="replace")          # type: ignore[attr-defined]
        except (AttributeError, ValueError, OSError):
            pass


def copy_content_to_input(out: Path, input_file: Path, names: tuple[str, ...]) -> list[str]:
    """Follow the replaced regulation.bin with its machine-readable companion content.

    The runtime DLLs look for loot_variants.txt / shops_periodic.txt next to themselves or next to
    regulation.bin - not in the report folder.  Without this copy a backup-and-replace run produced
    a correct manifest that the game could never see.  Reports stay in the output folder; a missing
    or unwritable file is logged and skipped instead of aborting an otherwise complete run.
    """
    source_dir = Path(out).parent.resolve()
    target_dir = Path(input_file).resolve().parent
    if source_dir == target_dir:
        return []
    copied: list[str] = []
    for name in names:
        source = source_dir / name
        if not source.is_file():
            continue
        try:
            shutil.copy2(source, target_dir / name)
        except OSError as error:
            print(f"# content: could not copy {name} next to {input_file}: {error}")
            continue
        copied.append(name)
    return copied


def copy_content_to(target_dir: Path, source_dir: Path, names: tuple[str, ...]) -> list[str]:
    """Copy generated runtime content (manifests) into one folder, e.g. the Mod Engine dll/offline dir.

    The DLLs read loot_variants.txt / shops_periodic.txt from beside themselves, so a run that knows
    where the DLL lives can drop the manifests straight next to it.  A missing or unwritable file is
    logged and skipped instead of aborting an otherwise complete run.
    """
    copied: list[str] = []
    for name in names:
        source = source_dir / name
        if not source.is_file():
            continue
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target_dir / name)
        except OSError as error:
            print(f"# content: could not copy {name} next to the DLL in {target_dir}: {error}")
            continue
        copied.append(name)
    return copied


def manifest_copy_hint(out: Path, input_file: Path, names: tuple[str, ...]) -> list[str]:
    """Tell the owner how to deliver manifests when automatic copy is not in play.

    The runtime DLLs only look beside themselves or beside the regulation the game loads.  A run that
    deliberately leaves the input folder alone still generates correct manifests in the output folder;
    without this hint they look done while every installed DLL stays inert.
    """
    source_dir = Path(out).parent.resolve()
    target_dir = Path(input_file).resolve().parent
    if source_dir == target_dir:
        return []
    present = [name for name in names if (source_dir / name).is_file()]
    if not present:
        return []
    return [
        "# runtime content generated but NOT copied next to " + str(input_file) + ": "
        + ", ".join(present),
        "# the installed DLL stays inert until those files sit beside the game's regulation.bin; "
        "copy them from " + str(source_dir) + " or enable Backup and replace",
    ]


def fail(message: str) -> NoReturn:
    """Print a one-line error and stop with a non-zero exit code.

    The text goes to stderr, not into SystemExit: a string SystemExit code would fail the window's
    worker without saying why.  Both the CLI (machine data on stdout) and the window (which redirects
    stderr into the same log) see it.  A missing or mistyped --input used to end in a raw pathlib
    traceback, which is the single most likely user error there is.
    """
    print(f"# error: {message}", file=sys.stderr)
    raise SystemExit(1)


def load_regulation(path: str) -> erreg.Regulation:
    """Read a regulation.bin, turning the two likely user errors into one line instead of a traceback:
    a path that is missing or unreadable (OSError), and a file that is not a regulation this version
    understands (ValueError from erreg's decrypt / DCX / BND4 readers)."""
    try:
        return erreg.Regulation(path)
    except OSError as e:
        fail(f"cannot read the input {path}: {e.strerror or e}")
    except ValueError as e:
        fail(f"{path} is not a regulation.bin this version can read: {e}")


# ---------------------------------------------------------------- goods
def build_pool(P: erreg.Param, names: dict[int, str], include_flasks: bool = False,
               include_remembrances: bool = False):
    """Every item the player can use from the inventory: consumables (Golden / Shadow Realm Runes
       included), reusable tools (shackles, bairns, Miquella's Great Rune...), usable key items;
       flasks and remembrances only on request."""
    types = {GOODS_TYPE_NORMAL, GOODS_TYPE_KEY} | ({GOODS_TYPE_REMEMBRANCE} if include_remembrances else set())
    pool = []
    for r in P.rows:
        name = names.get(r.id)
        if not name or name == "?":
            continue                                   # unnamed / cut rows
        if r.id in KEEP_GOODS:
            continue                                   # fixed by design (Lantern)
        if P.get(r, "goodsType") not in types:
            continue                                   # materials, spells, spirit ashes, crystal tears...
        if P.get(r, "refCategory") not in (REF_BULLET, REF_SPEFFECT) or P.get(r, "refId_default") == -1:
            continue                                   # no usable effect
        if P.get(r, "opmeMenuType") not in (MENU_NONE, MENU_YES_NO):
            continue                                   # opens a real menu (fingers, effigies, whistle)
        if P.get(r, "disable_offline"):
            continue                                   # multiplayer-only (fingers, phantom items)
        if P.get(r, "isSummonHorse"):
            continue                                   # Spectral Steed Whistle (both states): Torrent stays as is
        if P.get(r, "iconId") == 0 or P.get(r, "sortId") in (0, 999999):
            continue                                   # unused / placeholder rows
        if not include_flasks and P.get(r, "suppleType") != 0:
            continue                                   # Flask of Crimson/Cerulean Tears
        pool.append(r)
    return pool


def anim_sources(P: erreg.Param, pool: list, src: list[int], mode: str, rng: random.Random,
                 any_category: bool = False) -> list[int]:
    """Per item, the index of the pool item whose use animation it gets: drawn among the items whose
       vanilla refCategory equals that of the item's effect donor src[i], or among the whole pool with
       any_category.  shuffle: every animation of a category is used once (a permutation of that
       category's items); random: free draw."""
    cat = [0 if any_category else P.get(r, "refCategory") for r in pool]
    by_cat: dict[int, list[int]] = {}
    for j, c in enumerate(cat):
        by_cat.setdefault(c, []).append(j)
    anim = [0] * len(pool)
    if mode == "shuffle":
        receivers: dict[int, list[int]] = {}
        for i in range(len(pool)):
            receivers.setdefault(cat[src[i]], []).append(i)
        for c, idx in receivers.items():
            donors = by_cat[c][:]
            while len(donors) < len(idx):            # defensive: this group has at least as many entries
                donors += by_cat[c]
            rng.shuffle(donors)
            for i, j in zip(idx, donors):
                anim[i] = j
    else:
        for i in range(len(pool)):
            anim[i] = rng.choice(by_cat[cat[src[i]]])
    return anim


def derangement(n: int, rng: random.Random) -> list[int]:
    """Permutation with no fixed point (every item gets a *different* item's effect).

    n < 2 has no fixed-point-free permutation (a single item can only keep its own effect), so the
    identity is returned instead of looping forever - callers treat a pool smaller than two as
    "nothing to shuffle"."""
    if n < 2:
        return list(range(n))
    while True:
        perm = list(range(n))
        rng.shuffle(perm)
        if all(i != p for i, p in enumerate(perm)):
            return perm


# ---------------------------------------------------------------- prices
def round_price(v: float) -> int:
    """Round to 2 significant digits so prices look like shop prices (1234 -> 1200)."""
    v = max(1, int(round(v)))
    digits = int(math.log10(v))
    step = 10 ** max(0, digits - 1)
    return max(1, int(round(v / step)) * step)


def new_prices(old: list[int], rng: random.Random, mode: str, lo: int | None, hi: int | None,
               what: str) -> list[int]:
    """shuffle: a permutation of the existing prices (an entry may land on its own price again);
       range: log-uniform draws between lo and hi (default: the lowest / highest existing price),
       rounded to 2 significant digits.

    An empty pool has neither an entry to permute nor a lowest/highest to draw between, so it yields an
    empty list.  Every caller that passes a pool the regulation.bin may not fill (a shop table with no
    priced goods) would otherwise die on `min()` of nothing with "min() iterable argument is empty",
    which names neither the pass nor the file.
    """
    if not old:
        return []
    if mode == "shuffle":
        new = old[:]
        rng.shuffle(new)
        return new
    lo = lo if lo is not None else min(old)
    hi = hi if hi is not None else max(old)
    if lo < 1 or hi < lo:
        raise SystemExit(f"bad {what} range {lo}..{hi}")
    return [round_price(math.exp(rng.uniform(math.log(lo), math.log(hi)))) for _ in old]


EQUIPMENT_SELL = (("EquipParamWeapon", "weapon"), ("EquipParamProtector", "armor"), ("EquipParamGem", "ash of war"))


def randomize_equipment_sell(reg: erreg.Regulation, rng: random.Random, mode: str,
                             smin: int | None, smax: int | None) -> list[str]:
    """--sell-equipment: sellValue of weapons, armor pieces and Ashes of War, one pool per table.
    A weapon is one entry (its base row, id % 10000 == 0) and every affinity row of it gets the same
    new price.  Rows with sellValue <= 0 (unsellable, dummies) stay as they are; unnamed rows (cut
    content, DLC pieces Paramdex has no name for) take part and are listed by id."""
    lines: list[str] = []
    for param, what in EQUIPMENT_SELL:
        P = reg.param(param, erreg.load_paramdef(HERE / "paramdef" / f"{param}.xml"))
        names = erreg.load_names(HERE / "names" / f"{param}.txt")
        weapon = param == "EquipParamWeapon"
        heads = [r for r in P.rows if P.get(r, "sellValue") > 0 and (not weapon or r.id % 10000 == 0)]
        members: dict[int, list] = {}
        for r in P.rows:
            members.setdefault(r.id - r.id % 10000 if weapon else r.id, []).append(r)
        old = [P.get(r, "sellValue") for r in heads]
        new = new_prices(old, rng, mode, smin, smax, f"{what} sell price")
        lines += ["", f"# {what} sell prices: mode={mode} entries={len(heads)}  ({param}.sellValue"
                  + ("; every affinity row of a weapon gets its price)" if weapon else ")")
                  + ("" if old else "  (no sellable rows, left alone)"),
                  "# item  old -> new (runes)"]
        for r, o, n in zip(heads, old, new):
            for m in members[r.id]:
                P.set(m, "sellValue", n)
            lines.append(f"{r.id:>8}  {names.get(r.id, f'{what} {r.id}'):<40} {o:>7} -> {n}")
    return lines


def randomize_prices(reg: erreg.Regulation, rng: random.Random, mode: str,
                     pmin: int | None, pmax: int | None,
                     sell: bool = True, smin: int | None = None, smax: int | None = None) -> list[str]:
    """Shop prices: ShopLineupParam.value of every goods entry priced in runes (whatever the slot sells,
    so items an item randomizer put into shops are included).  Sell prices (unless sell is False):
    EquipParamGoods.sellValue of every named goods row that can be sold (sellValue > 0; -1 = unsellable).
    Shop prices and sell prices are drawn independently, so an item may well sell back for more
    than a merchant asks for it; the user prefers that to a cap."""
    pd = erreg.load_paramdef(HERE / "paramdef" / "ShopLineupParam.xml")
    slots = erreg.load_names(HERE / "names" / "ShopLineupParam.txt")     # vanilla "[merchant] item" per slot
    goods = erreg.load_names(HERE / "names" / "EquipParamGoods.txt")
    Sh = reg.param("ShopLineupParam", pd)
    rows = [r for r in Sh.rows
            if Sh.get(r, "equipType") == SHOP_EQUIP_TYPE_GOODS
            and Sh.get(r, "costType") == SHOP_COST_RUNES
            and Sh.get(r, "value") > 0]            # free (0) and non-rune entries are left alone
    old = [Sh.get(r, "value") for r in rows]
    new = new_prices(old, rng, mode, pmin, pmax, "price")
    lines = [f"# prices: mode={mode} entries={len(rows)}" + ("" if old else "  (no shop slot sells goods for runes, left alone)"),
             "# shop entry  [merchant] item sold  old -> new (runes)   (slot: what the slot sells in vanilla,"
             " shown when an item randomizer put something else there)"]
    for r, o, n in zip(rows, old, new):
        Sh.set(r, "value", n)
        eid = Sh.get(r, "equipId")
        slot = slots.get(r.id, "")
        merchant, _, slot_item = slot.rpartition("] ") if slot.startswith("[") else ("", "", slot)
        merchant = merchant + "]" if merchant else ""
        item = goods.get(eid, f"goods {eid}")
        note = f"   (slot: {slot_item})" if slot_item and slot_item != item else ""
        lines.append(f"{r.id:>8}  {merchant:<44} {item:<40} {o:>7} -> {n:<6}{note}".rstrip())
    if not sell:
        return lines
    G = reg.param("EquipParamGoods", erreg.load_paramdef(HERE / "paramdef" / "EquipParamGoods.xml"))
    srows = [r for r in G.rows if G.get(r, "sellValue") > 0 and r.id in goods]   # named rows only: ids 23-99 are debug items
    sold = [G.get(r, "sellValue") for r in srows]
    snew = new_prices(sold, rng, mode, smin, smax, "sell price")
    lines += ["", f"# sell prices: mode={mode} entries={len(srows)}  (EquipParamGoods.sellValue)"
              + ("" if sold else "  (no named sellable goods, left alone)"),
              "# item  old -> new (runes)"]
    for r, o, n in zip(srows, sold, snew):
        G.set(r, "sellValue", n)
        lines.append(f"{r.id:>8}  {goods.get(r.id, '?'):<40} {o:>7} -> {n}")
    return lines


# ---------------------------------------------------------------- output
DLL_HELP = f"""
# {oodle.DLL_NAME} not found, so the output cannot be compressed with the game's own Oodle (KRAK format).
# It is only looked for in the current directory (randomize.sh / .bat switch to the project directory first,
# so that is er_mod/{oodle.DLL_NAME}).  The file is in the game folder (Steam\\steamapps\\common\\ELDEN RING\\Game\\)
# and in the mod folders of the fog gate / item randomizers (mod/fog/, mod/randomizer/); copy it next to the tool,
# enter its full path below, or pass --oodle-dll PATH / set the OODLE_DLL environment variable.
# Press Enter without a path to go without it: the output is then zstd (64 KB window), about 35% larger,
# and may exceed the game's size limit."""


def choose_codec(wanted: str, level: str = "fast") -> str:
    """Resolve --compression: kraken needs the game's Oodle DLL.  When it is missing, ask the user
    for it before falling back to zstd (and never fall back silently)."""
    if wanted == erreg.CODEC_ZSTD:
        return wanted
    why = oodle.available()
    while why and oodle.missing_dll():
        print(DLL_HELP)
        if sys.stdin is None or not sys.stdin.isatty():
            raise SystemExit(f"# {oodle.DLL_NAME} not found and no terminal to ask for it. Pass --oodle-dll PATH or "
                             "set OODLE_DLL, or add --compression zstd explicitly to use zstd instead.")
        try:
            answer = input(f"Path to {oodle.DLL_NAME} (Enter = I do not have it): ").strip().strip('"').strip("'")
        except EOFError:
            answer = ""
        if not answer:
            if wanted != "auto":
                raise SystemExit(f"--compression {wanted} needs {oodle.DLL_NAME}; cancelled.")
            print("# no DLL given, falling back to zstd (64 KB window, larger file).")
            return erreg.CODEC_ZSTD
        if not oodle.use_dll(answer):
            print(f"# file not found: {answer}")
        why = oodle.available()
    if why:                                   # liblinoodle.so missing or the DLL unusable
        if wanted != "auto":
            raise SystemExit(f"--compression {wanted} unavailable: {why}")
        print(f"# note: {why}; falling back to zstd (64 KB window, larger file).")
        return erreg.CODEC_ZSTD
    return erreg.CODEC_KRAKEN if wanted == "auto" else wanted


def archive_guard(flag: str, src: Path, output: Path, dry_run: bool) -> None:
    """The patched text archives go to <output folder>/msg/<language>/; never on top of their own source or the
       archives shipped next to the program (an output written into the program's folder would do that)."""
    dst = output.resolve().parent / "msg" / src.parent.name / src.name
    if dst.resolve() == src.resolve() or textarchives.MSG_DIR.resolve() in dst.resolve().parents:
        what = ("its own source" if dst.resolve() == src.resolve()
                else f"the text archives shipped with the program ({textarchives.MSG_DIR})")
        msg = (f"{flag}: the patched {dst} would overwrite {what}. Create a new folder for the output; that also "
               "keeps the mods easy to manage.")
        if dry_run:
            print("# warning: " + msg)
            return
        raise SystemExit(msg)


def shipped_warning(flag: str, archives: list[Path]) -> list[str]:
    """What an option prints (and puts into weapons.txt) when it falls back to the shipped text archives."""
    return [f"# {flag.lstrip('-')}: using the shipped text archives: " + ", ".join(str(a) for a in archives),
            "# warning: using the msg/ files provided by this program could cause disagreement between a "
            "name and the actual item"]


# ---------------------------------------------------------------- the run


def _kinds(text) -> set[int] | None:
    """The enemy drop pool filter from --enemy-drop-kinds (a comma list); empty means every category."""
    picked = [k.strip().lower() for k in str(text or "").split(",") if k.strip()]
    if not picked:
        return None
    known = {"goods": 1, "weapons": 2, "armor": 3, "talismans": 4, "ashes": 5}
    return {known[k] for k in picked if k in known}


def main(argv: list[str] | None = None, progress=None, quiet: bool = False) -> int:
    """Run the passes.  `progress` is called with a short phase name ("weapons", "compressing", ...)
    whenever the run moves on; the window uses it for its status line and progress bar, the command line
    ignores it."""
    say = progress or (lambda _phase: None)
    utf8_stdio()
    ap = options.build_argparse(prog="randomize.py", description=__doc__,
                                epilog="Every option is documented in options.py; the GUI is generated from the "
                                       "same table, so `randomize.py --help` and the hover text always agree.")
    args = ap.parse_args(argv)
    if getattr(args, "install_runtime", False):
        import install_runtime
        try:
            for line in install_runtime.install():
                print(line)
        except (ValueError, OSError) as e:
            fail(f"--install-runtime: {e}")
        return 0
    try:
        v = options.validate(options.values_from_args(args))
    except ValueError as e:
        raise SystemExit(str(e)) from None      # user-facing validation error, not a crash

    dll = getattr(args, "oodle_dll", None)
    if dll is not None and not oodle.use_dll(dll):
        # "does not exist" was the whole answer even when the path is a folder or a file with another
        # name, which is the mistake the message has to correct.
        p = Path(dll).expanduser()
        why = "is a directory, not a file" if p.is_dir() else "does not exist"
        fail(f"--oodle-dll: {dll} {why}")
    # Guard: the output folder also receives the reports and (with weapon names) a msg folder, so an output
    # in the input's folder would litter or overwrite a mod folder, and an output named like the input would
    # replace it.
    if not v["simulate"] and Path(v["input"]).resolve().parent == Path(v["output"]).resolve().parent:
        msg = (f"the output {v['output']} is in the same folder as the input {v['input']}. The output folder also "
               "gets mapping.txt & co. and the msg folder of the weapon names, which would land in the input's "
               "(mod) folder, and an output named regulation.bin would replace the input. Create a new folder "
               "for the output; that also keeps the mods easy to manage.")
        if v["dry_run"]:
            print("# warning: " + msg)
        else:
            fail(msg)
    codec = erreg.CODEC_ZSTD if (v["dry_run"] or v["simulate"]) else choose_codec(v["compression"], v["compression_level"])
    oodle_level = oodle.LEVELS.get(v["compression_level"], oodle.LEVEL_FAST)
    if v["repack"]:
        if v["dry_run"]:
            print("# --repack with --dry-run: nothing to do")
            return 0
        reg = load_regulation(v["input"])
        out = Path(v["output"])
        out.parent.mkdir(parents=True, exist_ok=True)
        try:
            size = reg.save(out, max_size=v["max_size"] or erreg.REGULATION_MAX_SIZE,
                            window_log=v["zstd_window"], codec=codec, level=oodle_level)
        except OSError as e:
            fail(f"cannot write {out}: {e.strerror or e}")
        except ValueError as e:
            fail(str(e))
        print(f"# repacked {v['input']} -> {out} ({codec}, {size} bytes, "
              f"limit {v['max_size'] or erreg.REGULATION_MAX_SIZE}; content unchanged)")
        if v["backup_replace"]:
            import backup
            bdir = backup.backup_and_replace(Path(v["input"]), out, list(v["archives"] or ()))
            if bdir is not None:
                print(f"# backup and replace: original files copied to {bdir} before replacing them")
        return 0

    real_stdout = sys.stdout if quiet else None
    if quiet:
        sys.stdout = io.StringIO()      # the window shows only the loot sample, not every pass
    try:
        say(phases.READING)
        stat_groups = v["stat_groups"]
        spell_stats = bool(v["spell_stats"] or "spells" in stat_groups)
        stamina_rate = v["stamina_rate"] or (0.8, 1.2)

        seed = v["seed"] if v["seed"] is not None else random.randrange(1, 2**31)
        rng = random.Random(seed)

        pd = erreg.load_paramdef(HERE / "paramdef" / "EquipParamGoods.xml")
        names = erreg.load_names(HERE / "names" / "EquipParamGoods.txt")
        reg = load_regulation(v["input"])
        try:
            Npc = reg.param("NpcParam", erreg.load_paramdef(HERE / "paramdef" / "NpcParam.xml"))
        except ValueError as e:
            # a row size that does not match the paramdef: a regulation.bin of another game version
            fail(f"cannot read the tables of {v['input']}: {e} (a regulation.bin of another game version?)")
        boss = boss_scale.boss_ids(Npc, v.get("boss_min_runes") or 0)   # bosses, before any pass runs
        orig = {r.id: (Npc.get(r, "hp"), Npc.get(r, "getSoul")) for r in Npc.rows}
        P = reg.param("EquipParamGoods", pd)

        lines: list[str] = []
        if v["goods"]:
            pool = build_pool(P, names, v["include_flasks"], v["include_remembrances"])
            if len(pool) < 2:
                # stdout, not stderr: the GUI captures stdout, so in a quiet run (loot sim) this
                # message still reaches the log instead of vanishing into a console nobody sees
                print("pool too small: not enough items to randomize", file=sys.stdout)
                return 1
        else:
            pool = []

        dur_lines: list[str] = []
        if v["random_durations"]:                      # before the effect shuffle: the report names the vanilla owner of each effect
            say(phases.BUFF_DURATIONS)
            import durations
            dur_lines = durations.Durations(reg).randomize(rng, v["duration_mode"], v["duration_min"], v["duration_max"])
            print("\n".join(l for l in dur_lines if l.startswith("#")))

        if pool:
            say(phases.CONSUMABLE_EFFECTS)
            bundles = [{f: P.get(r, f) for f in EFFECT_FIELDS} for r in pool]
            if v["mode"] == "shuffle":
                src = derangement(len(pool), rng)
            else:
                src = [rng.randrange(len(pool)) for _ in pool]
            anim = anim_sources(P, pool, src, v["mode"], rng, v["split_anim"] == "any") if v["split_anim"] != "none" else src
            reusable = sum(1 for r in pool if not P.get(r, "isConsume"))

            lines = [f"# seed={seed} mode={v['mode']} pool={len(pool)} items ({reusable} reusable tools)"
                     + (f" anim split ({v['split_anim']} category)" if v["split_anim"] != "none" else ""),
                     "# item  <-  effect taken from" + ("  |  animation taken from" if v["split_anim"] != "none" else "")]
            for i, r in enumerate(pool):
                s, a = pool[src[i]], pool[anim[i]]
                lines.append(f"{r.id:>8}  {names[r.id]:<40} <-  {names[s.id]} ({s.id})"
                             + (f"  |  {names[a.id]} ({a.id})" if v["split_anim"] != "none" else ""))
                for f in EFFECT_FIELDS:
                    P.set(r, f, bundles[src[i]][f])
                for f in ANIM_FIELDS:
                    P.set(r, f, bundles[anim[i]][f])
        qlines: list[str] = []
        if v["goods_quantity"]:
            say(phases.STACK_SIZES)
            qlines = goods.randomize(reg, names, rng)
            print("\n".join(l for l in qlines if l.startswith("#")))
        nglines: list[str] = []                            # read-only warning about goods without names
        if v["goods_name_gaps"]:                            # read-only warning about goods without names
            say(phases.NAMES_GAPS)
            nglines = names_gaps.goods_gaps(reg)
            print("\n".join(l for l in nglines if l.startswith("#")))
        if v["random_prices"]:
            say(phases.PRICES)
            lines += [""] + randomize_prices(reg, rng, v["price_mode"], v["price_min"], v["price_max"],
                                             v["sell_prices"], v["sell_min"], v["sell_max"])
            if v["sell_equipment"]:
                lines += randomize_equipment_sell(reg, rng, v["price_mode"], v["sell_min"], v["sell_max"])
        if dur_lines:
            lines += [""] + dur_lines
        report = "\n".join(lines)
        print(report)

        variants: loot_variants.Variants | None = None
        rlines: list[str] = []
        if v["random_runes"]:
            say(phases.ENEMY_RUNES)
            rlines = [f"# seed={seed}"] + runes.randomize(reg, rng, v["rune_mode"], v["rune_min"], v["rune_max"])
            print("\n".join(l for l in rlines if l.startswith("#")))

        hlines: list[str] = []
        if v["random_enemy_hp"]:
            say(phases.ENEMY_HP)
            hlines = [f"# seed={seed}"] + enemy_drops.randomize_hp(reg, rng, v["hp_mode"], v["hp_min"], v["hp_max"])
            print("\n".join(l for l in hlines if l.startswith("#")))

        elines: list[str] = []         # enemy drops: before the weapons pass, so --random-default-ash rerolls the dropped weapons too
        if v["random_enemy_drops"]:
            say(phases.ENEMY_DROPS)
            elines.append(f"# seed={seed}")
            elines += enemy_drops.EnemyDrops(reg).randomize(
                rng, v["enemy_drop_rolls"], v["enemy_drop_chance"], _kinds(v["enemy_drop_kinds"]),
                v["unique_drops"], v["material_drops"], v["unique_rate"] / 100, v["enemy_drop_mode"])
            print("\n".join(l for l in elines if l.startswith("#")))

        dw_lines: list[str] = []       # on-pickup reroll: fresh random weapons in the drop lots
        if v["random_dropped_weapons"]:
            say(phases.DROPPED_WEAPONS)
            dw_lines += enemy_drops.EnemyDrops(reg).randomize_dropped_weapons(
                rng, _kinds(v["enemy_drop_kinds"]), shops=v["random_dropped_shop_weapons"])
            print("\n".join(l for l in dw_lines if l.startswith("#")))

        make_periodic = False
        if v["random_shop_stock"]:
            say(phases.SHOP_STOCK)
            shop_lines = shops.randomize(reg, rng, _kinds(v["shop_stock_kinds"]),
                                         target=int(v["shop_stock_target"]))
            print("\n".join(l for l in shop_lines if l.startswith("#")))
            make_periodic = True
        else:
            shop_lines = []

        wlines: list[str] = []
        vlines: list[str] = []
        # The level ceilings and the loot-variant manifest both read the *pristine* weapon table:
        # --somber-infusable adds twelve affinity rows to a +10 weapon, which must not turn it into a
        # +25 one in either pass.
        loot_levels = loot.Loot(reg, v.get("boss_min_runes") or 0) if v["random_loot_levels"] else None
        variant_ceilings = loot.weapon_ceilings(reg) if v["loot_variants"] else None
        wp: weapons.Weapons | None = None
        if (v["somber_infusable"] or v["random_movesets"] or v["random_default_ash"] or v["random_stats"]
                or v["random_weapon_onhit_shuffle"] or v["random_weapon_holder_shuffle"]
                or v["random_weapon_status_roll"] or v["random_loot_effects"] or v["loot_variants"]):
            say(phases.WEAPONS)
            wp = weapons.Weapons(reg)
            wlines.append(f"# seed={seed}")
            if v["somber_infusable"]:
                wlines += [""] + wp.somber_infusable()
            if v["random_movesets"]:
                wlines += [""] + wp.random_movesets(rng, v["moveset_mode"], v["moveset_variety"],
                                                     v["keep_standard"], v["weptype"],
                                                     v["shield"], v["bow"])
            if v["random_default_ash"]:
                wlines += [""] + wp.random_default_ash(rng)
            if v["random_stats"]:
                wlines += [""] + wp.random_stats(rng, stat_groups, stamina_rate, v["req_mode"])
            if v["random_weapon_onhit_shuffle"]:
                wlines += [""] + wp.random_effects(rng, weapons.ONHIT_FIELDS)
            if v["random_weapon_holder_shuffle"]:
                wlines += [""] + wp.random_effects(rng, weapons.HOLDER_FIELDS)
            if v["random_weapon_status_roll"]:
                # Loot weapons only is a scope switch: the same draw, but restricted to the weapons
                # that appear in enemy and map lots.  It is not a second pass that re-rolls them.
                wlines += [""] + wp.random_status_effects(rng, loot_only=bool(v["random_loot_effects"]))
            wlines += [""] + wp.clean_dead_effects()
            print("\n".join(l for l in wlines if l.startswith("#")))

        glines: list[str] = []
        if v["random_gem_skills"] or v["random_gem_effects"]:
            say(phases.ASHES_OF_WAR)
            glines.append(f"# seed={seed}")
            ashes = gems.Ashes(reg)
            if v["random_gem_skills"]:
                glines += [""] + ashes.randomize_skills(rng)
            if v["random_gem_effects"]:
                glines += [""] + ashes.randomize_effects(rng)
            print("\n".join(l for l in glines if l.startswith("#")))

        alines: list[str] = []
        if v["random_armor"] or v["random_armor_fresh"] or v["random_talismans"]:
            say(phases.ARMOUR_TALISMANS)
            alines.append(f"# seed={seed}")
            armour = gear.Armour(reg)
            if v["random_armor"]:
                alines += [""] + armour.randomize(rng)
            if v["random_armor_fresh"]:
                alines += [""] + armour.randomize_fresh(rng, v["armour_keep_sets"])
            if v["random_talismans"]:
                alines += [""] + gear.Talismans(reg).randomize(rng)
            print("\n".join(l for l in alines if l.startswith("#")))

        armor_variant_map: dict[int, tuple[int, ...]] = {}
        clone_names: dict[int, tuple[int, str]] = {}
        if v["loot_variants"] and v.get("armor_variants"):
            # Cloned rows are built from the final armour stats, before the manifest is written.  The
            # weapon ceilings are still the pristine snapshot taken before the weapon pass.
            av = armor_variants.ArmorVariants(reg, rng, v["armor_variants"], v["armor_variant_stats"],
                                              effects=v.get("armor_effects", False))
            armor_variant_map = av.variants
            clone_names = av.names
            alines += [""] + av.lines()
        # Armour rerolls its +0..+10 level on every pickup whenever loot-variants is on, even when no
        # weapon pass ran (wp is None) and even with no stat clones.  The weapon half still needs wp.
        if v["loot_variants"] and (wp is not None or armor_variant_map or v.get("armor_effects")):
            variants = loot_variants.Variants(
                reg, wp, ceilings=variant_ceilings,
                curve=v["loot_rarity"] if v["random_loot_levels"] else "common",
                armor_variants=armor_variant_map, ash_chance=v["ash_chance"])
            vlines = variants.lines()
            print("\n".join(l for l in vlines if l.startswith("#")))

        dlines: list[str] = []
        shuffle_kinds = (("goods", "random_goods_drops"), ("weapon", "random_weapon_drops"),
                         ("armor", "random_armor_drops"), ("talisman", "random_talisman_drops"),
                         ("ashes", "random_ashes_drops"))
        if any(v[key] for _kind, key in shuffle_kinds):
            say(phases.LOOT_SHUFFLE)
            dlines.append(f"# seed={seed}")
            for kind, key in shuffle_kinds:
                if not v[key]:
                    continue
                dlines += [""] + dropshuffle.shuffle(reg, rng, kind, v["armour_drop_sets"])
            print("\n".join(l for l in dlines if l.startswith("#")))

        llines: list[str] = []
        if loot_levels is not None:
            say(phases.LOOT_LEVELS)
            llines = [f"# seed={seed}"] + loot_levels.randomize(rng, v["loot_rarity"], v["loot_boss_bonus"],
                                                              v.get("loot_max_level"), v.get("zone_loot_levels", False))
            print("\n".join(l for l in llines if l.startswith("#")))

        wnames = None
        text_patches: list[tuple[Path, dict, dict]] = []
        if ((v["somber_infusable"] and not v["no_weapon_names"]) or v["rarity_labels"] or clone_names):
            say(phases.WEAPON_NAMES)
            given = list(v["weapon_names"] or ())
            if not given:
                # The input mod's own msg folder is the text the player actually loads next to that
                # regulation.bin.  Using it makes the names appear, and gives backup-and-replace the
                # exact archives to copy before they are overwritten.
                auto = sorted((Path(v["input"]).resolve().parent / "msg").glob(
                    f"*/{weapon_names.ARCHIVE}"))
                given = [str(p.parent) for p in auto]
            names_active = v["somber_infusable"] and not v["no_weapon_names"]
            name_trigger = "--weapon-names" if names_active else (
                "--rarity-labels" if v["rarity_labels"] else "--armor-variants")
            archives = (textarchives.expand_archives(name_trigger, given, weapon_names.ARCHIVE)
                        or [str(p) for p in weapon_names.shipped_archives()])
            if not archives:
                raise SystemExit(f"{name_trigger}: the shipped item text archives are missing: "
                                 f"{textarchives.MSG_DIR}/<language>/{weapon_names.ARCHIVE}. "
                                 + ("Put the msg folder from the Release zip next to the executable, "
                                    if getattr(sys, "frozen", False) else "Restore tools/msg/ from the repository, ")
                                  + ("or pass the path(s) of the game's msg/<language>/item_dlc02.msgbnd.dcx (or --no-weapon-names)."
                                     if names_active else
                                     "or pass the path(s) of the game's msg/<language>/item_dlc02.msgbnd.dcx."))
            if not given:
                for line in shipped_warning(name_trigger, [Path(a) for a in archives]):
                    print(line)
                    wlines.append(line)
            if v["somber_infusable"] and not v["no_weapon_names"]:
                wnames = weapon_names.WeaponNames(reg, archives)
                for src in wnames.archives:
                    archive_guard("--weapon-names", src, Path(v["output"]), v["dry_run"])
                for line in wnames.prepare():
                    print(line)
                    wlines.append(line)
                text_patches = wnames.patches
            if not text_patches:
                for src in archives:
                    archive_guard(name_trigger, Path(src), Path(v["output"]), v["dry_run"])
                text_patches = [(Path(src), {}, {}) for src in archives]
            if clone_names:
                named = 0
                for src, texts, anchor in text_patches:
                    named += rarity_labels.add_armor_clone_names(src, texts, anchor, clone_names)
                if named:
                    line = f"# armour variant names: {named} cloned ids named in ProtectorName.fmg"
                    print(line)
                    wlines.append(line)
            if v["rarity_labels"]:
                labels = rarity_labels.RarityLabels(reg, colour_whole_name=bool(v["rarity_color_names"]))
                for src, texts, _anchor in text_patches:
                    touched, total = labels.apply_to(src, texts)
                    line = (f"# rarity labels: {src}: {touched} names tagged from {total} rarity rows "
                            "(text tags, no colour code verified)")
                    print(line)
                    wlines.append(line)
        slines: list[str] = []
        if v["spells"] or spell_stats:
            say(phases.SPELLS)
            sp = spells.Spells(reg)
            slines.append(f"# seed={seed} mode={v['mode']} spells={len(sp.pool)} (sorceries + incantations in one pool)"
                          + (f" anim split ({v['split_anim']} signature)" if v["split_anim"] != "none" else ""))
            if v["spells"]:
                slines += sp.randomize_effects(rng, v["mode"], v["split_anim"] if v["split_anim"] != "none" else None)
            if spell_stats:
                slines += [""] + sp.random_stats(rng)
            print("\n".join(l for l in slines if l.startswith("#")))

        if v["random_flask_locations"]:
            say(phases.FLASK_LOCATIONS)
            flines = flasks.Flasks(reg).randomize(rng, v["flask_where"])
            print("\n".join(flines))
            report += "\n\n" + "\n".join(flines)

        starting = [k for k, on in (("bell", v["start_bell"]), ("lantern", v["start_lantern"])) if on]
        tlines: list[str] = []
        if starting:
            say(phases.STARTING_ITEMS)
            tlines = start_items.give(reg, starting)
            print("\n".join(tlines))
            report += "\n\n" + "\n".join(tlines)

        blines = boss_scale.apply(reg, rng, boss, orig, v.get("boss_hp_scale"), v.get("boss_rune_scale"),
                                  v.get("couple_runes_to_hp"))
        if blines:
            print("\n".join(blines))
            report += "\n\n" + "\n".join(blines)

        if v["random_enemy_hp"] or v["random_runes"]:      # a quick read on how the seed turned out
            env = balance.envelope(reg)
            print("\n".join(env))
            report += "\n\n" + "\n".join(env)

    finally:
        if quiet:
            sys.stdout = real_stdout
    if v["dry_run"] or v["simulate"]:
        if v["simulate"]:
            say(phases.LOOT_SIMULATION)
            print("\n".join(enemy_drops.sample(reg, rng, v["simulate"], v["enemy_drop_rolls"],
                                                   v["enemy_drop_chance"] or enemy_drops.DEFAULT_CHANCE,
                                                   v["enemy_drop_mode"])))
        say(phases.DONE)
        return 0
    out = Path(v["output"])
    out.parent.mkdir(parents=True, exist_ok=True)
    say(phases.COMPRESSING)
    try:
        size = reg.save(out, max_size=v["max_size"] or erreg.REGULATION_MAX_SIZE,
                        window_log=v["zstd_window"], codec=codec, level=oodle_level)
    except OSError as e:
        fail(f"cannot write {out}: {e.strerror or e}")
    except ValueError as e:
        fail(str(e))
    limit = reg.output_limit(v["max_size"] or erreg.REGULATION_MAX_SIZE)
    print(f"# wrote {out} ({codec}, {size} bytes, limit {limit}; {limit - size} bytes to spare)")
    # The manifest is content, not a report: --no-reports must not suppress it, because without it the
    # runtime mod has nothing to roll from.  It lands in the output folder; backup-and-replace then
    # follows the regulation into the mod folder via copy_content_to_input().
    if variants is not None:
        manifest = out.parent / loot_variants.MANIFEST_NAME
        # Bind the manifest to the bytes actually written, not to the in-memory table: a stale manifest
        # paired with a different regulation would hand out ids whose affinity rows do not exist.
        manifest_bytes = variants.write(manifest, bind=loot_variants.fingerprint(out.read_bytes()))
        note = (f"# loot variants: {manifest} ({manifest_bytes} bytes, {len(variants.entries)} weapons, "
                f"{len(variants.armor)} armour pieces); install the optional DLL with "
                "--install-runtime (or the GUI's Install DLL button) to reroll affinity, level and Ash "
                "on every weapon pickup and the reinforcement level on every armour pickup")
        print(note)
        vlines.append(note)
    # The shops manifest is content too: without it the periodic DLL has nothing to reroll from.
    if make_periodic:
        manifest = out.parent / shops.PERIODIC_MANIFEST
        lines = shops.periodic_manifest(reg, _kinds(v["shop_stock_kinds"]), data=out.read_bytes())
        manifest.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"# shops periodic: {manifest} ({len(lines)} records); install the optional DLL with "
              "--install-runtime --kind shops_periodic (or the GUI's Install shops DLL button)")
    # the patched text archives are content, not a report: they are always written
    if text_patches:
        for src, texts, anchor in text_patches:
            dst = out.parent / "msg" / src.parent.name / src.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            data, written = textarchives.patch_fmgs(src, texts, anchor)
            dst.write_bytes(data)
            note = (f"# weapon names: {dst} <- {src}: "
                    + ", ".join(f"{n} entries in {name}" for name, n in written.items())
                    + "; put the msg folder next to regulation.bin in the mod folder")
            print(note)
            wlines.append(note)
    if v["no_reports"]:
        print("# --no-reports: the report files were not written")
    else:
        def dump(name: str, lines, full: bool = False) -> None:
            """One report file.  With --brief-reports only the summary lines are kept, which is what
               makes drops.txt and hp.txt small enough to read.  mapping.txt is always kept in full:
               it is the one report you actually read item by item."""
            trim = v["brief_reports"] and not full
            body = [l for l in lines if l.startswith("#")] if trim else list(lines)
            out.with_name(name).write_text("\n".join(body) + "\n", encoding="utf-8")

        dump("mapping.txt", report.splitlines(), full=True)
        if wlines:
            dump("weapons.txt", wlines)
        if vlines:
            dump("variants.txt", vlines)
        if slines:
            dump("spells.txt", slines)
        if elines:
            dump("drops.txt", elines)
        if glines:
            dump("ashes.txt", glines)
        if alines:
            dump("gear.txt", alines)
        if llines:
            dump("loot.txt", llines)
        if hlines:
            dump("hp.txt", hlines)
        if tlines:
            dump("start.txt", tlines)
        if qlines:
            dump("goods.txt", qlines)
        if nglines:
            dump("goods_gaps.txt", nglines)
        if shop_lines:
            dump("shops.txt", shop_lines)
        if dlines:
            dump("loot-shuffle.txt", dlines)
        if rlines:
            dump("runes.txt", rlines)
    print(f"\nwritten: {out}  (seed={seed}"
          + ("" if v["no_reports"] else
             f", mapping: {out.with_name('mapping.txt')}"
             + (f", weapons: {out.with_name('weapons.txt')}" if wlines else "")
             + (f", loot variants: {out.with_name('variants.txt')}" if vlines else "")
             + (f", gear: {out.with_name('gear.txt')}" if alines else "")
             + (f", ashes: {out.with_name('ashes.txt')}" if glines else "")
             + (f", stack sizes: {out.with_name('goods.txt')}" if qlines else "")
              + (f", shops: {out.with_name('shops.txt')}" if shop_lines else "")
              + (f", loot shuffle: {out.with_name('loot-shuffle.txt')}" if dlines else "")
             + (f", loot levels: {out.with_name('loot.txt')}" if llines else "")
             + (f", spells: {out.with_name('spells.txt')}" if slines else "")
             + (f", enemy drops: {out.with_name('drops.txt')}" if elines else "")
             + (f", enemy hp: {out.with_name('hp.txt')}" if hlines else "")
             + (f", runes: {out.with_name('runes.txt')}" if rlines else "")) + ")")
    content_names = tuple(name for present, name in (
        (variants is not None, loot_variants.MANIFEST_NAME),
        (make_periodic, shops.PERIODIC_MANIFEST),
    ) if present)
    if v["backup_replace"] and not v["dry_run"]:
        import backup
        # --weapon-names is the option the window and the automatic path actually use; --archives is
        # the legacy command-line folder and is usually empty.  Falling back to the input mod's own
        # msg folder is what makes the backup cover the text the run is about to replace.
        given = [str(a) for a in (wnames.archives if wnames is not None else (v["archives"] or ()))]
        # Never copy or replace the archives shipped with the program: they are this tool's own files,
        # not the player's.  If the run used them, the input mod's msg folder is still the text the game
        # will load, so that is what auto-detection finds.
        given = [a for a in given
                 if textarchives.MSG_DIR.resolve() not in Path(a).resolve().parents]
        archs = backup.detected_archives(Path(v["input"]), given)
        bdir = backup.backup_and_replace(Path(v["input"]), out, archs)
        if bdir is not None:
            copied = [p for p in bdir.iterdir() if p.name != backup.MANIFEST]
            print(f"# backup and replace: {len(copied)} file(s) copied to {bdir}: "
                  + ", ".join(p.name for p in sorted(copied)))
            print(f"# backup and replace: then replaced {v['input']}"
                  + (f" and {len(archs)} msg archive(s)" if archs else "")
                  + "; use the backup folder to undo")
            copied_content = copy_content_to_input(out, Path(v["input"]), content_names)
            if copied_content:
                print("# runtime content next to the replaced regulation.bin: "
                      + ", ".join(copied_content)
                      + "; restart the game so the installed DLL reads it")
        else:
            print("# backup and replace: input file not found, nothing was backed up")
            for line in manifest_copy_hint(out, Path(v["input"]), content_names):
                print(line)
    else:
        for line in manifest_copy_hint(out, Path(v["input"]), content_names):
            print(line)
    # If the owner told us where the Mod Engine dll/offline folder is, drop the manifests straight next
    # to the installed DLL too: the DLL reads them from beside itself, so this makes the run work
    # without a manual copy even when Backup and replace is off.
    mod_loader = getattr(args, "mod_loader", None)
    if mod_loader and content_names and not v["dry_run"]:
        copied_to_loader = copy_content_to(Path(mod_loader), out.parent, content_names)
        if copied_to_loader:
            print("# runtime content next to the installed DLL in " + str(mod_loader) + ": "
                  + ", ".join(copied_to_loader) + "; restart the game so the DLL reads it")
    say(phases.DONE)
    return 0


if __name__ == "__main__":
    sys.exit(main())
