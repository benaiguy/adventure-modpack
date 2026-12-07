package net.adventurepack.incursions.incursion;

import net.adventurepack.incursions.Incursions;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.ProjectileImpactEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import org.jetbrains.annotations.Nullable;

/**
 * Zelda-style pots: inside the rift, decorated pots shatter when a player swings at them (any item,
 * any game mode) or shoots them, and roll a small loot table. Pots there never take items, so a sword
 * can't vanish into one.
 */
public final class DungeonPots {
    public static final ResourceKey<LootTable> LOOT = ResourceKey.create(Registries.LOOT_TABLE, Incursions.id("pots/dungeon"));

    private DungeonPots() {}

    public static void register(IEventBus bus) {
        bus.addListener(DungeonPots::onRightClickBlock);
        bus.addListener(DungeonPots::onProjectileImpact);
    }

    public static boolean appliesIn(Level level) {
        return level.dimension() == IncursionManager.RIFT;
    }

    static boolean isPot(Level level, BlockPos pos) {
        return level.getBlockState(pos).is(Blocks.DECORATED_POT);
    }

    /** No putting items into pots in the rift: right-clicking one does nothing (on both sides). */
    static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        if (appliesIn(event.getLevel()) && isPot(event.getLevel(), event.getPos())) {
            event.setCanceled(true);
            event.setCancellationResult(InteractionResult.FAIL);
        }
    }

    static void onProjectileImpact(ProjectileImpactEvent event) {
        if (!(event.getProjectile().level() instanceof ServerLevel level) || !appliesIn(level)) return;
        if (event.getRayTraceResult() instanceof BlockHitResult hit && isPot(level, hit.getBlockPos())) {
            Entity owner = event.getProjectile().getOwner();
            smash(level, hit.getBlockPos(), owner instanceof Player p ? p : null);
        }
    }

    /** A client said its player swung at this pot. Checks the rift, the block and reach first. */
    public static void onSwing(ServerPlayer player, BlockPos pos) {
        if (!(player.level() instanceof ServerLevel level) || !appliesIn(level) || player.isSpectator()) return;
        if (!level.isLoaded(pos) || !isPot(level, pos) || !player.canInteractWithBlock(pos, 1.0)) return;
        smash(level, pos, player);
    }

    /** Shatters the pot and drops a roll of {@link #LOOT}. Returns false if there was no pot. */
    public static boolean smash(ServerLevel level, BlockPos pos, @Nullable Player player) {
        if (!isPot(level, pos)) return false;
        level.removeBlock(pos, false);
        level.levelEvent(2001, pos, Block.getId(Blocks.DECORATED_POT.defaultBlockState()));
        level.playSound(null, pos, SoundEvents.DECORATED_POT_SHATTER, SoundSource.BLOCKS, 1.0f, 0.9f + level.random.nextFloat() * 0.2f);
        LootTable table = level.getServer().reloadableRegistries().getLootTable(LOOT);
        LootParams.Builder params = new LootParams.Builder(level).withParameter(LootContextParams.ORIGIN, Vec3.atCenterOf(pos));
        if (player != null) params.withParameter(LootContextParams.THIS_ENTITY, player).withLuck(player.getLuck());
        for (ItemStack stack : table.getRandomItems(params.create(LootContextParamSets.CHEST))) {
            Block.popResource(level, pos, stack);
        }
        return true;
    }
}
