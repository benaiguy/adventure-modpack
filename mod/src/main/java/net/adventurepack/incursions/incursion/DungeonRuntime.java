package net.adventurepack.incursions.incursion;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import javax.annotation.Nullable;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.ModContent;
import net.adventurepack.incursions.content.DungeonDefinition;
import net.adventurepack.incursions.content.DungeonDefinition.BlockCheck;
import net.adventurepack.incursions.content.DungeonDefinition.Encounter;
import net.adventurepack.incursions.content.IncursionContent;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.phys.AABB;

/**
 * Runs a dungeon's mechanics while its rift is open: encounters (fights that start when a player walks
 * into a room and seal it until cleared), gates (blocks that change once a condition holds) and the
 * heart's shield. State lives on the {@link Incursion} so it survives restarts.
 */
public final class DungeonRuntime {
    /** How often the runtime runs, in ticks. */
    static final int INTERVAL = 5;
    /** An encounter with no living player inside for this long resets. */
    static final int RESET_TICKS = 100;

    private DungeonRuntime() {}

    /** Forgets all progress (a dungeon just opened, failed or finished). */
    public static void reset(MinecraftServer server, Incursion inc) {
        ServerLevel rift = IncursionManager.riftLevel(server);
        if (rift != null) {
            for (Set<UUID> mobs : inc.encounterMobs.values()) discard(rift, mobs);
        }
        inc.encounterBars.values().forEach(ServerBossEvent::removeAllPlayers);
        inc.encounterBars.clear();
        inc.encounterMobs.clear();
        inc.encounterWave.clear();
        inc.encounterEmpty.clear();
        inc.clearedEncounters.clear();
        inc.openedGates.clear();
        inc.flags.clear();
        inc.foundSecrets.clear();
        inc.encounterBoss.clear();
        inc.bossPhase.clear();
        if (rift != null) BossScripts.releaseAll(rift, inc);
        inc.live.clear();
    }

    /** Required encounters not yet cleared. The heart stays shielded while any remain. */
    public static List<Encounter> requiredRemaining(Incursion inc, DungeonDefinition def) {
        return def.encounters().stream().filter(e -> e.required() && !inc.clearedEncounters.contains(e.id())).toList();
    }

    /** True if one of this incursion's encounters with {@code boss} set is being fought. */
    public static boolean bossFightActive(Incursion inc) {
        DungeonDefinition def = inc.dungeonId == null ? null : IncursionContent.dungeon(inc.dungeonId).orElse(null);
        if (def == null) return false;
        for (String id : inc.encounterMobs.keySet()) {
            if (def.encounter(id).map(Encounter::boss).orElse(false)) return true;
        }
        return false;
    }

    public static void tick(MinecraftServer server, Incursion inc) {
        if (inc.phase != Phase.DUNGEON_OPEN || inc.dungeonId == null || inc.dungeonOrigin == null) return;
        DungeonDefinition def = IncursionContent.dungeon(inc.dungeonId).orElse(null);
        ServerLevel rift = IncursionManager.riftLevel(server);
        if (def == null || rift == null) return;
        List<ServerPlayer> alive = new ArrayList<>();
        for (ServerPlayer p : IncursionManager.runMembers(server, inc)) {
            if (p.isAlive() && !p.isSpectator() && p.level() == rift) alive.add(p);
        }
        for (Encounter e : def.encounters()) {
            if (!inc.clearedEncounters.contains(e.id())) tickEncounter(server, rift, inc, def, e, alive);
        }
        DungeonScript.tickGates(server, rift, inc, def);
        DungeonScript.tickSequences(server, rift, inc, def);
        DungeonScript.tickSecrets(server, rift, inc, def, alive);
        for (Encounter e : def.encounters()) {
            if (e.script().isPresent() && inc.encounterMobs.containsKey(e.id())) {
                BossScripts.tick(server, rift, inc, def, e, e.script().get(), alive);
            }
        }
        // Touches older than a minute can't matter to any condition any more.
        long now = rift.getGameTime();
        inc.live.touched.values().removeIf(t -> now - t > 1200);
    }

