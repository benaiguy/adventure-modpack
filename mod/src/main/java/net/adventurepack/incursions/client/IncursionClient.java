package net.adventurepack.incursions.client;

import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.network.IncursionClientState;
import net.minecraft.client.Minecraft;
import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.Music;
import net.minecraft.sounds.SoundEvent;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.SelectMusicEvent;

/**
 * Client-only: during a nearby raid or inside the rift dimension, vanilla's calm background music is
 * stopped. If a resource pack (or a later mod version) defines the sound events
 * {@code incursions:music.raid} / {@code incursions:music.dungeon} in sounds.json, those play instead.
 */
public final class IncursionClient {
    private static final ResourceLocation RIFT = Incursions.id("rift");
    private static final ResourceLocation RAID_MUSIC = Incursions.id("music.raid");
    private static final ResourceLocation DUNGEON_MUSIC = Incursions.id("music.dungeon");

    private IncursionClient() {}

    public static void register(IEventBus gameBus) {
        gameBus.addListener(IncursionClient::onSelectMusic);
        gameBus.addListener((ClientPlayerNetworkEvent.LoggingOut e) -> IncursionClientState.raidNearby = false);
    }

    private static void onSelectMusic(SelectMusicEvent event) {
        Minecraft mc = Minecraft.getInstance();
        boolean inRift = mc.level != null && mc.level.dimension().location().equals(RIFT);
        if (inRift) {
            event.setMusic(customMusic(mc, DUNGEON_MUSIC));
        } else if (IncursionClientState.raidNearby) {
            event.setMusic(customMusic(mc, RAID_MUSIC));
        }
    }

    /** The custom track if some resource pack provides it, otherwise null (silence). */
    private static Music customMusic(Minecraft mc, ResourceLocation id) {
        if (mc.getSoundManager().getSoundEvent(id) == null) {
            return null;
        }
        return new Music(Holder.direct(SoundEvent.createVariableRangeEvent(id)), 20, 600, true);
    }
}
