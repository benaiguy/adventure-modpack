# Incursions (the custom mod)

Rifts open near the players, raid waves pour out, and a rift that the group beats stays open as a
doorway into a pocket-dimension dungeon. Clearing the dungeon closes the rift for good.

Status: **prototype**. Two story rifts (The First Breach and The Muster Breach), each with a dungeon
behind it, and the nightly Host Vanguard raid. Random nightly raids never open a dungeon: dungeons only
come from story rifts. Rifts open by command, by quest, or on an automatic nightly
schedule (off until the story turns it on), and a difficulty tier rises as the group seals rifts. Story chains from the design doc come later.

## How a rift plays out

1. **Warning.** A dark frame appears near a player and a boss bar counts down (90 seconds for the
   first raid). Everyone online gets a chat message with the location. The frame only goes where it
   replaces nothing: every block of it and the doorway on both sides must be air (or wild grass), it
   stands on solid ground, and no tree hangs over it. Spots away from trees and at least 24 blocks
   from other rifts are preferred. If no clear spot exists within 88 blocks, the rift waits and tries
   again (`/incursion start` with an explicit position still places it exactly there).
2. **Raid.** The frame lights up and waves pour out. Waves get bigger with more players online.
   Raid mobs glow (outlined through walls) and only spawn where they have room to stand, never inside
   fences, walls or trees.
   Raid mobs always know where players are: each one locks on to the nearest player in survival or
   adventure within 128 blocks (`raids.huntRange`), seen or not, and keeps chasing instead of wandering
   off. Host mobs never hurt or turn on each other, so a skeleton's stray arrow doesn't start a brawl
   (this goes for dungeon guardians and anything Host mobs summon too).
   The raid is won by clearing every wave, or early by breaking both glowing **Rift Anchors** at the
   frame's bottom corners (iron pickaxe or better, they're tough).
3. **Lost raid.** If the timer (15 minutes) runs out, the mobs retreat, the rift stays, and it surges
   again about 5 minutes later.
4. **Dungeon.** A won rift stays open. Walk into it to enter the dungeon in adventure mode (you can't
   break or place blocks; chests, doors, buttons and levers work). Some rooms bar their doors when you
   walk in and only open once every enemy is down (leave and the room resets). Locked doors need a
   **Rift Key** found in the dungeon; keys crumble when you leave. Defeat the dungeon's guardian, then
   right-click the **Rift Heart** to close the rift. Everyone inside is sent back out with loot. Dying
   inside puts you back at the dungeon entrance (the run is kept under the player's `PlayerPersisted`
   data, the only part that survives a respawn). Leaving always gives back the game mode you came in
   with, and walking in already in adventure mode counts as survival.
5. **Failed run.** If everyone inside goes down within 20 seconds of each other, the run fails. Everyone
   is sent home (dropped gear and Corpse mod bodies come out in front of the frame), the portal goes
   dark but stays, and corruption (rift stone) slowly spreads over the natural ground around it. The
   next scheduled rift reopens this same portal with the same raid, its waves one tier stronger per
   failed run; the dungeon behind it keeps its original difficulty. Sealing the rift puts the ground
   back. A closed portal doesn't hold up the schedule, and it reopens even while the schedule is off.

By default raid explosions and mob griefing can damage builds, including loose Create blocks, but
never blocks that belong to an Aeronautics/Sable ship or other physics build. `/incursion damage off`
(or `raidBlockDamage = false` in the server config) stops raid mobs breaking anything.

Nobody can sleep while a rift is coming tonight or a raid is running ("You may not rest now").

Rifts pick the flattest dry spot they can find near a player, and raid mobs never spawn in water.
When a countdown starts, everyone within 160 blocks hears a raid horn, plus a bell 10 seconds before
the rift opens. Minecraft's calm background music stops during raids and inside dungeons, and Incursions plays its
own tracks instead, with a victory or defeat sting at the end of a raid. Volume sliders (all tracks and
per track) are under Mods > Incursions > Config; see [incursions-music.md](incursions-music.md).
Mowzie's Mobs boss themes (for example the Ferrous Wroughtnaut's) are muted while Incursions music
plays, so a Mowzie boss in a dungeon fights to our boss track only; outside raids and dungeons Mowzie's
music plays as normal. Mowzie's tracks (1.8.2): `mowziesmobs:music.ferrous_wroughtnaut_theme`, `music.frostmaw_theme`,
`music.umvuthi_theme`, the `music.sculptor_theme_*` set, plus its two records. The client log says "Muted mowziesmobs:..." the first time it mutes each track.

