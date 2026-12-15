package net.adventurepack.incursions.incursion;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;

/**
 * When the next rift opens on its own, plus the difficulty tier. Saved inside
 * {@link IncursionSavedData}. Pure state and arithmetic: {@link IncursionScheduler} does the
 * world-facing work, and the numbers come from {@link Rules} (the server config).
 *
 * <p>Rifts open at night only. A night <em>counts</em> once enough players are online during it and no
 * rift is active. After a rift starts, the next {@code cooldownNights} counted nights are safe; each
 * counted night after that rolls a chance that grows by {@code chanceStep} percent per night until a
 * rift is rolled. A rolled rift opens at a random time that night, with a chat hint shortly before (2 minutes by default).
 * If the group leaves first, it stays pending and opens on the next counted night instead.
 */
public final class IncursionSchedule {
    public static final int DAY = 24000;
    /** Sunset: the night's roll happens from here, before anyone can sleep (12542). */
    public static final int NIGHT_START = 12000;
    /** Dawn: the night is over. */
    public static final int NIGHT_END = 23000;
    /** Rolled rifts open between these times of day (hostile mobs spawn from about 13000). */
    public static final int FIRE_EARLIEST = 13000;
    public static final int FIRE_LATEST = 18000;
    /** By default a vague chat hint goes out this long before a rolled rift (config riftWarningSeconds). */
    public static final int HINT_TICKS = 2 * 1200;
    /** A rift rolled late in the night still gives everyone at least this long. */
    public static final int MIN_NOTICE = 600;

    /** Config values the schedule needs. */
    /** {@code hintTicks}: how long before the rift the chat hint goes out; 0 for no hint. */
    public record Rules(int minPlayers, int cooldownNights, int chanceStep, int hintTicks) {
        public Rules(int minPlayers, int cooldownNights, int chanceStep) {
            this(minPlayers, cooldownNights, chanceStep, HINT_TICKS);
        }
    }

    /** Off on a fresh world: the story (or Ben) turns it on with {@code /incursion schedule on}. */
    public boolean enabled = false;
    /** Counted nights since the last rift started. */
    public int nights;
    /** Day number of the last counted night, so a night counts once; -1 for none. */
    public long lastNight = -1;
    /** A rift has been rolled and is waiting to open. */
    public boolean pending;
    /** Day and time of day it opens; re-picked if the pending rift carries over to another night. */
    public long pendingDay = -1;
    public int pendingTime;
    public boolean hinted;
    /** What the last counted night's roll was, for status: chance in percent, or -1 if no roll yet. */
    public int lastChance = -1;
    /** Raids to open next, in order, before falling back to the random pool. */
    public final List<ResourceLocation> queue = new ArrayList<>();
    /** How many rifts the schedule (or {@code /incursion next}) has opened. */
    public int fired;

    /** Difficulty tier: 0 is the raids as written. See {@link Difficulty}. */
    public int tier = 0;
    /**
     * The tier goes up after this many sealed STORY rifts (story raids and their dungeons); random rifts
     * don't count, so difficulty follows the story (Ben, 2026-12-12). 0 turns that off.
     */
    public int tierEvery = 1;
    public int sealedSinceTier = 0;

    public enum Wait { RUNNING, PAUSED, NOT_ENOUGH_PLAYERS, RIFT_ACTIVE, DAYTIME }

    public enum Step {
        /** Nothing to do right now. */
        WAITING,
        /** A new night counted and its roll came up empty (or it was a cooldown night). */
        QUIET_NIGHT,
        /** A new night counted and rolled a rift for later tonight. */
        ROLLED,
        /** Pending, not yet time. */
        COUNTING,
        /** Two minutes to go. */
        HINT,
        /** Time to open it; returned on every call until {@link #onRiftStarted} or {@link #clearPending}. */
        DUE
    }

    public static long day(long dayTime) {
        return Math.floorDiv(dayTime, DAY);
    }

    public static int timeOfDay(long dayTime) {
        return (int) Math.floorMod(dayTime, (long) DAY);
    }

    public static boolean isNight(long dayTime) {
        int t = timeOfDay(dayTime);
        return t >= NIGHT_START && t < NIGHT_END;
    }

    /** Chance in percent for the {@code night}-th counted night after a rift (1-based). */
    public static int chanceFor(int night, Rules rules) {
        if (night <= rules.cooldownNights()) return 0;
        return Math.min(100, rules.chanceStep() * (night - rules.cooldownNights()));
    }

    /** The chance the next counted night will roll, in percent. */
    public int nextChance(Rules rules) {
        return chanceFor(nights + 1, rules);
    }

    /** Counted nights still to go before the chance starts. */
    public int cooldownLeft(Rules rules) {
        return Math.max(0, rules.cooldownNights() - nights);
    }

    /** Why the schedule isn't moving, given whether a lingering portal is waiting to reopen. */
    public Wait waitReason(long dayTime, int playersOnline, boolean riftActive, boolean lingering, Rules rules) {
        if (!enabled && !lingering) return Wait.PAUSED;
        if (riftActive) return Wait.RIFT_ACTIVE;
        if (playersOnline < Math.max(1, rules.minPlayers())) return Wait.NOT_ENOUGH_PLAYERS;
        if (!isNight(dayTime)) return Wait.DAYTIME;
        return Wait.RUNNING;
    }

