# Incursions (the custom mod)

Rifts open near the players, raid waves pour out, and a rift that the group beats stays open as a
doorway into a pocket-dimension dungeon. Clearing the dungeon closes the rift for good.

Status: **prototype**. One raid (The First Breach) and one dungeon behind it. Rifts open by command
or on an automatic schedule (off until someone turns it on), and a difficulty tier rises as the
group seals rifts. Story chains from the design doc come later.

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

## The rift schedule

Once the schedule is on, rifts open by themselves near a random player in the Overworld, so nobody
has to run commands mid-session. It starts **off** on every world (the opening story turns it on).

- The countdown is **play time**, not real time: it only runs while the schedule is on, enough
  players are online (2 by default) and no rift is open. Time offline or spent dealing with a rift
  doesn't count, so rifts never pile up.
- Each countdown is a random length inside a window (45 to 75 minutes by default).
- About 2 minutes before a rift, everyone gets a vague hint in chat.
- The next rift is the first raid in the **queue**, or, if the queue is empty, a random pick from
  raids that opt in with `"schedule_weight"` (see below).

| Command | What it does |
|---|---|
| `/incursion schedule` | Shows whether it's on, the window, time until the next rift, the queue and the tier |
| `/incursion schedule on` / `off` | Resume or pause. `on` also starts a fresh countdown |
| `/incursion schedule every 60` | A rift every 60 minutes of play |
| `/incursion schedule every 45 90` | A random time between 45 and 90 minutes each time |
| `/incursion schedule in 10` | The next rift in 10 minutes of play |
| `/incursion schedule players 3` | The countdown only runs with at least 3 people online |
| `/incursion next` | Opens the next scheduled rift right now (and restarts the countdown) |
| `/incursion queue add <raid>` | Puts a raid next in line. `/incursion queue` lists it, `/incursion queue clear` empties it |
| `/incursion tier` | Shows the difficulty tier |
| `/incursion tier set <0-10>` | Sets the tier (new rifts use it) |
| `/incursion tier auto <n>` / `off` | The tier rises after every n sealed rifts (3 by default), or never |

**Difficulty tier.** Tier 0 is every raid and dungeon exactly as written. Each tier adds about a
quarter more mobs and 15% more mob health, for raid waves and dungeon guardians. A rift keeps the
tier it opened at. A rift counts as sealed when its dungeon is cleared (or a raid with no dungeon is
won).

**Raid JSON fields for the schedule.** `"schedule_weight": 1` puts a raid in the random pool (higher
is more likely; 0, the default, keeps it out). `"min_tier"` and `"max_tier"` limit which tiers it
can be picked at.

**Hooks for quests and scripts.** The commands above work from quest command rewards. The mod also
posts NeoForge events that KubeJS can listen to: `IncursionEvent$Started`, `$RaidWon`, `$RaidLost`,
`$Sealed` and `$TierChanged` (all in `net.adventurepack.incursions.incursion`).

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