    /** Every tick while a dungeon is open: things too quick for {@link #INTERVAL} (blocks falling on a boss). */
    public static void tickFast(MinecraftServer server, Incursion inc) {
        if (inc.phase != Phase.DUNGEON_OPEN || inc.dungeonId == null || inc.dungeonOrigin == null || inc.live.falling.isEmpty()) return;
        DungeonDefinition def = IncursionContent.dungeon(inc.dungeonId).orElse(null);
        ServerLevel rift = IncursionManager.riftLevel(server);
        if (def != null && rift != null) BossScripts.tickFalling(server, rift, inc, def);
    }

    // ------------------------------------------------------------------ encounters

    /**
     * Players in the encounter's box, by their body rather than the block at their feet: someone standing on
     * mud, a slab or a carpet has feet a little below the box's floor, and still counts. {@code margin}
     * widens the box (blocks) to every side and {@code below} adds depth under it.
     */
    private static List<ServerPlayer> inside(Incursion inc, Encounter e, List<ServerPlayer> alive, double margin, double below) {
        BlockPos lo = inc.dungeonOrigin.offset(e.min());
        BlockPos hi = inc.dungeonOrigin.offset(e.max());
        net.minecraft.world.phys.AABB box = new net.minecraft.world.phys.AABB(lo.getX() - margin, lo.getY() - margin - below, lo.getZ() - margin,
                hi.getX() + 1 + margin, hi.getY() + 1 + margin, hi.getZ() + 1 + margin);
        List<ServerPlayer> in = new ArrayList<>();
        for (ServerPlayer p : alive) {
            if (p.getBoundingBox().intersects(box)) in.add(p);
        }
        return in;
    }

    /**
     * Once a fight is on, the players keep it going from a little outside its box too: pressed against a
     * wall, swimming down in a pool, on a ledge above. It only resets when everyone has really left.
     */
    private static final double STAY_MARGIN = 3.0, STAY_BELOW = 4.0;

    private static void tickEncounter(MinecraftServer server, ServerLevel rift, Incursion inc, DungeonDefinition def, Encounter e,
                                      List<ServerPlayer> alive) {
        Set<UUID> mobs = inc.encounterMobs.get(e.id());
        if (mobs == null) {
            List<ServerPlayer> entering = inside(inc, e, alive, 0, 0.5);
            if (!entering.isEmpty()) start(server, rift, inc, e, entering);
            return;
        }
        List<ServerPlayer> in = inside(inc, e, alive, STAY_MARGIN, STAY_BELOW);
        if (in.isEmpty()) {
            // Nobody alive inside: don't count mobs in unloaded chunks as dead; reset after a while.
            int empty = inc.encounterEmpty.merge(e.id(), INTERVAL, Integer::sum);
            if (empty >= RESET_TICKS) {
                resetEncounter(rift, inc, e);
                return;
            }
            updateBar(rift, inc, e, mobs, alive);
            return;
        }
        inc.encounterEmpty.remove(e.id());
        mobs.removeIf(u -> {
            Entity m = rift.getEntity(u);
            return m == null || !m.isAlive();
        });
        if (mobs.isEmpty()) {
            int next = inc.encounterWave.getOrDefault(e.id(), 0) + 1;
            if (next < e.waves().size()) {
                inc.encounterWave.put(e.id(), next);
                spawnWave(server, rift, inc, e, next, in);
            } else if (e.until().isEmpty() || DungeonScript.holds(rift, inc, e.until().get())) {
                clear(server, rift, inc, e);
                return;
            }
        } else if (mobs.size() <= 2) {
            // The last stragglers glow so nobody hunts a hiding husk for ten minutes.
            for (UUID u : mobs) {
                if (rift.getEntity(u) instanceof LivingEntity le) {
                    le.addEffect(new net.minecraft.world.effect.MobEffectInstance(net.minecraft.world.effect.MobEffects.GLOWING, 40, 0, false, false));
                }
            }
        }
        updateBar(rift, inc, e, mobs, alive);
    }

