package net.adventurepack.incursions.incursion;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import javax.annotation.Nullable;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.IncursionsConfig;
import net.adventurepack.incursions.content.DungeonDefinition;
import net.adventurepack.incursions.content.IncursionContent;
import net.adventurepack.incursions.content.RaidDefinition;
import net.adventurepack.incursions.content.SpawnEntry;
import net.adventurepack.incursions.content.WaveDefinition;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetActionBarTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetSubtitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitleTextPacket;
import net.minecraft.network.protocol.game.ClientboundSetTitlesAnimationPacket;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.Clearable;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.level.storage.loot.LootParams;
import net.minecraft.world.level.storage.loot.LootTable;
import net.minecraft.world.level.storage.loot.parameters.LootContextParamSets;
import net.minecraft.world.level.storage.loot.parameters.LootContextParams;
import net.minecraft.world.phys.AABB;

/**
 * Runs every incursion: warning, raid waves, win or loss, the dungeon a won rift holds open, and
 * players going in and out of it. All state lives in {@link IncursionSavedData}.
 */
public final class IncursionManager {
    public static final ResourceKey<Level> RIFT = ResourceKey.create(Registries.DIMENSION, Incursions.id("rift"));
    /** Dungeon plots sit this far apart along x in the rift dimension. */
    public static final int PLOT_SPACING = 2048;
    public static final int PLOT_Y = 64;
    /** Players within this many blocks of a rift see its boss bar and announcements. */
    public static final int ANNOUNCE_RANGE = 160;

    static final String RETURN_KEY = "incursions_return";
    static final String COOLDOWN_KEY = "incursions_portal_cooldown";
    /** NeoForge copies only this sub-tag of a player's persistent data onto the new entity after a death. */
    static final String PERSISTED_TAG = "PlayerPersisted";

    private static final Map<UUID, Integer> PENDING_ENTRIES = new HashMap<>();
    private static final Set<UUID> PENDING_SEND_BACK = new HashSet<>();

    private IncursionManager() {}

    // ------------------------------------------------------------------ lookup

    public static IncursionSavedData data(MinecraftServer server) {
        return IncursionSavedData.get(server);
    }

    public static List<Incursion> active(MinecraftServer server) {
        return data(server).incursions.stream().filter(Incursion::isActive).toList();
    }

    public static Optional<Incursion> byId(MinecraftServer server, int id) {
        return data(server).incursions.stream().filter(i -> i.id == id && i.isActive()).findFirst();
    }

    /** The most recently started active incursion. */
    public static Optional<Incursion> latest(MinecraftServer server) {
        List<Incursion> list = active(server);
        return list.isEmpty() ? Optional.empty() : Optional.of(list.get(list.size() - 1));
    }

    /**
     * The rift dimension. NeoForge's GameTest server doesn't load datapack dimensions, so there (and
     * only there) dungeons use far-off plots of the overworld instead.
     */
    @Nullable
    public static ServerLevel riftLevel(MinecraftServer server) {
        ServerLevel rift = server.getLevel(RIFT);
        if (rift == null && net.neoforged.neoforge.gametest.GameTestHooks.isGametestServer()) {
            return server.overworld();
        }
        return rift;
    }

    public static boolean isRift(Level level) {
        return level instanceof ServerLevel sl && sl == riftLevel(sl.getServer());
    }

    // ------------------------------------------------------------------ starting

