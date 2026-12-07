package net.adventurepack.incursions.network;

import java.util.HashMap;
import java.util.Map;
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
    /** Last raid state sent to each player, so we only send changes. */
    private static final Map<UUID, Integer> SENT = new HashMap<>();

    private IncursionNetwork() {}

    public static void onRegisterPayloads(RegisterPayloadHandlersEvent event) {
        event.registrar("1").optional().playToClient(MusicStatePayload.TYPE, MusicStatePayload.STREAM_CODEC,
                (payload, context) -> IncursionClientState.raidState = payload.state());
        event.registrar("1").optional().playToClient(MusicCuePayload.TYPE, MusicCuePayload.STREAM_CODEC,
                (payload, context) -> IncursionClientState.pendingCue = payload.cue());
        event.registrar("1").optional().playToServer(SmashPotPayload.TYPE, SmashPotPayload.STREAM_CODEC,
                (payload, context) -> {
                    if (context.player() instanceof ServerPlayer p) {
                        net.adventurepack.incursions.incursion.DungeonPots.onSwing(p, payload.pos());
                    }
                });
    }

    /** Plays a one-shot music sting (victory, defeat) on this player's client, at their Incursions volume. */
    public static void cue(ServerPlayer player, int cue) {
        // Only clients with the mod (and test mock players never) have the channel; sending otherwise throws.
        if (player.connection != null && player.connection.hasChannel(MusicCuePayload.TYPE)) {
            PacketDistributor.sendToPlayer(player, new MusicCuePayload(cue));
        }
    }

    /** Tells each player's client which raid phase is near them (it picks the music from that). */
    public static void syncMusic(MinecraftServer server) {
        Map<UUID, Integer> want = new HashMap<>();
        for (Incursion inc : IncursionManager.active(server)) {
            if (inc.phase == Phase.DUNGEON_OPEN && net.adventurepack.incursions.incursion.DungeonRuntime.bossFightActive(inc)) {
                for (UUID u : inc.playersInside) want.put(u, MusicStatePayload.BOSS);
                continue;
            }
            int state = inc.phase == Phase.WARNING ? MusicStatePayload.COUNTDOWN
                    : inc.phase == Phase.RAID ? MusicStatePayload.COMBAT : MusicStatePayload.NONE;
            if (state == MusicStatePayload.NONE) continue;
            ServerLevel level = server.getLevel(inc.dimension);
            if (level == null) continue;
            for (ServerPlayer p : IncursionManager.playersNear(level, inc.origin)) want.merge(p.getUUID(), state, Math::max);
        }
        for (ServerPlayer p : server.getPlayerList().getPlayers()) {
            int state = want.getOrDefault(p.getUUID(), MusicStatePayload.NONE);
            int sent = SENT.getOrDefault(p.getUUID(), MusicStatePayload.NONE);
            if (state != sent && p.connection != null && p.connection.hasChannel(MusicStatePayload.TYPE)) {
                PacketDistributor.sendToPlayer(p, new MusicStatePayload(state));
                SENT.put(p.getUUID(), state);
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
