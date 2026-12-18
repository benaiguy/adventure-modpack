package net.adventurepack.incursions.content;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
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
                                List<Encounter> encounters, List<Gate> gates, int randomWeight, int minTier, Extras extras) {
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
            Codec.intRange(0, 100).optionalFieldOf("min_tier", 0).forGetter(DungeonDefinition::minTier),
            Extras.MAP_CODEC.forGetter(DungeonDefinition::extras)
    ).apply(i, DungeonDefinition::new));

    public List<Sequence> sequences() {
        return extras.sequences();
    }

    public List<Breakable> breakables() {
        return extras.breakables();
    }

    public List<Secret> secrets() {
        return extras.secrets();
    }

    /**
     * Newer parts of a dungeon file, in the same JSON object (a record codec takes at most 16 fields).
     * {@code size}: XS, S, M, L, XL or HUGE (see docs/dungeon-authoring.md); only informative.
     */
    public record Extras(List<Sequence> sequences, List<Breakable> breakables, List<Secret> secrets, Optional<String> size) {
        public static final MapCodec<Extras> MAP_CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
                Sequence.CODEC.listOf().optionalFieldOf("sequences", List.of()).forGetter(Extras::sequences),
                Breakable.CODEC.listOf().optionalFieldOf("breakables", List.of()).forGetter(Extras::breakables),
                Secret.CODEC.listOf().optionalFieldOf("secrets", List.of()).forGetter(Extras::secrets),
                Codec.STRING.optionalFieldOf("size").forGetter(Extras::size)
        ).apply(i, Extras::new));
    }

    public Optional<Encounter> encounter(String id) {
        return encounters.stream().filter(e -> e.id().equals(id)).findFirst();
    }

    /** A fight that starts when a player walks into its box. */
    public record Encounter(String id, BlockPos min, BlockPos max, List<List<Guardian>> waves, List<BlockPos> seal,
                            BlockState sealBlock, boolean required, boolean boss, Optional<String> bossBar, Optional<String> title,
                            Optional<String> clearedMessage, Optional<Condition> until, Optional<BossScript> script) {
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
                Codec.STRING.optionalFieldOf("cleared_message").forGetter(Encounter::clearedMessage),
                Condition.CODEC.optionalFieldOf("until").forGetter(Encounter::until),
                BossScript.CODEC.optionalFieldOf("boss_script").forGetter(Encounter::script)
        ).apply(i, Encounter::new));

        /** Is this structure-relative position inside the box? */
        public boolean contains(BlockPos rel) {
            return inBox(min, max, rel);
        }
    }

    /**
     * Cells that change to their open block once {@code when} holds, plus any {@code actions}. A plain gate
     * fires once and for good. {@code repeat}: it fires again every time {@code when} turns true again
     * (a trap, a chime, a tide), at most once per {@code cooldown_ticks}. {@code hold_ticks}: {@code when}
     * must hold that long without a break first (stand on the scale for 3 seconds).
     */
    public record Gate(String id, List<GateCell> cells, Condition when, Optional<String> message, List<Action> actions,
                       boolean repeat, int holdTicks, int cooldownTicks) {
        public static final Codec<Gate> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("id").forGetter(Gate::id),
                GateCell.CODEC.listOf().optionalFieldOf("cells", List.of()).forGetter(Gate::cells),
                Condition.CODEC.fieldOf("when").forGetter(Gate::when),
                Codec.STRING.optionalFieldOf("message").forGetter(Gate::message),
                Action.CODEC.listOf().optionalFieldOf("actions", List.of()).forGetter(Gate::actions),
                Codec.BOOL.optionalFieldOf("repeat", false).forGetter(Gate::repeat),
                Codec.intRange(0, 72000).optionalFieldOf("hold_ticks", 0).forGetter(Gate::holdTicks),
                Codec.intRange(0, 72000).optionalFieldOf("cooldown_ticks", 0).forGetter(Gate::cooldownTicks)
        ).apply(i, Gate::new));
    }

    public record GateCell(BlockPos pos, BlockState open) {
        /** A block from a mod that isn't loaded (Create in the GameTest server) becomes air, not a load failure. */
        static final Codec<BlockState> LENIENT_STATE = BlockState.CODEC.orElse(
                (java.util.function.Consumer<String>) err -> net.adventurepack.incursions.Incursions.LOGGER.warn("Incursions: dungeon block skipped: {}", err),
                net.minecraft.world.level.block.Blocks.AIR.defaultBlockState());
        public static final Codec<GateCell> CODEC = RecordCodecBuilder.create(i -> i.group(
                BlockPos.CODEC.fieldOf("pos").forGetter(GateCell::pos),
                LENIENT_STATE.fieldOf("open").forGetter(GateCell::open)
        ).apply(i, GateCell::new));
    }

    /**
     * Every part that is present must hold: the named encounter cleared, every block check matching, every
     * power check in range, every entity check met, every flag set, every touched block touched lately,
     * every {@code all} condition, at least one {@code any} condition, and {@code not} false. A condition
     * with no parts never holds.
     */
    public record Condition(Optional<String> encounter, List<BlockCheck> blocks, List<PowerCheck> power, List<EntityCheck> entities,
                            List<String> flags, List<TouchCheck> touched, List<Condition> all, List<Condition> any,
                            Optional<Condition> not) {
        public static final Codec<Condition> CODEC = Codec.recursive("condition", self -> RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.optionalFieldOf("encounter").forGetter(Condition::encounter),
                BlockCheck.CODEC.listOf().optionalFieldOf("blocks", List.of()).forGetter(Condition::blocks),
                PowerCheck.CODEC.listOf().optionalFieldOf("power", List.of()).forGetter(Condition::power),
                EntityCheck.CODEC.listOf().optionalFieldOf("entities", List.of()).forGetter(Condition::entities),
                Codec.STRING.listOf().optionalFieldOf("flags", List.of()).forGetter(Condition::flags),
                TouchCheck.CODEC.listOf().optionalFieldOf("touched", List.of()).forGetter(Condition::touched),
                self.listOf().optionalFieldOf("all", List.of()).forGetter(Condition::all),
                self.listOf().optionalFieldOf("any", List.of()).forGetter(Condition::any),
                self.optionalFieldOf("not").forGetter(Condition::not)
        ).apply(i, Condition::new)));

        public boolean isEmpty() {
            return encounter.isEmpty() && blocks.isEmpty() && power.isEmpty() && entities.isEmpty() && flags.isEmpty()
                    && touched.isEmpty() && all.isEmpty() && any.isEmpty() && not.isEmpty();
        }
    }

    /** The redstone signal reaching {@code pos} is between {@code min} and {@code max}. */
    public record PowerCheck(BlockPos pos, int min, int max) {
        public static final Codec<PowerCheck> CODEC = RecordCodecBuilder.create(i -> i.group(
                BlockPos.CODEC.fieldOf("pos").forGetter(PowerCheck::pos),
                Codec.intRange(0, 15).optionalFieldOf("min", 1).forGetter(PowerCheck::min),
                Codec.intRange(0, 15).optionalFieldOf("max", 15).forGetter(PowerCheck::max)
        ).apply(i, PowerCheck::new));
    }

    /**
     * At least {@code count} matching things inside the box: living players ({@code players}), the boss of
     * encounter {@code boss}, mobs of type {@code entity}, or dropped items of {@code item} (counting the
     * stacks' sizes). Without a filter, any living mob that isn't a player.
     */
    public record EntityCheck(BlockPos min, BlockPos max, Optional<ResourceLocation> entity, Optional<ResourceLocation> item,
                              int count, Optional<String> boss, boolean players) {
        public static final Codec<EntityCheck> CODEC = RecordCodecBuilder.create(i -> i.group(
                BlockPos.CODEC.fieldOf("min").forGetter(EntityCheck::min),
                BlockPos.CODEC.fieldOf("max").forGetter(EntityCheck::max),
                ResourceLocation.CODEC.optionalFieldOf("entity").forGetter(EntityCheck::entity),
                ResourceLocation.CODEC.optionalFieldOf("item").forGetter(EntityCheck::item),
                Codec.intRange(1, 4096).optionalFieldOf("count", 1).forGetter(EntityCheck::count),
                Codec.STRING.optionalFieldOf("boss").forGetter(EntityCheck::boss),
                Codec.BOOL.optionalFieldOf("players", false).forGetter(EntityCheck::players)
        ).apply(i, EntityCheck::new));
    }

    /** A player struck (swing or arrow) or used (right-click) the block at {@code pos} in the last {@code within} ticks. */
    public record TouchCheck(BlockPos pos, int within) {
        public static final Codec<TouchCheck> CODEC = RecordCodecBuilder.create(i -> i.group(
                BlockPos.CODEC.fieldOf("pos").forGetter(TouchCheck::pos),
                Codec.intRange(1, 1200).optionalFieldOf("within", 5).forGetter(TouchCheck::within)
        ).apply(i, TouchCheck::new));
    }

    /**
     * Something a gate, a sequence or a boss does. {@code type}: {@code set_flag}/{@code clear_flag} (flag),
     * {@code place} (cells: put each block), {@code drop} (positions: those blocks fall; a falling block that
     * lands on a boss with {@code crush} counts as a hit), {@code spawn} (mobs; joined to {@code encounter}
     * if it's being fought), {@code message}/{@code title} (text), {@code sound} (sound at positions[0], or
     * to every run member), {@code reset_sequence} (sequence), {@code cycle} (cells sharing a position are its states in order: the block
     * moves on to the next one), {@code take} (one {@code item} from the box
     * positions[0]..positions[1]: a loose stack first, else a player standing there; a part fitted into the
     * dungeon is used up, not kept).
     */
    public record Action(String type, Optional<String> flag, List<GateCell> cells, List<BlockPos> positions, List<Guardian> mobs,
                         Optional<String> encounter, Optional<String> text, Optional<ResourceLocation> sound, float volume, float pitch,
                         Optional<String> sequence, Optional<ResourceLocation> item) {
        public static final Codec<Action> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("type").forGetter(Action::type),
                Codec.STRING.optionalFieldOf("flag").forGetter(Action::flag),
                GateCell.CODEC.listOf().optionalFieldOf("cells", List.of()).forGetter(Action::cells),
                BlockPos.CODEC.listOf().optionalFieldOf("positions", List.of()).forGetter(Action::positions),
                Guardian.CODEC.listOf().optionalFieldOf("mobs", List.of()).forGetter(Action::mobs),
                Codec.STRING.optionalFieldOf("encounter").forGetter(Action::encounter),
                Codec.STRING.optionalFieldOf("text").forGetter(Action::text),
                ResourceLocation.CODEC.optionalFieldOf("sound").forGetter(Action::sound),
                Codec.floatRange(0, 16).optionalFieldOf("volume", 1F).forGetter(Action::volume),
                Codec.floatRange(0.5F, 2F).optionalFieldOf("pitch", 1F).forGetter(Action::pitch),
                Codec.STRING.optionalFieldOf("sequence").forGetter(Action::sequence),
                ResourceLocation.CODEC.optionalFieldOf("item").forGetter(Action::item)
        ).apply(i, Action::new));
    }

    /**
     * An ordered puzzle: the steps must turn true in this order. A step turning true out of turn fails the
     * attempt: progress goes back to the start and {@code fail} runs (put levers back, a buzz, a trap).
     * The last step sets {@code flag} (default: the id) for gates to check, and runs {@code done}.
     */
    public record Sequence(String id, List<Condition> steps, Optional<String> flag, List<Action> fail, List<Action> done) {
        public static final Codec<Sequence> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("id").forGetter(Sequence::id),
                Condition.CODEC.listOf().fieldOf("steps").forGetter(Sequence::steps),
                Codec.STRING.optionalFieldOf("flag").forGetter(Sequence::flag),
                Action.CODEC.listOf().optionalFieldOf("fail", List.of()).forGetter(Sequence::fail),
                Action.CODEC.listOf().optionalFieldOf("done", List.of()).forGetter(Sequence::done)
        ).apply(i, Sequence::new));

        public String doneFlag() {
            return flag.orElse(id);
        }
    }

    /**
     * Blocks players can break in the rift by hitting them ({@code hits} swings; an arrow counts double).
     * All cells go at once (a cracked wall). Spawners anywhere in a dungeon break the same way without
     * being listed. Breaking sets the flag {@code broken:<id>}.
     */
    public record Breakable(String id, List<BlockPos> cells, int hits) {
        public static final Codec<Breakable> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("id").forGetter(Breakable::id),
                BlockPos.CODEC.listOf().fieldOf("cells").forGetter(Breakable::cells),
                Codec.intRange(1, 100).optionalFieldOf("hits", 3).forGetter(Breakable::hits)
        ).apply(i, Breakable::new));
    }

    /** A secret spot: the first player to step into the box finds it. */
    public record Secret(String id, BlockPos min, BlockPos max, Optional<String> message) {
        public static final Codec<Secret> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("id").forGetter(Secret::id),
                BlockPos.CODEC.fieldOf("min").forGetter(Secret::min),
                BlockPos.CODEC.fieldOf("max").forGetter(Secret::max),
                Codec.STRING.optionalFieldOf("message").forGetter(Secret::message)
        ).apply(i, Secret::new));
    }

    /**
     * How a boss fights beyond its own AI. The boss is the wave entry marked {@code "boss": true}.
     * <ul>
     * <li>{@code shield}: nothing hurts the boss unless this condition holds; with {@code vulnerable_ticks}
     *     the boss is open for that long each time the condition turns true, then {@code shield_reset} runs.</li>
     * <li>{@code hits}: weapons do nothing; the boss loses 1/hits of its health each time a {@code hazards}
     *     condition turns true or (with {@code crush}) a dropped block lands on it; then {@code after_hit}
     *     runs and it is put back at {@code return_to}.</li>
     * <li>{@code phases}: actions at health fractions (0.66, 0.33...), highest first.</li>
     * <li>{@code abilities}: extra moves (see {@link Ability}).</li>
     * </ul>
     */
    public record BossScript(Optional<Condition> shield, int vulnerableTicks, List<Action> shieldReset, int hits, List<Condition> hazards,
                             boolean crush, List<Action> afterHit, Optional<BlockPos> returnTo, List<BossPhase> phases,
                             List<Ability> abilities, Optional<String> exposedMessage) {
        public static final Codec<BossScript> CODEC = RecordCodecBuilder.create(i -> i.group(
                Condition.CODEC.optionalFieldOf("shield").forGetter(BossScript::shield),
                Codec.intRange(0, 72000).optionalFieldOf("vulnerable_ticks", 0).forGetter(BossScript::vulnerableTicks),
                Action.CODEC.listOf().optionalFieldOf("shield_reset", List.of()).forGetter(BossScript::shieldReset),
                Codec.intRange(0, 20).optionalFieldOf("hits", 0).forGetter(BossScript::hits),
                Condition.CODEC.listOf().optionalFieldOf("hazards", List.of()).forGetter(BossScript::hazards),
                Codec.BOOL.optionalFieldOf("crush", false).forGetter(BossScript::crush),
                Action.CODEC.listOf().optionalFieldOf("after_hit", List.of()).forGetter(BossScript::afterHit),
                BlockPos.CODEC.optionalFieldOf("return_to").forGetter(BossScript::returnTo),
                BossPhase.CODEC.listOf().optionalFieldOf("phases", List.of()).forGetter(BossScript::phases),
                Ability.CODEC.listOf().optionalFieldOf("abilities", List.of()).forGetter(BossScript::abilities),
                Codec.STRING.optionalFieldOf("exposed_message").forGetter(BossScript::exposedMessage)
        ).apply(i, BossScript::new));
    }

    public record BossPhase(float at, List<Action> actions, Optional<String> message) {
        public static final Codec<BossPhase> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0, 1).fieldOf("at").forGetter(BossPhase::at),
                Action.CODEC.listOf().optionalFieldOf("actions", List.of()).forGetter(BossPhase::actions),
                Codec.STRING.optionalFieldOf("message").forGetter(BossPhase::message)
        ).apply(i, BossPhase::new));
    }

    /**
     * An extra boss move, used every {@code every} ticks from phase {@code from_phase} on, while the boss is
     * {@code when} ("always", "shielded" or "exposed"). Types: {@code blink} (teleport to one of
     * {@code points}), {@code summon} (spawn {@code mobs} while fewer than {@code max} adds live),
     * {@code shockwave} (knock players within {@code radius} away with {@code strength}, {@code amount}
     * damage), {@code perch} (while shielded, held still at a point, invisible with {@code hide}; drops when
     * exposed), {@code regen} (heal {@code amount}), {@code aggro} (always hunts the nearest player),
     * {@code leap} (jumps at its target).
     */
    public record Ability(String type, int every, List<BlockPos> points, List<Guardian> mobs, int max, float radius, float strength,
                          float amount, String when, int fromPhase, boolean hide) {
        public static final Codec<Ability> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("type").forGetter(Ability::type),
                Codec.intRange(1, 72000).optionalFieldOf("every", 100).forGetter(Ability::every),
                BlockPos.CODEC.listOf().optionalFieldOf("points", List.of()).forGetter(Ability::points),
                Guardian.CODEC.listOf().optionalFieldOf("mobs", List.of()).forGetter(Ability::mobs),
                Codec.intRange(0, 64).optionalFieldOf("max", 4).forGetter(Ability::max),
                Codec.floatRange(0, 64).optionalFieldOf("radius", 6F).forGetter(Ability::radius),
                Codec.floatRange(0, 10).optionalFieldOf("strength", 1F).forGetter(Ability::strength),
                Codec.floatRange(0, 1000).optionalFieldOf("amount", 2F).forGetter(Ability::amount),
                Codec.STRING.optionalFieldOf("when", "always").forGetter(Ability::when),
                Codec.intRange(0, 20).optionalFieldOf("from_phase", 0).forGetter(Ability::fromPhase),
                Codec.BOOL.optionalFieldOf("hide", false).forGetter(Ability::hide)
        ).apply(i, Ability::new));
    }

    public static boolean inBox(BlockPos min, BlockPos max, BlockPos rel) {
        return rel.getX() >= Math.min(min.getX(), max.getX()) && rel.getX() <= Math.max(min.getX(), max.getX())
                && rel.getY() >= Math.min(min.getY(), max.getY()) && rel.getY() <= Math.max(min.getY(), max.getY())
                && rel.getZ() >= Math.min(min.getZ(), max.getZ()) && rel.getZ() <= Math.max(min.getZ(), max.getZ());
    }

    /** The block at {@code pos} is {@code block} with every listed property at the given value. */
    public record BlockCheck(BlockPos pos, ResourceLocation block, Map<String, String> properties) {
        public static final Codec<BlockCheck> CODEC = RecordCodecBuilder.create(i -> i.group(
                BlockPos.CODEC.fieldOf("pos").forGetter(BlockCheck::pos),
                ResourceLocation.CODEC.fieldOf("block").forGetter(BlockCheck::block),
                Codec.unboundedMap(Codec.STRING, Codec.STRING).optionalFieldOf("properties", Map.of()).forGetter(BlockCheck::properties)
        ).apply(i, BlockCheck::new));
    }

    /**
     * A mob placed at a fixed spot (when the dungeon opens, or in a wave). {@code boss}: the encounter's boss.
     * {@code attributes}: multipliers on its base attributes, e.g. {@code {"minecraft:generic.attack_damage": 0.4}}
     * (an iron golem boss that shouldn't one-shot early-game players).
     */
    public record Guardian(BlockPos pos, SpawnEntry mob, boolean boss, Map<ResourceLocation, Float> attributes) {
        public static final Codec<Guardian> CODEC = RecordCodecBuilder.create(i -> i.group(
                BlockPos.CODEC.fieldOf("pos").forGetter(Guardian::pos),
                SpawnEntry.CODEC.fieldOf("mob").forGetter(Guardian::mob),
                Codec.BOOL.optionalFieldOf("boss", false).forGetter(Guardian::boss),
                Codec.unboundedMap(ResourceLocation.CODEC, Codec.floatRange(0.01F, 100F)).optionalFieldOf("attributes", Map.of())
                        .forGetter(Guardian::attributes)
        ).apply(i, Guardian::new));
    }
}
