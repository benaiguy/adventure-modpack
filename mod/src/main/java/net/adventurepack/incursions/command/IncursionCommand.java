package net.adventurepack.incursions.command;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import java.util.List;
import javax.annotation.Nullable;
import net.adventurepack.incursions.IncursionsConfig;
import net.adventurepack.incursions.content.IncursionContent;
import net.adventurepack.incursions.incursion.Incursion;
import net.adventurepack.incursions.incursion.IncursionManager;
import net.adventurepack.incursions.incursion.Difficulty;
import net.adventurepack.incursions.incursion.IncursionSavedData;
import net.adventurepack.incursions.incursion.IncursionSchedule;
import net.adventurepack.incursions.incursion.IncursionScheduler;
import net.adventurepack.incursions.test.SelfTest;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.commands.ReloadCommand;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/** {@code /incursion ...}: admin controls. Needs permission level 2 (op). */
public final class IncursionCommand {
    private static final SuggestionProvider<CommandSourceStack> RAIDS =
            (ctx, b) -> SharedSuggestionProvider.suggestResource(IncursionContent.raids().keySet(), b);
    private static final SuggestionProvider<CommandSourceStack> DUNGEONS =
            (ctx, b) -> SharedSuggestionProvider.suggestResource(IncursionContent.dungeons().keySet(), b);
    private static final SuggestionProvider<CommandSourceStack> OUTCOMES =
            (ctx, b) -> SharedSuggestionProvider.suggest(List.of("win", "lose", "cancel"), b);

    private IncursionCommand() {}

    public static void onRegisterCommands(RegisterCommandsEvent event) {
        register(event.getDispatcher());
    }

