package net.adventurepack.incursions.incursion;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import javax.annotation.Nullable;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.IncursionsConfig;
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
 * Opens rifts on their own at night, following {@link IncursionSchedule}: a closed portal left by a
 * failed dungeon run reopens first; otherwise the next raid in the queue, or a weighted pick from raids
 * that opt in with {@code schedule_weight} (story raids don't), near a random player in the Overworld.
 * Also raises the difficulty tier as rifts are sealed.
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
        bus.addListener((IncursionEvent.Sealed e) -> onSealed(e.getServer(), e.getIncursion()));
        bus.addListener((IncursionEvent.Started e) -> {
            IncursionSavedData data = IncursionManager.data(e.getServer());
            data.schedule.onRiftStarted(e.getServer().overworld().getDayTime());
            data.setDirty();
        });
    }

    public static IncursionSchedule schedule(MinecraftServer server) {
        return IncursionManager.data(server).schedule;
    }

    /** The schedule's numbers from the server config. */
    public static IncursionSchedule.Rules rules() {
        return new IncursionSchedule.Rules(IncursionsConfig.minPlayers(), IncursionsConfig.cooldownNights(),
                IncursionsConfig.nightlyChanceStep(), IncursionsConfig.riftWarningSeconds() * 20);
    }

    /** A rift that holds things up: anything active except a closed portal waiting for the next raid. */
    public static boolean riftActive(MinecraftServer server) {
        return IncursionManager.active(server).stream().anyMatch(i -> i.phase != Phase.LINGERING);
    }

    /** The oldest closed portal from a failed dungeon run, if any. */
    public static Optional<Incursion> lingering(MinecraftServer server) {
        return IncursionManager.active(server).stream().filter(i -> i.phase == Phase.LINGERING).findFirst();
    }

    /**
     * Nobody sleeps through a rift: not while one is pending tonight (the hint is out or it was just
     * rolled) or while a raid is warning, running or about to surge again.
     */
    public static boolean blocksSleep(MinecraftServer server) {
        IncursionSchedule s = schedule(server);
        long dayTime = server.overworld().getDayTime();
        if (s.pending && s.pendingDay == IncursionSchedule.day(dayTime) && IncursionSchedule.isNight(dayTime)) return true;
        return IncursionManager.active(server).stream()
                .anyMatch(i -> i.phase == Phase.WARNING || i.phase == Phase.RAID || i.phase == Phase.DORMANT);
    }

    public static IncursionSchedule.Wait waitReason(MinecraftServer server) {
        return schedule(server).waitReason(server.overworld().getDayTime(), server.getPlayerCount(), riftActive(server),
                lingering(server).isPresent(), rules());
    }

    public static void tick(MinecraftServer server) {
        if (server.getTickCount() % INTERVAL != 0) return;
        IncursionSavedData data = IncursionManager.data(server);
        IncursionSchedule s = data.schedule;
        boolean lingering = lingering(server).isPresent();
        if (!s.enabled && !lingering) return;
        long dayTime = server.overworld().getDayTime();
        IncursionSchedule.Step step = s.advance(dayTime, server.getPlayerCount(), riftActive(server), lingering, rules(),
                server.overworld().getRandom());
        switch (step) {
            case WAITING, COUNTING -> {
                return;
            }
            case QUIET_NIGHT -> Incursions.LOGGER.info("Incursions: night {} counted, no rift (chance {}%)", s.nights, Math.max(0, s.lastChance));
            case ROLLED -> {
                Incursions.LOGGER.info("Incursions: night {} rolled a rift (chance {}%) for time {}", s.nights, s.lastChance, s.pendingTime);
                if (s.hinted) hint(server);
            }
            case HINT -> hint(server);
            case DUE -> {
                Fired fired = fireNext(server, null, null);
                if (fired.error() != null && server.getTickCount() % (INTERVAL * 60) == 0) {
                    Incursions.LOGGER.info("Incursions: scheduled rift is due but waiting: {}", fired.error());
                }
            }
        }
        data.setDirty();
    }

    private static void hint(MinecraftServer server) {
        IncursionManager.broadcast(server, Component.literal("The air grows heavy. Something is pressing against the world...")
                .withStyle(ChatFormatting.DARK_PURPLE, ChatFormatting.ITALIC));
    }

    /**
     * Opens the next scheduled rift now. A closed portal from a failed dungeon run comes first and reopens
     * where it stands; otherwise the queue's head, or a pick from the pool. With {@code level} and
     * {@code at} a new frame goes exactly there; otherwise near a random player in the Overworld.
     */
    public static Fired fireNext(MinecraftServer server, @Nullable ServerLevel level, @Nullable BlockPos at) {
        IncursionSavedData data = IncursionManager.data(server);
        IncursionSchedule s = data.schedule;
        RandomSource random = server.overworld().getRandom();

        Incursion waiting = lingering(server).orElse(null);
        if (waiting != null) {
            ServerLevel there = server.getLevel(waiting.dimension);
            if (there == null) return Fired.fail("the closed portal's dimension " + waiting.dimension.location() + " is missing");
            if (IncursionContent.raid(waiting.raidId).isEmpty()) return Fired.fail("the closed portal's raid " + waiting.raidId + " is missing");
            IncursionManager.reopen(there, waiting);
            s.fired++;
            data.setDirty();
            Incursions.LOGGER.info("Incursions: schedule reopened #{} {} (tier {} + {} surge)", waiting.id, waiting.raidId, waiting.tier, waiting.surge);
            return new Fired(waiting, null);
        }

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
            List<ServerPlayer> targets = targets(server);
            if (targets.isEmpty()) return Fired.fail("nobody is in the Overworld outside a dungeon");
            java.util.Collections.shuffle(targets, new java.util.Random(random.nextLong()));
            for (ServerPlayer target : targets) {
                pos = IncursionManager.nearPlayer(target);
                if (pos != null) {
                    where = target.serverLevel();
                    break;
                }
            }
            if (pos == null) return Fired.fail("no clear spot for a rift near anyone (it never replaces blocks); trying again soon");
        }

        Incursion inc = IncursionManager.start(where, raid, pos, true);
        if (fromQueue) s.queue.remove(0);
        s.fired++;
        data.setDirty();
        Incursions.LOGGER.info("Incursions: schedule opened #{} {} (tier {})", inc.id, raid, inc.tier);
        return new Fired(inc, null);
    }

    /** Living, non-spectator players in the Overworld who aren't in a dungeon run. */
    static List<ServerPlayer> targets(MinecraftServer server) {
        List<ServerPlayer> candidates = new ArrayList<>();
        for (ServerPlayer p : server.getPlayerList().getPlayers()) {
            if (p.isAlive() && !p.isSpectator() && p.level().dimension().equals(Level.OVERWORLD) && !IncursionManager.isInRun(p)) {
                candidates.add(p);
            }
        }
        return candidates;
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

    /** Loot dungeons a random rift can open at this tier: {@code random_weight} above 0 and {@code min_tier} reached. */
    public static List<Map.Entry<ResourceLocation, net.adventurepack.incursions.content.DungeonDefinition>> lootDungeonPool(
            Map<ResourceLocation, net.adventurepack.incursions.content.DungeonDefinition> dungeons, int tier) {
        return dungeons.entrySet().stream()
                .filter(e -> e.getValue().randomWeight() > 0 && e.getValue().minTier() <= tier)
                .sorted(Comparator.comparing(e -> e.getKey().toString()))
                .toList();
    }

    /**
     * Rolls whether a won random rift holds open into a loot dungeon ({@code chancePercent}), and which one
     * (weighted by {@code random_weight}). Empty: the rift collapses as usual.
     */
    public static Optional<ResourceLocation> pickLootDungeon(Map<ResourceLocation, net.adventurepack.incursions.content.DungeonDefinition> dungeons,
                                                             int tier, int chancePercent, net.minecraft.util.RandomSource random) {
        return pickLootDungeon(dungeons, tier, chancePercent, random, java.util.Set.of());
    }

    /**
     * As above, but never one of {@code recent} (the last dungeons opened), unless every dungeon in the pool
     * is recent, when the whole pool is fair game again.
     */
    public static Optional<ResourceLocation> pickLootDungeon(Map<ResourceLocation, net.adventurepack.incursions.content.DungeonDefinition> dungeons,
                                                             int tier, int chancePercent, net.minecraft.util.RandomSource random,
                                                             java.util.Set<ResourceLocation> recent) {
        if (chancePercent <= 0 || random.nextInt(100) >= chancePercent) return Optional.empty();
        var all = lootDungeonPool(dungeons, tier);
        var fresh = all.stream().filter(e -> !recent.contains(e.getKey())).toList();
        var pool = fresh.isEmpty() ? all : fresh;
        int total = pool.stream().mapToInt(e -> e.getValue().randomWeight()).sum();
        if (total <= 0) return Optional.empty();
        int roll = random.nextInt(total);
        for (var e : pool) {
            roll -= e.getValue().randomWeight();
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

    /** Story rifts (raids outside the random pool) raise the tier; random rifts and loot dungeons don't. */
    public static boolean isStoryRift(Incursion inc) {
        return inc.raidId != null && IncursionContent.raid(inc.raidId).map(r -> r.scheduleWeight() == 0).orElse(false);
    }

    private static void onSealed(MinecraftServer server, Incursion inc) {
        IncursionSavedData data = IncursionManager.data(server);
        int old = data.schedule.tier;
        boolean up = data.schedule.onSealed(isStoryRift(inc));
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
