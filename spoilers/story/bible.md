# Story bible (game master only)

Players: please don't read this. Claude is the game master; Ben is a player and never narrates.
Tone: light, warm, a little mysterious, Zelda-flavoured (a guide's voice, a sealed evil, collectible
shards, dungeons with a heart at the end). Four co-op players. Story is told through the quest book,
dungeon journals, signs, titles and loot, never by a human narrator.

## The world

- **Vael** was once a whole world. Its engineers, **the Makers**, held it together with great
  gear-and-brass engines called **seals**. Create machinery is the Makers' old craft rediscovered.
- **The Hollow** is the hungry dark between worlds. It wore at the seals until the great seal failed
  and Vael shattered into a thousand **shards**. Some shards are pocket dimensions now (rift dungeons).
- The players' land is a rare **whole** world. That makes it a prize.
- **The Sundered Host**: the lost and drowned of broken worlds (husks, strays, illagers, later worse),
  marching out of the Hollow through rifts. Played completely straight: a dread, world-ending horde.
  Their leader, whom they call **the Crown**, is secretly a sheep (see "The Crown" below).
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
and pillagers led by a "Host Bellwether" (the officer rank; was "Host Sergeant"); gentle at tier 0 and grows with the tier. Random raids never name a fixed dungeon; story dungeons come only from story rifts, and story raids
(`schedule_weight` 0) never open on the schedule. **Loot dungeons (Ben, 2026-12-12, reversing the Dec 6 rule):**
a won random rift sometimes (50% by default, Ben 2026-12-12) holds open into a short standalone loot dungeon with general
loot and no story beats: lesser shards of Vael the Hollow has drifted near. So far: **The Mossbound Shrine**
(overgrown pilgrim shrine; two-plate kneeling puzzle, vine lever, the Mossback), **The Drowned Cistern**
(reservoir; three sluice wheels on islands, the Tide Captain), **The Cinder Vault** (tier 1+, smithy;
slag-pit climb, light three blast furnaces, two Rift Locks, the Cinder Smith), **The Frostbound Barrow**
(ice barrow; slippery hall, trapdoor shutters under clear ice, the Rime Thane), **The Sandswept Tomb** (desert
tomb; pull the lever under the gold in two crypts, the Sand-Wrapped King), **The Amethyst Hollow** (tier 1+,
geode; three targets raise a crystal bridge, spider garden, the Hollow Chorister, a witch), **The Webbed
Archive** (spider library; ladder galleries, red and green levers, the Broodmother), **The Fungal Deep**
(mushroom grotto; fence-gate pens under red caps, dripleaf hop, the Sporecap, a bogged). Large ones, both
tier 1+: **The Shattered Observatory** (two floors, three keys and locks, star levers, a clockwork gauntlet,
bookcase climb, the Stargazer, an evoker) and **The Sunken Necropolis** (four crypts, four keys and locks,
gravestone hop, targets, head levers, the Drowned Abbot who rises again in the Sanctum). Ten in the pool
(Ben asked for 8, then 7 more on 2026-12-12: 5 regular, 2 large). A failed dungeon run leaves a dark portal that
corrupts the ground and reopens with stronger waves at the next scheduled rift.

**The Gearwright's Hold** (Dec 2026; chapter 4 "The Vanguard's Hold": after beating a Host Vanguard, Ilsa traces the vanguard to its muster hall and a quest opens the one-time story rift **The Muster Breach** (`gearwrights_muster`), which leads into the Hold): a Maker workshop-fortress shard.
Tobin Hale, its gearwright, kept the Hold's seal-core and built **the Iron Warden** automaton (Mowzie's
Ferrous Wroughtnaut) to guard it; the Host made the Hold its vanguard's barracks, twisted the core into
a heart and the Hollow's taint woke the Warden. Tobin speaks through journal pages on lecterns (dry, a bad shot). A Host
hanging sign reads "BY ORDER OF THE CROWN": the first hint at the Hollow Crown. Route: muster hall fight, Gear
Court hub, Tobin's Study (lever riddle: sun and sea on, forest and night off) gives a bow, Target Range
(three targets light three bulbs, bridge, key), Gear Pit parkour (lever bridge for everyone, key), two
Rift Locks, the Warden ("strike his back"), heart. Ilsa's follow-up page names Tobin and notes the Host
"never had a crown before".

Not yet revealed: who the Crown is (a sheep), what the shards are for, where Ilsa is, the far signal's source.

## The Crown (the big secret, and the running joke)

Ben's ask (2026-12-06): the horde is played straight, but the overlord behind it is something mundane
gone overboard, and comical clues pile up through the story. The subject should be something the
players meet in ordinary Minecraft, away from the rifts. Chosen: **a sheep who was sheared one time too
many.**

- **Who**: an ordinary sheep from a farm in one of the broken worlds (possibly Vael). Sheared over and
  over, it wandered off furious, fell through a seam into the Hollow, and kept walking. The Hollow is
  only hunger and has no will of its own; it took the will of the angriest thing that fell in. The Host
  now marches for that grudge and calls its leader **the Crown** ("BY ORDER OF THE CROWN" in the Hold).
- **Why the players' world**: a whole world full of sheep, and four people who shear them constantly
  for beds, banners and wool farms. From the Crown's view the players are the worst offenders alive.
- **Host rules**: wool is sacred, so no Host mob ever wears or carries wool; shears are banned and
  confiscated. The Host's war-mark is a horned sheep face carved in bone. Officers are **Bellwethers**
  (lead sheep wear the bell). Rations are grass and hay. Future generals: titles like Grand Ram,
  Lord Mutton (never say the name in front of them).
