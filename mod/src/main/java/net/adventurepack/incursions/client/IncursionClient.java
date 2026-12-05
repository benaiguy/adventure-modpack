package net.adventurepack.incursions.client;

import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.network.IncursionClientState;
import net.adventurepack.incursions.network.MusicStatePayload;
import net.minecraft.client.Minecraft;
import net.minecraft.core.Holder;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.Music;
import net.minecraft.sounds.SoundEvent;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.client.event.ClientPlayerNetworkEvent;
import net.neoforged.neoforge.client.event.SelectMusicEvent;

/**
 * Client-only: during a nearby raid (countdown or waves) or inside the rift dimension, vanilla's calm
 * background music is stopped, and incursions:music.raid_countdown / raid_combat / dungeon play instead
 * if assets/incursions/sounds.json (jar or resource pack) defines them.
 */
public final class IncursionClient {
    private static final ResourceLocation RIFT = Incursions.id("rift");
    private static final ResourceLocation COUNTDOWN_MUSIC = Incursions.id("music.raid_countdown");
    private static final ResourceLocation COMBAT_MUSIC = Incursions.id("music.raid_combat");
    private static final ResourceLocation DUNGEON_MUSIC = Incursions.id("music.dungeon");

    private IncursionClient() {}

    public static void register(IEventBus gameBus) {
        gameBus.addListener(IncursionClient::onSelectMusic);
        gameBus.addListener((ClientPlayerNetworkEvent.LoggingOut e) -> IncursionClientState.raidState = MusicStatePayload.NONE);
    }

    private static void onSelectMusic(SelectMusicEvent event) {
        Minecraft mc = Minecraft.getInstance();
        boolean inRift = mc.level != null && mc.level.dimension().location().equals(RIFT);
        if (inRift) {
            event.setMusic(customMusic(mc, DUNGEON_MUSIC));
        } else if (IncursionClientState.raidState == MusicStatePayload.COUNTDOWN) {
            event.setMusic(customMusic(mc, COUNTDOWN_MUSIC));
        } else if (IncursionClientState.raidState == MusicStatePayload.COMBAT) {
            event.setMusic(customMusic(mc, COMBAT_MUSIC));
        }
    }

    /** The custom track if some resource pack provides it, otherwise null (silence). */
    private static Music customMusic(Minecraft mc, ResourceLocation id) {
        if (mc.getSoundManager().getSoundEvent(id) == null) {
            return null;
        }
        return new Music(Holder.direct(SoundEvent.createVariableRangeEvent(id)), 0, 20, true);
    }
}