    private static void start(MinecraftServer server, ServerLevel rift, Incursion inc, Encounter e, List<ServerPlayer> in) {
        // Leftovers from an earlier attempt whose chunk was unloaded when it reset: remove them first.
        BlockPos lo = inc.dungeonOrigin.offset(e.min()), hi = inc.dungeonOrigin.offset(e.max());
        AABB box = new AABB(lo.getX(), lo.getY(), lo.getZ(), hi.getX() + 1, hi.getY() + 1, hi.getZ() + 1).inflate(16);
        Set<UUID> tracked = new HashSet<>();
        inc.encounterMobs.values().forEach(tracked::addAll);
        for (Entity m : rift.getEntities((Entity) null, box, m -> m.getTags().contains(IncursionMobs.GUARDIAN_TAG)
                && m.getPersistentData().getInt(IncursionMobs.INCURSION_KEY) == inc.id && !tracked.contains(m.getUUID())
                && !inc.guardians.contains(m.getUUID()))) {
            m.discard();
        }
        inc.encounterMobs.put(e.id(), new HashSet<>());
        inc.encounterWave.put(e.id(), 0);
        inc.encounterEmpty.remove(e.id());
        setSeal(rift, inc, e, true);
        BlockPos centre = centre(inc, e);
        rift.playSound(null, centre, e.boss() ? SoundEvents.WITHER_SPAWN : SoundEvents.EVOKER_PREPARE_SUMMON,
                SoundSource.HOSTILE, e.boss() ? 0.6F : 1.0F, e.boss() ? 0.8F : 1.0F);
        e.title().ifPresent(t -> {
            for (ServerPlayer p : IncursionManager.runMembers(server, inc)) {
                IncursionManager.title(p, Component.literal(t).withStyle(e.boss() ? ChatFormatting.DARK_RED : ChatFormatting.RED),
                        Component.empty());
            }
        });
        spawnWave(server, rift, inc, e, 0, in);
        IncursionManager.data(server).setDirty();
    }

    private static void spawnWave(MinecraftServer server, ServerLevel rift, Incursion inc, Encounter e, int wave, List<ServerPlayer> in) {
        if (wave >= e.waves().size()) return; // a fight with no waves (only spawners and an "until")
        spawnGuardians(server, rift, inc, e.id(), e.waves().get(wave), in);
        if (wave > 0) rift.playSound(null, centre(inc, e), SoundEvents.EVOKER_PREPARE_SUMMON, SoundSource.HOSTILE, 1.0F, 0.8F);
    }

    /** Spawns mobs into an encounter's tracked set (a wave, or adds from an action or a boss). */
    static void spawnGuardians(MinecraftServer server, ServerLevel rift, Incursion inc, String encounter,
                               List<DungeonDefinition.Guardian> guardians, List<ServerPlayer> in) {
        Set<UUID> mobs = inc.encounterMobs.get(encounter);
        if (mobs == null) return;
        int players = server.getPlayerCount();
        for (DungeonDefinition.Guardian g : guardians) {
            BlockPos at = inc.dungeonOrigin.offset(g.pos());
            int n = g.boss() ? 1 : Difficulty.count(g.mob().countFor(players), inc.tier);
            for (int i = 0; i < n; i++) {
                double jitter = n > 1 ? (rift.getRandom().nextDouble() - 0.5) * 0.6 : 0;
                Entity m = IncursionMobs.spawn(rift, g.mob(), at.getX() + 0.5 + jitter, at.getY(), at.getZ() + 0.5 - jitter,
                        IncursionMobs.GUARDIAN_TAG, inc.id, Difficulty.health(inc.tier));
                if (m == null) continue;
                mobs.add(m.getUUID());
                scaleAttributes(m, g.attributes());
                if (g.boss()) {
                    // A boss is always the grown-up mob on its own feet: no baby zombie, no chicken jockey.
                    if (m instanceof Mob mob && mob.isBaby()) mob.setBaby(false);
                    Entity vehicle = m.getVehicle();
                    if (vehicle != null) {
                        m.stopRiding();
                        vehicle.discard();
                    }
                    inc.encounterBoss.put(encounter, m.getUUID());
                }
                rift.sendParticles(ParticleTypes.REVERSE_PORTAL, m.getX(), m.getY() + 1, m.getZ(), 20, 0.3, 0.6, 0.3, 0.05);
                rift.sendParticles(ParticleTypes.LARGE_SMOKE, m.getX(), m.getY() + 0.5, m.getZ(), 6, 0.3, 0.3, 0.3, 0.01);
                if (m instanceof Mob mob && !in.isEmpty()) {
                    mob.setTarget(nearest(mob, in));
                }
            }
        }
    }

