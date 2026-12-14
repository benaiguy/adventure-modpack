package net.adventurepack.incursions;

import net.neoforged.neoforge.common.ModConfigSpec;

/**
 * Server config: {@code <world>/serverconfig/incursions-server.toml}. A copy in the pack's
 * {@code defaultconfigs/} folder becomes the default for new worlds. Values are read live, so a change
 * applies on the next check. Getters fall back to the defaults until the file has loaded.
 */
public final class IncursionsConfig {
    public static final ModConfigSpec SPEC;

    public static final ModConfigSpec.IntValue COOLDOWN_NIGHTS;
    public static final ModConfigSpec.IntValue NIGHTLY_CHANCE_STEP;
    public static final ModConfigSpec.IntValue MIN_PLAYERS;
    public static final ModConfigSpec.BooleanValue RAID_BLOCK_DAMAGE;
    public static final ModConfigSpec.BooleanValue GLOWING_RAID_MOBS;
    public static final ModConfigSpec.IntValue HUNT_RANGE;
    public static final ModConfigSpec.IntValue WIPE_WINDOW_SECONDS;
    public static final ModConfigSpec.IntValue FAILED_RUN_WAVE_BOOST;
    public static final ModConfigSpec.IntValue CORRUPTION_MAX_BLOCKS;
    public static final ModConfigSpec.IntValue LOOT_DUNGEON_CHANCE;
    public static final ModConfigSpec.IntValue OMEN_CHANCE;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        b.comment("Automatic rifts. They only open at night, never for story raids, and only while the schedule is on",
                "(/incursion schedule on). Manual starts (/incursion start, /incursion next, quests) skip all of this.").push("schedule");
        COOLDOWN_NIGHTS = b.comment("Nights after a rift ends before the nightly chance starts. Only nights with enough players online count.")
                .translation("incursions.configuration.cooldownNights")
                .defineInRange("cooldownNights", 2, 0, 30);
        NIGHTLY_CHANCE_STEP = b.comment("After the cooldown, the chance of a rift on each counted night grows by this many percent:",
                        "25 means 25% on the first night, 50% on the next, then 75%, then 100%.")
                .translation("incursions.configuration.nightlyChanceStep")
                .defineInRange("nightlyChanceStep", 25, 1, 100);
        MIN_PLAYERS = b.comment("Players that must be online for a night to count and for an automatic rift to open.")
                .translation("incursions.configuration.minPlayers")
                .defineInRange("minPlayers", 3, 1, 100);
        b.pop();

        b.push("raids");
        RAID_BLOCK_DAMAGE = b.comment("Raid mobs can break blocks (creeper blasts, breaching mobs). Blocks in Sable contraptions",
                        "(airships and other physics builds) are always protected.")
                .translation("incursions.configuration.raidBlockDamage")
                .define("raidBlockDamage", true);
        GLOWING_RAID_MOBS = b.comment("Raid mobs glow (outlined through walls) so they're easy to find. Dungeon guardians never glow.")
                .translation("incursions.configuration.glowingRaidMobs")
                .define("glowingRaidMobs", true);
        HUNT_RANGE = b.comment("Raid mobs always know where players are within this many blocks: they lock on to the nearest",
                        "player in survival or adventure, see them or not, and keep chasing. Higher costs more pathfinding.")
                .translation("incursions.configuration.huntRange")
                .defineInRange("huntRange", 128, 16, 256);
        b.pop();

