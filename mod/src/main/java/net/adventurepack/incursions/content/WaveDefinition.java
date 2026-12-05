package net.adventurepack.incursions.content;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;

/** One wave of a raid: spawns after {@code delay_seconds}, cleared when every mob in it is dead. */
public record WaveDefinition(int delaySeconds, List<SpawnEntry> spawns, java.util.Optional<String> title) {
    public static final Codec<WaveDefinition> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.intRange(0, 3600).optionalFieldOf("delay_seconds", 5).forGetter(WaveDefinition::delaySeconds),
            SpawnEntry.CODEC.listOf().fieldOf("spawns").forGetter(WaveDefinition::spawns),
            Codec.STRING.optionalFieldOf("title").forGetter(WaveDefinition::title)
    ).apply(i, WaveDefinition::new));
}
