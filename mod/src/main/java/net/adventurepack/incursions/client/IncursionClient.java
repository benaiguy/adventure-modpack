package net.adventurepack.incursions.client;

import net.adventurepack.incursions.network.IncursionClientState;
import net.adventurepack.incursions.network.MusicStatePayload;
import net.minecraft.client.Minecraft;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.SelectMusicEvent;
import net.neoforged.neoforge.client.gui.ConfigurationScreen;
import net.neoforged.neoforge.client.gui.IConfigScreenFactory;

/**
 * Client-only wiring: the in-game config screen (music volume sliders), the Incursions music player,
 * and holding off vanilla's calm background music during nearby raids, inside the rift, and during stings.
 */
public final class IncursionClient {
    private IncursionClient() {}

    public static void register(ModContainer container, IEventBus gameBus) {
        container.registerExtensionPoint(IConfigScreenFactory.class, ConfigurationScreen::new);
        gameBus.addListener(IncursionClient::onSelectMusic);
        gameBus.addListener(IncursionMusicPlayer::onClientTick);
        gameBus.addListener(RiftClientEvents::onInteractionKey);
        gameBus.addListener(RiftClientEvents::onPlaySound);
        gameBus.addListener((ClientPlayerNetworkEvent.LoggingOut e) -> {
            IncursionClientState.raidState = MusicStatePayload.NONE;
            IncursionMusicPlayer.reset();
        });
    }

    static void onSelectMusic(SelectMusicEvent event) {
        if (IncursionMusicPlayer.active(Minecraft.getInstance())) {
            event.setMusic(null);
        }
    }
}