        b.push("dungeons");
        WIPE_WINDOW_SECONDS = b.comment("A dungeon run fails when every player inside has died within this many seconds of each other.")
                .translation("incursions.configuration.wipeWindowSeconds")
                .defineInRange("wipeWindowSeconds", 20, 1, 600);
        FAILED_RUN_WAVE_BOOST = b.comment("Each failed run makes the raid at that portal this many tiers stronger when it reopens",
                        "(about +25% mobs and +15% health per tier). The dungeon behind it keeps its difficulty.")
                .translation("incursions.configuration.failedRunWaveBoost")
                .defineInRange("failedRunWaveBoost", 1, 0, 10);
        CORRUPTION_MAX_BLOCKS = b.comment("Most ground blocks a closed portal turns into rift stone around itself. 0 turns corruption off.",
                        "Everything it changed goes back when the rift is finally sealed.")
                .translation("incursions.configuration.corruptionMaxBlocks")
                .defineInRange("corruptionMaxBlocks", 200, 0, 2000);
        LOOT_DUNGEON_CHANCE = b.comment("Chance, in percent, that a won random rift (a raid from the nightly pool, not a story raid)",
                        "holds open into a loot dungeon instead of collapsing. 0 turns loot dungeons off. Story dungeons are never picked.")
                .translation("incursions.configuration.lootDungeonChance")
                .defineInRange("lootDungeonChance", 50, 0, 100);
        b.pop();

        b.push("story");
        OMEN_CHANCE = b.comment("Chance, in percent, that an everyday action earns a small story omen in chat. 0 turns omens off.")
                .translation("incursions.configuration.omenChance")
                .defineInRange("omenChance", 4, 0, 100);
        b.pop();
        SPEC = b.build();
    }

    private IncursionsConfig() {}

    public static int cooldownNights() {
        return SPEC.isLoaded() ? COOLDOWN_NIGHTS.getAsInt() : COOLDOWN_NIGHTS.getDefault();
    }

    public static int nightlyChanceStep() {
        return SPEC.isLoaded() ? NIGHTLY_CHANCE_STEP.getAsInt() : NIGHTLY_CHANCE_STEP.getDefault();
    }

    public static int minPlayers() {
        return SPEC.isLoaded() ? MIN_PLAYERS.getAsInt() : MIN_PLAYERS.getDefault();
    }

    public static boolean raidBlockDamage() {
        return SPEC.isLoaded() ? RAID_BLOCK_DAMAGE.getAsBoolean() : RAID_BLOCK_DAMAGE.getDefault();
    }

    public static int wipeWindowTicks() {
        return 20 * (SPEC.isLoaded() ? WIPE_WINDOW_SECONDS.getAsInt() : WIPE_WINDOW_SECONDS.getDefault());
    }

    public static int failedRunWaveBoost() {
        return SPEC.isLoaded() ? FAILED_RUN_WAVE_BOOST.getAsInt() : FAILED_RUN_WAVE_BOOST.getDefault();
    }

    public static int corruptionMaxBlocks() {
        return SPEC.isLoaded() ? CORRUPTION_MAX_BLOCKS.getAsInt() : CORRUPTION_MAX_BLOCKS.getDefault();
    }

    public static int lootDungeonChance() {
        return SPEC.isLoaded() ? LOOT_DUNGEON_CHANCE.getAsInt() : LOOT_DUNGEON_CHANCE.getDefault();
    }

    public static int omenChance() {
        return SPEC.isLoaded() ? OMEN_CHANCE.getAsInt() : OMEN_CHANCE.getDefault();
    }

    /** Changes an int setting from a command and writes the file. False if the file isn't loaded. */
    public static boolean set(ModConfigSpec.IntValue value, int v) {
        if (!SPEC.isLoaded()) return false;
        value.set(v);
        SPEC.save();
        return true;
    }

    public static boolean set(ModConfigSpec.BooleanValue value, boolean v) {
        if (!SPEC.isLoaded()) return false;
        value.set(v);
        SPEC.save();
        return true;
    }

    public static int huntRange() {
        return SPEC.isLoaded() ? HUNT_RANGE.getAsInt() : HUNT_RANGE.getDefault();
    }

    public static boolean glowingRaidMobs() {
        return SPEC.isLoaded() ? GLOWING_RAID_MOBS.getAsBoolean() : GLOWING_RAID_MOBS.getDefault();
    }
}
