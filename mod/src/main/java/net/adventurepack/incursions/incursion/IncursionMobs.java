package net.adventurepack.incursions.incursion;

import java.util.Map;
import javax.annotation.Nullable;
import net.adventurepack.incursions.IncursionsConfig;
import net.adventurepack.incursions.ModContent;
import net.adventurepack.incursions.content.SpawnEntry;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.AbstractIllager;
import net.minecraft.world.entity.monster.AbstractSkeleton;
import net.minecraft.world.entity.monster.Zombie;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.event.EventHooks;

/** Spawning and recognising mobs that belong to an incursion. */
public final class IncursionMobs {
    /** Entity tag on every raid mob. */
    public static final String RAID_TAG = "incursions.raid";
    /** Entity tag on every dungeon guardian. */
    public static final String GUARDIAN_TAG = "incursions.guardian";
    /** Persistent-data key holding the owning incursion's id. */
    public static final String INCURSION_KEY = "incursions:incursion";

    private IncursionMobs() {}

    /**
     * Mobs whose models draw a head item where the mask belongs (zombies, skeletons, illagers and
     * their kin). Others, such as bosses from other mods, keep their own look.
     */
    public static boolean wearsMask(Mob mob) {
        return mob instanceof Zombie || mob instanceof AbstractSkeleton || mob instanceof AbstractIllager;
    }

    public static boolean isIncursionMob(@Nullable Entity entity) {
        return entity != null && (entity.getTags().contains(RAID_TAG) || entity.getTags().contains(GUARDIAN_TAG));
    }

    /**
     * Spawns one mob of {@code entry} at {@code pos}. Returns the entity, or null if it could not be
     * created or added.
     */
    @Nullable
    public static Entity spawn(ServerLevel level, SpawnEntry entry, double x, double y, double z, String tag, int incursionId) {
        return spawn(level, entry, x, y, z, tag, incursionId, 1.0F);
    }

    /** As above, with mob health also multiplied by {@code healthScale} (difficulty tier). */
    @Nullable
    public static Entity spawn(ServerLevel level, SpawnEntry entry, double x, double y, double z, String tag, int incursionId,
                               float healthScale) {
        Entity entity = entry.entity().create(level);
        if (entity == null) {
            net.adventurepack.incursions.Incursions.LOGGER.warn("Incursions: could not create {}", entry.entity());
            return null;
        }
        entity.moveTo(x, y, z, level.getRandom().nextFloat() * 360F, 0F);
        if (entity instanceof Mob mob) {
            EventHooks.finalizeMobSpawn(mob, level, level.getCurrentDifficultyAt(BlockPos.containing(x, y, z)), MobSpawnType.EVENT, null);
            mob.setPersistenceRequired();
            for (Map.Entry<EquipmentSlot, Item> e : entry.equipment().entrySet()) {
                mob.setItemSlot(e.getKey(), new ItemStack(e.getValue()));
                mob.setDropChance(e.getKey(), 0.0F);
            }
            if (!entry.equipment().containsKey(EquipmentSlot.HEAD) && wearsMask(mob)) {
                // Named mobs are the Host's officers and wear the bellwether's mask.
                mob.setItemSlot(EquipmentSlot.HEAD, new ItemStack(entry.name().isPresent()
                        ? ModContent.BELLWETHER_MASK.get() : ModContent.HOST_MASK.get()));
                mob.setDropChance(EquipmentSlot.HEAD, 0.0F);
            }
            float healthMultiplier = entry.healthMultiplier() * healthScale;
            if (healthMultiplier != 1.0F) {
                AttributeInstance health = mob.getAttribute(Attributes.MAX_HEALTH);
                if (health != null) {
                    health.setBaseValue(health.getBaseValue() * healthMultiplier);
                    mob.setHealth(mob.getMaxHealth());
                }
            }
            if (tag.equals(RAID_TAG) && IncursionsConfig.glowingRaidMobs()) {
                // Outlined through walls, so raiders that land somewhere odd are easy to find.
                mob.addEffect(new MobEffectInstance(MobEffects.GLOWING, MobEffectInstance.INFINITE_DURATION, 0, false, false));
            }
            if (tag.equals(RAID_TAG)) {
                // Raid mobs go straight for the nearest player, and keep hunting (see HostAggro).
                Player target = HostAggro.initialQuarry(mob);
                if (target != null) mob.setTarget(target);
            }
        }
        entry.name().ifPresent(name -> {
            entity.setCustomName(Component.literal(name));
            entity.setCustomNameVisible(true);
        });
        entity.addTag(tag);
        entity.getPersistentData().putInt(INCURSION_KEY, incursionId);
        if (entity instanceof Mob mob && mob.isSpawnCancelled()) {
            net.adventurepack.incursions.Incursions.LOGGER.warn("Incursions: another mod cancelled spawning {} at {} {} {}", entry.entity(), x, y, z);
            return null;
        }
        if (!level.tryAddFreshEntityWithPassengers(entity)) {
            net.adventurepack.incursions.Incursions.LOGGER.warn("Incursions: could not add {} at {} {} {}", entry.entity(), x, y, z);
            return null;
        }
        return entity;
    }
}
