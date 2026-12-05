package net.adventurepack.incursions.content;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;

/**
 * A dungeon, loaded from {@code data/<namespace>/incursions/dungeons/<path>.json}. Normally written by
 * tools/compile_content.py from a dungeon's text source, which fills in the positions.
 *
 * <p>Positions are relative to the structure's origin. The objective: defeat every guardian, then use
 * the rift heart at {@code heart}.
 */
public record DungeonDefinition(String name, ResourceLocation structure, BlockPos entry, BlockPos heart,
                                List<Guardian> guardians, Optional<String> introTitle, Optional<String> introSubtitle,
                                Optional<String> completionTitle, List<ResourceLocation> rewards) {
    public static final Codec<DungeonDefinition> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.optionalFieldOf("name", "Rift Dungeon").forGetter(DungeonDefinition::name),
            ResourceLocation.CODEC.fieldOf("structure").forGetter(DungeonDefinition::structure),
            BlockPos.CODEC.fieldOf("entry").forGetter(DungeonDefinition::entry),
            BlockPos.CODEC.fieldOf("heart").forGetter(DungeonDefinition::heart),
            Guardian.CODEC.listOf().optionalFieldOf("guardians", List.of()).forGetter(DungeonDefinition::guardians),
            Codec.STRING.optionalFieldOf("intro_title").forGetter(DungeonDefinition::introTitle),
            Codec.STRING.optionalFieldOf("intro_subtitle").forGetter(DungeonDefinition::introSubtitle),
            Codec.STRING.optionalFieldOf("completion_title").forGetter(DungeonDefinition::completionTitle),
            ResourceLocation.CODEC.listOf().optionalFieldOf("rewards", List.of()).forGetter(DungeonDefinition::rewards)
    ).apply(i, DungeonDefinition::new));

    /** A mob placed at a fixed spot when the dungeon opens. */
    public record Guardian(BlockPos pos, SpawnEntry mob) {
        public static final Codec<Guardian> CODEC = RecordCodecBuilder.create(i -> i.group(
                BlockPos.CODEC.fieldOf("pos").forGetter(Guardian::pos),
                SpawnEntry.CODEC.fieldOf("mob").forGetter(Guardian::mob)
        ).apply(i, Guardian::new));
    }
}
