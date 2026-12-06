package net.adventurepack.incursions.incursion;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.neoforged.bus.api.Event;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Events on {@code NeoForge.EVENT_BUS} for quests and scripts to react to incursions, for example
 * from KubeJS: {@code NativeEvents.onEvent('net.adventurepack.incursions.incursion.IncursionEvent$Sealed', e => ...)}.
 * Listen to the concrete subclasses.
 */
public abstract class IncursionEvent extends Event {
    private final MinecraftServer server;
    private final Incursion incursion;

    protected IncursionEvent(MinecraftServer server, Incursion incursion) {
        this.server = server;
        this.incursion = incursion;
    }

    public MinecraftServer getServer() {
        return server;
    }

    public Incursion getIncursion() {
        return incursion;
    }

    public ResourceLocation getRaidId() {
        return incursion.raidId;
    }

    public int getTier() {
        return incursion.tier;
    }

    /** A rift appeared and its warning countdown began. */
    public static final class Started extends IncursionEvent {
        public Started(MinecraftServer server, Incursion incursion) {
            super(server, incursion);
        }
    }

    /** The raid was won (a dungeon may now be open). */
    public static final class RaidWon extends IncursionEvent {
        public RaidWon(MinecraftServer server, Incursion incursion) {
            super(server, incursion);
        }
    }

    /** The raid timed out; the rift went dormant and will surge again. */
    public static final class RaidLost extends IncursionEvent {
        public RaidLost(MinecraftServer server, Incursion incursion) {
            super(server, incursion);
        }
    }

    /**
     * Everyone in the dungeon run went down: they were sent home and the portal closed, leaving
     * corruption around it. It reopens with stronger waves at the next raid.
     */
    public static final class RunFailed extends IncursionEvent {
        public RunFailed(MinecraftServer server, Incursion incursion) {
            super(server, incursion);
        }
    }

    /** The players closed the rift for good: its dungeon was cleared, or a raid with no dungeon was won. */
    public static final class Sealed extends IncursionEvent {
        public Sealed(MinecraftServer server, Incursion incursion) {
            super(server, incursion);
        }
    }

    /** The difficulty tier changed (automatically or by command). Not tied to one rift. */
    public static final class TierChanged extends Event {
        private final MinecraftServer server;
        private final int oldTier;
        private final int newTier;

        public TierChanged(MinecraftServer server, int oldTier, int newTier) {
            this.server = server;
            this.oldTier = oldTier;
            this.newTier = newTier;
        }

        public MinecraftServer getServer() {
            return server;
        }

        public int getOldTier() {
            return oldTier;
        }

        public int getNewTier() {
            return newTier;
        }
    }

    static void post(Event event) {
        NeoForge.EVENT_BUS.post(event);
    }
}
