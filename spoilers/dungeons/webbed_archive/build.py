"""The Webbed Archive: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A library-shard of Vael. The librarians left; the spiders moved in and started their own collection.

Route: Foyer (arrival) -> the Great Stacks: two floors of shelves, a gallery up ladders on each side
  (a chest at the far end of each, two small gaps to hop), spiders drop in (fight, seals) with
  east  the Reading Room: four levers under four coloured tiles; the catalogue says which to pull
        -> the restricted shelf's bars lift -> chest
  west  the Nursery: webs and egg sacs (fight) -> Rift Key on the reading desk
  north Rift Lock -> the Broodmother's Hall: the Broodmother (mini-boss, required) -> heart + reliquary.
"""
import lootkit

F = 5
S = F + 1
CX = 34


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Webbed Archive", seed=1304)
    d.spec.update({
        "id": "loot/webbed_archive",
        "intro_title": "The Webbed Archive",
        "intro_subtitle": "Overdue.",
        "completion_title": "The archive is quiet",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 3,
        "min_tier": 0,
    })
    WALL = ("minecraft:dark_oak_planks", "minecraft:spruce_planks")
    st = lootkit.Style(kit,
                       wall=Mix((WALL[0], 5), (WALL[1], 1)),
                       floor=Mix(("minecraft:dark_oak_planks", 8), ("minecraft:spruce_planks", 1)),
                       ceil=Mix(("minecraft:dark_oak_planks", 4), ("minecraft:spruce_planks", 1)),
                       base="minecraft:stone_bricks", trim="minecraft:chiseled_stone_bricks",
                       border="minecraft:polished_andesite", stair="minecraft:dark_oak_stairs",
                       pillar="minecraft:dark_oak_log[axis=y]", pillar_foot="minecraft:stone_bricks",
                       pillar_cap="minecraft:chiseled_stone_bricks", pillar_band="minecraft:stripped_dark_oak_log[axis=y]")
    p = lootkit.Plan(d, st, F)
    foyer = p.room("foyer", CX - 6, 70, CX + 6, 80, 7, step=4)
    hall = p.room("hall", CX - 12, 44, CX + 12, 70, 12, columns="")
    read = p.room("reading", CX + 12, 49, CX + 28, 65, 8, step=5, columns="ns")
    nurse = p.room("nursery", CX - 28, 49, CX - 12, 65, 8, step=5, columns="ns")
    brood = p.room("brood", CX - 10, 22, CX + 10, 44, 12, step=5)
    d_foyer = p.door(foyer, "n")
    d_read = p.door(hall, "e")
    d_nurse = p.door(hall, "w")
    d_brood = p.door(hall, "n", width=3, height=4, kind="plain")
    p.niche(foyer, "s", why="return desk")
    p.niche(read, "e", width=9, height=4, why="lever shelf")
    p.niche(read, "n", why="restricted shelf", reserve=True)
    p.niche(brood, "n", width=5, height=6, why="heart shelf")
    p.build()

    def shelves(r, y0, y1):
        """Bookshelves fill the room's walls between y0 and y1 (columns, doors and features stay)."""
        for y in range(y0, y1 + 1):
            for x in range(r.x0, r.x1 + 1):
                for z in (r.z0, r.z1):
                    if d.get((x, y, z)) in WALL:
                        d.set((x, y, z), "minecraft:bookshelf")
            for z in range(r.z0, r.z1 + 1):
                for x in (r.x0, r.x1):
                    if d.get((x, y, z)) in WALL:
                        d.set((x, y, z), "minecraft:bookshelf")

    def webs(x0, z0, x1, z1, y0, y1, chance):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                for y in range(y0, y1 + 1):
                    if d.rng.random() < chance and d.is_air((x, y, z)):
                        d.set((x, y, z), "minecraft:cobweb")

    def corner_webs(r, y, chance=0.6):
        for x, z in ((r.x0 + 1, r.z0 + 1), (r.x1 - 1, r.z0 + 1), (r.x0 + 1, r.z1 - 1), (r.x1 - 1, r.z1 - 1)):
            for dx in (0, 1 if x == r.x0 + 1 else -1):
                for dz in (0, 1 if z == r.z0 + 1 else -1):
                    if d.rng.random() < chance and d.is_air((x + dx, y, z + dz)):
                        d.set((x + dx, y, z + dz), "minecraft:cobweb")

    for r in (foyer, read, nurse, brood):
        shelves(r, S, r.top - 2)
    shelves(hall, S, hall.top - 2)

    # ================================================================== Foyer (arrival)
    d.set_entry((CX, S, 76))
    for x in range(CX - 2, CX + 3):          # the return desk
        d.set((x, S, foyer.z1 - 2), bs("minecraft:dark_oak_slab", type="top"))
    d.set((CX - 2, S + 1, foyer.z1 - 2), "minecraft:candle[candles=3,lit=true]")
    d.set((CX + 2, S + 1, foyer.z1 - 2), "minecraft:candle[candles=3,lit=true]")
    d.lectern((CX - 3, S, 75), "east", "Catalogue", [
        "THE WEBBED ARCHIVE\nShelving guide\n\nRED shelf: bestiaries\nGREEN shelf: herbals\n\n"
        "BLUE and YELLOW: restricted. Do not pull.",
        "The key to the north hall was last signed out to the nursery desk.\n\nThe nursery is no longer "
        "a place for reading.",
    ], author="The Head Librarian")
    lootkit.lanterns(d, foyer, chain=2, step=6, pad=4)
    corner_webs(foyer, foyer.top - 1)

    # ================================================================== Great Stacks (two floors, fight)
    x0, z0, x1, z1 = hall.inside()
    G = S + 4                                    # gallery floor
    for side in (-1, 1):
        xs = (hall.x0 + 1, hall.x0 + 2) if side < 0 else (hall.x1 - 2, hall.x1 - 1)
        rail_x = hall.x0 + 3 if side < 0 else hall.x1 - 3
        for z in range(z0, z1 + 1):
            gap = z in (hall.cz - 2, hall.cz + 2)
            for x in xs:
                if not gap:
                    d.set((x, G, z), "minecraft:spruce_planks")
            if not gap:
                d.set((rail_x, G, z), bs("minecraft:dark_oak_slab", type="bottom"))
        # Ladder up at the south end.
        lx = xs[0] if side < 0 else xs[1]
        for y in range(S, G + 2):
            d.set((lx, y, z1), "minecraft:ladder[facing=north,waterlogged=false]")
        d.reserve((xs[1] if side < 0 else xs[0], G + 1, z0), (xs[1] if side < 0 else xs[0], G + 2, z1 - 1), "gallery walkway")
        d.chest((lx, G + 1, z0), "south", loot_table="incursions:chests/loot/webbed_archive")
    # Reading tables down the middle, mirrored.
    for sx in (-1, 1):
        for z in (hall.cz - 7, hall.cz + 5):
            for dz in range(3):
                d.set((CX + sx * 4, S, z + dz), bs("minecraft:dark_oak_slab", type="top"))
            d.set((CX + sx * 4, S + 1, z + 1), "minecraft:candle[candles=2,lit=true]")
    for z in range(z0 + 1, z1):
        d.set((CX, F, z), "minecraft:stripped_spruce_log[axis=z]")
    lootkit.lanterns(d, hall, chain=3, step=8, pad=5)
    webs(x0 + 4, z0, x1 - 4, z1, hall.top - 2, hall.top - 1, 0.08)
    seal = p.open_cells(d_foyer) + p.open_cells(d_read) + p.open_cells(d_nurse)
    d.encounter("stacks", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 6, S, hall.cz - 2), {"entity": "minecraft:spider", "count": 1}),
         ((CX + 6, S, hall.cz - 2), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX, S, z0 + 2), {"entity": "minecraft:skeleton", "count": 1})],
        [((CX - 8, S, z0 + 2), {"entity": "minecraft:spider", "count": 1, "per_extra_player": 1}),
         ((CX + 8, S, z0 + 2), {"entity": "minecraft:spider", "count": 1})],
    ], seal=seal, title="Something drops from the shelves", cleared_message="The stacks fall quiet. Shh.")

    # ================================================================== Reading Room (east, lever shelf)
    rx0, rz0, rx1, rz1 = read.inside()
    banners = ["red", "blue", "green", "yellow"]     # coloured tiles above each lever
    right = {"red": True, "blue": False, "green": True, "yellow": False}
    checks = []
    for i, (colour, z) in enumerate(zip(banners, (read.cz - 3, read.cz - 1, read.cz + 1, read.cz + 3))):
        d.set((read.x1, S + 1, z), "minecraft:chiseled_stone_bricks")
        lever = (read.x1 - 1, S + 1, z)
        d.set(lever, "minecraft:lever[face=wall,facing=west,powered=false]")
        d.set((read.x1, S + 2, z), f"minecraft:{colour}_glazed_terracotta[facing=west]")
        d.set((read.x1, S + 3, z), f"minecraft:{colour}_concrete")
        checks.append((lever, "minecraft:lever", {"powered": "true" if right[colour] else "false"}))
        d.reserve((read.x1 - 2, S, z), (read.x1 - 2, S + 1, z), f"standing room at the {colour} lever")
    for z in (read.cz - 4, read.cz - 2, read.cz, read.cz + 2, read.cz + 4):
        for y in (S + 2, S + 3):
            d.set((read.x1, y, z), "minecraft:bookshelf")
    box, wall_cells = lootkit.side_room(d, st, "n", read, 3, 5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "x"))
    d.gate("restricted", [(c, "minecraft:air") for c in wall_cells], {"blocks": checks},
           message="Click. The restricted shelf's bars lift.")
    shelves(type("R", (), {"x0": box[0], "x1": box[2], "z0": box[1], "z1": box[3]}), S, S + 3)
    d.chest((read.cx, S, box[1] + 2), "south", loot_table="incursions:chests/loot/webbed_archive")
    d.hanging_lantern(read.cx, F + 5, box[1] + 2, chain=1)
    d.lectern((read.cx, S, read.cz + 4), "north", "Note on the Desk", [
        "Whoever keeps pulling the blue lever: STOP.\n\nRed and green only. Everything else stays down.",
    ], author="The Head Librarian")
    d.hanging_lantern(read.cx - 3, read.top, read.cz, chain=2)
    d.hanging_lantern(read.cx + 3, read.top, read.cz, chain=2)
    corner_webs(read, read.top - 1)

    # ================================================================== Nursery (west, fight, key)
    nx0, nz0, nx1, nz1 = nurse.inside()
    d.chest((nurse.cx, S, nurse.cz), "east", items=[{"slot": 13, "id": "incursions:rift_key"}])
    for dz in (-1, 1):
        d.set((nurse.cx, S, nurse.cz + dz), bs("minecraft:dark_oak_slab", type="top"))
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = nurse.cx + sx * 4, nurse.cz + sz * 4
            d.set((x, S, z), "minecraft:bone_block[axis=y]")
            d.set((x, S + 1, z), "minecraft:cobweb")
    webs(nx0 + 1, nz0 + 1, nx1 - 2, nz1 - 1, S, nurse.top - 1, 0.04)
    for x in range(nx0, nx1 + 1):       # keep the way to the key and the door clear
        for y in (S, S + 1):
            if d.get((x, y, nurse.cz)) == "minecraft:cobweb":
                d.set((x, y, nurse.cz), "minecraft:air")
    d.chest((nurse.x0 + 2, S, nurse.cz), "east", loot_table="incursions:chests/loot/webbed_archive")
    d.hanging_lantern(nurse.cx, nurse.top, nurse.cz - 4, chain=2)
    d.hanging_lantern(nurse.cx, nurse.top, nurse.cz + 4, chain=2)
    d.encounter("nursery", (nx0, S, nz0), (nx1 - 2, nurse.top - 1, nz1), [
        [((nurse.cx - 4, S, nz0 + 1), {"entity": "minecraft:spider", "count": 1}),
         ((nurse.cx - 4, S, nz1 - 1), {"entity": "minecraft:cave_spider", "count": 1, "per_extra_player": 1})],
        [((nurse.cx - 2, S, nz0 + 1), {"entity": "minecraft:cave_spider", "count": 1}),
         ((nurse.cx - 2, S, nz1 - 1), {"entity": "minecraft:spider", "count": 1})],
    ], title="The egg sacs split")

    # ================================================================== Broodmother's Hall (boss)
    p.lock(d_brood, "minecraft:chiseled_stone_bricks", "minecraft:dark_oak_planks")
    bx0, bz0, bx1, bz1 = brood.inside()
    for step in range(3):
        for x in range(CX - 3 - step, CX + 4 + step):
            for y in range(S, S + 3 - step):
                d.set((x, y, brood.z0 + 1 + step), "minecraft:stone_bricks" if step else "minecraft:polished_andesite")
            d.set((x, S + 2 - step, brood.z0 + 2 + step), bs("minecraft:stone_brick_stairs", facing="north"))
    for x in range(CX - 3, CX + 4):
        d.set((x, S + 2, brood.z0 + 1), "minecraft:polished_andesite")
    d.set_heart((CX, S + 3, brood.z0 + 1))
    for x in (CX - 2, CX + 2):
        for y in range(S + 3, S + 6):
            d.set((x, y, brood.z0 + 1), "minecraft:dark_oak_log[axis=y]")
    for x in range(CX - 2, CX + 3):
        d.set((x, S + 6, brood.z0 + 1), "minecraft:stripped_dark_oak_log[axis=x]")
    # Freestanding stacks, mirrored, with webs strung between them.
    for sx in (-1, 1):
        for z in (brood.cz - 2, brood.cz + 4):
            for k in range(4, 8):
                for y in range(S, S + 3):
                    d.set((CX + sx * k, y, z), "minecraft:bookshelf")
    webs(bx0, bz0 + 4, bx1, bz1, brood.top - 3, brood.top - 1, 0.1)
    d.chest((CX - 6, S, brood.z0 + 2), "south", loot_table="incursions:chests/loot/webbed_archive_reliquary")
    d.chest((CX + 6, S, brood.z0 + 2), "south", loot_table="incursions:chests/loot/webbed_archive")
    for x in (CX - 6, CX + 6):
        d.set((x, S + 3, brood.z0 + 1), "minecraft:black_wall_banner[facing=south]")
    lootkit.lanterns(d, brood, chain=4, step=8, pad=4)
    boss = {"entity": "minecraft:spider", "count": 1, "name": "The Broodmother", "health_multiplier": 4.0}
    d.encounter("brood", (bx0, S, bz0), (bx1, brood.top - 1, bz1), [
        [((CX, S, brood.cz + 1), boss), ((CX - 3, S, brood.cz + 8), {"entity": "minecraft:cave_spider", "count": 1}),
         ((CX + 3, S, brood.cz + 8), {"entity": "minecraft:cave_spider", "count": 1, "per_extra_player": 1})],
        [((CX - 8, S, brood.cz + 8), {"entity": "minecraft:spider", "count": 1}),
         ((CX + 8, S, brood.cz + 8), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1})],
    ], seal=p.cells(d_brood), required=True, boss=True,
        title="The Broodmother", cleared_message="The Broodmother curls up for good. The heart lies open.")

    lootkit.clear_scatter(d)
    d.skin("minecraft:dark_oak_planks")

    d.view("overview", (100, 105, 110), (CX, 5, 48), ortho=32, clip_y=F + 6, caption="The whole archive from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 77), (CX, S + 1, 64), fov=75, caption="Arrival in the Foyer")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S + 2, hall.z0), fov=80, caption="The Great Stacks: galleries both sides, the Rift Lock ahead")
    d.view("gallery", (hall.x0 + 1.5, G + 2.6, hall.z1 - 1.5), (hall.x0 + 1.5, G + 1, hall.z0), fov=75, caption="Up the ladder: the west gallery and its two gaps")
    d.view("reading", (read.x0 + 1, S + 1.6, read.cz + 0.5), (read.x1, S + 1.5, read.cz + 0.5), fov=80, caption="The Reading Room: four levers under four colours")
    d.view("nursery", (nurse.x1 - 1, S + 1.6, nurse.cz + 0.5), (nurse.x0, S + 1.5, nurse.cz + 0.5), fov=80, caption="The Nursery and the key on the desk")
    d.view("brood", (CX, S + 3, hall.z0 - 1.5), (CX, S + 2, brood.z0), fov=80, caption="The Broodmother's Hall")
    return d