- **Tone rules**: the narrator, Ilsa and the Host never wink. Clues stay deniable for a long time and
  pile up; each one alone is a little odd, together they are ridiculous. Ilsa notices the clues, finds
  them baffling, and never guesses (her bafflement is a running joke in her pages). Quest text can
  carry dry asides (grey, in parentheses) about sheep watching the players.
- **Still open (decide with Ben, don't build yet)**: how and when the reveal happens, the final boss
  fight, the Crown's real name (ideas: a soft farm name like Mabel or Dolly, found on a collar tag).
  An earlier pitch had a towering ram whose wool regrows mid-fight, shorn bald to win, going jeb_
  rainbow when beaten; Ben wants to revisit it later.

### Clue ledger (what is planted where)

| Where | Clue |
| --- | --- |
| Every raider and guardian | Host Mask: bone sheep face, ram horns, purple war paint (`incursions:host_mask`). Named officers wear the Bellwether's Mask (gold trim, bigger gilded horns, a bell). Mobs of other shapes (bosses) keep their own look. |
| Raids and dungeons | Host mobs sometimes let out a low, slow bleat mid-fight (about one every 2.5 minutes per mob). |
| Everyday play | Shearing a sheep has a 4% chance (server config `story.omenChance`) of an omen in chat: "Somewhere far away, something stops chewing." and five others (`HostQuirks`). |
| Ch1 *The Ground Hums* | Cows and pigs don't care about the hum; every sheep stops grazing to stare at it. |
| Ch1 *A Fine Fleece* (side quest) | Shear a sheep; it gives you a long, flat look. Reward: wheat, "for the sheep, as an apology". |
| Ch2 *Hold the Line* | The raiders' carved horned masks; the Captain's has a bell. |
| Ch2 *What the Vault Kept* | Ilsa: the Host wears its leader's mark, a horned face; she has never seen the face it was carved from. |
| Ch2 *They Will Return* | The Host's horn is always a ram's horn. |
| Ch3 *Full Crew* | The sheep watch you plant your banner (banners are mostly wool). |
| Ch4 *Brass on Their Boots* | Chewed grass in every raider's pockets; Ilsa can't explain it. |
| Gearwright's Hold, muster hall | Hay bales in the Host camp; hanging sign "STANDING ORDERS: 1. No shears. 2. No wool. EVER. 3. Grass: 2/day." next to "BY ORDER OF THE CROWN". |
| Ch4 *Tobin's Notes* | Ilsa on the standing orders: "An army that bans scissors... never one with such specific opinions." |

Ideas for later clues: raiders go for shears and beds first in a raid; a raider stops mid-fight to
"liberate" a sheep from a pen; dyed sheep make the next raid angrier; captured Host orders ("baa-n
all shearing"); the Host's war banner is a single cross-looking sheep; grass tufts as raid loot.

## Threads to pick up next

- **The far signal**: a distant, airship-only location (a sky island or a Maker city fragment) where the
  shards point. Good spot for the first boss rift and a reason to have built ships.
- **Shard use**: let shards be spent at a Maker device to unlock things (a shard-powered compass that
  points to the next rift, or a seal the players rebuild piece by piece as the long arc).
- **Escalation**: rift tiers rise as rifts are sealed; later raids bring named captains, then a general.
- **Base defence** idea (floated, undeveloped): the Host targets machines; protecting a Maker seal at base.

## The Workshop (progression track, Dec 2026)

Ben's ask (2026-12-10): quests should lead the group through the mods: base building, automation, resources,
multiple bases linked by trains. Plan doc: https://claude.ai/artifact/QPU4mStFeQS6qjkhrzeZzz. Ben's decisions
(2026-12-15): HARD gate (story chapter 5 unlocks only after Workshop II's last quest, `ws2_the_workshop_hums`);
waystones unchanged; add Maker relay ruins (worldgen) with restoration quests; Crafts & Additions and
Enchantment Industry are side quests only; bulk sizes 256 alloy / 32 precision mechanisms are fine.

- Files: `spoilers/quests/10_workshop_andesite_age.toml` (Workshop I), `11_workshop_brass_age.toml` (Workshop II).
  Quest ids prefixed `ws1_`, `ws2_`. Tasks are mostly Create/vanilla advancements (ids checked against Create's
  mc1.21.1 source), so earlier progress counts. Item tasks only need the items held (FTB default: not consumed).
- Voice: "A Primer for Apprentices of the Old Craft", author's name scratched out, dry numbered "Lessons".
  Secretly Tobin Hale's (he "went alone. Once."). Reveal optional, later.
- Planned tiers: III Steam and Copper, IV Locomotive Age (story ch6 The Iron Road), V Packages (ch7 The Nether
  Line), VI Big Cannons, VII Sky Industry (ch8 Wool and Thunder). Ch5 The Far Signal follows Workshop II.
- Wool jokes ready to use: windmill sails, airship envelopes and cannon powder charges all need wool.

## Conventions

- Quest ids are permanent (they become FTB Quests ids; renaming one resets its progress). Add new
  chapters as new files in `spoilers/quests/`; add new beats by appending quests.
- Every new raid or dungeon can get its own story advancement: add
  `data/incursions/advancement/story/raids/<raid>.json` or `.../dungeons/<dungeon>.json` with one
  `minecraft:impossible` criterion, and the mod awards it automatically.
- One-time scripted rifts use `/incursion story trigger <flag> <raid>` in a quest reward with `team = true`.
