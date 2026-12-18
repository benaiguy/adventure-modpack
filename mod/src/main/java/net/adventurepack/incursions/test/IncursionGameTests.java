package net.adventurepack.incursions.test;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicReference;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.ModContent;
import net.adventurepack.incursions.compat.GriefGuard;
import net.adventurepack.incursions.compat.SableCompat;
import net.adventurepack.incursions.content.DungeonDefinition;
import net.adventurepack.incursions.content.IncursionContent;
import net.adventurepack.incursions.content.RaidDefinition;
import net.adventurepack.incursions.incursion.Difficulty;
import net.adventurepack.incursions.incursion.Incursion;
import net.adventurepack.incursions.incursion.IncursionSchedule;
import net.adventurepack.incursions.incursion.IncursionScheduler;
import net.adventurepack.incursions.incursion.IncursionManager;
import net.adventurepack.incursions.incursion.IncursionMobs;
import net.adventurepack.incursions.incursion.Phase;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Explosion;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/**
 * GameTests, run by {@code ./gradlew runGameTestServer} (the mod on its own, no other mods).
 * Template {@code incursions:platform} is a 16x8x16 box with a stone floor at y=0.
 */
@GameTestHolder(Incursions.MOD_ID)
@PrefixGameTestTemplate(false)
public final class IncursionGameTests {
    private static final String PLATFORM = "platform";
    private static final ResourceLocation QUICK = Incursions.id("test/quick");
    private static final ResourceLocation TIMEOUT = Incursions.id("test/timeout");
    private static final ResourceLocation MINI_VAULT = Incursions.id("test/mini_vault");
    /** Where tests put the portal frame's bottom-left corner, relative to the platform. */
    private static final BlockPos PORTAL = new BlockPos(6, 1, 8);

    private IncursionGameTests() {}

    private static void killAll(ServerLevel level, java.util.Set<UUID> uuids) {
        for (UUID u : List.copyOf(uuids)) {
            Entity e = level.getEntity(u);
            if (e != null) e.kill();
        }
    }

    @GameTest(template = PLATFORM)
    public static void contentLoads(GameTestHelper helper) {
        helper.assertTrue(IncursionContent.errors().isEmpty(), "content errors: " + IncursionContent.errors());
        for (ResourceLocation id : SelfTest.REQUIRED_RAIDS) {
            helper.assertTrue(IncursionContent.raids().containsKey(id), "missing raid " + id);
        }
        for (ResourceLocation id : SelfTest.REQUIRED_DUNGEONS) {
            helper.assertTrue(IncursionContent.dungeons().containsKey(id), "missing dungeon " + id);
        }
        helper.assertTrue(IncursionManager.riftLevel(helper.getLevel().getServer()) != null, "rift dimension missing");
        // Story raids are manual only; the nightly schedule needs at least one non-story raid.
        helper.assertTrue(IncursionContent.raid(Incursions.id("first_breach")).orElseThrow().scheduleWeight() == 0,
                "the story raid must stay out of the random pool");
        helper.assertTrue(!IncursionScheduler.poolFor(IncursionContent.raids(), 0).isEmpty(), "no raid in the schedule pool at tier 0");
        // Random (scheduled) raids never name a fixed dungeon: fixed dungeons are story dungeons. Won random
        // rifts sometimes open a loot dungeon from the random pool instead (Ben, 2026-12-12).
        IncursionContent.raids().forEach((id, raid) -> helper.assertTrue(raid.scheduleWeight() == 0 || raid.dungeon().isEmpty(),
                "scheduled raid " + id + " must not have a fixed (story) dungeon"));
        // Story dungeons stay out of the loot pool, and no raid's fixed dungeon is a loot dungeon.
        for (ResourceLocation story : SelfTest.STORY_DUNGEONS) {
            helper.assertTrue(IncursionContent.dungeon(story).orElseThrow().randomWeight() == 0, "story dungeon " + story + " is in the loot pool");
        }
        IncursionContent.raids().forEach((id, raid) -> raid.dungeon().ifPresent(dn -> helper.assertTrue(
                IncursionContent.dungeon(dn).map(dd -> dd.randomWeight() == 0).orElse(true), "raid " + id + " opens loot dungeon " + dn)));
        for (ResourceLocation id : SelfTest.LOOT_DUNGEONS) {
            helper.assertTrue(IncursionContent.dungeon(id).map(dd -> dd.randomWeight() > 0).orElse(false), "missing loot dungeon " + id);
        }
        helper.assertTrue(!IncursionScheduler.lootDungeonPool(IncursionContent.dungeons(), 0).isEmpty(), "no loot dungeon at tier 0");
        helper.succeed();
    }

    /** Won random rifts roll for a loot dungeon: never at 0%, always at 100%, only from the pool, tier-gated. */
    @GameTest(template = PLATFORM)
    public static void lootDungeonRoll(GameTestHelper helper) {
        var dungeons = IncursionContent.dungeons();
        var random = net.minecraft.util.RandomSource.create(1212);
        java.util.Set<ResourceLocation> seen = new java.util.HashSet<>();
        for (int i = 0; i < 400; i++) {
            helper.assertTrue(IncursionScheduler.pickLootDungeon(dungeons, 0, 0, random).isEmpty(), "rolled a dungeon at 0%");
            ResourceLocation id = IncursionScheduler.pickLootDungeon(dungeons, 10, 100, random).orElse(null);
            helper.assertTrue(id != null, "no dungeon at 100%");
            DungeonDefinition def = dungeons.get(id);
            helper.assertTrue(def != null && def.randomWeight() > 0, "picked " + id + ", which is not a loot dungeon");
            seen.add(id);
            ResourceLocation low = IncursionScheduler.pickLootDungeon(dungeons, 0, 100, random).orElse(null);
            helper.assertTrue(low != null && dungeons.get(low).minTier() == 0, "picked " + low + " below its min tier");
        }
        helper.assertTrue(seen.containsAll(SelfTest.LOOT_DUNGEONS), "not every loot dungeon came up in 400 rolls: " + seen);
        int hits = 0;
        for (int i = 0; i < 1000; i++) {
            if (IncursionScheduler.pickLootDungeon(dungeons, 0, 35, random).isPresent()) hits++;
        }
        helper.assertTrue(hits > 270 && hits < 430, "35% chance came up " + hits + " times in 1000");
        helper.succeed();
    }

