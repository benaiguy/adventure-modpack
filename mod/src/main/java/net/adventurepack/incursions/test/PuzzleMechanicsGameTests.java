package net.adventurepack.incursions.test;

import java.util.List;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicReference;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.incursion.BossScripts;
import net.adventurepack.incursions.incursion.DungeonScript;
import net.adventurepack.incursions.incursion.Incursion;
import net.adventurepack.incursions.incursion.IncursionManager;
import net.adventurepack.incursions.incursion.Phase;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.gametest.framework.GameTestSequence;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeverBlock;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/**
 * GameTests for puzzle and boss mechanics (sequences, item checks, breakables, spawners, secrets, "hits"
 * bosses, shielded bosses), using testcontent/dungeons/puzzles (see its build.py for the layout).
 */
@GameTestHolder(Incursions.MOD_ID)
@PrefixGameTestTemplate(false)
public final class PuzzleMechanicsGameTests {
    private static final String PLATFORM = "platform";
    private static final ResourceLocation QUICK = Incursions.id("test/quick");
    private static final ResourceLocation PUZZLES = Incursions.id("test/puzzles");
    private static final BlockPos PORTAL = new BlockPos(6, 1, 8);

    private PuzzleMechanicsGameTests() {}

    private static ServerLevel rift(GameTestHelper helper) {
        return IncursionManager.riftLevel(helper.getLevel().getServer());
    }

    private static BlockPos at(Incursion inc, int x, int y, int z) {
        return inc.dungeonOrigin.offset(x, y, z);
    }

    private static void moveTo(ServerPlayer p, ServerLevel level, BlockPos pos) {
        p.teleportTo(level, pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, 0, 0);
    }

    private static void setLever(ServerLevel level, BlockPos pos, boolean on) {
        level.setBlock(pos, level.getBlockState(pos).setValue(LeverBlock.POWERED, on), 3);
    }

    private static void killAll(ServerLevel level, Set<UUID> uuids) {
        for (UUID u : List.copyOf(uuids)) {
            Entity e = level.getEntity(u);
            if (e != null) e.kill();
        }
    }

    /** Opens the puzzle dungeon and puts a creative mock player at the entry; the plot's chunks stay loaded. */
    private static GameTestSequence open(GameTestHelper helper, Incursion inc, AtomicReference<ServerPlayer> player) {
        ServerLevel level = helper.getLevel();
        return helper.startSequence()
                .thenWaitUntil(() -> {
                    killAll(level, inc.mobs);
                    helper.assertTrue(inc.phase == Phase.DUNGEON_OPEN, "dungeon not open, phase " + inc.phase);
                })
                .thenExecute(() -> {
                    ServerPlayer p = helper.makeMockServerPlayerInLevel();
                    player.set(p);
                    helper.assertTrue(IncursionManager.enterDungeon(p, inc), "could not enter the dungeon");
                    p.setGameMode(GameType.CREATIVE); // can't die to the test's zombies
                    ChunkPos cp = new ChunkPos(inc.dungeonOrigin);
                    for (int dx = 0; dx <= 1; dx++) rift(helper).setChunkForced(cp.x + dx, cp.z, true);
                });
    }

    private static void close(GameTestHelper helper, Incursion inc, ServerPlayer p) {
        ChunkPos cp = new ChunkPos(inc.dungeonOrigin);
        IncursionManager.completeDungeon(helper.getLevel().getServer(), inc, false);
        for (int dx = 0; dx <= 1; dx++) rift(helper).setChunkForced(cp.x + dx, cp.z, false);
        helper.getLevel().getServer().getPlayerList().remove(p);
    }

    private static Incursion start(GameTestHelper helper) {
        Incursion inc = IncursionManager.start(helper.getLevel(), QUICK, helper.absolutePos(PORTAL), true);
        inc.dungeonOverride = PUZZLES;
        return inc;
    }

    /** Levers out of order buzz and reset; in order they set the flag and the door opens. */
    @GameTest(template = PLATFORM, timeoutTicks = 900)
    public static void leverSequence(GameTestHelper helper) {
        Incursion inc = start(helper);
        AtomicReference<ServerPlayer> player = new AtomicReference<>();
        open(helper, inc, player)
                .thenExecute(() -> setLever(rift(helper), at(inc, 3, 1, 3), true)) // first lever first: wrong
                .thenWaitUntil(() -> helper.assertFalse(rift(helper).getBlockState(at(inc, 3, 1, 3)).getValue(LeverBlock.POWERED),
                        "wrong lever was not put back"))
                .thenExecute(() -> setLever(rift(helper), at(inc, 5, 1, 3), true))
                .thenIdle(10)
                .thenExecute(() -> setLever(rift(helper), at(inc, 7, 1, 3), true))
                .thenIdle(10)
                .thenExecute(() -> {
                    helper.assertFalse(DungeonScript.flags(inc).contains("levers"), "solved before the last step");
                    setLever(rift(helper), at(inc, 3, 1, 3), true);
                })
                .thenWaitUntil(() -> {
                    helper.assertTrue(DungeonScript.flags(inc).contains("levers"), "sequence not solved");
                    helper.assertTrue(rift(helper).getBlockState(at(inc, 9, 1, 3)).isAir(), "lever door did not open");
                })
                .thenExecute(() -> close(helper, inc, player.get()))
                .thenSucceed();
    }

