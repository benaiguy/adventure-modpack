package net.adventurepack.incursions.incursion;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import javax.annotation.Nullable;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.content.IncursionContent;
import net.adventurepack.incursions.content.RaidDefinition;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.IEventBus;

/**
 * Opens rifts on their own, following {@link IncursionSchedule}: the next raid in the queue, or a
 * weighted pick from raids that opt in with {@code schedule_weight}, near a random player in the
 * Overworld. Also raises the difficulty tier as rifts are sealed.
 */
public final class IncursionScheduler {
    /** The schedule is checked once a second. */
    static final int INTERVAL = 20;

    private IncursionScheduler() {}

    public record Fired(@Nullable Incursion incursion, @Nullable String error) {
        static Fired fail(String error) {
            return new Fired(null, error);
        }
    }

    public static void register(IEventBus bus) {
        bus.addListener((IncursionEvent.Sealed e) -> onSealed(e.getServer()));
    }

    public static IncursionSchedule schedule(MinecraftServer server) {
        return IncursionManager.data(server).schedule;
    }

    public static void tick(MinecraftServer server) {
        if (server.getTickCount() % INTERVAL != 0) return;
        IncursionSavedData data = IncursionManager.data(server);
        IncursionSchedule s = data.schedule;
        if (!s.enabled) return;
        int online = server.getPlayerList().getPlayerCount();
        boolean active = !IncursionManager.active(server).isEmpty();
        IncursionSchedule.Step step = s.advance(online, active, INTERVAL, server.overworld().getRandom());
        switch (step) {
            case WAITING -> {
                return;
            }
            case HINT -> IncursionManager.broadcast(server, Component.literal(
                    "The air grows heavy. Something is pressing against the world...")
                    .withStyle(ChatFormatting.DARK_PURPLE, ChatFormatting.ITALIC));
            case DUE -> {
                Fired fired = fireNext(server, null, null);
                if (fired.error() != null && s.ticksLeft == 0 && server.getTickCount() % (INTERVAL * 60) == 0) {
                    Incursions.LOGGER.info("Incursions: scheduled rift is due but waiting: {}", fired.error());
                }
            }
            case COUNTING -> {
            }
        }
        data.setDirty();
    }

    /**
     * Opens the next scheduled rift now: the queue's head, or a pick from the pool. With {@code level}
     * and {@code at} the frame goes exactly there; otherwise near a random player in the Overworld.
     * On success the queue entry is used up and a fresh countdown starts.
     */
    public static Fired fireNext(MinecraftServer server, @Nullable ServerLevel level, @Nullable BlockPos at) {
        IncursionSavedData data = IncursionManager.data(server);
        IncursionSchedule s = data.schedule;
        RandomSource random = server.overworld().getRandom();

        // Drop queue entries whose raid no longer exists (renamed or removed content).
        while (!s.queue.isEmpty() && IncursionContent.raid(s.queue.get(0)).isEmpty()) {
            Incursions.LOGGER.warn("Incursions: dropping unknown raid {} from the schedule queue", s.queue.get(0));
            s.queue.remove(0);
            data.setDirty();
        }
        boolean fromQueue = !s.queue.isEmpty();
        ResourceLocation raid = fromQueue ? s.queue.get(0) : pickFromPool(IncursionContent.raids(), s.tier, random).orElse(null);
        if (raid == null) {
            return Fired.fail("no raid is queued and none is in the random pool for tier " + s.tier
                    + " (raids join it with \"schedule_weight\")");
        }

        ServerLevel where = level;
        BlockPos pos = at;
        if (where == null || pos == null) {
            ServerPlayer target = pickTarget(server, random);
            if (target == null) return Fired.fail("nobody is in the Overworld outside a dungeon");
            where = target.serverLevel();
            pos = IncursionManager.nearPlayer(target);
        }

        Incursion inc = IncursionManager.start(where, raid, pos, true);
        if (fromQueue) s.queue.remove(0);
        s.fired++;
        s.roll(random);
        data.setDirty();
        Incursions.LOGGER.info("Incursions: schedule opened #{} {} (tier {})", inc.id, raid, inc.tier);
        return new Fired(inc, null);
    }

    /** A random living, non-spectator player in the Overworld who isn't in a dungeon run. */
    @Nullable
    static ServerPlayer pickTarget(MinecraftServer server, RandomSource random) {
        List<ServerPlayer> candidates = new ArrayList<>();
        for (ServerPlayer p : server.getPlayerList().getPlayers()) {
            if (p.isAlive() && !p.isSpectator() && p.level().dimension().equals(Level.OVERWORLD) && !IncursionManager.isInRun(p)) {
                candidates.add(p);
            }
        }
        return candidates.isEmpty() ? null : candidates.get(random.nextInt(candidates.size()));
    }

    /** Weighted pick among raids with {@code schedule_weight > 0} whose tier range includes {@code tier}. */
    public static Optional<ResourceLocation> pickFromPool(Map<ResourceLocation, RaidDefinition> raids, int tier, RandomSource random) {
        List<Map.Entry<ResourceLocation, RaidDefinition>> pool = poolFor(raids, tier);
        int total = pool.stream().mapToInt(e -> e.getValue().scheduleWeight()).sum();
        if (total <= 0) return Optional.empty();
        int roll = random.nextInt(total);
        for (Map.Entry<ResourceLocation, RaidDefinition> e : pool) {
            roll -= e.getValue().scheduleWeight();
            if (roll < 0) return Optional.of(e.getKey());
        }
        return Optional.of(pool.get(pool.size() - 1).getKey());
    }

    public static List<Map.Entry<ResourceLocation, RaidDefinition>> poolFor(Map<ResourceLocation, RaidDefinition> raids, int tier) {
        return raids.entrySet().stream()
                .filter(e -> e.getValue().scheduleWeight() > 0 && e.getValue().minTier() <= tier && tier <= e.getValue().maxTier())
                .sorted(Comparator.comparing(e -> e.getKey().toString()))
                .toList();
    }

    /** Changes the tier, tells everyone, and posts {@link IncursionEvent.TierChanged}. */
    public static void setTier(MinecraftServer server, int tier) {
        IncursionSavedData data = IncursionManager.data(server);
        int old = data.schedule.tier;
        data.schedule.setTier(tier);
        data.setDirty();
        if (data.schedule.tier != old) announceTier(server, old, data.schedule.tier);
    }

    private static void onSealed(MinecraftServer server) {
        IncursionSavedData data = IncursionManager.data(server);
        int old = data.schedule.tier;
        boolean up = data.schedule.onSealed();
        data.setDirty();
        if (up) announceTier(server, old, data.schedule.tier);
    }

    private static void announceTier(MinecraftServer server, int old, int now) {
        if (now > old) {
            IncursionManager.broadcast(server, Component.literal("The rifts grow stronger. (Rift tier " + now + ")")
                    .withStyle(ChatFormatting.DARK_RED));
        } else {
            IncursionManager.broadcast(server, Component.literal("The rifts weaken. (Rift tier " + now + ")")
                    .withStyle(ChatFormatting.DARK_AQUA));
        }
        IncursionEvent.post(new IncursionEvent.TierChanged(server, old, now));
    }
}
