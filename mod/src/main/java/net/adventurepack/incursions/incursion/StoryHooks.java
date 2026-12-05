package net.adventurepack.incursions.incursion;

import java.util.ArrayList;
import java.util.Collection;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import javax.annotation.Nullable;
import net.adventurepack.incursions.Incursions;
import net.minecraft.advancements.AdvancementHolder;
import net.minecraft.advancements.AdvancementProgress;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * Hooks for the story (FTB Quests). Story beats are advancements with a single impossible criterion
 * that this class awards; quests use "advancement" tasks to watch for them. None of them have a
 * display, so they never toast or show in the advancement screen.
 *
 * <ul>
 *   <li>{@code incursions:story/rift_sighted}: a rift starts opening within announce range of you.</li>
 *   <li>{@code incursions:story/raid_won}: you were near a rift when its raid was beaten.</li>
 *   <li>{@code incursions:story/entered_rift}: you stepped into a rift dungeon.</li>
 *   <li>{@code incursions:story/rift_sealed}: you were inside when a rift's heart was silenced.</li>
 *   <li>{@code <ns>:story/raids/<path>} and {@code <ns>:story/dungeons/<path>}: the same for one
 *       specific raid or dungeon, if a datapack defines that advancement.</li>
 * </ul>
 *
 * <p>Also keeps one-time story flags per world, so a quest reward can open a scripted rift exactly
 * once even if every player claims it ({@code /incursion story trigger <flag> <raid>}).
 */
public final class StoryHooks {
    public static final ResourceLocation RIFT_SIGHTED = Incursions.id("story/rift_sighted");
    public static final ResourceLocation RAID_WON = Incursions.id("story/raid_won");
    public static final ResourceLocation ENTERED_RIFT = Incursions.id("story/entered_rift");
    public static final ResourceLocation RIFT_SEALED = Incursions.id("story/rift_sealed");

    private StoryHooks() {}

    static void riftOpening(ServerLevel level, Incursion inc) {
        for (ServerPlayer p : IncursionManager.playersNear(level, inc.origin)) {
            award(p, RIFT_SIGHTED);
        }
    }

    static void raidWon(ServerLevel level, Incursion inc) {
        ResourceLocation specific = specific("raids", inc.raidId);
        for (ServerPlayer p : IncursionManager.playersNear(level, inc.origin)) {
            award(p, RAID_WON);
            award(p, specific);
        }
    }

    static void enteredRift(ServerPlayer player) {
        award(player, ENTERED_RIFT);
    }

    static void riftSealed(Collection<ServerPlayer> players, @Nullable ResourceLocation dungeonId) {
        ResourceLocation specific = dungeonId == null ? null : specific("dungeons", dungeonId);
        for (ServerPlayer p : players) {
            award(p, RIFT_SEALED);
            if (specific != null) award(p, specific);
        }
    }

    private static ResourceLocation specific(String kind, ResourceLocation id) {
        return ResourceLocation.fromNamespaceAndPath(id.getNamespace(), "story/" + kind + "/" + id.getPath());
    }

    /** Completes an advancement for a player. Does nothing if no datapack defines it. */
    public static boolean award(ServerPlayer player, @Nullable ResourceLocation id) {
        if (id == null) return false;
        MinecraftServer server = player.getServer();
        if (server == null) return false;
        AdvancementHolder holder = server.getAdvancements().get(id);
        if (holder == null) return false;
        AdvancementProgress progress = player.getAdvancements().getOrStartProgress(holder);
        List<String> remaining = new ArrayList<>();
        progress.getRemainingCriteria().forEach(remaining::add);
        for (String criterion : remaining) {
            player.getAdvancements().award(holder, criterion);
        }
        return true;
    }

    public static boolean hasAdvancement(ServerPlayer player, ResourceLocation id) {
        MinecraftServer server = player.getServer();
        AdvancementHolder holder = server == null ? null : server.getAdvancements().get(id);
        return holder != null && player.getAdvancements().getOrStartProgress(holder).isDone();
    }

    // ------------------------------------------------------------------ one-time story events

    /**
     * Opens {@code raid} unless story flag {@code flag} is already set, then sets it. With
     * {@code exact} the frame's corner goes exactly at {@code pos}, otherwise at the best spot near it.
     * Returns the new incursion, or null if the flag was already set.
     */
    @Nullable
    public static Incursion triggerOnce(ServerLevel level, String flag, ResourceLocation raid, BlockPos pos, boolean exact) {
        Flags flags = Flags.get(level.getServer());
        if (flags.has(flag)) return null;
        Incursion inc = IncursionManager.start(level, raid, pos, exact);
        flags.set(flag, true);
        return inc;
    }

    /** Story flags, saved with the overworld. */
    public static final class Flags extends SavedData {
        private static final String NAME = "incursions_story";
        private final Set<String> flags = new HashSet<>();

        public static Flags get(MinecraftServer server) {
            return server.overworld().getDataStorage().computeIfAbsent(
                    new SavedData.Factory<>(Flags::new, Flags::load, null), NAME);
        }

        private static Flags load(CompoundTag tag, HolderLookup.Provider registries) {
            Flags data = new Flags();
            ListTag list = tag.getList("flags", Tag.TAG_STRING);
            for (int i = 0; i < list.size(); i++) data.flags.add(list.getString(i));
            return data;
        }

        @Override
        public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
            ListTag list = new ListTag();
            flags.stream().sorted().forEach(f -> list.add(StringTag.valueOf(f)));
            tag.put("flags", list);
            return tag;
        }

        public boolean has(String flag) {
            return flags.contains(flag);
        }

        public void set(String flag, boolean on) {
            if (on ? flags.add(flag) : flags.remove(flag)) setDirty();
        }

        public Set<String> all() {
            return Set.copyOf(flags);
        }
    }
}
