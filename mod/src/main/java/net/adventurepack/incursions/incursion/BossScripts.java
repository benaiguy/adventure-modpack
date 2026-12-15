package net.adventurepack.incursions.incursion;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import javax.annotation.Nullable;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.content.DungeonDefinition;
import net.adventurepack.incursions.content.DungeonDefinition.Ability;
import net.adventurepack.incursions.content.DungeonDefinition.BossPhase;
import net.adventurepack.incursions.content.DungeonDefinition.BossScript;
import net.adventurepack.incursions.content.DungeonDefinition.Encounter;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetActionBarTextPacket;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.item.FallingBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.living.LivingIncomingDamageEvent;

/**
 * Boss scripts: shields that drop when a puzzle condition holds, "three hits" bosses that only the arena
 * can hurt (a boulder dropped on them, a drained pool, a trap), health phases that change the arena, and
 * extra abilities for vanilla bodies (blink, summon, shockwave, perch, regen, aggro, leap). See
 * {@link BossScript} for the data.
 */
public final class BossScripts {
    /** Set while the script itself hurts a boss, so its own immunity lets the hit through. */
    private static boolean applyingHit;

    private BossScripts() {}

    public static void register(IEventBus bus) {
        bus.addListener(BossScripts::onIncomingDamage);
    }

    // ------------------------------------------------------------------ per-check logic

    static void tick(MinecraftServer server, ServerLevel rift, Incursion inc, DungeonDefinition def, Encounter e, BossScript script,
                     List<ServerPlayer> alive) {
        UUID id = inc.encounterBoss.get(e.id());
        if (id == null || !(rift.getEntity(id) instanceof LivingEntity boss) || !boss.isAlive()) return;
        DungeonState live = inc.live;
        long now = rift.getGameTime();

        // Shield: open while the condition holds, or for a window each time it turns true.
        boolean exposed;
        if (script.shield().isEmpty()) {
            exposed = true;
        } else {
            boolean cond = DungeonScript.holds(rift, inc, script.shield().get());
            boolean rising = cond && !live.shieldWas.contains(e.id());
            if (cond) live.shieldWas.add(e.id());
            else live.shieldWas.remove(e.id());
            if (script.vulnerableTicks() > 0) {
                long until = live.exposedUntil.getOrDefault(e.id(), 0L);
                if (rising && now >= until) {
                    live.exposedUntil.put(e.id(), now + script.vulnerableTicks());
                    announceExposed(server, rift, inc, boss, script);
                } else if (until > 0 && now >= until) {
                    live.exposedUntil.remove(e.id());
                    shieldUp(server, rift, inc, boss, script);
                }
                exposed = now < live.exposedUntil.getOrDefault(e.id(), 0L);
            } else {
                boolean was = live.exposed.contains(e.id());
                exposed = cond;
                if (exposed && !was) announceExposed(server, rift, inc, boss, script);
                else if (!exposed && was) shieldUp(server, rift, inc, boss, script);
            }
        }
        if (exposed) live.exposed.add(e.id());
        else live.exposed.remove(e.id());
        if (script.shield().isPresent() || script.hits() > 0) {
            if (exposed && script.shield().isPresent()) {
                boss.addEffect(new MobEffectInstance(MobEffects.GLOWING, 10, 0, false, false));
            } else if (!exposed || script.hits() > 0) {
                rift.sendParticles(ParticleTypes.ENCHANT, boss.getX(), boss.getY() + boss.getBbHeight() / 2, boss.getZ(), 8,
                        boss.getBbWidth() * 0.6, boss.getBbHeight() * 0.4, boss.getBbWidth() * 0.6, 0.3);
            }
        }

        // Hazards: each time one turns true, the boss takes a hit.
        if (script.hits() > 0 && !script.hazards().isEmpty()) {
            int n = script.hazards().size();
            boolean[] was = live.hazardWas.computeIfAbsent(e.id(), k -> new boolean[n]);
            for (int i = 0; i < n; i++) {
                boolean h = DungeonScript.holds(rift, inc, script.hazards().get(i));
                if (h && !was[i]) hit(server, rift, inc, e, script, boss);
                was[i] = h;
                if (!boss.isAlive()) return;
            }
        }

        // Phases at health fractions.
        int phase = inc.bossPhase.getOrDefault(e.id(), 0);
        float fraction = boss.getHealth() / Math.max(1F, boss.getMaxHealth());
        while (phase < script.phases().size() && fraction <= script.phases().get(phase).at()) {
            BossPhase p = script.phases().get(phase);
            phase++;
            inc.bossPhase.put(e.id(), phase);
            rift.playSound(null, boss.blockPosition(), SoundEvents.RAVAGER_ROAR, SoundSource.HOSTILE, 1.2F, 0.8F);
            p.message().ifPresent(m -> DungeonScript.tell(server, inc, Component.literal(m).withStyle(ChatFormatting.RED)));
            DungeonScript.run(server, rift, inc, p.actions());
            IncursionManager.data(server).setDirty();
        }

        // Abilities.
        List<Ability> abilities = script.abilities();
        for (int i = 0; i < abilities.size(); i++) {
            Ability a = abilities.get(i);
            if (phase < a.fromPhase()) continue;
            if (a.type().equals("perch")) {
                perch(rift, inc, e, boss, a, exposed);
                continue;
            }
            boolean when = switch (a.when()) {
                case "shielded" -> !exposed;
                case "exposed" -> exposed;
                default -> true;
            };
            String key = e.id() + "#" + i;
            if (!when) continue;
            long next = live.abilityNext.getOrDefault(key, now + a.every());
            if (!live.abilityNext.containsKey(key)) live.abilityNext.put(key, next);
            if (now < next) continue;
            live.abilityNext.put(key, now + a.every());
            try {
                use(server, rift, inc, e, boss, a, alive);
            } catch (RuntimeException ex) {
                Incursions.LOGGER.error("Incursions: boss ability {} failed", a.type(), ex);
            }
        }
    }

