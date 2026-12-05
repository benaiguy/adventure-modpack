package net.adventurepack.incursions.command;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import java.util.List;
import javax.annotation.Nullable;
import net.adventurepack.incursions.content.IncursionContent;
import net.adventurepack.incursions.incursion.Incursion;
import net.adventurepack.incursions.incursion.IncursionManager;
import net.adventurepack.incursions.incursion.IncursionSavedData;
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
                + " raids won, " + data.lost + " lost").withStyle(ChatFormatting.LIGHT_PURPLE), false);
        for (Incursion inc : active) {
            String line = "#" + inc.id + " " + inc.raidId + " " + inc.phase
                    + " at " + inc.origin.getX() + " " + inc.origin.getY() + " " + inc.origin.getZ()
                    + switch (inc.phase) {
                        case RAID -> ", wave " + (inc.waveIndex + 1) + ", " + inc.mobs.size() + " mobs";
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
            case WARNING, RAID, DORMANT -> {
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
