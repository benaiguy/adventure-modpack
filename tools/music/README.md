# Incursions music

Original chiptune tracks, composed for this pack and generated entirely in code
(pulse, triangle and noise channels synthesized with numpy, encoded to Ogg Vorbis
with ffmpeg). No samples or melodies from other games.

| Sound event | File | Length | Plays |
|---|---|---|---|
| `incursions:music.raid_countdown` | `raid_countdown.ogg` | 60 s loop | rift warning countdown |
| `incursions:music.raid_combat` | `raid_combat.ogg` | 51 s loop | raid waves |
| `incursions:music.dungeon` | `dungeon.ogg` | 69 s loop | inside the rift dimension |
| `incursions:music.boss` | `boss.ogg` | 46 s loop | boss fights (not triggered yet) |
| `incursions:music.victory` | `victory.ogg` | 7 s sting | raid won / dungeon cleared |
| `incursions:music.defeat` | `defeat.ogg` | 10 s sting | raid or dungeon lost |

Regenerate (needs python3, numpy, ffmpeg with libvorbis):

```
python3 tools/music/songs.py mod/src/main/resources/assets/incursions/sounds/music
python3 tools/music/songs.py <outdir> boss      # just one track
```

A private resource pack can override any of these with `"replace": true` in its own
`assets/incursions/sounds.json`.