    /** A won random rift never rolls one of the last two dungeons opened, unless nothing else is left. */
    @GameTest(template = PLATFORM)
    public static void lootDungeonSkipsRecent(GameTestHelper helper) {
        var dungeons = IncursionContent.dungeons();
        var random = net.minecraft.util.RandomSource.create(1812);
        var pool = IncursionScheduler.lootDungeonPool(dungeons, 10);
        helper.assertTrue(pool.size() >= 3, "need three loot dungeons for this test");
        java.util.Set<ResourceLocation> recent = java.util.Set.of(pool.get(0).getKey(), pool.get(1).getKey());
        for (int i = 0; i < 300; i++) {
            ResourceLocation id = IncursionScheduler.pickLootDungeon(dungeons, 10, 100, random, recent).orElse(null);
            helper.assertTrue(id != null && !recent.contains(id), "rolled recent dungeon " + id);
        }
        java.util.Set<ResourceLocation> everything = new java.util.HashSet<>();
        pool.forEach(e -> everything.add(e.getKey()));
        helper.assertTrue(IncursionScheduler.pickLootDungeon(dungeons, 10, 100, random, everything).isPresent(),
                "all-recent pool rolled nothing");
        var data = new net.adventurepack.incursions.incursion.IncursionSavedData();
        for (var e : pool.subList(0, 3)) data.noteDungeonOpened(e.getKey());
        helper.assertTrue(data.recentDungeonIds().equals(java.util.Set.of(pool.get(1).getKey(), pool.get(2).getKey())),
                "recent list keeps the last two: " + data.recentDungeons);
        helper.succeed();
    }

    /** Host mobs wear the Host's masks unless a spawn entry picks their headgear; named officers wear the bellwether's. */
    @GameTest(template = PLATFORM)
    public static void hostMobsWearMasks(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos at = helper.absolutePos(new BlockPos(8, 1, 8));
        java.util.function.BiFunction<net.minecraft.world.entity.EntityType<?>, java.util.Map<net.minecraft.world.entity.EquipmentSlot, net.minecraft.world.item.Item>, net.adventurepack.incursions.content.SpawnEntry> entry =
                (type, gear) -> new net.adventurepack.incursions.content.SpawnEntry(type, 1, 0, gear, 1F, java.util.Optional.empty());
        java.util.function.Function<net.adventurepack.incursions.content.SpawnEntry, net.minecraft.world.entity.Mob> spawn = e -> {
            Entity m = IncursionMobs.spawn(level, e, at.getX() + 0.5, at.getY(), at.getZ() + 0.5, IncursionMobs.RAID_TAG, -1);
            helper.assertTrue(m instanceof net.minecraft.world.entity.Mob, "could not spawn " + e.entity());
            return (net.minecraft.world.entity.Mob) m;
        };
        var head = net.minecraft.world.entity.EquipmentSlot.HEAD;
        var husk = spawn.apply(entry.apply(net.minecraft.world.entity.EntityType.HUSK, java.util.Map.of()));
        helper.assertTrue(husk.getItemBySlot(head).is(ModContent.HOST_MASK.get()), "husk has no Host mask");
        helper.assertTrue(husk.hasEffect(net.minecraft.world.effect.MobEffects.GLOWING), "raid mob doesn't glow");
        var officer = spawn.apply(new net.adventurepack.incursions.content.SpawnEntry(net.minecraft.world.entity.EntityType.PILLAGER, 1, 0,
                java.util.Map.of(), 1F, java.util.Optional.of("Host Bellwether")));
        helper.assertTrue(officer.getItemBySlot(head).is(ModContent.BELLWETHER_MASK.get()), "officer has no bellwether mask");
        var helmeted = spawn.apply(entry.apply(net.minecraft.world.entity.EntityType.STRAY, java.util.Map.of(head, net.minecraft.world.item.Items.IRON_HELMET)));
        helper.assertTrue(helmeted.getItemBySlot(head).is(net.minecraft.world.item.Items.IRON_HELMET), "explicit headgear was replaced");
        var cow = spawn.apply(entry.apply(net.minecraft.world.entity.EntityType.COW, java.util.Map.of()));
        helper.assertTrue(cow.getItemBySlot(head).isEmpty(), "a cow got a mask");
        for (Entity e : List.of(husk, officer, helmeted, cow)) e.discard();
        helper.succeed();
    }

    private static net.minecraft.world.entity.Mob spawnHost(GameTestHelper helper, EntityType<?> type, String tag, BlockPos rel) {
        BlockPos at = helper.absolutePos(rel);
        Entity m = IncursionMobs.spawn(helper.getLevel(), new net.adventurepack.incursions.content.SpawnEntry(type, 1, 0, java.util.Map.of(), 1F,
                java.util.Optional.empty()), at.getX() + 0.5, at.getY(), at.getZ() + 0.5, tag, -1);
        helper.assertTrue(m instanceof net.minecraft.world.entity.Mob, "could not spawn " + type);
        return (net.minecraft.world.entity.Mob) m;
    }