    public static void register(CommandDispatcher<CommandSourceStack> dispatcher) {
        dispatcher.register(Commands.literal("incursion")
                .requires(s -> s.hasPermission(2))
                .then(Commands.literal("start")
                        .then(Commands.argument("raid", ResourceLocationArgument.id()).suggests(RAIDS)
                                .executes(ctx -> start(ctx, null))
                                .then(Commands.argument("pos", BlockPosArgument.blockPos())
                                        .executes(ctx -> start(ctx, BlockPosArgument.getBlockPos(ctx, "pos"))))))
                .then(Commands.literal("status").executes(IncursionCommand::status))
                .then(Commands.literal("list").executes(IncursionCommand::list))
                .then(Commands.literal("end")
                        .then(Commands.argument("outcome", StringArgumentType.word()).suggests(OUTCOMES)
                                .executes(ctx -> end(ctx, -1))
                                .then(Commands.argument("id", IntegerArgumentType.integer(1))
                                        .executes(ctx -> end(ctx, IntegerArgumentType.getInteger(ctx, "id"))))))
                .then(Commands.literal("dungeon")
                        .then(Commands.literal("open")
                                .then(Commands.argument("dungeon", ResourceLocationArgument.id()).suggests(DUNGEONS)
                                        .executes(ctx -> openDungeon(ctx, -1))
                                        .then(Commands.argument("id", IntegerArgumentType.integer(1))
                                                .executes(ctx -> openDungeon(ctx, IntegerArgumentType.getInteger(ctx, "id")))))))
                .then(Commands.literal("schedule")
                        .executes(IncursionCommand::scheduleStatus)
                        .then(Commands.literal("on").executes(ctx -> scheduleEnable(ctx, true)))
                        .then(Commands.literal("off").executes(ctx -> scheduleEnable(ctx, false)))
                        .then(Commands.literal("tonight").executes(IncursionCommand::scheduleTonight))
                        .then(Commands.literal("players")
                                .then(Commands.argument("count", IntegerArgumentType.integer(1, 100))
                                        .executes(ctx -> scheduleConfig(ctx, IncursionsConfig.MIN_PLAYERS, IntegerArgumentType.getInteger(ctx, "count"),
                                                "Automatic rifts now need at least %d player(s) online."))))
                        .then(Commands.literal("cooldown")
                                .then(Commands.argument("nights", IntegerArgumentType.integer(0, 30))
                                        .executes(ctx -> scheduleConfig(ctx, IncursionsConfig.COOLDOWN_NIGHTS, IntegerArgumentType.getInteger(ctx, "nights"),
                                                "Rifts now wait %d night(s) after the last one before the nightly chance starts."))))
                        .then(Commands.literal("chance")
                                .then(Commands.argument("percentPerNight", IntegerArgumentType.integer(1, 100))
                                        .executes(ctx -> scheduleConfig(ctx, IncursionsConfig.NIGHTLY_CHANCE_STEP, IntegerArgumentType.getInteger(ctx, "percentPerNight"),
                                                "After the cooldown, the nightly rift chance now grows by %d%% per night."))))
                        .then(Commands.literal("loot")
                                .then(Commands.argument("percent", IntegerArgumentType.integer(0, 100))
                                        .executes(ctx -> scheduleConfig(ctx, IncursionsConfig.LOOT_DUNGEON_CHANCE, IntegerArgumentType.getInteger(ctx, "percent"),
                                                "A won random rift now holds open into a loot dungeon %d%% of the time.")))))
                .then(Commands.literal("damage")
                        .executes(IncursionCommand::damageStatus)
                        .then(Commands.literal("on").executes(ctx -> damageSet(ctx, true)))
                        .then(Commands.literal("off").executes(ctx -> damageSet(ctx, false))))
                .then(Commands.literal("timing")
                        .executes(IncursionCommand::timingStatus)
                        .then(Commands.literal("countdown")
                                .then(Commands.literal("default").executes(ctx -> scheduleConfig(ctx, IncursionsConfig.COUNTDOWN_SECONDS, -1,
                                        "Raid countdowns now use each raid's own length.")))
                                .then(Commands.argument("seconds", IntegerArgumentType.integer(0, 3600))
                                        .executes(ctx -> scheduleConfig(ctx, IncursionsConfig.COUNTDOWN_SECONDS, IntegerArgumentType.getInteger(ctx, "seconds"),
                                                "Every raid now counts down %d seconds before its first wave."))))
                        .then(Commands.literal("waves")
                                .then(Commands.literal("default").executes(ctx -> scheduleConfig(ctx, IncursionsConfig.WAVE_DELAY_SECONDS, -1,
                                        "The pause between waves now comes from each raid's own file.")))
                                .then(Commands.argument("seconds", IntegerArgumentType.integer(0, 3600))
                                        .executes(ctx -> scheduleConfig(ctx, IncursionsConfig.WAVE_DELAY_SECONDS, IntegerArgumentType.getInteger(ctx, "seconds"),
                                                "The next wave now comes %d seconds after the last one is wiped out."))))
                        .then(Commands.literal("warning")
                                .then(Commands.argument("seconds", IntegerArgumentType.integer(0, 600))
                                        .executes(ctx -> scheduleConfig(ctx, IncursionsConfig.RIFT_WARNING_SECONDS, IntegerArgumentType.getInteger(ctx, "seconds"),
                                                "The chat warning now goes out %d seconds before a scheduled rift (0 = no warning).")))))
                .then(Commands.literal("next").executes(IncursionCommand::next))
                .then(Commands.literal("queue")
                        .executes(IncursionCommand::queueList)
                        .then(Commands.literal("add")
                                .then(Commands.argument("raid", ResourceLocationArgument.id()).suggests(RAIDS)
                                        .executes(IncursionCommand::queueAdd)))
                        .then(Commands.literal("clear").executes(IncursionCommand::queueClear)))
                .then(Commands.literal("tier")
                        .executes(IncursionCommand::tierStatus)
                        .then(Commands.literal("set")
                                .then(Commands.argument("tier", IntegerArgumentType.integer(0, Difficulty.MAX_TIER))
                                        .executes(ctx -> tierSet(ctx, IntegerArgumentType.getInteger(ctx, "tier")))))
                        .then(Commands.literal("auto")
                                .then(Commands.literal("off").executes(ctx -> tierAuto(ctx, 0)))
                                .then(Commands.argument("everySealed", IntegerArgumentType.integer(1, 100))
                                        .executes(ctx -> tierAuto(ctx, IntegerArgumentType.getInteger(ctx, "everySealed"))))))
                .then(Commands.literal("reload").executes(IncursionCommand::reload))
                .then(Commands.literal("selftest").executes(IncursionCommand::selfTest)));
    }

