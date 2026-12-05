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
    /** Finished; removed from the active list. */
    CLOSED
}
