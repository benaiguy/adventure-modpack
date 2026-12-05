# Raid and dungeon music

Incursions turns off Minecraft's calm background music when a rift is counting down or raiding within
160 blocks of you, and the whole time you're inside a rift dungeon. On its own that means silence.

The mod has six music sound events. Original chiptune tracks for them ship in the mod jar, in
`mod/src/main/resources/assets/incursions/`. Any event with no track defined is silent.

| Sound event | When it plays |
|---|---|
| `incursions:music.raid_countdown` | During a rift's warning countdown, near the rift |
| `incursions:music.raid_combat` | During the raid waves, near the rift |
| `incursions:music.dungeon` | Inside a rift dungeon |
| `incursions:music.boss` | Reserved for boss fights (no bosses yet) |
| `incursions:music.victory` | A short sting when a raid is won or a dungeon is cleared |
| `incursions:music.defeat` | A short sting when a raid is lost (the rift holds and goes dormant) |

## Optional: replace the tracks with your own (private resource pack)

You can override any of these with your own .ogg files in a resource pack you share privately with
the other players. Never commit third-party music to the public GitHub repo.

### Make the pack (Ben, once)

1. Make a folder called `IncursionsMusic` with this layout:
   ```
   IncursionsMusic/
     pack.mcmeta
     assets/incursions/sounds.json
     assets/incursions/sounds/music/raid1.ogg
     assets/incursions/sounds/music/raid2.ogg
     assets/incursions/sounds/music/dungeon1.ogg
   ```
   Use file names different from the built-in tracks, for example prefix them with `my_`.
2. Tracks must be **.ogg** (Ogg Vorbis). Audacity can export to it: File > Export Audio > Ogg Vorbis.
   Use lowercase file names with no spaces.
3. `pack.mcmeta`:
   ```json
   { "pack": { "pack_format": 34, "description": "Incursions music" } }
   ```
4. `assets/incursions/sounds.json`. List every track; with several, one is picked at random each time.
   `"replace": true` swaps out the built-in tracks for that event:
   ```json
   {
     "music.raid_combat": {
       "replace": true,
       "sounds": [
         { "name": "incursions:music/raid1", "stream": true },
         { "name": "incursions:music/raid2", "stream": true }
       ]
     },
     "music.dungeon": {
       "replace": true,
       "sounds": [
         { "name": "incursions:music/dungeon1", "stream": true }
       ]
     }
   }
   ```
   Events you leave out keep the built-in tracks. The mod loops raid and dungeon tracks itself, so a
   track should loop cleanly (no silence at the start or end); one is picked each time the music starts.
5. Zip the **contents** of the folder, so `pack.mcmeta` sits at the top level of the zip, not inside a
   subfolder. Name it `IncursionsMusic.zip`.

### Install it (every player)

1. In Prism Launcher, right-click **Adventure Pack** > **Folder**, then open `.minecraft/resourcepacks`
   (or `minecraft/resourcepacks`). Drop `IncursionsMusic.zip` in.
2. In game: Options > Resource Packs, move **Incursions music** to the right-hand side, then Done.

The pack's auto-updater leaves this file alone, so you only install it once. To share it, send the zip
privately (Discord, Google Drive and so on). Don't commit it to the GitHub repo.

## Volume

Each player sets their own music volume in game: **Mods** (title screen, or Options > Mods in game) >
**Incursions** > **Config**. There is one slider for all Incursions music and one per track (raid countdown,
raid combat, dungeon, boss, victory sting, defeat sting), in percent. The overall slider starts at 33%, and the
track sliders start at 100%. Changes apply immediately, even
while a track is playing.

The actual loudness is Minecraft's **Music** slider (Options > Music & Sounds) times the Incursions slider
times the track's slider. The settings live in `config/incursions-client.toml` in the instance folder.
