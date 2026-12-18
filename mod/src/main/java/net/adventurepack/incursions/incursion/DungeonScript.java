package net.adventurepack.incursions.incursion;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import javax.annotation.Nullable;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.content.DungeonDefinition;
import net.adventurepack.incursions.content.DungeonDefinition.Action;
import net.adventurepack.incursions.content.DungeonDefinition.BlockCheck;
import net.adventurepack.incursions.content.DungeonDefinition.Breakable;
import net.adventurepack.incursions.content.DungeonDefinition.Condition;
import net.adventurepack.incursions.content.DungeonDefinition.EntityCheck;
import net.adventurepack.incursions.content.DungeonDefinition.Gate;
import net.adventurepack.incursions.content.DungeonDefinition.GateCell;
import net.adventurepack.incursions.content.DungeonDefinition.PowerCheck;
import net.adventurepack.incursions.content.DungeonDefinition.Secret;
import net.adventurepack.incursions.content.DungeonDefinition.Sequence;
import net.adventurepack.incursions.content.DungeonDefinition.TouchCheck;
import net.adventurepack.incursions.content.IncursionContent;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.FallingBlockEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/**
 * The puzzle half of a dungeon's mechanics: conditions, actions, gates and triggers, ordered sequences,
 * breakable blocks (spawners, cracked walls), touches and secrets. {@link DungeonRuntime} calls in here;
 * bosses live in {@link BossScripts}.
 */
public final class DungeonScript {
    /** Swings a spawner takes before it bursts (an arrow counts as two). */
    public static final int SPAWNER_HITS = 5;

    private DungeonScript() {}

    // ------------------------------------------------------------------ conditions

    public static boolean holds(ServerLevel rift, Incursion inc, Condition c) {
        if (c.isEmpty()) return false;
        if (c.encounter().isPresent() && !inc.clearedEncounters.contains(c.encounter().get())) return false;
        for (BlockCheck check : c.blocks()) {
            if (!DungeonRuntime.matches(rift.getBlockState(inc.dungeonOrigin.offset(check.pos())), check)) return false;
        }
        for (PowerCheck p : c.power()) {
            int signal = rift.getBestNeighborSignal(inc.dungeonOrigin.offset(p.pos()));
            if (signal < p.min() || signal > p.max()) return false;
        }
        for (EntityCheck e : c.entities()) {
            if (countEntities(rift, inc, e) < e.count()) return false;
        }
        for (String f : c.flags()) {
            if (!inc.flags.contains(f)) return false;
        }
        long now = rift.getGameTime();
        for (TouchCheck t : c.touched()) {
            Long at = inc.live.touched.get(t.pos());
            if (at == null || now - at > t.within()) return false;
        }
        for (Condition sub : c.all()) {
            if (!holds(rift, inc, sub)) return false;
        }
        if (!c.any().isEmpty() && c.any().stream().noneMatch(sub -> holds(rift, inc, sub))) return false;
        if (c.not().isPresent() && holds(rift, inc, c.not().get())) return false;
        return true;
    }

    static int countEntities(ServerLevel rift, Incursion inc, EntityCheck e) {
        BlockPos lo = inc.dungeonOrigin.offset(e.min()), hi = inc.dungeonOrigin.offset(e.max());
        AABB box = new AABB(Math.min(lo.getX(), hi.getX()), Math.min(lo.getY(), hi.getY()), Math.min(lo.getZ(), hi.getZ()),
                Math.max(lo.getX(), hi.getX()) + 1, Math.max(lo.getY(), hi.getY()) + 1, Math.max(lo.getZ(), hi.getZ()) + 1);
        if (e.boss().isPresent()) {
            UUID boss = inc.encounterBoss.get(e.boss().get());
            Entity b = boss == null ? null : rift.getEntity(boss);
            return b != null && b.isAlive() && b.getBoundingBox().intersects(box) ? 1 : 0;
        }
        if (e.players()) {
            // With an item: players carrying it anywhere in their inventory (a cog for an empty axle).
            return rift.getEntitiesOfClass(Player.class, box, p -> p.isAlive() && !p.isSpectator()
                    && (e.item().isEmpty() || p.getInventory().hasAnyMatching(
                            s -> BuiltInRegistries.ITEM.getKey(s.getItem()).equals(e.item().get())))).size();
        }
        if (e.item().isPresent()) {
            int n = 0;
            for (ItemEntity item : rift.getEntitiesOfClass(ItemEntity.class, box)) {
                if (BuiltInRegistries.ITEM.getKey(item.getItem().getItem()).equals(e.item().get())) n += item.getItem().getCount();
            }
            return n;
        }
        return rift.getEntitiesOfClass(LivingEntity.class, box, m -> m.isAlive() && !(m instanceof Player)
                && (e.entity().isEmpty() || BuiltInRegistries.ENTITY_TYPE.getKey(m.getType()).equals(e.entity().get()))).size();
    }