    /** Multiplies the mob's base attributes (damage, speed, health...) as the dungeon asks. */
    static void scaleAttributes(Entity m, Map<net.minecraft.resources.ResourceLocation, Float> scale) {
        if (scale.isEmpty() || !(m instanceof LivingEntity le)) return;
        for (Map.Entry<net.minecraft.resources.ResourceLocation, Float> e : scale.entrySet()) {
            var holder = BuiltInRegistries.ATTRIBUTE.getHolder(e.getKey()).orElse(null);
            var inst = holder == null ? null : le.getAttribute(holder);
            if (inst == null) {
                Incursions.LOGGER.warn("Incursions: {} has no attribute {}", m.getType(), e.getKey());
                continue;
            }
            inst.setBaseValue(inst.getBaseValue() * e.getValue());
            if (e.getKey().getPath().endsWith("max_health")) le.setHealth(le.getMaxHealth());
        }
    }

    /**
     * Mobs from a "spawn" action: into the encounter if it's being fought (it then waits for them too),
     * otherwise loose guardians of this run (removed with the plot).
     */
    static void spawnExtra(MinecraftServer server, ServerLevel rift, Incursion inc, @Nullable String encounter,
                           List<DungeonDefinition.Guardian> guardians) {
        List<ServerPlayer> alive = new ArrayList<>();
        for (ServerPlayer p : IncursionManager.runMembers(server, inc)) {
            if (p.isAlive() && !p.isSpectator() && p.level() == rift) alive.add(p);
        }
        if (encounter != null && inc.encounterMobs.containsKey(encounter)) {
            spawnGuardians(server, rift, inc, encounter, guardians, alive);
            return;
        }
        for (DungeonDefinition.Guardian g : guardians) {
            BlockPos at = inc.dungeonOrigin.offset(g.pos());
            int n = Difficulty.count(g.mob().countFor(server.getPlayerCount()), inc.tier);
            for (int i = 0; i < n; i++) {
                Entity m = IncursionMobs.spawn(rift, g.mob(), at.getX() + 0.5, at.getY(), at.getZ() + 0.5,
                        IncursionMobs.GUARDIAN_TAG, inc.id, Difficulty.health(inc.tier));
                if (m == null) continue;
                rift.sendParticles(ParticleTypes.REVERSE_PORTAL, m.getX(), m.getY() + 1, m.getZ(), 20, 0.3, 0.6, 0.3, 0.05);
                if (m instanceof Mob mob && !alive.isEmpty()) mob.setTarget(nearest(mob, alive));
            }
        }
    }

    @Nullable
    static ServerPlayer nearest(Entity from, List<ServerPlayer> players) {
        ServerPlayer best = null;
        double bestD = Double.MAX_VALUE;
        for (ServerPlayer p : players) {
            double d = p.distanceToSqr(from);
            if (d < bestD && !p.isCreative()) {
                best = p;
                bestD = d;
            }
        }
        return best;
    }

    private static void clear(MinecraftServer server, ServerLevel rift, Incursion inc, Encounter e) {
        inc.encounterMobs.remove(e.id());
        inc.encounterBoss.remove(e.id());
        inc.bossPhase.remove(e.id());
        inc.live.clearBoss(e.id());
        inc.encounterWave.remove(e.id());
        inc.encounterEmpty.remove(e.id());
        removeBar(inc, e.id());
        setSeal(rift, inc, e, false);
        inc.clearedEncounters.add(e.id());
        BlockPos centre = centre(inc, e);
        rift.playSound(null, centre, SoundEvents.PLAYER_LEVELUP, SoundSource.PLAYERS, 1.0F, 0.7F);
        e.clearedMessage().ifPresent(msg -> tell(server, inc, Component.literal(msg).withStyle(ChatFormatting.GOLD)));
        IncursionManager.data(server).setDirty();
        Incursions.LOGGER.info("Incursions: #{} cleared encounter {}", inc.id, e.id());
    }

