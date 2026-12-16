# Adventure Pack: player setup

Welcome! This gets you from nothing to playing on Ben's server in about 15 minutes.
You only do it once. After that, you just press Play.

**You need:** a computer (Windows, Mac or Linux) and a Microsoft account that owns
**Minecraft: Java Edition**. 16 GB of RAM or more in your computer is best.

## 1. Install Prism Launcher

Prism Launcher is a free app that runs modded Minecraft. We use it instead of the normal Minecraft launcher.

1. Go to <https://prismlauncher.org/download/>, pick your system, and install it like any other app.
   - On Windows, if a blue "Windows protected your PC" box appears, click **More info**, then **Run anyway**.
2. Open Prism. If it asks a few first-time questions (language, Java, theme), the defaults are fine.
   If it offers to download Java for you, say yes.

## 2. Sign in with your Microsoft account

1. Click **Accounts** in the top right, then **Manage Accounts**.
2. Click **Add Microsoft** and follow the steps. It shows a short code and a web page; sign in there with the
   account you use for Minecraft and enter the code.
3. Close the window. Your name now shows in the top right.

## 3. Add the Adventure Pack

1. Click **Add Instance** (top left), then **Import** on the left side.
2. Paste this link into the box:

   ```
   https://github.com/benaiguy/adventure-modpack/raw/main/prism/AdventurePack.zip
   ```

3. Click **OK**. **Adventure Pack** now appears in your list.

## 4. Give it more memory (if you can)

The pack is set to use 6 GB. If your computer has **16 GB of RAM or more**, give it 8 GB:

1. Right-click **Adventure Pack** and choose **Edit**.
2. Click **Settings** on the left, then the **Java** tab.
3. Make sure **Memory** is ticked, and set **Maximum memory allocation** to **8192 MiB**.
4. Close the window.

If your computer has 8 GB of RAM, leave this alone. (Not sure? On Windows, open Settings → System → About.
On a Mac, Apple menu → About This Mac.)

## 5. Launch and join Ben's server

1. Double-click **Adventure Pack**. A small window downloads the mods first.
   **The first launch takes several minutes** while it fetches everything. That's normal.
2. When Minecraft opens, click **Multiplayer**, then **Add Server**.
3. Type the server address Ben sends you into **Server Address**. (It isn't written here because this page is public. Ask Ben if you don't have it.)

4. Click **Done**, then double-click the server to join.

## 6. First time on the server: make a party and open the quest book

The story is told through the **quest book**. Open your inventory and click the quest book icon in the
row of small buttons at the top left.

So all four of you share one quest book, make a party first (the first quest explains this too):

1. One person types `/ftbteams party create` in chat.
2. They invite everyone else: `/ftbteams party invite <name>`.
3. Everyone else types `/ftbteams party join <party name>` (press Tab to fill in the name).

Then follow the quests from the top. The **Rift Field Guide** chapter explains how rifts work.

## Voice chat

The pack has **proximity voice chat**: you hear each other only when you're close in game, and voices get
quieter with distance (about 48 blocks max).

1. The first time you join, a short setup screen asks you to pick your microphone. If it doesn't, press **V**.
2. By default you hold **Caps Lock** to talk (push to talk). In the **V** menu you can switch to voice activation
   or change the key.
3. Press **M** to mute your mic, and use the **V** menu to adjust anyone's volume.
4. Want to talk to someone far away? In the **V** menu, open **Groups** and make a group: everyone in it hears
   each other anywhere on the server.

A crossed-out speaker icon in the corner means voice chat couldn't connect. Tell Ben (his server needs one extra
port opened).

## The pack updates itself

Every time you press Play, the pack checks for changes and downloads only what's new, so you'll always match
the server. You never need to reinstall. If Ben says "I updated the pack", just close Minecraft and launch again.

## If something goes wrong

| Problem | Try this |
|---|---|
| Stuck on the download window for ages | The first launch is slow. Give it 10 minutes. If it fails, check your internet and launch again; it picks up where it left off. |
| "Failed to run pre-launch command" or an update error | Usually a brief internet hiccup. Wait a minute and launch again. |
| Game crashes or freezes while loading | Close it and launch again. If it keeps happening, lower memory to 6144 MiB (step 4) if you raised it, or close other apps. |
| "Outdated client" or "mod mismatch" when joining | Your pack is behind the server. Close Minecraft fully and launch again so it updates. |
| "Can't connect to server" / "Connection timed out" | Check the address with Ben, and make sure his server is running. |
| Prism says you don't own Minecraft | Sign in with the Microsoft account that bought Minecraft: Java Edition (step 2). |
| Nobody can hear me / crossed-out speaker icon | Press **V** and check your microphone is picked and not muted (**M**). If the icon is crossed out for everyone, Ben's server needs UDP port 24454 opened. |
| Something else | Right-click **Adventure Pack** → **Folder**, open the `logs` folder, and send Ben the `latest.log` file along with a screenshot. |

Have fun, and watch out for portals.