    // ------------------------------------------------------------------ actions

    public static void run(MinecraftServer server, ServerLevel rift, Incursion inc, List<Action> actions) {
        for (Action a : actions) {
            try {
                run(server, rift, inc, a);
            } catch (RuntimeException ex) {
                Incursions.LOGGER.error("Incursions: #{} dungeon action {} failed", inc.id, a.type(), ex);
            }
        }
    }

    private static void run(MinecraftServer server, ServerLevel rift, Incursion inc, Action a) {
        switch (a.type()) {
            case "set_flag" -> a.flag().ifPresent(inc.flags::add);
            case "clear_flag" -> a.flag().ifPresent(inc.flags::remove);
            case "place" -> {
                Set<BlockPos> wet = new java.util.HashSet<>();
                for (GateCell cell : a.cells()) {
                    BlockPos pos = inc.dungeonOrigin.offset(cell.pos());
                    boolean wasWater = rift.getFluidState(pos).is(net.minecraft.tags.FluidTags.WATER);
                    DungeonRuntime.place(rift, pos, cell.open());
                    if (wasWater != rift.getFluidState(pos).is(net.minecraft.tags.FluidTags.WATER)) wet.add(pos);
                }
                if (!wet.isEmpty()) DungeonRuntime.followWater(rift, wet);
            }
            case "drop" -> {
                for (BlockPos rel : a.positions()) {
                    BlockPos pos = inc.dungeonOrigin.offset(rel);
                    BlockState state = rift.getBlockState(pos);
                    if (state.isAir()) continue;
                    FallingBlockEntity fall = FallingBlockEntity.fall(rift, pos, state);
                    fall.setHurtsEntities(1.0F, 6); // a boulder bruises a player who stands under it; it never kills outright
                    fall.dropItem = false;
                    inc.live.falling.put(fall.getUUID(), new DungeonState.Dropped(state, pos));
                }
            }
            case "cycle" -> {
                // cells: for each position, its states in order (several cells share a position). The block there
                // moves on to the state after the one it's in (from the last back to the first); a block in none
                // of them takes the first. A rotating statue, a lamp that toggles, a planet stepping round its ring.
                java.util.Map<BlockPos, List<BlockState>> states = new java.util.LinkedHashMap<>();
                for (GateCell cell : a.cells()) states.computeIfAbsent(cell.pos(), k -> new ArrayList<>()).add(cell.open());
                Set<BlockPos> wet = new java.util.HashSet<>();
                for (var entry : states.entrySet()) {
                    BlockPos pos = inc.dungeonOrigin.offset(entry.getKey());
                    List<BlockState> list = entry.getValue();
                    BlockState here = rift.getBlockState(pos);
                    int at = -1;
                    for (int i = 0; i < list.size() && at < 0; i++) if (list.get(i) == here) at = i;
                    for (int i = 0; i < list.size() && at < 0; i++) if (list.get(i).getBlock() == here.getBlock()) at = i;
                    BlockState next = list.get(at < 0 ? 0 : (at + 1) % list.size());
                    boolean wasWater = rift.getFluidState(pos).is(net.minecraft.tags.FluidTags.WATER);
                    DungeonRuntime.place(rift, pos, next);
                    if (wasWater != rift.getFluidState(pos).is(net.minecraft.tags.FluidTags.WATER)) wet.add(pos);
                }
                if (!wet.isEmpty()) DungeonRuntime.followWater(rift, wet);
            }
            case "take" -> {
                if (a.positions().size() < 2 || a.item().isEmpty()) return;
                net.minecraft.world.item.Item item = BuiltInRegistries.ITEM.get(a.item().get());
                net.minecraft.world.phys.AABB box = new net.minecraft.world.phys.AABB(
                        net.minecraft.world.phys.Vec3.atLowerCornerOf(inc.dungeonOrigin.offset(a.positions().get(0))),
                        net.minecraft.world.phys.Vec3.atLowerCornerOf(inc.dungeonOrigin.offset(a.positions().get(1)).offset(1, 1, 1)));
                for (ItemEntity loose : rift.getEntitiesOfClass(ItemEntity.class, box, e -> e.isAlive() && e.getItem().is(item))) {
                    loose.getItem().shrink(1);
                    if (loose.getItem().isEmpty()) loose.discard();
                    return;
                }
                for (ServerPlayer p : rift.getEntitiesOfClass(ServerPlayer.class, box)) {
                    var inv = p.getInventory();
                    for (int slot = 0; slot < inv.getContainerSize(); slot++) {
                        if (inv.getItem(slot).is(item)) {
                            inv.removeItem(slot, 1);
                            return;
                        }
                    }
                }
            }
            case "spawn" -> DungeonRuntime.spawnExtra(server, rift, inc, a.encounter().orElse(null), a.mobs());
            case "message" -> a.text().ifPresent(t -> tell(server, inc, Component.literal(t).withStyle(ChatFormatting.AQUA)));
            case "title" -> a.text().ifPresent(t -> {
                for (ServerPlayer p : IncursionManager.runMembers(server, inc)) {
                    IncursionManager.title(p, Component.empty(), Component.literal(t).withStyle(ChatFormatting.GOLD));
                }
            });
            case "sound" -> a.sound().flatMap(BuiltInRegistries.SOUND_EVENT::getOptional).ifPresent(sound -> {
                if (a.positions().isEmpty()) {
                    for (ServerPlayer p : IncursionManager.runMembers(server, inc)) {
                        p.playNotifySound(sound, SoundSource.BLOCKS, a.volume(), a.pitch());
                    }
                } else {
                    for (BlockPos rel : a.positions()) {
                        rift.playSound(null, inc.dungeonOrigin.offset(rel), sound, SoundSource.BLOCKS, a.volume(), a.pitch());
                    }
                }
            });
            case "reset_sequence" -> a.sequence().ifPresent(id -> {
                inc.live.seqProgress.remove(id);
                DungeonDefinition def = def(inc);
                if (def != null) def.sequences().stream().filter(s -> s.id().equals(id)).findFirst()
                        .ifPresent(s -> inc.flags.remove(s.doneFlag()));
            });
            default -> Incursions.LOGGER.warn("Incursions: unknown dungeon action type {}", a.type());
        }
    }

