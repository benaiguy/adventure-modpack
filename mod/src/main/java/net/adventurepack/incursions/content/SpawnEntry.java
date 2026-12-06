package net.adventurepack.incursions.content;

import com.mojang.datafixers.util.Pair;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.util.Map;
import java.util.Optional;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.Item;

/**
 * One kind of mob in a wave or a dungeon.
 *
 * <pre>{"entity": "minecraft:husk", "count": 4, "per_extra_player": 1,
 *  "equipment": {"mainhand": "minecraft:iron_sword"}, "health_multiplier": 1.5, "name": "Rift Warden"}</pre>
 *
 * <p>{@code "fallback": "minecraft:vindicator"} is used instead of {@code entity} when that entity's
 * mod isn't installed (the mod's own tests run without the rest of the pack).
 */
public record SpawnEntry(EntityType<?> entity, int count, int perExtraPlayer, Map<EquipmentSlot, Item> equipment,
                         float healthMultiplier, Optional<String> name) {
    /** "entity" plus an optional "fallback", resolved to whichever is registered. */
    private static final MapCodec<EntityType<?>> ENTITY_FIELD = RecordCodecBuilder.<Pair<ResourceLocation, Optional<ResourceLocation>>>mapCodec(i -> i.group(
            ResourceLocation.CODEC.fieldOf("entity").forGetter(Pair::getFirst),
            ResourceLocation.CODEC.optionalFieldOf("fallback").forGetter(Pair::getSecond)
    ).apply(i, Pair::of)).flatXmap(SpawnEntry::resolve,
            type -> DataResult.success(Pair.of(BuiltInRegistries.ENTITY_TYPE.getKey(type), Optional.<ResourceLocation>empty())));

    private static DataResult<EntityType<?>> resolve(Pair<ResourceLocation, Optional<ResourceLocation>> ids) {
        if (BuiltInRegistries.ENTITY_TYPE.containsKey(ids.getFirst())) {
            return DataResult.<EntityType<?>>success(BuiltInRegistries.ENTITY_TYPE.get(ids.getFirst()));
        }
        if (ids.getSecond().isPresent() && BuiltInRegistries.ENTITY_TYPE.containsKey(ids.getSecond().get())) {
            return DataResult.<EntityType<?>>success(BuiltInRegistries.ENTITY_TYPE.get(ids.getSecond().get()));
        }
        return DataResult.error(() -> "Unknown entity " + ids.getFirst() + ids.getSecond().map(f -> " (and fallback " + f + ")").orElse(""));
    }

    public static final Codec<SpawnEntry> CODEC = RecordCodecBuilder.create(i -> i.group(
            ENTITY_FIELD.forGetter(SpawnEntry::entity),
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
