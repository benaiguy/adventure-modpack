package net.adventurepack.incursions.network;

/** Client-side flags set by the server. Plain fields, safe to touch from common code. */
public final class IncursionClientState {
    /** A MusicStatePayload constant. */
    public static volatile int raidState;
    /** A sting the server asked for that the client music player has not started yet (0 = none). */
    public static volatile int pendingCue;

    private IncursionClientState() {}
}
