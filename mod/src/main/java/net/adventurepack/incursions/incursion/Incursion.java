package net.adventurepack.incursions.incursion;

import java.util.HashSet;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import javax.annotation.Nullable;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.StringTag;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;

/** One active incursion: a rift in the world, its raid progress, and the dungeon it may hold open. */
public final class Incursion {
    public final int id;
    public final ResourceLocation raidId;
    public final ResourceKey<Level> dimension;
    /** Bottom-left corner of the portal frame. The frame spans +x 0..3, +y 0..4. */
    public final BlockPos origin;

    public Phase phase = Phase.WARNING;
    /** Ticks spent in the current phase. */
    public int phaseTicks;
    /** Ticks since the raid phase started (for the time limit). */
    public int raidTicks;
    public int waveIndex;
    /** Ticks until the current wave spawns; -1 once it has spawned. */
    public int waveDelay = -1;
    public final Set<UUID> mobs = new HashSet<>();
    /** Difficulty tier this rift opened at (see {@link Difficulty}). */
    public int tier;

    /**
     * Failed dungeon runs at this portal. Each adds {@code failedRunWaveBoost} tiers to the raid's waves
     * (never to the dungeon). See {@link #waveTier()}.
     */
    public int surge;
    /** Ground blocks corruption has replaced: {@code {pos, state}} compounds, restored when the rift is sealed. */
    public final ListTag corrupted = new ListTag();
    /** Game time each run member last died, for spotting a wipe; not saved. */
    public final java.util.Map<UUID, Long> downAt = new java.util.HashMap<>();

    /** Dungeon this rift opens when the raid is won; overrides the raid definition's when set. */
    @Nullable
    public ResourceLocation dungeonOverride;
    @Nullable
    public ResourceLocation dungeonId;
    @Nullable
    public BlockPos dungeonOrigin;
    @Nullable
    public BlockPos dungeonSize;
    public final Set<UUID> guardians = new HashSet<>();
    public final Set<UUID> playersInside = new HashSet<>();

    /** Dungeon mechanics progress (see {@link DungeonRuntime}); reset whenever a dungeon opens. */
    public final Set<String> clearedEncounters = new HashSet<>();
    public final Set<String> openedGates = new HashSet<>();
    /** Encounters fighting right now: id -> its living mobs, and the wave they belong to. */
    public final java.util.Map<String, Set<UUID>> encounterMobs = new java.util.HashMap<>();
    public final java.util.Map<String, Integer> encounterWave = new java.util.HashMap<>();
    /** Named switches set by dungeon actions and finished sequences (see {@link DungeonScript}). */
    public final Set<String> flags = new HashSet<>();
    /** Secrets found this run. */
    public final Set<String> foundSecrets = new HashSet<>();
    /** The boss of each encounter being fought, and the boss phase it has reached. */
    public final java.util.Map<String, UUID> encounterBoss = new java.util.HashMap<>();
    public final java.util.Map<String, Integer> bossPhase = new java.util.HashMap<>();
    /** Puzzle and boss timers and edges; not saved. */
    final DungeonState live = new DungeonState();
    /** Ticks an active encounter has had no living player inside; not saved. */
    final java.util.Map<String, Integer> encounterEmpty = new java.util.HashMap<>();
    /** Boss bars of active encounters; not saved. */
    final java.util.Map<String, ServerBossEvent> encounterBars = new java.util.HashMap<>();

    /** Boss bar; not saved. */
    @Nullable
    transient ServerBossEvent bossBar;

    public Incursion(int id, ResourceLocation raidId, ResourceKey<Level> dimension, BlockPos origin) {
        this.id = id;
        this.raidId = raidId;
        this.dimension = dimension;
        this.origin = origin.immutable();
    }

    /** Tier the raid's waves use: the opening tier plus the boost from failed runs. */
    public int waveTier() {
        return Math.min(Difficulty.MAX_TIER, tier + surge * net.adventurepack.incursions.IncursionsConfig.failedRunWaveBoost());
    }

    public boolean isActive() {
        return phase != Phase.CLOSED;
    }

    public BlockPos anchorA() {
        return origin;
    }

    public BlockPos anchorB() {
        return origin.offset(3, 0, 0);
    }

    public AABB portalBox() {
        return new AABB(origin.getX(), origin.getY(), origin.getZ(), origin.getX() + 4, origin.getY() + 5, origin.getZ() + 1);
    }

    public boolean portalContains(BlockPos pos) {
        return pos.getX() >= origin.getX() && pos.getX() <= origin.getX() + 3
                && pos.getY() >= origin.getY() && pos.getY() <= origin.getY() + 4
                && pos.getZ() == origin.getZ();
    }

    @Nullable
    public BlockPos heartPos(BlockPos relativeHeart) {
        return dungeonOrigin == null ? null : dungeonOrigin.offset(relativeHeart);
    }

