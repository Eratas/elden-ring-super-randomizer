# In-game smoke checklist (native mods)

The host tests (`mods/*/build.ps1 -TestOnly`) prove the C++/Rust logic compiles and the parsers behave.
They do **not** prove the DLL loads and runs inside the game. Do this before a release — it is the one
thing static gates cannot check.

## General (every run)

- [ ] Start from a **vanilla** `regulation.bin`, then from a **Reforged/modded** one.
- [ ] The game boots to the main menu without a crash.
- [ ] `drops.txt` / the reports are written and name what changed.
- [ ] A second run with the same seed produces the same result (determinism).

## loot-variants (`loot_variants.dll` + `loot_variants.ini`)

- [ ] With *Different stats on every pickup* on, loot the **same** weapon five times → five different
      affinity/level/Ash rolls, same model/icon.
- [ ] Boss rewards and shop purchases also reroll.
- [ ] A manifest from a **different** run leaves the static roll in place (no crash).

## shops-periodic (`shops_periodic.dll` + `shops_periodic.ini` + manifest)

- [ ] Visit a merchant → stock is shuffled vs. vanilla, prices/limits stay on the slot.
- [ ] A garbled/absent manifest fails closed (vanilla stock), no crash.

## fp-regen (`fp_regen.dll`, Rust)

- [ ] With the FP-regen option on, FP regenerates as configured; off = vanilla.
- [ ] Boss/HP scaling switch behaves (off by default, neutral when off).

## Oodle (compression)

- [ ] A run compresses with the game's `oo2core_6_win64.dll` and the output loads in-game (KRAK seek
      chunks intact) — a corrupt/absent DLL gives a clear error, not a crash.