    private static int start(CommandContext<CommandSourceStack> ctx, @Nullable BlockPos pos) {
        CommandSourceStack source = ctx.getSource();
        ResourceLocation raid = ResourceLocationArgument.getId(ctx, "raid");
        if (IncursionContent.raid(raid).isEmpty()) {
            source.sendFailure(Component.literal("Unknown raid " + raid + ". Try /incursion list."));
            return 0;
        }
        ServerLevel level = source.getLevel();
        BlockPos at = pos;
        boolean exact = pos != null;
        if (at == null) {
            ServerPlayer player = source.getPlayer();
            if (player == null) {
                List<ServerPlayer> online = source.getServer().getPlayerList().getPlayers();
                if (online.isEmpty()) {
                    source.sendFailure(Component.literal("No players online; give a position."));
                    return 0;
                }
                player = online.get(level.getRandom().nextInt(online.size()));
            }
            level = player.serverLevel();
            at = IncursionManager.nearPlayer(player);
            if (at == null) {
                source.sendFailure(Component.literal("No clear spot for a rift near " + player.getName().getString()
                        + " (rifts never replace blocks). Give a position to place it exactly."));
                return 0;
            }
            exact = true;
        }
        Incursion inc = IncursionManager.start(level, raid, at, exact);
        BlockPos o = inc.origin;
        source.sendSuccess(() -> Component.literal("Incursion #" + inc.id + " (" + raid + ") opening at "
                + o.getX() + " " + o.getY() + " " + o.getZ()), true);
        return inc.id;
    }

    private static int status(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        MinecraftServer server = source.getServer();
        IncursionSavedData data = IncursionManager.data(server);
        List<Incursion> active = IncursionManager.active(server);
        source.sendSuccess(() -> Component.literal("Incursions: " + active.size() + " active, " + data.cleared
                + " raids won, " + data.lost + " lost, tier " + data.schedule.tier
                + ", schedule " + (data.schedule.enabled ? "on" : "off")).withStyle(ChatFormatting.LIGHT_PURPLE), false);
        for (Incursion inc : active) {
            String line = "#" + inc.id + " " + inc.raidId + " " + inc.phase
                    + " at " + inc.origin.getX() + " " + inc.origin.getY() + " " + inc.origin.getZ()
                    + (inc.surge > 0 ? ", " + inc.surge + " failed run(s), waves at tier " + inc.waveTier() : "")
                    + switch (inc.phase) {
                        case RAID -> ", wave " + (inc.waveIndex + 1) + ", " + inc.mobs.size() + " mobs";
                        case LINGERING -> ", closed, " + inc.corrupted.size() + " blocks corrupted";
                        case DUNGEON_OPEN -> ", dungeon " + inc.dungeonId + ", " + inc.playersInside.size()
                                + " inside, " + inc.guardians.size() + " guardians";
                        default -> "";
                    };
            source.sendSuccess(() -> Component.literal(line), false);
        }
        return active.size();
    }

    private static int list(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        source.sendSuccess(() -> Component.literal("Raids: " + IncursionContent.raids().keySet()), false);
        source.sendSuccess(() -> Component.literal("Dungeons: " + IncursionContent.dungeons().keySet()), false);
        if (!IncursionContent.errors().isEmpty()) {
            source.sendFailure(Component.literal("Failed to load: " + IncursionContent.errors()));
        }
        return IncursionContent.raids().size();
    }

    private static int end(CommandContext<CommandSourceStack> ctx, int id) {
        CommandSourceStack source = ctx.getSource();
        String outcome = StringArgumentType.getString(ctx, "outcome");
        if (!List.of("win", "lose", "cancel").contains(outcome)) {
            source.sendFailure(Component.literal("Outcome must be win, lose or cancel"));
            return 0;
        }
        Incursion inc = find(source, id);
        if (inc == null) return 0;
        IncursionManager.forceEnd(source.getServer(), inc, outcome);
        source.sendSuccess(() -> Component.literal("Incursion #" + inc.id + ": " + outcome + " (now " + inc.phase + ")"), true);
        return 1;
    }