    public CompoundTag save() {
        CompoundTag tag = new CompoundTag();
        tag.putInt("id", id);
        tag.putString("raid", raidId.toString());
        tag.putString("dimension", dimension.location().toString());
        tag.put("origin", NbtUtils.writeBlockPos(origin));
        tag.putString("phase", phase.name());
        tag.putInt("phaseTicks", phaseTicks);
        tag.putInt("raidTicks", raidTicks);
        tag.putInt("waveIndex", waveIndex);
        tag.putInt("waveDelay", waveDelay);
        tag.put("mobs", writeUuids(mobs));
        tag.putInt("tier", tier);
        tag.putInt("surge", surge);
        if (!corrupted.isEmpty()) tag.put("corrupted", corrupted.copy());
        if (dungeonOverride != null) tag.putString("dungeonOverride", dungeonOverride.toString());
        if (dungeonId != null) tag.putString("dungeon", dungeonId.toString());
        if (dungeonOrigin != null) tag.put("dungeonOrigin", NbtUtils.writeBlockPos(dungeonOrigin));
        if (dungeonSize != null) tag.put("dungeonSize", NbtUtils.writeBlockPos(dungeonSize));
        tag.put("guardians", writeUuids(guardians));
        tag.put("players", writeUuids(playersInside));
        tag.put("clearedEncounters", writeStrings(clearedEncounters));
        tag.put("openedGates", writeStrings(openedGates));
        tag.put("flags", writeStrings(flags));
        tag.put("foundSecrets", writeStrings(foundSecrets));
        CompoundTag active = new CompoundTag();
        encounterMobs.forEach((id, mobs) -> {
            CompoundTag e = new CompoundTag();
            e.put("mobs", writeUuids(mobs));
            e.putInt("wave", encounterWave.getOrDefault(id, 0));
            UUID boss = encounterBoss.get(id);
            if (boss != null) e.putString("boss", boss.toString());
            e.putInt("bossPhase", bossPhase.getOrDefault(id, 0));
            active.put(id, e);
        });
        tag.put("activeEncounters", active);
        return tag;
    }

    public static Optional<Incursion> load(CompoundTag tag) {
        ResourceLocation raid = ResourceLocation.tryParse(tag.getString("raid"));
        ResourceLocation dim = ResourceLocation.tryParse(tag.getString("dimension"));
        Optional<BlockPos> origin = NbtUtils.readBlockPos(tag, "origin");
        if (raid == null || dim == null || origin.isEmpty()) {
            return Optional.empty();
        }
        Incursion inc = new Incursion(tag.getInt("id"), raid, ResourceKey.create(Registries.DIMENSION, dim), origin.get());
        try {
            inc.phase = Phase.valueOf(tag.getString("phase"));
        } catch (IllegalArgumentException e) {
            inc.phase = Phase.WARNING;
        }
        inc.phaseTicks = tag.getInt("phaseTicks");
        inc.raidTicks = tag.getInt("raidTicks");
        inc.waveIndex = tag.getInt("waveIndex");
        inc.waveDelay = tag.getInt("waveDelay");
        readUuids(tag.getList("mobs", Tag.TAG_STRING), inc.mobs);
        inc.tier = tag.getInt("tier");
        inc.surge = tag.getInt("surge");
        inc.corrupted.addAll(tag.getList("corrupted", Tag.TAG_COMPOUND));
        if (tag.contains("dungeonOverride")) inc.dungeonOverride = ResourceLocation.tryParse(tag.getString("dungeonOverride"));
        if (tag.contains("dungeon")) inc.dungeonId = ResourceLocation.tryParse(tag.getString("dungeon"));
        inc.dungeonOrigin = NbtUtils.readBlockPos(tag, "dungeonOrigin").orElse(null);
        inc.dungeonSize = NbtUtils.readBlockPos(tag, "dungeonSize").orElse(null);
        readUuids(tag.getList("guardians", Tag.TAG_STRING), inc.guardians);
        readUuids(tag.getList("players", Tag.TAG_STRING), inc.playersInside);
        readStrings(tag.getList("clearedEncounters", Tag.TAG_STRING), inc.clearedEncounters);
        readStrings(tag.getList("openedGates", Tag.TAG_STRING), inc.openedGates);
        readStrings(tag.getList("flags", Tag.TAG_STRING), inc.flags);
        readStrings(tag.getList("foundSecrets", Tag.TAG_STRING), inc.foundSecrets);
        CompoundTag active = tag.getCompound("activeEncounters");
        for (String id : active.getAllKeys()) {
            Set<UUID> mobs = new HashSet<>();
            readUuids(active.getCompound(id).getList("mobs", Tag.TAG_STRING), mobs);
            inc.encounterMobs.put(id, mobs);
            CompoundTag e = active.getCompound(id);
            inc.encounterWave.put(id, e.getInt("wave"));
            if (e.contains("boss")) {
                try {
                    inc.encounterBoss.put(id, UUID.fromString(e.getString("boss")));
                } catch (IllegalArgumentException ignored) {
                }
            }
            inc.bossPhase.put(id, e.getInt("bossPhase"));
        }
        return Optional.of(inc);
    }

    private static ListTag writeUuids(Set<UUID> uuids) {
        ListTag list = new ListTag();
        for (UUID u : uuids) list.add(StringTag.valueOf(u.toString()));
        return list;
    }

    private static ListTag writeStrings(Set<String> strings) {
        ListTag list = new ListTag();
        for (String s : strings) list.add(StringTag.valueOf(s));
        return list;
    }

    private static void readStrings(ListTag list, Set<String> into) {
        for (int i = 0; i < list.size(); i++) into.add(list.getString(i));
    }

    private static void readUuids(ListTag list, Set<UUID> into) {
        for (int i = 0; i < list.size(); i++) {
            try {
                into.add(UUID.fromString(list.getString(i)));
            } catch (IllegalArgumentException ignored) {
            }
        }
    }
}
