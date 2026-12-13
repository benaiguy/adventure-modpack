"""The Shattered Observatory: a LARGE loot dungeon (no story), from difficulty tier 1. Won random rifts
sometimes hold open into it.

A star-watchers' observatory from Vael, two floors high, its great telescope still pointed at a sky
that isn't there any more. Three Rift Keys, three Rift Locks.

Ground floor
  Gatehouse (arrival) -> the Great Rotunda: a hanging orrery (fight, seals) with
    west  the Lens Workshop: five levers under five panels; pull the ones under stars -> Rift Key I
    east  the Clockwork Gallery: a three-wave gauntlet -> the cage opens -> Rift Key II
    north Rift Lock I -> the Stair Hall: a grand double stair up to the landing
Upper floor (from the landing)
    west  the Star Archive: climb the bookcase towers -> Rift Key III on the tallest
    east  the Armillary Room: its keepers (fight) -> two chests
    north the Vestibule: Rift Locks II and III one after the other -> the Telescope Dome:
          the Stargazer (an evoker, boss, required) -> the heart + reliquary.
"""
import lootkit

F = 5
S = F + 1
CX = 50
UP = F + 8          # upper floor level (blocks at UP, players stand at UP + 1)
US = UP + 1


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Shattered Observatory", seed=1401)
    d.spec.update({
        "id": "loot/shattered_observatory",
        "intro_title": "The Shattered Observatory",
        "intro_subtitle": "The stars went out. The watchers didn't notice.",
        "completion_title": "The great lens goes dark",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 2,
        "min_tier": 1,
    })
    SKY = Mix(("minecraft:black_concrete", 12), ("minecraft:sea_lantern", 0.6))
    st = lootkit.Style(kit,
                       wall=Mix(("minecraft:quartz_bricks", 6), ("minecraft:smooth_quartz", 2), ("minecraft:calcite", 1)),
                       floor=Mix(("minecraft:polished_blackstone", 6), ("minecraft:polished_blackstone_bricks", 2)),
                       ceil=SKY,
                       base="minecraft:polished_blackstone_bricks", trim="minecraft:chiseled_quartz_block",
                       border="minecraft:waxed_cut_copper", stair="minecraft:quartz_stairs",
                       pillar="minecraft:quartz_pillar[axis=y]", pillar_foot="minecraft:polished_blackstone_bricks",
                       pillar_cap="minecraft:chiseled_quartz_block", pillar_band="minecraft:waxed_cut_copper")
    p = lootkit.Plan(d, st, F)
    gate = p.room("gate", CX - 6, 100, CX + 6, 110, 7, step=4)
    rot = p.room("rotunda", CX - 14, 70, CX + 14, 100, 16, step=6)
    lens = p.room("lens", CX - 34, 75, CX - 14, 95, 9, step=5, columns="ns")
    gall = p.room("gallery", CX + 14, 75, CX + 34, 95, 9, step=5, columns="ns")
    stair = p.room("stair", CX - 8, 54, CX + 8, 70, 18, columns="")
    arch = p.room("archive", CX - 28, 50, CX - 8, 64, 12, y0=UP, step=5, columns="ns")
    armil = p.room("armillary", CX + 8, 50, CX + 28, 64, 10, y0=UP, step=5, columns="ns")
    vest = p.room("vestibule", CX - 4, 46, CX + 4, 54, 6, y0=UP, columns="", cornice=False)
    dome = p.room("dome", CX - 14, 16, CX + 14, 46, 18, y0=UP, step=6)
    d_gate = p.door(gate, "n")
    d_lens = p.door(rot, "w")
    d_gall = p.door(rot, "e")
    d_l1 = p.door(rot, "n", kind="plain")
    d_arch = p.door(arch, "e", at=57)
    d_armil = p.door(armil, "w", at=57)
    d_l2 = p.door(vest, "s", kind="plain")
    d_l3 = p.door(vest, "n", kind="plain")
    p.niche(gate, "s", why="gate shrine")
    p.niche(lens, "w", width=11, height=4, why="star panel")
    p.niche(lens, "n", why="key cage", reserve=True)
    p.niche(gall, "e", why="key cage", reserve=True)
    p.niche(dome, "n", width=7, height=8, why="telescope")
    p.build()

    def star_floor(r, chance=0.02):
        x0, z0, x1, z1 = r.inside(2)
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, r.y0 + 1, z)):
                    d.set((x, r.y0, z), "minecraft:gold_block")

    def planet(x, z, y_ceiling, chain, block):
        for i in range(1, chain + 1):
            d.set((x, y_ceiling - i, z), "minecraft:chain[axis=y]")
        d.set((x, y_ceiling - chain - 1, z), block)

    # ================================================================== Gatehouse (arrival)
    d.set_entry((CX, S, 106))
    for x in range(CX - 1, CX + 2):
        d.set((x, S, gate.z1 - 1), "minecraft:polished_blackstone_bricks")
    d.set((CX, S + 1, gate.z1 - 1), "minecraft:lodestone")
    d.lectern((CX - 3, S, 105), "east", "Duty Roster", [
        "OBSERVATORY OF THE LAST SKY\n\nThree keys to the great lens:\n\nI. the lens workshop (west)\n"
        "II. the clockwork gallery (east)\nIII. the star archive (upstairs)",
        "The first key opens the stair. The other two open the Vestibule, one lock each.\n\n"
        "The Stargazer is not to be disturbed. He has been looking through that telescope for "
        "four hundred years. He will not be pleased.",
    ], author="The Night Warden")
    lootkit.lanterns(d, gate, chain=2, step=6, pad=4)
    lootkit.mirror_pots(d, gate, "s")

    # ================================================================== Great Rotunda (hub fight)
    x0, z0, x1, z1 = rot.inside()
    RZ = rot.cz
    # The orrery: a glowing sun on a chain over a dais, planets hanging round it.
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if abs(dx) + abs(dz) <= 3:
                d.set((CX + dx, S, RZ + dz), "minecraft:polished_blackstone_bricks")
    d.set((CX, S + 1, RZ), "minecraft:lodestone")
    sun_y = S + 7
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            for dz in range(-1, 2):
                if abs(dx) + abs(dy) + abs(dz) <= 2:
                    d.set((CX + dx, sun_y + dy, RZ + dz), "minecraft:glowstone")
    for y in range(sun_y + 2, rot.top):
        d.set((CX, y, RZ), "minecraft:chain[axis=y]")
    for (dx, dz, block, chain) in ((6, 0, "minecraft:lapis_block", 6), (-6, 0, "minecraft:waxed_copper_block", 7),
                                   (0, 6, "minecraft:terracotta", 5), (0, -6, "minecraft:emerald_block", 8)):
        planet(CX + dx, RZ + dz, rot.top, chain, block)
    # A copper ring inlaid in the floor round the dais.
    for dx in range(-5, 6):
        for dz in range(-5, 6):
            if 20 <= dx * dx + dz * dz <= 30 and d.is_air((CX + dx, S, RZ + dz)):
                d.set((CX + dx, F, RZ + dz), "minecraft:waxed_cut_copper")
    lootkit.mirror_pots(d, rot, "ns")
    for sx in (-1, 1):
        for sz in (-1, 1):
            d.hanging_lantern(CX + sx * 9, rot.top, RZ + sz * 9, chain=5)
    star_floor(rot)
    seal = p.open_cells(d_gate) + p.open_cells(d_lens) + p.open_cells(d_gall)
    d.encounter("rotunda", (x0, S, z0), (x1, rot.top - 1, z1 - 4), [
        [((CX - 6, S, RZ - 6), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 6, S, RZ - 6), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX, S, z0 + 2), {"entity": "minecraft:skeleton", "count": 1})],
        [((CX - 10, S, z0 + 2), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1}),
         ((CX + 10, S, z0 + 2), {"entity": "minecraft:pillager", "count": 1}),
         ((CX, S, RZ - 8), {"entity": "minecraft:zombie", "count": 1})],
    ], seal=seal, title="The watchers wake", cleared_message="The orrery creaks round once more.")

    # ================================================================== Lens Workshop (west, star levers)
    lx0, lz0, lx1, lz1 = lens.inside()
    stars = [True, True, False, True, False]
    checks = []
    for z in range(lens.cz - 5, lens.cz + 6):            # a dark panel so the stars read
        for y in range(S, S + 4):
            d.set((lens.x0, y, z), "minecraft:polished_blackstone")
    for i, (lit, z) in enumerate(zip(stars, (lens.cz - 4, lens.cz - 2, lens.cz, lens.cz + 2, lens.cz + 4))):
        lever = (lens.x0 + 1, S + 1, z)
        d.set(lever, "minecraft:lever[face=wall,facing=east,powered=false]")
        d.set((lens.x0, S + 3, z), "minecraft:sea_lantern" if lit else "minecraft:black_concrete")
        checks.append((lever, "minecraft:lever", {"powered": "true" if lit else "false"}))
        d.reserve((lens.x0 + 2, S, z), (lens.x0 + 2, S + 1, z), "standing room at a star lever")
    box, wall_cells = lootkit.side_room(d, st, "n", lens, 3, 5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "x"))
    d.gate("stars", [(c, "minecraft:air") for c in wall_cells], {"blocks": checks},
           message="The lenses line up. The cage in the north wall opens.")
    d.chest((lens.cx, S, box[1] + 2), "south", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.hanging_lantern(lens.cx, F + 5, box[1] + 2, chain=1)
    d.lectern((lens.cx + 3, S, lens.cz), "west", "Grinding Notes", [
        "Only the stars make it through the lens.\n\nPull a lever under a star. Leave the dark sky alone.",
    ], author="The Lens-Grinder")
    # Workbenches with lenses (glass panes) along the south wall.
    for x in (lens.cx - 4, lens.cx + 4):
        d.set((x, S, lens.z1 - 1), bs("minecraft:polished_blackstone_slab", type="top"))
        d.set((x, S + 1, lens.z1 - 1), lootkit.pane(kit, "minecraft:glass_pane", "x"))
    d.chest((lens.cx, S, lens.z1 - 1), "north", loot_table="incursions:chests/loot/shattered_observatory")
    d.hanging_lantern(lens.cx - 3, lens.top, lens.cz, chain=2)
    d.hanging_lantern(lens.cx + 3, lens.top, lens.cz, chain=2)

    # ================================================================== Clockwork Gallery (east, gauntlet)
    gx0, gz0, gx1, gz1 = gall.inside()
    for sx in (-1, 1):                                   # display plinths with copper "clockwork"
        for sz in (-1, 1):
            x, z = gall.cx + sx * 4, gall.cz + sz * 4
            d.set((x, S, z), "minecraft:polished_blackstone_bricks")
            d.set((x, S + 1, z), "minecraft:waxed_copper_grate")
            d.set((x, S + 2, z), "minecraft:lightning_rod[facing=up,powered=false,waterlogged=false]")
    box2, wall2 = lootkit.side_room(d, st, "e", gall, 3, 5)
    for c in wall2:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "z"))
    d.gate("gauntlet_cage", [(c, "minecraft:air") for c in wall2], {"encounter": "gauntlet"},
           message="The last automaton winds down. The cage in the east wall opens.")
    d.chest((box2[2] - 2, S, gall.cz), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.hanging_lantern(box2[2] - 2, F + 5, gall.cz, chain=1)
    d.chest((gall.cx, S, gall.cz), "west", loot_table="incursions:chests/loot/shattered_observatory")
    d.hanging_lantern(gall.cx, gall.top, gall.cz - 4, chain=2)
    d.hanging_lantern(gall.cx, gall.top, gall.cz + 4, chain=2)
    d.encounter("gauntlet", (gx0, S, gz0), (gx1, gall.top - 1, gz1), [
        [((gall.cx + 4, S, gz0 + 1), {"entity": "minecraft:zombie", "count": 1}),
         ((gall.cx + 4, S, gz1 - 1), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
        [((gall.cx + 6, S, gz0 + 1), {"entity": "minecraft:skeleton", "count": 1}),
         ((gall.cx + 6, S, gz1 - 1), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1})],
        [((gall.cx + 6, S, gall.cz - 2), {"entity": "minecraft:pillager", "count": 1}),
         ((gall.cx + 6, S, gall.cz + 2), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1,
                                         "equipment": {"mainhand": "minecraft:stone_sword"}})],
    ], title="The gallery's exhibits come to life")

    # ================================================================== Stair Hall (lock I, double stair)
    p.lock(d_l1, "minecraft:chiseled_quartz_block", "minecraft:waxed_copper_block")
    SZ = stair.cz
    # Landing across the north part of the hall at the upper floor, held up by quartz columns.
    land_edge = stair.z0 + 7
    for x in range(stair.x0 + 1, stair.x1):
        for z in range(stair.z0 + 1, land_edge + 1):
            d.set((x, UP, z), "minecraft:polished_blackstone" if (x + z) % 2 else "minecraft:waxed_cut_copper")
        d.set((x, UP, land_edge), "minecraft:chiseled_quartz_block")
    for x in (CX - 4, CX, CX + 4):
        for y in range(S, UP):
            d.set((x, y, land_edge), "minecraft:quartz_pillar[axis=y]")
        d.set((x, S, land_edge), "minecraft:polished_blackstone_bricks")
    d.hanging_lantern(CX - 2, UP, stair.z0 + 4, chain=1)
    d.hanging_lantern(CX + 2, UP, stair.z0 + 4, chain=1)
    # Two flights up the side walls, rising north to the landing.
    for fx in ((stair.x0 + 1, stair.x0 + 2), (stair.x1 - 2, stair.x1 - 1)):
        for k in range(1, UP - F):
            z = land_edge + (UP - F - k)
            for x in fx:
                for y in range(S, F + k):
                    d.set((x, y, z), "minecraft:polished_blackstone_bricks")
                d.set((x, F + k, z), bs("minecraft:polished_blackstone_brick_stairs", facing="north"))
    # Balustrade along the landing edge between the flights.
    for x in range(stair.x0 + 3, stair.x1 - 2):
        d.set((x, US, land_edge), lootkit.wall_block(kit, "minecraft:polished_blackstone_brick_wall",
                                                      east=x < stair.x1 - 3, west=x > stair.x0 + 3))
    d.set((stair.x0 + 3, US + 1, land_edge), "minecraft:lantern[hanging=false,waterlogged=false]")
    d.set((stair.x1 - 3, US + 1, land_edge), "minecraft:lantern[hanging=false,waterlogged=false]")
    for x in (CX - 3, CX + 3):
        d.hanging_lantern(x, stair.top, SZ + 4, chain=4)
    d.reserve((stair.x0 + 1, US, stair.z0 + 1), (stair.x1 - 1, US + 2, land_edge - 1), "the landing")
    d.reserve((CX - 1, S, land_edge + 1), (CX + 1, S + 1, stair.z1 - 1), "the way from the lock to the stairs")

    # ================================================================== Star Archive (upper west, climb)
    ax0, az0, ax1, az1 = arch.inside()
    # Bookcase towers rising towards the north-west corner, a step at the start.
    towers = [(ax1 - 4, arch.cz + 4, 1), (ax1 - 7, arch.cz + 3, 2), (ax1 - 10, arch.cz + 1, 3),
              (ax1 - 12, arch.cz - 2, 4), (ax1 - 15, arch.cz - 4, 5)]
    for (x, z, h) in towers:
        for dx in (0, 1):
            for dz in (0, 1):
                for y in range(US, US + h):
                    d.set((x + dx, y, z + dz), "minecraft:bookshelf" if y < US + h - 1 else "minecraft:dark_oak_planks")
        d.reserve((x, US + h, z), (x + 1, US + h + 2, z + 1), "head room on a bookcase tower")
    tx, tz, th = towers[-1]
    d.chest((tx, US + th, tz), "east", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((ax0 + 1, US, az1), "north", loot_table="incursions:chests/loot/shattered_observatory")
    d.lectern((ax1 - 2, US, arch.cz - 3), "west", "Archivist's Complaint", [
        "Someone shelved the third key on top of the tall case AGAIN.\n\nYou'll have to climb. "
        "Start at the low case by the door.",
    ], author="The Archivist")
    for r_ in (arch,):
        for y in range(US, r_.top - 1):
            for x in range(r_.x0 + 1, r_.x1):
                for z in (r_.z0, r_.z1):
                    if d.get((x, y, z)) in ("minecraft:quartz_bricks", "minecraft:smooth_quartz", "minecraft:calcite") and y < US + 4:
                        d.set((x, y, z), "minecraft:bookshelf")
    d.hanging_lantern(arch.cx + 4, arch.top, arch.cz, chain=3)
    d.hanging_lantern(arch.cx - 4, arch.top, arch.cz + 4, chain=2)

    # ================================================================== Armillary Room (upper east, fight)
    mx0, mz0, mx1, mz1 = armil.inside()
    # The armillary sphere: copper rings round a gold core, on a plinth.
    mcx, mcz = armil.cx + 1, armil.cz
    d.set((mcx, US, mcz), "minecraft:polished_blackstone_bricks")
    d.set((mcx, US + 1, mcz), "minecraft:waxed_copper_grate")
    core = US + 4
    d.set((mcx, core, mcz), "minecraft:gold_block")
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if dx * dx + dy * dy in (4, 5):
                d.set((mcx + dx, core + dy, mcz), "minecraft:waxed_cut_copper")
    for dz in range(-2, 3):
        for dy in range(-2, 3):
            if dz * dz + dy * dy in (4, 5):
                d.set((mcx, core + dy, mcz + dz), "minecraft:waxed_cut_copper")
    d.chest((armil.x1 - 1, US, armil.cz - 3), "west", loot_table="incursions:chests/loot/shattered_observatory")
    d.chest((armil.x1 - 1, US, armil.cz + 3), "west", loot_table="incursions:chests/loot/shattered_observatory")
    d.hanging_lantern(armil.cx - 5, armil.top, armil.cz, chain=2)
    d.hanging_lantern(armil.cx + 6, armil.top, armil.cz, chain=2)
    d.encounter("armillary", (mx0 + 2, US, mz0), (mx1, armil.top - 1, mz1), [
        [((armil.x1 - 2, US, mz0 + 1), {"entity": "minecraft:skeleton", "count": 1}),
         ((armil.x1 - 2, US, mz1 - 1), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1}),
         ((armil.cx, US, mz1 - 1), {"entity": "minecraft:witch", "count": 1})],
    ], title="The keepers of the sphere")

    # ================================================================== Vestibule (locks II and III)
    p.lock(d_l2, "minecraft:chiseled_quartz_block", "minecraft:waxed_copper_block")
    p.lock(d_l3, "minecraft:chiseled_quartz_block", "minecraft:waxed_copper_block")
    d.hanging_lantern(CX, vest.top, vest.cz, chain=1)

    # ================================================================== Telescope Dome (boss)
    ox0, oz0, ox1, oz1 = dome.inside()
    # The great telescope: a copper tube leaning up from its mount against the north wall.
    mount_z = dome.z0 + 2
    for x in range(CX - 2, CX + 3):
        for z in range(dome.z0 + 1, mount_z + 3):
            for y in range(US, US + 2):
                d.set((x, y, z), "minecraft:polished_blackstone_bricks")
    for i in range(10):
        y = US + 2 + i
        z = mount_z + 2 - i // 2
        if z <= dome.z0:
            break
        for dx in (-1, 0, 1):
            d.set((CX + dx, y, z), "minecraft:waxed_copper_block" if dx == 0 else "minecraft:waxed_cut_copper")
    d.set_heart((CX, US + 2, mount_z + 3))
    for x in (CX - 1, CX + 1):
        d.set((x, US + 1, mount_z + 3), "minecraft:polished_blackstone_bricks")
    d.set((CX, US + 1, mount_z + 3), "minecraft:polished_blackstone_bricks")
    for x in range(CX - 1, CX + 2):
        d.set((x, US, mount_z + 4), bs("minecraft:polished_blackstone_brick_stairs", facing="north"))
    d.reserve((CX, US + 3, mount_z + 3), (CX, US + 3, mount_z + 3), "the heart stays reachable")
    d.chest((CX - 6, US, dome.z0 + 2), "south", loot_table="incursions:chests/loot/shattered_observatory_reliquary")
    d.chest((CX + 6, US, dome.z0 + 2), "south", loot_table="incursions:chests/loot/shattered_observatory_reliquary")
    for sx in (-1, 1):
        for z in (dome.cz - 4, dome.cz + 6):
            x = CX + sx * 8
            d.set((x, US, z), "minecraft:polished_blackstone_bricks")
            d.set((x, US + 1, z), "minecraft:lodestone")
    for dx in range(-7, 8):                          # a star chart inlaid in the floor
        for dz in range(-7, 8):
            r2 = dx * dx + dz * dz
            if 42 <= r2 <= 49 and d.is_air((CX + dx, US, dome.cz + 2 + dz)):
                d.set((CX + dx, UP, dome.cz + 2 + dz), "minecraft:waxed_cut_copper")
    star_floor(dome, 0.03)
    for sx in (-1, 1):
        for sz in (-1, 1):
            d.hanging_lantern(CX + sx * 9, dome.top, dome.cz + sz * 8, chain=6)
    lootkit.mirror_pots(d, dome, "s")
    boss = {"entity": "minecraft:evoker", "count": 1, "name": "The Stargazer", "health_multiplier": 2.5}
    d.encounter("dome", (ox0, US, oz0), (ox1, dome.top - 1, oz1), [
        [((CX, US, dome.cz), boss), ((CX - 5, US, dome.cz + 8), {"entity": "minecraft:skeleton", "count": 1}),
         ((CX + 5, US, dome.cz + 8), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
        [((CX - 10, US, dome.cz + 8), {"entity": "minecraft:pillager", "count": 1}),
         ((CX + 10, US, dome.cz + 8), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1})],
    ], seal=p.cells(d_l3), required=True, boss=True,
        title="The Stargazer", cleared_message="The Stargazer looks away from the lens at last. The heart lies open.")

    lootkit.clear_scatter(d)
    d.skin("minecraft:quartz_bricks")

    d.view("overview", (125, 115, 140), (CX, 8, 64), ortho=40, clip_y=F + 7, caption="The ground floor from above, roofs cut away")
    d.view("upper", (120, 130, 130), (CX, UP + 4, 46), ortho=40, clip_y=UP + 7, caption="The upper floor from above")
    d.view("arrival", (CX, S + 1.6, 107), (CX, S + 2, 90), fov=75, caption="Arrival at the Gatehouse")
    d.view("rotunda", (CX, S + 3, rot.z1 - 1.5), (CX, S + 5, rot.z0), fov=85, caption="The Great Rotunda and its orrery")
    d.view("lens", (lens.x1 - 1, S + 1.6, lens.cz + 0.5), (lens.x0, S + 1.5, lens.cz + 0.5), fov=80, caption="The Lens Workshop: pull the levers under the stars")
    d.view("gallery", (gall.x0 + 1, S + 1.6, gall.cz + 0.5), (gall.x1, S + 1.5, gall.cz + 0.5), fov=80, caption="The Clockwork Gallery and the key cage")
    d.view("stair", (CX, S + 2, stair.z1 - 1.5), (CX, UP, stair.z0), fov=85, caption="The Stair Hall: the double stair up to the landing")
    d.view("archive", (arch.x1 - 1, US + 2, arch.cz + 4.5), (arch.x0 + 2, US + 3, arch.cz - 4), fov=80, caption="The Star Archive: climb the cases to the key")
    d.view("armillary", (armil.x0 + 1, US + 1.6, armil.cz + 0.5), (armil.x1, US + 3, armil.cz + 0.5), fov=80, caption="The Armillary Room")
    d.view("dome", (CX, US + 3, dome.z1 - 1.5), (CX, US + 4, dome.z0), fov=85, caption="The Telescope Dome and the heart under the great lens")
    return d