    /** Dropped items count; a cracked wall breaks after its hits; the secret behind it is found; spawners shatter. */
    @GameTest(template = PLATFORM, timeoutTicks = 900)
    public static void titheCrackSecretAndSpawner(GameTestHelper helper) {
        Incursion inc = start(helper);
        AtomicReference<ServerPlayer> player = new AtomicReference<>();
        open(helper, inc, player)
                .thenExecute(() -> {
                    ServerLevel rift = rift(helper);
                    BlockPos scale = at(inc, 3, 1, 7);
                    ItemEntity two = new ItemEntity(rift, scale.getX() + 0.5, scale.getY() + 0.1, scale.getZ() + 0.5, new ItemStack(Items.GOLD_INGOT, 2));
                    two.setNoPickUpDelay();
                    rift.addFreshEntity(two);
                })
                .thenIdle(15)
                .thenExecute(() -> {
                    helper.assertTrue(rift(helper).getBlockState(at(inc, 3, 3, 9)).isAir(), "tithe paid with too few items");
                    ServerLevel rift = rift(helper);
                    BlockPos scale = at(inc, 3, 1, 7);
                    rift.addFreshEntity(new ItemEntity(rift, scale.getX() + 0.5, scale.getY() + 0.1, scale.getZ() + 0.5, new ItemStack(Items.GOLD_INGOT)));
                })
                .thenWaitUntil(() -> helper.assertTrue(rift(helper).getBlockState(at(inc, 3, 3, 9)).is(Blocks.GLOWSTONE), "tithe gate did not fire"))
                .thenExecute(() -> {
                    BlockPos lo = at(inc, 2, 1, 6);
                    int gold = rift(helper).getEntitiesOfClass(ItemEntity.class, new net.minecraft.world.phys.AABB(lo.getX(), lo.getY(), lo.getZ(),
                            lo.getX() + 3, lo.getY() + 1, lo.getZ() + 3), e -> e.getItem().is(Items.GOLD_INGOT))
                            .stream().mapToInt(e -> e.getItem().getCount()).sum();
                    helper.assertTrue(gold == 2, "the take action should leave 2 of the 3 ingots, found " + gold);
                })
                .thenExecute(() -> {
                    ServerLevel rift = rift(helper);
                    ServerPlayer p = player.get();
                    DungeonScript.onStrike(rift, at(inc, 12, 2, 6), p, 1);
                    helper.assertTrue(rift.getBlockState(at(inc, 12, 1, 6)).is(Blocks.CRACKED_STONE_BRICKS), "wall broke after one hit");
                    DungeonScript.onStrike(rift, at(inc, 12, 1, 6), p, 1);
                    helper.assertTrue(rift.getBlockState(at(inc, 12, 1, 6)).isAir() && rift.getBlockState(at(inc, 12, 2, 6)).isAir(),
                            "cracked wall did not break as one");
                    helper.assertTrue(DungeonScript.flags(inc).contains("broken:crack"), "broken flag not set");
                    BlockPos spawner = at(inc, 10, 1, 10);
                    helper.assertTrue(rift.getBlockState(spawner).is(Blocks.SPAWNER), "spawner missing");
                    for (int i = 0; i < DungeonScript.SPAWNER_HITS - 1; i++) DungeonScript.onStrike(rift, spawner, p, 1);
                    helper.assertTrue(rift.getBlockState(spawner).is(Blocks.SPAWNER), "spawner broke too early");
                    DungeonScript.onStrike(rift, spawner, p, 1);
                    helper.assertTrue(rift.getBlockState(spawner).isAir(), "spawner did not break");
                    moveTo(p, rift, at(inc, 13, 1, 6));
                })
                .thenWaitUntil(() -> helper.assertTrue(inc.foundSecrets.contains("nook"), "secret not found"))
                .thenExecute(() -> close(helper, inc, player.get()))
                .thenSucceed();
    }

