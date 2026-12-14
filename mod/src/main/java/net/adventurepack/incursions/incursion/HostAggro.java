package net.adventurepack.incursions.incursion;

import javax.annotation.Nullable;
import net.adventurepack.incursions.IncursionsConfig;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.TraceableEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.living.LivingChangeTargetEvent;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;

/**
 * How Host mobs pick fights (Ben's playtest feedback, 2026-12-14).
 * <ul>
 *   <li>Raid mobs hunt players: each second a raid mob without a player to chase locks on to the nearest
 *   survival player within {@code raids.huntRange} blocks, sight or no sight, and its follow range is
 *   raised to match so it doesn't lose them again. Losing sight of a hunted player doesn't make it give up.</li>
 *   <li>No infighting: Host mobs (raid mobs and dungeon guardians, and things they summon, like vexes)
 *   can't hurt each other and never turn on each other, so a stray arrow doesn't start a brawl.</li>
 * </ul>
 */
public final class HostAggro {
    /** Raid mobs re-check their quarry once a second. */
    static final int HUNT_INTERVAL = 20;

    private HostAggro() {}

    public static void register(IEventBus bus) {
        bus.addListener(HostAggro::onIncomingDamage);
        bus.addListener(HostAggro::onChangeTarget);
        bus.addListener(HostAggro::onEntityTick);
    }

    /** A Host mob, or something a Host mob summoned or fired (vexes, arrows, potions). */
    public static boolean isHost(@Nullable Entity entity) {
        for (int depth = 0; entity != null && depth < 4; depth++) {
            if (IncursionMobs.isIncursionMob(entity)) return true;
            entity = entity instanceof TraceableEntity owned ? owned.getOwner() : null;
        }
        return false;
    }

    static void onIncomingDamage(LivingIncomingDamageEvent event) {
        LivingEntity victim = event.getEntity();
        if (victim.level().isClientSide() || !IncursionMobs.isIncursionMob(victim)) return;
        Entity attacker = event.getSource().getEntity();
        Entity direct = event.getSource().getDirectEntity();
        if ((attacker != victim && isHost(attacker)) || (direct != victim && attacker == null && isHost(direct))) {
            event.setCanceled(true);
        }
    }

    static void onChangeTarget(LivingChangeTargetEvent event) {
        LivingEntity self = event.getEntity();
        if (self.level().isClientSide() || !isHost(self)) return;
        LivingEntity next = event.getNewAboutToBeSetTarget();
        if (next != null && next != self && isHost(next)) {
            event.setCanceled(true);
            return;
        }
        // A raid mob chasing a player doesn't give up just because it lost sight of them (or because it's
        // a spider and the sun is out); it only lets go when the player is no longer fair game.
        if (next == null && self instanceof Mob mob && mob.getTags().contains(IncursionMobs.RAID_TAG)
                && mob.getTarget() instanceof Player hunted && isQuarry(mob, hunted, huntRange())) {
            event.setCanceled(true);
        }
    }

    static void onEntityTick(EntityTickEvent.Post event) {
        Entity entity = event.getEntity();
        if ((entity.tickCount + entity.getId()) % HUNT_INTERVAL != 0 || entity.level().isClientSide()
                || !(entity instanceof Mob mob) || !mob.isAlive() || !mob.getTags().contains(IncursionMobs.RAID_TAG)) {
            return;
        }
        hunt(mob);
    }

    static double huntRange() {
        return IncursionsConfig.huntRange();
    }

    /** A player the Host will chase: alive, in survival or adventure, same dimension, within range. */
    static boolean isQuarry(Mob mob, Player player, double range) {
        // The server-side game mode, not isCreative(): GameTest mock players always claim creative.
        boolean playing = player instanceof ServerPlayer sp ? sp.gameMode.isSurvival() : !player.isCreative() && !player.isSpectator();
        return playing && player.isAlive() && player.level() == mob.level()
                && player.distanceToSqr(mob) <= range * range;
    }

    @Nullable
    static Player nearestQuarry(Mob mob, double range) {
        Player best = null;
        double bestD = Double.MAX_VALUE;
        for (Player p : mob.level().players()) {
            if (!isQuarry(mob, p, range)) continue;
            double d = p.distanceToSqr(mob);
            if (d < bestD) {
                best = p;
                bestD = d;
            }
        }
        return best;
    }

    /**
     * Points a raid mob at the nearest player if it has nothing worth chasing. Keeps a player it is already
     * after, and keeps fighting a golem or pet that's attacking it. Returns the mob's target afterwards.
     */
    @Nullable
    public static LivingEntity hunt(Mob mob) {
        double range = huntRange();
        extendFollowRange(mob, range);
        LivingEntity current = mob.getTarget();
        if (current instanceof Player p ? isQuarry(mob, p, range)
                : current != null && current.isAlive() && !isHost(current) && current.level() == mob.level()) {
            return current;
        }
        Player quarry = nearestQuarry(mob, range);
        if (quarry != null) {
            mob.setTarget(quarry);
            // Brain-driven mobs (piglins, hoglins and the like) read their target from memory instead.
            if (mob.getTarget() == quarry) mob.getBrain().setMemory(MemoryModuleType.ATTACK_TARGET, quarry);
        }
        return mob.getTarget();
    }

    /** Vanilla mobs forget anyone past their follow range (16 to 35 blocks) and can't path that far either. */
    static void extendFollowRange(Mob mob, double range) {
        AttributeInstance follow = mob.getAttribute(Attributes.FOLLOW_RANGE);
        if (follow == null) return;
        // Modifiers (a zombie's random spawn bonus can be negative) apply on top of the base, so nudge the
        // base until the final value reaches the range.
        for (int i = 0; i < 4 && follow.getValue() < range; i++) {
            follow.setBaseValue(follow.getBaseValue() + Math.max(1.0, range - follow.getValue()));
        }
    }

    /** Used at spawn, before the mob is in the world. */
    @Nullable
    static Player initialQuarry(Mob mob) {
        extendFollowRange(mob, huntRange());
        return nearestQuarry(mob, huntRange());
    }
}
