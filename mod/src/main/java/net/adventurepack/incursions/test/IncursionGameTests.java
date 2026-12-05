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
import net.adventurepack.incursions.incursion.Incursion;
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
}
