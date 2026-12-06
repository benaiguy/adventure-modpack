package net.adventurepack.incursions.incursion;

import java.util.List;
import net.adventurepack.incursions.IncursionsConfig;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.animal.Sheep;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ShearsItem;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.EntityTickEvent;

/**
 * Small running gags the story leans on (see spoilers/story/bible.md, "The Crown"):
 * <ul>
 *   <li>Host mobs now and then let out a low bleat in the middle of a fight.</li>
 *   <li>Shearing a sheep sometimes earns an ominous line in chat (chance: server config, story.omenChance).</li>
 * </ul>
 */
public final class HostQuirks {
    /** Each Host mob gets one roll a second; about one bleat every two and a half minutes per mob. */
    static final int BLEAT_ODDS = 150;

    static final List<String> SHEAR_OMENS = List.of(
            "Somewhere far away, something stops chewing.",
            "The wind smells briefly of grass and grudges.",
            "You feel watched. The sheep doesn't seem to mind.",
            "Far off, a single furious bleat. Probably an echo.",
            "Somewhere, someone adds a mark to a very long list.",
            "For a moment, every sheep nearby is looking the same way.");

    private HostQuirks() {}

    public static void register(IEventBus bus) {
        bus.addListener(HostQuirks::onEntityTick);
        bus.addListener(HostQuirks::onInteract);
    }

    static void onEntityTick(EntityTickEvent.Post event) {
        Entity entity = event.getEntity();
        if (entity.tickCount % 20 != 0 || entity.level().isClientSide() || !(entity instanceof Mob mob) || !mob.isAlive()) {
            return;
        }
        if (!IncursionMobs.isIncursionMob(mob) || !IncursionMobs.wearsMask(mob)) {
            return;
        }
        RandomSource random = mob.getRandom();
        if (random.nextInt(BLEAT_ODDS) == 0) {
            mob.level().playSound(null, mob.getX(), mob.getY(), mob.getZ(), SoundEvents.SHEEP_AMBIENT, mob.getSoundSource(),
                    0.9F, 0.5F + random.nextFloat() * 0.1F);
        }
    }

    static void onInteract(PlayerInteractEvent.EntityInteract event) {
        Player player = event.getEntity();
        if (player.level().isClientSide() || !(event.getTarget() instanceof Sheep sheep) || !sheep.readyForShearing()
                || !(event.getItemStack().getItem() instanceof ShearsItem)) {
            return;
        }
        RandomSource random = player.getRandom();
        if (random.nextInt(100) < IncursionsConfig.omenChance()) {
            String line = SHEAR_OMENS.get(random.nextInt(SHEAR_OMENS.size()));
            player.displayClientMessage(Component.literal(line).withStyle(ChatFormatting.GRAY, ChatFormatting.ITALIC), false);
        }
    }
}
