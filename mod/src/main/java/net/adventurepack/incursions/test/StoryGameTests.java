package net.adventurepack.incursions.test;

import java.util.List;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicReference;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.content.DungeonDefinition;
import net.adventurepack.incursions.content.IncursionContent;
import net.adventurepack.incursions.incursion.Incursion;
import net.adventurepack.incursions.incursion.IncursionManager;
import net.adventurepack.incursions.incursion.Phase;
import net.adventurepack.incursions.incursion.StoryHooks;
import net.minecraft.core.BlockPos;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.GameType;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

/** GameTests for the story hooks that FTB Quests listens to. */
@GameTestHolder(Incursions.MOD_ID)
@PrefixGameTestTemplate(false)
public final class StoryGameTests {
    private static final String PLATFORM = "platform";
    private static final ResourceLocation QUICK = Incursions.id("test/quick");
    private static final ResourceLocation MINI_VAULT = Incursions.id("test/mini_vault");
    private static final ResourceLocation QUICK_WON = Incursions.id("story/raids/test/quick");
    private static final ResourceLocation MINI_VAULT_SEALED = Incursions.id("story/dungeons/test/mini_vault");
    private static final BlockPos PORTAL = new BlockPos(6, 1, 8);

    private StoryGameTests() {}

    private static void killAll(ServerLevel level, java.util.Set<UUID> uuids) {
        for (UUID u : List.copyOf(uuids)) {
            Entity e = level.getEntity(u);
            if (e != null) e.kill();
        }
    }

    /** A story trigger opens its rift the first time only, however many players claim the reward. */
    @GameTest(template = PLATFORM)
    public static void storyTriggerRunsOnce(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        String flag = "gametest_once_" + level.getGameTime();
        StoryHooks.Flags flags = StoryHooks.Flags.get(level.getServer());
        try {
            Incursion first = StoryHooks.triggerOnce(level, flag, QUICK, helper.absolutePos(PORTAL), true);
            helper.assertTrue(first != null, "first trigger opened nothing");
            helper.assertTrue(flags.has(flag), "flag not set");
            Incursion second = StoryHooks.triggerOnce(level, flag, QUICK, helper.absolutePos(PORTAL), true);
            helper.assertTrue(second == null, "second trigger opened another rift");
            IncursionManager.forceEnd(level.getServer(), first, "cancel");
        } finally {
            flags.set(flag, false);
        }
        helper.succeed();
    }

    /** Sighting, winning, entering and sealing a rift each complete the advancements quests watch. */
    @GameTest(template = PLATFORM, timeoutTicks = 600)
    public static void storyAdvancementsAwarded(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        ServerPlayer player = helper.makeMockServerPlayerInLevel();
        player.setGameMode(GameType.SURVIVAL);
        BlockPos portal = helper.absolutePos(PORTAL);
        player.teleportTo(level, portal.getX() + 1.5, portal.getY(), portal.getZ() - 2.5, 0, 0);
        Incursion inc = IncursionManager.start(level, QUICK, portal, true);
        inc.dungeonOverride = MINI_VAULT;
        AtomicReference<ServerPlayer> ref = new AtomicReference<>(player);
        helper.startSequence()
                .thenExecute(() -> helper.assertTrue(StoryHooks.hasAdvancement(player, StoryHooks.RIFT_SIGHTED), "rift_sighted not awarded"))
                .thenWaitUntil(() -> {
                    killAll(level, inc.mobs);
                    helper.assertTrue(inc.phase == Phase.DUNGEON_OPEN, "dungeon not open, phase " + inc.phase);
                })
                .thenExecute(() -> {
                    helper.assertTrue(StoryHooks.hasAdvancement(player, StoryHooks.RAID_WON), "raid_won not awarded");
                    helper.assertTrue(StoryHooks.hasAdvancement(player, QUICK_WON), "story/raids/test/quick not awarded");
                    helper.assertTrue(IncursionManager.enterDungeon(player, inc), "could not enter the dungeon");
                    helper.assertTrue(StoryHooks.hasAdvancement(player, StoryHooks.ENTERED_RIFT), "entered_rift not awarded");
                    ServerLevel rift = IncursionManager.riftLevel(level.getServer());
                    killAll(rift, inc.guardians);
                })
                .thenIdle(2)
                .thenExecute(() -> {
                    DungeonDefinition def = IncursionContent.dungeon(MINI_VAULT).orElseThrow();
                    ServerLevel rift = IncursionManager.riftLevel(level.getServer());
                    IncursionManager.onHeartUsed(rift, inc.heartPos(def.heart()), ref.get());
                    helper.assertTrue(inc.phase == Phase.CLOSED, "heart did not close the rift, phase " + inc.phase);
                    helper.assertTrue(StoryHooks.hasAdvancement(player, StoryHooks.RIFT_SEALED), "rift_sealed not awarded");
                    helper.assertTrue(StoryHooks.hasAdvancement(player, MINI_VAULT_SEALED), "story/dungeons/test/mini_vault not awarded");
                    level.getServer().getPlayerList().remove(player);
                })
                .thenSucceed();
    }
}
