package net.adventurepack.incursions.network;

/** Client-side flags set by the server. Plain fields, safe to touch from common code. */
public final class IncursionClientState {
    public static volatile boolean raidNearby;

    private IncursionClientState() {}
}
