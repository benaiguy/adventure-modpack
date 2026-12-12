package net.adventurepack.incursions.content;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.state.BlockState;

/**
 * A dungeon, loaded from {@code data/<namespace>/incursions/dungeons/<path>.json}. Normally written by
 * tools/compile_content.py from a dungeon's text source, which fills in the positions.
 *
 * <p>Positions are relative to the structure's origin. The objective: defeat every guardian and clear
 * every required encounter, then use the rift heart at {@code heart}.
 *
 * <p>Mechanics (run by {@link net.adventurepack.incursions.incursion.DungeonRuntime}):
 * <ul>
 * <li>{@code encounters}: a box; the first player to walk in closes its seal and its first wave spawns;
 *     each wave spawns when the last is dead; clearing the last wave opens the seal for good. If nobody
 *     alive is left inside, it resets (mobs gone, seal open) and starts over on the next visit.</li>
 * <li>{@code gates}: cells that switch to their open block, once and for good, when a condition holds
 *     (an encounter cleared and/or blocks such as levers or copper bulbs in a given state).</li>
 * </ul>
 * Rift locks need nothing here: a Rift Key used on one removes the whole connected lock.
 *
 * <p>Loot dungeons: {@code random_weight} above 0 puts the dungeon in the pool that won random rifts
 * (raids from the schedule's random pool) sometimes open, from difficulty tier {@code min_tier} up
 * (see {@code IncursionScheduler.pickLootDungeon}). Story dungeons keep weight 0 and only open behind
 * their own story raid.
 */
