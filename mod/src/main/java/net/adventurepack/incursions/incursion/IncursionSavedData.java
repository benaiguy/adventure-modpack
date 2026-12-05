package net.adventurepack.incursions.incursion;

import java.util.ArrayList;
import java.util.List;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;

/** Active incursions, counters and the schedule, saved with the overworld so a restart mid-raid resumes. */
public final class IncursionSavedData extends SavedData {
    private static final String NAME = "incursions";

    public final List<Incursion> incursions = new ArrayList<>();
    public int nextId = 1;
    public int nextPlot = 0;
    public int cleared;
    public int lost;
    public IncursionSchedule schedule = new IncursionSchedule();

    public static IncursionSavedData get(MinecraftServer server) {
        return server.overworld().getDataStorage().computeIfAbsent(
                new SavedData.Factory<>(IncursionSavedData::new, IncursionSavedData::load, null), NAME);
    }

    private static IncursionSavedData load(CompoundTag tag, HolderLookup.Provider registries) {
        IncursionSavedData data = new IncursionSavedData();
        data.nextId = Math.max(1, tag.getInt("nextId"));
        data.nextPlot = tag.getInt("nextPlot");
        data.cleared = tag.getInt("cleared");
        data.lost = tag.getInt("lost");
        data.schedule = IncursionSchedule.load(tag.getCompound("schedule"));
        ListTag list = tag.getList("incursions", Tag.TAG_COMPOUND);
        for (int i = 0; i < list.size(); i++) {
            Incursion.load(list.getCompound(i)).ifPresent(data.incursions::add);
        }
        return data;
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        tag.putInt("nextId", nextId);
        tag.putInt("nextPlot", nextPlot);
        tag.putInt("cleared", cleared);
        tag.putInt("lost", lost);
        tag.put("schedule", schedule.save());
        ListTag list = new ListTag();
        for (Incursion inc : incursions) {
            if (inc.isActive()) list.add(inc.save());
        }
        tag.put("incursions", list);
        return tag;
    }
}