    // ------------------------------------------------------------------ gates and triggers

    static void tickGates(MinecraftServer server, ServerLevel rift, Incursion inc, DungeonDefinition def) {
        long now = rift.getGameTime();
        DungeonState live = inc.live;
        for (Gate g : def.gates()) {
            if (!g.repeat() && inc.openedGates.contains(g.id())) continue;
            boolean held = holds(rift, inc, g.when());
            if (!held) {
                live.gateHeld.remove(g.id());
                live.gateWasTrue.remove(g.id());
                continue;
            }
            int heldFor = live.gateHeld.merge(g.id(), DungeonRuntime.INTERVAL, Integer::sum);
            if (heldFor < g.holdTicks() + DungeonRuntime.INTERVAL) continue;
            if (g.repeat()) {
                if (!live.gateWasTrue.add(g.id())) continue; // already fired for this stretch
                if (now < live.gateCooldown.getOrDefault(g.id(), 0L)) continue;
                live.gateCooldown.put(g.id(), now + g.cooldownTicks());
                fire(server, rift, inc, g, false);
            } else {
                inc.openedGates.add(g.id());
                fire(server, rift, inc, g, true);
            }
        }
    }

    private static void fire(MinecraftServer server, ServerLevel rift, Incursion inc, Gate g, boolean loud) {
        for (GateCell cell : g.cells()) {
            BlockPos pos = inc.dungeonOrigin.offset(cell.pos());
            DungeonRuntime.place(rift, pos, cell.open());
            if (loud && rift.getRandom().nextInt(3) == 0) {
                rift.sendParticles(ParticleTypes.CLOUD, pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, 2, 0.3, 0.3, 0.3, 0.01);
            }
        }
        if (!g.cells().isEmpty() && loud) {
            BlockPos at = inc.dungeonOrigin.offset(g.cells().get(g.cells().size() / 2).pos());
            rift.playSound(null, at, SoundEvents.PISTON_EXTEND, SoundSource.BLOCKS, 1.5F, 0.6F);
            rift.playSound(null, at, SoundEvents.CHAIN_PLACE, SoundSource.BLOCKS, 1.5F, 0.6F);
        }
        run(server, rift, inc, g.actions());
        g.message().ifPresent(msg -> tell(server, inc, Component.literal(msg).withStyle(ChatFormatting.AQUA)));
        if (loud) {
            for (ServerPlayer p : IncursionManager.runMembers(server, inc)) {
                p.playNotifySound(SoundEvents.NOTE_BLOCK_CHIME.value(), SoundSource.PLAYERS, 1.0F, 1.2F);
            }
            Incursions.LOGGER.info("Incursions: #{} opened gate {}", inc.id, g.id());
        }
        IncursionManager.data(server).setDirty();
    }

