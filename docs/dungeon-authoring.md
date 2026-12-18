# Writing dungeons (for the game master)

Dungeons live in `spoilers/dungeons/<name>/`. The old format (`dungeon.json` + `layout.txt` text grids)
still works for tiny dungeons. Real dungeons are written as Python with `tools/dungeonkit.py`:
`spoilers/dungeons/<name>/build.py` defines `build(kit)` and returns a `kit.Dungeon`.
`tools/compile_content.py` runs it at build time, writes the structure `.nbt` and the dungeon JSON,
and fails the build if the heart, a chest or a spawn point can't be reached from the entry (gates
count as open and locks as passable for that check).

## Kit basics

- `d.set(pos, block)`, `d.fill(a, b, block)`, `d.room(a, b, walls, floor=, ceiling=, base=, trim=, cornice=)`
- `kit.Mix(("minecraft:tuff_bricks", 10), ("minecraft:polished_tuff", 2))`: weighted random blocks,
  so walls and floors aren't one flat texture.
- Brushes: `arch`, `column`, `hanging_lantern`, `scatter`, plus room-specific helpers in each build.py.
- Doors and columns: `arch()` and `door()` record each opening; call `d.opening(a, b, why)` for other
  main features in a wall (a barred alcove, a lock door, a shrine; `reserve=False` when its back is a
  wall). Then `d.wall_columns(a, b, y0, y1, draw, step=)` lays out wall columns the way a builder would:
  a column either side of every opening, the rest of the wall split evenly, mirrored about the wall's
  centre, the same spots on opposite walls (so beams can join them). Record doors BEFORE laying columns.
- Line doors up with room centres: a room's doors sit on its centre lines unless there's a reason.
  `d.set_offset(dx, dy, dz)` (or `with d.offset(...)`) shifts a whole room without rewriting its numbers.
- Content: `set_entry`, `set_heart`, `chest(loot_table=... or items=[...])`, `guardian`, `pot`/`pots`.
- Writing in the world: `d.lectern(pos, facing, title, pages)` puts a written book on a lectern (notes,
  journals, riddle clues: anything a character wrote). `d.hanging_sign(pos, lines, facing= or rotation=)`
  is for real signage only (a name plate, a posted order). Never use wall signs as notes.
- Pots: `d.pot(pos)`. In the rift a pot shatters when a player swings at it or shoots it and rolls
  `incursions:pots/dungeon`; right-clicking a pot there does nothing, so weapons can't vanish into it.
- Cameras: `d.view(name, eye, target, fov=, clip_y=, ortho=, caption=)` for preview renders.
- Loot dungeons: `d.spec["random_weight"] = 3` (and optionally `"min_tier": 1`) puts a dungeon in the pool
  that won random rifts sometimes open (see docs/incursions.md). Give it an id under `loot/`, rewards
  `incursions:dungeon/loot`, and chests from `incursions:chests/loot/<name>` (vanilla structure loot plus
  a chance at an Artifact). Story dungeons keep weight 0. `tools/lootkit.py` builds the usual loot dungeon
  shape (box rooms with doors on their centre lines, wall columns, niches, side closets, locks and bars;
  see frostbound_barrow for a short example, shattered_observatory for two floors). Add the dungeon's theme
  to `tools/make_loot_tables.py` and run it to write its two chest tables (`--check` compares only).

## Sizes

Every dungeon sets `d.spec["size"]`. The labels mean these numbers (Ben, 2026-12-14):

| Size | Rooms | Floors | Puzzles | Fights | Bosses | Play time (4 players) |
| --- | --- | --- | --- | --- | --- | --- |
| XS | 3 to 4 | 1 | 1 | 1 to 2 | 1 small | 10 min |
| S | 5 to 8 | 1 | 2 | 2 to 3 | 1 | 15 to 20 min |
| M | 10 to 15 | 2 | 3 to 4 | 4 to 5 | 1 + a mini-boss | 30 to 45 min |
| L | 18 to 28 | 2 to 3 | 5 to 7 | 6 to 8 | 1 + 2 mini-bosses | 60 to 90 min |
| XL | 30 to 45 | 3 to 4 wings | 8 to 12 | 10+ | 2 | 2 to 3 hours |
| Huge | 50+ | a complex | an arc | many | 3+ | more than one session |

## Content rules (Ben's playtest, 2026-12-14)

- Hints are things people in the world wrote (journals, ledgers, songs, complaints). Never name a place and an
  action together, never list where keys are. Every puzzle has two independent clues, at least one in the room.
- No lever-pattern, archery-target or simple-parkour puzzles as a dungeon's main puzzles; no puzzle type twice
  in one dungeon.
- Bosses: a modded boss where one fits; a vanilla body only with a real mechanic (shield, hits, phases, abilities).
- Rooms have a purpose and are furnished: with a size set, the build fails on any bare 5x5 floor patch outside
  `d.open_area(a, b, why)` and boss arenas.

