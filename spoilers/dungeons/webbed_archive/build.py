"""The Webbed Archive: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A library-shard of Vael. The librarians left; the spiders moved in and started their own collection.

Size S. Route: Foyer (arrival; an overdue notice on the return desk) -> the Great Stacks: two floors of shelves, a
  gallery up ladders on each side, spiders drop in (fight, seals) with
  east  the Reading Room: a card catalogue of three lecterns (Bestiaries, Herbals, Histories), each with a
        comparator reading its page. The day's request slip asks for three books in riddles; open each catalogue
        at the right title and the reserved shelf's bars lift -> Rift Key + chest.
  west  the Nursery: webs and egg sacs (fight). The call-number wall: twelve chiseled bookcases, cases I-IV
        marked by candles, shelves counted down from the top. The overdue book's call number is in the Bestiaries
        catalogue; strike that bookcase and the case swings away -> Rift Key. A wrong one drops cave spiders.
  north two Rift Locks -> the Broodmother's Hall: the Broodmother (a spider, much enlarged in attitude). She
        hangs up in the webs where weapons can't reach while her four egg sacs stand (break them: each lets out
        a cave spider), then drops to fight, leaping and calling her young.
Secrets: the reading nook behind the one empty bookcase on the west gallery; the den behind the thick webs in
  the Nursery's south-west corner.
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
        "size": "S",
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
    ante = p.room("ante", CX - 4, 38, CX + 4, 44, 6, columns="")
    brood = p.room("brood", CX - 10, 14, CX + 10, 38, 13, step=5)
    d_foyer = p.door(foyer, "n")
    d_read = p.door(hall, "e")
    d_nurse = p.door(hall, "w")
    d_lock1 = p.door(hall, "n", width=3, height=4, kind="plain")
    d_brood = p.door(ante, "n", width=3, height=4, kind="plain")
    p.niche(foyer, "s", why="return desk")
    p.niche(read, "e", width=11, height=4, why="card catalogue")
    p.niche(nurse, "w", width=9, height=3, why="call-number wall")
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
    d.lectern((CX - 3, S, 75), "east", "Overdue Notices", [
        "OVERDUE\n\n'On the Keeping of Spiders'\n\nBorrowed for the nursery. Now 412 years late. "
        "Reshelve at once, in its proper case and shelf. The catalogue knows where.",
        "OVERDUE\n\n'Sheep: Do Not Shear'\n\nBorrower unknown. Pages chewed. Faint smell of wool.",
    ], author="The Head Librarian")
    d.open_area((CX - 2, S, foyer.z0 + 1), (CX + 2, S, foyer.z1 - 3), "the arrival walk")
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
    # The reading nook (a secret): one bookcase on the west gallery stands empty, and it gives when struck.
    nook_z = hall.z0 + 2
    nook = [(hall.x0, G + 1, nook_z), (hall.x0, G + 2, nook_z)]
    d.room((hall.x0 - 5, G, nook_z - 2), (hall.x0, G + 4, nook_z + 2), st.wall, floor="minecraft:dark_oak_planks",
           ceiling="minecraft:dark_oak_planks")
    for c in nook:
        d.set(c, "minecraft:chiseled_bookshelf[facing=east,slot_0_occupied=false,slot_1_occupied=false,slot_2_occupied=false,"
                 "slot_3_occupied=false,slot_4_occupied=false,slot_5_occupied=false]")
    d.breakable("reading_nook", nook, hits=3)
    d.chest((hall.x0 - 3, G + 1, nook_z), "east", loot_table="incursions:chests/loot/webbed_archive")
    d.set((hall.x0 - 3, G + 1, nook_z - 1), "minecraft:dark_oak_stairs[facing=east]")
    d.set((hall.x0 - 3, G + 1, nook_z + 1), "minecraft:lantern[hanging=false]")
    d.secret("reading_nook", (hall.x0 - 4, G + 1, nook_z - 1), (hall.x0 - 1, G + 2, nook_z + 1),
             message="The reading nook: somebody's favourite chair, and their stash.")
    # Freestanding stacks either side of the aisle, three rows each side of the cross aisle, mirrored.
    for sx in (-1, 1):
        for z in (hall.cz - 10, hall.cz - 7, hall.cz - 4, hall.cz + 4, hall.cz + 7, hall.cz + 10):
            for k in range(3, 9):
                x = CX + sx * k
                for y in range(S, S + 3):
                    d.set((x, y, z), "minecraft:bookshelf")
                d.set((x, S + 3, z), bs("minecraft:dark_oak_slab", type="bottom"))
            d.set((CX + sx * 3, S + 3, z), "minecraft:candle[candles=2,lit=true]")
    d.open_area((CX - 2, S, z0), (CX + 2, S, z1), "the main aisle")
    d.open_area((x0, S, hall.cz - 2), (x1, S, hall.cz + 2), "the cross aisle to the wings")
    d.open_area((x0, S, z0), (x0 + 2, S, z1), "the walk under the west gallery")
    d.open_area((x1 - 2, S, z0), (x1, S, z1), "the walk under the east gallery")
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

    # ================================================================== Reading Room (east, card catalogue)
    rx0, rz0, rx1, rz1 = read.inside()
    CATALOGUES = {
        "Bestiaries": ["A Bestiary of Bats\n\nCase I, shelf 1", "Owls and Other Nuisances\n\nCase I, shelf 3",
                       "On the Keeping of Spiders\n\nCase III, shelf 2", "Squids: A Defence\n\nCase II, shelf 1",
                       "The Silverfish Problem\n\nCase IV, shelf 3", "Goats, Considered\n\nCase II, shelf 3",
                       "Sheep: Do Not Shear\n\nCase IV, shelf 2\n(filed under Threats)", "Things That Bite\n\nCase I, shelf 2"],
        "Herbals": ["Mosses of the Lower Stacks", "Mushrooms You Should Not", "Glow Berries and Where They Hang",
                    "Ferns: An Apology", "Cactus for Beginners", "The Chorus Fruit Question", "Kelp", "Wheat, Briefly"],
        "Histories": ["The First Shelving", "The Fall of Vael", "A History of Overdue Books", "The Great Dust",
                      "Librarians Lost, vols. I-IX", "The Night the Spiders Came", "Ink", "Index of Histories"],
    }
    WANT = {"Bestiaries": 4, "Herbals": 2, "Histories": 1}           # page (0-based) each must lie open at
    signals = []
    for (name, pages), z in zip(CATALOGUES.items(), (read.cz - 4, read.cz, read.cz + 4)):
        lx = read.x1 - 2
        d.lectern((lx, S, z), "west", f"Catalogue: {name}", pages, author="The Head Librarian")
        # A comparator reads the lectern's page and feeds the shelf mechanism in the wall behind it.
        d.set((lx + 1, S, z), "minecraft:comparator[facing=west,mode=compare,powered=false]")
        d.set((read.x1, S, z), "minecraft:chiseled_stone_bricks")
        level = (14 * WANT[name]) // (len(pages) - 1) + 1
        signals.append(((read.x1, S, z), level, level))
        d.reserve((lx - 1, S, z), (lx - 1, S + 1, z), f"room to read the {name} catalogue")
    for z in (read.cz - 2, read.cz + 2):
        d.set((read.x1 - 1, S, z), "minecraft:dark_oak_planks")
        d.set((read.x1 - 1, S + 1, z), "minecraft:candle[candles=2,lit=true]")
    box, wall_cells = lootkit.side_room(d, st, "n", read, 3, 5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "x"))
    d.gate("reserved_shelf", [(c, "minecraft:air") for c in wall_cells], d.when(power=signals), hold_ticks=20,
           message="The catalogue clicks. The reserved shelf's bars lift.")
    shelves(type("R", (), {"x0": box[0], "x1": box[2], "z0": box[1], "z1": box[3]}), S, S + 3)
    d.chest((read.cx, S, box[1] + 2), "south", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((read.cx - 1, S, box[1] + 2), "south", loot_table="incursions:chests/loot/webbed_archive")
    d.hanging_lantern(read.cx, F + 5, box[1] + 2, chain=1)
    d.lectern((read.cx - 2, S, read.cz), "east", "Requests for Today", [
        "To be laid open for the reading room:\n\n- the history of how this place broke away\n"
        "- the herbal of what glows on the vines below\n- the bestiary of the little grey things in the stone",
        "Leave the catalogues open where you found them. Do not take them. They know.",
    ], author="The Head Librarian")
    # Reading desks, mirrored about the room's middle.
    for sz in (-1, 1):
        for cx in (read.cx - 3, read.cx + 2):
            for dx in (-1, 0, 1):
                d.set((cx + dx, S, read.cz + sz * 4), bs("minecraft:dark_oak_slab", type="top"))
            d.set((cx, S + 1, read.cz + sz * 4), "minecraft:candle[candles=1,lit=true]")
            d.set((cx, S, read.cz + sz * 5), bs("minecraft:dark_oak_stairs", facing="south" if sz > 0 else "north"))
    d.open_area((rx0, S, read.cz - 1), (read.x1 - 3, S, read.cz + 1), "the walk from the door to the catalogue")
    d.open_area((read.x1 - 3, S, rz0), (read.x1 - 1, S, rz1), "the floor before the catalogue")
    d.hanging_lantern(read.cx - 3, read.top, read.cz, chain=2)
    d.hanging_lantern(read.cx + 3, read.top, read.cz, chain=2)
    corner_webs(read, read.top - 1)

    # ================================================================== Nursery (west, fight, call-number wall)
    nx0, nz0, nx1, nz1 = nurse.inside()
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = nurse.cx + sx * 3 + 1, nurse.cz + sz * 4
            d.set((x, S, z), "minecraft:mushroom_stem")
            d.set((x, S + 1, z), "minecraft:cobweb")
    d.set((nurse.cx + 4, S, nurse.cz), bs("minecraft:dark_oak_slab", type="top"))
    d.set((nurse.cx + 4, S + 1, nurse.cz), "minecraft:candle[candles=1,lit=false]")
    webs(nx0 + 3, nz0 + 1, nx1 - 2, nz1 - 1, S + 2, nurse.top - 1, 0.05)
    # The call-number wall: four bookcases of three shelves in the west wall, numbered by candles on the ledge.
    CASES = [nurse.cz - 3, nurse.cz - 1, nurse.cz + 1, nurse.cz + 3]
    RIGHT = (2, 1)                                       # case III, shelf 2 (counted down from the top)
    wrong = []
    for i, z in enumerate(CASES):
        for k, y in enumerate((S + 2, S + 1, S)):
            occ = {f"slot_{n}_occupied": "true" if d.rng.random() < 0.6 else "false" for n in range(6)}
            d.set((nurse.x0, y, z), bs("minecraft:chiseled_bookshelf", facing="east", **occ))
            if (i, k) != RIGHT:
                wrong.append((nurse.x0, y, z))
        d.set((nurse.x0 + 1, S + 3, z), bs("minecraft:dark_oak_slab", type="top"))
        d.set((nurse.x0 + 1, S + 4, z), f"minecraft:candle[candles={i + 1},lit=true]")
    for z in (nurse.cz - 4, nurse.cz - 2, nurse.cz, nurse.cz + 2, nurse.cz + 4):
        for y in (S, S + 1, S + 2):
            d.set((nurse.x0, y, z), "minecraft:bookshelf")
    case_z = CASES[RIGHT[0]]
    right = (nurse.x0, (S + 2, S + 1, S)[RIGHT[1]], case_z)
    box, _ = lootkit.side_room(d, st, "w", nurse, 1, 5, at=case_z)
    swing = [((nurse.x0, y, case_z), "minecraft:air") for y in (S, S + 1, S + 2)]
    d.gate("reshelved", swing, d.when(touched=[(right, 6)]), actions=[d.act_flag("reshelved"), d.act_sound("minecraft:block.wooden_door.open", right, 1.0, 0.6)],
           message="The book slides home. With a creak, the whole case swings away.")
    d.trigger("misshelved", d.when(any=[d.when(touched=[(c, 4)]) for c in wrong], not_=d.when(flags=["reshelved"])),
              [d.act_spawn([((nurse.x0 + 3, S + 3, nurse.cz - 2), {"entity": "minecraft:cave_spider", "count": 1}),
                            ((nurse.x0 + 3, S + 3, nurse.cz + 2), {"entity": "minecraft:cave_spider", "count": 1})])],
              cooldown_ticks=100, message="Wrong shelf. Something drops from the webs above.")
    d.chest((box[0] + 2, S, case_z), "east", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.set((box[0] + 3, S, case_z), "minecraft:candle[candles=4,lit=true]")
    d.lectern((nurse.x0 + 3, S, nurse.cz + 5), "west", "Shelving Rules", [
        "Every book has its case and its shelf.\n\nCases by their numerals, left to right. Shelves counted down "
        "from the top, as any civilised library does.",
    ], author="The Head Librarian")
    d.open_area((nx0, S, nurse.cz - 4), (nx0 + 2, S, nurse.cz + 4), "the floor before the call-number wall")
    d.open_area((nx0, S, nurse.cz - 1), (nx1, S, nurse.cz + 1), "the walk from the door to the wall")
    # The den (a secret) behind the thick webs in the south-west corner.
    den_z = nz1
    for y in (S, S + 1):
        d.set((nx0, y, nurse.z1), "minecraft:air")
        d.set((nx0, y, nz1), "minecraft:cobweb")
        d.set((nx0 + 1, y, nz1), "minecraft:cobweb")
        d.set((nx0, y, nz1 - 1), "minecraft:cobweb")
    d.room((nx0 - 2, F, nurse.z1), (nx0 + 3, F + 4, nurse.z1 + 4), st.wall, floor="minecraft:dark_oak_planks",
           ceiling="minecraft:dark_oak_planks")
    for y in (S, S + 1):
        d.set((nx0, y, nurse.z1), "minecraft:cobweb")
    d.reserve((nx0, S, nurse.z1), (nx0, S + 1, nurse.z1), "the way into the den")
    d.chest((nx0, S, nurse.z1 + 3), "north", loot_table="incursions:chests/loot/webbed_archive")
    d.set((nx0 + 1, S, nurse.z1 + 3), "minecraft:skeleton_skull[rotation=8]")
    d.set((nx0 - 1, S, nurse.z1 + 2), "minecraft:cobweb")
    d.secret("spider_den", (nx0 - 1, S, nurse.z1 + 1), (nx0 + 2, S + 1, nurse.z1 + 3),
             message="The den: someone else's collection. Mostly boots.")
    d.hanging_lantern(nurse.cx, nurse.top, nurse.cz - 4, chain=2)
    d.hanging_lantern(nurse.cx, nurse.top, nurse.cz + 4, chain=2)
    d.encounter("nursery", (nx0, S, nz0), (nx1 - 2, nurse.top - 1, nz1), [
        [((nurse.cx - 4, S, nz0 + 1), {"entity": "minecraft:spider", "count": 1}),
         ((nurse.cx - 4, S, nz1 - 1), {"entity": "minecraft:cave_spider", "count": 1, "per_extra_player": 1})],
        [((nurse.cx - 2, S, nz0 + 1), {"entity": "minecraft:cave_spider", "count": 1}),
         ((nurse.cx - 2, S, nz1 - 1), {"entity": "minecraft:spider", "count": 1})],
    ], seal=p.open_cells(d_nurse), title="The egg sacs split")

    # ================================================================== the locks and the Broodmother's Hall (boss)
    p.lock(d_lock1, "minecraft:chiseled_stone_bricks", "minecraft:dark_oak_planks")
    p.lock(d_brood, "minecraft:chiseled_stone_bricks", "minecraft:dark_oak_planks")
    for sx in (-1, 1):
        d.set((CX + sx * 3, S, ante.cz), "minecraft:lantern[hanging=false]")
    d.open_area((ante.x0 + 1, S, ante.z0 + 1), (ante.x1 - 1, S, ante.z1 - 1), "the antechamber")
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
    for sx in (-1, 1):
        for z in (brood.cz - 2, brood.cz + 4):
            for k in range(4, 8):
                for y in range(S, S + 3):
                    d.set((CX + sx * k, y, z), "minecraft:bookshelf")
    # The web canopy she hangs in, high over the middle of the hall.
    WEB_Y = brood.top - 4
    for x in range(CX - 7, CX + 8):
        for z in range(brood.cz - 4, brood.cz + 6):
            if d.rng.random() < 0.35:
                d.set((x, WEB_Y + d.rng.randrange(3), z), "minecraft:cobweb")
    # Four egg sacs in the corners, webbed to the walls; each one broken lets out a cave spider.
    sacs = {"sac_nw": (bx0 + 2, bz0 + 7), "sac_ne": (bx1 - 2, bz0 + 7), "sac_sw": (bx0 + 2, bz1 - 3), "sac_se": (bx1 - 2, bz1 - 3)}
    for bid, (x, z) in sacs.items():
        cells = [(x, S, z), (x, S + 1, z)]
        for c in cells:
            d.set(c, "minecraft:mushroom_stem")
        d.set((x, S + 2, z), "minecraft:cobweb")
        d.set((x + (1 if x < CX else -1), S, z), "minecraft:cobweb")
        d.breakable(bid, cells, hits=3)
        d.trigger(f"{bid}_hatches", d.when(flags=[f"broken:{bid}"]),
                  [d.act_spawn([((x, S, z), {"entity": "minecraft:cave_spider", "count": 1})], encounter="brood")], repeat=False)
    d.chest((CX - 7, S, brood.z0 + 2), "south", loot_table="incursions:chests/loot/webbed_archive_reliquary")
    d.chest((CX + 7, S, brood.z0 + 2), "south", loot_table="incursions:chests/loot/webbed_archive")
    for x in (CX - 7, CX + 7):
        d.set((x, S + 3, brood.z0 + 1), "minecraft:black_wall_banner[facing=south]")
    lootkit.lanterns(d, brood, chain=3, step=8, pad=4)
    d.open_area((bx0, S, bz0 + 4), (bx1, S, bz1), "the Broodmother's hall: room to fight in")
    boss = {"entity": "minecraft:spider", "count": 1, "name": "The Broodmother", "boss": True, "health_multiplier": 5.0,
            "attributes": {"minecraft:generic.scale": 2.0}}
    perch = [(CX - 4, WEB_Y, brood.cz), (CX + 4, WEB_Y, brood.cz + 2), (CX, WEB_Y, brood.cz - 3)]
    d.encounter("brood", (bx0, S, bz0), (bx1, brood.top - 1, bz1), [
        [((CX, S, brood.cz + 1), boss), ((CX - 3, S, brood.cz + 8), {"entity": "minecraft:cave_spider", "count": 1}),
         ((CX + 3, S, brood.cz + 8), {"entity": "minecraft:cave_spider", "count": 1, "per_extra_player": 1})],
    ], seal=p.cells(d_brood), required=True, boss=True, boss_bar="The Broodmother",
        title="The Broodmother", cleared_message="The Broodmother curls up for good. The heart lies open.",
        boss_script=d.boss_script(
            shield=d.when(flags=[f"broken:{b}" for b in sacs]),
            exposed_message="The last sac bursts. The Broodmother drops from her webs!",
            phases=[(0.5, [], "The Broodmother screeches for her young.")],
            abilities=[d.ability("perch", every=40, points=perch, when="shielded"),
                       d.ability("summon", every=260, max=3, when="shielded",
                                 mobs=[((CX - 6, S, bz1 - 2), {"entity": "minecraft:cave_spider", "count": 1}),
                                       ((CX + 6, S, bz1 - 2), {"entity": "minecraft:cave_spider", "count": 1})]),
                       d.ability("aggro", every=20, when="exposed"),
                       d.ability("leap", every=100, strength=1.0, when="exposed"),
                       d.ability("summon", every=300, max=3, from_phase=1, when="exposed",
                                 mobs=[((CX - 6, S, bz1 - 2), {"entity": "minecraft:spider", "count": 1}),
                                       ((CX + 6, S, bz1 - 2), {"entity": "minecraft:cave_spider", "count": 1})])]))

    lootkit.clear_scatter(d)
    d.skin("minecraft:dark_oak_planks")

    d.view("overview", (100, 105, 110), (CX, 5, 48), ortho=32, clip_y=F + 6, caption="The whole archive from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 77), (CX, S + 1, 64), fov=75, caption="Arrival in the Foyer")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S + 2, hall.z0), fov=80, caption="The Great Stacks: galleries both sides, the Rift Lock ahead")
    d.view("gallery", (hall.x0 + 1.5, G + 2.6, hall.z1 - 1.5), (hall.x0 + 1.5, G + 1, hall.z0), fov=75, caption="Up the ladder: the west gallery and its two gaps")
    d.view("reading", (read.x0 + 1, S + 1.6, read.cz + 0.5), (read.x1, S + 1, read.cz + 0.5), fov=80, caption="The Reading Room: the card catalogue, its comparators and the reserved shelf")
    d.view("nursery", (nurse.x1 - 1, S + 1.6, nurse.cz + 0.5), (nurse.x0, S + 1.5, nurse.cz + 0.5), fov=80, caption="The Nursery and the call-number wall: cases I-IV under their candles")
    d.view("brood", (CX, S + 3, ante.z0 - 1.5), (CX, S + 3, brood.z0), fov=80, caption="The Broodmother's Hall: the web canopy and the egg sacs")
    return d
