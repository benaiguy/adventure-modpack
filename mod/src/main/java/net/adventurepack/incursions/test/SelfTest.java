package net.adventurepack.incursions.test;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import net.adventurepack.incursions.Incursions;
import net.adventurepack.incursions.ModContent;
import net.adventurepack.incursions.compat.SableCompat;
import net.adventurepack.incursions.content.DungeonDefinition;
import net.adventurepack.incursions.content.IncursionContent;
import net.adventurepack.incursions.content.RaidDefinition;
import net.adventurepack.incursions.incursion.Incursion;
import net.adventurepack.incursions.incursion.IncursionManager;
import net.adventurepack.incursions.incursion.Phase;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;

/**
 * Checks that run on a real server, including the full modpack (where NeoForge GameTests are not
 * available): content loads, Sable protection is wired, and a raid and every dungeon run end to end.
 * Runs synchronously by stepping the incursion state machine. Run by {@code /incursion selftest} in CI;
 * it builds and removes a rift near world spawn, so don't run it on the real world.
 */
public final class SelfTest {
    public static final ResourceLocation QUICK_RAID = Incursions.id("test/quick");
    public static final List<ResourceLocation> REQUIRED_RAIDS = List.of(Incursions.id("first_breach"), Incursions.id("host_vanguard"),
            Incursions.id("gearwrights_muster"), QUICK_RAID);
    public static final List<ResourceLocation> STORY_DUNGEONS = List.of(Incursions.id("shattered_vault"), Incursions.id("gearwrights_hold"));
    /** Side dungeons that won random rifts can open (random_weight above 0). */
    public static final List<ResourceLocation> LOOT_DUNGEONS = java.util.stream.Stream.of("mossbound_shrine", "drowned_cistern",
            "cinder_vault", "frostbound_barrow", "sandswept_tomb", "amethyst_hollow", "webbed_archive", "fungal_deep",
            "shattered_observatory", "sunken_necropolis").map(n -> Incursions.id("loot/" + n)).toList();
    public static final List<ResourceLocation> REQUIRED_DUNGEONS = java.util.stream.Stream.concat(
            java.util.stream.Stream.of(Incursions.id("shattered_vault"), Incursions.id("gearwrights_hold"),
                    Incursions.id("test/mini_vault"), Incursions.id("test/mechanics"), Incursions.id("test/puzzles")),
            LOOT_DUNGEONS.stream()).toList();

    public record Result(int passed, int failed, List<String> lines) {}

    private final List<String> lines = new ArrayList<>();
    private int passed;
    private int failed;

    private SelfTest() {}

    public static Result run(MinecraftServer server, ServerLevel level, BlockPos base, boolean exact) {
        SelfTest t = new SelfTest();
        try {
            t.content(server);
            t.sable(level, base);
            t.raidLifecycle(level, base, exact);
            for (ResourceLocation dungeon : IncursionContent.dungeons().keySet()) {
                t.dungeonLifecycle(server, level, base, exact, dungeon);
            }
        } catch (Throwable e) {
            Incursions.LOGGER.error("Incursions selftest crashed", e);
            t.check("selftest ran without exceptions", false, e.toString());
        }
        String summary = "Incursions selftest finished: " + t.passed + " passed, " + t.failed + " failed";
        Incursions.LOGGER.info(summary);
        t.lines.add(summary);
        return new Result(t.passed, t.failed, List.copyOf(t.lines));
    }

    private void check(String name, boolean ok, String detail) {
        String line = "[Incursions selftest] " + (ok ? "PASS " : "FAIL ") + name + (detail.isEmpty() ? "" : " (" + detail + ")");
        if (ok) {
            passed++;
            Incursions.LOGGER.info(line);
        } else {
            failed++;
            Incursions.LOGGER.error(line);
        }
        lines.add(line);
    }

