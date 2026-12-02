"""The randomizer window.

Everything the window shows comes from options.OPTIONS: the label, the hover text, the default and
which options depend on which.  A tooltip therefore cannot disagree with the flag it describes, and a
new option appears in the command line and in the window by being added once.

Layout rules (these are what the old window got wrong):

  * the options live in a scrollable page; the progress bar, the command line, the log and the action
    bar are packed at the bottom and never scroll, so no button can end up behind the taskbar;
  * labels wrap instead of being cut off, controls stretch instead of overlapping;
  * every option is indented under the switch it depends on, so the hierarchy is visible;
  * every control explains itself on hover, immediately and for as long as the pointer stays;
  * the window remembers its size, open sections, last paths and every option value.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import time
import tkinter as tk
import traceback
from dataclasses import replace
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import backup  # noqa: E402
import i18n  # noqa: E402
import install_runtime  # noqa: E402
import oodle  # noqa: E402
import options  # noqa: E402
import phases  # noqa: E402
import presets  # noqa: E402
import version  # noqa: E402

from ui import theme  # noqa: E402
from ui.lootdialog import LootDialog, QueueWriter  # noqa: E402
from ui.widgets import (  # noqa: E402
    INDENT,
    PAD,
    NavItem,
    ScrollFrame,
    Tooltip,
    check_row,
    groups_row,
    label_at,
    path_row,
    value_row,
)

HERE = Path(__file__).resolve().parent.parent
CONFIG = ((Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else HERE) / "settings.json")
RECENT_MAX = 8
MIN_SIZE = (1180, 540)
NAV_WIDTH = 244             # the left-hand section list
CMD_MAX = 170               # command preview length before the ellipsis
OUTPUTS_MAX = 24            # remembered input->output pairs
STATUS_CHARS = 34           # fixed-width status line; long messages keep their full text in the hover tip
PATH_KEYS = ("input", "output", "oodle_dll", "archives")

# The passes in the order randomize.py runs them.  phases.py is the single source both the engine and
# this window read, so the bar cannot drift from the run (check_packs.py enforces it too).
PHASES = list(phases.PHASES)
SECTION_TIPS = {
    "files": "Input, output, backup, text archives, seed and compression.",
    "loot": "All the loot in one place: what enemies drop and how often, how good a dropped weapon "
            "is, and where each kind of item can be found.",
    "prices": "What shops stock, what they charge and what they pay you.",
    "drops": "Enemy health and runes, plus optional boss multipliers.",
    "weapons": "Affinities, movesets, default skills and stat rolls, for every weapon row.",
    "weapon_effects": "Chaotic Weapon Effects: the on-hit bundles, the held-effect bundles, the "
                      "statuses a weapon really causes, and whether the chaos applies to loot only.",
    "gems": "What an Ash of War does when it is mounted: its skill and its on-hit effects.",
    "gear": "Armour pieces and talismans. Whole columns / rows are shuffled, never invented; stat "
            "variants clone existing rows with the same appearance and need Different stats on every "
            "pickup.",
    "goods": "What a consumable does, how many a pickup gives, and how long a buff lasts.",
    "spells": "What a sorcery or incantation does, and what it costs.",
    "world": "Where the two flasks are, and what you start with.",
    "advanced": "Settings that only matter for unusual setups.",
}


def load_config() -> dict:
    """Read settings.json, dropping fields with the wrong shape instead of crashing the window.

    A half-written or hand-edited settings file used to take the whole GUI down at startup: __init__
    called `.get()` on `recent` and `values` without checking they were still dicts.
    """
    try:
        got = json.loads(Path(CONFIG).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(got, dict):
        return {}
    for key in ("values", "outputs", "sections"):
        if not isinstance(got.get(key), dict):
            got.pop(key, None)
    own = got.get("my_presets")
    if isinstance(own, dict):
        got["my_presets"] = {name: value for name, value in own.items() if isinstance(value, dict)}
    else:
        got.pop("my_presets", None)
    recent = got.get("recent")
    if not isinstance(recent, dict):
        got.pop("recent", None)
    else:
        for key in PATH_KEYS:
            entries = recent.get(key)
            if isinstance(entries, list):
                recent[key] = [str(item) for item in entries if isinstance(item, str)]
            else:
                recent.pop(key, None)
    return got


def save_config(cfg: dict) -> bool:
    """Write the window state; returns False when the disk refuses it so the caller can say so."""
    try:
        Path(CONFIG).write_text(json.dumps(cfg, indent=1, ensure_ascii=False), encoding="utf-8")
        return True
    except OSError:
        return False


def migrate_saved(values: dict) -> dict:
    """Carry a saved config or preset from before --enemy-drop-mode into the current meaning.

    Ticking Randomize enemy drops used to mean rewriting the vanilla rows.  A saved value with no
    mode must keep that meaning instead of inheriting the new additive default, which would append
    another set of dice on the next run and depend on whatever the combobox happened to hold.
    """
    out = dict(values)
    if "enemy_drop_mode" not in out and out.get("random_enemy_drops"):
        out["enemy_drop_mode"] = "replace"
    return out


def preset_text(key: str, value: object) -> str:
    """The widget form of a validated value, so a saved preset can be applied again.

    validate() turns numeric pairs into tuples, stat groups into lists and paths into tuples of
    strings.  str() on those produced "(0.8, 1.2)", which _as_float_pair rejected on the next run;
    the separator also has to match the row (semicolon for paths, comma for pairs and groups).
    """
    if value is None:
        return ""
    if isinstance(value, (tuple, list)):
        separator = ";" if options.BY_KEY[key].kind == "paths" else ","
        return separator.join(str(x) for x in value)
    return str(value)


class _Page:
    """The right-hand page for one section: a body frame plus a row counter.

    It stands in for the old collapsible Section so `_add_option` can keep using
    `page.body` and `page.next_row()` unchanged; the two-pane shell just packs the
    selected page and forgets the rest.
    """

    def __init__(self, body: ttk.Frame) -> None:
        self.body = body
        self._row = 0

    def next_row(self) -> int:
        row = self._row
        self._row += 1
        return row


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.cfg = load_config()
        self.fonts = theme.init(root)
        self.queue: queue.Queue = queue.Queue()
        self.running = False
        self.syncing = False
        self._choice_guard = False
        self.ready = False
        self.vars: dict[str, tk.Variable] = {}
        self.widgets: dict[str, list] = {}
        self.kinds: dict[str, list[str]] = {}
        self.pages: dict[str, ttk.Frame] = {}       # one right-hand page per section
        self._page_objs: dict[str, _Page] = {}
        self.nav_buttons: dict[str, NavItem] = {}
        self._group_opts: dict[str, list] = {}
        self.cur: str | None = None
        self._row_widgets: dict[str, list] = {}     # every widget in an option's row, for the Find filter
        self.recent: dict[str, list[str]] = {k: list(self.cfg.get("recent", {}).get(k, [])) for k in PATH_KEYS}
        self.saved: dict = migrate_saved(self.cfg.get("values", {}))
        self.my_presets: dict[str, dict] = dict(self.cfg.get("my_presets") or {})
        saved_lang = self.cfg.get("lang")
        # the window opens in the language you last chose (English on a fresh install); --lang overrides it
        self.lang = saved_lang if saved_lang in {code for code, _ in i18n.LANGUAGES} else "en"
        self.sim_busy = False
        self.outputs: dict[str, str] = dict(self.cfg.get("outputs") or {})
        self._last_input = ""
        self._t0 = 0.0
        self._save_job = None
        self._failed = False
        # One simulator at a time.  The dialog is non-modal, so without this handle a second click on
        # "Loot simulator" opened a second dialog; both workers then fought over the global sys.stdout.
        self._loot: LootDialog | None = None

        root.title("Elden Ring Super Randomizer")
        root.minsize(*MIN_SIZE)
        self._geometry()
        self._make_vars()
        self._build()
        self._restore_sections()
        root.protocol("WM_DELETE_WINDOW", self._close)
        self.root.after(100, self._poll)
        self.ready = True
        self._refresh(save=False)

    # ------------------------------------------------------------------ state
    def _geometry(self) -> None:
        geo = self.cfg.get("geometry")
        if isinstance(geo, str) and geo.strip():
            try:
                self.root.geometry(geo)
                return
            except tk.TclError:
                pass
        sw, sh = self.root.winfo_screenwidth(), self.root.winfo_screenheight()
        w, h = min(1400, int(sw * 0.92)), min(860, int(sh * 0.84))
        self.root.geometry(f"{w}x{h}+{max(0, (sw - w) // 2)}+{max(0, (sh - h) // 2 - 24)}")

    def _make_vars(self) -> None:
        for o in options.OPTIONS:
            if o.key in ("weapon_names", "no_weapon_names"):
                continue
            if o.kind == "bool":
                self.vars[o.key] = tk.BooleanVar(value=bool(self._saved(o.key, o.default)))
            else:
                self.vars[o.key] = tk.StringVar(value=str(self._saved(o.key, o.default) or ""))
        on = self.saved.get("weapon_names_on")
        self.vars["weapon_names_on"] = tk.BooleanVar(value=True if on is None else bool(on))

    def _saved(self, key: str, default) -> object:
        got = self.saved.get(key)
        if got is None:
            return default
        if got == "" and default not in (None, ""):
            return default
        return got

    def values(self) -> dict:
        """What the window currently says, in the shape options.validate() takes."""
        out: dict = {}
        for o in options.OPTIONS:
            if o.key == "no_weapon_names":
                out[o.key] = not bool(self.vars["weapon_names_on"].get())
            elif o.key == "weapon_names":
                out[o.key] = ()
            elif o.key in self.vars:
                out[o.key] = self.vars[o.key].get()
            else:
                out[o.key] = o.default
        # a relative output lands in the program folder, so the randomized/ folder is always
        # next to the program - clear and easy to find
        out_path = (out.get("output") or "").strip()
        if out_path and not Path(out_path).is_absolute():
            out["output"] = str(backup.program_dir() / out_path)
        return out

    # ------------------------------------------------------------------ language
    def t(self, key: str, fallback: str) -> str:
        """The window's text for `key` in the selected language, or the English fallback."""
        return i18n.get(self.lang, key, fallback)

    def _tr_opt(self, o: options.Opt) -> options.Opt:
        """A copy of the option with its label and tooltip in the selected language."""
        label = self.t(f"opt:{o.key}:label", o.label)
        tip = self.t(f"opt:{o.key}:tip", o.tip)
        if label == o.label and tip == o.tip:
            return o
        return replace(o, label=label, tip=tip)

    def _change_language(self, _event=None) -> None:
        if self.running:
            self.lang_var.set(i18n.name_of(self.lang))
            return
        code = "en"
        for key, label in i18n.LANGUAGES:
            if label == self.lang_var.get():
                code = key
                break
        self.set_language(code)

    def set_language(self, code: str) -> None:
        """Rebuild the window in another language.  The options keep their values."""
        if code == self.lang:
            return
        values = self.values()
        for child in self.root.winfo_children():
            child.destroy()
        self.vars, self.widgets, self.kinds = {}, {}, {}
        self.pages, self._page_objs, self.nav_buttons = {}, {}, {}
        self._group_opts = {}
        self.cur = None
        self._row_widgets = {}
        self._choice_guard = False
        self.lang = code
        self._make_vars()
        for key, raw_value in values.items():
            var = self.vars.get(key)
            value = raw_value
            if var is None and key == "no_weapon_names":
                # values() emits the inverse flag name (no_weapon_names); the rebuilt window tracks it
                # as weapon_names_on, so map it back or the toggle silently resets on a language change
                var = self.vars.get("weapon_names_on")
                value = not bool(raw_value)
            if var is None:
                continue
            if isinstance(var, tk.BooleanVar):
                var.set(bool(value))
            else:
                var.set("" if value is None else str(value))
        self._build()
        self._restore_sections()
        self.ready = True
        self._refresh(save=False)
        self.cfg["lang"] = code
        self._save(now=True)              # remember the choice for next time

    # ------------------------------------------------------------------ layout
    def _build(self) -> None:
        top = ttk.Frame(self.root, style="Bar.TFrame")
        top.pack(fill="x", side="top")
        ttk.Label(top, text=self.t("ui:title", "Elden Ring Super Randomizer"), style="Title.TLabel").pack(
            side="left", padx=(PAD, 8), pady=6)
        ttk.Label(top, text=f"v{version.__version__}", style="Muted.TLabel").pack(side="left", padx=(0, 8))
        self.preset_var = tk.StringVar(value=self.cfg.get("preset") or self.t("ui:presets", "Presets"))
        self.preset_box = ttk.Combobox(top, textvariable=self.preset_var, values=self._preset_labels(),
                                       state="readonly", width=17)
        self.preset_box.pack(side="left", padx=(0, 4))
        self.preset_box.bind("<<ComboboxSelected>>", self._apply_preset)
        Tooltip(self.preset_box, self.t("ui:tip_presets",
                                        "Load a whole set of options in one pick, then change anything you like. "
                                        "The window shows what the preset switched on."))
        self.save_preset_btn = ttk.Button(top, text=self.t("ui:save_preset", "Save preset"), style="Small.TButton",
                                          command=self._save_preset)
        self.save_preset_btn.pack(side="left", padx=4)
        Tooltip(self.save_preset_btn, self.t("ui:tip_save_preset",
                                             "Save the current options as a named bundle. It joins the "
                                             "built-in presets in the dropdown."))
        self.delete_preset_btn = ttk.Button(top, text=self.t("ui:delete", "Delete"), style="Small.TButton",
                                            command=self._delete_preset, state="disabled")
        self.delete_preset_btn.pack(side="left", padx=4)
        Tooltip(self.delete_preset_btn, self.t("ui:tip_delete",
                                               "Delete your selected bundle. Built-in presets cannot be "
                                               "deleted."))
        self.lang_var = tk.StringVar(value=i18n.name_of(self.lang))
        # "Aa" is the one language mark that renders in every font: the globe emoji is not in Segoe UI and
        # shows up as an empty box on this system (checked: same width as a missing glyph).
        ttk.Label(top, text="Aa", style="Muted.TLabel").pack(side="right", padx=(0, 3))
        self.lang_box = ttk.Combobox(top, textvariable=self.lang_var, state="readonly", width=13,
                                     values=[label for _code, label in i18n.LANGUAGES])
        self.lang_box.pack(side="right", padx=(0, PAD))
        self.lang_box.bind("<<ComboboxSelected>>", self._change_language)
        Tooltip(self.lang_box, self.t("ui:tip_lang", "Changes the window's language only; the reports and the "
                                                       "game text stay in English. The choice is remembered "
                                                       "for next time."))
        self.log_btn = ttk.Button(top, text=self.t("ui:log", "Log"), style="Small.TButton",
                                  command=self._toggle_log)
        self.log_btn.pack(side="right", padx=4)
        Tooltip(self.log_btn, self.t("ui:tip_log", "Show or hide the log of the last run. The status line "
                                                        "and progress bar work either way."))
        copy_log_btn = ttk.Button(top, text=self.t("ui:copy_log", "Copy log"), style="Small.TButton",
                                  command=self._copy_log)
        copy_log_btn.pack(side="right", padx=4)
        Tooltip(copy_log_btn, self.t("ui:tip_copy_log", "Copy everything the last run printed, ready to paste "
                                                       "into a bug report."))
        reset_btn = ttk.Button(top, text=self.t("ui:reset", "Reset all"), style="Small.TButton",
                               command=self._reset)
        reset_btn.pack(side="right", padx=(4, PAD))
        Tooltip(reset_btn, self.t("ui:tip_reset", "Put every option back to its default. The paths you "
                                                       "used recently are kept."))
        about_btn = ttk.Button(top, text=self.t("ui:about", "About"), style="Small.TButton",
                               command=self._show_about)
        about_btn.pack(side="right", padx=4)
        Tooltip(about_btn, self.t("ui:tip_about", "Version, credits, and the GitHub links."))

        # Main split: a fixed-width section list on the left, the selected section on the
        # right.  The right side scrolls; the left list scrolls on its own.
        main = ttk.Frame(self.root, style="TFrame")
        main.pack(fill="both", expand=True, side="top")
        self._build_nav(main)
        content = ScrollFrame(main)
        content.pack(side="left", fill="both", expand=True)
        self.content = content

        # bottom block: a thin progress line, the command, then status + buttons.  Nothing here scrolls,
        # so no button can end up behind the taskbar; the log is a toggle so it costs no height by default.
        foot = ttk.Frame(self.root, style="Bar.TFrame")
        foot.pack(fill="x", side="bottom")
        self.foot = foot
        self.progress = ttk.Progressbar(foot, style="Hint.Horizontal.TProgressbar", maximum=100)
        self.progress.pack(fill="x", side="top")

        cmd_bar = ttk.Frame(foot, style="Bar.TFrame")
        cmd_bar.pack(fill="x", side="top")
        cmd_bar.columnconfigure(0, weight=1)
        self.cmd_var = tk.StringVar(value="")
        self.cmd = ttk.Label(cmd_bar, textvariable=self.cmd_var, style="Mono.TLabel", anchor="w")
        self.cmd.grid(row=0, column=0, sticky="ew", padx=(PAD, 6), pady=(3, 0))
        self.cmd.bind("<Button-1>", self._copy_command)
        Tooltip(self.cmd, self.t("ui:tip_command", "The command line this window will run. Click it to copy."))

        # Two rows: the status line on its own row above the buttons, so a long message can never push
        # the buttons off the edge; the buttons get the full width on the row below.  Tools sit left,
        # the run buttons are pinned right, and the middle stretches - the run buttons never move.
        actions = ttk.Frame(foot, style="Bar.TFrame")
        actions.pack(fill="x", side="top")
        actions.columnconfigure(0, weight=1)
        statusbar = ttk.Frame(actions, style="Bar.TFrame")
        statusbar.grid(row=0, column=0, sticky="ew", padx=(PAD, PAD), pady=(5, 0))
        statusbar.columnconfigure(0, weight=1)
        self.status = tk.StringVar(value=self.t("ui:ready", "ready"))
        self.status_label = ttk.Label(statusbar, textvariable=self.status, style="Muted.TLabel",
                                      anchor="w", width=STATUS_CHARS)
        self.status_label.grid(row=0, column=0, sticky="w")
        self._status_tip = Tooltip(self.status_label, self.t("ui:ready", "ready"))
        self.clock = tk.StringVar(value="")
        ttk.Label(statusbar, textvariable=self.clock, style="Muted.TLabel").grid(
            row=0, column=1, sticky="e", padx=(8, 0))
        self.active_var = tk.StringVar(value="")
        ttk.Label(statusbar, textvariable=self.active_var, style="Active.TLabel").grid(
            row=0, column=2, sticky="e", padx=(12, 0))
        buttonbar = ttk.Frame(actions, style="Bar.TFrame")
        buttonbar.grid(row=1, column=0, sticky="ew", padx=(PAD, PAD), pady=5)
        buttonbar.columnconfigure(0, weight=1)
        tools = ttk.Frame(buttonbar, style="Bar.TFrame")
        tools.grid(row=0, column=0, sticky="w")
        runbar = ttk.Frame(buttonbar, style="Bar.TFrame")
        runbar.grid(row=0, column=1, sticky="e", padx=(6, 0))
        self.open_btn = ttk.Button(tools, text=self.t("ui:open_output", "Open output folder"),
                                   style="TButton", command=self._open_output)
        self.open_btn.pack(side="left", padx=(0, 8))
        Tooltip(self.open_btn, self.t("ui:tip_open_output", "Open the folder the new regulation.bin is written to."))
        self.backup_btn = ttk.Button(tools, text=self.t("ui:backup", "Backup"), style="TButton",
                                     command=self._backup_now)
        self.backup_btn.pack(side="left", padx=(0, 8))
        Tooltip(self.backup_btn, self.t("ui:tip_backup", "Copy your input regulation.bin and msg archives into a "
                                                         "timestamped folder under backups/ beside the program. "
                                                         "Runs nothing."))
        self.revert_btn = ttk.Button(tools, text=self.t("ui:revert", "Revert"), style="TButton",
                                     command=self._revert)
        self.revert_btn.pack(side="left", padx=(0, 8))
        Tooltip(self.revert_btn, self.t("ui:tip_revert", "Restore the latest backup, putting your original "
                                                         "regulation.bin and msg archives back where they were."))

        self.rollback_btn = ttk.Button(tools, text=self.t("ui:rollback", "Rollback"), style="TButton",
                                       command=self._rollback)
        self.rollback_btn.pack(side="left", padx=(0, 8))
        Tooltip(self.rollback_btn, self.t("ui:tip_rollback", "Pick any saved backup and restore every file in "
                                                              "it: regulation.bin and the whole msg folder."))

        self.install_btn = ttk.Button(tools, text=self.t("ui:install_dll", "Install DLL"), style="TButton",
                                      command=self._install_dll)
        self.install_btn.pack(side="left", padx=(0, 8))
        Tooltip(self.install_btn, self.t("ui:tip_install_dll", "Copy the optional loot-variants DLL into the "
                                                                "Mod Engine dll/offline folder so pickups can be "
                                                                "rerolled at runtime. The folder is detected "
                                                                "automatically and the choice is remembered; use "
                                                                "Browse to pick another. It writes no game data. The "
                                                                "DLL needs loot_variants.txt beside it or beside "
                                                                "regulation.bin (the next run copies it there) and "
                                                                "checks a fingerprint bind; its give-call patterns "
                                                                "are verified on game 1.16.1 with 1.17.1 table "
                                                                "layouts, so re-run the AOB verifier and rebuild "
                                                                "after a game update."))

        self.install_shops_btn = ttk.Button(tools, text=self.t("ui:install_shops_dll", "Install shops DLL"),
                                            style="TButton", command=lambda: self._install_dll("shops_periodic"))
        self.install_shops_btn.pack(side="left", padx=(0, 8))
        Tooltip(self.install_shops_btn,
                self.t("ui:tip_install_shops_dll", "Copy the optional shops-periodic DLL into the Mod Engine "
                                                   "dll/offline folder. shops_periodic.txt must sit next to "
                                                   "regulation.bin; the ini sets the reroll interval and the "
                                                   "verified row geometry. Its bind line is printed but not "
                                                   "enforced, so a stale manifest can still tick - delete it "
                                                   "when you change regulation.bin."))

        # Right-hand buttons are packed right-to-left so Randomize stays the rightmost control.  They sit
        # on their own row below the status line, so a long status message can never displace them.
        self.run_btn = ttk.Button(runbar, text=self.t("ui:randomize", "Randomize"), style="Run.TButton",
                                  command=lambda: self._run("run"))
        self.run_btn.pack(side="right")
        self.repack_btn = ttk.Button(runbar, text=self.t("ui:repack", "Repack only"), style="TButton",
                                     command=lambda: self._run("repack"))
        self.repack_btn.pack(side="right", padx=6)
        self.sim_btn = ttk.Button(runbar, text=self.t("ui:sim", "Loot simulator"), style="TButton",
                                  command=self._loot_dialog)
        self.sim_btn.pack(side="right", padx=6)
        Tooltip(self.sim_btn, self.t("ui:tip_sim", "Open the loot simulator to run the current settings in "
                                                    "memory and read the full log: simulate N random kills, or "
                                                    "preview every pass and print the whole summary. Writes no "
                                                    "file."))
        Tooltip(self.repack_btn, self.t("ui:tip_repack", "Rewrite the input unchanged. Repairs a "
                                                        "regulation.bin another tool wrote in a form the "
                                                        "game rejects."))
        Tooltip(self.run_btn, self.t("ui:tip_run", "Rewrite regulation.bin with every option switched on."))

        self.log = tk.Text(self.root, height=12, wrap="none", background=theme.PANEL, foreground=theme.FG,
                           insertbackground=theme.FG, relief="flat", borderwidth=0,
                           font=self.fonts["mono"], state="disabled")
        self.log.tag_configure("head", foreground=theme.ACCENT)
        self.log.tag_configure("error", foreground=theme.ERR)
        if self.cfg.get("log_open"):
            self.log.pack(fill="x", side="bottom", before=foot)
            self.log_btn.configure(text=self.t("ui:hide_log", "Hide log"))

        # Build one page per section into the right-hand scroll body; only the selected
        # page is packed (see _show_section).
        for key, title in options.GROUPS:
            opts = [o for o in options.OPTIONS if o.group == key and o.gui]
            if not opts:
                continue
            self._group_opts[key] = opts
            page = ttk.Frame(self.content.body, style="TFrame")
            page.columnconfigure(0, weight=1)
            self._build_page_header(page, key, title)
            body = ttk.Frame(page, style="TFrame")
            body.columnconfigure(1, weight=1)
            body.pack(fill="x", padx=(PAD, PAD), pady=(4, 8))
            pg = _Page(body)
            self.pages[key] = page
            self._page_objs[key] = pg
            for o in opts:
                before = pg._row
                self._add_option(pg, o)
                if pg._row > before:                       # an option that was actually placed
                    self._row_widgets[o.key] = body.grid_slaves(row=before)

        self.hint = ttk.Label(self.content.body, style="Warn.TLabel", text="", wraplength=780, justify="left")
        self.hint.pack(fill="x", padx=(PAD, PAD), pady=(2, 8))
        self._update_hints()
        self._add_preset_tools()

    def _build_nav(self, main: ttk.Frame) -> None:
        """The left column: a Find box, then one clickable row per section with a live count."""
        nav = ttk.Frame(main, style="Bar.TFrame", width=NAV_WIDTH)
        nav.pack(side="left", fill="y")
        nav.pack_propagate(False)
        findwrap = ttk.Frame(nav, style="Bar.TFrame")
        findwrap.pack(fill="x", padx=(10, 10), pady=(10, 4))
        self.filter_var = tk.StringVar(value="")
        find_entry = ttk.Entry(findwrap, textvariable=self.filter_var)
        find_entry.pack(fill="x")
        find_entry.bind("<KeyRelease>", self._on_filter)
        Tooltip(find_entry, self.t("ui:tip_find_box", "Hide every option whose name or text does not match. "
                                                       "Clear the box to show everything again."))
        self.root.bind("<Control-f>", lambda _event: find_entry.focus_set())
        self.filter_count = ttk.Label(findwrap, text="", style="Muted.TLabel")
        self.filter_count.pack(anchor="w", pady=(4, 0))
        self._nav_counts: dict[str, tk.StringVar] = {}
        # A plain frame, not a ScrollFrame: a second ScrollFrame on the same toplevel unbinds the
        # first one's wheel handler, which would leave this list unscrollable.  Twelve rows fit the
        # minimum window height, so no scroll is needed here.
        listing = ttk.Frame(nav, style="Bar.TFrame")
        listing.pack(fill="both", expand=True)
        for key, title in options.GROUPS:
            opts = [o for o in options.OPTIONS if o.group == key and o.gui]
            if not opts:
                continue
            count = tk.StringVar(value="0")
            self._nav_counts[key] = count
            item = NavItem(listing, self.t(f"ui:sec:{key}", title), count,
                           lambda k=key: self._show_section(k))
            item.pack(fill="x", pady=1)
            self.nav_buttons[key] = item

    def _build_page_header(self, page: ttk.Frame, key: str, title: str) -> None:
        """Title, one line of explanation, and the per-section bulk buttons."""
        head = ttk.Frame(page, style="TFrame")
        head.pack(fill="x", padx=(PAD, PAD), pady=(10, 0))
        ttk.Label(head, text=self.t(f"ui:sec:{key}", title), style="Title.TLabel").pack(anchor="w")
        tip = self.t(f"ui:sec_tip:{key}", SECTION_TIPS.get(key, ""))
        if tip:
            ttk.Label(head, text=tip, style="Muted.TLabel", wraplength=760, justify="left").pack(
                anchor="w", pady=(2, 0))
        ttk.Separator(head, orient="horizontal").pack(fill="x", pady=(8, 0))

    def _show_section(self, key: str, apply_filter: bool = True) -> None:
        """Pack the chosen page into the right pane and mark its nav row active."""
        page = self.pages.get(key)
        if page is None:
            return
        self.cur = key
        anchor = getattr(self, "hint", None)
        for other_key, other in self.pages.items():
            if other_key == key:
                if anchor is not None:
                    other.pack(fill="x", before=anchor)
                else:
                    other.pack(fill="x")
            else:
                other.pack_forget()
        for other_key, button in self.nav_buttons.items():
            button.set_active(other_key == key)
        self.cfg["last_section"] = key
        if apply_filter:
            self._apply_filter(self.filter_var.get())

    def _add_preset_tools(self) -> None:
        """Export / import your own bundles as a JSON file, in the Advanced section."""
        pg = self._page_objs.get("advanced")
        if pg is None:
            return
        row = pg.next_row()
        label_at(pg.body, row, self.t("ui:your_presets", "Your presets"),
                 self.t("ui:tip_your_presets", "Save your own bundles to a file and load them back."), padx=PAD)
        bar = ttk.Frame(pg.body, style="TFrame")
        bar.grid(row=row, column=1, sticky="w", padx=PAD, pady=2)
        export = ttk.Button(bar, text=self.t("ui:export", "Export"), style="Small.TButton",
                            command=self._export_presets)
        export.pack(side="left")
        Tooltip(export, self.t("ui:tip_export", "Write your own presets to a JSON file you can keep or "
                                              "share."))
        imp = ttk.Button(bar, text=self.t("ui:import", "Import"), style="Small.TButton",
                         command=self._import_presets)
        imp.pack(side="left", padx=(6, 0))
        Tooltip(imp, self.t("ui:tip_import", "Load presets from a JSON file. Presets with the same name "
                                           "are replaced."))

    def _indent(self, o: options.Opt) -> int:
        return INDENT if o.needs else 0

    def _add_option(self, pg: _Page, o: options.Opt) -> None:
        if o.key == "weapon_names":
            return                                   # the path itself is the archives field under Files
        o = self._tr_opt(o)
        row = pg.next_row()
        pad = self._indent(o)

        if o.kind == "bool":
            key = "weapon_names_on" if o.key == "no_weapon_names" else o.key
            label = (self.t("opt:no_weapon_names:label", "Name the new affinity rows")
                     if o.key == "no_weapon_names" else o.label)
            tip = o.tip
            if o.key == "no_weapon_names":
                tip = self.t(
                    "opt:no_weapon_names:tip",
                    "Write a name and a description for every affinity row the somber patch adds, into the "
                    "item text archive (item_dlc02.msgbnd.dcx) of the languages given under Files. Leave "
                    "this off and those rows show a placeholder name in game.")
            cb = check_row(pg.body, row, label, self.vars[key], tip,
                           on_change=(lambda: self._macro(o)) if o.expands else self._changed,
                           padx=pad)
            self.widgets[o.key] = [cb]
            self.kinds[o.key] = ["bool"]
            return

        if o.key == "stamina_rate":                     # two numbers, one row
            label_at(pg.body, row, o.label, o.tip, pad)
            lo, hi = self._pair()
            self.vars[o.key + "_lo"], self.vars[o.key + "_hi"] = lo, hi
            e1 = ttk.Entry(pg.body, textvariable=lo, width=7)
            e2 = ttk.Entry(pg.body, textvariable=hi, width=7)
            e1.grid(row=row, column=1, sticky="w", padx=pad)
            ttk.Label(pg.body, text=self.t("ui:to", "to"), style="Muted.TLabel").grid(row=row, column=1, sticky="w",
                                                                      padx=(pad + 64, 0))
            e2.grid(row=row, column=1, sticky="w", padx=(pad + 90, 0))
            for w in (e1, e2):
                Tooltip(w, o.tip)
            lo.trace_add("write", lambda *_: self._sync_pair(o.key))
            hi.trace_add("write", lambda *_: self._sync_pair(o.key))
            self.widgets[o.key] = [e1, e2]
            self.kinds[o.key] = ["entry", "entry"]
            return

        if o.key in ("input", "output", "oodle_dll", "archives"):
            self.vars[o.key] = tk.StringVar(value=self._path_value(o.key, o.default))
            find = self.t("dlg:title_find", "Find")
            extra = {
                "input": (find, self._find_input,
                          self.t("ui:tip_find_input", "Search this machine for regulation.bin (Steam "
                                                        "library, the usual Games folders, mod folders) and "
                                                        "fill the field with the first hit.")),
                "oodle_dll": (find, self._find_dll,
                              self.t("ui:tip_find_dll", "Search the game and mod folders for "
                                                         "oo2core_6_win64.dll and fill the field with "
                                                         "the first hit.")),
                "archives": (find, self._find_archives,
                             self.t("ui:tip_find_archives", "Search for a msg folder that holds "
                                                            "item_dlc02.msgbnd.dcx and fill the field "
                                                            "with the first hit.")),
            }.get(o.key)
            widgets = path_row(pg.body, row, o, self.vars[o.key], self.recent.get(o.key, []),
                               self._browser(o.key), on_change=self._changed, padx=pad, extra=extra,
                               browse_text=self.t("ui:browse", "Browse"))
            self.widgets[o.key] = widgets
            self.kinds[o.key] = ["path", "button"] + (["button"] if extra else [])
            return

        if o.kind == "groups":
            w = groups_row(pg.body, row, o, self.vars[o.key], on_change=self._changed, padx=pad,
                           item_tip=self.t("ui:groups_tip", "Randomize the {item} numbers."))
            self.widgets[o.key] = [w]
            self.kinds[o.key] = ["groups"]
            return

        if o.key == "seed":
            # one text field plus two small buttons: a fresh random seed, and copy (the field or the
            # last seed a run printed).
            label_at(pg.body, row, o.label, o.tip, pad)
            entry = ttk.Entry(pg.body, textvariable=self.vars[o.key])
            entry.grid(row=row, column=1, sticky="ew", padx=pad, pady=2)
            Tooltip(entry, o.tip)
            roll = ttk.Button(pg.body, text=self.t("ui:reroll", "Random"), style="Small.TButton",
                              command=self._reroll_seed)
            roll.grid(row=row, column=2, sticky="e", padx=(6, 0), pady=2)
            Tooltip(roll, self.t("ui:tip_reroll", "Fill the seed with a fresh random number you can reuse."))
            copy = ttk.Button(pg.body, text=self.t("ui:copy_seed", "Copy"), style="Small.TButton",
                              command=self._copy_seed)
            copy.grid(row=row, column=3, sticky="e", padx=(4, 0), pady=2)
            Tooltip(copy, self.t("ui:tip_copy_seed", "Copy the seed to the clipboard."))
            self.vars[o.key].trace_add("write", lambda *_: self._changed())
            self.widgets[o.key] = [entry, roll, copy]
            self.kinds[o.key] = ["entry", "button", "button"]
            return

        values = list(o.choices)
        if values:
            self._add_choice_row(pg, row, o, values, pad)
            return
        w = value_row(pg.body, row, o, self.vars[o.key], on_change=self._changed, padx=pad, kind="entry")
        self.widgets[o.key] = [w]
        self.kinds[o.key] = ["entry"]

    def _add_choice_row(self, pg, row, o, values, pad) -> None:
        """A dropdown that shows each choice in the window's language but keeps the value key.

        The label is `ui:tok:<value>` (a pack may translate it; otherwise the raw token shows).  The
        combobox uses a display var; selecting a label maps back to the value key, so validate()/argv and
        the saved config keep using the English token.
        """
        labels = [self.t(f"ui:tok:{v}", str(v)) for v in values]
        label_to_value = {self.t(f"ui:tok:{v}", str(v)): v for v in values}
        value_to_label = {str(v): self.t(f"ui:tok:{v}", str(v)) for v in values}
        current = str(self.vars[o.key].get())
        disp = tk.StringVar(value=value_to_label.get(current, current))
        label_at(pg.body, row, o.label, o.tip, pad)
        combo = ttk.Combobox(pg.body, textvariable=disp, values=labels, state="readonly")
        combo.grid(row=row, column=1, sticky="ew", padx=pad, pady=2)
        Tooltip(combo, o.tip)
        # a readonly combobox keeps its text selected after a pick, which reads as "still active";
        # clear the highlight, the value stays
        combo.bind("<<ComboboxSelected>>", lambda _e: combo.selection_clear(), add="+")

        def _on_display(*_) -> None:
            if self._choice_guard:
                return
            self._choice_guard = True
            try:
                value = label_to_value.get(disp.get(), disp.get())
                if str(self.vars[o.key].get()) != str(value):
                    self.vars[o.key].set(value)
            finally:
                self._choice_guard = False

        def _on_value(*_) -> None:
            if self._choice_guard:
                return
            self._choice_guard = True
            try:
                label = value_to_label.get(str(self.vars[o.key].get()), str(self.vars[o.key].get()))
                if disp.get() != label:
                    disp.set(label)
            finally:
                self._choice_guard = False

        disp.trace_add("write", lambda *_: _on_display())
        self.vars[o.key].trace_add("write", lambda *_: _on_value())
        self.vars[o.key].trace_add("write", lambda *_: self._changed())
        self.widgets[o.key] = [combo]
        self.kinds[o.key] = ["combo"]

    def _pair(self) -> tuple:
        raw = str(self.vars.get("stamina_rate").get() if "stamina_rate" in self.vars else "0.8,1.2")
        parts = [p.strip() for p in raw.split(",") if p.strip()]
        lo = parts[0] if parts else "0"
        hi = parts[1] if len(parts) > 1 else lo
        return tk.StringVar(value=lo), tk.StringVar(value=hi)

    def _sync_pair(self, key: str) -> None:
        lo, hi = self.vars.get(key + "_lo"), self.vars.get(key + "_hi")
        if lo is not None and hi is not None:
            self.vars[key].set(f"{lo.get().strip()},{hi.get().strip()}")

    def _pick_found(self, field: str, what: str, found) -> None:
        """Put the first hit in a path field and list the others in a small window."""
        if not found:
            messagebox.showinfo(
                self.t("dlg:title_find", "Find"),
                self.t("dlg:find_none", "No {what} was found. Looked in the Steam library, the usual "
                                        "Games folders and the mod folders. Use Browse to pick it by "
                                        "hand.").format(what=what), parent=self.root)
            return
        self.vars[field].set(str(found[0]))
        # every hit goes into the history, not only the one that landed in the field
        lst = self.recent.setdefault(field, [])
        for path in found:
            if str(path) in lst:
                lst.remove(str(path))
            lst.insert(0, str(path))
        del lst[RECENT_MAX:]
        self._refresh_combos(field)
        self._remember_paths()
        self._changed()
        self._set_status(self.t("ui:found", "found") + f" {len(found)} {what} " + self.t("ui:files", "file(s)"))
        if len(found) > 1:
            others = "\n".join(f"  {p}" for p in found[1:6])
            messagebox.showinfo(
                self.t("dlg:title_find", "Find"),
                self.t("dlg:find_many", "Found {n}. The first is in the field:\n\n  {first}\n\n"
                                        "The others are in the dropdown next to it:\n{others}"
                                        ).format(n=len(found), first=found[0], others=others),
                parent=self.root)

    def _find_input(self) -> None:
        import discover
        self._pick_found("input", "regulation.bin", discover.candidates())

    def _find_dll(self) -> None:
        import discover
        self._pick_found("oodle_dll", "Oodle DLL", discover.find_dll())

    def _find_archives(self) -> None:
        import discover
        self._pick_found("archives", "text archive folder", discover.find_archives())

    def _path_value(self, key: str, default) -> str:
        got = self.saved.get(key)
        if isinstance(got, (list, tuple)):
            got = ";".join(str(x) for x in got)
        return str(got or default or "")

    def _browser(self, key: str):
        def pick(start: str) -> str:
            start_dir = start.strip().split(";")[0].strip('"')
            start_dir = start_dir if start_dir and Path(start_dir).is_dir() else os.getcwd()
            if key in ("input", "output"):
                return filedialog.askopenfilename(title="regulation.bin", initialdir=start_dir,
                                                  filetypes=[("regulation.bin", "*.bin"), ("All files", "*.*")])
            if key == "oodle_dll":
                return filedialog.askopenfilename(title="oo2core_6_win64.dll", initialdir=start_dir,
                                                  filetypes=[("DLL", "*.dll"), ("All files", "*.*")])
            return filedialog.askdirectory(title="msg folder", initialdir=start_dir)
        return pick

    # ------------------------------------------------------------------ presets
    def _export_presets(self) -> None:
        from tkinter import filedialog
        path = filedialog.asksaveasfilename(
            title=self.t("dlg:title_export", "Export presets"), defaultextension=".json",
            initialfile="my-presets.json", filetypes=[("JSON", "*.json")], parent=self.root)
        if not path:
            return
        data = {"format": 1, "presets": self.my_presets}
        try:
            Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            messagebox.showerror(self.t("dlg:title_export_failed", "Export failed"), str(e), parent=self.root)
            return
        self._set_status(self.t("ui:exported", "exported") + f" {len(self.my_presets)} preset(s) to {path}")

    def _import_presets(self) -> None:
        from tkinter import filedialog
        path = filedialog.askopenfilename(title=self.t("dlg:title_import", "Import presets"),
                                          filetypes=[("JSON", "*.json")], parent=self.root)
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, ValueError) as e:
            messagebox.showerror(self.t("dlg:title_import_failed", "Import failed"),
                                 self.t("dlg:import_bad", "{path} is not a readable JSON file: {error}")
                                 .format(path=path, error=e), parent=self.root)
            return
        bundles = data.get("presets") if isinstance(data, dict) else None
        if not isinstance(bundles, dict) or not bundles:
            messagebox.showerror(self.t("dlg:title_import_failed", "Import failed"),
                                 self.t("dlg:import_empty", "That file has no presets in it."),
                                 parent=self.root)
            return
        base = {o.key: o.default for o in options.OPTIONS}
        good, skipped = 0, []
        for name, values in bundles.items():
            if not isinstance(values, dict):
                skipped.append(str(name))
                continue
            unknown = [k for k in values if k not in options.BY_KEY]
            if unknown:
                skipped.append(f"{name} (unknown options: {', '.join(unknown[:3])})")
                continue
            merged = dict(base)
            merged.update(values)
            try:
                checked = options.validate(merged)
            except ValueError as e:
                skipped.append(f"{name} ({e})")
                continue
            self.my_presets[str(name)] = {k: preset_text(k, v) for k, v in checked.items() if k in options.BY_KEY}
            good += 1
        self.cfg["my_presets"] = self.my_presets
        self.preset_box.configure(values=self._preset_labels())
        self._save(now=True)
        self._set_status(self.t("ui:imported", "imported") + f" {good} preset(s)"
                        + (self.t("ui:skipped", ", skipped") + f" {len(skipped)}" if skipped else ""))
        if skipped:
            messagebox.showwarning(self.t("dlg:title_import", "Import presets"),
                                   self.t("dlg:import_skipped", "Imported {good} preset(s).\n\nSkipped:\n  ")
                                   .format(good=good)
                                   + "\n  ".join(skipped[:8]), parent=self.root)

    def _preset_labels(self) -> list[str]:
        return presets.labels() + list(self.my_presets)

    def _is_my_preset(self, label: str) -> bool:
        return label in self.my_presets

    def _apply_preset(self, _event=None) -> None:
        """Load a plug-and-play bundle: start from every switch off, then apply its values."""
        label = self.preset_var.get()
        bundle = migrate_saved(self.my_presets.get(label) or (presets.find(label) or {}).get("values") or {})
        if not bundle:
            return
        self.syncing = True
        try:
            for o in options.OPTIONS:
                var = self.vars.get(o.key)
                if o.kind == "bool" and var is not None and o.key != "weapon_names_on":
                    var.set(False)
            for key, value in bundle.items():
                var = self.vars.get(key)
                if var is None:
                    continue
                if isinstance(var, tk.BooleanVar):
                    # Preset bundles store switches as text ("True"/"False"); coerce explicitly so an
                    # off switch stays off (bool("False") is True).  A real bool is taken as-is.
                    var.set(presets.coerce_bool(value))
                else:
                    var.set(preset_text(key, value))
            # Saved presets from before the boss switch existed wrote the ranges directly.  Carry
            # them forward, or the preset would load its own numbers into greyed-out fields.
            if "boss_scale_on" not in bundle and any(
                    preset_text(k, bundle.get(k)) not in ("", "0", "1.0,1.0")
                    for k in ("boss_hp_scale", "boss_rune_scale", "boss_min_runes")):
                self.vars["boss_scale_on"].set(True)
        finally:
            self.syncing = False
        self._remember_paths()
        self._refresh(save=False)
        self._save(now=True)
        self._set_status(self.t("ui:preset_label", "preset") + f": {label}")
        self._sync_preset_buttons()

    def _sync_preset_buttons(self) -> None:
        try:
            self.delete_preset_btn.configure(state="normal" if self._is_my_preset(self.preset_var.get()) else "disabled")
        except tk.TclError:
            pass

    def _save_preset(self) -> None:
        from tkinter import simpledialog
        name = simpledialog.askstring(self.t("dlg:title_save", "Save preset"),
                                      self.t("dlg:save_name", "Name for this set of options:"),
                                      initialvalue="My preset", parent=self.root)
        if not name:
            return
        name = name.strip()
        if not name:
            return
        try:
            values = options.validate(self.values())
        except ValueError as e:
            messagebox.showerror(self.t("dlg:title_cannot_save", "Cannot save"), str(e), parent=self.root)
            return
        if name in self.my_presets and not messagebox.askyesno(
                self.t("dlg:title_save", "Save preset"),
                self.t("dlg:save_exists", "\"{name}\" already exists. Replace it?").format(name=name),
                parent=self.root):
            return
        self.my_presets[name] = {k: preset_text(k, v) for k, v in values.items() if k in options.BY_KEY}
        self.cfg["my_presets"] = self.my_presets
        self.preset_box.configure(values=self._preset_labels())
        self.preset_var.set(name)
        self._save(now=True)
        self._sync_preset_buttons()
        self._set_status(self.t("ui:preset_saved", "preset saved") + f": {name}")
    def _delete_preset(self) -> None:
        name = self.preset_var.get()
        if name not in self.my_presets:
            return
        if not messagebox.askyesno(self.t("dlg:title_delete", "Delete preset"),
                                   self.t("dlg:delete_body", "Delete \"{name}\"?").format(name=name),
                                   parent=self.root):
            return
        self.my_presets.pop(name, None)
        self.cfg["my_presets"] = self.my_presets
        self.preset_box.configure(values=self._preset_labels())
        self.preset_var.set(self.t("ui:presets", "Presets"))
        self._save(now=True)
        self._sync_preset_buttons()

    def _changed(self, *_args) -> None:
        if self.syncing or not self.ready:
            return
        if self.preset_var.get() != self.t("ui:custom", "Custom"):
            self.preset_var.set(self.t("ui:custom", "Custom"))   # a manual change means the bundle no longer applies
            self.cfg["preset"] = None
        self._follow_input()
        self._remember_paths()
        self._refresh()

    def _follow_input(self) -> None:
        """When the input changes, offer the output folder that was last used for that exact file."""
        inp = (self.vars["input"].get() or "").strip()
        if not inp or inp == self._last_input:
            return
        self._last_input = inp
        out = self.outputs.get(inp)
        if out and out != (self.vars["output"].get() or ""):
            self.syncing = True
            try:
                self.vars["output"].set(out)
            finally:
                self.syncing = False

    def _macro(self, o: options.Opt) -> None:
        on = bool(self.vars[o.key].get())
        self.syncing = True
        try:
            for key in o.expands:
                self.vars[key].set(on)
        finally:
            self.syncing = False
        self._changed()

    def _remember_paths(self, force: bool = False) -> None:
        """Push the path fields to the front of their recent lists.  While typing, only paths that exist
           are remembered; a run remembers what it used, including an output that does not exist yet."""
        for key in PATH_KEYS:
            var = self.vars.get(key)
            if var is None:
                continue
            for raw_part in str(var.get()).split(";"):
                part = raw_part.strip()
                if not part or (not force and not Path(part).exists()):
                    continue
                lst = self.recent.setdefault(key, [])
                if part in lst:
                    lst.remove(part)
                lst.insert(0, part)
                del lst[RECENT_MAX:]
        for key in PATH_KEYS:
            self._refresh_combos(key)

    def _refresh_combos(self, key: str) -> None:
        for w in self.widgets.get(key, []):
            if isinstance(w, ttk.Combobox):
                w.configure(values=self.recent.get(key, []))

    def _set_status(self, text: str, error: bool = False) -> None:
        """Write the status line without ever resizing the row of buttons beside it.

        The label has a fixed width, so a long log line or translated phase name is shortened with an
        ellipsis instead of growing; the unabridged text is always available on hover.  Setting the
        style here also clears a previous error colour on the next successful status - doing that at
        each call site was easy to forget and left "failed" red after a later successful run.
        """
        full = str(text or "")
        shown = full if len(full) <= STATUS_CHARS else full[:STATUS_CHARS - 1] + "\u2026"
        self.status.set(shown)
        self.status_label.configure(style="Error.TLabel" if error else "Muted.TLabel")
        tip = getattr(self, "_status_tip", None)
        if tip is not None:
            tip.text = full

    def _refresh(self, save: bool = True) -> None:
        v = self.values()
        for o in options.OPTIONS:
            if o.key not in self.widgets:
                continue
            active = options.is_active(o, v) and not self.running
            for w, kind in zip(self.widgets[o.key], self.kinds[o.key]):
                if kind == "path":
                    w.configure(state="normal" if active else "disabled")
                elif kind == "combo":
                    w.configure(state="readonly" if active else "disabled")
                elif kind == "groups":
                    self._enable_group(w, active)
                elif kind == "bool":
                    w.configure(state="normal" if active else "disabled")
                else:
                    w.state(["!disabled"] if active else ["disabled"])
        self._update_preview()
        self._update_hints()
        self._update_active_count()
        if not (self.filter_var.get() or "").strip():
            self._refresh_nav_counts(None)
        if save:
            self._save()

    def _refresh_nav_counts(self, matches: dict | None) -> None:
        """Set each nav row's count: matches while searching, otherwise switches turned on."""
        if not getattr(self, "nav_buttons", None):
            return
        for key in self.nav_buttons:
            if matches is not None:
                count = matches.get(key, 0)
            else:
                count = self._count_on(self._group_opts.get(key, ()))
            var = self._nav_counts.get(key)
            if var is not None:
                var.set(str(count))

    def _count_on(self, opts) -> int:
        """How many on/off switches in `opts` are currently on (the meaningful 'what is enabled')."""
        n = 0
        for o in opts:
            if o.kind != "bool" or o.key not in self.vars:
                continue
            var = self.vars[o.key]
            if isinstance(var, tk.BooleanVar) and var.get():
                n += 1
        return n

    def _update_active_count(self) -> None:
        """The 'N enabled' line in the bottom bar: how many switches are on right now."""
        var = getattr(self, "active_var", None)
        if var is None:
            return
        n = self._count_on(options.OPTIONS)
        var.set("\u25cf " + self.t("ui:active_count", "{n} enabled").format(n=n))

    @staticmethod
    def _enable_group(bar, active: bool) -> None:
        """The stat-group row is a frame of small check boxes; they share the option's state."""
        for w in bar.winfo_children():
            try:
                w.state(["!disabled"] if active else ["disabled"])
            except tk.TclError:
                pass

    def _update_preview(self) -> None:
        try:
            argv = options.argv_from_values(options.validate(self.values()))
        except ValueError:
            self.cmd_var.set("")
            return
        text = " ".join(self._quote(a) for a in argv)
        self.cmd_var.set(text if len(text) <= CMD_MAX else text[:CMD_MAX - 3] + "...")

    @staticmethod
    def _quote(a: str) -> str:
        return f'"{a}"' if " " in a else a

    def _copy_command(self, _event=None) -> None:
        try:
            text = " ".join(self._quote(a) for a in options.argv_from_values(options.validate(self.values())))
        except ValueError:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self._set_status(self.t("ui:command_copied", "command copied"))

    def _reroll_seed(self) -> None:
        """Fill the seed field with a fresh random number the player can reuse or share."""
        import random
        self.syncing = True
        try:
            self.vars["seed"].set(str(random.randrange(1, 2 ** 31)))
        finally:
            self.syncing = False
        self._changed()

    def _copy_seed(self) -> None:
        """Copy the seed field, or the last seed a run printed when the field is empty."""
        raw = str(self.vars["seed"].get()).strip() if "seed" in self.vars else ""
        if not raw:
            raw = self._last_seed_in_log()
        if not raw:
            self._set_status(self.t("ui:seed_none", "no seed yet"))
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(raw)
        self._set_status(self.t("ui:seed_copied", "seed copied") + f": {raw}")

    def _last_seed_in_log(self) -> str:
        """The last `seed=` value in the log, so Copy works after a random (empty-field) run."""
        try:
            text = self.log.get("1.0", "end")
        except tk.TclError:
            return ""
        found = ""
        for line in text.splitlines():
            at = line.find("seed=")
            if at == -1:
                continue
            tail = line[at + 5:].split()
            if tail and tail[0].strip(",").isdigit():
                found = tail[0].strip(",")
        return found

    def _on_filter(self, *_args) -> None:
        self._apply_filter(self.filter_var.get())

    def _apply_filter(self, query: str) -> None:
        """Hide every option whose (translated) label and tip do not contain the query.

        The left-hand counts switch to match totals while searching; the right pane jumps to
        the first section that still has a match if the current one has none.  Clearing the box
        brings back the active counts and the current section at full height.
        """
        q = (query or "").strip().lower()
        shown = total = 0
        matches: dict[str, int] = {}
        for o in options.OPTIONS:
            widgets = self._row_widgets.get(o.key)
            if not widgets:
                continue
            total += 1
            if q:
                label = self.t(f"opt:{o.key}:label", o.label).lower()
                tip = self.t(f"opt:{o.key}:tip", o.tip or "").lower()
                match = q in label or q in tip
            else:
                match = True
            for widget in widgets:
                if match:
                    widget.grid()
                else:
                    widget.grid_remove()
            if match:
                shown += 1
                matches[o.group] = matches.get(o.group, 0) + 1
        if q:
            self._refresh_nav_counts(matches)
            if matches.get(self.cur, 0) == 0:
                for key, _title in options.GROUPS:
                    if matches.get(key, 0) > 0:
                        self._show_section(key, apply_filter=False)
                        break
        else:
            self._refresh_nav_counts(None)
        self.filter_count.configure(text=(f"{shown}/{total}" if q else ""))

    def _copy_log(self) -> None:
        text = self.log.get("1.0", "end")
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self._set_status(self.t("ui:log_copied", "log copied"))

    def _update_hints(self) -> None:
        """One line under the options: what will slow the run down, and what is missing."""
        parts: list[str] = []
        path = ""
        if "oodle_dll" in self.vars:
            path = str(self.vars["oodle_dll"].get() or "").strip()
        if path:
            oodle.use_dll(path)
        why = oodle.available()
        if why and "not found" in why:
            parts.append("oo2core_6_win64.dll not found: the output would be zstd, which is larger and may "
                         "not fit. Point the Oodle DLL field at the DLL in the game's Game folder.")
        elif why:
            parts.append(why)
        v = self.values()
        count = str(v.get("armor_variants") or "").strip()
        if v.get("loot_variants") and str(v.get("armor_variant_stats") or "") \
                and count in ("", "0"):
            parts.append("Armour stat variants are selected but the count is blank: enter 1 to 8 in "
                         "'Extra stat variants per armour piece' or those stats will be ignored.")
        if v.get("compression_level") == "max":
            parts.append("Maximum effort is on: a full run takes about 1 to 4 minutes. The window stays "
                         "responsive and shows which pass it is in.")
        latest = version.read_latest()
        if latest and version.is_newer(latest, version.__version__):
            parts.append(f"update available: v{latest} (you have v{version.__version__})")
        self.hint.configure(text="  ".join(parts))

    # ------------------------------------------------------------------ persistence
    def _save(self, now: bool = False) -> None:
        if not now and self.ready:
            if self._save_job:
                self.root.after_cancel(self._save_job)
            self._save_job = self.root.after(400, lambda: self._save(now=True))
            return
        self.cfg["geometry"] = self.root.geometry()
        self.cfg["values"] = {k: (bool(v.get()) if isinstance(v, tk.BooleanVar) else v.get())
                              for k, v in self.vars.items()
                              if k in options.BY_KEY or k == "weapon_names_on"}
        self.cfg["recent"] = dict(self.recent)
        if self.cur:
            self.cfg["last_section"] = self.cur
        preset = self.preset_var.get()
        self.cfg["preset"] = preset if preset in presets.labels() else None
        inp = (self.vars["input"].get() or "").strip()
        out = (self.vars["output"].get() or "").strip()
        if inp and out:
            self.outputs[inp] = out
            if len(self.outputs) > OUTPUTS_MAX:        # keep the file small, drop the oldest
                for key in list(self.outputs)[:-OUTPUTS_MAX]:
                    self.outputs.pop(key, None)
            self.cfg["outputs"] = self.outputs
        if not save_config(self.cfg):
            self._log("# could not save settings; they will not persist\n")

    def _restore_sections(self) -> None:
        """Open the last section shown (two-pane: one page at a time), else the first one."""
        last = self.cfg.get("last_section")
        if not (isinstance(last, str) and last in self.pages):
            last = next(iter(self.pages), None)
        if last:
            self._show_section(last)

    def _reset(self) -> None:
        if not messagebox.askyesno(self.t("dlg:title_reset", "Reset"),
                                   self.t("dlg:reset_body", "Put every option back to its default? The "
                                                              "lists of paths you used are kept.")):
            return
        self.syncing = True
        try:
            for o in options.OPTIONS:
                if o.key not in self.vars:
                    continue
                var = self.vars[o.key]
                if isinstance(var, tk.BooleanVar):
                    var.set(bool(o.default))
                else:
                    var.set(preset_text(o.key, o.default))
            self.vars["weapon_names_on"].set(True)
            for o in options.OPTIONS:
                if o.kind != "pair" or o.key + "_lo" not in self.vars:
                    continue
                lo, hi = options.pair_defaults(o.key)
                self.vars[o.key + "_lo"].set(lo)
                self.vars[o.key + "_hi"].set(hi)
        finally:
            self.syncing = False
        self._changed()

    def _toggle_log(self) -> None:
        """Show or hide the log.  It is packed above the bottom block, so the buttons stay reachable."""
        if self.log.winfo_ismapped():
            self.log.pack_forget()
            self.cfg["log_open"] = False
        else:
            self.log.pack(fill="x", side="bottom", before=self.foot)
            self.cfg["log_open"] = True
        self.log_btn.configure(text=self.t("ui:hide_log", "Hide log") if self.cfg["log_open"]
                               else self.t("ui:log", "Log"))

    # ------------------------------------------------------------------ running
    def _dll_error(self, v: dict) -> str | None:
        """Why the run cannot write kraken, or None.  Without this the engine would ask for the DLL on
           the console the window was started from, which nobody is looking at.

        A preview writes nothing and the engine forces zstd for it (randomize.main: `codec = ZSTD if
        dry_run or simulate`), so blocking a preview on a DLL it never uses was a false alarm - it
        stopped the one mode that works without the DLL from running.
        """
        if (v["repack"] or v.get("simulate") or v.get("dry_run")
                or v["compression"] not in ("kraken", "leviathan", "auto")):
            return None
        if oodle.missing_dll():
            return (f"{oodle.DLL_NAME} was not found, so the game's own kraken format cannot be written.\n\n"
                    "Copy it from the game's Game folder next to this program, point the \"Oodle DLL\" field at "
                    "it, or choose zstd under Compression (larger output).")
        return None

    def _loot_dialog(self) -> None:
        if self.running:
            return
        if self._loot is not None and self._loot.top.winfo_exists():
            self._loot.top.lift()
            self._loot.top.focus_set()
            return
        if self.sim_busy:
            return
        self._loot = LootDialog(self)

    def _run(self, mode: str) -> None:
        if self.running or getattr(self, "sim_busy", False):
            return
        v = self.values()
        if mode == "repack":
            v["dry_run"], v["repack"] = False, True
        else:
            v["dry_run"], v["repack"] = False, False
            # nothing ticked: confirm before writing what would be a recompressed copy of the input
            if (not any(v.get(k) for k in self._masters())
                    and not messagebox.askyesno(
                        self.t("dlg:title_nothing", "Nothing is switched on"),
                        self.t("dlg:nothing_body", "No randomization option is ticked, so the output would "
                                                   "be the input, recompressed.\n\n"
                                                   "Tick what you want to change, or choose Preview to "
                                                   "try it anyway."))):
                return
        try:
            v = options.validate(v)
        except ValueError as e:
            messagebox.showerror(self.t("dlg:title_cannot", "Cannot start"), str(e), parent=self.root)
            return
        argv = options.argv_from_values(v)
        # Tell the engine where the Mod Engine dll/offline folder is so it can drop the runtime
        # manifests next to the installed DLL (see install_runtime / --mod-loader).
        mod_loader = self._resolve_mod_loader()
        if mod_loader is not None:
            argv += ["--mod-loader", str(mod_loader)]
        if not v["repack"]:
            problem = self._dll_error(v)
            if problem:
                messagebox.showerror(self.t("dlg:title_oodle", "Oodle DLL missing"), problem, parent=self.root)
                return
        if v["compression_level"] == "max" and not v["repack"] and not v["dry_run"]:
            self._log("# maximum effort: about 1 to 4 minutes. The window stays responsive and the bar shows "
                     "which pass the run is in.", True)
        self._remember_paths(force=True)
        self._save(now=True)
        self.running = True
        self._set_actions(False)
        self._failed = False
        self._t0 = time.monotonic()
        self._set_status(self.t("ui:working", "working ..."))
        self.progress.configure(mode="determinate")
        self.progress["value"] = 0
        self.clock.set("00:00")
        self._refresh(save=False)
        self._tick()
        threading.Thread(target=self._worker, args=(argv,), daemon=True).start()

    @staticmethod
    def _masters() -> tuple[str, ...]:
        return tuple(o.key for o in options.master_switches())

    def _worker(self, argv: list[str]) -> None:
        import randomize
        writer = QueueWriter(self.queue)
        old_out, old_err = sys.stdout, sys.stderr
        sys.stdout = writer
        sys.stderr = writer                    # fail() writes there; the log must still explain failures
        try:
            code = randomize.main(argv, progress=lambda phase: self.queue.put(("phase", phase)))
            self.queue.put(("exit", code))
        except SystemExit as e:
            self.queue.put(("exit", e.code if isinstance(e.code, int) else 1))
        except BaseException:
            self.queue.put(("error", traceback.format_exc()))
        finally:
            # restore only if still ours: a LootDialog worker that finished first must not leave
            # either stream pointing at a dead Collector / QueueWriter
            if sys.stdout is writer:
                sys.stdout = old_out
            if sys.stderr is writer:
                sys.stderr = old_err
            self.queue.put(("finished", None))

    def _tick(self) -> None:
        if not self.running:
            return
        elapsed = int(time.monotonic() - self._t0)
        self.clock.set(f"{elapsed // 60:02d}:{elapsed % 60:02d}")
        self.root.after(500, self._tick)

    def _poll(self) -> None:
        if not self.root.winfo_exists():
            return                                     # the window was destroyed under a running poll
        try:
            while True:
                kind, payload = self.queue.get_nowait()
                if kind == "out":
                    self._log(payload[0], payload[1])
                elif kind == "phase":
                    self._phase(payload)
                elif kind == "error":
                    for line in (payload or "").splitlines():
                        self._log(line, line.startswith("Traceback") or line.startswith("  File"))
                    self._failed = True
                    self._set_status(self.t("ui:failed", "failed"), error=True)
                elif kind == "exit":
                    if payload not in (0, None):
                        self._failed = True
                        self._set_status(self.t("ui:failed_exit", "failed") + f" (exit {payload})", error=True)
                elif kind == "finished":
                    self._finish()
        except queue.Empty:
            pass
        self.root.after(120, self._poll)

    def _phase(self, phase: str) -> None:
        if phase == phases.COMPRESSING:
            # compression is one long blocking C call with no progress; show an indeterminate bar and a
            # time hint so it does not look frozen (the slow part is ~1-3 min at max effort)
            self.progress.configure(mode="indeterminate")
            self.progress.start(15)
            self._set_status(self.t("ui:compressing", "compressing... (1-3 min)"))
            return
        self.progress.stop()
        self.progress.configure(mode="determinate")
        try:
            index = PHASES.index(phase)
        except ValueError:
            # An unknown phase is a bug: the engine and phases.py must agree, and check_packs.py enforces
            # that.  Surface it instead of silently rewinding the bar to 0, which is what hid the original
            # "weapon effects / loot shuffle" drift for so long.
            self._log(f"# progress: unknown phase {phase!r} (not in phases.py)", True)
            self._set_status(phase)
            return
        self.progress["value"] = round(100 * index / max(1, len(PHASES) - 1))
        self._set_status(f"{index + 1}/{len(PHASES)}  " + self.t(f"phase:{phase}", phase))

    def _log(self, line: str, head: bool) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n", "head" if head else "")
        self.log.see("end")
        self.log.configure(state="disabled")
        if head and not self.running:
            self._set_status(line.lstrip("#").strip()[:110])

    def _open_output(self) -> None:
        out = (self.vars["output"].get() or "").strip()
        folder = os.path.dirname(out) if out else ""
        if not folder or not os.path.isdir(folder):
            folder = os.getcwd()
        try:
            if sys.platform == "win32":
                os.startfile(folder)               # noqa: S606 - opening a local folder in Explorer
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
        except Exception as error:
            messagebox.showerror(self.t("ui:open_failed", "Open failed"),
                                 f"Could not open the output folder: {error}", parent=self.root)

    def _backup_now(self) -> None:
        """Copy the input files into a timestamped backup, without running anything."""
        if self.running:
            return
        import backup
        # Use the same validation and archive discovery a real run uses.  The raw widget values are
        # StringVars for path rows, so passing them straight to collect_files used to back up only
        # regulation.bin (and split the ";"-joined archive string into characters).
        v = options.validate(self.values())
        files = backup.collect_files(Path(v["input"]),
                                     backup.detected_archives(Path(v["input"]), v["archives"] or ()))
        try:
            bdir = backup.make_backup(files)
        except OSError as error:
            messagebox.showerror(self.t("ui:backup_failed", "Backup failed"), str(error),
                                 parent=self.root)
            return
        if bdir is None:
            messagebox.showwarning(self.t("ui:backup_none", "Nothing to back up"),
                                   self.t("ui:backup_none_body", "The input file was not found, so there is "
                                                                  "nothing to back up."),
                                   parent=self.root)
            return
        self._log(f"# backup: {len(files)} file(s) copied to {bdir}", True)
        messagebox.showinfo(self.t("ui:backup_done", "Backup complete"),
                            self.t("ui:backup_done_body", "Original files copied to:\n{0}").format(bdir),
                            parent=self.root)

    def _resolve_mod_loader(self) -> Path | None:
        """The Mod Engine dll/offline folder: the saved choice first, else auto-detected, else None.

        A folder the owner picked is reused; with none saved the tool looks for a Mod Engine root on
        its own (install_runtime.find_target). The result is remembered so later runs and the
        Install buttons use the same folder, and the engine copies the runtime manifests there.
        """
        saved = str(self.cfg.get("mod_loader") or "").strip()
        if saved and Path(saved).is_dir():
            return Path(saved)
        found = install_runtime.find_target()
        if found is not None:
            self.cfg["mod_loader"] = str(found)
            return found
        return None

    def _install_dll(self, kind: str = "loot_variants") -> None:
        """Copy an optional native mod to the Mod Engine dll/offline folder, no run involved."""
        if self.running:
            return
        shops = kind == "shops_periodic"
        if install_runtime.find_dll(kind=kind) is None:
            messagebox.showerror(self.t("ui:install_failed", "Install failed"),
                                 self.t("ui:install_no_dll", "The built DLL was not found. "
                                                             "Run the mod's build.ps1 first."),
                                 parent=self.root)
            return
        body = self.t("ui:install_shop_body", "Install the shops DLL in:\n{0}\n\n"
                                             "No regulation or save file is changed.") if shops else \
            self.t("ui:install_dll_body", "Install the loot-variants DLL in:\n{0}\n\n"
                                          "No regulation or save file is changed.")
        # The saved/auto-detected folder is offered first; saying no (or having none) opens the folder
        # picker so the owner can point at a different Mod Engine install, which is then remembered.
        target = self._resolve_mod_loader()
        if not (target is not None
                and messagebox.askyesno(self.t("ui:install_dll", "Install DLL"),
                                        body.format(target), parent=self.root)):
            chosen = filedialog.askdirectory(
                title=self.t("ui:install_dll_pick", "Mod Engine dll/offline folder"), parent=self.root)
            if not chosen:
                return
            target = Path(chosen)
            self.cfg["mod_loader"] = str(target)
        try:
            lines = install_runtime.install(dll_dir=target, kind=kind)
        except (ValueError, OSError) as error:
            messagebox.showerror(self.t("ui:install_failed", "Install failed"), str(error), parent=self.root)
            return
        for line in lines:
            self._log(line, True)
        done = self.t("ui:install_shop_done", "The shops DLL is installed.\n\n"
                                             "Generate with --random-shop-stock; the next run copies "
                                             "shops_periodic.txt next to the DLL automatically, and "
                                             "every_minutes in shops_periodic.ini sets the interval.") \
            if shops else \
            self.t("ui:install_done_body", "The optional loot mod is installed.\n\n"
                                           "Generate a regulation with --loot-variants; the next run copies "
                                           "loot_variants.txt next to the DLL automatically.")
        messagebox.showinfo(self.t("ui:install_done", "DLL installed"), done, parent=self.root)
        self._save(now=True)                   # remember the chosen/detected mod loader folder

    def _restore_roots(self) -> list[Path]:
        """Folders a rollback may write to, from the *current* selection — never from the manifest.

        A backup can be moved or downloaded; its ``original`` paths are untrusted data.  The game
        folder (input) and any selected msg folders are the only legitimate destinations.
        """
        roots = [backup.program_dir()]
        try:
            values = options.validate(self.values())
        except ValueError:
            values = self.values()
        for key in ("input", "archives"):
            raw = values.get(key) or ()
            if isinstance(raw, str):
                raw = [part for part in raw.split(";") if part.strip()]
            for item in raw:
                try:
                    path = Path(item).resolve()
                except OSError:
                    continue
                root = path if path.is_dir() else path.parent
                if root.is_dir() and root not in roots:
                    roots.append(root)
        return roots

    def _revert(self) -> None:
        """Restore the most recent backup, after a confirmation."""
        if self.running:
            return
        import backup
        backups = backup.list_backups()
        if not backups:
            messagebox.showinfo(self.t("ui:revert_none", "No backup yet"),
                                self.t("ui:revert_none_body", "There is no backup to restore. Use Backup first, "
                                                               "or run with Backup and replace files on."),
                                parent=self.root)
            return
        latest = backups[0]
        if not messagebox.askyesno(
                self.t("ui:revert_title", "Revert to the last backup?"),
                self.t("ui:revert_body", "This puts the files from\n{0}\nback where they were, overwriting "
                                         "whatever is there now.").format(latest),
                parent=self.root):
            return
        try:
            problems = backup.verify_backup(latest)
            restored = [] if problems else backup.restore(latest, allowed_roots=self._restore_roots())
            reason = "; ".join(problems[:8]) if problems else ""
        except (OSError, ValueError) as error:
            restored = []
            reason = str(error)
        if not restored:
            messagebox.showerror(self.t("ui:revert_failed", "Revert failed"),
                                 self.t("ui:revert_failed_detail", "Could not restore from:\n{0}\n{1}")
                                 .format(latest, reason), parent=self.root)
            return
        self._log(f"# revert: {len(restored)} file(s) restored from {latest}", True)
        messagebox.showinfo(self.t("ui:revert_done", "Reverted"),
                            self.t("ui:revert_done_body", "{0} file(s) restored from:\n{1}").format(
                                len(restored), latest),
                            parent=self.root)

    def _choose_backup(self) -> Path | None:
        """Pick a restore point from a list instead of hunting through folders in Explorer."""
        import backup
        entries = backup.backup_entries()
        if not entries:
            return None
        window = tk.Toplevel(self.root)
        window.title(self.t("ui:rollback_pick", "Choose a backup folder"))
        window.transient(self.root)
        window.resizable(False, True)
        frame = ttk.Frame(window, padding=(PAD, PAD))
        frame.pack(fill="both", expand=True)
        columns = (("date", "ui:backup_col_date", "Date / folder", 190),
                   ("files", "ui:backup_col_files", "Files", 60),
                   ("size", "ui:backup_col_size", "Size", 90))
        tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings",
                            selectmode="browse", height=12)
        for key, i18n_key, fallback, width in columns:
            tree.heading(key, text=self.t(i18n_key, fallback))
            tree.column(key, width=width, anchor="w")
        for entry in entries:
            tree.insert("", "end", iid=str(entry["path"]),
                        values=(entry["name"], entry["files"], f"{entry['bytes'] / 1048576:.1f} MB"))
        scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scroll.set)
        tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        chosen: dict[str, Path | None] = {"path": None}

        def accept() -> None:
            selected = tree.selection()
            chosen["path"] = Path(selected[0]) if selected else None
            window.destroy()

        buttons = ttk.Frame(frame)
        buttons.grid(row=1, column=0, columnspan=2, sticky="e", pady=(PAD, 0))
        ttk.Button(buttons, text=self.t("ui:backup_cancel", "Cancel"),
                   command=window.destroy).pack(side="right", padx=(6, 0))
        ttk.Button(buttons, text=self.t("ui:backup_choose", "Restore"),
                   command=accept).pack(side="right")
        tree.bind("<Double-1>", lambda _event: accept())
        window.bind("<Escape>", lambda _event: window.destroy())
        window.grab_set()
        tree.focus_set()
        self.root.wait_window(window)
        return chosen["path"]

    def _rollback(self) -> None:
        """Restore a *chosen* backup, including every msg file it holds."""
        if self.running:
            return
        import backup
        backups = backup.list_backups()
        if not backups:
            messagebox.showinfo(self.t("ui:rollback_none", "No backup yet"),
                                self.t("ui:rollback_none_body", "There is no saved backup to roll back to."),
                                parent=self.root)
            return
        folder = self._choose_backup()
        if folder is None:
            return
        if not (folder / backup.MANIFEST).is_file():
            messagebox.showerror(self.t("ui:rollback_bad", "Not a backup"),
                                 self.t("ui:rollback_bad_body", "No manifest.json in:\n{0}").format(folder),
                                 parent=self.root)
            return
        problems = backup.verify_backup(folder)
        if problems:
            messagebox.showerror(self.t("ui:rollback_bad", "Not a backup"),
                                 self.t("ui:rollback_bad_body", "This backup is incomplete:\n{0}")
                                 .format("\n".join(problems[:8])), parent=self.root)
            return
        try:
            info = backup.backup_info(folder)
        except (OSError, ValueError) as error:
            messagebox.showerror(self.t("ui:rollback_failed", "Rollback failed"), str(error),
                                 parent=self.root)
            return
        if not messagebox.askyesno(
                self.t("ui:rollback_title", "Roll back to this backup?"),
                self.t("ui:rollback_body", "Restore {0} file(s) from\n{1}\n\n"
                                          "Every file goes back where it came from, overwriting what is "
                                          "there now.").format(info["files"], folder),
                parent=self.root):
            return
        try:
            restored = backup.restore(folder, allowed_roots=self._restore_roots())
        except (OSError, ValueError) as error:
            messagebox.showerror(self.t("ui:rollback_failed", "Rollback failed"), str(error),
                                 parent=self.root)
            return
        if not restored:
            messagebox.showerror(self.t("ui:rollback_failed", "Rollback failed"),
                                 self.t("ui:rollback_failed_body", "No file could be restored from:\n{0}")
                                 .format(folder), parent=self.root)
            return
        self._log(f"# rollback: {len(restored)} file(s) restored from {folder}", True)
        messagebox.showinfo(self.t("ui:rollback_done", "Rolled back"),
                            self.t("ui:rollback_done_body", "{0} file(s) restored from:\n{1}").format(
                                len(restored), folder), parent=self.root)

    def _set_actions(self, enabled: bool) -> None:
        """Backup/Rollback/Install touch the same files a run does: never let them race the worker."""
        state = "normal" if enabled else "disabled"
        for name in ("open_btn", "backup_btn", "revert_btn", "rollback_btn", "install_btn",
                     "install_shops_btn", "repack_btn", "sim_btn", "run_btn"):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.configure(state=state)

    def _finish(self) -> None:
        self.running = False
        self._set_actions(True)
        self.clock.set("")
        self.progress.stop()
        self.progress.configure(mode="determinate")
        if not self._failed:
            self._set_status(self.t("ui:done", "done"))
            # only a completed run may fill the bar: a run that died in the weapons pass used to end at
            # 100 % with a full bar and the word "failed" next to it, which reads as "finished"
            self.progress["value"] = 100
        self._refresh()

    def _show_about(self) -> None:
        """The About window: version, credits, and the two GitHub links."""
        win = tk.Toplevel(self.root)
        win.title(self.t("ui:about_title", "About"))
        win.resizable(False, False)
        win.transient(self.root)
        frame = ttk.Frame(win, padding=16)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text=self.t("ui:title", "Elden Ring Super Randomizer"),
                  style="Title.TLabel").pack(anchor="w")
        ttk.Label(frame, text=f"v{version.__version__}", style="Muted.TLabel").pack(anchor="w")
        ttk.Separator(frame).pack(fill="x", pady=8)
        body = (
            f"{self.t('ui:about_original', 'Original creator')}: WenchengDShao\n"
            "  https://github.com/WenchengDShao/elden_ring_further_random\n"
            "\n"
            f"{self.t('ui:about_fork', 'Fork')}: Eratas\n"
            "  https://github.com/Eratas/elden-ring-super-randomizer\n"
            "\n"
            f"{self.t('ui:about_credits', 'Credits')}:\n"
            "  WenchengDShao \u2014 the original elden_ring_further_random\n"
            "  Eratas \u2014 the Super Randomizer fork (this build)\n"
            f"  The tools/ modules and the {len(i18n.LANGUAGES) - 1} language translations\n"
        )
        txt = tk.Text(frame, width=72, height=13, wrap="word", relief="flat",
                      background=theme.PANEL, foreground=theme.FG, highlightthickness=0)
        txt.insert("1.0", body)
        txt.configure(state="disabled")
        txt.pack(fill="both", expand=True)
        btns = ttk.Frame(frame)
        btns.pack(fill="x", pady=(8, 0))

        def _copy() -> None:
            self.root.clipboard_clear()
            self.root.clipboard_append(body)

        ttk.Button(btns, text=self.t("ui:about_copy", "Copy"),
                   command=_copy).pack(side="left")
        close_btn = ttk.Button(btns, text=self.t("ui:close", "Close"), command=win.destroy)
        close_btn.pack(side="right")
        win.bind("<Escape>", lambda _event: win.destroy())
        win.grab_set()
        close_btn.focus_set()

    def _close(self) -> None:
        self._save(now=True)
        if self.running and not messagebox.askyesno(
                self.t("ui:close_running_title", "Close?"),
                self.t("ui:close_running_body", "A run is in progress. Close the window anyway?"),
                parent=self.root):
            return
        self.root.destroy()


def main(argv: list[str] | None = None) -> int:
    """Open the window.  `--lang <code>` starts in that language; the choice is then saved for next time."""
    args = list(sys.argv[1:] if argv is None else argv)
    code = "en"
    if "--lang" in args:
        index = args.index("--lang")
        if index + 1 >= len(args):
            print("--lang needs a code, e.g. --lang pt", file=sys.stderr)
            return 2
        code = args[index + 1]
        if code not in {item[0] for item in i18n.LANGUAGES}:
            print(f"unknown language {code!r}; known codes: "
                  + ", ".join(item[0] for item in i18n.LANGUAGES), file=sys.stderr)
            return 2
    root = tk.Tk()
    app = App(root)
    if code != "en":
        app.set_language(code)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
