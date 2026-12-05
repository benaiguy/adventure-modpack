# Raid and dungeon music

Incursions turns off Minecraft's calm background music when a rift is counting down or raiding within
160 blocks of you, and the whole time you're inside a rift dungeon. On its own that means silence.

To hear your own tracks instead, put them in a small **resource pack** that each player installs. The
mod plays these two sound events if a resource pack provides them:

| Sound event | When it plays |
|---|---|
| `incursions:music.raid` | During a rift's countdown and its waves, near the rift |
| `incursions:music.dungeon` | Inside a rift dungeon |

No music files are stored in the public GitHub repo. The resource pack stays private between the four of you.

## Make the pack (Ben, once)

1. Make a folder called `IncursionsMusic` with this layout:
   ```
   IncursionsMusic/
     pack.mcmeta
     assets/incursions/sounds.json
     assets/incursions/sounds/music/raid1.ogg
     assets/incursions/sounds/music/raid2.ogg
     assets/incursions/sounds/music/dungeon1.ogg
   ```
2. Tracks must be **.ogg** (Ogg Vorbis). Audacity can export to it: File > Export Audio > Ogg Vorbis.
   Use lowercase file names with no spaces.
3. `pack.mcmeta`:
   ```json
   { "pack": { "pack_format": 34, "description": "Incursions music" } }
   ```
4. `assets/incursions/sounds.json`. List every track; with several, one is picked at random each time:
   ```json
   {
     "music.raid": {
       "sounds": [
         { "name": "incursions:music/raid1", "stream": true },
         { "name": "incursions:music/raid2", "stream": true }
       ]
     },
     "music.dungeon": {
       "sounds": [
         { "name": "incursions:music/dungeon1", "stream": true }
       ]
     }
   }
   ```
   You can leave either entry out. Wherever no track is defined, you get silence instead.
5. Zip the **contents** of the folder, so `pack.mcmeta` sits at the top level of the zip, not inside a
   subfolder. Name it `IncursionsMusic.zip`.

## Install it (every player)

1. In Prism Launcher, right-click **Adventure Pack** > **Folder**, then open `.minecraft/resourcepacks`
   (or `minecraft/resourcepacks`). Drop `IncursionsMusic.zip` in.
2. In game: Options > Resource Packs, move **Incursions music** to the right-hand side, then Done.

The pack's auto-updater leaves this file alone, so you only install it once. To share it, send the zip
privately (Discord, Google Drive and so on). Don't commit it to the GitHub repo.

The music volume follows the **Music** slider in Options > Music & Sounds.
