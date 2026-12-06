package net.adventurepack.incursions.block;

import java.util.ArrayDeque;
import java.util.HashSet;
import java.util.Set;
import net.adventurepack.incursions.ModContent;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.BlockHitResult;

/**
 * A locked door in a dungeon. Using a Rift Key on any block of it uses up the key and removes the
 * whole connected lock (up to {@link #MAX_BLOCKS} blocks). Works in adventure mode, since it's a block
 * interaction rather than item use.
 */
public class RiftLockBlock extends Block {
    public static final int MAX_BLOCKS = 64;

    public RiftLockBlock(Properties properties) {
        super(properties);
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player,
                                              InteractionHand hand, BlockHitResult hit) {
        if (!stack.is(ModContent.RIFT_KEY.get())) return ItemInteractionResult.PASS_TO_DEFAULT_BLOCK_INTERACTION;
        if (level instanceof ServerLevel sl) {
            unlock(sl, pos);
            if (!player.getAbilities().instabuild) stack.shrink(1);
        }
        return ItemInteractionResult.sidedSuccess(level.isClientSide);
    }

    @Override
    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos, Player player, BlockHitResult hit) {
        if (!level.isClientSide) {
            player.displayClientMessage(Component.literal("Locked. It needs a Rift Key.").withStyle(ChatFormatting.GRAY), true);
            level.playSound(null, pos, SoundEvents.IRON_TRAPDOOR_CLOSE, SoundSource.BLOCKS, 0.8F, 0.6F);
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    /** Removes the lock containing {@code start}. Returns how many blocks went. */
    public static int unlock(ServerLevel level, BlockPos start) {
        Set<BlockPos> seen = new HashSet<>();
        ArrayDeque<BlockPos> queue = new ArrayDeque<>();
        queue.add(start.immutable());
        seen.add(start.immutable());
        while (!queue.isEmpty() && seen.size() <= MAX_BLOCKS) {
            BlockPos p = queue.poll();
            for (Direction d : Direction.values()) {
                BlockPos n = p.relative(d);
                if (!seen.contains(n) && level.getBlockState(n).is(ModContent.RIFT_LOCK.get())) {
                    seen.add(n);
                    queue.add(n);
                }
            }
        }
        int removed = 0;
        for (BlockPos p : seen) {
            if (!level.getBlockState(p).is(ModContent.RIFT_LOCK.get())) continue;
            level.setBlock(p, Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
            level.sendParticles(ParticleTypes.ENCHANT, p.getX() + 0.5, p.getY() + 0.5, p.getZ() + 0.5, 6, 0.3, 0.3, 0.3, 0.5);
            removed++;
        }
        level.playSound(null, start, SoundEvents.VAULT_OPEN_SHUTTER, SoundSource.BLOCKS, 1.2F, 1.0F);
        level.playSound(null, start, SoundEvents.IRON_DOOR_OPEN, SoundSource.BLOCKS, 1.0F, 0.6F);
        return removed;
    }
}
