package net.adventurepack.incursions.compat;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.BiPredicate;
import net.adventurepack.incursions.IncursionsConfig;
import net.adventurepack.incursions.ModContent;
import net.adventurepack.incursions.incursion.IncursionMobs;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Explosion;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.living.LivingDestroyBlockEvent;
import net.neoforged.neoforge.event.level.ExplosionEvent;

/**
 * Raid rule (Ben's call): raid mobs may damage builds, including loose Create blocks, but never blocks
 * that are part of a Sable sub-level. With {@code raidBlockDamage = false} in the server config they
 * break nothing at all. Applies to explosions and block-breaking caused by raid or dungeon mobs;
 * everything else behaves like vanilla.
 */
public final class GriefGuard {
    private static final List<BiPredicate<Level, BlockPos>> PROTECTORS = new CopyOnWriteArrayList<>();

    static {
        PROTECTORS.add(SableCompat::isSubLevelBlock);
        PROTECTORS.add((level, pos) -> {
            var state = level.getBlockState(pos);
            return state.is(ModContent.RIFT_FRAME.get()) || state.is(ModContent.RIFT_PORTAL.get())
                    || state.is(ModContent.RIFT_HEART.get());
        });
    }

    private GriefGuard() {}

    public static void registerEvents(IEventBus bus) {
        bus.addListener(GriefGuard::onExplosion);
        bus.addListener(GriefGuard::onMobDestroyBlock);
        bus.addListener(GriefGuard::onPlayerBreak);
        bus.addListener(GriefGuard::onMobGriefing);
    }

    /** True for the rift's own blocks that nobody may break by hand, creative mode included. */
    public static boolean isRiftCore(net.minecraft.world.level.block.state.BlockState state) {
        return state.is(ModContent.RIFT_HEART.get()) || state.is(ModContent.RIFT_FRAME.get()) || state.is(ModContent.RIFT_PORTAL.get());
    }

    /** The heart, frame and portal can't be broken by players; use /incursion end to remove a rift. */
    private static void onPlayerBreak(net.neoforged.neoforge.event.level.BlockEvent.BreakEvent event) {
        if (isRiftCore(event.getState())) {
            event.setCanceled(true);
            if (event.getPlayer() instanceof net.minecraft.server.level.ServerPlayer sp) {
                sp.displayClientMessage(net.minecraft.network.chat.Component.literal(
                        "Rift blocks can't be broken. Use /incursion end to remove a rift.")
                        .withStyle(net.minecraft.ChatFormatting.GRAY), true);
            }
        }
    }

    /** Extra rule, mainly for tests. Returns a handle that removes it again. */
    public static Runnable addProtector(BiPredicate<Level, BlockPos> protector) {
        PROTECTORS.add(protector);
        return () -> PROTECTORS.remove(protector);
    }

    public static boolean isProtected(Level level, BlockPos pos) {
        for (BiPredicate<Level, BlockPos> p : PROTECTORS) {
            if (p.test(level, pos)) {
                return true;
            }
        }
        return false;
    }

    public static boolean isCausedByIncursion(Explosion explosion) {
        return IncursionMobs.isIncursionMob(explosion.getDirectSourceEntity())
                || IncursionMobs.isIncursionMob(explosion.getIndirectSourceEntity());
    }

    /** Dungeons in the rift are never damaged by mobs or explosions (modded bosses included). */
    private static boolean inRift(Level level) {
        return level.dimension() == net.adventurepack.incursions.incursion.IncursionManager.RIFT;
    }

    private static void onExplosion(ExplosionEvent.Detonate event) {
        if (inRift(event.getLevel())) {
            event.getAffectedBlocks().clear();
        } else if (isCausedByIncursion(event.getExplosion())) {
            Level level = event.getLevel();
            if (!IncursionsConfig.raidBlockDamage()) event.getAffectedBlocks().clear();
            else event.getAffectedBlocks().removeIf(pos -> isProtected(level, pos));
        }
    }

    /** With block damage off, raid mobs also can't break doors, trample crops or pick up blocks. */
    private static void onMobGriefing(net.neoforged.neoforge.event.entity.EntityMobGriefingEvent event) {
        if (event.getEntity() != null && inRift(event.getEntity().level())
                || !IncursionsConfig.raidBlockDamage() && IncursionMobs.isIncursionMob(event.getEntity())) {
            event.setCanGrief(false);
        }
    }

    private static void onMobDestroyBlock(LivingDestroyBlockEvent event) {
        Entity entity = event.getEntity();
        if (inRift(entity.level())
                || IncursionMobs.isIncursionMob(entity) && (!IncursionsConfig.raidBlockDamage() || isProtected(entity.level(), event.getPos()))) {
            event.setCanceled(true);
        }
    }
}