    /**
     * Moves the schedule on to {@code dayTime}. {@code lingering}: a portal from a failed dungeon run
     * is waiting to reopen, which keeps the schedule running even while it's off.
     */
    public Step advance(long dayTime, int playersOnline, boolean riftActive, boolean lingering, Rules rules, RandomSource random) {
        if (waitReason(dayTime, playersOnline, riftActive, lingering, rules) != Wait.RUNNING) return Step.WAITING;
        long today = day(dayTime);
        int now = timeOfDay(dayTime);
        Step result = null;
        if (lastNight != today) {
            lastNight = today;
            nights++;
            if (!pending) {
                lastChance = chanceFor(nights, rules);
                if (lastChance > 0 && random.nextInt(100) < lastChance) {
                    pending = true;
                    pickTime(today, now, random);
                    result = Step.ROLLED;
                } else {
                    return Step.QUIET_NIGHT;
                }
            }
        }
        if (!pending) return Step.WAITING;
        if (pendingDay != today) pickTime(today, now, random); // carried over from an earlier night
        if (now >= pendingTime) return Step.DUE;
        if (!hinted && rules.hintTicks() > 0 && pendingTime - now <= rules.hintTicks()) {
            hinted = true;
            return result == null ? Step.HINT : result;
        }
        return result == null ? Step.COUNTING : result;
    }

    /** Picks tonight's opening time, at least {@link #MIN_NOTICE} from now. */
    void pickTime(long today, int now, RandomSource random) {
        int lo = Math.max(FIRE_EARLIEST, now + MIN_NOTICE);
        int hi = Math.max(lo, FIRE_LATEST);
        pendingDay = today;
        pendingTime = lo + random.nextInt(hi - lo + 1);
        hinted = false;
    }

    /** Makes a rift pending tonight (or the next counted night), as if the roll had come up. */
    public void forceTonight(long dayTime, RandomSource random) {
        pending = true;
        pickTime(day(dayTime), timeOfDay(dayTime), random);
        if (!isNight(dayTime)) pendingDay = -1; // re-picked once night falls
    }

    /** Any rift started (scheduled, manual or story): the cooldown starts over from tonight. */
    public void onRiftStarted(long dayTime) {
        nights = 0;
        lastNight = day(dayTime);
        clearPending();
    }

    public void clearPending() {
        pending = false;
        pendingDay = -1;
        hinted = false;
    }

    /** Counts a sealed rift (only story rifts count); returns true if that raised the tier. */
    public boolean onSealed(boolean story) {
        if (!story) return false;
        sealedSinceTier++;
        if (tierEvery > 0 && sealedSinceTier >= tierEvery && tier < Difficulty.MAX_TIER) {
            tier++;
            sealedSinceTier = 0;
            return true;
        }
        return false;
    }

    public void setTier(int value) {
        tier = Math.max(0, Math.min(Difficulty.MAX_TIER, value));
        sealedSinceTier = 0;
    }

    /** "1h 05m", "12m", "45s". */
    public static String formatTicks(int ticks) {
        int seconds = Math.max(0, ticks) / 20;
        if (seconds < 60) return seconds + "s";
        int minutes = seconds / 60;
        return minutes >= 60 ? (minutes / 60) + "h " + String.format("%02d", minutes % 60) + "m" : minutes + "m";
    }

    public CompoundTag save() {
        CompoundTag tag = new CompoundTag();
        tag.putBoolean("enabled", enabled);
        tag.putInt("nights", nights);
        tag.putLong("lastNight", lastNight);
        tag.putBoolean("pending", pending);
        tag.putLong("pendingDay", pendingDay);
        tag.putInt("pendingTime", pendingTime);
        tag.putBoolean("hinted", hinted);
        tag.putInt("lastChance", lastChance);
        ListTag list = new ListTag();
        for (ResourceLocation id : queue) list.add(StringTag.valueOf(id.toString()));
        tag.put("queue", list);
        tag.putInt("fired", fired);
        tag.putInt("tier", tier);
        tag.putInt("tierEvery", tierEvery);
        tag.putInt("sealedSinceTier", sealedSinceTier);
        tag.putInt("tierRule", 2);
        return tag;
    }

    /** Worlds saved by the old play-time countdown keep on/off, queue and tier; the night counters start fresh. */
    public static IncursionSchedule load(CompoundTag tag) {
        IncursionSchedule s = new IncursionSchedule();
        if (tag.isEmpty()) return s;
        s.enabled = tag.getBoolean("enabled");
        s.nights = Math.max(0, tag.getInt("nights"));
        s.lastNight = tag.contains("lastNight") ? tag.getLong("lastNight") : -1;
        s.pending = tag.getBoolean("pending");
        s.pendingDay = tag.contains("pendingDay") ? tag.getLong("pendingDay") : -1;
        s.pendingTime = tag.getInt("pendingTime");
        s.hinted = tag.getBoolean("hinted");
        s.lastChance = tag.contains("lastChance") ? tag.getInt("lastChance") : -1;
        ListTag list = tag.getList("queue", Tag.TAG_STRING);
        for (int i = 0; i < list.size(); i++) {
            ResourceLocation id = ResourceLocation.tryParse(list.getString(i));
            if (id != null) s.queue.add(id);
        }
        s.fired = tag.getInt("fired");
        s.tier = Math.max(0, Math.min(Difficulty.MAX_TIER, tag.getInt("tier")));
        s.tierEvery = tag.contains("tierEvery") ? Math.max(0, tag.getInt("tierEvery")) : 1;
        s.sealedSinceTier = tag.getInt("sealedSinceTier");
        if (tag.getInt("tierRule") < 2) {
            // Saved under the old rule (every 3 sealed rifts of any kind): switch to story rifts, one tier
            // each. The tier itself is kept; /incursion tier set changes it.
            s.tierEvery = 1;
            s.sealedSinceTier = 0;
        }
        return s;
    }
}