    // ------------------------------------------------------------------ sequences

    static void tickSequences(MinecraftServer server, ServerLevel rift, Incursion inc, DungeonDefinition def) {
        for (Sequence s : def.sequences()) {
            if (inc.flags.contains(s.doneFlag())) continue;
            int n = s.steps().size();
            boolean[] was = inc.live.seqWas.computeIfAbsent(s.id(), id -> new boolean[n]);
            boolean[] now = new boolean[n];
            List<Integer> rose = new ArrayList<>();
            for (int i = 0; i < n; i++) {
                now[i] = holds(rift, inc, s.steps().get(i));
                if (now[i] && !was[i]) rose.add(i);
            }
            inc.live.seqWas.put(s.id(), now);
            if (rose.isEmpty()) continue;
            int progress = inc.live.seqProgress.getOrDefault(s.id(), 0);
            // Several steps can turn true together (the same note twice in a tune): the expected one counts.
            if (rose.contains(progress)) {
                progress++;
                inc.live.seqProgress.put(s.id(), progress);
                BlockPos at = anchor(inc, s);
                if (progress >= n) {
                    inc.flags.add(s.doneFlag());
                    inc.live.seqProgress.remove(s.id());
                    rift.playSound(null, at, SoundEvents.PLAYER_LEVELUP, SoundSource.BLOCKS, 0.8F, 1.4F);
                    run(server, rift, inc, s.done());
                    IncursionManager.data(server).setDirty();
                    Incursions.LOGGER.info("Incursions: #{} solved sequence {}", inc.id, s.id());
                } else {
                    rift.playSound(null, at, SoundEvents.NOTE_BLOCK_CHIME.value(), SoundSource.BLOCKS, 0.6F,
                            (float) Math.min(2.0, Math.pow(2, (progress - 1) / 6.0)));
                }
            } else {
                // Out of turn: a later step, or any other step once the attempt has begun. (At the start, a step
                // turning true can only be out of turn too, since the expected one didn't.)
                inc.live.seqProgress.remove(s.id());
                rift.playSound(null, anchor(inc, s), SoundEvents.NOTE_BLOCK_BASS.value(), SoundSource.BLOCKS, 1.0F, 0.5F);
                run(server, rift, inc, s.fail());
            }
        }
    }

