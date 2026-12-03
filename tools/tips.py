"""The hover text of every option.

Every entry follows the pattern in TOOLTIPS.md: a one-sentence summary, a
short paragraph on what changes in game and what it works with, and a
concrete example with a risk only when one is real.  Plain text only: the
tooltip is a plain label, so there is no markdown, no indentation and no
list; long lines wrap on their own.  The text is written for a player who
has never seen this program, so it names the game's own terms and never
refers to earlier versions of the tool or to a conversation.
"""
from __future__ import annotations

TIPS: dict[str, str] = {
    # ------------------------------------------------------------------ files
    "input": (
        "The regulation.bin this run reads and rewrites.\n\n"
        "It can be the vanilla file or one another randomizer wrote, and it decides which items, "
        "statuses and Ashes of War the run can use. The original is only read, never changed.\n\n"
        "Example: C:\\Games\\ELDEN RING\\Game\\regulation.bin, or a mod's regulation.bin for Elden "
        "Ring Reforged."
    ),
    "output": (
        "Where the new regulation.bin is written.\n\n"
        "Reports and the message folder that carries new weapon names are written beside it, so a "
        "folder of its own keeps a mod tidy. Writing into the input's own folder under the input's "
        "own name is refused.\n\n"
        "Example: D:\\mods\\my-randomizer\\regulation.bin creates that folder with its reports. "
        "Risk: a file inside the game's Game folder is overwritten by the next game update."
    ),
    "backup_replace": (
        "Backs up the files a run is about to change, then replaces them.\n\n"
        "The backup is a timestamped folder holding the input and every message archive the run "
        "patches, so the Revert button can put them back. The randomized output and its reports are "
        "still written separately.\n\n"
        "Example: a run saves the original files under backups\\2026-11-22_140312\\ before "
        "overwriting them. Risk: with this off, the previous files are gone once the run finishes."
    ),
    "oodle_dll": (
        "oo2core_6_win64.dll, the compressor the game itself uses.\n\n"
        "Kraken and leviathan output need this file, which ships with Elden Ring in the Game folder. "
        "It is not included. Without it the output falls back to zstd, which needs no DLL.\n\n"
        "Example: C:\\Games\\ELDEN RING\\Game\\oo2core_6_win64.dll, or press Find. Risk: without the "
        "DLL the file is about a third larger, enough to exceed the game's size limit on a big mod."
    ),
    "archives": (
        "The message folder whose item text receives the new weapon names.\n\n"
        "Making somber weapons infusable adds new weapon names, and the game shows a placeholder for "
        "a name it does not have. Names are written into the message archive of each folder given; "
        "empty uses the English copy that comes with the program.\n\n"
        "Example: point it at a mod's msg folder so the names match that mod's items. Risk: patching "
        "only the English archive leaves a French or Japanese game showing English names."
    ),
    "seed": (
        "Fixes the random seed, so a run can be repeated exactly.\n\n"
        "The same seed with the same options and the same input gives the same items, drops, prices "
        "and stats. With nothing entered a fresh seed is drawn, and the number used is printed in "
        "the log and in mapping.txt.\n\n"
        "Example: seed 12345 run twice gives two identical results. Risk: a seed only repeats while "
        "the input and the options stay the same."
    ),
    "compression": (
        "Chooses how the output is compressed: auto, kraken, zstd or leviathan.\n\n"
        "kraken is the default and the game's own format, and needs the Oodle DLL. auto picks kraken "
        "when that DLL is found and zstd when it is not. leviathan is a little smaller and slower, "
        "and zstd needs no DLL but writes a file about a third larger.\n\n"
        "Example: the same content measured 1.59 MB as kraken and 2.16 MB as zstd. Risk: a zstd file "
        "can exceed the game's size limit and be refused before writing."
    ),
    "compression_level": (
        "Chooses how much work the encoder spends: fast or max.\n\n"
        "max is the default and makes the smallest file, which leaves the most room under the size "
        "check, but takes one to four minutes. fast finishes in seconds and makes a file about 20% "
        "larger, which is handy for trying seeds.\n\n"
        "Example: fast wrote 1.92 MB in 7 seconds, max wrote 1.59 MB in 155 seconds. Risk: fast on a "
        "large mod can exceed the limit, and the file is then not written."
    ),
    "repack": (
        "Reads the input and writes it back with nothing changed.\n\n"
        "Some tools produce a regulation.bin the game rejects at startup. Reading such a file and "
        "writing it back gives a file the game accepts while every value stays identical. No "
        "randomization runs and every other option is ignored.\n\n"
        "Example: a Fog Gate Randomizer output that crashed on game 1.17.1 loads after a repack. "
        "Risk: a repack fixes the container, not a value the game cannot read."
    ),
    "dry_run": (
        "Runs every step and prints the reports without writing a file.\n\n"
        "The seed, the options and the values are used exactly as in a real run, and the console "
        "shows the same summary, but nothing is written or compressed, so a run costs seconds "
        "instead of minutes. The Preview button does the same.\n\n"
        "Example: preview a new seed, read the drops, then run for real once the world looks right. "
        "Risk: no report files are written, only the console summary."
    ),
    "no_reports": (
        "Skips the plain-text report files next to the output.\n\n"
        "A normal run writes mapping.txt, weapons.txt, drops.txt and the rest, the exact record of "
        "what changed and the only way to see which item received which effect. The console summary "
        "is printed either way.\n\n"
        "Example: a 780-line weapons.txt lists every weapon with its new numbers. Risk: without "
        "mapping.txt a seed cannot be inspected afterwards, only rebuilt from its number."
    ),
    "max_size": (
        "The size the output must stay under, in bytes.\n\n"
        "Elden Ring reads its regulation through a save blob of 2,359,296 bytes, so that is the "
        "default and a larger output is refused rather than written. An input already larger than "
        "that may stay at its own size, which is how Elden Ring Reforged ships 3.03 MB.\n\n"
        "Example: with a 3,031,632-byte input the run may write up to that size. Risk: raising the "
        "limit on a loader that does not accept it gives a file the game will not open."
    ),
    "simulate": (
        "Builds the tables, prints N random kills and writes nothing.\n\n"
        "The passes run exactly as in a real run with the same seed, then N random enemies are "
        "rolled and each one's drop is printed, including a weapon's affinity and upgrade level. "
        "Nothing is written or compressed.\n\n"
        "Example: simulate 20 prints twenty lines such as Rat -> Short Sword +3. Risk: it shows this "
        "seed, not every seed."
    ),

    # ------------------------------------------------------------------ consumables and spells
    "goods": (
        "Shuffles what every usable item does when it is used.\n\n"
        "Pots, greases, meats, boluses, throwing tools and usable key items all take part, while "
        "each item's name and icon stay where they are. Turning it off leaves the items exactly as "
        "the game shipped them.\n\n"
        "Example: a Fire Grease heals instead of greasing the weapon, and a pot casts a glintstone "
        "shard. Risk: an item can end up far stronger or far weaker than its name suggests."
    ),
    "mode": (
        "Chooses how the shuffled effects are handed out: shuffle or random.\n\n"
        "shuffle deals the effects out like a pack of cards, so every effect lands on exactly one "
        "item and nothing keeps its own. random lets every item draw on its own, so effects repeat "
        "and some are missing. The same choice applies to spells.\n\n"
        "Example: with shuffle, 242 usable items receive 242 different effects. Risk: random can "
        "remove an effect from the world entirely."
    ),
    "include_flasks": (
        "Lets the two healing flasks take part in the consumable shuffle.\n\n"
        "The Flask of Crimson Tears and the Flask of Cerulean Tears normally heal, and they are kept "
        "out of the pool by default so a run always has healing. With this on they can receive "
        "another item's effect, and another item can receive their healing.\n\n"
        "Example: a Golden Rune heals for a flask's worth instead of giving runes. Risk: a run can "
        "start with no healing flask until one that heals is found."
    ),
    "include_remembrances": (
        "Lets remembrances take part in the consumable shuffle.\n\n"
        "A remembrance is used to obtain a boss weapon or a large amount of runes. With this on, a "
        "remembrance can receive another item's effect and an ordinary item can receive the runes. "
        "The weapon trade at Enia is untouched.\n\n"
        "Example: using a remembrance applies a grease instead of granting 50,000 runes. Risk: a "
        "remembrance still buys its boss weapon."
    ),
    "goods_quantity": (
        "Shuffles how many of an item a pickup gives and you can carry.\n\n"
        "The two numbers move together from one stackable item to another, so they always stay "
        "consistent, and only items that already stack take part.\n\n"
        "Example: Festering Bloody Finger at 99 carried and 99 per pickup becomes 999 and 999. "
        "Risk: a consumable can arrive in a stack of one, which makes it scarce rather than generous."
    ),
    "split_anim": (
        "Chooses where the use animation comes from: none, same or any.\n\n"
        "none keeps the animation attached to the effect, so a pot is still thrown. same takes the "
        "animation from another item of the same class, so thrown items stay thrown. any lets any "
        "item donate the animation, so a pot can be eaten. The same split applies to spells.\n\n"
        "Example: with same, a pot whose effect now heals is still thrown and bursts into healing. "
        "Risk: any is untested in game, and an item can play no animation or refuse to be used."
    ),
    "spells": (
        "Shuffles which effect each sorcery and incantation casts.\n\n"
        "Every spell keeps its name, icon and category and receives another spell's complete effect, "
        "including its costs and requirements. The cast animation travels with that effect by "
        "default, so the receiver plays the donor's motion.\n\n"
        "Example: Glintstone Pebble heals and a breath attack fires a glintstone shard. Risk: an "
        "effect can land on an animation whose hitbox it does not have. Randomize spell stats is a "
        "separate step that overwrites the numbers afterwards."
    ),
    "spell_stats": (
        "Redraws what every sorcery and incantation costs and requires.\n\n"
        "Each spell gets new FP and stamina costs, new Intelligence, Faith and Arcane requirements, "
        "and one memory slot. It runs on its own with Shuffle spell effects off; with both on, it "
        "runs after the effect shuffle and replaces the costs that shuffle brought in.\n\n"
        "Example: a comet that cost 40 FP and needed 60 Intelligence now costs 22 FP and a far lower "
        "requirement. Risk: a late-game requirement can sit on a cheap, early spell."
    ),

    # ------------------------------------------------------------------ prices and shops
    "random_shop_stock": (
        "Fills every merchant slot with a different item of the same kind of stock.\n\n"
        "A slot that sold smithing stones can sell a weapon, and the next seed gives it something "
        "else. The price and stock limit stay on the slot, so the new item sells at the old price. "
        "A shop never repeats an item it already stocks.\n\n"
        "Example: a smithy's first weapon slot sells a Lordsworn's Greatsword at the price of the "
        "dagger it replaced. Risk: the stock is fixed for the run."
    ),
    "shop_stock_kinds": (
        "Chooses which kinds of item merchants may sell.\n\n"
        "Weapons, armor, talismans, goods and Ashes of War can be ticked independently, and an empty "
        "selection means all five, which is the default. Talismans are stocked from their names, so "
        "they work without the accessory names.\n\n"
        "Example: ticking weapons and armor only turns every merchant into a gear seller. Requires "
        "Randomize what shops sell."
    ),
    "shop_stock_target": (
        "Sets how many slots a filled-up small general shop gets.\n\n"
        "With stock randomization on, small general shops are topped up to this target, so players "
        "see that many sellable items instead of the usual ten. A shop needs at least four eligible "
        "slots and two kinds of stock. Default is 40.\n\n"
        "Example: 60 gives a general shop up to sixty sellable items. Risk: an unusually large shop "
        "can show a stock no vanilla merchant had. Requires Randomize what shops sell."
    ),
    "random_prices": (
        "Shuffles what shops charge.\n\n"
        "Every goods slot of every shop receives another slot's rune price, so a slot filled by "
        "another randomizer is priced too. Turning it off leaves prices exactly as the game shipped "
        "them.\n\n"
        "Example: a Golden Rune [4] that cost 12,000 runes now costs 800. Risk: a rune that costs 800 "
        "makes levelling cheap for the whole run."
    ),
    "price_mode": (
        "Chooses how buy prices are rolled: shuffle or range.\n\n"
        "shuffle permutes the prices that already exist, so no price is invented and a shop's total "
        "cost stays roughly the same. range draws a fresh price for every entry between the two "
        "limits, rounded to look like a shop price.\n\n"
        "Example: range 500 to 20,000 asks 640 runes for a pot and 15,000 for a rune. Requires "
        "Shuffle shop prices."
    ),
    "price_min": (
        "Range method: the lowest buy price that may be drawn.\n\n"
        "Left blank, the cheapest price that exists today is used, so the draw starts from the "
        "game's own floor. The value applies to every slot of every shop, including weapons when "
        "they are sold.\n\n"
        "Example: 100 means no shop asks less than 100 runes for anything. Requires Shuffle shop "
        "prices, set to range."
    ),
    "price_max": (
        "Range method: the highest buy price that may be drawn.\n\n"
        "Left blank, the most expensive price that exists today is used. The number is the ceiling "
        "of the draw, not a guarantee, so most items land well below it.\n\n"
        "Example: 20,000 means nothing costs more than 20,000 runes. Risk: the minimum cannot be "
        "above the maximum. Requires Shuffle shop prices, set to range."
    ),
    "sell_prices": (
        "Also shuffles what merchants pay for goods.\n\n"
        "Buy and sell prices are drawn independently, so an item can sell for more than the shop "
        "asks for it. With this off, only the buy price changes and every sell value stays as the "
        "game shipped it.\n\n"
        "Example: a shop asks 900 runes for a pot and pays 1,200 for it. Requires Shuffle shop "
        "prices."
    ),
    "sell_min": (
        "Range method: the lowest sell price that may be drawn.\n\n"
        "Left blank, the lowest sell value that exists today is used. The value applies to the goods "
        "pool, and to weapons, armor and Ashes of War when Include weapons, armor and Ashes of War "
        "is on.\n\n"
        "Example: 1 means a merchant always pays at least one rune. Requires Shuffle shop prices, "
        "Shuffle sell prices too, and the range method."
    ),
    "sell_max": (
        "Range method: the highest sell price that may be drawn.\n\n"
        "Left blank, the highest sell value that exists today is used. A high ceiling makes selling "
        "loot a source of runes, which changes the economy far more than a price shuffle does.\n\n"
        "Example: 9,999 means the richest merchant pays 9,999 runes for anything. Requires Shuffle "
        "shop prices, Shuffle sell prices too, and the range method."
    ),
    "sell_equipment": (
        "Lets weapons, armor and Ashes of War join the sell-price shuffle.\n\n"
        "Merchants normally buy only goods. With this on, weapon, armor and Ash of War sell values "
        "are shuffled in three separate pools, and every affinity of a weapon gets the same new "
        "value so one weapon does not sell at ten prices.\n\n"
        "Example: a +10 Lordsworn's Greatsword that sold for 1,200 runes now sells for 48,000. "
        "Requires Shuffle shop prices."
    ),

    # ------------------------------------------------------------------ weapons
    "weapons": (
        "Switches the four weapon options on or off together.\n\n"
        "A shortcut for the command line that turns on Make somber weapons infusable, Shuffle "
        "movesets, Random default skill and affinity, and Randomize weapon stats at once. The window "
        "shows those four options individually.\n\n"
        "Example: the weapons shortcut is the same as passing all four. Risk: it cannot switch only "
        "three on, so use the individual options for that."
    ),
    "somber_infusable": (
        "Gives somber and unique weapons twelve affinities and Ashes of War.\n\n"
        "A somber weapon normally has one affinity; this completes it to twelve, so it can be Heavy, "
        "Occult or any other, and can carry an Ash. Weapons that cannot be reinforced at all are "
        "left alone.\n\n"
        "Example: a somber Longsword becomes a 13-affinity weapon that can be Heavy or Occult and "
        "carry Lion's Claw. Risk: the added affinities are new, so a save made before the change "
        "does not know them."
    ),
    "random_weapon_onhit_shuffle": (
        "Swaps the on-hit effects between weapons of the same class.\n\n"
        "A weapon that caused blood loss can take another's frostbite, and the effect text moves "
        "with it, so the inventory description matches what the weapon actually causes. Held "
        "effects and weapon numbers are not touched.\n\n"
        "Example: a Longsword that caused blood loss takes another sword's frostbite, text included. "
        "Risk: a class can end up with a status its members rarely caused."
    ),
    "random_weapon_holder_shuffle": (
        "Swaps the held effect between weapons of the same class that already have one.\n\n"
        "A held effect is what a weapon grants while equipped, such as a shield that blocks for "
        "less stamina. Only weapons that already carry one take part, so a plain dagger never gains "
        "a shield's always-on effect.\n\n"
        "Example: a shield that blocks for less stamina takes another shield's held effect. Risk: "
        "a held effect can look odd on another weapon of the class."
    ),
    "random_weapon_status_roll": (
        "Gives every weapon zero to two real statuses.\n\n"
        "Each weapon can roll none, one or two, drawn from real statuses that suit it, and the "
        "matching effect text is written with each. A weapon never repeats a status family, and a "
        "quarter of weapons get none.\n\n"
        "Example: a Dagger rolls frostbite and scarlet rot, while a Heavy Dagger rolls nothing. "
        "Risk: a weapon can lose its usual status or gain a rarer one."
    ),
    "random_loot_effects": (
        "Limits the chaotic status draw to weapons that can be found as loot.\n\n"
        "A scope switch rather than a second step: it needs Roll chaotic statuses and narrows that "
        "step to the weapons found in enemy drops and chests. Shop stock and starting weapons then "
        "keep their identity.\n\n"
        "Example: a looted Longsword causes frostbite while the Longsword a merchant sells stays "
        "ordinary. Risk: a loot weapon can share a status with another. Requires Roll chaotic "
        "statuses."
    ),
    "random_default_ash": (
        "Gives every weapon a random default skill and randomizes the affinity of found weapons.\n\n"
        "Each weapon receives an Ash of War as its default skill, drawn only from ashes that "
        "animate with it, so the skill works the moment the weapon is picked up. Weapons from "
        "chests, shops and starting classes also get a random affinity.\n\n"
        "Example: two Longswords, one Keen with Quickstep and one Heavy with Lion's Claw. Risk: a "
        "weapon's default skill can be one the player has not found yet, which is harmless."
    ),
    "random_stats": (
        "Redraws the numbers of every weapon.\n\n"
        "Damage, critical, poise, stamina cost, guard negation, requirements, scaling and status "
        "build-up are all redrawn, for bows and catalysts as well as melee. Every affinity is drawn "
        "separately, so one weapon at two infusions really is two weapons.\n\n"
        "Example: Longsword (Keen) rolls 118 physical, Longsword (Heavy) rolls 141. Risk: a "
        "low-tier weapon can roll better numbers than a high-tier one."
    ),
    "req_mode": (
        "Chooses how weapon requirements are rolled: tight, normal, wild, polarized or low.\n\n"
        "tight, normal and wild keep a weapon in its own weight class with a growing spread. "
        "polarized keeps only the weapon's own attributes and pushes them to the extremes, so a "
        "STR/DEX weapon becomes very STR or very DEX. low pulls every requirement down hard, so a "
        "fresh character can wield almost anything it finds.\n\n"
        "Example: low turns a 50-Dexterity endgame sword into a 20-Dexterity one. Risk: low makes "
        "heavy weapons usable early, which can trivialise the first hours. Requires Randomize "
        "weapon stats."
    ),
    "stat_groups": (
        "Chooses which weapon numbers are redrawn.\n\n"
        "Attack covers damage, guard covers damage negation and guard boost, requirements covers the "
        "attribute minimums, scaling covers the letters and their weights, effects covers critical, "
        "poise and status build-up, and stamina covers the stamina cost. With none ticked all six "
        "are rolled.\n\n"
        "Example: ticking attack and scaling only changes how a weapon hits, never what it asks "
        "for. Risk: clearing every box does not mean change nothing, it means all six. Requires "
        "Randomize weapon stats."
    ),
    "stamina_rate": (
        "The range the stamina cost multiplier is drawn from.\n\n"
        "Every weapon's stamina cost is multiplied by a value inside this range, written low then "
        "high, and the cost is normalised so the first light attack costs the weapon's base cost "
        "times the multiplier. 0 allows a free attack and 2.0 doubles the cost. Default is 0.8 to "
        "1.2.\n\n"
        "Example: 0.5 to 1.5 means no weapon costs more than one and a half times its usual "
        "stamina. Risk: a value near 0 makes a heavy weapon cost nothing to swing. Requires "
        "Randomize weapon stats."
    ),
    "weapon_names": (
        "Where the names of the new affinities are written.\n\n"
        "Making somber weapons infusable adds twelve affinities per weapon, and the game shows a "
        "placeholder for one it cannot name. A name and description are written for each new "
        "affinity into the message archive of every folder given, using the word each language "
        "already uses. A name that already exists is never overwritten.\n\n"
        "Example: Heavy Longsword, Keen Longsword through Occult Longsword. Risk: a folder from a "
        "different game version is refused rather than written. Requires Make somber weapons "
        "infusable."
    ),
    "no_weapon_names": (
        "Makes somber weapons infusable without writing any message archive.\n\n"
        "The twelve added affinities then appear in game with a placeholder name instead of Heavy "
        "Longsword. This keeps a mod folder free of a message directory, which matters when another "
        "mod already owns that folder.\n\n"
        "Example: a run that only wants the extra affinities for testing uses this. Risk: every new "
        "affinity shows a placeholder, so the inventory is hard to read. Requires Make somber "
        "weapons infusable."
    ),
    "random_movesets": (
        "Gives every melee weapon and shield another weapon's moveset.\n\n"
        "A moveset is the swing, the timing and the hitbox. With this on a Longsword can swing like "
        "a greatsword, a dagger like a colossal sword and a shield like a mace. Shields swap only "
        "with shields and bows only with bows, so a left-hand shield still guards.\n\n"
        "Example: a Short Sword swings with the slow rhythm of a colossal sword while keeping a "
        "short sword's damage. Risk: a slow moveset on a fast weapon makes it feel worse, which "
        "Weapon type follows the moveset can partly offset."
    ),
    "moveset_mode": (
        "Chooses how the new movesets are handed out: affinity, bound or weapon.\n\n"
        "affinity draws a separate moveset for every affinity, so one Longsword's Heavy and Keen "
        "can move differently. bound keeps only the affinities each Ash of War can animate. weapon "
        "gives one moveset to the whole weapon and changes its type to match.\n\n"
        "Example: affinity is the most chaotic, weapon the most coherent. Risk: affinity can leave "
        "an affinity no Ash of War animates. Requires Shuffle movesets."
    ),
    "moveset_variety": (
        "Bound mode: how many animation styles each affinity owns.\n\n"
        "1 gives every weapon of an affinity the same moveset. 3 is the default and mixes three "
        "styles per affinity. A higher number mixes more styles but leaves fewer affinities that "
        "an Ash of War can animate.\n\n"
        "Example: 2 gives two styles per affinity, so a Heavy Longsword and a Heavy Dagger may "
        "share one. Risk: above 3 or 4 some ashes end up with fewer usable affinities. Requires "
        "Shuffle movesets, set to bound."
    ),
    "keep_standard": (
        "Affinity mode: leaves each weapon's own Standard affinity alone.\n\n"
        "The weapon keeps its original moveset at +0 and only the infused affinities are "
        "randomized, so a weapon found plain still feels like itself. Bound, weapon and bow "
        "movesets always override Standard, so this has no effect there.\n\n"
        "Example: a Longsword at +0 swings normally, at Heavy it swings like a hammer. Risk: none, "
        "this is a conservatism switch. Requires Shuffle movesets, set to affinity."
    ),
    "shield": (
        "Chooses what shields may swap movesets with: shields, none or all.\n\n"
        "shields keeps the swap inside the four shield animation sets and never gives a shield's "
        "moveset to a weapon, so a left-hand shield still blocks. none leaves shields untouched. "
        "all lets shields and weapons swap freely.\n\n"
        "Example: shields gives a kite shield that bashes like a greatshield. Risk: all can make "
        "a left-hand shield attack instead of guarding, which breaks a block build. Requires Shuffle "
        "movesets."
    ),
    "bow": (
        "Chooses what bows, crossbows and ballistae may swap movesets with: bows or none.\n\n"
        "bows keeps the swap inside the bow class, with ammunition unchanged, so a longbow can draw "
        "like a crossbow but still uses arrows. none leaves the class untouched.\n\n"
        "Example: a short bow that draws and fires like a greatbow, still using arrows. Requires "
        "Shuffle movesets."
    ),
    "weptype": (
        "Makes the weapon type the game sees follow the moveset.\n\n"
        "Each randomized weapon takes the donor's type, so the smithing station lists Ashes that "
        "animate with the animation the weapon actually has. This is automatic in weapon moveset "
        "mode; in affinity and bound modes it is this option that turns the type change on. Bows "
        "and shields keep their own rules.\n\n"
        "Example: a weapon that swings like a hammer is listed as a hammer, so only hammer Ashes "
        "appear. Risk: the game's save checks have not been tested against every type change, so "
        "save before switching. Requires Shuffle movesets."
    ),

    # ------------------------------------------------------------------ armour and talismans
    "random_armor_fresh": (
        "Rolls every armor piece's numbers again instead of swapping them.\n\n"
        "Each piece is drawn inside the range its own slot uses in the game, so a helm rolls like a "
        "helm and a chest piece like a chest piece. No two pieces share a stat block, and a starter "
        "piece can roll near a late-game one.\n\n"
        "Example: the Iron Helmet's 0.972 negation becomes 0.952 and its 8.1 weight becomes 11.5. "
        "Risk: a light set can roll heavy, and Shuffle armor stats widens the spread further."
    ),
    "armour_keep_sets": (
        "Keeps armor sets consistent when their numbers are rolled again.\n\n"
        "Pieces that share a set name, such as Knight Helm, Knight Armor, Knight Gauntlets and "
        "Knight Greaves, are scaled by one factor instead of being rolled separately, so the set "
        "keeps its balance. Turning it off rolls every piece on its own.\n\n"
        "Example: a Knight set stays a knight set, with all four pieces moving up or down together. "
        "Risk: with it off one piece can roll well and another uselessly. Requires Randomize armor "
        "stats."
    ),
    "random_armor": (
        "Swaps armor numbers between pieces of the same slot.\n\n"
        "Every value, including damage negation, resistances, poise and weight, is swapped among the "
        "pieces that occupy the same slot, so a helm receives another helm's numbers and no value "
        "is invented.\n\n"
        "Example: the Iron Helmet's 0.972 negation and 8.1 weight become the Kaiden Helm's 0.942 "
        "and 3.8. Risk: a plain-looking piece can end up with excellent negation, which is the "
        "point of the shuffle."
    ),
    "random_talismans": (
        "Gives every talisman another talisman's effect and numbers.\n\n"
        "Whole talismans are swapped, so every talisman keeps its name and icon while receiving "
        "another's effect and values. The icon stays with the name, so a talisman can show the icon "
        "of the effect it received.\n\n"
        "Example: Erdtree's Favor +2 carries the numbers of Dragoncrest Greatshield Talisman +3. "
        "Risk: the icon belongs to the name, so a talisman can show an icon that does not match its "
        "effect."
    ),
    "random_flask_locations": (
        "Moves the two healing flasks somewhere else in the world.\n\n"
        "The Flask of Crimson Tears and the Flask of Cerulean Tears are placed at a random pickup, "
        "boss reward, gift or merchant, and whatever was there moves to the first Site of Grace "
        "instead. Chance drops, map fragments and one-time rewards are never used.\n\n"
        "Example: the flask that stood at the Stranded Graveyard becomes a boss reward in Caelid. "
        "Risk: without a region restriction both flasks can end up late in the game."
    ),
    "flask_where": (
        "Chooses where the two flasks may end up: anywhere, overworld or early.\n\n"
        "anywhere allows any real location, such as a pickup, a boss reward, a gift or a merchant. "
        "overworld keeps them out of dungeons, caves, catacombs, evergaols and the late-game "
        "regions. early keeps them in the regions reached first, such as Limgrave, the Weeping "
        "Peninsula, Stormveil, Murkwater, Agheel Lake and Liurnia.\n\n"
        "Example: early puts the Crimson Tears in a Limgrave pickup and the Cerulean Tears in a "
        "Liurnia merchant's stock. Risk: early fails loudly when a region has no eligible spot. "
        "Requires Move the two flasks."
    ),
    "start_bell": (
        "Starts the game with the Spirit Calling Bell.\n\n"
        "The bell is normally bought from the Twin Maiden Husks. This hands it out with the flasks "
        "at the very start, which matters in a fog gate run where the hub may be out of reach "
        "early.\n\n"
        "Example: a new character begins with the flasks and the bell already in the inventory."
    ),
    "start_lantern": (
        "Starts the game with the Lantern.\n\n"
        "The nomadic merchants sell the Lantern in Liurnia and the Weeping Peninsula, which a fog "
        "gate run may not reach early. This hands it out with the flasks at the start, so dark "
        "caves are lit from the first minute.\n\n"
        "Example: a character begins with the Lantern and no runes spent on it."
    ),

    # ------------------------------------------------------------------ loot and drops
    "random_enemy_drops": (
        "Gives every enemy extra random loot from the game's own item pools. By default the usual "
        "drops stay put and the extra dice are added after them.\n\n"
        "Each die has its own chance of producing an item, so a kill can give its usual loot, "
        "nothing extra, or several extra items. Items come from five weighted categories, a kill "
        "never repeats an item, and one-time rewards are left untouched.\n\n"
        "Example: 3 rolls at 10% add nothing on 73% of kills and one item on 24%. Risk: a boss can "
        "drop something trivial."
    ),
    "enemy_drop_mode": (
        "Chooses whether extra dice are added to the usual drops or replace them.\n\n"
        "add, the default, leaves every usual item and one-time reward untouched and puts the dice "
        "in new space after them. replace is the old behaviour: the drops are emptied and refilled "
        "until exactly the requested number of dice remain.\n\n"
        "Example: choose replace to reproduce an older seed's drops exactly, or add to keep quest "
        "drops while making enemies more generous. Risk: each add run adds another set of dice, so "
        "repeating it on an already-randomized input adds more loot."
    ),
    "enemy_drop_rolls": (
        "The number of independent dice added to each enemy's drop.\n\n"
        "Every die uses Chance per roll. With the default add mode the usual drops are untouched and "
        "these dice are extra, so 0 or nothing entered adds one guaranteed item on top of whatever the "
        "enemy already dropped. In replace mode 0 gives exactly one guaranteed item instead.\n\n"
        "Example: 3 rolls at 25% average 0.75 extra items per kill. Risk: many rolls mean many "
        "upgrade-level rolls, so high-level gear becomes more common. Requires Randomize enemy "
        "drops."
    ),
    "enemy_drop_chance": (
        "How often each added drop die produces an item, in percent.\n\n"
        "From 1 to 100, applied to every die including the first, so a die is a guaranteed item at "
        "100 and never lands at 0. With the default add mode the usual drops stay exactly as they "
        "were, so this chance only governs the extra items.\n\n"
        "Example: with add mode, 3 extra dice at 10% give no extra item on about 72% of kills. "
        "Risk: raising the chance also raises how often uniques and upgrade materials appear. "
        "Requires Randomize enemy drops."
    ),
    "enemy_drop_kinds": (
        "Chooses which kinds of item a random enemy drop can be.\n\n"
        "Weapons, armor, talismans, goods and Ashes of War can be ticked independently, and an empty "
        "selection means all five, which is the default. Rewards that grant a key item are left "
        "alone whatever this says.\n\n"
        "Example: ticking weapons and armor only turns every enemy into a gear piñata and removes "
        "consumable clutter. Requires Randomize enemy drops."
    ),
    "unique_drops": (
        "Allows unique weapons to appear in random enemy drops.\n\n"
        "Off by default: with it off no random drop is ever a unique weapon, whatever the rate says. "
        "When on, every item that drops rolls the unique rate, and a hit replaces the ordinary draw "
        "with a unique weapon that cannot be infused or reinforced.\n\n"
        "Example: at 3% and 3 rolls at 25%, about one unique appears every 44 kills. Risk: because "
        "the roll happens per item rather than per kill, a low drop chance keeps uniques rare even "
        "at a high rate. Requires Randomize enemy drops."
    ),
    "unique_rate": (
        "How often a dropped item is a unique weapon, in whole percent.\n\n"
        "From 1 to 20, rolled once per item that actually drops rather than once per kill, so the "
        "effective frequency is the drop rate multiplied by this value. This is greyed out unless "
        "Rare unique weapons is on.\n\n"
        "Example: at 10% with 3 rolls at 25%, a unique shows up about every 13 kills. Risk: at 20% "
        "uniques stop feeling special. Requires Randomize enemy drops and Rare unique weapons."
    ),
    "material_drops": (
        "Lets enemies drop upgrade materials now and then.\n\n"
        "Each item that drops has an 8% chance to be a smithing stone instead of the ordinary draw, "
        "in a stack of one to five. The material roll happens before the unique roll, so one drop "
        "cannot be both.\n\n"
        "Example: with 3 rolls at 25%, a kill has a 6% chance of a material, about one every 17 "
        "kills. Risk: with both rare options on, the effective unique rate falls by 8%. Requires "
        "Randomize enemy drops."
    ),
    "random_loot_levels": (
        "Gives the weapons the game hands out a random upgrade level.\n\n"
        "A weapon's level is normally +0 in chests, boss rewards, shops and enemy drops. This draws "
        "a new level for those, against the weapon's own ceiling: +25 for a normal weapon, +10 for "
        "a somber weapon, and none for a unique weapon that cannot be reinforced. Different stats "
        "on every pickup rerolls the level again on each pickup.\n\n"
        "Example: a Longsword that drops at +5 and another copy at +0. Risk: every drop rolls the "
        "level again, so a generous drop setting produces more high levels."
    ),
    "loot_rarity": (
        "Chooses how dropped weapon upgrade levels are rolled: even, common or legendary.\n\n"
        "common is the default. The curve picks a band of the weapon's own ceiling first, then a "
        "level inside it. common favours the low bands, legendary favours the high ones, and even "
        "makes every level equally likely.\n\n"
        "Example: with common, about one drop in a hundred reaches +20 or better on a +25 weapon. "
        "Risk: the level is rolled per drop, so a generous drop rate produces far more top-end "
        "gear. Requires Random upgrade levels on loot."
    ),
    "loot_boss_bonus": (
        "Chooses how much better bosses roll their dropped weapon level: same, better or best.\n\n"
        "better is the default. better nudges a boss's level up within the zone's ceiling, best puts "
        "it in the top band, and same treats it like any other drop. This changes only the level, "
        "not which weapon or affinity is rolled.\n\n"
        "Example: with best, a boss in a mid-game zone is far more likely to hand out a high-level "
        "weapon. Risk: best can hand a very strong weapon to an early boss. Requires Random upgrade "
        "levels on loot."
    ),
    "loot_max_level": (
        "The highest upgrade level a dropped weapon may roll.\n\n"
        "An empty value or 0 means no cap, so a weapon can reach its own ceiling: +25, or +10 for a "
        "somber weapon. A number lowers every weapon's ceiling to that value, which is the simplest "
        "way to keep a run from handing out endgame gear in Limgrave.\n\n"
        "Example: 10 keeps every drop at +10 or lower, somber weapons included. Risk: a cap below "
        "a weapon's own maximum makes the top of its curve unreachable. Requires Random upgrade "
        "levels on loot."
    ),
    "zone_loot_levels": (
        "Scales weapon upgrade levels with the area the loot is found in.\n\n"
        "Limgrave, Stormveil and the Weeping Peninsula may reach about +3 of +25; Liurnia, Caelid "
        "and Altus about +7; the Mountaintops, Haligtree and Farum Azula about +13; the Land of "
        "Shadow the full +25. Somber weapons get the same shares of +10. Enemy drops belong to an "
        "enemy, so only chests, boss rewards, gifts and shops scale.\n\n"
        "Example: an early chest can hold a +3 weapon while a Haligtree chest can reach +13. Risk: "
        "unknown and NPC locations are treated as mid-game. Requires Random upgrade levels on loot."
    ),
    "random_weapon_drops": (
        "Moves weapons to other enemies without changing the weapons themselves.\n\n"
        "Every weapon keeps its affinity, upgrade level and numbers, and only where it is found "
        "changes, so any enemy can drop any weapon. Enemy drops, chests, boss rewards, gifts and "
        "weapon shops take part, and one-time rewards are never moved.\n\n"
        "Example: a Longsword +5 that was a chest reward becomes a drop from a rat. Risk: a "
        "powerful weapon can end up behind a trivial enemy."
    ),
    "random_dropped_weapons": (
        "Rerolls which weapon each loot slot contains, without moving the slot.\n\n"
        "This changes what a slot holds, not where the slot is: every weapon slot in enemy drops "
        "and chests is redrawn from the weapons the world hands out. Slots take distinct weapons "
        "where the world has them. The lot and its other items are unchanged.\n\n"
        "Example: an Omen Cleaver drop can become a different random weapon. Risk: it changes what "
        "drops, not what the weapon rolls like. Use Reroll weapons in shop stock to extend it to "
        "merchants."
    ),
    "random_dropped_shop_weapons": (
        "Rerolls the weapon slots of every weapon shop.\n\n"
        "The weapon each merchant slot sells is redrawn from the weapons the world has, so what you "
        "buy changes every run. Only weapon slots are touched; the shop's other slots are "
        "unchanged.\n\n"
        "Example: a weapon shop sells a different random weapon every run. Risk: none, the stock is "
        "the run's random draw. Requires Randomize dropped weapons."
    ),
    "loot_variants": (
        "Rerolls a weapon or armour piece on every pickup, so five copies of one item are five "
        "different rolls.\n\n"
        "This is the per-pickup option and it stands on its own: it writes a file, and the optional "
        "loot-variants DLL does the rest. It covers weapons (affinity, level and Ash) and armour "
        "(reinforcement level, plus optional stat variants and a weak effect). It does not need "
        "Randomize enemy drops, Move weapons, Randomize dropped weapons or any weapon-stat switch. "
        "Install the DLL with Install DLL and keep that file beside it.\n\n"
        "Example: looting the same sword five times gives five different rolls. Risk: without the "
        "DLL the regulation is still complete and the file is simply unused, and after a game "
        "update the DLL must be rebuilt."
    ),
    "ash_chance": (
        "Sets how often a rerolled weapon pickup also mounts an Ash of War.\n\n"
        "This is a sub-option of Different stats on every pickup: it only matters when that option "
        "is on and the loot-variants DLL is installed. The game already draws a fresh affinity and "
        "level for every weapon; this adds a random Ash that fits, so the skill always animates. "
        "Zero turns it off and 100 mounts one on every pickup.\n\n"
        "Example: 50 means about half of your sword pickups carry an Ash. Risk: the setting lives "
        "in that file, so the DLL's own settings can still override it. Requires Different stats "
        "on every pickup."
    ),
    "armor_variants": (
        "Per pickup: how many stat variants each armour piece can roll.\n\n"
        "This is a sub-option of Different stats on every pickup and needs the loot-variants DLL: "
        "enter 1 to 8, or leave it blank for none. Each variant keeps the same model, icons, slot "
        "and name, and the game draws one on each pickup, on top of the ordinary +0 to +10 "
        "reroll.\n\n"
        "Example: four variants of the same helm give four defence profiles under one model. "
        "Risk: each extra variant costs about 416 bytes before compression. Requires Different "
        "stats on every pickup and the loot-variants DLL."
    ),
    "armor_variant_stats": (
        "Per pickup: which armour numbers the stat variants may change.\n\n"
        "This is a sub-option of Different stats on every pickup: it only takes effect when that "
        "option is on, the loot-variants DLL is installed and Per pickup: stat variants per piece "
        "is between 1 and 8. Unticked groups keep the original values, and no groups selected "
        "means every group. Negation covers the eight damage types, resistance the seven status "
        "resistances, poise durability, and weight how heavy the piece is.\n\n"
        "Example: negation plus resistance gives different protection but identical poise and "
        "weight. Risk: wide ranges produce unusual pieces. Requires Different stats on every "
        "pickup and the loot-variants DLL."
    ),
    "armor_effects": (
        "Per pickup: lets armour carry a weak effect, like a talisman but much milder.\n\n"
        "This is a sub-option of Different stats on every pickup: when Per pickup: stat variants "
        "per piece is set, each piece may roll one weak buff while it is worn, such as a little "
        "more stamina recovery or a small resistance. The effect is drawn from real, low-strength "
        "buffs, so armour never grants a full talisman's power and never inflicts a status.\n\n"
        "Example: a chest piece that also gives a trickle of stamina recovery. Risk: a piece can "
        "roll an effect that does not match its look. Requires Different stats on every pickup and "
        "the loot-variants DLL."
    ),
    "rarity_labels": (
        "Adds a coloured rarity tag to weapon and armour names.\n\n"
        "Seven tiers are used, from Common through Masterwork, Rare, Epic, Legendary and Mythic to "
        "Unique. A weapon's tier comes from its rarity and its upgrade ceiling, so a fully "
        "infusable +25 weapon is promoted one tier and a weapon that cannot be reinforced is "
        "Unique. The tag is added once, so running twice never stacks labels.\n\n"
        "Example: Iron Helmet (Rare) with Rare in blue in the inventory. Risk: the floor glow under "
        "a dropped item is set by the game from the item type, not the name, so it is not "
        "recoloured."
    ),
    "rarity_color_names": (
        "Colours the entire item name in the rarity colour, not only the tag.\n\n"
        "Off leaves the name plain and only the tag coloured; on wraps the whole name in the same "
        "colour, so a Legendary weapon reads in yellow from end to end. It needs Rarity labels in "
        "item names on, and it is a display choice only.\n\n"
        "Example: a Mythic Longsword shows in orange from end to end. Risk: a very long name in a "
        "narrow menu slot can wrap."
    ),
    "random_armor_drops": (
        "Moves armor to other enemies without changing the armor.\n\n"
        "Every piece keeps its numbers and only the place it drops changes, so a chest piece from "
        "one dungeon can end up on a soldier across the map. Enemy drops, chests and armor shops "
        "take part, and one-time rewards are never moved.\n\n"
        "Example: the Exile Hood from Castle Morne becomes Radahn's Redmane Helm. Risk: a set can "
        "be split across the map, which Move armor sets as a set prevents."
    ),
    "armour_drop_sets": (
        "Moves armor sets as a set instead of piece by piece.\n\n"
        "Pieces that share a set name, such as Knight Helm, Knight Armor, Knight Gauntlets and "
        "Knight Greaves, are moved together, so a whole set is replaced by another whole set and "
        "finding one piece tells a player what the rest is. Turning it off moves each piece on its "
        "own.\n\n"
        "Example: finding the Knight Helm means the other three Knight pieces replaced its set. "
        "Risk: only sets with the same number of pieces swap, so a few sets do not move. Requires "
        "Move armor to random enemies."
    ),
    "random_talisman_drops": (
        "Moves talismans to other enemies without changing the talismans.\n\n"
        "Every talisman keeps its name, effect and numbers, and only the place it is found "
        "changes. Shops are included and one-time rewards are never moved.\n\n"
        "Example: Host's Trick-Mirror from a merchant becomes Lord of Blood's Exultation. Risk: "
        "a talisman a build needs can move behind a late boss."
    ),
    "random_goods_drops": (
        "Moves goods to other enemies without changing the goods.\n\n"
        "Every consumable keeps its effect and stack size, and only the place it drops changes, so "
        "a grease that sat in a chest can end up on a soldier across the map. Enemy drops, chests "
        "and goods shops take part, and one-time rewards are never moved.\n\n"
        "Example: a Golden Rune [4] that was a pickup becomes a boss reward. Risk: a utility item "
        "such as a bolus can become rare."
    ),
    "random_ashes_drops": (
        "Moves Ashes of War to other enemies without changing the ashes.\n\n"
        "Every ash keeps its skill and effects, and only the place it drops changes, so any enemy "
        "can drop any ash. Enemy drops, chests and the shops that sell ashes take part, and "
        "one-time rewards are never moved.\n\n"
        "Example: Lion's Claw that was a boss reward becomes a drop from a soldier. Risk: an ash "
        "needed for a build can move behind much later content."
    ),

    # ------------------------------------------------------------------ ashes of war
    "random_gem_skills": (
        "Gives every Ash of War another ash's skill.\n\n"
        "The skill is the animation and hit logic that plays when the ash is used, so Lion's Claw "
        "can become Sky Shot. Donors are drawn only from ashes that can be mounted on the same "
        "weapon types, so a skill never lands where it could not animate. The ash's name stays with "
        "it.\n\n"
        "Example: Ash of War: Through and Through gains the skill of Rain of Arrows. Risk: a name "
        "and its skill can disagree, which is the point of the shuffle."
    ),
    "random_gem_effects": (
        "Gives every Ash of War another ash's on-hit effects.\n\n"
        "Some ashes add bleed, frostbite, a buff or damage over time when they connect. Those "
        "effects are swapped between ashes with the same weapon-type grouping as the skill shuffle, "
        "and the three slots of one ash always travel together. Only a few dozen ashes carry "
        "effects, so this changes less than the skill shuffle.\n\n"
        "Example: an ash that caused frostbite now causes blood loss. Risk: an ash whose skill does "
        "not hit can carry an effect that never triggers."
    ),

    # ------------------------------------------------------------------ enemies: health and runes
    "random_enemy_hp": (
        "Redraws how much health every enemy has.\n\n"
        "Every enemy with health takes part. shuffle permutes the values that exist, so the world "
        "total is unchanged and a rat can end up with a dragon's health. range draws new values "
        "between two limits, and bands keeps most enemies near their old toughness.\n\n"
        "Example: a soldier with 400 HP next to a boss with 1,200. Risk: shuffle can make a boss "
        "trivial and a rat a wall, though the boss multiplier range can scale bosses back up."
    ),
    "hp_mode": (
        "Chooses how enemy health is rolled: shuffle, range, bands or balanced.\n\n"
        "shuffle permutes the health values that exist. range draws a new value for every enemy "
        "between the two limits. bands gives 50% of enemies 0.5 to 1.5 times their old value, 35% "
        "1.5 to 2.5 times and 15% 2.5 to 4 times. balanced keeps every enemy within 0.75 to 1.5 "
        "times its old value, so there are no bullet sponges and no pushovers.\n\n"
        "Example: range 0 to 200 means nothing has more than 200 HP, bosses included. Requires "
        "Shuffle enemy HP."
    ),
    "hp_min": (
        "Range method: the lowest health value that may be drawn.\n\n"
        "Left blank, the lowest value that exists today is used. Every enemy with health is drawn "
        "above this floor, so a high floor makes the whole game tougher.\n\n"
        "Example: 1 means every enemy can be killed with one hit. Requires Shuffle enemy HP, set to "
        "range."
    ),
    "hp_max": (
        "Range method: the highest health value that may be drawn.\n\n"
        "Left blank, the highest value that exists today is used. The number is the ceiling of the "
        "draw, so a boss and a rat can both land near it, and the rune coupling follows whatever is "
        "rolled.\n\n"
        "Example: 5000 means the hardest fight in the game is a 5,000 HP enemy. Requires Shuffle "
        "enemy HP, set to range."
    ),
    "random_runes": (
        "Redraws how many runes every enemy gives.\n\n"
        "Every enemy's rune bounty is replaced. shuffle permutes the amounts that exist, so the "
        "world total is unchanged and a rat can be worth a dragon. range draws new amounts between "
        "two limits, and bands multiplies each enemy's own bounty by a band.\n\n"
        "Example: a rat worth 40,000 runes and a shardbearer worth 120. Risk: with shuffle a rich "
        "enemy means a poor one somewhere, because the total is fixed."
    ),
    "rune_mode": (
        "Chooses how rune drops are rolled: shuffle, range or bands.\n\n"
        "shuffle keeps the world's total runes and moves them between enemies. range ignores the "
        "existing values and draws new ones between the limits. bands multiplies every enemy's own "
        "bounty by a band: 50% get 0.5 to 1.5 times, 35% get 1.5 to 2.5 times and 15% get 2.5 to "
        "4 times.\n\n"
        "Example: range 1 to 99,999 means a boss and a rat can be worth the same. Requires Shuffle "
        "enemy runes."
    ),
    "rune_min": (
        "Range method: the fewest runes an enemy can give.\n\n"
        "Left blank, the lowest amount that exists today is used. The floor applies to every enemy "
        "that gives runes at all, so a high floor makes levelling quick.\n\n"
        "Example: 1 means every enemy gives something. Requires Shuffle enemy runes, set to range."
    ),
    "rune_max": (
        "Range method: the most runes an enemy can give.\n\n"
        "Left blank, the highest amount that exists today is used. The number is the ceiling of the "
        "draw, and most enemies land well below it because amounts are drawn over orders of "
        "magnitude.\n\n"
        "Example: 500,000 means a single kill can fund several levels. Requires Shuffle enemy runes, "
        "set to range."
    ),
    "boss_scale_on": (
        "Turns boss health and rune scaling on.\n\n"
        "Off by default: the two multiplier ranges and the boss rune threshold stay greyed out, and "
        "the default 1.0,1.0 ranges change nothing. Tick this first, then enter a range such as "
        "1.2,1.5. A boss is a flagged enemy, plus anything above the threshold.\n\n"
        "Example: switch it on and set 1.5,2.0 for both bosses and their bounties. Risk: a high "
        "factor on a boss that already rolled high health makes a very long fight."
    ),
    "boss_hp_scale": (
        "Multiplies every boss's health by a factor drawn from a range.\n\n"
        "Write two numbers, low then high, separated by a comma; 1.0,1.0 is the default and leaves "
        "health alone. The multiplier is applied after health is rolled, so a boss the shuffle "
        "weakened is scaled back up and keeps both effects.\n\n"
        "Example: 1.5,2.0 makes every boss half again to twice as tough as the value it rolled. "
        "Risk: a boss that already rolled high can become a very long fight. In the window these "
        "need Scale boss HP and runes ticked."
    ),
    "boss_rune_scale": (
        "Multiplies every boss's rune bounty by a factor drawn from a range.\n\n"
        "Write two numbers, low then high, separated by a comma; 1.0,1.0 is the default and leaves "
        "the bounty alone. The multiplier is applied after runes are rolled, so a boss whose bounty "
        "was shuffled away stays worth the fight.\n\n"
        "Example: 1.5,2.0 pays a boss half again to twice its rolled bounty. Risk: with a high "
        "multiplier on a shuffled world, one boss can fund the rest of the run. In the window these "
        "need Scale boss HP and runes ticked."
    ),
    "couple_runes_to_hp": (
        "Recomputes every enemy's rune bounty from its randomized health.\n\n"
        "Each enemy keeps its original worth per health point and the bounty is recomputed from the "
        "current health, so a tougher enemy gives more runes and a pushover fewer. It runs after "
        "runes are rolled and overrides that when both are on.\n\n"
        "Example: an enemy that rolled twice its old health gives about twice the runes. Risk: "
        "a boss that is both scaled and coupled can pay far more than either change alone. The "
        "window greys this out unless Shuffle enemy HP is on."
    ),
    "boss_min_runes": (
        "Treats high-bounty enemies as bosses in addition to the flagged ones.\n\n"
        "A value of 0 uses only the flagged bosses, which is the default. A positive value also "
        "counts enemies whose original rune bounty reaches that number. The same set feeds the boss "
        "health and rune multipliers and the better boss curve for dropped weapon levels.\n\n"
        "Example: 5000 also treats every 5000-rune enemy as a boss. Risk: a low threshold turns "
        "elite enemies into bosses and multiplies their health and runes. The window greys this "
        "out unless Scale boss HP and runes is ticked."
    ),

    # ------------------------------------------------------------------ consumables: durations
    "random_durations": (
        "Redraws how long buffs last.\n\n"
        "Greases, meats, blessings and buff spells keep their effect and receive a new duration. "
        "Timed effects under five seconds, such as holy water, cures and the frenzy seal, are "
        "treated as mechanics and are never touched.\n\n"
        "Example: a Fire Grease that lasted 80 seconds lasts 40. Risk: a buff can end before a "
        "boss fight is over."
    ),
    "duration_mode": (
        "Chooses how buff durations are rolled: shuffle or range.\n\n"
        "shuffle keeps the durations that exist and moves them between buffs, so no duration is "
        "invented. range draws a new duration for every buff between the two limits, in seconds.\n\n"
        "Example: range 10 to 600 makes every buff last between ten seconds and ten minutes. "
        "Requires Shuffle buff durations."
    ),
    "duration_min": (
        "Range method: the shortest buff duration, in seconds.\n\n"
        "Left blank, the shortest duration that exists today is used. It applies to every timed "
        "effect that is treated as a buff.\n\n"
        "Example: 10 means no buff is shorter than ten seconds. Requires Shuffle buff durations, "
        "set to range."
    ),
    "duration_max": (
        "Range method: the longest buff duration, in seconds.\n\n"
        "Left blank, the longest duration that exists today is used. A high ceiling can turn a "
        "short grease into an all-purpose buff that outlasts several encounters.\n\n"
        "Example: 600 means every buff lasts ten minutes at most. Requires Shuffle buff durations, "
        "set to range."
    ),

    # ------------------------------------------------------------------ advanced
    "brief_reports": (
        "Writes only the summary lines of each report.\n\n"
        "drops.txt and hp.txt list every enemy and reach about 500 KB each; with this on they keep "
        "the summary lines and shrink to a few kilobytes. mapping.txt always stays complete, and "
        "the full detail is still printed to the console.\n\n"
        "Example: a 509 KB drops.txt becomes 688 bytes. Risk: a per-enemy record is no longer "
        "available after the run."
    ),
    "zstd_window": (
        "The window size of the zstd output; leave it at 16.\n\n"
        "A value of 16 means a 64 KB window, which is the only value Elden Ring accepts. The other "
        "values exist for experiments and produce files the game may refuse. The setting only "
        "affects zstd; kraken and leviathan have no window.\n\n"
        "Example: 16 is the default and the safe value for every game version. Risk: any other "
        "value can crash the game at load."
    ),

    # ------------------------------------------------------------------ reports
    "goods_name_gaps": (
        "Lists usable goods that have no name in the names file.\n\n"
        "When a consumable exists in the game but the names file has no entry, the reports print "
        "its number where a name would be. This only warns: it writes a short list to the console "
        "and changes no game data.\n\n"
        "Example: a pot with no name entry appears in the warning as goods 60345. Risk: none, add "
        "the missing entry to the names file to have it named in reports."
    ),
}