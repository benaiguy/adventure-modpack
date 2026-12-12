"""The Amethyst Hollow: a loot dungeon (no story), from difficulty tier 1. Won random rifts sometimes
hold open into it.

The inside of a geode the size of a cathedral. Something sings in it.

Route: Crystal Mouth (arrival) -> the Geode Hall (fight, seals) with
  east  the Echo Range: a chasm with three targets in the far wall; light all three bulbs -> a bridge
        -> Rift Key + chest (and an ambush). A bow and arrows wait on the near side.
  west  the Crystal Garden: spiders in the crystals (fight) -> the cluster cage opens -> chest
  north Rift Lock -> the Choir: the Hollow Chorister (a witch, mini-boss, required) -> heart + reliquary.
"""
import lootkit

F = 8
S = F + 1
CX = 40


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Amethyst Hollow", seed=1303)
    d.spec.update({
        "id": "loot/amethyst_hollow",
        "intro_title": "The Amethyst Hollow",
        "intro_subtitle": "It hums.",
        "completion_title": "The singing stops",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 2,
        "min_tier": 1,
    })
    st = lootkit.Style(kit,
                       wall=Mix(("minecraft:calcite", 12), ("minecraft:tuff", 1)),
                       floor=Mix(("minecraft:smooth_basalt", 4), ("minecraft:tuff", 3)),
                       ceil=Mix(("minecraft:calcite", 5), ("minecraft:amethyst_block", 2), ("minecraft:budding_amethyst", 1)),
                       base="minecraft:smooth_basalt", trim="minecraft:chiseled_tuff",
                       border="minecraft:polished_tuff", stair="minecraft:tuff_brick_stairs",
                       pillar="minecraft:amethyst_block", pillar_foot="minecraft:smooth_basalt",
                       pillar_cap="minecraft:chiseled_tuff_bricks", pillar_band="minecraft:polished_tuff")
    p = lootkit.Plan(d, st, F)
    mouth = p.room("mouth", CX - 6, 72, CX + 6, 82, 7, step=4)
    hall = p.room("hall", CX - 12, 46, CX + 12, 72, 12, step=6)
    rng = p.room("range", CX + 12, 48, CX + 36, 70, 12, step=6, columns="nsw")
    gard = p.room("garden", CX - 30, 50, CX - 12, 68, 10, step=5, columns="ns")
    choir = p.room("choir", CX - 10, 22, CX + 10, 46, 14, step=5)
    d_mouth = p.door(mouth, "n")
    d_rng = p.door(hall, "e")
    d_gard = p.door(hall, "w")
    d_choir = p.door(hall, "n", width=3, height=4, kind="plain")
    p.niche(mouth, "s", why="crystal shrine")
    p.niche(gard, "w", width=5, height=4, why="cluster cage", reserve=True)
    p.niche(choir, "n", width=5, height=6, why="heart altar")
    p.build()

    def clusters(x0, z0, x1, z1, chance=0.05):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, S, z)) and not d.is_air((x, F, z)):
                    kind = d.rng.choice(["amethyst_cluster", "large_amethyst_bud", "medium_amethyst_bud"])
                    d.set((x, S, z), f"minecraft:{kind}[facing=up,waterlogged=false]")

    def crystal_spire(x, z, h):
        """A spire of amethyst with a cluster on top."""
        d.set((x, S, z), "minecraft:smooth_basalt")
        for y in range(S + 1, S + h):
            d.set((x, y, z), "minecraft:amethyst_block")
        d.set((x, S + h, z), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")

    # ================================================================== Crystal Mouth (arrival)
    d.set_entry((CX, S, 78))
    for x in range(CX - 1, CX + 2):
        d.set((x, S, mouth.z1 - 1), "minecraft:calcite")
    d.set((CX, S + 1, mouth.z1 - 1), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")
    d.lectern((CX - 3, S, 77), "east", "Miner's Notes", [
        "Broke into a geode and kept going. It goes on forever.\n\nThe range to the east has three targets. "
        "Light all three lamps and the bridge comes out.",
        "Left my bow on the near ledge.\n\nThe singing comes from behind the lock to the north. "
        "The key is over the chasm.",
    ], author="A lost miner")
    lootkit.lanterns(d, mouth, chain=2, step=6, pad=4)
    lootkit.mirror_pots(d, mouth, "s")

    # ================================================================== Geode Hall (fight)
    x0, z0, x1, z1 = hall.inside()
    for sx in (-1, 1):
        for z, h in ((hall.cz - 8, 4), (hall.cz, 6), (hall.cz + 8, 4)):
            crystal_spire(CX + sx * 6, z, h)
    for z in range(z0 + 1, z1):
        d.set((CX, F, z), "minecraft:polished_tuff")
    lootkit.lanterns(d, hall, chain=3, step=8, pad=4)
    lootkit.mirror_pots(d, hall, "n")
    clusters(x0 + 1, z0 + 1, x1 - 1, z1 - 1, 0.03)
    seal = p.open_cells(d_mouth) + p.open_cells(d_rng) + p.open_cells(d_gard)
    d.encounter("hall", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 3, S, hall.cz - 4), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 3, S, hall.cz - 4), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX, S, z0 + 2), {"entity": "minecraft:skeleton", "count": 1})],
        [((CX - 9, S, z0 + 2), {"entity": "minecraft:spider", "count": 1, "per_extra_player": 1}),
         ((CX + 9, S, z0 + 2), {"entity": "minecraft:zombie", "count": 1})],
    ], seal=seal, title="The crystals shriek", cleared_message="The hall hums quietly again.")

    # ================================================================== Echo Range (east)
    rx0, rz0, rx1, rz1 = rng.inside()
    RZ = rng.cz
    ch0, ch1 = rng.x0 + 6, rng.x1 - 5          # the chasm
    for x in range(ch0, ch1 + 1):
        for z in range(rz0, rz1 + 1):
            for y in range(F - 5, F + 1):
                d.set((x, y, z), "minecraft:air")
            d.set((x, F - 6, z), "minecraft:smooth_basalt")
            d.set((x, F - 5, z), "minecraft:water")
            d.set((x, F - 4, z), "minecraft:water")
    for x in range(ch0 - 1, ch1 + 2):
        for z in (rng.z0, rng.z1):
            for y in range(F - 6, F + 1):
                d.set((x, y, z), "minecraft:calcite")
    for z in range(rng.z0, rng.z1 + 1):
        for y in range(F - 6, F + 1):
            d.set((ch0 - 1, y, z), "minecraft:smooth_basalt" if y < F else "minecraft:polished_tuff")
            d.set((ch1 + 1, y, z), "minecraft:smooth_basalt" if y < F else "minecraft:polished_tuff")
    for z in (rz0 + 1, rz1 - 1):                 # ladders back up, mirrored
        for y in range(F - 3, F + 1):
            d.set((ch0, y, z), "minecraft:ladder[facing=east,waterlogged=false]")
    # Low tuff wall along the near edge, a gap for the bridge and one at each ladder.
    for z in range(rz0, rz1 + 1):
        if RZ - 1 <= z <= RZ + 1 or z in (rz0 + 1, rz1 - 1):
            continue
        d.set((ch0 - 1, S, z), lootkit.wall_block(kit, "minecraft:tuff_brick_wall", north=z > rz0, south=z < rz1))
    # Targets set in the far wall, a bulb above each.
    targets = [(rng.x1, S + 3, RZ - 5), (rng.x1, S + 6, RZ), (rng.x1, S + 3, RZ + 5)]
    bulbs = []
    for (x, y, z) in targets:
        d.set((x, y, z), "minecraft:target")
        d.set((x, y + 1, z), "minecraft:waxed_copper_bulb[lit=false,powered=false]")
        d.set((x, y - 1, z), "minecraft:chiseled_tuff")
        bulbs.append((x, y + 1, z))
    for (x, y, z) in targets:
        for ez in (RZ - 4 + 0.5, RZ + 0.5, RZ + 4 + 0.5):
            d.sightline((ch0 - 2.5, S + 1.62, ez), (x, y, z), f"range target {x},{y},{z} seen from z={ez}")
    d.reserve((ch0 - 3, S, RZ - 4), (ch0 - 2, S + 1, RZ + 4), "the near ledge where archers stand")
    d.chest((rng.x0 + 2, S, rz0 + 1), "south", items=[{"slot": 12, "id": "minecraft:bow"},
                                                    {"slot": 14, "id": "minecraft:arrow", "count": 32}])
    d.lectern((rng.x0 + 2, S, rz1 - 1), "north", "Range Rules", [
        "Three marks. Three lamps.\n\nHit a mark again and its lamp goes dark. Count your shots.",
    ], author="A lost miner")
    bridge = []
    for x in range(ch0, ch1 + 1):
        bridge.append(((x, F, RZ - 1), "minecraft:polished_tuff"))
        bridge.append(((x, F, RZ), "minecraft:amethyst_block"))
        bridge.append(((x, F, RZ + 1), "minecraft:polished_tuff"))
    d.gate("range_bridge", bridge, {"blocks": [(b, "minecraft:waxed_copper_bulb", {"lit": "true"}) for b in bulbs]},
           message="Three lamps! A crystal bridge rises across the chasm.")
    d.chest((rng.x1 - 2, S, RZ - 2), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((rng.x1 - 2, S, RZ + 2), "west", loot_table="incursions:chests/loot/amethyst_hollow")
    d.encounter("range_ambush", (ch1 + 2, S, rz0), (rx1, rng.top - 1, rz1), [
        [((rng.x1 - 2, S, rz0 + 1), {"entity": "minecraft:skeleton", "count": 1}),
         ((rng.x1 - 2, S, rz1 - 1), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
    ], title="Ambush!")
    for x in (ch0 + 3, ch1 - 3):
        for z in (rz0 + 3, rz1 - 3):
            d.hanging_lantern(x, rng.top, z, chain=4)

    # ================================================================== Crystal Garden (west)
    gx0, gz0, gx1, gz1 = gard.inside()
    for sx in (-1, 1):
        for sz in (-1, 1):
            crystal_spire(gard.cx + sx * 4, gard.cz + sz * 4, 3)
            crystal_spire(gard.cx + sx * 5, gard.cz + sz * 5, 2)
    crystal_spire(gard.cx, gard.cz, 5)
    clusters(gx0 + 1, gz0 + 1, gx1 - 1, gz1 - 1, 0.06)
    cage_cells = []
    box, wall_cells = lootkit.side_room(d, st, "w", gard, 5, 5, height=5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "z"))
        cage_cells.append(c)
    d.gate("cage", [(c, "minecraft:air") for c in cage_cells], {"encounter": "garden"},
           message="The spiders are gone. The cluster cage opens in the west wall.")
    d.chest((box[0] + 2, S, gard.cz), "east", loot_table="incursions:chests/loot/amethyst_hollow")
    d.set((box[0] + 2, S, gard.cz - 1), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")
    d.set((box[0] + 2, S, gard.cz + 1), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")
    d.hanging_lantern(box[0] + 2, F + 5, gard.cz, chain=1)
    d.encounter("garden", (gx0 + 1, S, gz0), (gx1, gard.top - 1, gz1), [
        [((gard.cx - 2, S, gz0 + 1), {"entity": "minecraft:spider", "count": 1}),
         ((gard.cx + 2, S, gz1 - 1), {"entity": "minecraft:spider", "count": 1, "per_extra_player": 1})],
        [((gard.cx, S, gz0 + 1), {"entity": "minecraft:cave_spider", "count": 1}),
         ((gard.cx, S, gz1 - 1), {"entity": "minecraft:spider", "count": 1})],
    ], title="Something skitters in the crystals")
    d.hanging_lantern(gard.cx, gard.top, gard.cz - 6, chain=2)
    d.hanging_lantern(gard.cx, gard.top, gard.cz + 6, chain=2)

    # ================================================================== the Choir (boss)
    p.lock(d_choir, "minecraft:chiseled_tuff_bricks", "minecraft:amethyst_block")
    cx0, cz0, cx1, cz1 = choir.inside()
    for step in range(3):
        for x in range(CX - 3 - step, CX + 4 + step):
            for y in range(S, S + 3 - step):
                d.set((x, y, choir.z0 + 1 + step), "minecraft:calcite" if step else "minecraft:smooth_basalt")
            d.set((x, S + 2 - step, choir.z0 + 2 + step), bs("minecraft:tuff_brick_stairs", facing="north"))
    for x in range(CX - 3, CX + 4):
        d.set((x, S + 2, choir.z0 + 1), "minecraft:smooth_basalt")
    d.set_heart((CX, S + 3, choir.z0 + 1))
    for x in (CX - 2, CX + 2):
        for y in range(S + 3, S + 6):
            d.set((x, y, choir.z0 + 1), "minecraft:amethyst_block")
    for x in range(CX - 2, CX + 3):
        d.set((x, S + 6, choir.z0 + 1), "minecraft:amethyst_block")
    # Choir stalls: rows of tuff benches facing the altar, mirrored.
    for sx in (-1, 1):
        for z in (choir.cz + 2, choir.cz + 5, choir.cz + 8):
            for k in range(3, 7):
                d.set((CX + sx * k, S, z), bs("minecraft:tuff_brick_stairs", facing="south"))
    d.chest((CX - 6, S, choir.z0 + 2), "south", loot_table="incursions:chests/loot/amethyst_hollow_reliquary")
    d.chest((CX + 6, S, choir.z0 + 2), "south", loot_table="incursions:chests/loot/amethyst_hollow")
    for x in (CX - 6, CX + 6):
        d.set((x, S + 3, choir.z0 + 1), "minecraft:purple_wall_banner[facing=south]")
    for sx in (-1, 1):
        crystal_spire(CX + sx * 8, choir.cz - 3, 6)
    lootkit.lanterns(d, choir, chain=5, step=8, pad=4)
    lootkit.mirror_pots(d, choir, "s")
    boss = {"entity": "minecraft:witch", "count": 1, "name": "The Hollow Chorister", "health_multiplier": 3.0}
    d.encounter("choir", (cx0, S, cz0), (cx1, choir.top - 1, cz1), [
        [((CX, S, choir.cz - 3), boss), ((CX - 4, S, choir.cz + 10), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 4, S, choir.cz + 10), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
        [((CX - 8, S, choir.cz + 10), {"entity": "minecraft:skeleton", "count": 1}),
         ((CX + 8, S, choir.cz + 10), {"entity": "minecraft:spider", "count": 1, "per_extra_player": 1})],
    ], seal=p.cells(d_choir), required=True, boss=True,
        title="The Hollow Chorister", cleared_message="The last note fades. The heart lies open.")

    lootkit.clear_scatter(d)
    d.skin("minecraft:calcite")

    d.view("overview", (105, 110, 112), (CX + 3, 8, 50), ortho=34, clip_y=F + 6, caption="The whole hollow from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 79), (CX, S + 1, 64), fov=75, caption="Arrival at the Crystal Mouth")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S, hall.z0), fov=80, caption="The Geode Hall and the Rift Lock to the north")
    d.view("range", (rng.x0 + 1.5, S + 2, RZ + 0.5), (rng.x1, S + 3, RZ + 0.5), fov=80, caption="The Echo Range: hit all three targets to raise the bridge")
    d.view("garden", (gard.x1 - 1, S + 1.6, gard.cz + 0.5), (gard.x0, S + 1.5, gard.cz + 0.5), fov=80, caption="The Crystal Garden and the cluster cage")
    d.view("choir", (CX, S + 3, hall.z0 - 1.5), (CX, S + 2, choir.z0), fov=80, caption="The Choir: stalls, spires and the heart on its altar")
    return d