    /** Where a sequence's sounds play from: its first block-like step, or the dungeon's heart. */
    private static BlockPos anchor(Incursion inc, Sequence s) {
        for (Condition c : s.steps()) {
            if (!c.touched().isEmpty()) return inc.dungeonOrigin.offset(c.touched().get(0).pos());
            if (!c.blocks().isEmpty()) return inc.dungeonOrigin.offset(c.blocks().get(0).pos());
            if (!c.power().isEmpty()) return inc.dungeonOrigin.offset(c.power().get(0).pos());
        }
        DungeonDefinition def = def(inc);
        return inc.dungeonOrigin.offset(def == null ? BlockPos.ZERO : def.heart());
    }

    // ------------------------------------------------------------------ secrets

    static void tickSecrets(MinecraftServer server, ServerLevel rift, Incursion inc, DungeonDefinition def, List<ServerPlayer> alive) {
        for (Secret s : def.secrets()) {
            if (inc.foundSecrets.contains(s.id())) continue;
            for (ServerPlayer p : alive) {
                // By the body, not the feet's block: on a carpet or mud the feet sit just under the box.
                BlockPos lo = inc.dungeonOrigin.offset(s.min()), hi = inc.dungeonOrigin.offset(s.max());
                AABB box = new AABB(Math.min(lo.getX(), hi.getX()), Math.min(lo.getY(), hi.getY()) - 0.5, Math.min(lo.getZ(), hi.getZ()),
                        Math.max(lo.getX(), hi.getX()) + 1, Math.max(lo.getY(), hi.getY()) + 1, Math.max(lo.getZ(), hi.getZ()) + 1);
                if (!p.getBoundingBox().intersects(box)) continue;
                inc.foundSecrets.add(s.id());
                Component msg = Component.literal("Secret found! (" + inc.foundSecrets.size() + " of " + def.secrets().size() + ")")
                        .withStyle(ChatFormatting.LIGHT_PURPLE);
                for (ServerPlayer m : IncursionManager.runMembers(server, inc)) {
                    m.sendSystemMessage(msg);
                    s.message().ifPresent(t -> m.sendSystemMessage(Component.literal(t).withStyle(ChatFormatting.ITALIC, ChatFormatting.GRAY)));
                    m.playNotifySound(SoundEvents.AMETHYST_BLOCK_CHIME, SoundSource.PLAYERS, 1.0F, 1.0F);
                    m.playNotifySound(SoundEvents.PLAYER_LEVELUP, SoundSource.PLAYERS, 0.5F, 1.8F);
                }
                rift.sendParticles(ParticleTypes.HAPPY_VILLAGER, p.getX(), p.getY() + 1, p.getZ(), 12, 0.5, 0.6, 0.5, 0.02);
                IncursionManager.data(server).setDirty();
                break;
            }
        }
    }

    // ------------------------------------------------------------------ touches and breakables

    /** The open dungeon whose plot holds this rift position, if any. */
    @Nullable
    static Incursion dungeonAt(ServerLevel rift, BlockPos pos) {
        for (Incursion inc : IncursionManager.data(rift.getServer()).incursions) {
            if (inc.phase != Phase.DUNGEON_OPEN || inc.dungeonOrigin == null || inc.dungeonSize == null) continue;
            BlockPos rel = pos.subtract(inc.dungeonOrigin);
            if (rel.getX() >= 0 && rel.getY() >= 0 && rel.getZ() >= 0 && rel.getX() < inc.dungeonSize.getX()
                    && rel.getY() < inc.dungeonSize.getY() && rel.getZ() < inc.dungeonSize.getZ()) {
                return inc;
            }
        }
        return null;
    }

    /** A player used (right-clicked) a block in the rift. */
    public static void onUse(ServerLevel rift, BlockPos pos) {
        Incursion inc = dungeonAt(rift, pos);
        if (inc != null) inc.live.touched.put(pos.subtract(inc.dungeonOrigin).immutable(), rift.getGameTime());
    }

