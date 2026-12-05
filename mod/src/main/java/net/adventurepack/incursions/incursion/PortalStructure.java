package net.adventurepack.incursions.incursion;

import net.adventurepack.incursions.ModContent;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

/**
 * The rift in the world: a 4 wide, 5 tall frame along the x axis. Bottom corners are the two
 * breakable anchors; the 2x3 inside lights up as portal blocks when the raid starts.
 */
public final class PortalStructure {
    public static final int WIDTH = 4;
    public static final int HEIGHT = 5;

    private PortalStructure() {}

    public static boolean isFrame(int x, int y) {
        return x == 0 || x == WIDTH - 1 || y == 0 || y == HEIGHT - 1;
    }

    public static boolean isAnchor(int x, int y) {
        return y == 0 && (x == 0 || x == WIDTH - 1);
    }

    public static void buildFrame(ServerLevel level, BlockPos origin) {
        for (int x = 0; x < WIDTH; x++) {
            for (int y = 0; y < HEIGHT; y++) {
                BlockState state;
                if (isAnchor(x, y)) state = ModContent.RIFT_ANCHOR.get().defaultBlockState();
                else if (isFrame(x, y)) state = ModContent.RIFT_FRAME.get().defaultBlockState();
                else state = Blocks.AIR.defaultBlockState();
                level.setBlock(origin.offset(x, y, 0), state, Block.UPDATE_ALL);
            }
        }
    }

    public static void light(ServerLevel level, BlockPos origin) {
        for (int x = 1; x < WIDTH - 1; x++) {
            for (int y = 1; y < HEIGHT - 1; y++) {
                level.setBlock(origin.offset(x, y, 0), ModContent.RIFT_PORTAL.get().defaultBlockState(), Block.UPDATE_ALL);
            }
        }
    }

    /** Puts the portal out: the inside goes back to air, the frame and anchors stay. */
    public static void unlight(ServerLevel level, BlockPos origin) {
        for (int x = 1; x < WIDTH - 1; x++) {
            for (int y = 1; y < HEIGHT - 1; y++) {
                BlockPos pos = origin.offset(x, y, 0);
                if (level.getBlockState(pos).is(ModContent.RIFT_PORTAL.get())) {
                    level.setBlock(pos, Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
                }
            }
        }
    }

    /** Removes every rift block of the structure; leaves anything else alone. */
    public static void remove(ServerLevel level, BlockPos origin) {
        for (int x = 0; x < WIDTH; x++) {
            for (int y = 0; y < HEIGHT; y++) {
                BlockPos pos = origin.offset(x, y, 0);
                BlockState state = level.getBlockState(pos);
                if (state.is(ModContent.RIFT_FRAME.get()) || state.is(ModContent.RIFT_ANCHOR.get())
                        || state.is(ModContent.RIFT_PORTAL.get())) {
                    level.setBlock(pos, Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
                }
            }
        }
    }

    public static boolean anchorsBroken(ServerLevel level, Incursion inc) {
        return !level.getBlockState(inc.anchorA()).is(ModContent.RIFT_ANCHOR.get())
                && !level.getBlockState(inc.anchorB()).is(ModContent.RIFT_ANCHOR.get());
    }
}