Inside dungeons, decorated pots shatter when you swing at them or shoot them, and sometimes drop arrows,
food, nuggets or a rift shard. You can't put items into them there.

## The rift schedule

Once the schedule is on, rifts open by themselves near a random player in the Overworld, so nobody
has to run commands mid-session. It starts **off** on every world (the opening story turns it on).

- Rifts open only at **night, in game** (Minecraft nights, not real-world ones).
- A night **counts** once at least 3 players are online during it (and no rift is active). A server
  left running overnight with nobody on doesn't use up nights.
- After a rift starts, the next **2 counted nights are quiet**. Each counted night after that rolls a
  chance that grows **25% per night**: 25%, 50%, 75%, then 100%. The roll happens at sunset.
- A rolled rift opens at a random time between nightfall and midnight, with a vague chat hint
  2 minutes before (`riftWarningSeconds`). If the group logs off first, it opens on the next counted night instead.
- The scheduled rift is a closed portal from a failed dungeon run if there is one, otherwise the first
  raid in the **queue**, otherwise a random pick from raids that opt in with `"schedule_weight"`.
  Story raids stay out of the pool: they only open by quest or command.
- Manual starts (`/incursion start`, `/incursion next`, quests) ignore all of this, and any rift
  starting resets the cooldown.

The numbers live in the server config, `<world>/serverconfig/incursions-server.toml`:

| Setting | Default | What it does |
|---|---|---|
| `schedule.cooldownNights` | 2 | Quiet counted nights after a rift |
| `schedule.nightlyChanceStep` | 25 | How much the nightly chance grows, in percent |
| `schedule.minPlayers` | 3 | Players needed online for a night to count and a rift to open |
| `schedule.riftWarningSeconds` | 120 | Seconds of game time between the "air grows heavy" chat hint and a scheduled rift; 0 turns the hint off |
| `raids.countdownSeconds` | -1 | Countdown from a rift appearing to its raid starting, for every raid; -1 uses each raid's `warning_seconds` |
| `raids.waveDelaySeconds` | -1 | Pause after a wave is wiped out before the next spawns, for every raid; -1 uses each wave's `delay_seconds`. The first wave's delay always comes from the raid file |
| `raids.raidBlockDamage` | true | Raid mobs can break blocks (Sable contraptions always protected) |
| `raids.glowingRaidMobs` | true | Raid mobs glow so they show through walls (dungeon guardians never do) |
| `raids.huntRange` | 128 | Raid mobs lock on to the nearest player within this many blocks, sight or no sight (16 to 256) |
| `dungeons.wipeWindowSeconds` | 20 | Everyone inside dying within this window fails the run |
| `dungeons.failedRunWaveBoost` | 1 | Tiers added to a portal's waves per failed run |
| `dungeons.corruptionMaxBlocks` | 200 | Most ground blocks a closed portal corrupts; 0 turns it off |
| `dungeons.lootDungeonChance` | 50 | Percent of won random rifts that hold open into a loot dungeon; 0 turns them off |
| `story.omenChance` | 4 | Percent chance of a small story omen in chat for some everyday actions; 0 turns omens off |