    private static void resetEncounter(ServerLevel rift, Incursion inc, Encounter e) {
        inc.encounterBoss.remove(e.id());
        inc.bossPhase.remove(e.id());
        inc.live.clearBoss(e.id());
        e.script().ifPresent(s -> DungeonScript.run(rift.getServer(), rift, inc, s.shieldReset()));
        Set<UUID> mobs = inc.encounterMobs.remove(e.id());
        if (mobs != null) {
            // Look the mobs up in the encounter's area as well as by id, so none survive a reset.
            Set<UUID> ids = new HashSet<>(mobs);
            discard(rift, mobs);
            BlockPos lo = inc.dungeonOrigin.offset(e.min()), hi = inc.dungeonOrigin.offset(e.max());
            AABB box = new AABB(lo.getX(), lo.getY(), lo.getZ(), hi.getX() + 1, hi.getY() + 1, hi.getZ() + 1).inflate(16);
            for (Entity m : rift.getEntities((Entity) null, box, m -> ids.contains(m.getUUID()))) m.discard();
        }
        inc.encounterWave.remove(e.id());
        inc.encounterEmpty.remove(e.id());
        removeBar(inc, e.id());
        setSeal(rift, inc, e, false);
        IncursionManager.data(rift.getServer()).setDirty();
    }

    /** Closes (puts the seal block in empty cells) or opens (removes the seal block) an encounter's seal. */
    private static void setSeal(ServerLevel rift, Incursion inc, Encounter e, boolean closed) {
        for (BlockPos rel : e.seal()) {
            BlockPos pos = inc.dungeonOrigin.offset(rel);
            BlockState cur = rift.getBlockState(pos);
            if (closed) {
                if (!cur.isAir() || !rift.getEntitiesOfClass(Player.class, new AABB(pos)).isEmpty()) continue;
                place(rift, pos, e.sealBlock());
            } else if (cur.is(e.sealBlock().getBlock())) {
                place(rift, pos, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState());
            }
        }
        if (!e.seal().isEmpty()) {
            rift.playSound(null, inc.dungeonOrigin.offset(e.seal().get(0)), closed ? SoundEvents.IRON_DOOR_CLOSE : SoundEvents.IRON_DOOR_OPEN,
                    SoundSource.BLOCKS, 1.0F, 0.8F);
        }
    }

    static void place(ServerLevel level, BlockPos pos, BlockState state) {
        level.setBlock(pos, Block.updateFromNeighbourShapes(state, level, pos), Block.UPDATE_ALL);
    }

    /**
     * Water placed or taken away by an action (a lock filling, a channel draining): waterloggable blocks
     * beside those cells (ladders, signs, stairs, slabs) follow it. A block is wet while water touches it
     * from a side or from above, and dry once none does.
     */
    static void followWater(ServerLevel level, Set<BlockPos> changed) {
        var logged = net.minecraft.world.level.block.state.properties.BlockStateProperties.WATERLOGGED;
        java.util.ArrayDeque<BlockPos> todo = new java.util.ArrayDeque<>();
        Set<BlockPos> seen = new HashSet<>();
        for (BlockPos c : changed) {
            for (net.minecraft.core.Direction d : net.minecraft.core.Direction.values()) todo.add(c.relative(d));
        }
        // Through connected waterloggable blocks too (a flight of stairs under the water), but not far.
        while (!todo.isEmpty() && seen.size() < 512) {
            BlockPos n = todo.poll();
            if (!seen.add(n)) continue;
            BlockState st = level.getBlockState(n);
            if (!st.hasProperty(logged)) continue;
            boolean wet = false;
            for (net.minecraft.core.Direction from : net.minecraft.core.Direction.values()) {
                if (from != net.minecraft.core.Direction.DOWN && level.getBlockState(n.relative(from)).is(net.minecraft.world.level.block.Blocks.WATER)
                        && level.getFluidState(n.relative(from)).isSource()) {   // a source: flowing water drains away on its own
                    wet = true;
                    break;
                }
            }
            if (st.getValue(logged) != wet) level.setBlock(n, st.setValue(logged, wet), Block.UPDATE_ALL);
            for (net.minecraft.core.Direction d : net.minecraft.core.Direction.values()) todo.add(n.relative(d));
        }
    }