    /** A Host skeleton's arrow doesn't hurt a Host zombie, and Host mobs never turn on each other (Ben, 2026-12-14). */
    @GameTest(template = PLATFORM, batch = "host_aggro")
    public static void hostMobsDontInfight(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        var zombie = spawnHost(helper, EntityType.ZOMBIE, IncursionMobs.RAID_TAG, new BlockPos(4, 1, 4));
        var skeleton = spawnHost(helper, EntityType.SKELETON, IncursionMobs.RAID_TAG, new BlockPos(10, 1, 4));
        var guardian = spawnHost(helper, EntityType.HUSK, IncursionMobs.GUARDIAN_TAG, new BlockPos(4, 1, 10));
        var outsider = (Zombie) EntityType.ZOMBIE.spawn(level, helper.absolutePos(new BlockPos(10, 1, 10)), net.minecraft.world.entity.MobSpawnType.COMMAND);
        try {
            float before = zombie.getHealth();
            var arrow = new net.minecraft.world.entity.projectile.Arrow(level, skeleton, new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.ARROW), null);
            helper.assertTrue(!zombie.hurt(level.damageSources().arrow(arrow, skeleton), 6F), "Host arrow hurt a Host zombie");
            helper.assertTrue(!guardian.hurt(level.damageSources().mobAttack(zombie), 6F), "raid mob hurt a guardian");
            helper.assertTrue(zombie.getHealth() == before, "zombie lost health to friendly fire");
            helper.assertTrue(zombie.getLastHurtByMob() == null, "zombie remembers a Host attacker");
            zombie.setTarget(skeleton);
            helper.assertTrue(zombie.getTarget() != skeleton, "Host zombie turned on a Host skeleton");
            guardian.setTarget(zombie);
            helper.assertTrue(guardian.getTarget() != zombie, "guardian turned on a raid mob");
            helper.assertTrue(outsider.hurt(level.damageSources().mobAttack(skeleton), 2F), "a wild zombie was shielded too");
        } finally {
            for (Entity e : List.of(zombie, skeleton, guardian, outsider)) e.discard();
        }
        helper.succeed();
    }

    /** Raid mobs lock on to a player well past vanilla follow range and don't let go when they lose sight. */
    @GameTest(template = PLATFORM, batch = "host_aggro")
    public static void raidMobsHuntPlayers(GameTestHelper helper) {
        ServerPlayer player = helper.makeMockServerPlayerInLevel();
        try {
            player.setGameMode(GameType.SURVIVAL);
            BlockPos far = helper.absolutePos(new BlockPos(8, 1, 8)).east(90);
            player.moveTo(far.getX() + 0.5, far.getY(), far.getZ() + 0.5);
            var zombie = spawnHost(helper, EntityType.ZOMBIE, IncursionMobs.RAID_TAG, new BlockPos(8, 1, 8));
            var wild = (Zombie) EntityType.ZOMBIE.spawn(helper.getLevel(), helper.absolutePos(new BlockPos(4, 1, 4)), net.minecraft.world.entity.MobSpawnType.COMMAND);
            try {
                helper.assertTrue(zombie.getTarget() == player, "raid zombie didn't lock on to a player 90 blocks away");
                helper.assertTrue(zombie.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.FOLLOW_RANGE) >= 128,
                        "follow range not raised");
                zombie.setTarget(null);
                helper.assertTrue(zombie.getTarget() == player, "raid zombie gave up the hunt");
                zombie.setTarget(wild);
                helper.assertTrue(zombie.getTarget() == wild, "raid zombie can't switch to a non-Host target");
                wild.discard();
                helper.assertTrue(net.adventurepack.incursions.incursion.HostAggro.hunt(zombie) == player,
                        "raid zombie didn't go back to hunting the player");
                player.setGameMode(GameType.CREATIVE);
                zombie.setTarget(null);
                helper.assertTrue(zombie.getTarget() == null, "raid zombie kept chasing a creative player");
                helper.assertTrue(net.adventurepack.incursions.incursion.HostAggro.hunt(zombie) == null, "raid zombie hunts creative players");
            } finally {
                zombie.discard();
                wild.discard();
            }
        } finally {
            helper.getLevel().getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /** Every volume slider has a matching registered music event (and the reverse), including the defeat sting. */
    @GameTest(template = PLATFORM)
    public static void musicSlidersMatchSoundEvents(GameTestHelper helper) {
        java.util.Set<String> sliders = new java.util.HashSet<>(java.util.Arrays.asList(
                net.adventurepack.incursions.client.MusicConfig.TRACKS));
        java.util.Set<String> events = new java.util.HashSet<>();
        for (ResourceLocation id : net.minecraft.core.registries.BuiltInRegistries.SOUND_EVENT.keySet()) {
            if (id.getNamespace().equals(Incursions.MOD_ID) && id.getPath().startsWith("music.")) {
                events.add(id.getPath().substring("music.".length()));
            }
        }
        helper.assertTrue(sliders.equals(events), "sliders " + sliders + " vs music events " + events);
        helper.assertTrue(events.contains("defeat"), "music.defeat not registered");
        helper.assertTrue(net.adventurepack.incursions.client.MusicConfig.volume("defeat") >= 0F, "volume lookup failed");
        helper.succeed();
    }

    /** The same checks the full-pack CI job runs with /incursion selftest. */
    @GameTest(template = PLATFORM, timeoutTicks = 200)
    public static void selfTestPasses(GameTestHelper helper) {
        SelfTest.Result result = SelfTest.run(helper.getLevel().getServer(), helper.getLevel(), helper.absolutePos(PORTAL), true);
        helper.assertTrue(result.failed() == 0, String.join("\n", result.lines()));
        helper.succeed();
    }

    @GameTest(template = PLATFORM, timeoutTicks = 600)
    public static void raidIsWonByClearingWaves(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Incursion inc = IncursionManager.start(level, QUICK, helper.absolutePos(PORTAL), true);
        helper.assertBlockPresent(ModContent.RIFT_ANCHOR.get(), PORTAL);
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(!inc.mobs.isEmpty(), "wave 1 not spawned"))
                .thenExecute(() -> {
                    helper.assertBlockPresent(ModContent.RIFT_PORTAL.get(), PORTAL.offset(1, 1, 0));
                    Entity mob = level.getEntity(inc.mobs.iterator().next());
                    helper.assertTrue(mob != null && mob.getTags().contains(IncursionMobs.RAID_TAG), "raid mob not tagged");
                    killAll(level, inc.mobs);
                })
                .thenWaitUntil(() -> helper.assertTrue(inc.waveIndex == 1 && !inc.mobs.isEmpty(), "wave 2 not spawned"))
                .thenExecute(() -> killAll(level, inc.mobs))
                .thenWaitUntil(() -> helper.assertTrue(inc.phase == Phase.CLOSED, "rift not closed, phase " + inc.phase))
                .thenExecute(() -> {
                    helper.assertBlockNotPresent(ModContent.RIFT_ANCHOR.get(), PORTAL);
                    helper.assertBlockNotPresent(ModContent.RIFT_PORTAL.get(), PORTAL.offset(1, 1, 0));
                })
                .thenSucceed();
    }

    @GameTest(template = PLATFORM, timeoutTicks = 400)
    public static void breakingBothAnchorsWinsEarly(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Incursion inc = IncursionManager.start(level, QUICK, helper.absolutePos(PORTAL), true);
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(inc.phase == Phase.RAID, "raid not started"))
                .thenExecute(() -> {
                    helper.setBlock(PORTAL, Blocks.AIR);
                    helper.setBlock(PORTAL.offset(3, 0, 0), Blocks.AIR);
                })
                .thenWaitUntil(() -> helper.assertTrue(inc.phase == Phase.CLOSED, "rift not closed, phase " + inc.phase))
                .thenSucceed();
    }

    @GameTest(template = PLATFORM, timeoutTicks = 400)
    public static void lostRaidLeavesRiftStanding(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Incursion inc = IncursionManager.start(level, TIMEOUT, helper.absolutePos(PORTAL), true);
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(inc.phase == Phase.DORMANT, "raid not lost, phase " + inc.phase))
                .thenExecute(() -> {
                    helper.assertTrue(inc.mobs.isEmpty(), "raid mobs left behind");
                    helper.assertBlockPresent(ModContent.RIFT_PORTAL.get(), PORTAL.offset(1, 1, 0));
                    IncursionManager.forceEnd(level.getServer(), inc, "cancel");
                    helper.assertTrue(inc.phase == Phase.CLOSED, "cancel did not close");
                    helper.assertBlockNotPresent(ModContent.RIFT_FRAME.get(), PORTAL.offset(0, 4, 0));
                })
                .thenSucceed();
    }

    /** Raid explosions break ordinary blocks but not protected ones (Sable sub-level blocks in the pack). */
    @GameTest(template = PLATFORM)
    public static void raidExplosionsSpareProtectedBlocks(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        BlockPos center = new BlockPos(8, 1, 8);
        BlockPos protectedPos = center.offset(1, 0, 0);
        BlockPos ordinaryPos = center.offset(-1, 0, 0);
        helper.setBlock(protectedPos, Blocks.DIRT);
        helper.setBlock(ordinaryPos, Blocks.DIRT);
        BlockPos absProtected = helper.absolutePos(protectedPos);
        Runnable remove = GriefGuard.addProtector((lvl, pos) -> lvl == level && pos.equals(absProtected));
        try {
            BlockPos c = helper.absolutePos(center);
            Zombie raider = helper.spawn(EntityType.ZOMBIE, center.above(3));
            raider.addTag(IncursionMobs.RAID_TAG);
            Explosion raidBlast = new Explosion(level, raider, c.getX() + 0.5, c.getY() + 0.5, c.getZ() + 0.5, 3.0F, false, Explosion.BlockInteraction.DESTROY);
            helper.assertTrue(GriefGuard.isCausedByIncursion(raidBlast), "raid blast not recognised");
            // Fire the detonate event over a known block list, as Explosion.explode() does.
            raidBlast.getToBlow().add(helper.absolutePos(ordinaryPos));
            raidBlast.getToBlow().add(absProtected);
            NeoForge.EVENT_BUS.post(new ExplosionEvent.Detonate(level, raidBlast, new ArrayList<>()));
            helper.assertTrue(raidBlast.getToBlow().contains(helper.absolutePos(ordinaryPos)), "ordinary block removed from raid blast");
            helper.assertTrue(!raidBlast.getToBlow().contains(absProtected), "protected block left in raid blast");

            Zombie bystander = helper.spawn(EntityType.ZOMBIE, center.above(4));
            Explosion otherBlast = new Explosion(level, bystander, c.getX() + 0.5, c.getY() + 0.5, c.getZ() + 0.5, 3.0F, false, Explosion.BlockInteraction.DESTROY);
            otherBlast.getToBlow().add(absProtected);
            NeoForge.EVENT_BUS.post(new ExplosionEvent.Detonate(level, otherBlast, new ArrayList<>()));
            helper.assertTrue(otherBlast.getToBlow().contains(absProtected), "non-raid blast was filtered");
        } finally {
            remove.run();
        }
        helper.succeed();
    }

    /** Even in creative mode, players can't break the heart or frame; anchors stay breakable. */
    @GameTest(template = PLATFORM)
    public static void riftCoreBlocksResistPlayers(GameTestHelper helper) {
        BlockPos heart = new BlockPos(4, 1, 4);
        BlockPos frame = new BlockPos(5, 1, 4);
        BlockPos anchor = new BlockPos(6, 1, 4);
        helper.setBlock(heart, ModContent.RIFT_HEART.get());
        helper.setBlock(frame, ModContent.RIFT_FRAME.get());
        helper.setBlock(anchor, ModContent.RIFT_ANCHOR.get());
        ServerPlayer player = helper.makeMockServerPlayerInLevel();
        try {
            player.setGameMode(GameType.CREATIVE);
            player.gameMode.destroyBlock(helper.absolutePos(heart));
            player.gameMode.destroyBlock(helper.absolutePos(frame));
            player.gameMode.destroyBlock(helper.absolutePos(anchor));
            helper.assertBlockPresent(ModContent.RIFT_HEART.get(), heart);
            helper.assertBlockPresent(ModContent.RIFT_FRAME.get(), frame);
            helper.assertBlockNotPresent(ModContent.RIFT_ANCHOR.get(), anchor);
        } finally {
            helper.getLevel().getServer().getPlayerList().remove(player);
        }
        helper.succeed();
    }

    /** Water counts against a rift site, and wave mobs aren't placed in it. */
    @GameTest(template = PLATFORM, timeoutTicks = 400)
    public static void riftsAvoidWater(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        for (int x = 0; x < 16; x++) {
            for (int z = 0; z < 16; z++) {
                if (x < 4 || x > 12 || z < 7 || z > 10) helper.setBlock(new BlockPos(x, 1, z), Blocks.WATER);
            }
        }
        BlockPos wet = helper.absolutePos(new BlockPos(1, 1, 1));
        BlockPos dry = helper.absolutePos(new BlockPos(8, 1, 8));
        helper.assertTrue(!IncursionManager.isDryLand(level, wet.getX(), wet.getZ(), wet.getY()), "water column counted as dry");
        helper.assertTrue(IncursionManager.isDryLand(level, dry.getX(), dry.getZ(), dry.getY()), "stone column counted as wet");
        helper.assertTrue(IncursionManager.siteScore(level, wet, wet.getY()) >= 1000, "site on water not penalised");
        // Portal in the dry middle; spawn radius 3 reaches the water ring, but mobs must land on stone.
        Incursion inc = IncursionManager.start(level, QUICK, helper.absolutePos(new BlockPos(6, 1, 8)), true);
        helper.startSequence()
                .thenWaitUntil(() -> helper.assertTrue(!inc.mobs.isEmpty(), "wave not spawned"))
                .thenExecute(() -> {
                    for (UUID u : inc.mobs) {
                        Entity e = level.getEntity(u);
                        helper.assertTrue(e != null && !e.isInWater(), "raid mob spawned in water");
                    }
                    IncursionManager.forceEnd(level.getServer(), inc, "cancel");
                })
                .thenSucceed();
    }

    /** A rift frame never goes where it would replace a block: fences, leaves overhead, or a blocked doorway. */
    @GameTest(template = PLATFORM)
    public static void riftsNeverReplaceBlocks(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        // The platform's floor sits at helper y=1 here, so the frame's feet go at y=2.
        final BlockPos SITE = new BlockPos(6, 2, 8);
        BlockPos origin = helper.absolutePos(SITE);
        helper.assertTrue(IncursionManager.isClearSite(level, origin), "open flat ground not clear: " + IncursionManager.siteProblem(level, origin));
        helper.setBlock(SITE.offset(0, 0, 0), Blocks.SHORT_GRASS);
        helper.assertTrue(IncursionManager.isClearSite(level, origin), "short grass should not block a rift: " + IncursionManager.siteProblem(level, origin));
        record Blocker(BlockPos rel, net.minecraft.world.level.block.Block block, String what) {}
        for (Blocker b : List.of(
                new Blocker(SITE.offset(3, 0, 0), Blocks.OAK_FENCE, "a fence in the frame"),
                new Blocker(SITE.offset(1, 4, 0), Blocks.COBBLESTONE, "a block in the frame's top"),
                new Blocker(SITE.offset(2, 6, 0), Blocks.OAK_LEAVES, "leaves overhead"),
                new Blocker(SITE.offset(1, 1, 1), Blocks.OAK_FENCE, "a fence in the doorway"),
                new Blocker(SITE.offset(2, 2, -1), Blocks.GLASS, "glass behind the doorway"))) {
            helper.setBlock(b.rel(), b.block());
            helper.assertTrue(!IncursionManager.isClearSite(level, origin), "rift would replace " + b.what());
            helper.setBlock(b.rel(), Blocks.AIR);
        }
        // Standing on leaves (a tree top) isn't ground.
        helper.setBlock(SITE.offset(1, -1, 0), Blocks.OAK_LEAVES);
        helper.assertTrue(!IncursionManager.isClearSite(level, origin), "rift would stand on leaves");
        helper.setBlock(SITE.offset(1, -1, 0), Blocks.SMOOTH_STONE);

        // Fence off the west half: the search must land in the open east half.
        for (int x = 0; x < 8; x++) {
            for (int z = 0; z < 16; z++) helper.setBlock(new BlockPos(x, 2, z), Blocks.OAK_FENCE);
        }
        BlockPos site = IncursionManager.findRiftSite(level, helper.absolutePos(new BlockPos(6, 2, 8)), 0, 5);
        helper.assertTrue(site != null, "no rift site found next to open ground");
        helper.assertTrue(IncursionManager.isClearSite(level, site), "found site " + site + " is not clear: " + IncursionManager.siteProblem(level, site));
        // Raid mobs need room to stand: not on top of or inside a fence.
        helper.assertTrue(!IncursionManager.hasRoomToStand(level, helper.absolutePos(new BlockPos(2, 2, 2))), "mob placed in a fence");
        helper.assertTrue(IncursionManager.hasRoomToStand(level, helper.absolutePos(new BlockPos(12, 2, 8))), "open ground has no room");
        helper.succeed();
    }

    @GameTest(template = PLATFORM)
    public static void sableFallbackIsSafeWithoutSable(GameTestHelper helper) {
        String impl = SableCompat.implementationName();
        helper.assertTrue(!impl.startsWith("unavailable"), "Sable Companion missing: " + impl);
        helper.assertTrue(!SableCompat.isSubLevelBlock(helper.getLevel(), helper.absolutePos(PORTAL)), "plain block flagged as sub-level");
        helper.succeed();
    }

    /** A player walks in, is in adventure mode, can't finish while guardians live, then closes the rift. */
    @GameTest(template = PLATFORM, timeoutTicks = 600)
    public static void dungeonRunEndToEnd(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Incursion inc = IncursionManager.start(level, QUICK, helper.absolutePos(PORTAL), true);
        inc.dungeonOverride = MINI_VAULT;
        AtomicReference<ServerPlayer> playerRef = new AtomicReference<>();
        helper.startSequence()
                .thenWaitUntil(() -> {
                    killAll(level, inc.mobs);
                    helper.assertTrue(inc.phase == Phase.DUNGEON_OPEN, "dungeon not open, phase " + inc.phase);
                })
                .thenExecute(() -> {
                    ServerPlayer player = helper.makeMockServerPlayerInLevel();
                    playerRef.set(player);
                    player.setGameMode(GameType.SURVIVAL);
                    player.teleportTo(level, inc.origin.getX() + 1.5, inc.origin.getY() + 1, inc.origin.getZ() + 0.5, 0, 0);
                    IncursionManager.onPlayerInPortal(level, inc.origin.offset(1, 1, 0), player);
                })
                .thenWaitUntil(() -> {
                    ServerPlayer player = playerRef.get();
                    helper.assertTrue(IncursionManager.isRift(player.level()) && IncursionManager.isInRun(player), "player not in the dungeon");
                    helper.assertTrue(player.gameMode.getGameModeForPlayer() == GameType.ADVENTURE, "not adventure mode");
                })
                .thenExecute(() -> {
                    ServerPlayer player = playerRef.get();
                    DungeonDefinition def = IncursionContent.dungeon(MINI_VAULT).orElseThrow();
                    ServerLevel rift = IncursionManager.riftLevel(level.getServer());
                    BlockPos heart = inc.heartPos(def.heart());
                    helper.assertTrue(!inc.guardians.isEmpty(), "no guardians");
                    IncursionManager.onHeartUsed(rift, heart, player);
                    helper.assertTrue(inc.phase == Phase.DUNGEON_OPEN, "heart worked while guardians live");
                    killAll(rift, inc.guardians);
                })
                .thenIdle(2)
                .thenExecute(() -> {
                    ServerPlayer player = playerRef.get();
                    DungeonDefinition def = IncursionContent.dungeon(MINI_VAULT).orElseThrow();
                    ServerLevel rift = IncursionManager.riftLevel(level.getServer());
                    IncursionManager.onHeartUsed(rift, inc.heartPos(def.heart()), player);
                    helper.assertTrue(inc.phase == Phase.CLOSED, "heart did not close the rift, phase " + inc.phase);
                    helper.assertTrue(player.level() == level && player.distanceToSqr(inc.origin.getX(), inc.origin.getY(), inc.origin.getZ()) < 100
                            && !IncursionManager.isInRun(player), "player not sent home");
                    helper.assertTrue(player.gameMode.getGameModeForPlayer() == GameType.SURVIVAL, "game mode not restored");
                    helper.assertTrue(player.getInventory().countItem(ModContent.RIFT_SHARD.get()) > 0, "no reward");
                    helper.assertBlockNotPresent(ModContent.RIFT_PORTAL.get(), PORTAL.offset(1, 1, 0));
                    level.getServer().getPlayerList().remove(player);
                })
                .thenSucceed();
    }

    /**
     * Dying in a dungeon must not forget the run: the respawned player (a new entity carrying only
     * PlayerPersisted data) is still in it, and finishing sends them home in survival. Someone already
     * stuck in adventure mode by the old bug walks in and still comes home in survival.
     */
    @GameTest(template = PLATFORM, timeoutTicks = 600)
    public static void dungeonDeathKeepsRunAndGameMode(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Incursion inc = IncursionManager.start(level, QUICK, helper.absolutePos(PORTAL), true);
        inc.dungeonOverride = MINI_VAULT;
        helper.startSequence()
                .thenWaitUntil(() -> {
                    killAll(level, inc.mobs);
                    helper.assertTrue(inc.phase == Phase.DUNGEON_OPEN, "dungeon not open, phase " + inc.phase);
                })
                .thenExecute(() -> {
                    ServerPlayer before = helper.makeMockServerPlayerInLevel();
                    before.setGameMode(GameType.ADVENTURE);
                    helper.assertTrue(IncursionManager.enterDungeon(before, inc), "could not enter");
                    // What a death and respawn does: a fresh player entity restored from the old one.
                    ServerPlayer after = helper.makeMockServerPlayerInLevel();
                    after.restoreFrom(before, false);
                    level.getServer().getPlayerList().remove(before);
                    helper.assertTrue(IncursionManager.isInRun(after), "run forgotten after respawn");
                    helper.assertTrue(IncursionManager.runOf(after).map(r -> r.id == inc.id).orElse(false), "wrong run after respawn");
                    helper.assertTrue(after.gameMode.getGameModeForPlayer() == GameType.ADVENTURE, "not adventure mode after respawn");
                    IncursionManager.completeDungeon(level.getServer(), inc, false);
                    helper.assertTrue(!IncursionManager.isInRun(after), "still in the run after completion");
                    helper.assertTrue(after.gameMode.getGameModeForPlayer() == GameType.SURVIVAL,
                            "stuck in " + after.gameMode.getGameModeForPlayer().getName());
                    level.getServer().getPlayerList().remove(after);
                })
                .thenSucceed();
    }

    // ------------------------------------------------------------------ schedule

    private static final IncursionSchedule.Rules RULES = new IncursionSchedule.Rules(3, 2, 25);

    /** Day number d at time-of-day t, as overworld day time. */
    private static long at(long day, int time) {
        return day * IncursionSchedule.DAY + time;
    }

    /** The chat hint follows the configured warning time, and 0 turns it off. */
    @GameTest(template = PLATFORM)
    public static void scheduleHintFollowsWarningSetting(GameTestHelper helper) {
        net.minecraft.util.RandomSource random = net.minecraft.util.RandomSource.create(7);
        for (int hint : new int[] {600, 0}) {
            IncursionSchedule.Rules rules = new IncursionSchedule.Rules(3, 2, 25, hint);
            IncursionSchedule s = new IncursionSchedule();
            s.enabled = true;
            s.forceTonight(at(5, 6000), random);
            s.advance(at(5, 12100), 3, false, false, rules, random);
            helper.assertTrue(s.pending && s.pendingDay == 5 && !s.hinted, "forced rift not set for tonight (hint " + hint + ")");
            helper.assertTrue(s.advance(at(5, s.pendingTime - 700), 3, false, false, rules, random) == IncursionSchedule.Step.COUNTING,
                    "hinted too early (hint " + hint + ")");
            IncursionSchedule.Step step = s.advance(at(5, s.pendingTime - 20), 3, false, false, rules, random);
            helper.assertTrue(step == (hint > 0 ? IncursionSchedule.Step.HINT : IncursionSchedule.Step.COUNTING),
                    "wrong step " + step + " near the rift (hint " + hint + ")");
        }
        helper.succeed();
    }

    /** Nights only, 3+ players, nothing while off or with a rift open; 2 quiet nights, then 25%, 50%, 75%, 100%. */
    @GameTest(template = PLATFORM)
    public static void scheduleRunsOnlyAtNightWithEnoughPlayers(GameTestHelper helper) {
        net.minecraft.util.RandomSource random = net.minecraft.util.RandomSource.create(42);
        IncursionSchedule s = new IncursionSchedule();
        helper.assertTrue(!s.enabled, "schedule should start off");
        long night1 = at(1, 14000);
        helper.assertTrue(s.advance(night1, 4, false, false, RULES, random) == IncursionSchedule.Step.WAITING && s.nights == 0, "ran while off");
        s.enabled = true;
        helper.assertTrue(s.advance(night1, 2, false, false, RULES, random) == IncursionSchedule.Step.WAITING && s.nights == 0, "counted with 2 players");
        helper.assertTrue(s.advance(night1, 3, true, false, RULES, random) == IncursionSchedule.Step.WAITING && s.nights == 0, "counted with a rift open");
        helper.assertTrue(s.advance(at(1, 6000), 4, false, false, RULES, random) == IncursionSchedule.Step.WAITING && s.nights == 0, "counted in daytime");
        helper.assertTrue(s.waitReason(at(1, 6000), 4, false, false, RULES) == IncursionSchedule.Wait.DAYTIME, "wrong wait reason");

        helper.assertTrue(IncursionSchedule.chanceFor(1, RULES) == 0 && IncursionSchedule.chanceFor(2, RULES) == 0
                && IncursionSchedule.chanceFor(3, RULES) == 25 && IncursionSchedule.chanceFor(4, RULES) == 50
                && IncursionSchedule.chanceFor(6, RULES) == 100 && IncursionSchedule.chanceFor(9, RULES) == 100, "chance curve wrong");
        // Cooldown nights: counted once each, never roll.
        helper.assertTrue(s.advance(night1, 3, false, false, RULES, random) == IncursionSchedule.Step.QUIET_NIGHT && s.nights == 1, "night 1 not counted");
        helper.assertTrue(s.advance(night1 + 20, 3, false, false, RULES, random) == IncursionSchedule.Step.WAITING && s.nights == 1, "night counted twice");
        helper.assertTrue(s.advance(at(2, 12500), 3, false, false, RULES, random) == IncursionSchedule.Step.QUIET_NIGHT && s.nights == 2, "night 2 not counted");
        helper.assertTrue(!s.pending, "rolled during the cooldown");
        // A night with too few players doesn't count at all.
        s.advance(at(3, 14000), 1, false, false, RULES, random);
        helper.assertTrue(s.nights == 2, "a night without the group counted");
        // From here every counted night rolls, and by the 4th roll (100%) one has come up.
        long day = 4;
        while (!s.pending && day < 20) {
            IncursionSchedule.Step step = s.advance(at(day, 12100), 3, false, false, RULES, random);
            helper.assertTrue(step == IncursionSchedule.Step.ROLLED || step == IncursionSchedule.Step.QUIET_NIGHT, "unexpected step " + step);
            helper.assertTrue(s.lastChance == IncursionSchedule.chanceFor(s.nights, RULES), "wrong chance rolled");
            day++;
        }
        helper.assertTrue(s.pending && s.nights >= 3 && s.nights <= 6, "no rift by 100%: nights " + s.nights);
        long rolledDay = day - 1;
        helper.assertTrue(s.pendingTime >= IncursionSchedule.FIRE_EARLIEST && s.pendingTime <= IncursionSchedule.FIRE_LATEST, "opening time " + s.pendingTime);
        s.hinted = false; // a rift rolled close to its time hints straight away; check the hint on its own here
        int hintAt = Math.max(s.pendingTime - IncursionSchedule.HINT_TICKS, IncursionSchedule.NIGHT_START + 200);
        helper.assertTrue(s.advance(at(rolledDay, hintAt), 3, false, false, RULES, random) == IncursionSchedule.Step.HINT, "no hint");
        helper.assertTrue(s.advance(at(rolledDay, s.pendingTime - 20), 3, false, false, RULES, random) == IncursionSchedule.Step.COUNTING, "hinted twice");
        helper.assertTrue(s.advance(at(rolledDay, s.pendingTime), 3, false, false, RULES, random) == IncursionSchedule.Step.DUE, "not due");
        helper.assertTrue(s.advance(at(rolledDay, s.pendingTime + 20), 3, false, false, RULES, random) == IncursionSchedule.Step.DUE, "due did not stick");
        // The group logs off: it carries over to the next counted night at a fresh time.
        long next = at(rolledDay + 1, 20000);
        s.advance(next, 3, false, false, RULES, random);
        helper.assertTrue(s.pending && s.pendingDay == rolledDay + 1 && s.pendingTime >= 20000 + IncursionSchedule.MIN_NOTICE, "pending rift not carried over");
        // A rift starting resets the cooldown from tonight.
        s.onRiftStarted(next);
        helper.assertTrue(!s.pending && s.nights == 0 && s.advance(next + 100, 3, false, false, RULES, random) == IncursionSchedule.Step.WAITING,
                "start did not reset the cooldown");

        // A lingering portal keeps it running while off; /incursion schedule tonight forces a roll.
        IncursionSchedule off = new IncursionSchedule();
        helper.assertTrue(off.waitReason(night1, 3, false, true, RULES) == IncursionSchedule.Wait.RUNNING, "lingering portal ignored while off");
        off.forceTonight(at(5, 6000), random);
        helper.assertTrue(off.pending && off.pendingDay == -1, "forced rift should wait for night");

        s.queue.add(QUICK);
        s.tier = 3;
        s.forceTonight(at(9, 13500), random);
        IncursionSchedule copy = IncursionSchedule.load(s.save());
        helper.assertTrue(copy.enabled && copy.tier == 3 && copy.queue.equals(List.of(QUICK)) && copy.pending
                && copy.pendingDay == s.pendingDay && copy.pendingTime == s.pendingTime && copy.nights == s.nights
                && copy.lastNight == s.lastNight, "save/load lost state");
        helper.assertTrue(!IncursionSchedule.load(new net.minecraft.nbt.CompoundTag()).enabled, "old worlds should load with the schedule off");
        helper.succeed();
    }

    /** Sealed story rifts raise the tier (random ones don't); tiers add mobs and health; tier 0 changes nothing. */
    @GameTest(template = PLATFORM)
    public static void tierRisesAndScales(GameTestHelper helper) {
        IncursionSchedule s = new IncursionSchedule();
        helper.assertTrue(s.tierEvery == 1, "the tier should rise with every story rift by default");
        for (int i = 0; i < 10; i++) helper.assertTrue(!s.onSealed(false), "a random rift raised the tier");
        helper.assertTrue(s.tier == 0 && s.sealedSinceTier == 0, "random rifts counted toward the tier");
        helper.assertTrue(s.onSealed(true) && s.tier == 1, "a story rift did not raise the tier");
        s.tierEvery = 2;
        helper.assertTrue(!s.onSealed(true) && s.onSealed(true) && s.tier == 2 && s.sealedSinceTier == 0, "tier did not rise after 2 story rifts");
        // A world saved under the old rule (every 3 rifts of any kind) keeps its tier but switches rule.
        net.minecraft.nbt.CompoundTag old = s.save();
        old.remove("tierRule");
        old.putInt("tierEvery", 3);
        old.putInt("sealedSinceTier", 2);
        IncursionSchedule migrated = IncursionSchedule.load(old);
        helper.assertTrue(migrated.tier == 2 && migrated.tierEvery == 1 && migrated.sealedSinceTier == 0, "old world not migrated");
        helper.assertTrue(IncursionScheduler.isStoryRift(new Incursion(0, Incursions.id("first_breach"), helper.getLevel().dimension(), helper.absolutePos(PORTAL)))
                && !IncursionScheduler.isStoryRift(new Incursion(0, Incursions.id("host_vanguard"), helper.getLevel().dimension(), helper.absolutePos(PORTAL))),
                "story/random rift check wrong");
        s.tierEvery = 0;
        for (int i = 0; i < 10; i++) s.onSealed(true);
        helper.assertTrue(s.tier == 2, "tier rose with auto off");
        s.setTier(99);
        helper.assertTrue(s.tier == Difficulty.MAX_TIER, "tier not capped");
        helper.assertTrue(Difficulty.count(4, 0) == 4 && Difficulty.health(0) == 1.0F, "tier 0 changed the raid");
        helper.assertTrue(Difficulty.count(4, 1) == 5 && Difficulty.count(4, 2) == 6 && Difficulty.count(8, 4) == 16, "tier counts wrong");
        helper.assertTrue(Difficulty.health(2) > 1.29F && Difficulty.health(2) < 1.31F, "tier health wrong");
        helper.succeed();
    }

    /** Only raids with a schedule weight, inside their tier range, are picked at random. */
    @GameTest(template = PLATFORM)
    public static void schedulePoolRespectsWeightAndTier(GameTestHelper helper) {
        ResourceLocation a = Incursions.id("pool/a");
        ResourceLocation b = Incursions.id("pool/b");
        ResourceLocation c = Incursions.id("pool/c");
        java.util.Map<ResourceLocation, RaidDefinition> raids = new java.util.HashMap<>();
        raids.put(a, poolRaid(1, 0, 100));
        raids.put(b, poolRaid(0, 0, 100));
        raids.put(c, poolRaid(5, 2, 4));
        net.minecraft.util.RandomSource random = net.minecraft.util.RandomSource.create(7);
        for (int i = 0; i < 40; i++) {
            helper.assertTrue(IncursionScheduler.pickFromPool(raids, 0, random).orElseThrow().equals(a), "tier 0 should only pick a");
        }
        java.util.Set<ResourceLocation> seen = new java.util.HashSet<>();
        for (int i = 0; i < 200; i++) seen.add(IncursionScheduler.pickFromPool(raids, 3, random).orElseThrow());
        helper.assertTrue(seen.equals(java.util.Set.of(a, c)), "tier 3 picked " + seen);
        raids.remove(a);
        helper.assertTrue(IncursionScheduler.pickFromPool(raids, 0, random).isEmpty(), "empty pool picked something");
        helper.assertTrue(IncursionContent.raid(Incursions.id("test/quick")).orElseThrow().scheduleWeight() == 0,
                "raids should stay out of the pool unless they opt in");
        helper.succeed();
    }

    private static RaidDefinition poolRaid(int weight, int minTier, int maxTier) {
        return new RaidDefinition("Pool", 0, 0, 0, 3, List.of(), java.util.Optional.empty(), java.util.Optional.empty(),
                java.util.Optional.empty(), weight, minTier, maxTier);
    }

    /** /incursion next opens the queued raid at the current tier, uses up the queue entry and resets the cooldown. */
    @GameTest(template = PLATFORM, timeoutTicks = 200)
    public static void nextOpensQueuedRaid(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        IncursionSchedule s = IncursionScheduler.schedule(level.getServer());
        // A closed portal left over from another test would be reopened first.
        for (Incursion old : IncursionManager.active(level.getServer())) {
            if (old.phase == Phase.LINGERING) IncursionManager.forceEnd(level.getServer(), old, "cancel");
        }
        s.queue.add(0, QUICK);
        s.nights = 5;
        int queued = s.queue.size();
        int fired = s.fired;
        IncursionScheduler.Fired result = IncursionScheduler.fireNext(level.getServer(), level, helper.absolutePos(PORTAL));
        Incursion inc = result.incursion();
        helper.assertTrue(inc != null, "nothing opened: " + result.error());
        helper.assertTrue(inc.raidId.equals(QUICK) && inc.tier == s.tier, "wrong raid or tier");
        helper.assertTrue(s.queue.size() == queued - 1 && s.fired == fired + 1, "queue entry not used");
        helper.assertTrue(s.nights == 0 && !s.pending, "cooldown not reset");
        helper.assertTrue(!s.enabled, "next turned the schedule on");
        helper.assertBlockPresent(ModContent.RIFT_ANCHOR.get(), PORTAL);
        IncursionManager.forceEnd(level.getServer(), inc, "cancel");
        helper.succeed();
    }

    /**
     * A wiped run: the player is sent home with their dropped gear, the portal goes dark and corrupts
     * ground (never builds), the next scheduled rift reopens it with stronger waves but the same dungeon
     * tier, and sealing it puts the ground back.
     */
    @GameTest(template = PLATFORM, timeoutTicks = 800, batch = "incursions_lingering")
    public static void failedRunLingersAndReturnsStronger(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        AtomicReference<Incursion> incRef = new AtomicReference<>();
        AtomicReference<ServerPlayer> playerRef = new AtomicReference<>();
        // Ground around the portal: dirt to corrupt, plus a chest (a "build") that must survive. Found
        // from the portal's real position, so it doesn't depend on how the template sits.
        List<BlockPos> pad = new ArrayList<>();
        AtomicReference<BlockPos> chestRef = new AtomicReference<>();
        helper.startSequence()
                .thenIdle(1)
                .thenExecute(() -> {
                    BlockPos origin = helper.absolutePos(PORTAL);
                    for (int dx = -4; dx <= 7; dx++) {
                        for (int dz = -5; dz <= 5; dz++) {
                            if (dz == 0 && dx >= 0 && dx <= 3) continue; // the frame's own footprint
                            BlockPos g = IncursionManager.groundAt(level, origin.getX() + dx, origin.getZ() + dz, origin.getY());
                            pad.add(g);
                            level.setBlockAndUpdate(g, Blocks.DIRT.defaultBlockState());
                        }
                    }
                    BlockPos chest = IncursionManager.groundAt(level, origin.getX() + 3, origin.getZ() + 1, origin.getY());
                    pad.remove(chest);
                    chestRef.set(chest);
                    level.setBlockAndUpdate(chest, Blocks.CHEST.defaultBlockState());
                    Incursion started = IncursionManager.start(level, QUICK, origin, true);
                    started.dungeonOverride = MINI_VAULT;
                    incRef.set(started);
                })
                .thenWaitUntil(() -> {
                    Incursion inc = incRef.get();
                    killAll(level, inc.mobs);
                    helper.assertTrue(inc.phase == Phase.DUNGEON_OPEN, "dungeon not open, phase " + inc.phase);
                })
                .thenExecute(() -> {
                    Incursion inc = incRef.get();
                    ServerPlayer player = helper.makeMockServerPlayerInLevel();
                    playerRef.set(player);
                    player.setGameMode(GameType.SURVIVAL);
                    helper.assertTrue(IncursionManager.enterDungeon(player, inc), "could not enter");
                    helper.assertTrue(!IncursionManager.runWiped(level.getServer(), inc), "wiped before anyone died");
                    // Gear left lying in the dungeon.
                    ServerLevel rift = IncursionManager.riftLevel(level.getServer());
                    net.minecraft.world.entity.item.ItemEntity sword = new net.minecraft.world.entity.item.ItemEntity(rift,
                            player.getX(), player.getY(), player.getZ(), new net.minecraft.world.item.ItemStack(net.minecraft.world.item.Items.DIAMOND_SWORD));
                    rift.addFreshEntity(sword);
                    // Simulate the whole group going down.
                    IncursionManager.onPlayerDeath(player);
                })
                .thenWaitUntil(() -> helper.assertTrue(incRef.get().phase == Phase.LINGERING, "run did not fail, phase " + incRef.get().phase))
                .thenExecute(() -> {
                    Incursion inc = incRef.get();
                    ServerPlayer player = playerRef.get();
                    helper.assertTrue(!IncursionManager.isInRun(player) && player.level() == level, "player not sent home");
                    helper.assertTrue(player.gameMode.getGameModeForPlayer() == GameType.SURVIVAL, "game mode not restored");
                    helper.assertTrue(inc.surge == 1 && inc.waveTier() == inc.tier + 1, "waves not boosted: tier " + inc.waveTier());
                    helper.assertTrue(inc.dungeonId == null && inc.dungeonOverride != null, "dungeon not kept for the retry");
                    helper.assertBlockPresent(ModContent.RIFT_ANCHOR.get(), PORTAL);
                    helper.assertBlockNotPresent(ModContent.RIFT_PORTAL.get(), PORTAL.offset(1, 1, 0));
                    BlockPos o = inc.origin;
                    helper.assertTrue(!level.getEntitiesOfClass(net.minecraft.world.entity.item.ItemEntity.class,
                            new net.minecraft.world.phys.AABB(o).inflate(6), e -> e.getItem().is(net.minecraft.world.item.Items.DIAMOND_SWORD)).isEmpty(),
                            "dropped gear not brought out");
                    helper.assertTrue(!inc.corrupted.isEmpty(), "no corruption: max " + net.adventurepack.incursions.IncursionsConfig.corruptionMaxBlocks()
                            + ", column in front: " + IncursionManager.corruptionBlocker(level, inc, inc.origin.getX() + 2, inc.origin.getZ() + 2));
                    for (int i = 0; i < 40; i++) IncursionManager.spreadCorruption(level, inc, 4);
                    helper.assertTrue(level.getBlockState(chestRef.get()).is(Blocks.CHEST), "corruption ate the chest");
                    helper.assertTrue(!IncursionScheduler.riftActive(level.getServer()) || IncursionManager.active(level.getServer()).size() > 1,
                            "a lingering portal should not hold up the schedule");
                    level.getServer().getPlayerList().remove(player);
                    // The next scheduled rift reopens this portal rather than opening a new one.
                    IncursionScheduler.Fired fired = IncursionScheduler.fireNext(level.getServer(), null, null);
                    // test/quick has no warning, so it goes straight to the raid.
                    helper.assertTrue(fired.incursion() == inc && inc.phase == Phase.RAID, "lingering portal not reopened: " + fired.error() + ", phase " + inc.phase);
                    helper.assertBlockPresent(ModContent.RIFT_PORTAL.get(), PORTAL.offset(1, 1, 0));
                    // Win the raid: the dungeon opens at the rift's own tier, not the boosted one.
                    IncursionManager.forceEnd(level.getServer(), inc, "win");
                    helper.assertTrue(inc.phase == Phase.DUNGEON_OPEN && MINI_VAULT.equals(inc.dungeonId), "dungeon not reopened");
                    int corrupted = inc.corrupted.size();
                    helper.assertTrue(corrupted > 0, "corruption vanished early");
                    IncursionManager.completeDungeon(level.getServer(), inc, false);
                    helper.assertTrue(inc.phase == Phase.CLOSED, "not sealed");
                    for (BlockPos p : pad) {
                        helper.assertTrue(level.getBlockState(p).is(Blocks.DIRT), "ground not restored at " + p + ": " + level.getBlockState(p));
                    }
                })
                .thenSucceed();
    }

    /** With raidBlockDamage off, raid blasts break nothing; the default is on. */
    @GameTest(template = PLATFORM, batch = "incursions_config")
    public static void raidBlockDamageCanBeTurnedOff(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        helper.assertTrue(net.adventurepack.incursions.IncursionsConfig.RAID_BLOCK_DAMAGE.getDefault(), "block damage should default to on");
        boolean before = net.adventurepack.incursions.IncursionsConfig.raidBlockDamage();
        if (!net.adventurepack.incursions.IncursionsConfig.set(net.adventurepack.incursions.IncursionsConfig.RAID_BLOCK_DAMAGE, false)) {
            helper.succeed(); // config not loaded on this test server; nothing to check
            return;
        }
        try {
            BlockPos center = new BlockPos(8, 1, 8);
            helper.setBlock(center, Blocks.DIRT);
            BlockPos c = helper.absolutePos(center);
            Zombie raider = helper.spawn(EntityType.ZOMBIE, center.above(3));
            raider.addTag(IncursionMobs.RAID_TAG);
            Explosion blast = new Explosion(level, raider, c.getX() + 0.5, c.getY() + 0.5, c.getZ() + 0.5, 3.0F, false, Explosion.BlockInteraction.DESTROY);
            blast.getToBlow().add(c);
            NeoForge.EVENT_BUS.post(new ExplosionEvent.Detonate(level, blast, new ArrayList<>()));
            helper.assertTrue(blast.getToBlow().isEmpty(), "raid blast still breaks blocks with damage off");
        } finally {
            net.adventurepack.incursions.IncursionsConfig.set(net.adventurepack.incursions.IncursionsConfig.RAID_BLOCK_DAMAGE, before);
        }
        helper.succeed();
    }
}
