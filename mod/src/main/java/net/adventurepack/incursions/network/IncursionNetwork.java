package net.adventurepack.incursions.network;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import net.adventurepack.incursions.incursion.Incursion;
import net.adventurepack.incursions.incursion.IncursionManager;
import net.adventurepack.incursions.incursion.Phase;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.PacketDistributor;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;

public final class IncursionNetwork {
    /** Last raid-nearby state sent to each player, so we only send changes. */
    private static final Map<UUID, Boolean> SENT = new HashMap<>();

    private IncursionNetwork() {}

    public static void onRegisterPayloads(RegisterPayloadHandlersEvent event) {
        event.registrar("1").optional().playToClient(MusicStatePayload.TYPE, MusicStatePayload.STREAM_CODEC,
                (payload, context) -> IncursionClientState.raidNearby = payload.raidNearby());
    }

    /** Tells each player's client whether a raid is near them (it silences background music then). */
    public static void syncMusic(MinecraftServer server) {
        Set<UUID> nearRaid = new HashSet<>();
        for (Incursion inc : IncursionManager.active(server)) {
            if (inc.phase != Phase.WARNING && inc.phase != Phase.RAID) continue;
            ServerLevel level = server.getLevel(inc.dimension);
            if (level == null) continue;
            for (ServerPlayer p : IncursionManager.playersNear(level, inc.origin)) nearRaid.add(p.getUUID());
        }
        for (ServerPlayer p : server.getPlayerList().getPlayers()) {
            boolean want = nearRaid.contains(p.getUUID());
            if (!Boolean.valueOf(want).equals(SENT.get(p.getUUID())) && (want || SENT.containsKey(p.getUUID()))) {
                PacketDistributor.sendToPlayer(p, new MusicStatePayload(want));
                SENT.put(p.getUUID(), want);
            }
        }
    }

    public static void forget(UUID player) {
        SENT.remove(player);
    }

    public static void reset() {
        SENT.clear();
    }
}
