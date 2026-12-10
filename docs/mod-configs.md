# Mod config review

Reviewed December 2026 against the defaults every mod writes on a fresh server boot
(57 jars, 80+ config files). To get a fresh copy of those defaults, run the **Server boot test**
workflow by hand (Actions > Server boot test > Run workflow): manual runs print every generated
config as a base64 tarball, and every jar's mod ids, in the `boot` job log. Push runs upload the
same configs as the `server-configs` artifact.

## How configs ship

- Anything under `pack/config/` is installed on clients and the server by packwiz on every launch
  and **overwrites the local copy** (no `preserve`). So a tweak made by hand on the server PC lasts
  only until the next start. Make lasting changes here in the repo.
- On NeoForge 1.21.1 almost every mod keeps its server config in `config/`, not in
  `world/serverconfig/`.
- Ship the whole file, not just the changed keys, so the file matches what the mod writes.
- FTB Chunks and FTB Teams also read `world/serverconfig/<name>.snbt`, which beats
  `config/` and packwiz never touches. Use that for a server-only override.

## Changed in the pack

| File | Change | Why |
|---|---|---|
| `carryon-common.toml` | Blacklist the blocks of Sable, Simulated, Aeronautics, Offroad and every Create or Aeronautics addon whose id doesn't start with `create`, plus Lootr, Incursions, Cataclysm, Mowzie's Mobs and Corpse. Blacklist the entities of the same mods (Carry On already blocks `create:*`, but not `createbigcannons:*` and the rest). | Carry On only blocks `create*:*` itself. Picking up a physics assembler, bearing, track, rift block or boss altar while it's part of a build can break a ship, a contraption or a dungeon. |
| `waystones-common.toml` | `transportPets = "ENABLED"` | Tamed pets come along when you use a waystone. Good for our creature collector. |
| `ftbchunks-world.snbt` | `disable_protection: true`, `def_fake_players: true`, `def_pvp: false` | See below. Claims still work for the map and for force-loading. |

### Why claim protection is off

With protection on, a claimed chunk blocks explosions and mob griefing. That's how Incursion raid
mobs break blocks, so a claimed base would be raid-proof, which breaks the raid rule (raids may
damage normal blocks). Protection also stops Create deployers and other machines (fake players)
in claims, and Shtreimel adds its own claim checks on top. With four trusted players on one server,
protection buys nothing. The FTB Chunks config itself suggests turning it off for exactly this case.
`def_fake_players` and `def_pvp` only matter if protection is ever turned back on.

Not covered here: `pvp` in `server.properties` is on the server PC, not in the repo. Set
`pvp=false` there if nobody wants friendly fire (Cataclysm weapons have area damage).

## Checked and left at the default

- **Create** (`create-server.toml`): sensible as shipped. Contraptions move up to 2048 blocks,
  trains are capped at 128 blocks long.
- **Sable** (`sable-server.toml`): keep `sub_level_substeps_per_tick = 2`.
- **Simulated** (`simulated-server.toml`): `maxBlocksMoved = 128000` per physics build. Lower it
  only if a huge ship lags the server. `/shtreimel lag autotune` and spark name the culprit.
- **Aeronautics, Propulsion, High Seas, Submarine, Bits 'n' Tracks, Offroad**: physics and
  thrust tuning only. Submarines implode below their rated depth (`implosionDepth = 120` for a weak
  hull). That's intended.
- **Create Big Cannons**: cannons can burst if loaded wrong (`disableAllCannonFailure = false`)
  and shells destroy blocks (`damageRestriction = "ALL_DAMAGE"`). Both are part of the mod's
  challenge. Shells can chunk-load, capped by Ritchie's Projectile Lib at 64 chunks.
- **Cataclysm and Mowzie's Mobs bosses**: health and damage at 1.0x, out-of-combat healing on.
  Cataclysm bosses also cap the damage they take per hit and per second, which slows a group of four
  more than it slows one player. Bosses break blocks in their own arenas and ignore the mobGriefing
  game rule. That's normal for those mods.
- **Corpse**: anyone can loot a corpse (`only_owner = false`), and full corpses never despawn. Good
  for co-op recovery.
- **Lootr**: every player gets their own loot from each chest. Chests don't refresh.
- **Waystones**: XP cost per trip, cooldowns on, and each player has to activate each waystone
  themselves. Sharestones exist for shared networks.
- **FTB Chunks**: 500 claims, 25 force-loaded chunks per team. Force-loaded chunks only tick while a
  team member is online (`force_load_mode = "default"` without FTB Ranks). That's fine for a server
  that only runs while people play.
- **Redomesticate**: pets still teleport to their owner, which is untested on moving ships.
- **Incursions** (`incursions-server.toml`): our own mod. See `docs/incursions.md`.
- **Performance mods** (ModernFix, FerriteCore, Lithium, spark, Chunky): defaults.

## Knobs worth trying later

| If players say... | Try |
|---|---|
| Bosses melt too fast with four people | Cataclysm `[mobs.<boss>.combat_config] health_multiplier = 1.5`, Mowzie's `[mobs.<boss>.combat_config] health_multiplier = 1.5` |
| Waystone XP costs hurt | Waystones `enableCosts = false` |
| Cannon bursts are frustrating | CBC `disableAllCannonFailure = true` |
| Cannon fire wrecks the terrain | CBC `damageRestriction = "NO_EXPLOSIVE_DAMAGE"` |
| Big ships lag | Simulated `maxBlocksMoved`, Sable `sub_level_tracking_range` (320 blocks) |
| Machines should run with nobody online | FTB Chunks `force_load_mode: "always"` |
| Carrying other players gets silly | Carry On `pickupPlayers = false` |
