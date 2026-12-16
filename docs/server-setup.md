# Server setup (Ben's PC, Windows)

The server uses the same pack as the players. Before each start it runs
packwiz-installer in **server mode**, which skips client-only mods.

## One-time setup

1. Install a 64-bit **Java 21** JDK, for example [Adoptium Temurin 21](https://adoptium.net/temurin/releases/?version=21).
2. Make a folder for the server, e.g. `C:\MinecraftServer\AdventurePack`.
3. Download the **NeoForge installer** for the version listed in `pack/pack.toml`
   (`neoforge = "..."`) from <https://projects.neoforged.net/neoforged/neoforge>, put it in that folder, and run:
   ```
   java -jar neoforge-<version>-installer.jar --installServer
   ```
4. Download `packwiz-installer-bootstrap.jar` from
   <https://github.com/packwiz/packwiz-installer-bootstrap/releases/latest> into the same folder.
5. Download [`server/start.bat`](https://raw.githubusercontent.com/benaiguy/adventure-modpack/main/server/start.bat)
   into that folder. The easiest way is to open a Command Prompt in the folder and run:
   ```
   curl -L -o start.bat https://raw.githubusercontent.com/benaiguy/adventure-modpack/main/server/start.bat
   ```
   Each time it runs, it:
   - updates the pack with packwiz-installer in server mode,
   - backs up the world automatically if the update changed a world-critical mod (see [Automatic backups](#automatic-backups)),
   - starts the server.
6. Edit `user_jvm_args.txt` and set the memory:
   ```
   -Xms8G
   -Xmx8G
   ```
   Raise both to 10G or 12G later if `/spark health` shows memory pressure.
7. Run `start.bat` once. It stops and asks you to accept the EULA: open `eula.txt`, set `eula=true`, and run `start.bat` again.
8. Forward TCP port **25565** on your router to this PC, and allow Java through Windows Firewall.
   If port forwarding isn't possible, use a tunnel such as [playit.gg](https://playit.gg/).
9. For proximity voice chat (Simple Voice Chat), also forward **UDP** port **24454** to this PC and allow it
   through Windows Firewall. It's UDP, not TCP, and it's separate from 25565. Without it, the game works but
   players see a "voice chat not connected" icon. If you use a tunnel instead, it must carry UDP 24454 too.

## Recommended first-run steps

- Pre-generate the world so exploring doesn't lag: `/chunky radius 3000` then `/chunky start`.
- In `config/simulated-server.toml`, consider lowering `maxBlocksMoved` (default 128000) if huge ships cause lag.
- Keep `sub_level_substeps_per_tick = 2` in `config/sable-server.toml`.
- Optional: set `pvp=false` in `server.properties` if nobody wants friendly fire.
- Config files the pack ships (under `pack/config/` in the repo) are overwritten on every start, so
  make lasting config changes in the repo. See [mod-configs.md](mod-configs.md).

## Updating

Just restart the server: `start.bat` pulls the latest pack before it boots, and backs up the
world first when the update touches a world-critical mod.

## Automatic backups

`start.bat` lists the mod jars in `mods\` before and after the pack update. If a jar whose name
contains one of the words in `WATCH` was added, removed or changed version, it zips the world
folder (the `level-name` from `server.properties`, normally `world`) into
`backups\world-YYYY-MM-DD_HH-MM-SS.zip` **before** the server starts, and lists what changed.

- **Watched by default:** `create sable aeronautics simulated incursions`. That covers Create,
  Sable, Create: Aeronautics, every Create or Aeronautics addon (their jar names contain those
  words) and our Incursions mod.
- **Keeps** the newest 5 automatic backups and deletes older ones.
- **Manual backup:** run `start.bat backup` to back up no matter what changed.
- If the zip fails, it says so and asks whether to start anyway.
- To change any of this, edit the **Settings** block at the top of `start.bat`: add words to
  `WATCH`, set `BACKUP_ON_ANY_CHANGE=1` to back up on every mod change, or change `KEEP_BACKUPS`.

To restore a backup: stop the server, rename the current `world` folder (e.g. to `world-broken`),
then extract the zip into the server folder so you get `world\level.dat` back.

NeoForge and Minecraft versions are not updated by `start.bat` (you install NeoForge by hand), so
when you update NeoForge, run `start.bat backup` once afterwards, or copy the `world` folder first.
