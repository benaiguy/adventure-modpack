package net.adventurepack.incursions.test;

import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicReference;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.ModContent;
import net.adventurepack.incursions.content.DungeonDefinition;
import net.adventurepack.incursions.content.IncursionContent;
import net.adventurepack.incursions.incursion.Incursion;
import net.adventurepack.incursions.incursion.IncursionManager;
import net.adventurepack.incursions.incursion.Phase;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/**
 * GameTests for dungeon mechanics (encounters, gates, rift locks, the heart's shield), using the test
 * dungeon in testcontent/dungeons/mechanics (see its build.py for the layout).
 */
@GameTestHolder(Incursions.MOD_ID)
@PrefixGameTestTemplate(false)
public final class DungeonMechanicsGameTests {
    private static final String PLATFORM = "platform";
    private static final ResourceLocation QUICK = Incursions.id("test/quick");
    private static final ResourceLocation MECHANICS = Incursions.id("test/mechanics");
    private static final BlockPos PORTAL = new BlockPos(6, 1, 8);

    private DungeonMechanicsGameTests() {}

    private static void killAll(ServerLevel level, Set<UUID> uuids) {
        for (UUID u : List.copyOf(uuids)) {
            Entity e = level.getEntity(u);
            if (e != null) e.kill();
        }
    }

    private static ServerLevel rift(GameTestHelper helper) {
        return IncursionManager.riftLevel(helper.getLevel().getServer());
    }

    private static BlockPos at(Incursion inc, int x, int y, int z) {
        return inc.dungeonOrigin.offset(x, y, z);
    }

    private static void moveTo(ServerPlayer p, ServerLevel level, BlockPos pos) {
        p.teleportTo(level, pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, 0, 0);
    }

