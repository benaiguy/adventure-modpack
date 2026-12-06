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
- Content: `set_entry`, `set_heart`, `sign`, `chest(loot_table=... or items=[...])`, `guardian`.
- Cameras: `d.view(name, eye, target, fov=, clip_y=, ortho=, caption=)` for preview renders.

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

## Previews

```
cd tools/preview && npm install   # three.js, once
python3 tools/preview/preview_dungeon.py spoilers/dungeons/<name> /tmp/out [--only hub,boss]
```

Renders every `d.view` with the real block models and textures (vanilla and Create, downloaded on
first use into `~/.cache/mcpreview`) and Minecraft's block lighting, so dark rooms look dark.
Mod blocks without a known model show pink.