    /** Surface position at a column: the first free block above the ground. */
    public static BlockPos surface(ServerLevel level, BlockPos pos) {
        int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, pos.getX(), pos.getZ());
        return new BlockPos(pos.getX(), y, pos.getZ());
    }

    /**
     * The top solid or liquid block of a column, searched from 16 above to 32 below {@code refY}
     * (leaves and barriers ignored), or from the heightmap if there's none in that range.
     */
    public static BlockPos groundAt(ServerLevel level, int x, int z, int refY) {
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos(x, refY, z);
        for (int y = refY + 16; y >= refY - 32; y--) {
            p.setY(y);
            net.minecraft.world.level.block.state.BlockState state = level.getBlockState(p);
            if (state.is(Blocks.BARRIER) || state.is(net.minecraft.tags.BlockTags.LEAVES)) continue;
            if (state.blocksMotion() || !state.getFluidState().isEmpty()) {
                if (y == refY + 16) break; // started inside terrain (e.g. under a hill): use the real surface
                return p.immutable();
            }
        }
        return new BlockPos(x, level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z) - 1, z);
    }

    /** True if a mob can stand at {@code feet}: two blocks with nothing solid or wet, on ground that isn't a tree. */
    public static boolean hasRoomToStand(ServerLevel level, BlockPos feet) {
        BlockState below = level.getBlockState(feet.below());
        if (isTree(below)) return false;
        for (int dy = 0; dy < 2; dy++) {
            BlockPos p = feet.above(dy);
            BlockState state = level.getBlockState(p);
            if (!state.getCollisionShape(level, p).isEmpty() || !state.getFluidState().isEmpty() || state.is(BlockTags.LEAVES)) return false;
        }
        return true;
    }

    /** True if the column's ground near {@code refY} is solid, not water or lava. */
    public static boolean isDryLand(ServerLevel level, int x, int z, int refY) {
        return level.getFluidState(groundAt(level, x, z, refY)).isEmpty();
    }

    /**
     * How bad a spot is for a rift: water or lava around it, and uneven ground, within the raid's
     * fighting area (radius {@link #SITE_CHECK_RADIUS}). Lower is better; 0 is flat dry land.
     */
    public static int siteScore(ServerLevel level, BlockPos column, int refY) {
        BlockPos base = groundAt(level, column.getX(), column.getZ(), refY);
        int score = level.getFluidState(base).isEmpty() ? 0 : 1000;
        for (int dx = -SITE_CHECK_RADIUS; dx <= SITE_CHECK_RADIUS; dx += 2) {
            for (int dz = -SITE_CHECK_RADIUS; dz <= SITE_CHECK_RADIUS; dz += 2) {
                BlockPos g = groundAt(level, column.getX() + dx, column.getZ() + dz, base.getY());
                if (!level.getFluidState(g).isEmpty()) score += 25;
                int dy = Math.abs(g.getY() - base.getY());
                score += dy <= 1 ? 0 : dy * dy;
            }
        }
        return score;
    }

    public static final int SITE_CHECK_RADIUS = 8;

    /** Air, or wild plants a frame may replace (short grass, ferns, snow layers). Never fluids or leaves. */
    public static boolean isOpen(BlockState state) {
        if (state.isAir()) return true;
        return state.canBeReplaced() && state.getFluidState().isEmpty() && !state.is(BlockTags.LEAVES);
    }

    private static boolean isTree(BlockState state) {
        return state.is(BlockTags.LEAVES) || state.is(BlockTags.LOGS);
    }

    /** How far above the frame's top a rift looks for a tree canopy. */
    public static final int CANOPY_CHECK = 8;
    /** Other rifts closer than this make a site much worse. */
    public static final int RIFT_SPACING = 24;

    /**
     * True if a frame with its bottom-left corner at {@code origin} would replace nothing: every frame
     * block and the doorway on both sides is open, the four feet stand on solid ground that isn't a tree,
     * and no tree hangs over it.
     */
    public static boolean isClearSite(ServerLevel level, BlockPos origin) {
        return siteProblem(level, origin) == null;
    }

    /** Why a frame at {@code origin} isn't clear (see {@link #isClearSite}), or null if it is. */
    @Nullable
    public static String siteProblem(ServerLevel level, BlockPos origin) {
        if (!level.isInWorldBounds(origin) || !level.isInWorldBounds(origin.above(PortalStructure.HEIGHT + CANOPY_CHECK))) return "out of the world";
        for (int x = 0; x < PortalStructure.WIDTH; x++) {
            if (!level.hasChunkAt(origin.offset(x, 0, -1)) || !level.hasChunkAt(origin.offset(x, 0, 1))) return "chunk not loaded";
            BlockPos g = origin.offset(x, -1, 0);
            BlockState ground = level.getBlockState(g);
            if (!ground.isFaceSturdy(level, g, net.minecraft.core.Direction.UP) || !ground.getFluidState().isEmpty() || isTree(ground)) return "no solid ground: " + ground + " at " + g;
            for (int y = 0; y < PortalStructure.HEIGHT; y++) {
                BlockPos p = origin.offset(x, y, 0);
                BlockState state = level.getBlockState(p);
                if (!isOpen(state)) return state + " in the frame at " + p;
            }
            for (int y = PortalStructure.HEIGHT; y < PortalStructure.HEIGHT + CANOPY_CHECK; y++) {
                BlockPos p = origin.offset(x, y, 0);
                if (isTree(level.getBlockState(p))) return "tree overhead at " + p;
            }
        }
        // The doorway: room to walk up to the portal from either side.
        for (int x = 1; x < PortalStructure.WIDTH - 1; x++) {
            for (int y = 1; y < PortalStructure.HEIGHT - 1; y++) {
                for (int dz = -1; dz <= 1; dz += 2) {
                    BlockPos p = origin.offset(x, y, dz);
                    BlockState state = level.getBlockState(p);
                    if (!isOpen(state)) return state + " in the doorway at " + p;
                }
            }
        }
        return null;
    }

    /** Trees around a site: leaves and logs in a box a few blocks around the frame. */
    public static int treeClutter(ServerLevel level, BlockPos origin) {
        int n = 0;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int dx = -3; dx <= PortalStructure.WIDTH + 2; dx++) {
            for (int dz = -3; dz <= 3; dz++) {
                for (int dy = 0; dy <= 8; dy++) {
                    p.set(origin.getX() + dx, origin.getY() + dy, origin.getZ() + dz);
                    if (isTree(level.getBlockState(p))) n++;
                }
            }
        }
        return n;
    }

    /** True if another rift's frame (open or closed) stands within {@link #RIFT_SPACING} blocks. */
    public static boolean nearOtherRift(ServerLevel level, BlockPos origin) {
        for (Incursion other : data(level.getServer()).incursions) {
            if (other.isActive() && other.dimension.equals(level.dimension())
                    && other.origin.distSqr(new BlockPos(origin.getX(), other.origin.getY(), origin.getZ())) < RIFT_SPACING * RIFT_SPACING) {
                return true;
            }
        }
        return false;
    }

    /**
     * The best clear spot (see {@link #isClearSite}) {@code minDist} to {@code maxDist} blocks from
     * {@code around}: flat, dry, away from trees and from other rifts. Looks further out, in two more
     * 24-block rings, if nothing nearby is clear. Null if there is no clear spot at all; a rift never
     * replaces blocks to make room.
     */
    @Nullable
    public static BlockPos findRiftSite(ServerLevel level, BlockPos around, int minDist, int maxDist) {
        RandomSource random = level.getRandom();
        for (int ring = 0; ring < 3; ring++) {
            int lo = ring == 0 ? minDist : maxDist + (ring - 1) * 24;
            int hi = ring == 0 ? maxDist : maxDist + ring * 24;
            BlockPos best = null;
            int bestScore = Integer.MAX_VALUE;
            for (int i = 0; i < 64 && bestScore > 0; i++) {
                double angle = random.nextDouble() * Math.PI * 2;
                double dist = lo + random.nextDouble() * Math.max(0, hi - lo);
                int x = Mth.floor(around.getX() + Math.cos(angle) * dist);
                int z = Mth.floor(around.getZ() + Math.sin(angle) * dist);
                if (!level.hasChunkAt(new BlockPos(x, around.getY(), z))) continue;
                BlockPos origin = groundAt(level, x, z, around.getY()).above();
                if (!isClearSite(level, origin)) continue;
                int score = siteScore(level, origin, around.getY()) + 10 * treeClutter(level, origin)
                        + (nearOtherRift(level, origin) ? 500 : 0);
                if (score < bestScore) {
                    bestScore = score;
                    best = origin;
                }
            }
            if (best != null) return best;
        }
        return null;
    }

    /** A clear, flat, dry spot 16 to 40 blocks from the player (up to 88 if it has to), or null. */
    @Nullable
    public static BlockPos nearPlayer(ServerPlayer player) {
        return findRiftSite(player.serverLevel(), player.blockPosition(), 16, 40);
    }

    /**
     * Opens a rift for {@code raidId}. With {@code exact} the frame's bottom-left corner goes exactly at
     * {@code pos}; otherwise at the best clear spot near it (or exactly at {@code pos} if nothing near is clear).
     */
    public static Incursion start(ServerLevel level, ResourceLocation raidId, BlockPos pos, boolean exact) {
        RaidDefinition def = IncursionContent.raid(raidId)
                .orElseThrow(() -> new IllegalArgumentException("Unknown raid " + raidId));
        BlockPos origin = pos;
        if (!exact) {
            BlockPos site = findRiftSite(level, pos, 0, 12);
            if (site != null) origin = site;
            else Incursions.LOGGER.warn("Incursions: no clear rift site near {}; opening exactly there", pos);
        }
        IncursionSavedData data = data(level.getServer());
        Incursion inc = new Incursion(data.nextId++, raidId, level.dimension(), origin);
        inc.tier = data.schedule.tier;
        data.incursions.add(inc);
        data.setDirty();

        PortalStructure.buildFrame(level, origin);
        inc.phase = Phase.WARNING;
        inc.phaseTicks = 0;
        Incursions.LOGGER.info("Incursions: #{} {} opening at {} in {}", inc.id, raidId, origin, level.dimension().location());

        alarm(level, origin);
        Component title = Component.literal(def.warningTitle().orElse("A rift is tearing open")).withStyle(ChatFormatting.DARK_PURPLE);
        Component sub = Component.literal(def.name()).withStyle(ChatFormatting.LIGHT_PURPLE);
        for (ServerPlayer p : playersNear(level, origin)) {
            title(p, title, sub);
        }
        StoryHooks.riftOpening(level, inc);
        broadcast(level.getServer(), Component.literal("A rift is tearing open near " + origin.getX() + ", " + origin.getY() + ", " + origin.getZ() + ".")
                .withStyle(ChatFormatting.LIGHT_PURPLE));
        IncursionEvent.post(new IncursionEvent.Started(level.getServer(), inc));
        if (countdownSeconds(def) == 0) {
            startRaid(level, inc, def);
        }
        return inc;
    }

    // ------------------------------------------------------------------ ticking

    public static void tick(MinecraftServer server) {
        processPending(server);
        IncursionScheduler.tick(server);
        IncursionSavedData data = data(server);
        if (!data.incursions.isEmpty()) {
            for (Incursion inc : new ArrayList<>(data.incursions)) {
                ServerLevel level = server.getLevel(inc.dimension);
                if (level != null && inc.isActive()) {
                    tickIncursion(level, inc);
                }
            }
            data.incursions.removeIf(i -> !i.isActive());
            data.setDirty();
        }
        if (server.getTickCount() % 40 == 0) {
            checkPlayersOutsideRift(server);
        }
        if (server.getTickCount() % 20 == 0) {
            net.adventurepack.incursions.network.IncursionNetwork.syncMusic(server);
        }
    }

    public static void tickIncursion(ServerLevel level, Incursion inc) {
        RaidDefinition def = IncursionContent.raid(inc.raidId).orElse(null);
        inc.phaseTicks++;
        switch (inc.phase) {
            case WARNING -> {
                if (def == null) return; // content missing (bad reload?): pause rather than lose state
                int total = Math.max(1, countdownSeconds(def) * 20);
                int left = Math.max(0, total - inc.phaseTicks);
                syncBar(level, inc, Component.literal(def.name() + ": rift opening in " + (left + 19) / 20 + "s"),
                        1.0F - (float) inc.phaseTicks / total, BossEvent.BossBarColor.PURPLE);
                if (inc.phaseTicks % 10 == 0) {
                    level.sendParticles(ParticleTypes.PORTAL, inc.origin.getX() + 2.0, inc.origin.getY() + 2.5, inc.origin.getZ() + 0.5,
                            40, 1.2, 1.8, 0.4, 0.6);
                }
                if (left == 200 && total > 400) {
                    // Ten seconds to go.
                    for (ServerPlayer p : playersNear(level, inc.origin)) {
                        p.playNotifySound(SoundEvents.BELL_BLOCK, SoundSource.HOSTILE, 1.0F, 0.6F);
                        p.connection.send(new ClientboundSetActionBarTextPacket(
                                Component.literal("The rift opens in 10 seconds!").withStyle(ChatFormatting.RED)));
                    }
                }
                if (inc.phaseTicks >= total) {
                    startRaid(level, inc, def);
                }
            }
            case RAID -> {
                if (def == null) return;
                tickRaid(level, inc, def);
            }
            case DORMANT -> {
                if (def == null) return;
                int total = Math.max(1, def.retrySeconds() * 20);
                syncBar(level, inc, Component.literal(def.name() + ": the rift gathers strength"),
                        (float) inc.phaseTicks / total, BossEvent.BossBarColor.RED);
                if (inc.phaseTicks >= total) {
                    inc.phase = Phase.WARNING;
                    inc.phaseTicks = 0;
                    alarm(level, inc.origin);
                    for (ServerPlayer p : playersNear(level, inc.origin)) {
                        title(p, Component.literal("The rift surges again").withStyle(ChatFormatting.DARK_PURPLE),
                                Component.literal(def.name()).withStyle(ChatFormatting.LIGHT_PURPLE));
                    }
                    if (countdownSeconds(def) == 0) startRaid(level, inc, def);
                }
            }
            case DUNGEON_OPEN -> {
                if (inc.phaseTicks % 20 == 0) {
                    level.sendParticles(ParticleTypes.REVERSE_PORTAL, inc.origin.getX() + 2.0, inc.origin.getY() + 2.5, inc.origin.getZ() + 0.5,
                            20, 0.8, 1.2, 0.3, 0.05);
                }
                if (inc.phaseTicks % 10 == 0 && runWiped(level.getServer(), inc)) {
                    failRun(level.getServer(), inc);
                } else {
                    DungeonRuntime.tickFast(level.getServer(), inc);
                    if (inc.phaseTicks % DungeonRuntime.INTERVAL == 0) DungeonRuntime.tick(level.getServer(), inc);
                }
            }
            case LINGERING -> {
                if (!level.isLoaded(inc.origin)) return; // don't load chunks just for effects
                if (inc.phaseTicks % 40 == 0) {
                    level.sendParticles(ParticleTypes.SMOKE, inc.origin.getX() + 2.0, inc.origin.getY() + 2.5, inc.origin.getZ() + 0.5,
                            12, 0.8, 1.2, 0.3, 0.01);
                }
                if (inc.phaseTicks % CORRUPTION_INTERVAL == 0) {
                    spreadCorruption(level, inc, 2);
                }
            }
            case CLOSED -> {
            }
        }
    }

    /** Seconds from a rift appearing to its raid starting: the config override, or the raid's own. */
    public static int countdownSeconds(RaidDefinition def) {
        int override = IncursionsConfig.countdownSeconds();
        return override >= 0 ? override : def.warningSeconds();
    }

    /** Seconds before wave {@code index} spawns. The config override covers every wave after the first. */
    public static int waveDelaySeconds(RaidDefinition def, int index) {
        int override = IncursionsConfig.waveDelaySeconds();
        return index > 0 && override >= 0 ? override : def.waves().get(index).delaySeconds();
    }

    private static void startRaid(ServerLevel level, Incursion inc, RaidDefinition def) {
        PortalStructure.light(level, inc.origin);
        inc.phase = Phase.RAID;
        inc.phaseTicks = 0;
        inc.raidTicks = 0;
        inc.waveIndex = 0;
        inc.mobs.clear();
        if (def.waves().isEmpty()) {
            win(level, inc, def);
            return;
        }
        inc.waveDelay = Math.max(1, def.waves().get(0).delaySeconds() * 20);
        level.playSound(null, inc.origin, SoundEvents.END_PORTAL_SPAWN, SoundSource.HOSTILE, 1.0F, 0.8F);
        for (ServerPlayer p : playersNear(level, inc.origin)) {
            p.playNotifySound(SoundEvents.END_PORTAL_SPAWN, SoundSource.HOSTILE, 0.8F, 0.8F);
        }
        for (ServerPlayer p : playersNear(level, inc.origin)) {
            title(p, Component.literal("The rift tears open!").withStyle(ChatFormatting.DARK_RED),
                    Component.literal("Hold the line").withStyle(ChatFormatting.RED));
        }
    }

    private static void tickRaid(ServerLevel level, Incursion inc, RaidDefinition def) {
        inc.raidTicks++;
        int waves = def.waves().size();
        if (inc.waveIndex >= waves) {
            win(level, inc, def);
            return;
        }
        if (inc.waveDelay > 0) {
            inc.waveDelay--;
            if (inc.waveDelay == 0) {
                WaveDefinition wave = def.waves().get(inc.waveIndex);
                spawnWave(level, inc, def, wave);
                inc.waveDelay = -1;
                Component waveTitle = Component.literal(wave.title().orElse("Wave " + (inc.waveIndex + 1) + " of " + waves))
                        .withStyle(ChatFormatting.RED);
                for (ServerPlayer p : playersNear(level, inc.origin)) {
                    p.connection.send(new ClientboundSetActionBarTextPacket(waveTitle));
                }
            }
        } else if (inc.raidTicks % 10 == 0) {
            pruneDead(level, inc.mobs);
            if (inc.mobs.isEmpty()) {
                inc.waveIndex++;
                if (inc.waveIndex >= waves) {
                    win(level, inc, def);
                    return;
                }
                inc.waveDelay = Math.max(1, waveDelaySeconds(def, inc.waveIndex) * 20);
                Component msg = Component.literal("Wave cleared. The rift stirs...").withStyle(ChatFormatting.GOLD);
                for (ServerPlayer p : playersNear(level, inc.origin)) {
                    p.connection.send(new ClientboundSetActionBarTextPacket(msg));
                }
            }
        }
        if (inc.raidTicks % 20 == 0 && level.isLoaded(inc.anchorA()) && level.isLoaded(inc.anchorB())
                && PortalStructure.anchorsBroken(level, inc)) {
            broadcast(level.getServer(), Component.literal("Both anchors shattered: the rift falters!").withStyle(ChatFormatting.GOLD));
            win(level, inc, def);
            return;
        }
        int limit = def.timeLimitSeconds() * 20;
        if (limit > 0 && inc.raidTicks >= limit) {
            lose(level, inc, def);
            return;
        }
        String status = inc.waveDelay > 0
                ? "next wave in " + (inc.waveDelay + 19) / 20 + "s"
                : inc.mobs.size() + " left";
        float progress = limit > 0 ? 1.0F - (float) inc.raidTicks / limit : 1.0F;
        syncBar(level, inc, Component.literal(def.name() + ": wave " + Math.min(inc.waveIndex + 1, waves) + "/" + waves + ", " + status),
                progress, BossEvent.BossBarColor.RED);
    }

    private static void spawnWave(ServerLevel level, Incursion inc, RaidDefinition def, WaveDefinition wave) {
        int players = level.getServer().getPlayerCount();
        RandomSource random = level.getRandom();
        double cx = inc.origin.getX() + 2.0;
        double cz = inc.origin.getZ() + 0.5;
        int radius = def.spawnRadius();
        for (SpawnEntry entry : wave.spawns()) {
            int n = Difficulty.count(entry.countFor(players), inc.waveTier());
            for (int i = 0; i < n; i++) {
                // Fallback: just in front of the rift.
                int bx = inc.origin.getX() + 2;
                int bz = inc.origin.getZ() + 2;
                for (int attempt = 0; attempt < 24; attempt++) {
                    double angle = random.nextDouble() * Math.PI * 2;
                    double r = radius * (0.4 + 0.6 * random.nextDouble());
                    double x = cx + Math.cos(angle) * r;
                    double z = cz + Math.sin(angle) * r;
                    if (Math.abs(x - cx) <= 2.5 && Math.abs(z - cz) <= 1.5) continue; // inside the frame
                    int tx = Mth.floor(x);
                    int tz = Mth.floor(z);
                    BlockPos ground = groundAt(level, tx, tz, inc.origin.getY());
                    if (Math.abs(ground.getY() + 1 - inc.origin.getY()) > 8 || !level.getFluidState(ground).isEmpty()) continue;
                    if (!hasRoomToStand(level, ground.above())) continue; // not inside fences, walls or a tree
                    bx = tx;
                    bz = tz;
                    break;
                }
                int y = groundAt(level, bx, bz, inc.origin.getY()).getY() + 1;
                if (Math.abs(y - inc.origin.getY()) > 16) y = inc.origin.getY();
                Entity e = IncursionMobs.spawn(level, entry, bx + 0.5, y, bz + 0.5, IncursionMobs.RAID_TAG, inc.id, Difficulty.health(inc.waveTier()));
                if (e != null) {
                    inc.mobs.add(e.getUUID());
                    level.sendParticles(ParticleTypes.REVERSE_PORTAL, e.getX(), e.getY() + 1, e.getZ(), 20, 0.3, 0.6, 0.3, 0.05);
                }
            }
        }
    }

    private static void pruneDead(ServerLevel level, Set<UUID> uuids) {
        uuids.removeIf(u -> {
            Entity e = level.getEntity(u);
            return e == null || !e.isAlive();
        });
    }

    private static void discardAll(@Nullable ServerLevel level, Set<UUID> uuids) {
        if (level != null) {
            for (UUID u : uuids) {
                Entity e = level.getEntity(u);
                if (e != null) {
                    level.sendParticles(ParticleTypes.REVERSE_PORTAL, e.getX(), e.getY() + 1, e.getZ(), 15, 0.3, 0.6, 0.3, 0.05);
                    e.discard();
                }
            }
        }
        uuids.clear();
    }

    // ------------------------------------------------------------------ outcomes

    private static void win(ServerLevel level, Incursion inc, RaidDefinition def) {
        discardAll(level, inc.mobs);
        IncursionSavedData data = data(level.getServer());
        data.cleared++;
        data.setDirty();
        for (ServerPlayer p : playersNear(level, inc.origin)) {
            title(p, Component.literal(def.victoryTitle().orElse("The rift falters")).withStyle(ChatFormatting.GOLD),
                    Component.literal(def.name()).withStyle(ChatFormatting.YELLOW));
        }
        for (ServerPlayer p : playersNear(level, inc.origin)) {
            net.adventurepack.incursions.network.IncursionNetwork.cue(p, net.adventurepack.incursions.network.MusicCuePayload.VICTORY);
        }
        StoryHooks.raidWon(level, inc);
        IncursionEvent.post(new IncursionEvent.RaidWon(level.getServer(), inc));
        ResourceLocation dungeon = inc.dungeonOverride != null ? inc.dungeonOverride : def.dungeon().orElse(null);
        if (dungeon == null && def.scheduleWeight() > 0) {
            // A random rift sometimes holds open into a loot dungeon. Remembered on the rift, so a failed
            // run reopens into the same dungeon.
            dungeon = IncursionScheduler.pickLootDungeon(IncursionContent.dungeons(), inc.tier,
                    net.adventurepack.incursions.IncursionsConfig.lootDungeonChance(), level.getRandom(),
                    data.recentDungeonIds()).orElse(null);
            if (dungeon != null) {
                inc.dungeonOverride = dungeon;
                Incursions.LOGGER.info("Incursions: #{} rolled loot dungeon {}", inc.id, dungeon);
            }
        }
        if (dungeon != null && openDungeon(level, inc, dungeon)) {
            return;
        }
        collapse(level, inc);
        IncursionEvent.post(new IncursionEvent.Sealed(level.getServer(), inc));
    }

    private static void lose(ServerLevel level, Incursion inc, RaidDefinition def) {
        discardAll(level, inc.mobs);
        IncursionSavedData data = data(level.getServer());
        data.lost++;
        data.setDirty();
        inc.phase = Phase.DORMANT;
        inc.phaseTicks = 0;
        int minutes = Math.max(1, (def.retrySeconds() + 59) / 60);
        broadcast(level.getServer(), Component.literal("The rift holds. It will surge again in about " + minutes + " minute(s).")
                .withStyle(ChatFormatting.RED));
        for (ServerPlayer p : playersNear(level, inc.origin)) {
            net.adventurepack.incursions.network.IncursionNetwork.cue(p, net.adventurepack.incursions.network.MusicCuePayload.DEFEAT);
        }
        IncursionEvent.post(new IncursionEvent.RaidLost(level.getServer(), inc));
    }

    /** Removes the rift from the world and marks the incursion finished. */
    private static void collapse(ServerLevel level, Incursion inc) {
        discardAll(level, inc.mobs);
        restoreCorruption(level, inc);
        PortalStructure.remove(level, inc.origin);
        removeBar(inc);
        level.playSound(null, inc.origin, SoundEvents.BEACON_DEACTIVATE, SoundSource.HOSTILE, 1.5F, 0.5F);
        level.sendParticles(ParticleTypes.REVERSE_PORTAL, inc.origin.getX() + 2.0, inc.origin.getY() + 2.5, inc.origin.getZ() + 0.5,
                120, 1.5, 2.0, 0.5, 0.2);
        inc.phase = Phase.CLOSED;
        Incursions.LOGGER.info("Incursions: #{} closed", inc.id);
    }

    /** Places the dungeon in a fresh plot of the rift dimension and spawns its guardians. */
    public static boolean openDungeon(ServerLevel level, Incursion inc, ResourceLocation dungeonId) {
        MinecraftServer server = level.getServer();
        DungeonDefinition def = IncursionContent.dungeon(dungeonId).orElse(null);
        if (def == null) {
            Incursions.LOGGER.error("Incursions: #{} wants unknown dungeon {}", inc.id, dungeonId);
            return false;
        }
        ServerLevel rift = riftLevel(server);
        if (rift == null) {
            Incursions.LOGGER.error("Incursions: rift dimension {} is missing", RIFT.location());
            return false;
        }
        StructureTemplate template = rift.getStructureManager().get(def.structure()).orElse(null);
        if (template == null) {
            Incursions.LOGGER.error("Incursions: dungeon {} structure {} is missing", dungeonId, def.structure());
            return false;
        }
        IncursionSavedData data = data(server);
        int plot = data.nextPlot++;
        data.setDirty();
        BlockPos plotOrigin = new BlockPos(plot * PLOT_SPACING, PLOT_Y, 0);
        DungeonRuntime.reset(server, inc);
        template.placeInWorld(rift, plotOrigin, plotOrigin, new StructurePlaceSettings(), rift.getRandom(), Block.UPDATE_CLIENTS);
        Vec3i size = template.getSize();

        if (!dungeonId.equals(inc.dungeonId)) data.noteDungeonOpened(dungeonId);   // a failed run reopening isn't a new opening
        inc.dungeonId = dungeonId;
        inc.dungeonOrigin = plotOrigin;
        inc.dungeonSize = new BlockPos(size);
        inc.guardians.clear();
        int players = server.getPlayerCount();
        for (DungeonDefinition.Guardian g : def.guardians()) {
            BlockPos at = plotOrigin.offset(g.pos());
            int n = Difficulty.count(g.mob().countFor(players), inc.tier);
            for (int i = 0; i < n; i++) {
                Entity e = IncursionMobs.spawn(rift, g.mob(), at.getX() + 0.5, at.getY(), at.getZ() + 0.5, IncursionMobs.GUARDIAN_TAG, inc.id,
                        Difficulty.health(inc.tier));
                if (e != null) inc.guardians.add(e.getUUID());
            }
        }
        inc.phase = Phase.DUNGEON_OPEN;
        inc.phaseTicks = 0;
        removeBar(inc);
        PortalStructure.light(level, inc.origin);
        broadcast(server, Component.literal("The rift holds open. Step through and silence its heart to close it.")
                .withStyle(ChatFormatting.LIGHT_PURPLE));
        Incursions.LOGGER.info("Incursions: #{} opened dungeon {} at plot {} ({})", inc.id, dungeonId, plot, plotOrigin);
        return true;
    }

    /**
     * Ends an incursion now. {@code win}: counts as beaten (opens its dungeon, or finishes the dungeon
     * with rewards). {@code lose}: the raid is lost and the rift goes dormant, or a dungeon run fails
     * and the portal closes until the next raid. {@code cancel}: removes it entirely, sends players
     * home, no rewards.
     */
    public static void forceEnd(MinecraftServer server, Incursion inc, String outcome) {
        ServerLevel level = server.getLevel(inc.dimension);
        if (level == null) {
            inc.phase = Phase.CLOSED;
            return;
        }
        RaidDefinition def = IncursionContent.raid(inc.raidId).orElse(null);
        switch (outcome) {
            case "win" -> {
                if (inc.phase == Phase.DUNGEON_OPEN) completeDungeon(server, inc, true);
                else if (def != null) win(level, inc, def);
                else collapse(level, inc);
            }
            case "lose" -> {
                if ((inc.phase == Phase.RAID || inc.phase == Phase.WARNING) && def != null) {
                    PortalStructure.light(level, inc.origin);
                    lose(level, inc, def);
                } else if (inc.phase == Phase.DUNGEON_OPEN) {
                    failRun(server, inc);
                } else if (inc.phase != Phase.LINGERING && inc.phase != Phase.DORMANT) {
                    cancel(server, inc);
                }
            }
            default -> cancel(server, inc);
        }
    }

    private static void cancel(MinecraftServer server, Incursion inc) {
        evictPlayers(server, inc);
        wipePlot(server, inc);
        ServerLevel level = server.getLevel(inc.dimension);
        if (level != null) collapse(level, inc);
        else inc.phase = Phase.CLOSED;
    }

    // ------------------------------------------------------------------ dungeon runs

    public static void onPlayerInPortal(ServerLevel level, BlockPos pos, ServerPlayer player) {
        CompoundTag pd = runData(player);
        if (pd.contains(RETURN_KEY) || pd.getLong(COOLDOWN_KEY) > level.getServer().overworld().getGameTime()) {
            return;
        }
        for (Incursion inc : data(level.getServer()).incursions) {
            if (inc.phase == Phase.DUNGEON_OPEN && inc.dimension.equals(level.dimension()) && inc.portalContains(pos)) {
                PENDING_ENTRIES.put(player.getUUID(), inc.id);
                return;
            }
        }
    }

    private static void processPending(MinecraftServer server) {
        if (!PENDING_ENTRIES.isEmpty()) {
            Map<UUID, Integer> entries = new HashMap<>(PENDING_ENTRIES);
            PENDING_ENTRIES.clear();
            entries.forEach((uuid, id) -> {
                ServerPlayer p = server.getPlayerList().getPlayer(uuid);
                if (p != null && p.isAlive()) byId(server, id).ifPresent(inc -> enterDungeon(p, inc));
            });
        }
        if (!PENDING_SEND_BACK.isEmpty()) {
            Set<UUID> sendBack = new HashSet<>(PENDING_SEND_BACK);
            PENDING_SEND_BACK.clear();
            for (UUID uuid : sendBack) {
                ServerPlayer p = server.getPlayerList().getPlayer(uuid);
                if (p == null || !p.isAlive()) continue;
                Incursion inc = runOf(p).orElse(null);
                if (inc != null && inc.phase == Phase.DUNGEON_OPEN) teleportToEntry(p, inc);
                else clearReturn(p);
            }
        }
    }

    /** The incursion whose dungeon this player is currently in, according to their saved return data. */
    public static Optional<Incursion> runOf(ServerPlayer player) {
        CompoundTag ret = runData(player).getCompound(RETURN_KEY);
        if (ret.isEmpty()) return Optional.empty();
        return byId(player.getServer(), ret.getInt("incursion"));
    }

    public static boolean isInRun(ServerPlayer player) {
        return runData(player).contains(RETURN_KEY);
    }

    /**
     * Where a player's run bookkeeping lives. It has to sit under {@code PlayerPersisted}: everything
     * else in the persistent data is dropped when a player dies and respawns, which used to forget the
     * run (and the game mode to restore) and leave them stuck in adventure mode at their bed.
     * Data saved at the old top level by earlier versions is moved over.
     */
    static CompoundTag runData(ServerPlayer player) {
        CompoundTag pd = player.getPersistentData();
        if (!pd.contains(PERSISTED_TAG, net.minecraft.nbt.Tag.TAG_COMPOUND)) pd.put(PERSISTED_TAG, new CompoundTag());
        CompoundTag persisted = pd.getCompound(PERSISTED_TAG);
        for (String key : new String[] {RETURN_KEY, COOLDOWN_KEY}) {
            if (pd.contains(key)) {
                if (!persisted.contains(key)) persisted.put(key, pd.get(key));
                pd.remove(key);
            }
        }
        return persisted;
    }

    /** Sends a player into the incursion's dungeon in adventure mode. */
    public static boolean enterDungeon(ServerPlayer player, Incursion inc) {
        MinecraftServer server = player.getServer();
        if (inc.phase != Phase.DUNGEON_OPEN || inc.dungeonId == null || inc.dungeonOrigin == null || isInRun(player)) {
            return false;
        }
        DungeonDefinition def = IncursionContent.dungeon(inc.dungeonId).orElse(null);
        if (def == null || riftLevel(server) == null) return false;

        CompoundTag ret = new CompoundTag();
        ret.putInt("incursion", inc.id);
        ret.putString("dimension", inc.dimension.location().toString());
        ret.putDouble("x", inc.origin.getX() + 2.0);
        ret.putDouble("y", inc.origin.getY());
        ret.putDouble("z", inc.origin.getZ() + 2.5);
        GameType mode = player.gameMode.getGameModeForPlayer();
        // Nobody plays the overworld in adventure mode: walking in that way means an earlier run left
        // them there, so the way home should be survival, not adventure again.
        ret.putString("mode", (mode == GameType.ADVENTURE ? GameType.SURVIVAL : mode).getName());
        runData(player).put(RETURN_KEY, ret);
        if (mode == GameType.SURVIVAL) {
            player.setGameMode(GameType.ADVENTURE);
        }
        teleportToEntry(player, inc);
        inc.playersInside.add(player.getUUID());
        data(server).setDirty();

        title(player, Component.literal(def.introTitle().orElse(def.name())).withStyle(ChatFormatting.DARK_PURPLE),
                Component.literal(def.introSubtitle().orElse("")).withStyle(ChatFormatting.GRAY));
        StoryHooks.enteredRift(player);
        return true;
    }

    private static void teleportToEntry(ServerPlayer player, Incursion inc) {
        ServerLevel rift = riftLevel(player.getServer());
        DungeonDefinition def = inc.dungeonId == null ? null : IncursionContent.dungeon(inc.dungeonId).orElse(null);
        if (rift == null || def == null || inc.dungeonOrigin == null) return;
        BlockPos entry = inc.dungeonOrigin.offset(def.entry());
        player.teleportTo(rift, entry.getX() + 0.5, entry.getY(), entry.getZ() + 0.5, player.getYRot(), player.getXRot());
    }

    /** Sends a player home from a dungeon and restores their game mode. */
    public static boolean returnPlayer(ServerPlayer player) {
        MinecraftServer server = player.getServer();
        CompoundTag ret = runData(player).getCompound(RETURN_KEY);
        if (ret.isEmpty()) return false;
        clearReturn(player);
        ResourceLocation dimId = ResourceLocation.tryParse(ret.getString("dimension"));
        ServerLevel target = dimId == null ? null : server.getLevel(ResourceKey.create(Registries.DIMENSION, dimId));
        if (target == null) target = server.overworld();
        runData(player).putLong(COOLDOWN_KEY, server.overworld().getGameTime() + 100);
        player.teleportTo(target, ret.getDouble("x"), ret.getDouble("y"), ret.getDouble("z"), player.getYRot(), player.getXRot());
        return true;
    }

    /** Forgets a player's run without moving them, restoring the game mode they entered with. */
    static void clearReturn(ServerPlayer player) {
        CompoundTag ret = runData(player).getCompound(RETURN_KEY);
        if (ret.isEmpty()) return;
        runData(player).remove(RETURN_KEY);
        DungeonRuntime.takeKeys(player);
        GameType previous = GameType.byName(ret.getString("mode"), GameType.SURVIVAL);
        if (player.gameMode.getGameModeForPlayer() == GameType.ADVENTURE && previous != GameType.ADVENTURE) {
            player.setGameMode(previous);
        }
        byId(player.getServer(), ret.getInt("incursion")).ifPresent(inc -> inc.playersInside.remove(player.getUUID()));
    }

    public static void onHeartUsed(ServerLevel level, BlockPos pos, ServerPlayer player) {
        MinecraftServer server = level.getServer();
        for (Incursion inc : data(server).incursions) {
            if (inc.phase != Phase.DUNGEON_OPEN || inc.dungeonId == null || !isRift(level)) continue;
            DungeonDefinition def = IncursionContent.dungeon(inc.dungeonId).orElse(null);
            if (def == null || !pos.equals(inc.heartPos(def.heart()))) continue;
            pruneDead(level, inc.guardians);
            List<DungeonDefinition.Encounter> remaining = DungeonRuntime.requiredRemaining(inc, def);
            if (!inc.guardians.isEmpty()) {
                level.playSound(null, pos, SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.BLOCKS, 1.0F, 0.5F);
                player.connection.send(new ClientboundSetActionBarTextPacket(Component.literal(
                        "The heart is shielded. " + inc.guardians.size() + " guardian(s) still stand.").withStyle(ChatFormatting.RED)));
            } else if (!remaining.isEmpty()) {
                level.playSound(null, pos, SoundEvents.AMETHYST_BLOCK_RESONATE, SoundSource.BLOCKS, 1.0F, 0.5F);
                String who = remaining.get(0).title().orElse("its guardian");
                player.connection.send(new ClientboundSetActionBarTextPacket(Component.literal(
                        "The heart is shielded. " + who + " still stands.").withStyle(ChatFormatting.RED)));
            } else {
                completeDungeon(server, inc, true);
            }
            return;
        }
        player.connection.send(new ClientboundSetActionBarTextPacket(Component.literal("This heart is dormant.").withStyle(ChatFormatting.GRAY)));
    }

    /** The dungeon is beaten: rewards, everyone home, plot wiped, rift collapsed. */
    public static void completeDungeon(MinecraftServer server, Incursion inc, boolean rewards) {
        DungeonDefinition def = inc.dungeonId == null ? null : IncursionContent.dungeon(inc.dungeonId).orElse(null);
        int secretsFound = inc.foundSecrets.size();
        List<ServerPlayer> home = evictPlayers(server, inc);
        if (rewards && def != null) {
            for (ServerPlayer p : home) giveRewards(p, def);
        }
        if (rewards) StoryHooks.riftSealed(home, inc.dungeonId);
        wipePlot(server, inc);
        ServerLevel level = server.getLevel(inc.dimension);
        String name = def == null ? "The rift" : def.name();
        Component title = Component.literal(def == null ? "The rift collapses" : def.completionTitle().orElse("The rift collapses"))
                .withStyle(ChatFormatting.GOLD);
        for (ServerPlayer p : home) {
            title(p, title, Component.literal(name).withStyle(ChatFormatting.YELLOW));
            net.adventurepack.incursions.network.IncursionNetwork.cue(p, net.adventurepack.incursions.network.MusicCuePayload.VICTORY);
        }
        broadcast(server, Component.literal(name + " has been sealed.").withStyle(ChatFormatting.GOLD));
        if (rewards && def != null && !def.secrets().isEmpty()) {
            Component secrets = Component.literal("Secrets found: " + secretsFound + " of " + def.secrets().size()
                    + (secretsFound == def.secrets().size() ? ". Every last one!" : ".")).withStyle(ChatFormatting.LIGHT_PURPLE);
            for (ServerPlayer p : home) p.sendSystemMessage(secrets);
        }
        if (level != null) collapse(level, inc);
        else inc.phase = Phase.CLOSED;
        if (rewards) IncursionEvent.post(new IncursionEvent.Sealed(server, inc));
    }

    /** Sends every player of this run home. Returns the living players that were moved. */
    private static List<ServerPlayer> evictPlayers(MinecraftServer server, Incursion inc) {
        List<ServerPlayer> moved = new ArrayList<>();
        for (ServerPlayer p : new ArrayList<>(server.getPlayerList().getPlayers())) {
            boolean member = inc.playersInside.contains(p.getUUID())
                    || runOf(p).map(r -> r.id == inc.id).orElse(false);
            if (!member) continue;
            if (p.isAlive()) {
                if (returnPlayer(p)) moved.add(p);
            } else {
                clearReturn(p);
            }
        }
        inc.playersInside.clear();
        return moved;
    }

    private static void giveRewards(ServerPlayer player, DungeonDefinition def) {
        ServerLevel level = player.serverLevel();
        for (ResourceLocation tableId : def.rewards()) {
            LootTable table = level.getServer().reloadableRegistries()
                    .getLootTable(ResourceKey.create(Registries.LOOT_TABLE, tableId));
            LootParams params = new LootParams.Builder(level)
                    .withParameter(LootContextParams.ORIGIN, player.position())
                    .withParameter(LootContextParams.THIS_ENTITY, player)
                    .create(LootContextParamSets.GIFT);
            for (ItemStack stack : table.getRandomItems(params)) {
                if (!player.getInventory().add(stack)) {
                    player.drop(stack, false);
                }
            }
        }
    }

    /** Clears the dungeon's plot: containers emptied, blocks removed, leftover mobs and items gone. */
    private static void wipePlot(MinecraftServer server, Incursion inc) {
        DungeonRuntime.reset(server, inc);
        ServerLevel rift = riftLevel(server);
        if (rift == null || inc.dungeonOrigin == null || inc.dungeonSize == null) {
            inc.guardians.clear();
            return;
        }
        discardAll(rift, inc.guardians);
        BlockPos min = inc.dungeonOrigin;
        BlockPos max = inc.dungeonOrigin.offset(inc.dungeonSize.getX() - 1, inc.dungeonSize.getY() - 1, inc.dungeonSize.getZ() - 1);
        for (BlockPos pos : BlockPos.betweenClosed(min, max)) {
            if (rift.getBlockEntity(pos) != null) {
                Clearable.tryClear(rift.getBlockEntity(pos));
            }
            if (!rift.getBlockState(pos).isAir()) {
                rift.setBlock(pos, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);
            }
        }
        AABB box = new AABB(min.getX(), min.getY(), min.getZ(), max.getX() + 1, max.getY() + 1, max.getZ() + 1).inflate(8);
        ServerLevel home = server.getLevel(inc.dimension);
        for (Entity e : rift.getEntities((Entity) null, box, e -> !(e instanceof Player))) {
            if (e instanceof net.minecraft.world.entity.item.ItemEntity item && item.getItem().is(net.adventurepack.incursions.ModContent.RIFT_KEY.get())) {
                e.discard(); // keys never leave their dungeon
            } else if (home != null && isBelonging(e)) {
                // Dropped gear and Corpse mod bodies come out in front of the portal instead of vanishing.
                e.teleportTo(home, inc.origin.getX() + 2.0, inc.origin.getY() + 0.5, inc.origin.getZ() + 2.5, Set.of(), e.getYRot(), e.getXRot());
            } else {
                e.discard();
            }
        }
    }

    /** Items on the ground and bodies from the Corpse mod: things players would want back. */
    static boolean isBelonging(Entity e) {
        if (e instanceof net.minecraft.world.entity.item.ItemEntity) return true;
        ResourceLocation type = net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(e.getType());
        return type != null && type.getNamespace().equals("corpse");
    }

    // ------------------------------------------------------------------ failed runs

    /** Corruption creeps outward every this many ticks while a portal lingers. */
    static final int CORRUPTION_INTERVAL = 600;
    static final int CORRUPTION_MAX_RADIUS = 16;

    /** Online players currently in this incursion's dungeon run, dead or alive. */
    static List<ServerPlayer> runMembers(MinecraftServer server, Incursion inc) {
        List<ServerPlayer> out = new ArrayList<>();
        for (ServerPlayer p : server.getPlayerList().getPlayers()) {
            if (inc.playersInside.contains(p.getUUID()) || runOf(p).map(r -> r.id == inc.id).orElse(false)) out.add(p);
        }
        return out;
    }

    /** A player died: remember when, if they were in a dungeon run. */
    public static void onPlayerDeath(ServerPlayer player) {
        if (!isInRun(player)) return;
        long now = player.getServer().overworld().getGameTime();
        runOf(player).ifPresent(inc -> inc.downAt.put(player.getUUID(), now));
    }

    /**
     * True when everyone in the run is down: dead right now, or died within the wipe window
     * ({@code wipeWindowSeconds}). Players who logged out don't count either way.
     */
    public static boolean runWiped(MinecraftServer server, Incursion inc) {
        List<ServerPlayer> members = runMembers(server, inc);
        if (members.isEmpty()) return false;
        long now = server.overworld().getGameTime();
        int window = IncursionsConfig.wipeWindowTicks();
        for (ServerPlayer p : members) {
            Long died = inc.downAt.get(p.getUUID());
            boolean down = p.isDeadOrDying() || (died != null && now - died <= window);
            if (!down) return false;
        }
        return true;
    }

    /**
     * The whole group went down in the dungeon: everyone is sent home (their dropped gear and bodies
     * come out in front of the portal), the plot is wiped, and the portal stays but goes dark while
     * corruption spreads from it. The next raid comes from here with stronger waves; the dungeon keeps
     * its difficulty.
     */
    public static void failRun(MinecraftServer server, Incursion inc) {
        if (inc.phase != Phase.DUNGEON_OPEN) return;
        List<ServerPlayer> members = runMembers(server, inc);
        evictPlayers(server, inc);
        wipePlot(server, inc);
        inc.downAt.clear();
        inc.dungeonId = null;
        inc.dungeonOrigin = null;
        inc.dungeonSize = null;
        inc.surge++;
        inc.phase = Phase.LINGERING;
        inc.phaseTicks = 0;
        removeBar(inc);
        data(server).setDirty();
        ServerLevel level = server.getLevel(inc.dimension);
        if (level != null) {
            PortalStructure.unlight(level, inc.origin);
            level.playSound(null, inc.origin, SoundEvents.BEACON_DEACTIVATE, SoundSource.HOSTILE, 1.5F, 0.4F);
            spreadCorruption(level, inc, 12);
        }
        Component title = Component.literal("The rift casts you out").withStyle(ChatFormatting.DARK_RED);
        Component sub = Component.literal("It will open again").withStyle(ChatFormatting.RED);
        for (ServerPlayer p : members) {
            title(p, title, sub);
            net.adventurepack.incursions.network.IncursionNetwork.cue(p, net.adventurepack.incursions.network.MusicCuePayload.DEFEAT);
        }
        broadcast(server, Component.literal("The rift seals itself shut and darkness seeps from its frame. "
                + "Your belongings wait in front of it. Gather your strength: the next raid will come from there, stronger.")
                .withStyle(ChatFormatting.RED));
        Incursions.LOGGER.info("Incursions: #{} dungeon run failed (surge {})", inc.id, inc.surge);
        IncursionEvent.post(new IncursionEvent.RunFailed(server, inc));
    }

    /** A lingering portal opens again: same raid, same spot, waves boosted by its failed runs. */
    public static void reopen(ServerLevel level, Incursion inc) {
        RaidDefinition def = IncursionContent.raid(inc.raidId)
                .orElseThrow(() -> new IllegalArgumentException("Unknown raid " + inc.raidId));
        PortalStructure.buildFrame(level, inc.origin);
        inc.phase = Phase.WARNING;
        inc.phaseTicks = 0;
        inc.waveIndex = 0;
        inc.mobs.clear();
        data(level.getServer()).setDirty();
        alarm(level, inc.origin);
        Component title = Component.literal("The dark rift stirs").withStyle(ChatFormatting.DARK_PURPLE);
        Component sub = Component.literal(def.name() + ", stronger than before").withStyle(ChatFormatting.LIGHT_PURPLE);
        for (ServerPlayer p : playersNear(level, inc.origin)) title(p, title, sub);
        StoryHooks.riftOpening(level, inc);
        broadcast(level.getServer(), Component.literal("The dark rift near " + inc.origin.getX() + ", " + inc.origin.getY() + ", "
                + inc.origin.getZ() + " is opening again.").withStyle(ChatFormatting.LIGHT_PURPLE));
        Incursions.LOGGER.info("Incursions: #{} {} reopening at {} (surge {})", inc.id, inc.raidId, inc.origin, inc.surge);
        IncursionEvent.post(new IncursionEvent.Started(level.getServer(), inc));
        if (countdownSeconds(def) == 0) startRaid(level, inc, def);
    }

    /** Natural ground corruption may take over: soil, sand, gravel and plain stone. */
    static boolean corruptible(net.minecraft.world.level.block.state.BlockState state) {
        return state.is(net.minecraft.tags.BlockTags.DIRT) || state.is(net.minecraft.tags.BlockTags.SAND)
                || state.is(Blocks.GRAVEL) || state.is(net.minecraft.tags.BlockTags.BASE_STONE_OVERWORLD);
    }

    /**
     * Turns up to {@code count} ground blocks around the portal into rift stone, remembering what they
     * were. The radius grows as more is corrupted, up to {@link #CORRUPTION_MAX_RADIUS}. Never touches
     * builds (only natural ground, no block entities, nothing protected).
     */
    public static int spreadCorruption(ServerLevel level, Incursion inc, int count) {
        int max = IncursionsConfig.corruptionMaxBlocks();
        RandomSource random = level.getRandom();
        int radius = Math.min(CORRUPTION_MAX_RADIUS, 3 + inc.corrupted.size() / 6);
        int placed = 0;
        for (int attempt = 0; attempt < count * 8 && placed < count && inc.corrupted.size() < max; attempt++) {
            int dx = random.nextInt(radius * 2 + 1) - radius;
            int dz = random.nextInt(radius * 2 + 1) - radius;
            if (dx * dx + dz * dz > radius * radius) continue;
            int x = inc.origin.getX() + 2 + dx;
            int z = inc.origin.getZ() + dz;
            if (corruptionBlocker(level, inc, x, z) != null) continue;
            BlockPos ground = groundAt(level, x, z, inc.origin.getY());
            net.minecraft.world.level.block.state.BlockState state = level.getBlockState(ground);
            CompoundTag entry = new CompoundTag();
            entry.put("pos", net.minecraft.nbt.NbtUtils.writeBlockPos(ground));
            entry.put("state", net.minecraft.nbt.NbtUtils.writeBlockState(state));
            inc.corrupted.add(entry);
            level.setBlock(ground, net.adventurepack.incursions.ModContent.RIFT_STONE.get().defaultBlockState(), Block.UPDATE_ALL);
            level.sendParticles(ParticleTypes.REVERSE_PORTAL, ground.getX() + 0.5, ground.getY() + 1.1, ground.getZ() + 0.5, 6, 0.3, 0.1, 0.3, 0.02);
            placed++;
        }
        if (placed > 0) data(level.getServer()).setDirty();
        return placed;
    }

    /** Why corruption can't take the ground of column x, z, or null if it can. */
    @Nullable
    public static String corruptionBlocker(ServerLevel level, Incursion inc, int x, int z) {
        if (!level.isLoaded(new BlockPos(x, inc.origin.getY(), z))) return "not loaded";
        BlockPos ground = groundAt(level, x, z, inc.origin.getY());
        if (Math.abs(ground.getY() - (inc.origin.getY() - 1)) > 6) return "ground at y " + ground.getY() + ", portal at " + inc.origin.getY();
        net.minecraft.world.level.block.state.BlockState state = level.getBlockState(ground);
        if (!corruptible(state)) return "not natural ground: " + state + " at " + ground;
        if (level.getBlockEntity(ground) != null) return "block entity at " + ground;
        if (net.adventurepack.incursions.compat.GriefGuard.isProtected(level, ground)) return "protected at " + ground;
        return null;
    }

    /** Puts back every block corruption replaced that is still rift stone. */
    static void restoreCorruption(ServerLevel level, Incursion inc) {
        if (inc.corrupted.isEmpty()) return;
        net.minecraft.core.HolderGetter<Block> blocks = level.holderLookup(Registries.BLOCK);
        for (int i = 0; i < inc.corrupted.size(); i++) {
            CompoundTag entry = inc.corrupted.getCompound(i);
            BlockPos pos = net.minecraft.nbt.NbtUtils.readBlockPos(entry, "pos").orElse(null);
            if (pos == null || !level.getBlockState(pos).is(net.adventurepack.incursions.ModContent.RIFT_STONE.get())) continue;
            level.setBlock(pos, net.minecraft.nbt.NbtUtils.readBlockState(blocks, entry.getCompound("state")), Block.UPDATE_ALL);
        }
        inc.corrupted.clear();
    }

    // ------------------------------------------------------------------ player bookkeeping

    /** Death in a dungeon: respawn back at its entrance while the run is still going. */
    public static void onRespawn(ServerPlayer player) {
        if (!isInRun(player)) return;
        Incursion inc = runOf(player).orElse(null);
        if (inc != null && inc.phase == Phase.DUNGEON_OPEN) {
            PENDING_SEND_BACK.add(player.getUUID());
        } else {
            clearReturn(player);
        }
    }

    public static void onLogin(ServerPlayer player) {
        if (!isInRun(player)) return;
        Incursion inc = runOf(player).orElse(null);
        boolean inRift = isRift(player.level());
        if (inc != null && inc.phase == Phase.DUNGEON_OPEN) {
            if (inRift) inc.playersInside.add(player.getUUID());
            else clearReturn(player);
        } else if (inRift) {
            returnPlayer(player);
        } else {
            clearReturn(player);
        }
    }

    /** Anyone who left the rift some other way (a command, a mod's teleport) gets their game mode back. */
    private static void checkPlayersOutsideRift(MinecraftServer server) {
        for (ServerPlayer p : server.getPlayerList().getPlayers()) {
            if (p.isAlive() && isInRun(p) && !isRift(p.level()) && !PENDING_SEND_BACK.contains(p.getUUID())) {
                clearReturn(p);
            }
        }
    }

    /** Static queues must not leak between worlds (singleplayer can open several in one session). */
    public static void onServerStopped() {
        PENDING_ENTRIES.clear();
        PENDING_SEND_BACK.clear();
    }

    // ------------------------------------------------------------------ presentation

    public static List<ServerPlayer> playersNear(ServerLevel level, BlockPos pos) {
        double r2 = (double) ANNOUNCE_RANGE * ANNOUNCE_RANGE;
        return level.players().stream().filter(p -> p.distanceToSqr(pos.getX(), pos.getY(), pos.getZ()) < r2).toList();
    }

    private static void syncBar(ServerLevel level, Incursion inc, Component name, float progress, BossEvent.BossBarColor color) {
        boolean fresh = inc.bossBar == null;
        if (fresh) {
            inc.bossBar = new ServerBossEvent(name, color, BossEvent.BossBarOverlay.PROGRESS);
        }
        ServerBossEvent bar = inc.bossBar;
        bar.setName(name);
        bar.setColor(color);
        bar.setProgress(Mth.clamp(progress, 0.0F, 1.0F));
        if (fresh || inc.phaseTicks % 20 == 0) {
            List<ServerPlayer> want = playersNear(level, inc.origin);
            for (ServerPlayer p : new ArrayList<>(bar.getPlayers())) {
                if (!want.contains(p)) bar.removePlayer(p);
            }
            for (ServerPlayer p : want) bar.addPlayer(p);
        }
    }

    private static void removeBar(Incursion inc) {
        if (inc.bossBar != null) {
            inc.bossBar.removeAllPlayers();
            inc.bossBar = null;
        }
    }

    static void title(ServerPlayer player, Component title, Component subtitle) {
        player.connection.send(new ClientboundSetTitlesAnimationPacket(10, 60, 20));
        player.connection.send(new ClientboundSetSubtitleTextPacket(subtitle));
        player.connection.send(new ClientboundSetTitleTextPacket(title));
    }

    /** The countdown alarm: a raid horn every nearby player hears wherever they stand. */
    private static void alarm(ServerLevel level, BlockPos origin) {
        level.playSound(null, origin, SoundEvents.ELDER_GUARDIAN_CURSE, SoundSource.HOSTILE, 1.0F, 0.6F);
        for (ServerPlayer p : playersNear(level, origin)) {
            p.playNotifySound(SoundEvents.RAID_HORN.value(), SoundSource.HOSTILE, 1.0F, 1.0F);
        }
    }

    static void broadcast(MinecraftServer server, Component message) {
        server.getPlayerList().broadcastSystemMessage(message, false);
    }
}