    private void content(MinecraftServer server) {
        check("all content files parse", IncursionContent.errors().isEmpty(), IncursionContent.errors().toString());
        // Boss mods' entity ids, for the game master writing dungeons (listed in the CI log).
        for (String ns : List.of("cataclysm", "mowziesmobs")) {
            List<String> ids = net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.keySet().stream()
                    .filter(k -> k.getNamespace().equals(ns)).map(ResourceLocation::getPath).sorted().toList();
            Incursions.LOGGER.info("Incursions selftest: {} entities: {}", ns, ids);
        }
        for (ResourceLocation id : REQUIRED_RAIDS) {
            check("raid " + id + " loaded", IncursionContent.raids().containsKey(id), "");
        }
        for (ResourceLocation id : REQUIRED_DUNGEONS) {
            check("dungeon " + id + " loaded", IncursionContent.dungeons().containsKey(id), "");
        }
        for (Map.Entry<ResourceLocation, RaidDefinition> e : IncursionContent.raids().entrySet()) {
            e.getValue().dungeon().ifPresent(d -> check("raid " + e.getKey() + " links to existing dungeon " + d,
                    IncursionContent.dungeons().containsKey(d), ""));
            check("raid " + e.getKey() + ": scheduled raids have no fixed (story) dungeon",
                    e.getValue().scheduleWeight() == 0 || e.getValue().dungeon().isEmpty(), "");
        }
        for (ResourceLocation id : STORY_DUNGEONS) {
            check("story dungeon " + id + " stays out of the loot pool",
                    IncursionContent.dungeon(id).map(d -> d.randomWeight() == 0).orElse(false), "");
        }
        for (ResourceLocation id : LOOT_DUNGEONS) {
            check("loot dungeon " + id + " is in the loot pool",
                    IncursionContent.dungeon(id).map(d -> d.randomWeight() > 0).orElse(false), "");
        }
        check("loot dungeon pool at tier 0 not empty",
                !net.adventurepack.incursions.incursion.IncursionScheduler.lootDungeonPool(IncursionContent.dungeons(), 0).isEmpty(), "");
        // Dungeon bosses from other mods: with the mod installed, the real entity must be used, not the fallback.
        if (net.neoforged.fml.ModList.get().isLoaded("mowziesmobs")) {
            IncursionContent.dungeon(Incursions.id("gearwrights_hold")).flatMap(d -> d.encounter("warden")).ifPresent(e -> {
                String type = String.valueOf(net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(e.waves().get(0).get(0).mob().entity()));
                check("gearwrights_hold: the Iron Warden is Mowzie's Ferrous Wroughtnaut", type.equals("mowziesmobs:ferrous_wroughtnaut"), type);
            });
        }
        ServerLevel rift = IncursionManager.riftLevel(server);
        check("rift dimension exists", rift != null, IncursionManager.RIFT.location().toString());
        if (rift == null) return;
        for (Map.Entry<ResourceLocation, DungeonDefinition> e : IncursionContent.dungeons().entrySet()) {
            DungeonDefinition def = e.getValue();
            StructureTemplate template = rift.getStructureManager().get(def.structure()).orElse(null);
            check("dungeon " + e.getKey() + " structure " + def.structure() + " loads", template != null, "");
            if (template != null) {
                Vec3i size = template.getSize();
                check("dungeon " + e.getKey() + " heart and entry inside structure",
                        inside(def.heart(), size) && inside(def.entry(), size), "size " + size);
            }
        }
    }

    private static boolean inside(BlockPos p, Vec3i size) {
        return p.getX() >= 0 && p.getY() >= 0 && p.getZ() >= 0 && p.getX() < size.getX() && p.getY() < size.getY() && p.getZ() < size.getZ();
    }

    private void sable(ServerLevel level, BlockPos base) {
        String impl = SableCompat.implementationName();
        check("Sable Companion available", !impl.startsWith("unavailable"), impl);
        if (SableCompat.isSableLoaded()) {
            check("Sable installed and its companion implementation is active", SableCompat.isSableImplementationActive(), impl);
        } else {
            check("Sable not installed: companion fallback in use", !SableCompat.isSableImplementationActive(), impl);
        }
        check("ordinary world block is not a Sable sub-level block", !SableCompat.isSubLevelBlock(level, base), "");
    }