| Command | What it does |
|---|---|
| `/incursion schedule` | Shows on/off, nights counted, tonight's chance, any pending or closed portal, the queue and the tier |
| `/incursion schedule on` / `off` | Resume or pause automatic rifts |
| `/incursion schedule tonight` | Makes a rift open at a random time tonight (or the next counted night) |
| `/incursion schedule players 3` | Sets `minPlayers` in the config |
| `/incursion schedule cooldown 2` | Sets `cooldownNights` in the config |
| `/incursion schedule chance 25` | Sets `nightlyChanceStep` in the config |
| `/incursion schedule loot 50` | Sets `lootDungeonChance` in the config |
| `/incursion damage on` / `off` | Sets `raidBlockDamage` in the config |
| `/incursion timing` | Shows the three timings below and each raid file's own countdown and wave delays |
| `/incursion timing warning 120` | Sets `riftWarningSeconds` in the config (0 = no hint) |
| `/incursion timing countdown 90` / `default` | Sets `countdownSeconds` for every raid, or back to each raid's own |
| `/incursion timing waves 15` / `default` | Sets `waveDelaySeconds` for every raid, or back to each raid's own |
| `/incursion next` | Opens the next scheduled rift right now, skipping every rule |
| `/incursion queue add <raid>` | Puts a raid next in line. `/incursion queue` lists it, `/incursion queue clear` empties it |
| `/incursion tier` | Shows the difficulty tier |
| `/incursion tier set <0-10>` | Sets the tier (new rifts use it) |
| `/incursion tier auto <n>` / `off` | The tier rises after every n sealed story rifts (1 by default), or never |

**Difficulty tier.** Tier 0 is every raid and dungeon exactly as written. Each tier adds about a
quarter more mobs and 15% more mob health, for raid waves and dungeon guardians. A rift keeps the
tier it opened at. The tier follows the story: it rises by one each time a story rift (a raid outside
the random pool, opened by a quest) is sealed, meaning its dungeon is cleared, or the raid is won if
it has none. Random nightly rifts and loot dungeons never raise it. Worlds saved under the old rule
(every 3 sealed rifts of any kind) keep their tier; set it with `/incursion tier set`.

**Raid JSON fields for the schedule.** `"schedule_weight": 1` puts a raid in the random pool (higher
is more likely; 0, the default, keeps it out). `"min_tier"` and `"max_tier"` limit which tiers it
can be picked at.

**Loot dungeons.** When a random rift's raid is won, it holds open into a loot dungeon
`lootDungeonChance` percent of the time (50% by default) instead of collapsing. Loot dungeons are
short, standalone side dungeons with general loot; they carry no story. A dungeon joins that pool
with `"random_weight"` above 0 (`random_weight` in a build.py's `d.spec`), and `"min_tier"` keeps it
out below a difficulty tier. Story dungeons keep weight 0. The pick is remembered on the rift, so a
failed run reopens into the same dungeon. `/incursion dungeon open <id>` still opens any dungeon by hand.

**Hooks for quests and scripts.** The commands above work from quest command rewards. The mod also
posts NeoForge events that KubeJS can listen to: `IncursionEvent$Started`, `$RaidWon`, `$RaidLost`,
`$RunFailed`, `$Sealed` and `$TierChanged` (all in `net.adventurepack.incursions.incursion`).

## Commands (ops only)

| Command | What it does |
|---|---|
| `/incursion start incursions:first_breach` | Opens a rift 20 to 32 blocks from you (or a random player when run from the console) |
| `/incursion start <raid> <x y z>` | Opens it with the frame's corner exactly there |
| `/incursion status` | Lists active rifts, their phase, wave and who's inside |
| `/incursion end win\|lose\|cancel [id]` | Forces an outcome on the newest (or given) rift. `lose` in a dungeon fails the run; `cancel` removes it (closed portals too) with no rewards |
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
| `tools/compile_content.py` | Turns dungeon sources (text layouts or `build.py`) into Minecraft structure files at build time. |
| `tools/dungeonkit.py`, `tools/preview/` | The dungeon building kit and preview renderer; see [dungeon-authoring.md](dungeon-authoring.md). |
| `pack/mods/incursions-*.jar` | The built mod as shipped in the pack. On a pull request, CI commits the freshly built jar here once every test passes, so merging ships exactly what was tested. |

## Tests

The **Server boot test** Action runs on every change to the mod or content:

- **mod** job: builds the jar and runs the NeoForge GameTests (raid won by clearing waves, raid won by
  breaking anchors, lost raid leaves the rift standing, raid explosions spare protected blocks, a
  player entering a dungeon in adventure mode and closing it, and every dungeon placed and cleared).
- **boot** job: starts a dedicated server with the whole pack plus that jar and runs
  `/incursion selftest`, which repeats the raid and dungeon checks next to Create and Sable and checks
  that Sable's ship detection is active.
