package net.adventurepack.incursions.incursion;

public enum Phase {
    /** Countdown before the raid; the frame is up, the portal not yet lit. */
    WARNING,
    /** Waves are pouring out. */
    RAID,
    /** The raid was lost; the rift waits, then surges again. */
    DORMANT,
    /** The raid was won and the rift holds open a dungeon. */
    DUNGEON_OPEN,
    /**
     * A dungeon run failed: the frame stands dark and corruption spreads around it. The next raid comes
     * from this portal again (same raid, stronger waves) when the schedule fires or someone runs
     * {@code /incursion next}.
     */
    LINGERING,
    /** Finished; removed from the active list. */
    CLOSED
}
