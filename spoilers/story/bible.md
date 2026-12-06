# Story bible (game master only)

Players: please don't read this. Claude is the game master; Ben is a player and never narrates.
Tone: light, warm, a little mysterious, Zelda-flavoured (a guide's voice, a sealed evil, collectible
shards, dungeons with a heart at the end). Four co-op players. Story is told through the quest book,
dungeon signs, titles and loot, never by a human narrator.

## The world

- **Vael** was once a whole world. Its engineers, **the Makers**, held it together with great
  gear-and-brass engines called **seals**. Create machinery is the Makers' old craft rediscovered.
- **The Hollow** is the hungry dark between worlds. It wore at the seals until the great seal failed
  and Vael shattered into a thousand **shards**. Some shards are pocket dimensions now (rift dungeons).
- The players' land is a rare **whole** world. That makes it a prize.
- **The Sundered Host**: the lost and drowned of broken worlds (husks, strays, illagers, later worse),
  marching out of the Hollow through rifts. Their leader is not yet named or seen. Planned reveal:
  **the Hollow Crown**, a will without a body that wants a whole world to wear.
- **Rift Hearts** are stolen Maker **seal-cores**, twisted to hold rifts open. Silencing a heart closes
  the rift and frees a **Rift Shard** (item `incursions:rift_shard`), a living piece of Vael.
- **Ilsa Marrow**, last **Keeper of the Vault**, speaks through a letter that appears in each player's
  pocket and fills in over time. She is trapped somewhere in the Hollow. She asks the players to keep
  every shard "for a reason". Keep her sympathetic but slightly too knowing; an optional later twist is
  that she needs the shards to free herself, and the Host wants them too.

## Revealed so far (opening questline, chapters 1 to 3)

1. **Gears and Omens**: the letter ("the land beneath your feet is whole"), Create basics, the hum,
   "there will be anchors, break the anchors". Ends with *Answer the Call*, which opens the First Breach
   (`/incursion story trigger first_breach incursions:first_breach`).
2. **The First Breach**: raid, the Shattered Vault dungeon ("We sealed the vault to keep it in. It sealed
   the vault on us."), first Rift Shard, Ilsa names herself and explains Vael, the Makers, the Hollow,
   the Sundered Host, seal-cores and shards. *They Will Return* turns the rift schedule on.
3. **Wings of Brass**: "the Makers flew"; brass, precision mechanisms, first Aeronautics flight, a crew of
   four flying 500+ blocks. Teaser: the shards hum and point toward something beyond the horizon.

Difficulty (Ben, 2026-12-06): the first rift must not be deadly. First Breach and the Shattered Vault
are tuned gentle (husks, one stray, zombie guards with stone swords; no vindicators or creepers).
Save axes, creepers and vindicators for higher tiers or later raids.

Nightly rifts (after *They Will Return*): **Host Vanguard** (`host_vanguard`), husks, a drowned, a stray
and pillagers led by a "Host Sergeant"; gentle at tier 0 and grows with the tier. **Rule (Ben, 2026-12-06): random/scheduled raids never have dungeons**; dungeons come only from story rifts; story raids
(`schedule_weight` 0) never open on the schedule. A failed dungeon run leaves a dark portal that
corrupts the ground and reopens with stronger waves at the next scheduled rift.

**The Gearwright's Hold** (Dec 2026; chapter 4 "The Vanguard's Hold": after beating a Host Vanguard, Ilsa traces the vanguard to its muster hall and a quest opens the one-time story rift **The Muster Breach** (`gearwrights_muster`), which leads into the Hold): a Maker workshop-fortress shard.
Tobin Hale, its gearwright, kept the Hold's seal-core and built **the Iron Warden** automaton (Mowzie's
Ferrous Wroughtnaut) to guard it; the Host made the Hold its vanguard's barracks, twisted the core into
a heart and the Hollow's taint woke the Warden. Tobin speaks through signs (dry, a bad shot). A Host
sign reads "BY ORDER OF THE CROWN": the first hint at the Hollow Crown. Route: muster hall fight, Gear
Court hub, Tobin's Study (lever riddle: sun and sea on, forest and night off) gives a bow, Target Range
(three targets light three bulbs, bridge, key), Gear Pit parkour (lever bridge for everyone, key), two
Rift Locks, the Warden ("strike his back"), heart. Ilsa's follow-up page names Tobin and notes the Host
"never had a crown before".

Not yet revealed: the Hollow Crown, what the shards are for, where Ilsa is, the far signal's source.

## Threads to pick up next

- **The far signal**: a distant, airship-only location (a sky island or a Maker city fragment) where the
  shards point. Good spot for the first boss rift and a reason to have built ships.
- **Shard use**: let shards be spent at a Maker device to unlock things (a shard-powered compass that
  points to the next rift, or a seal the players rebuild piece by piece as the long arc).
- **Escalation**: rift tiers rise as rifts are sealed; later raids bring named captains, then a general.
- **Base defence** idea (floated, undeveloped): the Host targets machines; protecting a Maker seal at base.

## Conventions

- Quest ids are permanent (they become FTB Quests ids; renaming one resets its progress). Add new
  chapters as new files in `spoilers/quests/`; add new beats by appending quests.
- Every new raid or dungeon can get its own story advancement: add
  `data/incursions/advancement/story/raids/<raid>.json` or `.../dungeons/<dungeon>.json` with one
  `minecraft:impossible` criterion, and the mod awards it automatically.
- One-time scripted rifts use `/incursion story trigger <flag> <raid>` in a quest reward with `team = true`.