    /** A "hits" boss ignores weapons; a dropped block on it is one hit, walking it into the pit the last. */
    @GameTest(template = PLATFORM, timeoutTicks = 900)
    public static void crusherBossTakesArenaHits(GameTestHelper helper) {
        Incursion inc = start(helper);
        AtomicReference<ServerPlayer> player = new AtomicReference<>();
        AtomicReference<LivingEntity> boss = new AtomicReference<>();
        open(helper, inc, player)
                .thenExecute(() -> moveTo(player.get(), rift(helper), at(inc, 16, 1, 3)))
                .thenWaitUntil(() -> helper.assertTrue(inc.encounterBoss.containsKey("crusher"), "crusher boss not spawned"))
                .thenExecute(() -> {
                    ServerLevel rift = rift(helper);
                    LivingEntity b = (LivingEntity) rift.getEntity(inc.encounterBoss.get("crusher"));
                    helper.assertTrue(b != null, "boss entity missing");
                    boss.set(b);
                    if (b instanceof Mob m) m.setNoAi(true);
                    b.teleportTo(at(inc, 18, 1, 2).getX() + 0.5, at(inc, 18, 1, 2).getY(), at(inc, 18, 1, 2).getZ() + 0.5);
                    float before = b.getHealth();
                    b.hurt(rift.damageSources().playerAttack(player.get()), 5F);
                    helper.assertTrue(b.getHealth() == before, "a weapon hurt a hits-only boss");
                    setLever(rift, at(inc, 16, 1, 4), true);
                })
                .thenWaitUntil(() -> helper.assertTrue(BossScripts.hitsTaken(inc, "crusher") == 1,
                        "falling block did not hit the boss (hits " + BossScripts.hitsTaken(inc, "crusher")
                                + ", boss " + (boss.get() == null ? "none" : boss.get().blockPosition().subtract(inc.dungeonOrigin) + " alive=" + boss.get().isAlive())
                                + ", drop cell " + rift(helper).getBlockState(at(inc, 18, 3, 2))
                                + ", lever " + rift(helper).getBlockState(at(inc, 16, 1, 4))
                                + ", phase " + inc.phase + ")"))
                .thenExecute(() -> {
                    LivingEntity b = boss.get();
                    helper.assertTrue(b.isAlive() && b.getHealth() <= b.getMaxHealth() / 2 + 0.01F, "hit did not take half its health");
                    BlockPos pit = at(inc, 20, 1, 1);
                    b.teleportTo(pit.getX() + 0.5, pit.getY(), pit.getZ() + 0.5);
                })
                .thenWaitUntil(() -> helper.assertTrue(inc.clearedEncounters.contains("crusher"), "second hit did not finish the boss"))
                .thenExecute(() -> close(helper, inc, player.get()))
                .thenSucceed();
    }

    /** A dropped block that hits nothing shatters where it lands, so a boulder that hangs again leaves no twin behind. */
    @GameTest(template = PLATFORM, timeoutTicks = 600)
    public static void missedDropLeavesNoBlock(GameTestHelper helper) {
        Incursion inc = start(helper);
        AtomicReference<ServerPlayer> player = new AtomicReference<>();
        open(helper, inc, player)
                .thenExecute(() -> {
                    helper.assertTrue(rift(helper).getBlockState(at(inc, 7, 3, 9)).is(Blocks.MOSSY_COBBLESTONE), "boulder not hung");
                    setLever(rift(helper), at(inc, 6, 1, 10), true);
                })
                .thenWaitUntil(() -> helper.assertTrue(rift(helper).getBlockState(at(inc, 7, 3, 9)).isAir(), "block did not drop"))
                .thenIdle(40)
                .thenExecute(() -> {
                    ServerLevel rift = rift(helper);
                    helper.assertTrue(rift.getBlockState(at(inc, 7, 1, 9)).isAir(),
                            "the dropped block stayed where it landed: " + rift.getBlockState(at(inc, 7, 1, 9)));
                    helper.assertTrue(rift.getBlockState(at(inc, 7, 0, 9)).is(Blocks.STONE), "the floor under it was removed");
                })
                .thenExecute(() -> close(helper, inc, player.get()))
                .thenSucceed();
    }