    private static int openDungeon(CommandContext<CommandSourceStack> ctx, int id) {
        CommandSourceStack source = ctx.getSource();
        ResourceLocation dungeon = ResourceLocationArgument.getId(ctx, "dungeon");
        if (IncursionContent.dungeon(dungeon).isEmpty()) {
            source.sendFailure(Component.literal("Unknown dungeon " + dungeon));
            return 0;
        }
        Incursion inc = find(source, id);
        if (inc == null) return 0;
        ServerLevel level = source.getServer().getLevel(inc.dimension);
        if (level == null) return 0;
        switch (inc.phase) {
            case WARNING, RAID, DORMANT, LINGERING -> {
                // Remember it, then win the raid so it opens through the normal path.
                inc.dungeonOverride = dungeon;
                IncursionManager.forceEnd(source.getServer(), inc, "win");
            }
            case DUNGEON_OPEN -> {
                source.sendFailure(Component.literal("Incursion #" + inc.id + " already holds a dungeon open"));
                return 0;
            }
            default -> {
                return 0;
            }
        }
        source.sendSuccess(() -> Component.literal("Incursion #" + inc.id + " now holds " + dungeon + " open"), true);
        return 1;
    }

    // ------------------------------------------------------------------ schedule

    private static IncursionSchedule schedule(CommandSourceStack source) {
        return IncursionScheduler.schedule(source.getServer());
    }

    private static void changed(CommandSourceStack source) {
        IncursionManager.data(source.getServer()).setDirty();
    }

    private static int scheduleStatus(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        MinecraftServer server = source.getServer();
        IncursionSchedule s = schedule(source);
        IncursionSchedule.Rules rules = IncursionScheduler.rules();
        source.sendSuccess(() -> Component.literal("Rift schedule: " + (s.enabled ? "ON" : "OFF") + ". Nights only, needs "
                + rules.minPlayers() + "+ online, " + rules.cooldownNights() + "-night cooldown, then +" + rules.chanceStep()
                + "% chance per night").withStyle(ChatFormatting.LIGHT_PURPLE), false);
        String counted = "Nights counted since the last rift: " + s.nights
                + (s.cooldownLeft(rules) > 0 ? " (" + s.cooldownLeft(rules) + " more of cooldown)" : "")
                + ". Next counted night: " + s.nextChance(rules) + "% chance.";
        source.sendSuccess(() -> Component.literal(counted), false);
        int loot = IncursionsConfig.lootDungeonChance();
        int lootKinds = IncursionScheduler.lootDungeonPool(net.adventurepack.incursions.content.IncursionContent.dungeons(), s.tier).size();
        source.sendSuccess(() -> Component.literal("Loot dungeons: " + loot + "% of won random rifts hold open into one ("
                + lootKinds + " available at tier " + s.tier + "). Change with /incursion schedule loot <percent>."), false);
        long dayTime = server.overworld().getDayTime();
        String now = switch (IncursionScheduler.waitReason(server)) {
            case PAUSED -> "Paused. Turn it on with /incursion schedule on";
            case NOT_ENOUGH_PLAYERS -> "Waiting for " + rules.minPlayers() + " players online";
            case RIFT_ACTIVE -> "Waiting until the open rift is dealt with";
            case DAYTIME -> "Daytime; rifts only open at night";
            case RUNNING -> "Night, watching";
        };
        String pending = !s.pending ? "No rift rolled for tonight."
                : s.pendingDay == IncursionSchedule.day(dayTime) && IncursionSchedule.isNight(dayTime)
                        ? (IncursionSchedule.timeOfDay(dayTime) >= s.pendingTime ? "A rift is due now (waiting for someone in the Overworld)."
                                : "A rift opens tonight in about " + IncursionSchedule.formatTicks(s.pendingTime - IncursionSchedule.timeOfDay(dayTime)) + ".")
                        : "A rift is waiting for the next counted night.";
        source.sendSuccess(() -> Component.literal(now + ". " + pending), false);
        IncursionScheduler.lingering(server).ifPresent(l -> source.sendSuccess(() -> Component.literal(
                "Closed portal #" + l.id + " (" + l.raidId + ", " + l.surge + " failed run(s)) reopens at the next scheduled rift, even with the schedule off.")
                .withStyle(ChatFormatting.RED), false));
        source.sendSuccess(() -> Component.literal("Queue: " + (s.queue.isEmpty() ? "empty (random pick)" : s.queue)
                + ". Tier " + s.tier + ". Scheduled rifts so far: " + s.fired), false);
        return s.enabled ? 1 : 0;
    }