    /**
     * The whole route: walking into the fight seals it and spawns its mob; the heart stays shielded;
     * clearing the fight opens the seal and the gate behind it; a lever opens its gate; a key opens the
     * whole two-block lock; keys are taken away when the player leaves.
     */
    @GameTest(template = PLATFORM, timeoutTicks = 900)
    public static void encounterGateLockAndHeart(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Incursion inc = IncursionManager.start(level, QUICK, helper.absolutePos(PORTAL), true);
        inc.dungeonOverride = MECHANICS;
        AtomicReference<ServerPlayer> playerRef = new AtomicReference<>();
        helper.startSequence()
                .thenWaitUntil(() -> {
                    killAll(level, inc.mobs);
                    helper.assertTrue(inc.phase == Phase.DUNGEON_OPEN, "dungeon not open, phase " + inc.phase);
                })
                .thenExecute(() -> {
                    ServerPlayer p = helper.makeMockServerPlayerInLevel();
                    p.setGameMode(GameType.SURVIVAL);
                    playerRef.set(p);
                    helper.assertTrue(IncursionManager.enterDungeon(p, inc), "could not enter the dungeon");
                    ServerLevel rift = rift(helper);
                    helper.assertTrue(rift.getBlockState(at(inc, 11, 1, 3)).is(Blocks.IRON_BARS), "gate not closed at the start");
                    helper.assertTrue(rift.getBlockState(at(inc, 5, 1, 3)).isAir(), "seal closed before the fight");
                    moveTo(p, rift, at(inc, 7, 1, 2));
                })
                .thenWaitUntil(() -> {
                    ServerLevel rift = rift(helper);
                    helper.assertTrue(inc.encounterMobs.containsKey("fight") && inc.encounterMobs.get("fight").size() == 1,
                            "fight did not start: " + inc.encounterMobs);
                    helper.assertTrue(rift.getBlockState(at(inc, 5, 1, 3)).is(Blocks.IRON_BARS)
                            && rift.getBlockState(at(inc, 5, 2, 3)).is(Blocks.IRON_BARS), "seal not closed during the fight");
                })
                .thenExecute(() -> {
                    ServerLevel rift = rift(helper);
                    DungeonDefinition def = IncursionContent.dungeon(MECHANICS).orElseThrow();
                    IncursionManager.onHeartUsed(rift, inc.heartPos(def.heart()), playerRef.get());
                    helper.assertTrue(inc.phase == Phase.DUNGEON_OPEN, "heart worked before the required fight was cleared");
                    killAll(rift, inc.encounterMobs.get("fight"));
                })
                .thenWaitUntil(() -> {
                    ServerLevel rift = rift(helper);
                    helper.assertTrue(inc.clearedEncounters.contains("fight"), "fight not cleared");
                    helper.assertTrue(rift.getBlockState(at(inc, 5, 1, 3)).isAir(), "seal still closed after the fight");
                    helper.assertTrue(rift.getBlockState(at(inc, 11, 1, 3)).isAir() && rift.getBlockState(at(inc, 11, 2, 3)).isAir(),
                            "gate after the fight did not open");
                })
                .thenExecute(() -> {
                    ServerLevel rift = rift(helper);
                    helper.assertTrue(rift.getBlockState(at(inc, 4, 1, 6)).is(Blocks.STONE), "lever gate open too early");
                    BlockPos lever = at(inc, 2, 1, 6);
                    rift.setBlock(lever, rift.getBlockState(lever).setValue(LeverBlock.POWERED, true), 3);
                })
                .thenWaitUntil(() -> helper.assertTrue(rift(helper).getBlockState(at(inc, 4, 1, 6)).isAir()
                        && rift(helper).getBlockState(at(inc, 4, 2, 6)).isAir(), "lever gate did not open"))
                .thenExecute(() -> {
                    ServerLevel rift = rift(helper);
                    ServerPlayer p = playerRef.get();
                    BlockPos lock = at(inc, 8, 1, 6);
                    p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Blocks.DIRT));
                    rift.getBlockState(lock).useItemOn(p.getMainHandItem(), rift, p, InteractionHand.MAIN_HAND,
                            new BlockHitResult(Vec3.atCenterOf(lock), Direction.WEST, lock, false));
                    helper.assertTrue(rift.getBlockState(lock).is(ModContent.RIFT_LOCK.get()), "lock opened without a key");
                    p.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(ModContent.RIFT_KEY.get(), 2));
                    rift.getBlockState(lock).useItemOn(p.getMainHandItem(), rift, p, InteractionHand.MAIN_HAND,
                            new BlockHitResult(Vec3.atCenterOf(lock), Direction.WEST, lock, false));
                    helper.assertTrue(rift.getBlockState(lock).isAir() && rift.getBlockState(lock.above()).isAir(),
                            "the key did not open the whole lock");
                    helper.assertTrue(p.getMainHandItem().getCount() == 1, "key not used up");
                    DungeonDefinition def = IncursionContent.dungeon(MECHANICS).orElseThrow();
                    IncursionManager.onHeartUsed(rift, inc.heartPos(def.heart()), p);
                    helper.assertTrue(inc.phase == Phase.CLOSED, "heart did not close the rift, phase " + inc.phase);
                    helper.assertTrue(p.getInventory().countItem(ModContent.RIFT_KEY.get()) == 0, "key left the dungeon");
                    helper.assertTrue(p.gameMode.getGameModeForPlayer() == GameType.SURVIVAL, "game mode not restored");
                    level.getServer().getPlayerList().remove(p);
                })
                .thenSucceed();
    }

    /** Leaving a fight unfinished resets it: mobs gone, seal open, and it starts again on the next visit. */
    @GameTest(template = PLATFORM, timeoutTicks = 900)
    public static void abandonedEncounterResets(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        Incursion inc = IncursionManager.start(level, QUICK, helper.absolutePos(PORTAL), true);
        inc.dungeonOverride = MECHANICS;
        AtomicReference<ServerPlayer> playerRef = new AtomicReference<>();
        AtomicReference<UUID> firstMob = new AtomicReference<>();
        helper.startSequence()
                .thenWaitUntil(() -> {
                    killAll(level, inc.mobs);
                    helper.assertTrue(inc.phase == Phase.DUNGEON_OPEN, "dungeon not open, phase " + inc.phase);
                })
                .thenExecute(() -> {
                    ServerPlayer p = helper.makeMockServerPlayerInLevel();
                    p.setGameMode(GameType.SURVIVAL);
                    playerRef.set(p);
                    helper.assertTrue(IncursionManager.enterDungeon(p, inc), "could not enter the dungeon");
                    // Mock players hold no chunk tickets: keep the plot loaded so its mobs stay findable.
                    net.minecraft.world.level.ChunkPos cp = new net.minecraft.world.level.ChunkPos(inc.dungeonOrigin);
                    rift(helper).setChunkForced(cp.x, cp.z, true);
                    moveTo(p, rift(helper), at(inc, 7, 1, 2));
                })
                .thenWaitUntil(() -> helper.assertTrue(inc.encounterMobs.containsKey("fight")
                        && !inc.encounterMobs.get("fight").isEmpty(), "fight did not start"))
                .thenExecute(() -> {
                    // Just outside the box (against the wall, by the seal): still in the fight.
                    moveTo(playerRef.get(), rift(helper), at(inc, 4, 1, 2));
                })
                .thenIdle(140)   // longer than an empty fight waits before it resets
                .thenExecute(() -> {
                    helper.assertTrue(inc.encounterMobs.containsKey("fight"), "the fight reset with a player right beside its box");
                    firstMob.set(inc.encounterMobs.get("fight").iterator().next());
                    // Step back out through the seal's spot (tests may move through blocks) to the entry.
                    moveTo(playerRef.get(), rift(helper), at(inc, 1, 1, 2));
                })
                .thenWaitUntil(() -> {
                    ServerLevel rift = rift(helper);
                    helper.assertTrue(!inc.encounterMobs.containsKey("fight"), "fight did not reset");
                    helper.assertTrue(!inc.clearedEncounters.contains("fight"), "abandoned fight counted as cleared");
                    helper.assertTrue(rift.getBlockState(at(inc, 5, 1, 3)).isAir(), "seal not reopened on reset");
                    Entity mob = rift.getEntity(firstMob.get());
                    helper.assertTrue(mob == null || !mob.isAlive(), "fight mob not removed on reset");
                })
                .thenExecute(() -> moveTo(playerRef.get(), rift(helper), at(inc, 7, 1, 2)))
                .thenWaitUntil(() -> helper.assertTrue(inc.encounterMobs.containsKey("fight")
                        && !inc.encounterMobs.get("fight").isEmpty(), "fight did not start again"))
                .thenExecute(() -> {
                    net.minecraft.world.level.ChunkPos cp = new net.minecraft.world.level.ChunkPos(inc.dungeonOrigin);
                    IncursionManager.completeDungeon(level.getServer(), inc, false);
                    rift(helper).setChunkForced(cp.x, cp.z, false);
                    helper.assertTrue(inc.encounterMobs.isEmpty() && inc.clearedEncounters.isEmpty(), "state not reset at the end");
                    level.getServer().getPlayerList().remove(playerRef.get());
                })
                .thenSucceed();
    }

    /** Pots shatter (the block goes, loot rolls) and their loot table is in the pack. */
    @GameTest(template = PLATFORM)
    public static void potsShatter(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        helper.assertTrue(level.getServer().reloadableRegistries().getLootTable(net.adventurepack.incursions.incursion.DungeonPots.LOOT)
                != net.minecraft.world.level.storage.loot.LootTable.EMPTY, "pot loot table missing");
        BlockPos pot = helper.absolutePos(new BlockPos(3, 2, 3));
        level.setBlock(pot, net.minecraft.world.level.block.Blocks.DECORATED_POT.defaultBlockState(), 3);
        helper.assertTrue(net.adventurepack.incursions.incursion.DungeonPots.smash(level, pot, null), "smash found no pot");
        helper.assertTrue(level.getBlockState(pot).isAir(), "pot still there after smashing");
        helper.assertFalse(net.adventurepack.incursions.incursion.DungeonPots.smash(level, pot, null), "smashed air");
        helper.succeed();
    }
}