    /** Water an action places or takes away carries the waterlogging of the blocks beside it with it. */
    @GameTest(template = PLATFORM, timeoutTicks = 600)
    public static void waterloggedBlocksFollowPlacedWater(GameTestHelper helper) {
        Incursion inc = start(helper);
        AtomicReference<ServerPlayer> player = new AtomicReference<>();
        var logged = net.minecraft.world.level.block.state.properties.BlockStateProperties.WATERLOGGED;
        open(helper, inc, player)
                .thenExecute(() -> setLever(rift(helper), at(inc, 19, 1, 5), true))
                .thenWaitUntil(() -> helper.assertTrue(rift(helper).getBlockState(at(inc, 22, 1, 5)).getValue(logged),
                        "the ladder beside the new water did not get wet"))
                .thenExecute(() -> setLever(rift(helper), at(inc, 19, 1, 5), false))
                .thenWaitUntil(() -> helper.assertTrue(!rift(helper).getBlockState(at(inc, 22, 1, 5)).getValue(logged),
                        "the ladder stayed waterlogged after the water was taken away"))
                .thenExecute(() -> close(helper, inc, player.get()))
                .thenSucceed();
    }

    /** The cycle action steps each block on through its list (an unknown block takes the first state). */
    @GameTest(template = PLATFORM, timeoutTicks = 600)
    public static void cycleStepsBlocksThroughTheirStates(GameTestHelper helper) {
        Incursion inc = start(helper);
        AtomicReference<ServerPlayer> player = new AtomicReference<>();
        BlockPos lever = new BlockPos(1, 1, 10);
        java.util.function.BiConsumer<net.minecraft.world.level.block.Block, net.minecraft.world.level.block.Block> expect = (a, b) -> {
            helper.assertTrue(rift(helper).getBlockState(at(inc, 3, 1, 10)).is(a), "forward cell is not " + a);
            helper.assertTrue(rift(helper).getBlockState(at(inc, 4, 1, 10)).is(b), "backward cell is not " + b);
        };
        open(helper, inc, player)
                .thenExecute(() -> setLever(rift(helper), at(inc, lever.getX(), lever.getY(), lever.getZ()), true))
                .thenWaitUntil(() -> expect.accept(Blocks.ANDESITE, Blocks.DIORITE))
                .thenExecute(() -> setLever(rift(helper), at(inc, lever.getX(), lever.getY(), lever.getZ()), false))
                .thenIdle(10)
                .thenExecute(() -> setLever(rift(helper), at(inc, lever.getX(), lever.getY(), lever.getZ()), true))
                .thenWaitUntil(() -> expect.accept(Blocks.DIORITE, Blocks.ANDESITE))
                .thenExecute(() -> setLever(rift(helper), at(inc, lever.getX(), lever.getY(), lever.getZ()), false))
                .thenIdle(10)
                .thenExecute(() -> setLever(rift(helper), at(inc, lever.getX(), lever.getY(), lever.getZ()), true))
                .thenWaitUntil(() -> expect.accept(Blocks.STONE, Blocks.STONE))
                .thenExecute(() -> close(helper, inc, player.get()))
                .thenSucceed();
    }

    /** A shielded boss takes no damage until the bell rings, then only for its window. */
    @GameTest(template = PLATFORM, timeoutTicks = 900)
    public static void shieldedBossOpensOnBell(GameTestHelper helper) {
        Incursion inc = start(helper);
        AtomicReference<ServerPlayer> player = new AtomicReference<>();
        AtomicReference<LivingEntity> boss = new AtomicReference<>();
        open(helper, inc, player)
                .thenExecute(() -> moveTo(player.get(), rift(helper), at(inc, 16, 1, 8)))
                .thenWaitUntil(() -> helper.assertTrue(inc.encounterBoss.containsKey("warded"), "warded boss not spawned"))
                .thenExecute(() -> {
                    ServerLevel rift = rift(helper);
                    LivingEntity b = (LivingEntity) rift.getEntity(inc.encounterBoss.get("warded"));
                    boss.set(b);
                    if (b instanceof Mob m) m.setNoAi(true);
                    float before = b.getHealth();
                    b.hurt(rift.damageSources().playerAttack(player.get()), 4F);
                    helper.assertTrue(b.getHealth() == before, "shielded boss took damage");
                    DungeonScript.onUse(rift, at(inc, 17, 1, 10));
                })
                .thenWaitUntil(() -> helper.assertTrue(BossScripts.exposed(inc, "warded"), "bell did not open the shield"))
                .thenExecute(() -> {
                    LivingEntity b = boss.get();
                    float before = b.getHealth();
                    b.invulnerableTime = 0;
                    b.hurt(rift(helper).damageSources().playerAttack(player.get()), 4F);
                    helper.assertTrue(b.getHealth() < before, "exposed boss took no damage");
                })
                .thenWaitUntil(() -> helper.assertFalse(BossScripts.exposed(inc, "warded"), "shield did not come back"))
                .thenExecute(() -> close(helper, inc, player.get()))
                .thenSucceed();
    }
}
