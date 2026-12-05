package net.adventurepack.incursions.incursion;

import net.minecraft.server.level.ServerPlayer;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

public final class IncursionEvents {
    private IncursionEvents() {}

    public static void register(IEventBus bus) {
        bus.addListener((ServerTickEvent.Post e) -> IncursionManager.tick(e.getServer()));
        bus.addListener((PlayerEvent.PlayerRespawnEvent e) -> {
            if (e.getEntity() instanceof ServerPlayer p) IncursionManager.onRespawn(p);
        });
        bus.addListener((PlayerEvent.PlayerLoggedInEvent e) -> {
            if (e.getEntity() instanceof ServerPlayer p) IncursionManager.onLogin(p);
        });
        bus.addListener((ServerStoppedEvent e) -> IncursionManager.onServerStopped());
    }
}
