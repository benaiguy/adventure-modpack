# Incursions (the custom mod)

Rifts open near the players, raid waves pour out, and a rift that the group beats stays open as a
doorway into a pocket-dimension dungeon. Clearing the dungeon closes the rift for good.

Status: **prototype**. One raid (The First Breach) and one dungeon behind it. Ben triggers rifts by
command; the automatic schedule, tiers and story chains from the design doc come later.

## How a rift plays out

1. **Warning.** A dark frame appears near a player and a boss bar counts down (90 seconds for the
   first raid). Everyone online gets a chat message with the location.
2. **Raid.** The frame lights up and waves pour out. Waves get bigger with more players online.
   The raid is won by clearing every wave, or early by breaking both glowing **Rift Anchors** at the
   frame's bottom corners (iron pickaxe or better, they're tough).
3. **Lost raid.** If the timer (15 minutes) runs out, the mobs retreat, the rift stays, and it surges
   again about 5 minutes later.
4. **Dungeon.** A won rift stays open. Walk into it to enter the dungeon in adventure mode (you can't
   break or place blocks; chests, doors and buttons work). Defeat the guardians, then right-click the
   **Rift Heart** to close the rift. Everyone inside is sent back out with loot. Dying inside puts you
   back at the dungeon entrance.

Raid explosions and mob griefing can damage builds, including loose Create blocks, but never blocks
that belong to an Aeronautics/Sable ship or other physics build.

Rifts pick the flattest dry spot they can find near a player, and raid mobs never spawn in water.
When a countdown starts, everyone within 160 blocks hears a raid horn, plus a bell 10 seconds before
the rift opens. Minecraft's calm background music stops during raids and inside dungeons, and Incursions plays its
own tracks instead, with a victory or defeat sting at the end of a raid. Volume sliders (all tracks and
per track) are under Mods > Incursions > Config; see [incursions-music.md](incursions-music.md).

## Commands (ops only)

| Command | What it does |
|---|---|
| `/incursion start incursions:first_breach` | Opens a rift 20 to 32 blocks from you (or a random player when run from the console) |
| `/incursion start <raid> <x y z>` | Opens it with the frame's corner exactly there |
| `/incursion status` | Lists active rifts, their phase, wave and who's inside |
| `/incursion end win\|lose\|cancel [id]` | Forces an outcome on the newest (or given) rift. `cancel` removes it with no rewards |
| `/incursion dungeon open <dungeon> [id]` | Wins the raid now and opens that dungeon |
| `/incursion list` | Shows loaded raids and dungeons, and any files that failed to load |
| `/incursion reload` | Reloads raids, dungeons and loot tables (same as `/reload`) |
| `/incursion selftest` | CI check. It builds and removes test rifts near world spawn, so don't run it on the real world |

Story hooks, used by the quest book's rewards (you normally never need these):

| Command | What it does |
|---|---|
| `/incursion story trigger <flag> <raid>` | Opens a scripted rift near the player once per world, then sets `<flag>` so it never repeats |
| `/incursion story flags` | Lists the story events that have happened |
| `/incursion story flag <flag> set\|clear` | Marks a story event as done or not done (e.g. `clear first_breach` to replay the first rift) |

To make yourself an operator on the server, type `op <your name>` in the server console window.

## Trying it solo

1. Start the server and join. In the console: `op <your name>`.
2. Stand somewhere open, with gear. Run `/incursion start incursions:first_breach`.
3. Fight the waves (or cheat with `/incursion end win`), then walk into the purple rift.

## Story and quests

The opening questline lives in `spoilers/quests/*.toml` (players: don't read it) and is compiled by
`tools/compile_quests.py` into FTB Quests files under `pack/config/ftbquests/quests/`, which the pack
installs on the server and clients. Don't edit quests in game: the next pack update overwrites them.

Quests follow the story through advancements that the mod awards (they never pop up on screen):
`incursions:story/rift_sighted`, `raid_won`, `entered_rift`, `rift_sealed`, plus
`<ns>:story/raids/<raid>` and `<ns>:story/dungeons/<dungeon>` when a datapack defines them.
The final quest of chapter 1 opens the First Breach (once), and a chapter 2 quest turns the rift
schedule on with `/incursion schedule on`.

## Where things live

| Path | What it is |
|---|---|
| `mod/` | The mod's source (NeoForge 1.21.1, Gradle). |
| `spoilers/` | Adventure content: raids, dungeons, loot. Players, please don't read it. |
| `mod/testcontent/` | Small raids and a dungeon used only by the tests. |
| `tools/compile_content.py` | Turns dungeon text layouts into Minecraft structure files at build time. |
| `pack/mods/incursions-*.jar` | The built mod as shipped in the pack. On a pull request, CI commits the freshly built jar here once every test passes, so merging ships exactly what was tested. |

## Tests

The **Server boot test** Action runs on every change to the mod or content:

- **mod** job: builds the jar and runs the NeoForge GameTests (raid won by clearing waves, raid won by
  breaking anchors, lost raid leaves the rift standing, raid explosions spare protected blocks, a
  player entering a dungeon in adventure mode and closing it, and every dungeon placed and cleared).
- **boot** job: starts a dedicated server with the whole pack plus that jar and runs
  `/incursion selftest`, which repeats the raid and dungeon checks next to Create and Sable and checks
  that Sable's ship detection is active.
