package net.adventurepack.incursions.content;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.resources.ResourceLocation;

/**
 * A raid, loaded from {@code data/<namespace>/incursions/raids/<path>.json}.
 *
 * <p>Lifecycle: a warning countdown, then the waves in order. Clearing every wave (or breaking both
 * rift anchors) wins; running out of {@code time_limit_seconds} loses, and the rift surges again after
 * {@code retry_seconds}. A won raid opens {@code dungeon} if set, otherwise the rift collapses.
 *
 * <p>Scheduling: {@code schedule_weight} above 0 puts the raid in the automatic schedule's random
 * pool (higher is more likely) while the difficulty tier is within {@code min_tier}..{@code max_tier}.
 * Weight 0 (the default) means it only opens by command, quest or the schedule queue.
 */
public record RaidDefinition(String name, int warningSeconds, int timeLimitSeconds, int retrySeconds, int spawnRadius,
                             List<WaveDefinition> waves, Optional<ResourceLocation> dungeon,
                             Optional<String> warningTitle, Optional<String> victoryTitle,
                             int scheduleWeight, int minTier, int maxTier) {
    public static final Codec<RaidDefinition> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.optionalFieldOf("name", "Rift Incursion").forGetter(RaidDefinition::name),
            Codec.intRange(0, 3600).optionalFieldOf("warning_seconds", 60).forGetter(RaidDefinition::warningSeconds),
            Codec.intRange(0, 36000).optionalFieldOf("time_limit_seconds", 900).forGetter(RaidDefinition::timeLimitSeconds),
            Codec.intRange(0, 86400).optionalFieldOf("retry_seconds", 300).forGetter(RaidDefinition::retrySeconds),
            Codec.intRange(3, 48).optionalFieldOf("spawn_radius", 10).forGetter(RaidDefinition::spawnRadius),
            WaveDefinition.CODEC.listOf().fieldOf("waves").forGetter(RaidDefinition::waves),
            ResourceLocation.CODEC.optionalFieldOf("dungeon").forGetter(RaidDefinition::dungeon),
            Codec.STRING.optionalFieldOf("warning_title").forGetter(RaidDefinition::warningTitle),
            Codec.STRING.optionalFieldOf("victory_title").forGetter(RaidDefinition::victoryTitle),
            Codec.intRange(0, 1000).optionalFieldOf("schedule_weight", 0).forGetter(RaidDefinition::scheduleWeight),
            Codec.intRange(0, 100).optionalFieldOf("min_tier", 0).forGetter(RaidDefinition::minTier),
            Codec.intRange(0, 100).optionalFieldOf("max_tier", 100).forGetter(RaidDefinition::maxTier)
    ).apply(i, RaidDefinition::new));
}