## Build rules the compiler checks

`compile_content.py` calls `d.finish()` (stair corners get their inner/outer shape the way the game
would shape them; with `d.skin(block)` set, a block goes behind every see-through shell gap) and then
`d.lint()`. Any problem fails the build. What it checks, from the Gearwright's Hold playtest:

- **Facing.** Upside-down stairs need their back against something; bottom stairs must not slope into
  a wall. Logs in a run lie along the run. Arch corner stairs sit against the jambs.
- **Create parts.** Shafts and cogs that touch along their axis share it; a shaft never ends in
  mid-air; a cog is held along its axis; nothing but air or a meshing small cog sits in a large cog's
  ring. Mesh gear trains properly: small cogs side by side, a small cog diagonal to a large one.
- **Support.** Wall signs, banners, ladders, levers, lanterns, carpets, candles, pots and lecterns
  need the block they hang on or stand on.
- **See-through gaps.** Everything a player can see from the entry through non-full blocks (stairs,
  slabs, grates, bars, cogs...) must be closed off from the void. Call `d.skin(block)` once in the build.
- **Overlaps.** A gate's open blocks may only go into air (a bridge can't run through a pillar).
  `d.reserve(a, b, why)` keeps space clear (head room, standing room at a lever).
  `d.sightline(eye, target, why)` needs a clear line (archery targets from where players stand).
  Levers that open gates must be reachable. Chests need room above to open. Nothing solid stands in
  the cell right in front of (or behind) a recorded opening.
- **Walkable.** The heart, every chest, spawn point, lever, spawner and secret must be reachable by a
  player, not just by flying through air: walking, stepping or jumping up one block, falling, climbing
  ladders and vines (a climbable column must run past the ledge it leads to, not stop under it), swimming,
  and running jumps of about three blocks (two and a half when landing a block higher). Gates, breakables
  and action cells count as open.
- **Columns** (from `wall_columns`): none in or in front of a doorway, the same distance either side of
  each door, even spacing (within one block) between doors, and mirror symmetry about the wall's centre
  whenever its doors are symmetric. Ben's group cares about symmetry: keep features mirrored too.

- **Adventure mode** (Mossbound playtest, 2026-12-15). Players can't break webs, bushes or bars: every
  spawner and breakable keeps at least one face open to air or water.
- **Things that fall or pop off when the dungeon is placed.** Sand, gravel and concrete powder need a block
  under them. Ground plants (grass, ferns, flowers, berry bushes, saplings) need soil under them (dirt, grass,
  moss, mud...). Cave and weeping vines hang from their own kind or a full block (a top slab is not one); wall
  vines cling to a full block.

## Audit before every dungeon ships (Ben, 2026-12-15)

The compiler and GameTests catch what they can (above). Then walk every puzzle, secret and boss by hand
against this list, and write what you checked in the PR:

1. **Adventure mode.** Can every step be done without breaking or placing a block? Every target you swing at
   has a clear line from a spot a player can stand on (no plant, web, bars or slab in front of it).
2. **Placement.** Nothing in the build depends on a block update that won't happen, or pops off when one
   does (render the room; the renderer draws the placed state, not the settled one).
3. **Leftovers.** After a mechanic runs and resets, nothing is left behind: dropped blocks, items players
   fitted in (use `act_take`), water outside where it should be, mobs from a trigger that fires again.
4. **Resets and repeats.** What happens if players fail it, leave halfway, do it twice, or do it in the wrong
   order? A reset must never strand a key, a part or a player (falling into a drained pit, sealed in a room).
5. **Solo and party.** Solvable by one player (a bow covers "two places at once") and not broken by four.
6. **Hints.** Two independent clues per puzzle, at least one in the room, none that spell it out.
   Books are diaries, rotas and complaints written by people who lived there. A book may hold puzzle data
   (dates, a catalogue) but never the rule that uses it, never a key's location, never a boss's weakness
   stated as advice ("strike his back"), and never a secret. One oblique clue per page at most, and no
   book covers the whole dungeon. Read each one as a player: if it works as a step, cut it.
7. **Softlocks.** Could a key, the only cog or the only lure mob be lost (dropped in lava, killed early, carried
   out)? If so, give a way to get another.
8. **Solvable from the start state.** For any puzzle built from cycling or toggling blocks (wheels, lights-out,
   rotating effigies, linked rings), simulate it: apply the intended solution to the start state in a few
   lines of Python and check it lands on the target. Linked moves keep invariants (a pair that turns
   against each other keeps its sum), so a hand-picked start can be impossible.

## Mechanics (run by the mod, `DungeonRuntime`)

- **Encounters** `d.encounter(id, min, max, waves, seal=cells, required=, boss=, boss_bar=, title=, cleared_message=)`:
  the first player inside the box closes the seal (iron bars by default) and wave 1 spawns; each next
  wave spawns when the last is dead; the last two mobs glow. Clearing opens the seal for good. If no
  living player is inside for 5 seconds, it resets. `required` encounters shield the heart.
  `boss` switches the music to the boss track while it runs.
