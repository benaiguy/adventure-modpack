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
5. Save this as `start.bat` in that folder:
   ```bat
   @echo off
   cd /d "%~dp0"
   java -jar packwiz-installer-bootstrap.jar -g -s server https://raw.githubusercontent.com/benaiguy/adventure-modpack/main/pack/pack.toml
   call run.bat nogui
   pause
   ```
6. Edit `user_jvm_args.txt` and set the memory:
   ```
   -Xms8G
   -Xmx8G
   ```
   Raise both to 10G or 12G later if `/spark health` shows memory pressure.
7. Run `start.bat` once. It stops and asks you to accept the EULA: open `eula.txt`, set `eula=true`, and run `start.bat` again.
8. Forward TCP port **25565** on your router to this PC, and allow Java through Windows Firewall.
   If port forwarding isn't possible, use a tunnel such as [playit.gg](https://playit.gg/).

## Recommended first-run steps

- Pre-generate the world so exploring doesn't lag: `/chunky radius 3000` then `/chunky start`.
- In `config/simulated-server.toml`, consider lowering `maxBlocksMoved` (default 128000) if huge ships cause lag.
- Keep `sub_level_substeps_per_tick = 2` in `config/sable-server.toml`.
- Back up the `world` folder before every pack update that changes Create, Sable or Aeronautics versions.

## Updating

Just restart the server: `start.bat` pulls the latest pack before it boots.
