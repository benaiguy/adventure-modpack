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
        IncursionScheduler.register(bus);
        HostQuirks.register(bus);
        HostAggro.register(bus);
        DungeonPots.register(bus);
        BossScripts.register(bus);
        bus.addListener((PlayerEvent.PlayerRespawnEvent e) -> {
            if (e.getEntity() instanceof ServerPlayer p) IncursionManager.onRespawn(p);
        });
        bus.addListener((net.neoforged.neoforge.event.entity.living.LivingDeathEvent e) -> {
            if (e.getEntity() instanceof ServerPlayer p) IncursionManager.onPlayerDeath(p);
        });
        bus.addListener((net.neoforged.neoforge.event.entity.player.CanPlayerSleepEvent e) -> {
            ServerPlayer p = e.getEntity();
            if (e.getProblem() == null && IncursionScheduler.blocksSleep(p.getServer())) {
                e.setProblem(net.minecraft.world.entity.player.Player.BedSleepingProblem.NOT_SAFE);
            }
        });
        bus.addListener((PlayerEvent.PlayerLoggedInEvent e) -> {
            if (e.getEntity() instanceof ServerPlayer p) IncursionManager.onLogin(p);
        });
        bus.addListener((PlayerEvent.PlayerLoggedOutEvent e) -> net.adventurepack.incursions.network.IncursionNetwork.forget(e.getEntity().getUUID()));
        bus.addListener((ServerStoppedEvent e) -> {
            IncursionManager.onServerStopped();
            net.adventurepack.incursions.network.IncursionNetwork.reset();
        });
    }
}