- **Gates** `d.gate(id, [(pos, open_block)], {"encounter": id, "blocks": [(pos, block, {prop: value})]})`:
  cells switch to their open block once every condition holds, and stay open. Levers, copper bulbs
  (lit by target blocks), pressure plates: anything with a block state works.
- **Rift Locks**: place `incursions:rift_lock`; a Rift Key used on it removes the whole connected lock.
  Put keys in chests with `items=[{"slot": 13, "id": "incursions:rift_key"}]`. Keys are taken away
  when a player leaves the rift.
- **Conditions** `d.when(encounter=, blocks=, power=, entities=, flags=, touched=, all=, any=, not_=)`: every part
  given must hold. `power`: `(pos, min[, max])` redstone signal reaching a block (a weighted plate's item count).
  `entities`: `d.in_box(a, b, entity=, item=, count=, boss=, players=)` (dropped items count their stack sizes;
  `boss="<encounter>"` is that fight's boss; `players=True` with `item=` counts players carrying that item;
  with no entity, item or players it counts any living mob). `flags`: names set by actions and solved sequences. `touched`: a
  block a player struck (swing or arrow) or used (right-click: bells, buttons) in the last few ticks.
- **Actions** `d.act_flag`, `act_clear_flag`, `act_place([(pos, block)])` (reset levers, flood, close a trap),
  `act_drop([pos])` (those blocks fall; one that lands on a `crush` boss is a hit, one that misses shatters
  where it lands, so drop non-gravity blocks and nothing piles up), `act_take(item, a, b)` (uses up one item in
  the box: a loose stack first, else from a player there; use it whenever players fit a part into the dungeon),
  `act_spawn([(pos, mob)], encounter=)`, `act_message`, `act_title`,
  `act_sound(sound, pos=)`, `act_reset_sequence`. Gates take `actions=`; `d.trigger(id, when, actions)` is a gate
  with no cells that fires every time `when` turns true (`repeat`, `hold_ticks`, `cooldown_ticks` on both).
- **Sequences** `d.sequence(id, steps, fail=, done=)`: steps (conditions) must turn true in order. A step out
  of turn fails the attempt (a buzz, progress back to the start, `fail` actions: put the levers back). Solving
  sets the flag `id`. Steps that turn true together (the same note twice) count as one input.
- **Breakables** `d.breakable(id, cells, hits=3)`: a cracked wall; all cells go together after `hits` swings
  (an arrow counts double) and set flag `broken:<id>`. **Spawners** `d.spawner(pos, entity)`: any spawner in a
  dungeon shatters after 5 swings or 3 arrows. A fight made of spawners: `encounter(..., until=d.when(blocks=
  [(spawner_pos, "minecraft:air", {})...]))` stays sealed until they're all broken.
- **Secrets** `d.secret(id, a, b, message=)`: the first player in the box finds it ("Secret found! (2 of 4)");
  the end of the run says how many were found. Hint them with the room (a draft, a mismatched block), never a book.
- **Bosses** a wave mob with `"boss": True` is the fight's boss (the boss bar follows it). `boss_script=d.boss_script(...)`:
  `shield=` condition (immune unless it holds; with `vulnerable_ticks` open for a window each time it turns true,
  then `shield_reset` actions run), `hits=N` + `hazards=[conditions]` / `crush=True` (weapons do nothing; each
  hazard turning true, or a dropped block landing on it, takes 1/N of its health, then `after_hit` runs and it goes
  back to `return_to`), `phases=[(0.5, actions, message)]`, `abilities=[d.ability(kind, ...)]` with kinds
  `blink` (points), `summon` (mobs, max), `shockwave` (radius, strength, amount), `perch` (held at a point while
  shielded, `hide` makes it invisible), `regen`, `aggro`, `leap`; `when="shielded"|"exposed"|"always"`, `from_phase`.
- The rift never takes block damage: explosions and mob griefing there break nothing (modded bosses included).
- Mobs from other mods: add `"fallback": "minecraft:..."` so the mod's own tests (no other mods) load it.
- Their music: while Incursions music plays (any raid, any dungeon), Mowzie's Mobs boss themes are
  muted on the client so they never play over ours. Add other mods to `RiftClientEvents.YIELDING_MUSIC_MODS`.

## Previews

```
cd tools/preview && npm install   # three.js, once
python3 tools/preview/preview_dungeon.py spoilers/dungeons/<name> /tmp/out [--only hub,boss]
```

Renders every `d.view` with the real block models and textures (water and lava as flat tinted surfaces) (vanilla and Create, downloaded on
first use into `~/.cache/mcpreview`) and Minecraft's block lighting, so dark rooms look dark.
Mod blocks without a known model show pink.
