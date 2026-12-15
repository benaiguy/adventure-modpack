package net.adventurepack.incursions.client;

import java.util.HashSet;
import java.util.Set;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.network.SmashPotPayload;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.neoforged.neoforge.client.event.InputEvent;
import net.neoforged.neoforge.client.event.sound.PlaySoundEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/** Client side of dungeon pots, and keeping other mods' boss music out of the way of ours. */
final class RiftClientEvents {
    private static final ResourceLocation RIFT = Incursions.id("rift");
    /** Mods whose boss music must yield while Incursions music plays (their mobs appear in our dungeons). */
    static final Set<String> YIELDING_MUSIC_MODS = Set.of("mowziesmobs", "cataclysm");
    private static final Set<ResourceLocation> LOGGED = new HashSet<>();

    private RiftClientEvents() {}

    /**
     * Swinging at a pot in the rift smashes it, in adventure mode and with a sword in creative too. Outside
     * creative, a swing at any other block is reported too (players are in adventure mode there and can't
     * break anything): the server uses it for spawners, cracked walls and struck-block puzzles.
     */
    static void onInteractionKey(InputEvent.InteractionKeyMappingTriggered event) {
        if (!event.isAttack()) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || mc.player == null || !mc.level.dimension().location().equals(RIFT)) return;
        if (!(mc.hitResult instanceof BlockHitResult hit) || hit.getType() != HitResult.Type.BLOCK) return;
        boolean pot = mc.level.getBlockState(hit.getBlockPos()).is(Blocks.DECORATED_POT);
        if (!pot && mc.player.isCreative()) return;
        if (mc.getConnection() == null || !mc.getConnection().hasChannel(SmashPotPayload.TYPE)) return;
        PacketDistributor.sendToServer(new SmashPotPayload(hit.getBlockPos()));
        if (pot) {
            event.setSwingHand(true);
            event.setCanceled(true);
        }
    }

    /**
     * While Incursions music plays (raids, dungeons, our boss fights), other mods' boss themes don't
     * start, so two tracks never play over each other. Elsewhere their music plays as normal.
     */
    static void onPlaySound(PlaySoundEvent event) {
        SoundInstance sound = event.getOriginalSound();
        if (sound == null || !isYieldingMusic(sound.getLocation(), sound.getSource())) return;
        if (!IncursionMusicPlayer.active(Minecraft.getInstance())) return;
        event.setSound(null);
        if (LOGGED.add(sound.getLocation())) {
            Incursions.LOGGER.info("Muted {} while Incursions music plays", sound.getLocation());
        }
    }

    static boolean isYieldingMusic(ResourceLocation id, SoundSource source) {
        if (!YIELDING_MUSIC_MODS.contains(id.getNamespace())) return false;
        String path = id.getPath();
        return source == SoundSource.MUSIC || source == SoundSource.RECORDS || path.contains("music") || path.contains("theme");
    }
}