    private static BlockPos centre(Incursion inc, Encounter e) {
        return inc.dungeonOrigin.offset((e.min().getX() + e.max().getX()) / 2, e.min().getY(), (e.min().getZ() + e.max().getZ()) / 2);
    }

    private static void updateBar(ServerLevel rift, Incursion inc, Encounter e, Set<UUID> mobs, List<ServerPlayer> alive) {
        if (e.bossBar().isEmpty()) return;
        ServerBossEvent bar = inc.encounterBars.computeIfAbsent(e.id(), id -> new ServerBossEvent(
                Component.literal(e.bossBar().get()), BossEvent.BossBarColor.PURPLE, BossEvent.BossBarOverlay.PROGRESS));
        float health = 0, max = 0;
        UUID boss = inc.encounterBoss.get(e.id());
        if (boss != null && rift.getEntity(boss) instanceof LivingEntity b) {
            // A boss with adds: the bar follows the boss alone.
            health = b.isAlive() ? b.getHealth() : 0;
            max = b.getMaxHealth();
        } else for (UUID u : mobs) {
            if (rift.getEntity(u) instanceof LivingEntity le) {
                health += le.getHealth();
                max += le.getMaxHealth();
            }
        }
        bar.setProgress(max <= 0 ? 0 : Math.min(1, health / max));
        for (ServerPlayer p : new ArrayList<>(bar.getPlayers())) {
            if (!alive.contains(p)) bar.removePlayer(p);
        }
        for (ServerPlayer p : alive) bar.addPlayer(p);
    }

    private static void removeBar(Incursion inc, String id) {
        ServerBossEvent bar = inc.encounterBars.remove(id);
        if (bar != null) bar.removeAllPlayers();
    }

    private static void discard(ServerLevel rift, Set<UUID> mobs) {
        for (UUID u : mobs) {
            Entity m = rift.getEntity(u);
            if (m != null) {
                rift.sendParticles(ParticleTypes.SMOKE, m.getX(), m.getY() + 0.5, m.getZ(), 8, 0.2, 0.4, 0.2, 0.01);
                m.discard();
            }
        }
        mobs.clear();
    }

    // ------------------------------------------------------------------ gates

    static boolean holds(ServerLevel rift, Incursion inc, DungeonDefinition.Condition c) {
        return DungeonScript.holds(rift, inc, c);
    }

    static boolean matches(BlockState state, BlockCheck check) {
        if (!BuiltInRegistries.BLOCK.getKey(state.getBlock()).equals(check.block())) return false;
        for (Map.Entry<String, String> want : check.properties().entrySet()) {
            Property<?> prop = state.getBlock().getStateDefinition().getProperty(want.getKey());
            if (prop == null || !valueName(state, prop).equals(want.getValue())) return false;
        }
        return true;
    }

    private static <T extends Comparable<T>> String valueName(BlockState state, Property<T> prop) {
        return prop.getName(state.getValue(prop));
    }

    private static void tell(MinecraftServer server, Incursion inc, Component msg) {
        for (ServerPlayer p : IncursionManager.runMembers(server, inc)) p.sendSystemMessage(msg);
    }

    // ------------------------------------------------------------------ keys

    /** Removes every Rift Key from a player's inventory (keys never leave their dungeon). */
    public static void takeKeys(ServerPlayer player) {
        var inv = player.getInventory();
        for (int i = 0; i < inv.getContainerSize(); i++) {
            if (inv.getItem(i).is(ModContent.RIFT_KEY.get())) inv.setItem(i, net.minecraft.world.item.ItemStack.EMPTY);
        }
    }
}
