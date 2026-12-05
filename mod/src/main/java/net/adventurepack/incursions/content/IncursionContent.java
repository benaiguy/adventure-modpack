package net.adventurepack.incursions.content;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonElement;
import com.mojang.serialization.Codec;
import com.mojang.serialization.JsonOps;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;
import java.util.TreeMap;
import net.adventurepack.incursions.Incursions;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimpleJsonResourceReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;
import net.neoforged.neoforge.event.AddReloadListenerEvent;

/**
 * Raid and dungeon definitions from datapacks. Server-side only: clients never see them, so new
 * content needs no client update. Reloads with {@code /reload} (or {@code /incursion reload}).
 */
public final class IncursionContent {
    private static final Gson GSON = new GsonBuilder().create();

    private static volatile Map<ResourceLocation, RaidDefinition> raids = Map.of();
    private static volatile Map<ResourceLocation, DungeonDefinition> dungeons = Map.of();
    private static volatile Map<ResourceLocation, String> errors = Map.of();

    private IncursionContent() {}

    public static void onAddReloadListeners(AddReloadListenerEvent event) {
        event.addListener(new Loader<>("incursions/raids", RaidDefinition.CODEC, "raid", m -> raids = m));
        event.addListener(new Loader<>("incursions/dungeons", DungeonDefinition.CODEC, "dungeon", m -> dungeons = m));
    }

    public static Map<ResourceLocation, RaidDefinition> raids() {
        return raids;
    }

    public static Map<ResourceLocation, DungeonDefinition> dungeons() {
        return dungeons;
    }

    /** Files that failed to parse at the last reload, with the reason. */
    public static Map<ResourceLocation, String> errors() {
        return errors;
    }

    public static Optional<RaidDefinition> raid(ResourceLocation id) {
        return Optional.ofNullable(raids.get(id));
    }

    public static Optional<DungeonDefinition> dungeon(ResourceLocation id) {
        return Optional.ofNullable(dungeons.get(id));
    }

    private static final class Loader<T> extends SimpleJsonResourceReloadListener {
        private final Codec<T> codec;
        private final String kind;
        private final String directory;
        private final java.util.function.Consumer<Map<ResourceLocation, T>> sink;

        Loader(String directory, Codec<T> codec, String kind, java.util.function.Consumer<Map<ResourceLocation, T>> sink) {
            super(GSON, directory);
            this.codec = codec;
            this.kind = kind;
            this.directory = directory;
            this.sink = sink;
        }

        @Override
        protected void apply(Map<ResourceLocation, JsonElement> files, ResourceManager resourceManager, ProfilerFiller profiler) {
            Map<ResourceLocation, T> loaded = new TreeMap<>();
            Map<ResourceLocation, String> failed = new LinkedHashMap<>(errors);
            failed.keySet().removeIf(k -> k.getPath().startsWith(directory + "/"));
            files.forEach((id, json) -> {
                com.mojang.serialization.DataResult<T> result = codec.parse(JsonOps.INSTANCE, json);
                result.error().ifPresent(err -> {
                    Incursions.LOGGER.error("Incursions: could not load {} {}: {}", kind, id, err.message());
                    failed.put(id.withPrefix(directory + "/"), err.message());
                });
                if (result.error().isEmpty()) {
                    result.result().ifPresent(def -> loaded.put(id, def));
                }
            });
            Incursions.LOGGER.info("Incursions: loaded {} {} definition(s)", loaded.size(), kind);
            sink.accept(Collections.unmodifiableMap(loaded));
            errors = Collections.unmodifiableMap(failed);
        }
    }
}
