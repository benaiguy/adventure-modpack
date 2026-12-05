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
 * world-facing work.
 *
 * <p>The countdown only runs while the schedule is on, at least {@link #minPlayers} are online and no
 * rift is active, so time spent offline or fighting doesn't count and rifts never pile up.
 */
public final class IncursionSchedule {
    public static final int TICKS_PER_MINUTE = 1200;
    /** A vague chat hint goes out this long before a scheduled rift. */
    public static final int HINT_TICKS = 2 * TICKS_PER_MINUTE;
    public static final int MAX_MINUTES = 24 * 60;

    /** Off on a fresh world: the story (or Ben) turns it on with {@code /incursion schedule on}. */
    public boolean enabled = false;
    public int minMinutes = 45;
    public int maxMinutes = 75;
    public int minPlayers = 2;
    /** Play-time ticks until the next rift; -1 means not rolled yet. 0 means due. */
    public int ticksLeft = -1;
    public boolean hinted;
    /** Raids to open next, in order, before falling back to the random pool. */
    public final List<ResourceLocation> queue = new ArrayList<>();
    /** How many rifts the schedule (or {@code /incursion next}) has opened. */
    public int fired;

    /** Difficulty tier: 0 is the raids as written. See {@link Difficulty}. */
    public int tier = 0;
    /** The tier goes up after this many sealed rifts; 0 turns that off. */
    public int tierEvery = 3;
    public int sealedSinceTier = 0;

    public enum Wait { RUNNING, PAUSED, NOT_ENOUGH_PLAYERS, RIFT_ACTIVE }

    public enum Step { WAITING, COUNTING, HINT, DUE }

    public Wait waitReason(int playersOnline, boolean riftActive) {
        if (!enabled) return Wait.PAUSED;
        if (playersOnline < Math.max(1, minPlayers)) return Wait.NOT_ENOUGH_PLAYERS;
        if (riftActive) return Wait.RIFT_ACTIVE;
        return Wait.RUNNING;
    }

    /**
     * Moves the countdown on by {@code ticks} if it should run. Returns {@link Step#DUE} every time it's
     * called once the countdown has reached zero, until {@link #roll} starts a new one.
     */
    public Step advance(int playersOnline, boolean riftActive, int ticks, RandomSource random) {
        if (waitReason(playersOnline, riftActive) != Wait.RUNNING) return Step.WAITING;
        if (ticksLeft < 0) roll(random);
        ticksLeft = Math.max(0, ticksLeft - ticks);
        if (ticksLeft == 0) return Step.DUE;
        if (!hinted && ticksLeft <= HINT_TICKS) {
            hinted = true;
            return Step.HINT;
        }
        return Step.COUNTING;
    }

    /** Starts a fresh countdown somewhere in the min..max window. */
    public void roll(RandomSource random) {
        int lo = Math.max(1, minMinutes) * TICKS_PER_MINUTE;
        int hi = Math.max(minMinutes, maxMinutes) * TICKS_PER_MINUTE;
        setTicksLeft(hi > lo ? lo + random.nextInt(hi - lo + 1) : lo);
    }

    public void setTicksLeft(int ticks) {
        ticksLeft = Math.max(0, ticks);
        hinted = false;
    }

    /** Sets the window; max below min is raised to min. */
    public void setWindow(int min, int max) {
        minMinutes = Math.max(1, Math.min(MAX_MINUTES, min));
        maxMinutes = Math.max(minMinutes, Math.min(MAX_MINUTES, max));
    }

    /** Counts a sealed rift; returns true if that raised the tier. */
    public boolean onSealed() {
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
        tag.putInt("minMinutes", minMinutes);
        tag.putInt("maxMinutes", maxMinutes);
        tag.putInt("minPlayers", minPlayers);
        tag.putInt("ticksLeft", ticksLeft);
        tag.putBoolean("hinted", hinted);
        ListTag list = new ListTag();
        for (ResourceLocation id : queue) list.add(StringTag.valueOf(id.toString()));
        tag.put("queue", list);
        tag.putInt("fired", fired);
        tag.putInt("tier", tier);
        tag.putInt("tierEvery", tierEvery);
        tag.putInt("sealedSinceTier", sealedSinceTier);
        return tag;
    }

    public static IncursionSchedule load(CompoundTag tag) {
        IncursionSchedule s = new IncursionSchedule();
        if (tag.isEmpty()) return s;
        s.enabled = tag.getBoolean("enabled");
        s.setWindow(tag.getInt("minMinutes"), tag.getInt("maxMinutes"));
        s.minPlayers = Math.max(1, tag.getInt("minPlayers"));
        s.ticksLeft = tag.contains("ticksLeft") ? tag.getInt("ticksLeft") : -1;
        s.hinted = tag.getBoolean("hinted");
        ListTag list = tag.getList("queue", Tag.TAG_STRING);
        for (int i = 0; i < list.size(); i++) {
            ResourceLocation id = ResourceLocation.tryParse(list.getString(i));
            if (id != null) s.queue.add(id);
        }
        s.fired = tag.getInt("fired");
        s.tier = Math.max(0, Math.min(Difficulty.MAX_TIER, tag.getInt("tier")));
        s.tierEvery = Math.max(0, tag.getInt("tierEvery"));
        s.sealedSinceTier = tag.getInt("sealedSinceTier");
        return s;
    }
}