public record DungeonDefinition(String name, ResourceLocation structure, BlockPos entry, BlockPos heart,
                                List<Guardian> guardians, Optional<String> introTitle, Optional<String> introSubtitle,
                                Optional<String> completionTitle, List<ResourceLocation> rewards,
                                List<Encounter> encounters, List<Gate> gates, int randomWeight, int minTier) {
    public static final Codec<DungeonDefinition> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.optionalFieldOf("name", "Rift Dungeon").forGetter(DungeonDefinition::name),
            ResourceLocation.CODEC.fieldOf("structure").forGetter(DungeonDefinition::structure),
            BlockPos.CODEC.fieldOf("entry").forGetter(DungeonDefinition::entry),
            BlockPos.CODEC.fieldOf("heart").forGetter(DungeonDefinition::heart),
            Guardian.CODEC.listOf().optionalFieldOf("guardians", List.of()).forGetter(DungeonDefinition::guardians),
            Codec.STRING.optionalFieldOf("intro_title").forGetter(DungeonDefinition::introTitle),
            Codec.STRING.optionalFieldOf("intro_subtitle").forGetter(DungeonDefinition::introSubtitle),
            Codec.STRING.optionalFieldOf("completion_title").forGetter(DungeonDefinition::completionTitle),
            ResourceLocation.CODEC.listOf().optionalFieldOf("rewards", List.of()).forGetter(DungeonDefinition::rewards),
            Encounter.CODEC.listOf().optionalFieldOf("encounters", List.of()).forGetter(DungeonDefinition::encounters),
            Gate.CODEC.listOf().optionalFieldOf("gates", List.of()).forGetter(DungeonDefinition::gates),
            Codec.intRange(0, 1000).optionalFieldOf("random_weight", 0).forGetter(DungeonDefinition::randomWeight),
            Codec.intRange(0, 100).optionalFieldOf("min_tier", 0).forGetter(DungeonDefinition::minTier)
    ).apply(i, DungeonDefinition::new));

    public Optional<Encounter> encounter(String id) {
        return encounters.stream().filter(e -> e.id().equals(id)).findFirst();
    }

    /** A fight that starts when a player walks into its box. */
    public record Encounter(String id, BlockPos min, BlockPos max, List<List<Guardian>> waves, List<BlockPos> seal,
                            BlockState sealBlock, boolean required, boolean boss, Optional<String> bossBar, Optional<String> title,
                            Optional<String> clearedMessage) {
        public static final Codec<Encounter> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("id").forGetter(Encounter::id),
                BlockPos.CODEC.fieldOf("min").forGetter(Encounter::min),
                BlockPos.CODEC.fieldOf("max").forGetter(Encounter::max),
                Guardian.CODEC.listOf().listOf().fieldOf("waves").forGetter(Encounter::waves),
                BlockPos.CODEC.listOf().optionalFieldOf("seal", List.of()).forGetter(Encounter::seal),
                BlockState.CODEC.optionalFieldOf("seal_block", net.minecraft.world.level.block.Blocks.IRON_BARS.defaultBlockState())
                        .forGetter(Encounter::sealBlock),
                Codec.BOOL.optionalFieldOf("required", false).forGetter(Encounter::required),
                Codec.BOOL.optionalFieldOf("boss", false).forGetter(Encounter::boss),
                Codec.STRING.optionalFieldOf("boss_bar").forGetter(Encounter::bossBar),
                Codec.STRING.optionalFieldOf("title").forGetter(Encounter::title),
                Codec.STRING.optionalFieldOf("cleared_message").forGetter(Encounter::clearedMessage)
        ).apply(i, Encounter::new));

        /** Is this structure-relative position inside the box? */
        public boolean contains(BlockPos rel) {
            return rel.getX() >= min.getX() && rel.getX() <= max.getX()
                    && rel.getY() >= min.getY() && rel.getY() <= max.getY()
                    && rel.getZ() >= min.getZ() && rel.getZ() <= max.getZ();
        }
    }

    /** Cells that change to their open block once {@code when} holds. */
    public record Gate(String id, List<GateCell> cells, Condition when, Optional<String> message) {
        public static final Codec<Gate> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("id").forGetter(Gate::id),
                GateCell.CODEC.listOf().fieldOf("cells").forGetter(Gate::cells),
                Condition.CODEC.fieldOf("when").forGetter(Gate::when),
                Codec.STRING.optionalFieldOf("message").forGetter(Gate::message)
        ).apply(i, Gate::new));
    }

    public record GateCell(BlockPos pos, BlockState open) {
        public static final Codec<GateCell> CODEC = RecordCodecBuilder.create(i -> i.group(
                BlockPos.CODEC.fieldOf("pos").forGetter(GateCell::pos),
                BlockState.CODEC.fieldOf("open").forGetter(GateCell::open)
        ).apply(i, GateCell::new));
    }

    /** All parts must hold: the named encounter cleared, and every block check matching. */
    public record Condition(Optional<String> encounter, List<BlockCheck> blocks) {
        public static final Codec<Condition> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.optionalFieldOf("encounter").forGetter(Condition::encounter),
                BlockCheck.CODEC.listOf().optionalFieldOf("blocks", List.of()).forGetter(Condition::blocks)
        ).apply(i, Condition::new));
    }

    /** The block at {@code pos} is {@code block} with every listed property at the given value. */
    public record BlockCheck(BlockPos pos, ResourceLocation block, Map<String, String> properties) {
        public static final Codec<BlockCheck> CODEC = RecordCodecBuilder.create(i -> i.group(
                BlockPos.CODEC.fieldOf("pos").forGetter(BlockCheck::pos),
                ResourceLocation.CODEC.fieldOf("block").forGetter(BlockCheck::block),
                Codec.unboundedMap(Codec.STRING, Codec.STRING).optionalFieldOf("properties", Map.of()).forGetter(BlockCheck::properties)
        ).apply(i, BlockCheck::new));
    }

    /** A mob placed at a fixed spot when the dungeon opens. */
    public record Guardian(BlockPos pos, SpawnEntry mob) {
        public static final Codec<Guardian> CODEC = RecordCodecBuilder.create(i -> i.group(
                BlockPos.CODEC.fieldOf("pos").forGetter(Guardian::pos),
                SpawnEntry.CODEC.fieldOf("mob").forGetter(Guardian::mob)
        ).apply(i, Guardian::new));
    }
}
