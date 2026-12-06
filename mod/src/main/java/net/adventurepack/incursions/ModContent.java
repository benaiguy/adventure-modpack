package net.adventurepack.incursions;

import net.adventurepack.incursions.block.RiftHeartBlock;
import net.adventurepack.incursions.block.RiftLockBlock;
import net.adventurepack.incursions.block.RiftPortalBlock;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Every registered thing the mod adds. Anything here must be in the jar on every client. */
public final class ModContent {
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(Incursions.MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(Incursions.MOD_ID);
    private static final DeferredRegister<net.minecraft.sounds.SoundEvent> SOUNDS = DeferredRegister.create(Registries.SOUND_EVENT, Incursions.MOD_ID);
    private static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, Incursions.MOD_ID);

    /** The shimmering inside of a rift. Walk into it when the rift holds open a dungeon. */
    public static final DeferredBlock<RiftPortalBlock> RIFT_PORTAL = BLOCKS.register("rift_portal",
            () -> new RiftPortalBlock(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_PURPLE)
                    .noCollission()
                    .noOcclusion()
                    .strength(-1.0F, 3600000.0F)
                    .noLootTable()
                    .lightLevel(s -> 11)
                    .sound(SoundType.GLASS)
                    .pushReaction(PushReaction.BLOCK)));

    /** The rift's frame. Unbreakable; it disappears when the rift collapses. */
    public static final DeferredBlock<Block> RIFT_FRAME = BLOCKS.register("rift_frame",
            () -> new Block(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_BLACK)
                    .strength(-1.0F, 3600000.0F)
                    .noLootTable()
                    .lightLevel(s -> 4)
                    .sound(SoundType.AMETHYST)
                    .pushReaction(PushReaction.BLOCK)));

    /** Two anchors pin each rift open. Break both during a raid to collapse it early. */
    public static final DeferredBlock<Block> RIFT_ANCHOR = BLOCKS.register("rift_anchor",
            () -> new Block(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_MAGENTA)
                    .requiresCorrectToolForDrops()
                    .strength(25.0F, 1200.0F)
                    .noLootTable()
                    .lightLevel(s -> 9)
                    .sound(SoundType.AMETHYST)
                    .pushReaction(PushReaction.BLOCK)));

    /** The heart at the end of every dungeon. Use it once its guardians fall to close the rift. */
    public static final DeferredBlock<RiftHeartBlock> RIFT_HEART = BLOCKS.register("rift_heart",
            () -> new RiftHeartBlock(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_MAGENTA)
                    .strength(-1.0F, 3600000.0F)
                    .noLootTable()
                    .lightLevel(s -> 15)
                    .sound(SoundType.AMETHYST)
                    .pushReaction(PushReaction.BLOCK)));

    /** Decorative stone for dungeon builds. */
    public static final DeferredBlock<Block> RIFT_STONE = BLOCKS.register("rift_stone",
            () -> new Block(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_PURPLE)
                    .requiresCorrectToolForDrops()
                    .strength(2.0F, 6.0F)
                    .sound(SoundType.DEEPSLATE)));

    /** A locked door in a dungeon; a Rift Key removes the whole connected lock. Unbreakable. */
    public static final DeferredBlock<RiftLockBlock> RIFT_LOCK = BLOCKS.register("rift_lock",
            () -> new RiftLockBlock(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_ORANGE)
                    .strength(-1.0F, 3600000.0F)
                    .noLootTable()
                    .lightLevel(s -> 3)
                    .sound(SoundType.COPPER)
                    .pushReaction(PushReaction.BLOCK)));

    public static final DeferredItem<BlockItem> RIFT_STONE_ITEM = ITEMS.registerSimpleBlockItem(RIFT_STONE);
    public static final DeferredItem<BlockItem> RIFT_ANCHOR_ITEM = ITEMS.registerSimpleBlockItem(RIFT_ANCHOR);

    /** Opens one Rift Lock in the dungeon it was found in. Taken away when its holder leaves the rift. */
    public static final DeferredItem<Item> RIFT_KEY = ITEMS.registerSimpleItem("rift_key",
            new Item.Properties().rarity(Rarity.RARE).stacksTo(16));

    /** Currency dropped by closed rifts. */
    public static final DeferredItem<Item> RIFT_SHARD = ITEMS.registerSimpleItem("rift_shard",
            new Item.Properties().rarity(Rarity.UNCOMMON));

    /**
     * The Sundered Host's masks: carved bone sheep faces with ram horns (never wool: wool is sacred to
     * the Host). Raiders and guardians wear them on their heads; Minecraft draws a head-slot item that
     * isn't armour on the mob's head, so no renderer code is needed. Models: tools/make_host_masks.py.
     */
    public static final DeferredItem<Item> HOST_MASK = ITEMS.registerSimpleItem("host_mask",
            new Item.Properties().stacksTo(1));
    /** The officers' mask: bigger horns, gold trim and a bell. */
    public static final DeferredItem<Item> BELLWETHER_MASK = ITEMS.registerSimpleItem("bellwether_mask",
            new Item.Properties().stacksTo(1).rarity(Rarity.UNCOMMON));

    /**
     * Music. Tracks come from assets/incursions/sounds.json (in the jar or a resource pack); an event
     * with no sounds defined is simply silent. See docs/incursions-music.md.
     */
    public static final DeferredHolder<net.minecraft.sounds.SoundEvent, net.minecraft.sounds.SoundEvent> MUSIC_RAID_COUNTDOWN = music("music.raid_countdown");
    public static final DeferredHolder<net.minecraft.sounds.SoundEvent, net.minecraft.sounds.SoundEvent> MUSIC_RAID_COMBAT = music("music.raid_combat");
    public static final DeferredHolder<net.minecraft.sounds.SoundEvent, net.minecraft.sounds.SoundEvent> MUSIC_DUNGEON = music("music.dungeon");
    public static final DeferredHolder<net.minecraft.sounds.SoundEvent, net.minecraft.sounds.SoundEvent> MUSIC_BOSS = music("music.boss");
    public static final DeferredHolder<net.minecraft.sounds.SoundEvent, net.minecraft.sounds.SoundEvent> MUSIC_VICTORY = music("music.victory");
    public static final DeferredHolder<net.minecraft.sounds.SoundEvent, net.minecraft.sounds.SoundEvent> MUSIC_DEFEAT = music("music.defeat");

    private static DeferredHolder<net.minecraft.sounds.SoundEvent, net.minecraft.sounds.SoundEvent> music(String name) {
        return SOUNDS.register(name, () -> net.minecraft.sounds.SoundEvent.createVariableRangeEvent(Incursions.id(name)));
    }

    public static final DeferredHolder<CreativeModeTab, CreativeModeTab> TAB = TABS.register("main",
            () -> CreativeModeTab.builder()
                    .title(Component.translatable("itemGroup.incursions"))
                    .icon(() -> new ItemStack(RIFT_SHARD.get()))
                    .displayItems((params, output) -> {
                        output.accept(RIFT_SHARD.get());
                        output.accept(RIFT_STONE_ITEM.get());
                        output.accept(RIFT_ANCHOR_ITEM.get());
                        output.accept(HOST_MASK.get());
                        output.accept(BELLWETHER_MASK.get());
                    })
                    .build());

    private ModContent() {}

    static void register(IEventBus modBus) {
        BLOCKS.register(modBus);
        ITEMS.register(modBus);
        TABS.register(modBus);
        SOUNDS.register(modBus);
    }
}
