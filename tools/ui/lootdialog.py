"""The loot simulator dialog and the two sys.stdout stand-ins the worker threads use.

Split out of ui/app.py so the main window module stays focused on the window itself.  LootDialog talks
to the App only through the instance it is handed (`app.root`, `app.t`, `app.values()`, `app.running`,
`app.sim_busy`, ...), so this module does not import App and there is no import cycle.
"""
from __future__ import annotations

import queue
import sys
import threading
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import messagebox, ttk
from typing import TYPE_CHECKING

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import options  # noqa: E402

from ui import theme  # noqa: E402
from ui.widgets import Tooltip  # noqa: E402

if TYPE_CHECKING:                       # type hint only: no runtime import, so no cycle with ui.app
    from ui.app import App


class QueueWriter:
    """sys.stdout stand-in for the worker thread: every line goes to the GUI queue, headers too."""

    def __init__(self, q: queue.Queue) -> None:
        self.q = q

    def write(self, text: str) -> int:
        for line in (text or "").splitlines():
            self.q.put(("out", (line, line.startswith("#"))))
        return len(text or "")

    def flush(self) -> None:
        pass

    def isatty(self) -> bool:
        return False

    def reconfigure(self, **_kw) -> None:
        pass


class Collector:
    """A sys.stdout stand-in that keeps everything printed instead of showing it.

    The loot simulator collects the whole run and inserts it into its panel in one go: streaming every
    line into a visible Text widget re-lays the window out per line, which turned a 5 second run into
    half a minute."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def write(self, text: str) -> int:
        self.lines.extend((text or "").splitlines())
        return len(text or "")

    def flush(self) -> None:
        pass

    def isatty(self) -> bool:
        return False

    def reconfigure(self, **_kw) -> None:
        pass


class LootDialog:
    """The loot simulator: run the current settings in memory and show what N random kills dropped.

    It runs the same passes as a real run (same seed, same tables) but with `--simulate N` instead of a
    save, so nothing is written and nothing is compressed.  Output goes to its own queue, so it never
    mixes with the main window's log."""

    def __init__(self, app: App) -> None:
        self.app = app
        self.q: queue.Queue = queue.Queue()
        self.busy = False
        self.top = tk.Toplevel(app.root)
        self.top.withdraw()                          # built off-screen: no white flash before the theme applies
        self.top.configure(bg=theme.BG)
        self.top.title(app.t("dlg:title_loot", "Loot simulator"))
        self.top.transient(app.root)
        self.top.minsize(560, 380)
        sw, sh = self.top.winfo_screenwidth(), self.top.winfo_screenheight()
        self.top.geometry(f"820x600+{max(0, (sw - 820) // 2)}+{max(0, (sh - 600) // 2)}")
        self._build()
        self.top.protocol("WM_DELETE_WINDOW", self._close)
        self.top.after(100, self._poll)

    def _build(self) -> None:
        bar = ttk.Frame(self.top)
        bar.pack(fill="x", padx=10, pady=8)
        ttk.Label(bar, text=self.app.t("dlg:kills", "Kills to simulate")).pack(side="left")
        self.count = tk.StringVar(value="20")
        kills = ttk.Spinbox(bar, from_=1, to=200, width=5, textvariable=self.count)
        kills.pack(side="left", padx=(6, 12))
        Tooltip(kills, self.app.t("dlg:tip_kills", "How many random enemies to roll. Each line shows what one "
                                               "kill dropped."))
        ttk.Label(bar, text=self.app.t("dlg:seed", "Seed")).pack(side="left")
        seed = self.app.vars.get("seed")
        self.seed = tk.StringVar(value=str(seed.get()) if seed is not None else "")
        seed_entry = ttk.Entry(bar, textvariable=self.seed, width=12)
        seed_entry.pack(side="left", padx=(6, 12))
        Tooltip(seed_entry, self.app.t("dlg:tip_seed", "Reuse the main window's seed for an identical "
                                                     "sample, or leave it empty for a fresh one."))
        ttk.Label(bar, text=self.app.t("dlg:seed_hint", "(empty = a fresh seed)"),
                  style="Muted.TLabel").pack(side="left")

        box = ttk.Frame(self.top, style="Bar.TFrame")
        box.pack(fill="both", expand=True, padx=10)
        self.text = tk.Text(box, wrap="word", background=theme.PANEL, foreground=theme.FG,
                            relief="flat", borderwidth=0, font=self.app.fonts["mono"], height=18)
        sb = ttk.Scrollbar(box, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=sb.set)
        self.text.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        self.note = ttk.Label(self.top, text=self.app.t("dlg:tip_note", "In the main window, tick the passes "
                                                              "you want to judge first."),
                              style="Warn.TLabel")
        self.note.pack(fill="x", padx=10, pady=4)
        buttons = ttk.Frame(self.top)
        buttons.pack(pady=(0, 10))
        self.run = ttk.Button(buttons, text=self.app.t("dlg:simulate", "Simulate kills"),
                              style="Run.TButton", command=lambda: self._run("simulate"))
        self.run.pack(side="left", padx=(0, 6))
        Tooltip(self.run, self.app.t("dlg:tip_sim", "Build the tables and show what N random kills drop. "
                                                      "Writes no file."))
        self.preview = ttk.Button(buttons, text=self.app.t("dlg:preview", "Preview full run"),
                                  style="TButton", command=lambda: self._run("preview"))
        self.preview.pack(side="left")
        Tooltip(self.preview, self.app.t("dlg:tip_preview_run", "Run every pass and print the whole console "
                                                                 "summary (the log), but write no file and do "
                                                                 "not compress. The seed, options and tables are "
                                                                 "exactly those of a real run, so this is the cheap "
                                                                 "way to try a set before committing."))
        self.top.bind("<Escape>", lambda _event: self._close())
        self.top.deiconify()
        self.top.focus_set()

    def _run(self, mode: str = "simulate") -> None:
        if self.busy or self.app.running:
            return
        preview = mode == "preview"
        n = 20
        if not preview:
            try:
                n = int(self.count.get().strip())
            except ValueError:
                messagebox.showerror(self.app.t("dlg:title_cannot", "Cannot simulate"),
                                     self.app.t("dlg:kills_number", "Kills must be a whole number."),
                                     parent=self.top)
                return
        values = self.app.values()
        values["simulate"] = None if preview else max(1, min(200, n))
        values["dry_run"] = preview
        values["repack"] = False
        raw = self.seed.get().strip()
        try:
            values["seed"] = int(raw) if raw else None
        except ValueError:
            # int() used to raise straight out of this Tk callback: the window showed a raw traceback
            # and the dialog stayed usable but confused instead of naming the bad field.
            messagebox.showerror(self.app.t("dlg:title_cannot", "Cannot simulate"),
                                 self.app.t("dlg:seed_number", "Seed must be a whole number."),
                                 parent=self.top)
            return
        try:
            values = options.validate(values)
        except ValueError as e:
            messagebox.showerror(self.app.t("dlg:title_cannot", "Cannot simulate"), str(e), parent=self.top)
            return
        problem = self.app._dll_error(values)
        if problem:
            messagebox.showerror(self.app.t("dlg:title_oodle", "Oodle DLL missing"), problem, parent=self.top)
            return
        argv = options.argv_from_values(values)
        self.text.delete("1.0", "end")
        self.run.configure(state="disabled", text=self.app.t("dlg:running", "Running ..."))
        self.preview.configure(state="disabled")
        self.busy = True
        self.app.sim_busy = True
        threading.Thread(target=self._worker, args=(argv,), daemon=True).start()
        self.top.after(100, self._poll)

    def _worker(self, argv: list[str]) -> None:
        import randomize
        out = Collector()
        old_out, old_err = sys.stdout, sys.stderr
        sys.stdout = out
        sys.stderr = out                       # fail() errors belong in this panel too
        code = 0
        try:
            code = randomize.main(argv, quiet=True)   # only the loot sample reaches the text area
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
            out.lines.append(f"# stopped: exit {code}")
        except BaseException:
            out.lines.append(traceback.format_exc())
        finally:
            # restore only if still ours (see App._worker): a run that finished meanwhile must not
            # have either stream clobbered by this thread
            if sys.stdout is out:
                sys.stdout = old_out
            if sys.stderr is out:
                sys.stderr = old_err
        self.q.put(("result", out.lines))

    def _poll(self) -> None:
        try:
            kind, payload = self.q.get_nowait()
        except queue.Empty:
            kind = None
        if kind == "result" and self.busy and self.top.winfo_exists():
            self.text.delete("1.0", "end")
            self.text.insert("end", "\n".join(payload) + ("\n" if payload else ""))
            self.text.see("end")
            self.busy = False
            self.app.sim_busy = False
            self.run.configure(state="normal", text=self.app.t("dlg:simulate", "Simulate kills"))
            self.preview.configure(state="normal")
            return
        if kind == "result":
            self.busy = False
            self.app.sim_busy = False
            self.run.configure(state="normal", text=self.app.t("dlg:simulate", "Simulate kills"))
            self.preview.configure(state="normal")
        if self.busy and self.top.winfo_exists():
            try:
                self.top.after(200, self._poll)
            except tk.TclError:
                pass

    def _close(self) -> None:
        if self.busy:
            # The worker is still running and owns sys.stdout.  Clearing sim_busy here would let the
            # main window start a run that then shares stdout with it; keep the guard until the
            # result is consumed (or the main window itself is closed, which ends all daemon threads).
            messagebox.showinfo(self.app.t("dlg:title_busy", "Simulation running"),
                                self.app.t("dlg:busy_body", "Wait for the simulation to finish before "
                                                           "closing this window."),
                                parent=self.top)
            return
        self.app.sim_busy = False
        self.busy = False
        self.top.destroy()
