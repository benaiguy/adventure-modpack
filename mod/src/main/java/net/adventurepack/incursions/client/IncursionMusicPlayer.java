package net.adventurepack.incursions.client;

import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.network.IncursionClientState;
import net.adventurepack.incursions.network.MusicCuePayload;
import net.adventurepack.incursions.network.MusicStatePayload;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.neoforged.neoforge.client.event.ClientTickEvent;

/**
 * Plays Incursions music itself (instead of through vanilla's MusicManager) so the volume sliders in
 * {@link MusicConfig} apply live, tracks loop seamlessly, and switching tracks fades out the old one.
 * Vanilla background music is held off by {@link IncursionClient#onSelectMusic} while this is active.
 */
public final class IncursionMusicPlayer {
    private static final ResourceLocation RIFT = Incursions.id("rift");
    private static final int FADE_TICKS = 30;

    private static Track loop;
    private static Track sting;
    private static String lastWant;

    private IncursionMusicPlayer() {}

    /** The looping track the current situation wants, or null. */
    static String wantedLoop(Minecraft mc) {
        if (mc.level == null) return null;
        if (mc.level.dimension().location().equals(RIFT)) {
            return IncursionClientState.raidState == MusicStatePayload.BOSS ? "boss" : "dungeon";
        }
        return switch (IncursionClientState.raidState) {
            case MusicStatePayload.COUNTDOWN -> "raid_countdown";
            case MusicStatePayload.COMBAT -> "raid_combat";
            default -> null;
        };
    }

    /** True while Incursions owns the music (a loop is wanted or a sting is playing). */
    static boolean active(Minecraft mc) {
        return wantedLoop(mc) != null || (sting != null && !sting.isStopped());
    }

    static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        int cue = IncursionClientState.pendingCue;
        if (cue != 0) {
            IncursionClientState.pendingCue = 0;
            String key = cue == MusicCuePayload.VICTORY ? "victory" : cue == MusicCuePayload.DEFEAT ? "defeat" : null;
            if (key != null) {
                fadeOut(loop);
                loop = null;
                if (sting != null) mc.getSoundManager().stop(sting);
                sting = start(mc, key, false);
            }
        }
        boolean stingPlaying = sting != null && !sting.isStopped() && mc.getSoundManager().isActive(sting);
        String want = stingPlaying ? null : wantedLoop(mc);
        boolean changed = want == null ? lastWant != null : !want.equals(lastWant);
        lastWant = want;
        if (want == null) {
            if (loop != null) { fadeOut(loop); loop = null; }
        } else if (changed || (loop != null && loop.isStopped())) {
            fadeOut(loop);
            if (changed) mc.getMusicManager().stopPlaying(); // cut any vanilla track that was already going
            loop = start(mc, want, true);
        }
    }

    static void reset() {
        Minecraft mc = Minecraft.getInstance();
        if (loop != null) mc.getSoundManager().stop(loop);
        if (sting != null) mc.getSoundManager().stop(sting);
        loop = null;
        sting = null;
        lastWant = null;
        IncursionClientState.pendingCue = 0;
    }

    private static void fadeOut(Track t) {
        if (t != null && t.fade < 0) t.fade = FADE_TICKS;
    }

    /** Starts the track if a resource pack (or the jar) defines its sound event; otherwise stays silent. */
    private static Track start(Minecraft mc, String key, boolean looping) {
        ResourceLocation id = Incursions.id("music." + key);
        if (mc.getSoundManager().getSoundEvent(id) == null) return null;
        Track t = new Track(key, SoundEvent.createVariableRangeEvent(id), looping);
        mc.getSoundManager().play(t);
        return t;
    }

    /** A non-positional music sound whose volume follows the config every tick. */
    private static final class Track extends AbstractTickableSoundInstance {
        final String key;
        int fade = -1;

        Track(String key, SoundEvent event, boolean looping) {
            super(event, SoundSource.MUSIC, RandomSource.create());
            this.key = key;
            this.looping = looping;
            this.delay = 0;
            this.relative = true;
            this.attenuation = SoundInstance.Attenuation.NONE;
            this.volume = MusicConfig.volume(key);
        }

        @Override
        public void tick() {
            float v = MusicConfig.volume(key);
            if (fade >= 0) {
                v *= fade / (float) FADE_TICKS;
                if (fade-- == 0) { stop(); return; }
            }
            this.volume = v;
        }

        @Override
        public boolean canStartSilent() {
            return true; // keep the loop running at 0% so raising the slider brings it back
        }
    }
}