    private static int scheduleEnable(CommandContext<CommandSourceStack> ctx, boolean on) {
        CommandSourceStack source = ctx.getSource();
        IncursionSchedule s = schedule(source);
        s.enabled = on;
        changed(source);
        IncursionSchedule.Rules rules = IncursionScheduler.rules();
        source.sendSuccess(() -> Component.literal(on
                ? "Rift schedule ON. Rifts open at night with " + rules.minPlayers() + "+ players online: "
                        + (s.cooldownLeft(rules) > 0 ? s.cooldownLeft(rules) + " quiet night(s) first, then " : "")
                        + "a chance that grows " + rules.chanceStep() + "% each night."
                : "Rift schedule OFF. Rifts only open by command until you turn it back on."), true);
        return 1;
    }

    private static int scheduleTonight(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        MinecraftServer server = source.getServer();
        IncursionSchedule s = schedule(source);
        s.forceTonight(server.overworld().getDayTime(), server.overworld().getRandom());
        changed(source);
        source.sendSuccess(() -> Component.literal("A rift will open at a random time tonight (or the next night with enough players"
                + (s.enabled ? "" : ", once the schedule is on") + ")."), true);
        return 1;
    }

    private static int scheduleConfig(CommandContext<CommandSourceStack> ctx, net.neoforged.neoforge.common.ModConfigSpec.IntValue value,
                                      int v, String message) {
        CommandSourceStack source = ctx.getSource();
        if (!IncursionsConfig.set(value, v)) {
            source.sendFailure(Component.literal("The server config isn't loaded yet."));
            return 0;
        }
        source.sendSuccess(() -> Component.literal(String.format(message, v) + " (saved in serverconfig/incursions-server.toml)"), true);
        return 1;
    }

    private static int timingStatus(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        int countdown = IncursionsConfig.countdownSeconds();
        int waves = IncursionsConfig.waveDelaySeconds();
        int warning = IncursionsConfig.riftWarningSeconds();
        source.sendSuccess(() -> Component.literal("Rift timing").withStyle(ChatFormatting.LIGHT_PURPLE), false);
        source.sendSuccess(() -> Component.literal("Warning before a scheduled rift: "
                + (warning == 0 ? "off" : warning + "s") + ". Change with /incursion timing warning <seconds>."), false);
        source.sendSuccess(() -> Component.literal("Countdown before the first wave: "
                + (countdown < 0 ? "each raid's own" : countdown + "s for every raid")
                + ". Change with /incursion timing countdown <seconds|default>."), false);
        source.sendSuccess(() -> Component.literal("Pause between waves: "
                + (waves < 0 ? "each raid's own" : waves + "s for every raid")
                + ". Change with /incursion timing waves <seconds|default>."), false);
        List<String> own = new java.util.ArrayList<>();
        IncursionContent.raids().forEach((id, def) -> {
            StringBuilder line = new StringBuilder(id.getPath()).append(" ").append(def.warningSeconds()).append("s countdown, waves ");
            for (int i = 0; i < def.waves().size(); i++) {
                line.append(i == 0 ? "" : "/").append(def.waves().get(i).delaySeconds());
            }
            own.add(line.append("s").toString());
        });
        source.sendSuccess(() -> Component.literal("Raid files: " + String.join("; ", own)).withStyle(ChatFormatting.GRAY), false);
        return 1;
    }

    private static int damageStatus(CommandContext<CommandSourceStack> ctx) {
        boolean on = IncursionsConfig.raidBlockDamage();
        ctx.getSource().sendSuccess(() -> Component.literal(on
                ? "Raid block damage is ON (Sable contraptions are always safe). /incursion damage off to stop it."
                : "Raid block damage is OFF. /incursion damage on to allow it."), false);
        return on ? 1 : 0;
    }

    private static int damageSet(CommandContext<CommandSourceStack> ctx, boolean on) {
        CommandSourceStack source = ctx.getSource();
        if (!IncursionsConfig.set(IncursionsConfig.RAID_BLOCK_DAMAGE, on)) {
            source.sendFailure(Component.literal("The server config isn't loaded yet."));
            return 0;
        }
        source.sendSuccess(() -> Component.literal(on
                ? "Raid mobs can now damage blocks again (except Sable contraptions)."
                : "Raid mobs can no longer damage blocks."), true);
        return 1;
    }

