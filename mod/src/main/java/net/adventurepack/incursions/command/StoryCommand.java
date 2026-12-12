package net.adventurepack.incursions.command;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import java.util.List;
import net.adventurepack.incursions.content.IncursionContent;
import net.adventurepack.incursions.incursion.Incursion;
import net.adventurepack.incursions.incursion.IncursionManager;
import net.adventurepack.incursions.incursion.StoryHooks;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/**
 * {@code /incursion story ...}: hooks for quest rewards. Ops only (FTB Quests command rewards run
 * with permission level 2).
 *
 * <ul>
 *   <li>{@code trigger <flag> <raid>}: opens the raid near the player running it, once per world.</li>
 *   <li>{@code flags}, {@code flag <flag> set|clear}: inspect or change story flags.</li>
 * </ul>
 */
public final class StoryCommand {
    private static final SuggestionProvider<CommandSourceStack> RAIDS =
            (ctx, b) -> SharedSuggestionProvider.suggestResource(IncursionContent.raids().keySet(), b);
    private static final SuggestionProvider<CommandSourceStack> FLAGS =
            (ctx, b) -> SharedSuggestionProvider.suggest(StoryHooks.Flags.get(ctx.getSource().getServer()).all(), b);

    private StoryCommand() {}

    public static void onRegisterCommands(RegisterCommandsEvent event) {
        register(event.getDispatcher());
    }

    public static void register(CommandDispatcher<CommandSourceStack> dispatcher) {
        dispatcher.register(Commands.literal("incursion")
                .requires(s -> s.hasPermission(2))
                .then(Commands.literal("story")
                        .then(Commands.literal("trigger")
                                .then(Commands.argument("flag", StringArgumentType.word())
                                        .then(Commands.argument("raid", ResourceLocationArgument.id()).suggests(RAIDS)
                                                .executes(StoryCommand::trigger))))
                        .then(Commands.literal("flags").executes(StoryCommand::listFlags))
                        .then(Commands.literal("flag")
                                .then(Commands.argument("flag", StringArgumentType.word()).suggests(FLAGS)
                                        .then(Commands.literal("set").executes(ctx -> setFlag(ctx, true)))
                                        .then(Commands.literal("clear").executes(ctx -> setFlag(ctx, false)))))));
    }

    private static int trigger(CommandContext<CommandSourceStack> ctx) {
        CommandSourceStack source = ctx.getSource();
        String flag = StringArgumentType.getString(ctx, "flag");
        ResourceLocation raid = ResourceLocationArgument.getId(ctx, "raid");
        if (IncursionContent.raid(raid).isEmpty()) {
            source.sendFailure(Component.literal("Unknown raid " + raid + ". Try /incursion list."));
            return 0;
        }
        if (StoryHooks.Flags.get(source.getServer()).has(flag)) {
            source.sendSuccess(() -> Component.literal("Story event " + flag + " already happened."), false);
            return 0;
        }
        ServerPlayer player = source.getPlayer();
        if (player == null) {
            List<ServerPlayer> online = source.getServer().getPlayerList().getPlayers();
            if (online.isEmpty()) {
                source.sendFailure(Component.literal("No players online."));
                return 0;
            }
            player = online.get(source.getLevel().getRandom().nextInt(online.size()));
        }
        ServerLevel level = player.serverLevel();
        BlockPos at = IncursionManager.nearPlayer(player);
        if (at == null) {
            source.sendFailure(Component.literal("No clear spot for a rift near " + player.getName().getString()
                    + " (rifts never replace blocks). Try again somewhere more open."));
            return 0;
        }
        Incursion inc = StoryHooks.triggerOnce(level, flag, raid, at, true);
        if (inc == null) return 0;
        source.sendSuccess(() -> Component.literal("Story event " + flag + ": incursion #" + inc.id + " (" + raid + ")"), true);
        return inc.id;
    }

    private static int listFlags(CommandContext<CommandSourceStack> ctx) {
        var flags = StoryHooks.Flags.get(ctx.getSource().getServer()).all();
        ctx.getSource().sendSuccess(() -> Component.literal("Story flags: " + (flags.isEmpty() ? "none" : String.join(", ", flags.stream().sorted().toList()))), false);
        return flags.size();
    }

    private static int setFlag(CommandContext<CommandSourceStack> ctx, boolean on) {
        String flag = StringArgumentType.getString(ctx, "flag");
        StoryHooks.Flags.get(ctx.getSource().getServer()).set(flag, on);
        ctx.getSource().sendSuccess(() -> Component.literal("Story flag " + flag + (on ? " set" : " cleared")), true);
        return 1;
    }
}
