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
- **Columns** (from `wall_columns`): none in or in front of a doorway, the same distance either side of
  each door, even spacing (within one block) between doors, and mirror symmetry about the wall's centre
  whenever its doors are symmetric. Ben's group cares about symmetry: keep features mirrored too.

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