    private static int next(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        IncursionScheduler.Fired fired = IncursionScheduler.fireNext(source.getServer(), null, null);
        if (fired.incursion() == null) {
            source.sendFailure(Component.literal("Couldn't open a rift: " + fired.error()));
            return 0;
        }
        Incursion inc = fired.incursion();
        BlockPos o = inc.origin;
        source.sendSuccess(() -> Component.literal("Incursion #" + inc.id + " (" + inc.raidId + ") opening at "
                + o.getX() + " " + o.getY() + " " + o.getZ()), true);
        return inc.id;
    }

    private static int queueList(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        IncursionSchedule s = schedule(source);
        if (s.queue.isEmpty()) {
            source.sendSuccess(() -> Component.literal("The queue is empty: the next rift is a random pick for tier " + s.tier
                    + " from " + IncursionScheduler.poolFor(IncursionContent.raids(), s.tier).stream().map(e -> e.getKey().toString()).toList()), false);
        } else {
            for (int i = 0; i < s.queue.size(); i++) {
                String line = (i + 1) + ". " + s.queue.get(i);
                source.sendSuccess(() -> Component.literal(line), false);
            }
        }
        return s.queue.size();
    }

    private static int queueAdd(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        ResourceLocation raid = ResourceLocationArgument.getId(ctx, "raid");
        if (IncursionContent.raid(raid).isEmpty()) {
            source.sendFailure(Component.literal("Unknown raid " + raid + ". Try /incursion list."));
            return 0;
        }
        IncursionSchedule s = schedule(source);
        s.queue.add(raid);
        changed(source);
        int position = s.queue.size();
        source.sendSuccess(() -> Component.literal(raid + " queued (position " + position + ")."), true);
        return position;
    }

    private static int queueClear(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        schedule(source).queue.clear();
        changed(source);
        source.sendSuccess(() -> Component.literal("Queue cleared."), true);
        return 1;
    }

    private static int tierStatus(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        IncursionSchedule s = schedule(source);
        String auto = s.tierEvery > 0
                ? "rises after every " + s.tierEvery + " sealed story rift" + (s.tierEvery == 1 ? "" : "s") + " (" + s.sealedSinceTier + " so far; random rifts don't count)"
                : "automatic rise is off";
        source.sendSuccess(() -> Component.literal("Rift tier " + s.tier + " of " + Difficulty.MAX_TIER + ": " + auto + "."), false);
        return s.tier;
    }

    private static int tierSet(CommandContext<CommandSourceStack> ctx, int tier) {
        CommandSourceStack source = ctx.getSource();
        IncursionScheduler.setTier(source.getServer(), tier);
        source.sendSuccess(() -> Component.literal("Rift tier set to " + tier + ". New rifts use it."), true);
        return tier;
    }

    private static int tierAuto(CommandContext<CommandSourceStack> ctx, int every) {
        CommandSourceStack source = ctx.getSource();
        schedule(source).tierEvery = every;
        changed(source);
        source.sendSuccess(() -> Component.literal(every > 0
                ? "The rift tier now rises after every " + every + " sealed story rift(s)."
                : "The rift tier no longer rises on its own."), true);
        return 1;
    }

    private static int reload(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        ReloadCommand.reloadPacks(source.getServer().getPackRepository().getSelectedIds(), source);
        source.sendSuccess(() -> Component.literal("Reloading datapacks (raids, dungeons, loot)..."), true);
        return 1;
    }

    private static int selfTest(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        ServerLevel level = source.getServer().overworld();
        // Stay inside the always-loaded spawn chunks: mobs in chunks without entity ticking count as gone.
        BlockPos spawn = level.getSharedSpawnPos();
        SelfTest.Result result = SelfTest.run(source.getServer(), level, spawn.offset(8, 0, 8), false);
        for (String line : result.lines()) {
            source.sendSuccess(() -> Component.literal(line), false);
        }
        return result.failed() == 0 ? 1 : 0;
    }

    @Nullable
    private static Incursion find(CommandSourceStack source, int id) {
        Incursion inc = (id > 0 ? IncursionManager.byId(source.getServer(), id) : IncursionManager.latest(source.getServer())).orElse(null);
        if (inc == null) {
            source.sendFailure(Component.literal(id > 0 ? "No active incursion #" + id : "No active incursion"));
        }
        return inc;
    }
}
