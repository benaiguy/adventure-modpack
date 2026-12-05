package net.adventurepack.incursions.compat;

import java.util.List;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.function.BiPredicate;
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
 * that are part of a Sable sub-level. Applies to explosions and block-breaking caused by raid or
 * dungeon mobs; everything else behaves like vanilla.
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

    private static void onExplosion(ExplosionEvent.Detonate event) {
        if (isCausedByIncursion(event.getExplosion())) {
            Level level = event.getLevel();
            event.getAffectedBlocks().removeIf(pos -> isProtected(level, pos));
        }
    }

    private static void onMobDestroyBlock(LivingDestroyBlockEvent event) {
        Entity entity = event.getEntity();
        if (IncursionMobs.isIncursionMob(entity) && isProtected(entity.level(), event.getPos())) {
            event.setCanceled(true);
        }
    }
}