    /** Steps the state machine until the phase changes away from what it was, killing raid mobs as they spawn. */
    private static int stepUntil(ServerLevel level, Incursion inc, java.util.function.Predicate<Incursion> done, int maxTicks) {
        int spawned = 0;
        for (int i = 0; i < maxTicks && !done.test(inc); i++) {
            IncursionManager.tickIncursion(level, inc);
            for (UUID u : List.copyOf(inc.mobs)) {
                Entity e = level.getEntity(u);
                if (e != null) {
                    spawned++;
                    e.discard();
                }
            }
        }
        return spawned;
    }

    private void raidLifecycle(ServerLevel level, BlockPos base, boolean exact) {
        Incursion inc = IncursionManager.start(level, QUICK_RAID, base, exact);
        BlockPos o = inc.origin;
        check("raid: rift frame built", level.getBlockState(o.offset(0, 4, 0)).is(ModContent.RIFT_FRAME.get())
                && level.getBlockState(o).is(ModContent.RIFT_ANCHOR.get()), "at " + o);
        int spawned = stepUntil(level, inc, i -> i.phase == Phase.CLOSED, 20 * 120);
        check("raid: waves spawned mobs", spawned >= 2, spawned + " spawned");
        check("raid: cleared raid closes the rift", inc.phase == Phase.CLOSED, "phase " + inc.phase);
        check("raid: rift blocks removed", !level.getBlockState(o.offset(0, 4, 0)).is(ModContent.RIFT_FRAME.get())
                && !level.getBlockState(o.offset(1, 1, 0)).is(ModContent.RIFT_PORTAL.get()), "");
    }

    private void dungeonLifecycle(MinecraftServer server, ServerLevel level, BlockPos base, boolean exact, ResourceLocation dungeonId) {
        DungeonDefinition def = IncursionContent.dungeons().get(dungeonId);
        Incursion inc = IncursionManager.start(level, QUICK_RAID, base, exact);
        inc.dungeonOverride = dungeonId;
        stepUntil(level, inc, i -> i.phase != Phase.WARNING && i.phase != Phase.RAID, 20 * 120);
        String what = "dungeon " + dungeonId + ": ";
        check(what + "won raid holds the dungeon open", inc.phase == Phase.DUNGEON_OPEN, "phase " + inc.phase);
        if (inc.phase != Phase.DUNGEON_OPEN) {
            IncursionManager.forceEnd(server, inc, "cancel");
            return;
        }
        ServerLevel rift = IncursionManager.riftLevel(server);
        BlockPos heart = inc.heartPos(def.heart());
        check(what + "portal lit", level.getBlockState(inc.origin.offset(1, 1, 0)).is(ModContent.RIFT_PORTAL.get()), "");
        check(what + "heart placed", rift != null && heart != null && rift.getBlockState(heart).is(ModContent.RIFT_HEART.get()),
                "at " + heart + ", found " + (rift == null || heart == null ? "?" : rift.getBlockState(heart)));
        int expected = def.guardians().stream().mapToInt(g -> g.mob().countFor(server.getPlayerCount())).sum();
        check(what + "guardians spawned", inc.guardians.size() == expected, inc.guardians.size() + " of " + expected);
        IncursionManager.completeDungeon(server, inc, false);
        check(what + "completion closes the rift", inc.phase == Phase.CLOSED, "phase " + inc.phase);
        check(what + "plot wiped", rift != null && heart != null && rift.getBlockState(heart).isAir(), "");
        check(what + "rift blocks removed", !level.getBlockState(inc.origin.offset(1, 1, 0)).is(ModContent.RIFT_PORTAL.get()), "");
    }
}
