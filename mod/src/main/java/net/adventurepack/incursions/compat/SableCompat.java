package net.adventurepack.incursions.compat;

import dev.ryanhcode.sable.companion.SableCompanion;
import net.adventurepack.incursions.Incursions;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.neoforged.fml.ModList;

/**
 * Sable (the physics library under Create: Aeronautics) stores the blocks of every moving build, its
 * "sub-levels", in a far-away plot grid inside the same level. Sable Companion, bundled in our jar,
 * answers "is this block in the plot grid?"; Sable replaces its default answer with the real one.
 */
public final class SableCompat {
    private static boolean warned;

    private SableCompat() {}

    public static boolean isSableLoaded() {
        return ModList.get() != null && ModList.get().isLoaded("sable");
    }

    /** True if the block belongs to a Sable sub-level (an Aeronautics ship or other physics build). */
    public static boolean isSubLevelBlock(Level level, BlockPos pos) {
        try {
            return SableCompanion.INSTANCE.isInPlotGrid(level, pos.getX() >> 4, pos.getZ() >> 4);
        } catch (Throwable t) {
            if (!warned) {
                warned = true;
                Incursions.LOGGER.error("Incursions: Sable Companion unavailable, sub-level blocks are NOT protected from raids", t);
            }
            return false;
        }
    }

    /** Class name of the active companion implementation, or an error description. */
    public static String implementationName() {
        try {
            return SableCompanion.INSTANCE.getClass().getName();
        } catch (Throwable t) {
            return "unavailable: " + t;
        }
    }

    /** True when Sable is installed and has replaced Companion's built-in fallback with its own implementation. */
    public static boolean isSableImplementationActive() {
        String name = implementationName();
        return !name.startsWith("unavailable") && !name.startsWith("dev.ryanhcode.sable.companion.");
    }
}