    /**
     * A player swung at, or shot, a block in the rift (pots are handled first by {@link DungeonPots}).
     * Records the touch and chips spawners and breakable blocks. {@code weight}: 1 for a swing, 2 for an arrow.
     */
    public static void onStrike(ServerLevel rift, BlockPos pos, @Nullable Player player, int weight) {
        Incursion inc = dungeonAt(rift, pos);
        if (inc == null) return;
        BlockPos rel = pos.subtract(inc.dungeonOrigin).immutable();
        inc.live.touched.put(rel, rift.getGameTime());
        BlockState state = rift.getBlockState(pos);
        if (state.is(Blocks.SPAWNER)) {
            String key = "spawner@" + rel.toShortString();
            int hits = inc.live.breakHits.merge(key, weight, Integer::sum);
            if (hits >= SPAWNER_HITS) {
                inc.live.breakHits.remove(key);
                shatter(rift, pos, state, rel.hashCode());
                rift.playSound(null, pos, SoundEvents.ZOMBIE_BREAK_WOODEN_DOOR, SoundSource.BLOCKS, 1.0F, 0.7F);
                net.minecraft.world.entity.ExperienceOrb.award(rift, net.minecraft.world.phys.Vec3.atCenterOf(pos), 15);
            } else {
                rift.destroyBlockProgress(rel.hashCode(), pos, hits * 10 / SPAWNER_HITS - 1);
                rift.playSound(null, pos, SoundEvents.ZOMBIE_ATTACK_IRON_DOOR, SoundSource.BLOCKS, 0.6F, 1.2F);
            }
            return;
        }
        DungeonDefinition def = def(inc);
        if (def == null) return;
        for (Breakable b : def.breakables()) {
            if (!b.cells().contains(rel) || inc.flags.contains("broken:" + b.id())) continue;
            int hits = inc.live.breakHits.merge(b.id(), weight, Integer::sum);
            if (hits >= b.hits()) {
                inc.live.breakHits.remove(b.id());
                inc.flags.add("broken:" + b.id());
                for (BlockPos c : b.cells()) {
                    BlockPos at = inc.dungeonOrigin.offset(c);
                    shatter(rift, at, rift.getBlockState(at), (b.id() + c).hashCode());
                }
                rift.playSound(null, pos, SoundEvents.GENERIC_EXPLODE.value(), SoundSource.BLOCKS, 0.5F, 1.3F);
                IncursionManager.data(rift.getServer()).setDirty();
            } else {
                int stage = Math.min(9, hits * 10 / b.hits());
                for (BlockPos c : b.cells()) rift.destroyBlockProgress((b.id() + c).hashCode(), inc.dungeonOrigin.offset(c), stage);
                rift.playSound(null, pos, state.getSoundType().getHitSound(), SoundSource.BLOCKS, 1.0F, 0.8F);
            }
            return;
        }
    }

    private static void shatter(ServerLevel rift, BlockPos pos, BlockState state, int progressId) {
        rift.destroyBlockProgress(progressId, pos, -1);
        if (state.isAir()) return;
        rift.levelEvent(2001, pos, Block.getId(state));
        rift.removeBlock(pos, false);
    }

    // ------------------------------------------------------------------ helpers

    @Nullable
    static DungeonDefinition def(Incursion inc) {
        return inc.dungeonId == null ? null : IncursionContent.dungeon(inc.dungeonId).orElse(null);
    }

    static void tell(MinecraftServer server, Incursion inc, Component msg) {
        for (ServerPlayer p : IncursionManager.runMembers(server, inc)) p.sendSystemMessage(msg);
    }

    static Optional<SoundEvent> sound(String id) {
        return BuiltInRegistries.SOUND_EVENT.getOptional(net.minecraft.resources.ResourceLocation.parse(id));
    }

    /** For tests: forget a dungeon's puzzle timers (not its saved progress). */
    public static void forgetLive(Incursion inc) {
        inc.live.clear();
    }

    /** For tests and commands: the flags set in this run. */
    public static Set<String> flags(Incursion inc) {
        return inc.flags;
    }
}
