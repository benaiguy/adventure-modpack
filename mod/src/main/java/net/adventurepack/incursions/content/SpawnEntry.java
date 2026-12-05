package net.adventurepack.incursions.content;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Map;
import java.util.Optional;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.Item;

/**
 * One kind of mob in a wave or a dungeon.
 *
 * <pre>{"entity": "minecraft:husk", "count": 4, "per_extra_player": 1,
 *  "equipment": {"mainhand": "minecraft:iron_sword"}, "health_multiplier": 1.5, "name": "Rift Warden"}</pre>
 */
public record SpawnEntry(EntityType<?> entity, int count, int perExtraPlayer, Map<EquipmentSlot, Item> equipment,
                         float healthMultiplier, Optional<String> name) {
    public static final Codec<SpawnEntry> CODEC = RecordCodecBuilder.create(i -> i.group(
            BuiltInRegistries.ENTITY_TYPE.byNameCodec().fieldOf("entity").forGetter(SpawnEntry::entity),
            Codec.intRange(0, 256).optionalFieldOf("count", 1).forGetter(SpawnEntry::count),
            Codec.intRange(0, 64).optionalFieldOf("per_extra_player", 0).forGetter(SpawnEntry::perExtraPlayer),
            Codec.unboundedMap(EquipmentSlot.CODEC, BuiltInRegistries.ITEM.byNameCodec())
                    .optionalFieldOf("equipment", Map.of()).forGetter(SpawnEntry::equipment),
            Codec.floatRange(0.05F, 100F).optionalFieldOf("health_multiplier", 1F).forGetter(SpawnEntry::healthMultiplier),
            Codec.STRING.optionalFieldOf("name").forGetter(SpawnEntry::name)
    ).apply(i, SpawnEntry::new));

    /** How many to spawn with this many players online. */
    public int countFor(int playersOnline) {
        return count + perExtraPlayer * Math.max(0, playersOnline - 1);
    }
}
