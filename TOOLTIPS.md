# Tooltip style

Every tooltip in the window follows this pattern. It is written for a player who has
never seen this program and does not care how it works — only what it will do to their
game.

English is written first; translations follow the same shape and the same rules.

## The one rule

A tooltip answers three questions, in this order:

1. What does it do?
2. What will I see in game?
3. What should I watch out for?

Nothing else belongs in a tooltip.

## Shape

Plain text, two or three paragraphs, one blank line between them:

```
<One sentence: what the option changes.>

<What you will see in game, and what it works with.>

Example: <a concrete, appealing result>. Risk: <one real risk, only if there is one>.
```

| Part | Content | Budget |
|---|---|---|
| 1 | What it changes, in one sentence | 14 words max |
| 2 | What you see in game, plus any option it needs or changes | 45 words max |
| 3 | One optimistic example, then a risk only if one is real | 30 words max |

Total 45–85 words, hard cap 110. If there is no real risk, drop the risk sentence and
keep the example.

## Plain text only

The tooltip is a plain label. It has no formatting and no structure beyond paragraphs.

- No `#`, `*`, `_`, backticks, `>` or `|` used as syntax.
- No bullet or dash list markers, no leading spaces or tabs.
- No emoji, arrows or check marks.
- No headings — the first sentence is the heading.
- Use the game's own words: affinity, Ash of War, Site of Grace, flask, rune, Somber
  Smithing. Capitalise names the way the game does.

## Say what changes, not how

Players do not think in rows, columns, tables, fields, ids or passes.

- Ban: row, column, table, field, id, pass, script, manifest, ini, "the tool writes",
  "under the hood".
- Say instead what changes in the game: "weapon affinities", "what enemies drop", "shop
  stock", "the number of flasks".
- Give numbers in game terms, not as an internal range on a column.

## No reasoning bleed

The tooltip speaks to the world, not to the developer. Never explain a choice, a
contrast or a fix.

- Ban: "not X but Y", "the tag is written as ...", "unlike ...", "in earlier versions",
  "note that", "remember", "I", "we", "this was changed because".
- State the behaviour plainly. If it is surprising, let the example carry it.
- Never mention the program's own output as a caveat unless the player sees it in game.

Bad (bleed): "Rarity labels are plain text: the tag is written as (rare), not [RARE]."

Good: "Adds a rarity label to weapon and armour names, so a Legendary weapon reads
Legendary in your inventory."

## Compatibility

If the option needs another option switched on, or changes what another one does, say so
in paragraph 2, in the words the player sees on screen.

- "Turn on Randomize weapon stats first."
- "Works with Randomize affinities; on its own it does nothing."

Never name an internal key. Name the checkbox as it appears in the window.

## Risk

One short sentence, only when there is a real, player-visible risk. No invented,
theoretical or historical risks. If there is none, write none.

## Example

One concrete, optimistic in-game result. Show what the player gets, not the mechanism.

- Good: "Example: a Longsword +5 that was a chest reward becomes a rat's drop."
- Bad: "Example: row 214000990 now points to a different weapon id."

## Voice

- Second person ("you"), present tense.
- Calm and precise. No hype, no exclamation marks, no "amazing", "powerful" or "insane".
- No hedging ("may", "might", "could") outside the risk sentence.
- One idea per tooltip.

## Worked examples

**Weapon stats**

Before: "Rewrites the attack and defence numbers of every weapon row. Each affinity line
gets its own values, so the same weapon with different infusions is really different."

After: "Randomizes the damage and defence of every weapon, so a +10 weapon can roll
higher or lower than before.

You see new numbers on weapons you find and buy. Turn on Randomize affinities to vary
each infusion separately.

Example: a dagger that hit harder than an axe. Risk: a boss weapon can end up weaker than
a shop starter."

**Rarity labels**

Before: "Adds a plain-text rarity tag to weapon and armour names. The tag is written as
(rare), not [RARE], and a second pass adds nothing."

After: "Adds a rarity label to weapon and armour names, so a Legendary weapon reads
Legendary in your inventory.

The label is added once and never stacked, even if you run the tool twice.

Example: Iron Helm [RARE] in your inventory."

## Checklist

- [ ] Two or three paragraphs, one blank line between them.
- [ ] First sentence says what it changes, 14 words or fewer.
- [ ] Middle says what you see and what it works with.
- [ ] Ends with an example; a risk appears only if it is real.
- [ ] 45–85 words.
- [ ] No markdown, no lists, no emoji.
- [ ] No rows, columns, tables, fields, ids or passes.
- [ ] No "not X but Y", no version talk, no "I" or "we".
- [ ] Game terms, not program terms.
- [ ] Reads cleanly to someone who has never opened the program.

## Enforcement

`tools/check_packs.py` enforces the mechanical shape: paragraph count, length,
placeholders and quote balance. The style rules above are checked by hand today and by a
lint pass over time. When in doubt, cut.