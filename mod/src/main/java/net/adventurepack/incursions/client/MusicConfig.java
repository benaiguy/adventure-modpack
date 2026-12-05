package net.adventurepack.incursions.client;

import java.util.LinkedHashMap;
import java.util.Map;
import net.neoforged.neoforge.common.ModConfigSpec;

/**
 * Client config (config/incursions-client.toml, also editable in game under Mods > Incursions > Config).
 * Volumes are percentages. Final loudness = Minecraft's Music slider x master x the track's slider.
 * Plain data only (no client classes), so it is safe to load on a dedicated server.
 */
public final class MusicConfig {
    /** Track keys, matching the sound events incursions:music.&lt;key&gt;. */
    public static final String[] TRACKS = {"raid_countdown", "raid_combat", "dungeon", "boss", "victory", "defeat"};

    public static final ModConfigSpec SPEC;
    public static final ModConfigSpec.IntValue MASTER;
    private static final Map<String, ModConfigSpec.IntValue> TRACK_VOLUME = new LinkedHashMap<>();

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        MASTER = b.comment("Volume of all Incursions music, in percent (on top of Minecraft's Music slider).")
                .translation("incursions.configuration.master")
                .defineInRange("musicVolume", 100, 0, 100);
        for (String track : TRACKS) {
            TRACK_VOLUME.put(track, b.comment("Volume of the " + track.replace('_', ' ') + " track, in percent.")
                    .translation("incursions.configuration." + track)
                    .defineInRange(camel(track) + "Volume", 100, 0, 100));
        }
        SPEC = b.build();
    }

    private MusicConfig() {}

    /** 0..1 for this track (master x track). Full volume until the config file has loaded. */
    public static float volume(String track) {
        if (!SPEC.isLoaded()) return 1.0F;
        ModConfigSpec.IntValue t = TRACK_VOLUME.get(track);
        float trackPct = t == null ? 100 : t.getAsInt();
        return (MASTER.getAsInt() / 100.0F) * (trackPct / 100.0F);
    }

    private static String camel(String key) {
        StringBuilder out = new StringBuilder();
        boolean up = false;
        for (char c : key.toCharArray()) {
            if (c == '_') { up = true; continue; }
            out.append(up ? Character.toUpperCase(c) : c);
            up = false;
        }
        return out.toString();
    }
}
