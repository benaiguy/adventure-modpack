package net.adventurepack.incursions.network;

/** Client-side flags set by the server. Plain fields, safe to touch from common code. */
public final class IncursionClientState {
    /** A MusicStatePayload constant. */
    public static volatile int raidState;

    private IncursionClientState() {}
}
