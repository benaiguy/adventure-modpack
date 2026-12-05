package net.adventurepack.incursions;

import com.mojang.logging.LogUtils;
import net.adventurepack.incursions.command.IncursionCommand;
import net.adventurepack.incursions.compat.GriefGuard;
import net.adventurepack.incursions.content.IncursionContent;
import net.adventurepack.incursions.incursion.IncursionEvents;
import net.minecraft.resources.ResourceLocation;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import org.slf4j.Logger;

@Mod(Incursions.MOD_ID)
public final class Incursions {
    public static final String MOD_ID = "incursions";
    public static final Logger LOGGER = LogUtils.getLogger();

    public Incursions(IEventBus modBus, ModContainer container) {
        container.registerConfig(ModConfig.Type.CLIENT, net.adventurepack.incursions.client.MusicConfig.SPEC);
        container.registerConfig(ModConfig.Type.SERVER, IncursionsConfig.SPEC);
        ModContent.register(modBus);

        NeoForge.EVENT_BUS.addListener(IncursionContent::onAddReloadListeners);
        NeoForge.EVENT_BUS.addListener(IncursionCommand::onRegisterCommands);
        NeoForge.EVENT_BUS.addListener(net.adventurepack.incursions.command.StoryCommand::onRegisterCommands);
        GriefGuard.registerEvents(NeoForge.EVENT_BUS);
        IncursionEvents.register(NeoForge.EVENT_BUS);
        modBus.addListener(net.adventurepack.incursions.network.IncursionNetwork::onRegisterPayloads);
        if (net.neoforged.fml.loading.FMLEnvironment.dist == net.neoforged.api.distmarker.Dist.CLIENT) {
            net.adventurepack.incursions.client.IncursionClient.register(container, NeoForge.EVENT_BUS);
        }
    }

    public static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(MOD_ID, path);
    }
}
