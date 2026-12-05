# Spoilers: players, please don't read this folder

Everything in here is adventure content: raids, dungeons, loot and story. Claude writes it, Ben merges
it without reading, and everyone plays it unspoiled.

For Claude (the game master):

- `data/` is copied as-is into the mod's datapack: raids go in `data/incursions/incursions/raids/`,
  loot tables in `data/incursions/loot_table/`.
- `dungeons/<name>/` holds one dungeon: `dungeon.json` (name, titles, palette, guardians, signs, chests,
  rewards) and `layout.txt` (layers of text, one character per block).
- `tools/compile_content.py` turns both into structure files and JSON at build time and fails the build
  on unknown characters, a missing entry or heart, or anything unreachable from the entry.
- The GameTests and the full-pack CI self-test place every dungeon and run it start to finish.
- `quests/*.toml` is the story questline, one file per chapter. Run `python3 tools/compile_quests.py`
  after editing; CI fails if the generated FTB Quests files in `pack/config/ftbquests/quests/` are stale.
  Quests watch advancements under `data/<ns>/advancement/story/` that the mod awards.
- `story/bible.md` is the game master's story bible: world, factions, what has been revealed so far,
  and threads to pick up. Read it before writing new raids, dungeons or quests.