    private static void announceExposed(MinecraftServer server, ServerLevel rift, Incursion inc, LivingEntity boss, BossScript script) {
        rift.playSound(null, boss.blockPosition(), SoundEvents.SHIELD_BREAK, SoundSource.HOSTILE, 1.5F, 0.7F);
        rift.playSound(null, boss.blockPosition(), SoundEvents.GLASS_BREAK, SoundSource.HOSTILE, 1.0F, 0.6F);
        rift.sendParticles(ParticleTypes.CRIT, boss.getX(), boss.getY() + 1, boss.getZ(), 30, 0.6, 0.8, 0.6, 0.3);
        boss.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40, 2, false, false));
        script.exposedMessage().ifPresent(m -> {
            for (ServerPlayer p : IncursionManager.runMembers(server, inc)) {
                p.connection.send(new ClientboundSetActionBarTextPacket(Component.literal(m).withStyle(ChatFormatting.GOLD)));
            }
        });
    }

    private static void shieldUp(MinecraftServer server, ServerLevel rift, Incursion inc, LivingEntity boss, BossScript script) {
        rift.playSound(null, boss.blockPosition(), SoundEvents.BEACON_ACTIVATE, SoundSource.HOSTILE, 1.0F, 1.4F);
        rift.sendParticles(ParticleTypes.END_ROD, boss.getX(), boss.getY() + 1, boss.getZ(), 20, 0.6, 0.8, 0.6, 0.05);
        DungeonScript.run(server, rift, inc, script.shieldReset());
    }

    /** One of a "hits" boss's hits: it loses its share of health, staggers, and is put back. */
    static void hit(MinecraftServer server, ServerLevel rift, Incursion inc, Encounter e, BossScript script, LivingEntity boss) {
        int taken = inc.live.hitsTaken.merge(e.id(), 1, Integer::sum);
        float remaining = boss.getMaxHealth() * Math.max(0, script.hits() - taken) / script.hits();
        rift.playSound(null, boss.blockPosition(), SoundEvents.ANVIL_LAND, SoundSource.HOSTILE, 1.2F, 0.6F);
        rift.sendParticles(ParticleTypes.EXPLOSION, boss.getX(), boss.getY() + 1, boss.getZ(), 3, 0.5, 0.5, 0.5, 0);
        applyingHit = true;
        try {
            boss.invulnerableTime = 0;
            if (remaining <= 0) {
                boss.hurt(rift.damageSources().magic(), boss.getHealth() + 1000F);
                if (boss.isAlive()) boss.kill();
            } else {
                boss.hurt(rift.damageSources().magic(), Math.max(0.01F, boss.getHealth() - remaining));
                if (boss.isAlive() && boss.getHealth() > remaining) boss.setHealth(remaining);
            }
        } finally {
            applyingHit = false;
        }
        for (ServerPlayer p : IncursionManager.runMembers(server, inc)) {
            p.connection.send(new ClientboundSetActionBarTextPacket(Component.literal(
                    remaining <= 0 ? "A final blow!" : "A hit! (" + taken + " of " + script.hits() + ")").withStyle(ChatFormatting.GOLD)));
        }
        if (!boss.isAlive()) return;
        boss.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 3, false, false));
        boss.addEffect(new MobEffectInstance(MobEffects.GLOWING, 60, 0, false, false));
        script.returnTo().ifPresent(rel -> {
            BlockPos at = inc.dungeonOrigin.offset(rel);
            boss.teleportTo(at.getX() + 0.5, at.getY(), at.getZ() + 0.5);
            rift.sendParticles(ParticleTypes.REVERSE_PORTAL, boss.getX(), boss.getY() + 1, boss.getZ(), 30, 0.5, 1, 0.5, 0.05);
        });
        DungeonScript.run(server, rift, inc, script.afterHit());
        IncursionManager.data(server).setDirty();
    }

    // ------------------------------------------------------------------ falling blocks (every tick)

    static void tickFalling(MinecraftServer server, ServerLevel rift, Incursion inc, DungeonDefinition def) {
        Iterator<Map.Entry<UUID, DungeonState.Dropped>> it = inc.live.falling.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<UUID, DungeonState.Dropped> entry = it.next();
            DungeonState.Dropped dropped = entry.getValue();
            Entity f = rift.getEntity(entry.getKey());
            if (!(f instanceof FallingBlockEntity fall) || !fall.isAlive()) {
                shatterLanded(rift, dropped);
                it.remove();
                continue;
            }
            dropped.last = fall.blockPosition();
            if (crushes(server, rift, inc, def, fall)) {
                rift.levelEvent(2001, fall.blockPosition(), net.minecraft.world.level.block.Block.getId(fall.getBlockState()));
                fall.discard();
                it.remove();
            }
        }
    }

    /** True if the falling block is on a "crush" boss; the first block of a boulder to land on it is the hit. */
    private static boolean crushes(MinecraftServer server, ServerLevel rift, Incursion inc, DungeonDefinition def, FallingBlockEntity fall) {
        for (Map.Entry<String, UUID> boss : inc.encounterBoss.entrySet()) {
            Encounter e = def.encounter(boss.getKey()).orElse(null);
            if (e == null || e.script().isEmpty() || !e.script().get().crush() || e.script().get().hits() <= 0) continue;
            if (!(rift.getEntity(boss.getValue()) instanceof LivingEntity b) || !b.isAlive()) continue;
            if (!fall.getBoundingBox().inflate(0.4).intersects(b.getBoundingBox())) continue;
            long now = rift.getGameTime();
            if (now - inc.live.lastHitAt.getOrDefault(e.id(), -1000L) > 20) {
                inc.live.lastHitAt.put(e.id(), now);
                hit(server, rift, inc, e, e.script().get(), b);
            }
            return true;
        }
        return false;
    }

    /**
     * A dropped block that missed has landed (vanilla placed it): shatter it, so boulders that hang again
     * don't leave copies on the floor. It's the first block below where it was last seen; if that isn't
     * the same block (it broke on a torch, say), there's nothing to clean up.
     */
    private static void shatterLanded(ServerLevel rift, DungeonState.Dropped dropped) {
        BlockPos.MutableBlockPos p = dropped.last.mutable();
        for (int i = 0; i < 5; i++, p.move(0, -1, 0)) {
            BlockState here = rift.getBlockState(p);
            if (here.isAir()) continue;
            if (here.is(dropped.state.getBlock())) {
                rift.levelEvent(2001, p, net.minecraft.world.level.block.Block.getId(here));
                rift.setBlock(p, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), 3);
            }
            return;
        }
    }

    // ------------------------------------------------------------------ abilities

    private static void use(MinecraftServer server, ServerLevel rift, Incursion inc, Encounter e, LivingEntity boss, Ability a,
                            List<ServerPlayer> alive) {
        switch (a.type()) {
            case "blink" -> {
                if (a.points().isEmpty()) return;
                BlockPos here = boss.blockPosition().subtract(inc.dungeonOrigin);
                List<BlockPos> options = new ArrayList<>(a.points());
                if (options.size() > 1) options.removeIf(p -> p.distSqr(here) < 4);
                BlockPos to = inc.dungeonOrigin.offset(options.get(rift.getRandom().nextInt(options.size())));
                rift.sendParticles(ParticleTypes.PORTAL, boss.getX(), boss.getY() + 1, boss.getZ(), 40, 0.5, 1, 0.5, 0.5);
                rift.playSound(null, boss.blockPosition(), SoundEvents.ENDERMAN_TELEPORT, SoundSource.HOSTILE, 1.0F, 0.8F);
                boss.teleportTo(to.getX() + 0.5, to.getY(), to.getZ() + 0.5);
                rift.playSound(null, to, SoundEvents.ENDERMAN_TELEPORT, SoundSource.HOSTILE, 1.0F, 1.0F);
            }
            case "summon" -> {
                var mobs = inc.encounterMobs.get(e.id());
                if (mobs == null) return;
                long adds = mobs.stream().filter(u -> !u.equals(boss.getUUID()) && rift.getEntity(u) instanceof LivingEntity l && l.isAlive()).count();
                if (adds >= a.max()) return;
                rift.playSound(null, boss.blockPosition(), SoundEvents.EVOKER_PREPARE_SUMMON, SoundSource.HOSTILE, 1.0F, 1.0F);
                DungeonRuntime.spawnGuardians(server, rift, inc, e.id(), a.mobs(), alive);
            }
            case "shockwave" -> {
                rift.playSound(null, boss.blockPosition(), SoundEvents.GENERIC_EXPLODE.value(), SoundSource.HOSTILE, 0.8F, 0.6F);
                rift.sendParticles(ParticleTypes.EXPLOSION_EMITTER, boss.getX(), boss.getY(), boss.getZ(), 1, 0, 0, 0, 0);
                for (ServerPlayer p : alive) {
                    double d = p.distanceTo(boss);
                    if (d > a.radius() || p.isCreative()) continue;
                    Vec3 away = p.position().subtract(boss.position()).normalize();
                    p.knockback(a.strength(), -away.x, -away.z);
                    p.hurtMarked = true;
                    if (a.amount() > 0) p.hurt(rift.damageSources().mobAttack(boss), a.amount());
                }
            }
            case "regen" -> {
                if (boss.getHealth() < boss.getMaxHealth()) {
                    boss.heal(a.amount());
                    rift.sendParticles(ParticleTypes.HEART, boss.getX(), boss.getY() + boss.getBbHeight(), boss.getZ(), 2, 0.4, 0.2, 0.4, 0);
                }
            }
            case "aggro" -> {
                if (boss instanceof Mob mob && !alive.isEmpty()) {
                    ServerPlayer target = DungeonRuntime.nearest(mob, alive);
                    if (target != null && mob.getTarget() != target) mob.setTarget(target);
                }
            }
            case "leap" -> {
                if (boss instanceof Mob mob && mob.getTarget() != null && mob.onGround()) {
                    Vec3 to = mob.getTarget().position().subtract(mob.position());
                    Vec3 flat = new Vec3(to.x, 0, to.z).normalize().scale(Math.min(1.6, 0.25 * Math.sqrt(to.horizontalDistanceSqr())) * a.strength());
                    mob.setDeltaMovement(flat.x, 0.6 + 0.1 * a.strength(), flat.z);
                    mob.hurtMarked = true;
                    rift.playSound(null, mob.blockPosition(), SoundEvents.RAVAGER_STEP, SoundSource.HOSTILE, 1.0F, 0.7F);
                }
            }
            default -> Incursions.LOGGER.warn("Incursions: unknown boss ability {}", a.type());
        }
    }

    /** While shielded, the boss waits at a perch (hidden with "hide"); exposed, it drops and fights. */
    private static void perch(ServerLevel rift, Incursion inc, Encounter e, LivingEntity boss, Ability a, boolean exposed) {
        if (a.points().isEmpty() || !(boss instanceof Mob mob)) return;
        if (!exposed) {
            int idx = inc.live.perchPoint.computeIfAbsent(e.id(), k -> rift.getRandom().nextInt(a.points().size()));
            BlockPos to = inc.dungeonOrigin.offset(a.points().get(idx));
            if (!mob.isNoAi()) {
                rift.sendParticles(ParticleTypes.LARGE_SMOKE, mob.getX(), mob.getY() + 1, mob.getZ(), 20, 0.5, 0.8, 0.5, 0.02);
            }
            mob.setNoAi(true);
            mob.setNoGravity(true);
            mob.setDeltaMovement(Vec3.ZERO);
            if (mob.position().distanceToSqr(Vec3.atBottomCenterOf(to)) > 0.25) mob.teleportTo(to.getX() + 0.5, to.getY(), to.getZ() + 0.5);
            if (a.hide()) mob.setInvisible(true);
        } else if (mob.isNoAi()) {
            inc.live.perchPoint.remove(e.id());
            release(mob);
            rift.playSound(null, mob.blockPosition(), SoundEvents.SPIDER_AMBIENT, SoundSource.HOSTILE, 1.2F, 0.6F);
        }
    }

    private static void release(Mob mob) {
        mob.setNoAi(false);
        mob.setNoGravity(false);
        mob.setInvisible(false);
    }

    /** Lets every perched boss of this run go (the dungeon is closing or resetting). */
    static void releaseAll(ServerLevel rift, Incursion inc) {
        for (UUID u : inc.encounterBoss.values()) {
            if (rift.getEntity(u) instanceof Mob mob) release(mob);
        }
    }

    // ------------------------------------------------------------------ immunity

    private static void onIncomingDamage(LivingIncomingDamageEvent event) {
        LivingEntity entity = event.getEntity();
        if (applyingHit || !(entity.level() instanceof ServerLevel rift) || rift != IncursionManager.riftLevel(rift.getServer())) return;
        if (!entity.getTags().contains(IncursionMobs.GUARDIAN_TAG)) return;
        Incursion inc = incursionOf(rift, entity);
        if (inc == null) return;
        DungeonDefinition def = DungeonScript.def(inc);
        if (def == null) return;
        for (Map.Entry<String, UUID> b : inc.encounterBoss.entrySet()) {
            if (!b.getValue().equals(entity.getUUID())) continue;
            BossScript script = def.encounter(b.getKey()).flatMap(Encounter::script).orElse(null);
            if (script == null) return;
            boolean immune = script.hits() > 0 || (script.shield().isPresent() && !inc.live.exposed.contains(b.getKey()));
            if (!immune) return;
            if (event.getSource().is(net.minecraft.tags.DamageTypeTags.BYPASSES_INVULNERABILITY)) return; // /kill
            event.setCanceled(true);
            long now = rift.getGameTime();
            if (now - inc.live.shieldSoundAt > 10 && event.getSource().getEntity() != null) {
                inc.live.shieldSoundAt = now;
                rift.playSound(null, entity.blockPosition(), SoundEvents.ANVIL_PLACE, SoundSource.HOSTILE, 0.5F, 1.8F);
                rift.sendParticles(ParticleTypes.ENCHANTED_HIT, entity.getX(), entity.getY() + 1, entity.getZ(), 10, 0.4, 0.5, 0.4, 0.2);
            }
            return;
        }
    }

    @Nullable
    private static Incursion incursionOf(ServerLevel rift, Entity entity) {
        int id = entity.getPersistentData().getInt(IncursionMobs.INCURSION_KEY);
        for (Incursion inc : IncursionManager.data(rift.getServer()).incursions) {
            if (inc.id == id && inc.phase == Phase.DUNGEON_OPEN) return inc;
        }
        return null;
    }

    /** For tests: is this encounter's boss open to damage right now? */
    public static boolean exposed(Incursion inc, String encounter) {
        return inc.live.exposed.contains(encounter);
    }

    /** For tests: hits a "hits" boss has taken. */
    public static int hitsTaken(Incursion inc, String encounter) {
        return inc.live.hitsTaken.getOrDefault(encounter, 0);
    }
}
