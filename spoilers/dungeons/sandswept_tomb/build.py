"""The Sandswept Tomb: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A desert king's tomb, half buried, still guarded by the wrapped dead.

Size S. Route: Tomb Steps (arrival) -> the Hall of Kings: obelisks and braziers, husks rise (fight, seals) with
  west  the Gods' Floor: five rows of glazed tiles, each row with one tile of each god. The mural over the far
        bars shows the gods in procession, first to last (left to right as you face it). Step on that god's tile
        in each row, in order. A wrong tile (or stepping back) clicks, resets the walk and lets a husk out of
        the walls. Done -> the bars lift: Rift Key and a gold ingot.
  east  the Offering Room: three carved mourners hold a sheaf of wheat, a bone and a gold block. Lay the same
        on the altar before each (drop it there, or stand on the altar carrying it; the tomb takes it). All
        three given -> the bars lift: Rift Key. Wheat and bone are in the embalmers' chest in the hall; the
        gold comes from the Gods' Floor. The dead rise when you first walk in (fight).
  north two Rift Locks -> the King's Chamber: the Sand-Wrapped King (Cataclysm's Wadjet). Weapons do nothing
        except while it stands in the shaft of sunlight in the middle of the chamber and someone strikes (or
        shoots) one of the two sun mirrors: then it is open for eight seconds. It slips about the hall while
        warded, and calls husks from half health.
Secrets: the robbers' tunnel behind the sand drift on the Tomb Steps; the burial niche behind the throne (a dark gap
  in the wall above the dais).
"""
import lootkit

F = 5
S = F + 1
CX = 34


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Sandswept Tomb", seed=1302)
    d.spec.update({
        "id": "loot/sandswept_tomb",
        "intro_title": "The Sandswept Tomb",
        "intro_subtitle": "Mind the wrappings.",
        "completion_title": "The king sleeps again",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 3,
        "min_tier": 0,
        "size": "S",
    })
    WALL = Mix(("minecraft:sandstone", 6), ("minecraft:cut_sandstone", 3), ("minecraft:smooth_sandstone", 1))
    st = lootkit.Style(kit,
                       wall=WALL,
                       floor=Mix(("minecraft:smooth_sandstone", 5), ("minecraft:sandstone", 2), ("minecraft:cut_sandstone", 1)),
                       ceil=Mix(("minecraft:cut_sandstone", 4), ("minecraft:sandstone", 2)),
                       base="minecraft:smooth_red_sandstone", trim="minecraft:chiseled_sandstone",
                       border="minecraft:cut_red_sandstone", stair="minecraft:sandstone_stairs",
                       pillar="minecraft:cut_sandstone", pillar_foot="minecraft:smooth_red_sandstone",
                       pillar_cap="minecraft:chiseled_sandstone", pillar_band="minecraft:orange_terracotta")
    p = lootkit.Plan(d, st, F)
    steps = p.room("steps", CX - 6, 70, CX + 6, 80, 7, step=4)
    hall = p.room("hall", CX - 12, 46, CX + 12, 70, 10, step=6)
    gods = p.room("gods", CX - 28, 50, CX - 12, 66, 8, columns="")
    offer = p.room("offering", CX + 12, 50, CX + 28, 66, 8, step=5, columns="ns")
    ante = p.room("ante", CX - 4, 40, CX + 4, 46, 6, columns="")
    king = p.room("king", CX - 11, 14, CX + 11, 40, 13, step=6)
    d_steps = p.door(steps, "n")
    d_gods = p.door(hall, "w")
    d_offer = p.door(hall, "e")
    d_lock1 = p.door(hall, "n", width=3, height=4, kind="plain")
    d_lock2 = p.door(ante, "n", width=3, height=4, kind="plain")
    p.niche(steps, "s", why="sand drift")
    p.niche(gods, "w", why="reward bars", reserve=True)
    p.niche(offer, "e", why="reward bars", reserve=True)
    p.niche(king, "n", width=5, height=6, why="throne")
    p.build()

    def drift(x0, z0, x1, z1, chance=0.08):
        """Sand blown in over the floor, with the odd dead bush."""
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, S, z)) and not d.is_air((x, F, z)) \
                        and "glazed" not in d.get((x, F, z)):
                    d.set((x, F, z), "minecraft:sand")
                    if d.rng.random() < 0.1:
                        d.set((x, S, z), "minecraft:dead_bush")

    def husk(n=1, extra=0, **kw):
        return {"entity": "minecraft:husk", "count": n, "per_extra_player": extra, **kw}

    def obelisk(x, z, fire=True):
        d.set((x, S, z), "minecraft:chiseled_red_sandstone")
        d.set((x, S + 1, z), "minecraft:cut_sandstone")
        d.set((x, S + 2, z), "minecraft:chiseled_sandstone")
        if fire:
            d.set((x, S + 3, z), "minecraft:campfire[facing=south,lit=true,signal_fire=false,waterlogged=false]")

    def urn_row(cells):
        for i, c in enumerate(cells):
            d.set(c, "minecraft:decorated_pot[facing=north]" if i % 2 else "minecraft:flower_pot")

    # ================================================================== Tomb Steps (arrival)
    d.set_entry((CX, S, 76))
    d.lectern((CX - 3, S, 75), "east", "Robber's Diary", [
        "Got in. Statues, fire bowls, and two doors to the north that want keys we haven't got.\n\n"
        "Marek says the keys are in the side rooms. Marek says a lot of things.",
        "Marek stepped on a pretty tile in the west room and the walls coughed up a dead man. "
        "Marek says the priests walked that floor singing.\n\nI said, singing what? He didn't know.",
        "The east room has three stone mourners with their hands out. Marek put a rock in one. "
        "It did not want a rock.",
    ], author="A sandy robber")
    for sx in (-1, 1):
        obelisk(CX + sx * 4, steps.z0 + 2)
        d.set((CX + sx * 5, S, steps.z1 - 1), "minecraft:barrel[facing=up]")
        d.set((CX + sx * 4, S, steps.z1 - 1), "minecraft:sandstone_slab[type=bottom,waterlogged=false]")
    d.open_area((CX - 2, S, steps.z0 + 1), (CX + 2, S, steps.z1 - 2), "the arrival walk")
    lootkit.lanterns(d, steps, chain=2, step=6, pad=4)
    # The robbers' tunnel (a secret): their sand drift in the south niche covers the hole they dug.
    drift_cells = [(x, y, steps.z1) for x in range(CX - 1, CX + 2) for y in (S, S + 1)]
    for c in drift_cells:
        d.set(c, "minecraft:sand")
    for x in range(CX - 1, CX + 2):
        d.set((x, F, steps.z1), "minecraft:sandstone")
        d.set((x, S + 2, steps.z1), "minecraft:smooth_sandstone")
    d.breakable("robbers_tunnel", drift_cells, hits=3)
    for x in range(CX - 1, CX + 2):         # sand spilled out across the floor in front of it
        d.set((x, F, steps.z1 - 1), "minecraft:sand")
        if x != CX:
            d.set((x, F, steps.z1 - 2), "minecraft:sand")
    d.set((CX - 2, S, steps.z1 - 1), "minecraft:sand")
    d.set((CX + 2, S, steps.z1 - 1), "minecraft:dead_bush")
    d.set((CX + 2, F, steps.z1 - 1), "minecraft:sand")
    d.room((CX - 2, F, steps.z1), (CX + 2, F + 4, steps.z1 + 7), WALL, floor="minecraft:sandstone", ceiling="minecraft:sandstone")
    for c in drift_cells:
        d.set(c, "minecraft:sand")
    d.set((CX - 1, S, steps.z1 + 5), "minecraft:chain[axis=y]")
    d.chest((CX, S, steps.z1 + 6), "north", loot_table="incursions:chests/loot/sandswept_tomb")
    d.set((CX + 1, S, steps.z1 + 6), "minecraft:lantern[hanging=false]")
    d.set((CX - 1, S, steps.z1 + 6), "minecraft:skeleton_skull[rotation=8]")
    d.secret("robbers_tunnel", (CX - 1, S, steps.z1 + 2), (CX + 1, S + 1, steps.z1 + 6),
             message="The robbers' tunnel: Marek's way in, and his share.")

    # ================================================================== Hall of Kings (fight)
    x0, z0, x1, z1 = hall.inside()
    for sx in (-1, 1):
        for z in (hall.cz - 8, hall.cz + 8):
            obelisk(CX + sx * 7, z)
        for z in (hall.cz - 9, hall.cz - 4, hall.cz + 4, hall.cz + 9):
            # Canopic shelves along the side walls.
            x = CX + sx * 10
            d.set((x, S, z), "minecraft:smooth_sandstone")
            d.set((x, S + 1, z), "minecraft:decorated_pot[facing=north]" if z % 2 else "minecraft:smooth_sandstone_slab[type=bottom,waterlogged=false]")
        for z in (hall.cz - 6, hall.cz + 6):
            urn_row([(CX + sx * 4, S, z)])
        for zc in (hall.cz - 5, hall.cz + 5):
            # A sarcophagus between the obelisks, its lid carved with a face.
            for dz in (-1, 0, 1):
                d.set((CX + sx * 7, S, zc + dz), "minecraft:smooth_sandstone")
            d.set((CX + sx * 7, S + 1, zc - 1), "minecraft:chiseled_sandstone" if zc < hall.cz else "minecraft:smooth_sandstone_slab[type=bottom,waterlogged=false]")
            d.set((CX + sx * 7, S + 1, zc + 1), "minecraft:smooth_sandstone_slab[type=bottom,waterlogged=false]" if zc < hall.cz else "minecraft:chiseled_sandstone")
    for z in range(z0 + 1, z1):
        d.set((CX, F, z), "minecraft:cut_red_sandstone")
    # The embalmers' chest: what the dead are sent off with.
    d.chest((CX - 10, S, hall.cz - 6), "east", items=[{"slot": 11, "id": "minecraft:wheat", "count": 2},
                                                       {"slot": 15, "id": "minecraft:bone", "count": 2}])
    d.chest((CX + 10, S, hall.cz - 6), "west", loot_table="incursions:chests/loot/sandswept_tomb")
    d.open_area((CX - 2, S, z0), (CX + 2, S, z1), "the processional way")
    d.open_area((x0, S, hall.cz - 2), (x1, S, hall.cz + 2), "the cross aisle to the side rooms")
    lootkit.lanterns(d, hall, chain=3, step=8, pad=4)
    lootkit.mirror_pots(d, hall, "n")
    drift(x0 + 1, z0 + 1, x1 - 1, z1 - 1, 0.05)
    seal = p.open_cells(d_steps) + p.open_cells(d_gods) + p.open_cells(d_offer)
    d.encounter("hall", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 5, S, hall.cz - 4), husk()), ((CX + 5, S, hall.cz - 4), husk(1, 1)), ((CX, S, z0 + 2), husk())],
        [((CX - 8, S, z0 + 2), husk(1, 1)), ((CX + 8, S, z0 + 2), {"entity": "minecraft:skeleton", "count": 1})],
    ], seal=seal, title="The wrapped dead wake", cleared_message="Sand settles over the hall.")

    # ================================================================== the Gods' Floor (west)
    gx0, gz0, gx1, gz1 = gods.inside()      # x 7..21, z 51..65; you come in from the east (x 22)
    GODS = ["yellow", "cyan", "red", "lime", "magenta", "orange", "light_blue"]
    ORDER = ["yellow", "cyan", "red", "lime", "magenta"]          # the procession, first to last
    ROWS = [(17, 18), (15, 16), (13, 14), (11, 12), (9, 10)]      # x of each row, nearest the door first
    COLS = [(51, 53), (54, 56), (57, 59), (60, 62), (63, 65)]     # z of each column (south... north)
    rng = d.rng
    safe_boxes, wrong_boxes = [], []
    for i, (xa, xb) in enumerate(ROWS):
        others = [g for g in GODS if g != ORDER[i]]
        rng.shuffle(others)
        row = others[:4]
        row.insert(rng.randrange(5), ORDER[i])
        for (za, zb), god in zip(COLS, row):
            for x in (xa, xb):
                for z in range(za, zb + 1):
                    d.set((x, F, z), f"minecraft:{god}_glazed_terracotta[facing={'north' if (x + z) % 2 else 'east'}]")
            box = d.in_box((xa, S, za), (xb, S + 1, zb), players=True)
            (safe_boxes if god == ORDER[i] else wrong_boxes).append(box)
    # The landing at the door and the far landing before the bars.
    d.open_area((19, S, gz0), (gx1, S, gz1), "the landing inside the door")
    d.open_area((9, S, gz0), (18, S, gz1), "the Gods' Floor itself")
    d.open_area((gx0, S, gods.cz - 2), (8, S, gods.cz + 2), "the far landing before the bars")
    for sz in (-1, 1):
        obelisk(gx1 - 1, gods.cz + sz * 5)
        obelisk(gx0, gods.cz + sz * 5, fire=False)
        d.set((gx0 + 1, S, gods.cz + sz * 6), "minecraft:decorated_pot[facing=east]")
    d.lectern((gx1 - 1, S, gods.cz + 3), "west", "Hymn of the Floor", [
        "The faithful walk behind their gods, each in their turn, first to last, as the wall remembers them.\n\n"
        "Who stumbles, who turns back, begins again.",
    ], author="The tomb priests")
    d.hanging_lantern(gods.cx, gods.top, gods.cz - 4, chain=2)
    d.hanging_lantern(gods.cx, gods.top, gods.cz + 4, chain=2)
    box, wall_cells = lootkit.side_room(d, st, "w", gods, 3, 5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "z"))
    d.chest((box[0] + 2, S, gods.cz), "east", items=[{"slot": 12, "id": "incursions:rift_key"},
                                                     {"slot": 14, "id": "minecraft:gold_ingot"}])
    d.set((box[0] + 2, S, gods.cz - 1), "minecraft:gold_block")
    d.set((box[0] + 2, S, gods.cz + 1), "minecraft:gold_block")
    d.hanging_lantern(box[0] + 2, F + 5, gods.cz, chain=1)
    # The mural over the bars: the gods in procession, left to right as you face it (south to north).
    for x in range(gods.x0, gods.x0 + 1):
        for z in range(gods.cz - 3, gods.cz + 4):
            for y in range(S + 3, S + 6):
                d.set((x, y, z), "minecraft:smooth_sandstone")
    for k, god in enumerate(ORDER):
        d.set((gods.x0, S + 4, gods.cz + 2 - k), f"minecraft:{god}_glazed_terracotta[facing=east]")
    for z in (gods.cz - 3, gods.cz + 3):
        d.set((gods.x0, S + 4, z), "minecraft:chiseled_sandstone")
    floor_done = d.when(flags=["gods_floor"])
    d.sequence("gods_floor", [d.when(entities=[b]) for b in safe_boxes],
               fail=[d.act_message("The floor clicks.")])
    d.trigger("gods_floor_wrong", d.when(any=[d.when(entities=[b]) for b in wrong_boxes], not_=floor_done),
              [d.act_reset_sequence("gods_floor"),
               d.act_sound("minecraft:block.stone_button.click_on", (14, S, gods.cz), 1.0, 0.5),
               d.act_spawn([((gx1 - 1, S, gz0 + 1), husk())])],
              cooldown_ticks=60, message="The floor clicks. Something stirs in the walls.")
    d.gate("gods_bars", [(c, "minecraft:air") for c in wall_cells], floor_done,
           message="The last god is honoured. The bars in the west wall slide away.")

    # ================================================================== the Offering Room (east)
    ox0, oz0, ox1, oz1 = offer.inside()
    GIFTS = [(offer.cz - 5, "minecraft:hay_block[axis=y]", "minecraft:wheat"),
             (offer.cz, "minecraft:gold_block", "minecraft:gold_ingot"),
             (offer.cz + 5, "minecraft:bone_block[axis=y]", "minecraft:bone")]
    offered = []
    mx = ox1 - 4                            # the mourners stand in a row facing the door (west)
    for z, symbol, item in GIFTS:
        # A mourner: robed body, a head, and the gift held out before it.
        d.set((mx + 1, S, z), "minecraft:smooth_sandstone")
        d.set((mx + 1, S + 1, z), "minecraft:cut_sandstone")
        d.set((mx + 1, S + 2, z), "minecraft:chiseled_sandstone")
        d.set((mx, S + 1, z), symbol)
        d.set((mx, S, z), "minecraft:smooth_sandstone")
        # The altar before it: a low slab where the offering goes.
        altar = (mx - 2, S, z)
        d.set(altar, "minecraft:smooth_sandstone_slab[type=bottom,waterlogged=false]")
        d.set((mx - 2, S, z - 1), "minecraft:candle[candles=1,lit=false]")
        d.set((mx - 2, S, z + 1), "minecraft:candle[candles=1,lit=false]")
        flag = f"offered_{item.split(':')[1]}"
        offered.append(flag)
        given = d.when(any=[d.when(entities=[d.in_box((mx - 3, S, z - 1), (mx - 1, S + 1, z + 1), item=item)]),
                            d.when(entities=[d.in_box((mx - 3, S, z - 1), (mx - 1, S + 1, z + 1), players=True, item=item)])],
                       not_=d.when(flags=[flag]))
        d.trigger(f"offer_{item.split(':')[1]}", given, [
            d.act_take(item, (mx - 3, S, z - 1), (mx - 1, S + 1, z + 1)), d.act_flag(flag),
            d.act_place([((mx - 2, S, z - 1), "minecraft:candle[candles=1,lit=true]"),
                         ((mx - 2, S, z + 1), "minecraft:candle[candles=1,lit=true]")]),
            d.act_sound("minecraft:block.amethyst_block.chime", (mx - 2, S, z), 1.0, 0.8),
        ], repeat=False, message="The mourner's candles light.")
    for z in range(oz0, oz1 + 1):
        if d.is_air((ox1, S, z)) and z not in (offer.cz - 1, offer.cz, offer.cz + 1):
            d.set((ox1, S, z), "minecraft:smooth_sandstone_slab[type=bottom,waterlogged=false]")
    d.set((ox0 + 1, S, oz0 + 1), "minecraft:barrel[facing=up]")
    d.set((ox0 + 1, S, oz1 - 1), "minecraft:barrel[facing=up]")
    urn_row([(ox0 + 4, S, oz0), (ox0 + 5, S, oz0), (ox0 + 4, S, oz1), (ox0 + 5, S, oz1)])
    d.lectern((ox0 + 2, S, offer.cz + 2), "east", "On the Road", [
        "Nobody walks into the next life empty-handed.\n\n"
        "The mourners keep the gifts carved in stone, so that the king knows what he is owed.",
    ], author="The tomb priests")
    d.open_area((ox0, S, offer.cz - 2), (mx - 1, S, offer.cz + 2), "the walk to the mourners")
    d.open_area((mx - 3, S, oz0), (mx - 1, S, oz1), "the floor before the altars")
    d.hanging_lantern(offer.cx, offer.top, offer.cz - 3, chain=2)
    d.hanging_lantern(offer.cx, offer.top, offer.cz + 3, chain=2)
    drift(ox0, oz0, ox1, oz1, 0.04)
    box, wall_cells = lootkit.side_room(d, st, "e", offer, 3, 5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "z"))
    d.chest((box[2] - 2, S, offer.cz), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((box[2] - 2, S, offer.cz - 1), "west", loot_table="incursions:chests/loot/sandswept_tomb")
    d.hanging_lantern(box[2] - 2, F + 5, offer.cz, chain=1)
    d.gate("offer_bars", [(c, "minecraft:air") for c in wall_cells], d.when(flags=offered),
           message="The king is owed nothing more. The bars behind the mourners slide away.")
    d.encounter("offering", (ox0, S, oz0), (ox1 - 6, offer.top - 1, oz1), [
        [((offer.cx - 3, S, oz0 + 1), husk()), ((offer.cx - 3, S, oz1 - 1), husk(1, 1)),
         ((offer.cx + 1, S, offer.cz + 3), {"entity": "minecraft:skeleton", "count": 1})],
    ], seal=p.open_cells(d_offer), title="The mourners' guard wakes")

    # ================================================================== Antechamber and the two locks
    p.lock(d_lock1, "minecraft:chiseled_red_sandstone", "minecraft:gold_block")
    p.lock(d_lock2, "minecraft:chiseled_red_sandstone", "minecraft:gold_block")
    for sx in (-1, 1):
        d.set((CX + sx * 3, S, ante.cz), "minecraft:decorated_pot[facing=north]")
    d.open_area((ante.x0 + 1, S, ante.z0 + 1), (ante.x1 - 1, S, ante.z1 - 1), "the antechamber")

    # ================================================================== the King's Chamber (boss)
    kx0, kz0, kx1, kz1 = king.inside()
    for step in range(3):
        for x in range(CX - 3 - step, CX + 4 + step):
            for y in range(S, S + 3 - step):
                d.set((x, y, king.z0 + 1 + step), "minecraft:smooth_sandstone" if step else "minecraft:cut_red_sandstone")
            d.set((x, S + 2 - step, king.z0 + 2 + step), bs("minecraft:smooth_sandstone_stairs", facing="north"))
    for x in range(CX - 3, CX + 4):
        d.set((x, S + 2, king.z0 + 1), "minecraft:cut_red_sandstone")
    d.set_heart((CX, S + 3, king.z0 + 1))
    for x in (CX - 2, CX + 2):
        for y in range(S + 3, S + 6):
            d.set((x, y, king.z0 + 1), "minecraft:gold_block" if y == S + 5 else "minecraft:chiseled_red_sandstone")
    for x in range(CX - 1, CX + 2):
        d.set((x, S + 5, king.z0 + 1), "minecraft:gold_block")
    # The burial niche (a secret): a dark gap in the wall behind the throne, off the dais top.
    nx = CX - 1
    d.room((nx - 3, S + 2, king.z0 - 5), (nx + 1, S + 6, king.z0), WALL, floor="minecraft:smooth_sandstone",
           ceiling="minecraft:cut_sandstone")
    d.set((nx, S + 3, king.z0), "minecraft:air")
    d.set((nx, S + 4, king.z0), "minecraft:air")
    d.reserve((nx, S + 3, king.z0), (nx, S + 4, king.z0), "the gap behind the throne")
    d.chest((nx - 1, S + 3, king.z0 - 3), "south", loot_table="incursions:chests/loot/sandswept_tomb_reliquary")
    d.set((nx - 2, S + 3, king.z0 - 3), "minecraft:gold_block")
    d.set((nx, S + 3, king.z0 - 3), "minecraft:skeleton_skull[rotation=0]")
    d.secret("burial_niche", (nx - 2, S + 3, king.z0 - 4), (nx, S + 4, king.z0 - 1),
             message="The true burial niche: the king's own grave goods.")
    d.chest((CX - 7, S, king.z0 + 2), "south", loot_table="incursions:chests/loot/sandswept_tomb_reliquary")
    d.chest((CX + 7, S, king.z0 + 2), "south", loot_table="incursions:chests/loot/sandswept_tomb")
    for x in (CX - 7, CX + 7):
        d.set((x, S + 3, king.z0 + 1), "minecraft:orange_wall_banner[facing=south]")
    # The sun shaft: an oculus over the middle of the chamber, light pouring onto a gold-ringed floor.
    SZ = king.cz + 2
    for x in range(CX - 2, CX + 3):
        for z in range(SZ - 2, SZ + 3):
            ring = abs(x - CX) == 2 or abs(z - SZ) == 2
            d.set((x, F, z), "minecraft:gold_block" if ring and (x + z) % 2 == 0 else
                  "minecraft:smooth_sandstone" if ring else "minecraft:yellow_glazed_terracotta[facing=north]")
            d.set((x, king.top, z), "minecraft:glass" if not ring else "minecraft:chiseled_sandstone")
            d.set((x, king.top + 1, z), "minecraft:shroomlight" if not ring else "minecraft:sandstone")
    d.set((CX, king.top - 1, SZ), "minecraft:end_rod[facing=down]")
    beam = d.in_box((CX - 2, S, SZ - 2), (CX + 2, S + 3, SZ + 2), boss="king")
    # The sun mirrors: polished gold discs on pedestals by the side walls, under their own braziers.
    mirrors = [(kx0 + 1, S + 1, SZ), (kx1 - 1, S + 1, SZ)]
    for (x, y, z) in mirrors:
        d.set((x, S, z), "minecraft:chiseled_sandstone")
        d.set((x, y, z), "minecraft:raw_gold_block")
        d.set((x, S + 2, z), "minecraft:smooth_sandstone_slab[type=bottom,waterlogged=false]")
        for dz in (-2, 2):
            obelisk(x, z + dz)
    struck = d.when(any=[d.when(touched=[(m, 10)]) for m in mirrors])
    for sx in (-1, 1):
        for z in (kz0 + 7, kz1 - 3):
            obelisk(CX + sx * 6, z)
    lootkit.lanterns(d, king, chain=4, step=8, pad=4)
    lootkit.mirror_pots(d, king, "s")
    drift(kx0, kz0 + 4, kx1, kz1, 0.04)
    d.open_area((kx0, S, kz0 + 4), (kx1, S, kz1), "the King's chamber: room to fight in")
    king_mob = {"entity": "cataclysm:wadjet", "fallback": "minecraft:husk", "count": 1, "name": "The Sand-Wrapped King",
                "boss": True, "equipment": {"head": "minecraft:golden_helmet"}}
    d.encounter("king", (kx0, S, kz0), (kx1, king.top - 1, kz1), [
        [((CX, S, king.cz - 4), king_mob), ((CX - 4, S, king.cz + 6), husk()), ((CX + 4, S, king.cz + 6), husk(1, 1))],
    ], seal=p.cells(d_lock2), required=True, boss=True, boss_bar="The Sand-Wrapped King",
        title="The Sand-Wrapped King", cleared_message="The king crumbles into sand. The heart lies open.",
        boss_script=d.boss_script(
            shield=d.when(all=[struck], entities=[beam]), vulnerable_ticks=160,
            shield_reset=[d.act_message("The light fades from the king's wrappings.")],
            exposed_message="The sun catches the king. Strike now!",
            phases=[(0.5, [d.act_spawn([((CX - 8, S, kz1 - 2), husk()), ((CX + 8, S, kz1 - 2), husk())])],
                     "The king hisses, and the wrapped dead climb out of the sand.")],
            abilities=[d.ability("aggro", every=20),
                       d.ability("blink", every=220, when="shielded",
                                 points=[(CX - 7, S, king.cz - 6), (CX + 7, S, king.cz - 6), (CX - 7, S, kz1 - 4),
                                         (CX + 7, S, kz1 - 4)]),
                       d.ability("summon", every=400, max=2, from_phase=1,
                                 mobs=[((CX - 8, S, kz1 - 3), husk()), ((CX + 8, S, kz1 - 3), husk())])]))

    lootkit.clear_scatter(d)
    d.skin("minecraft:sandstone")
    # Sand on the bottom layer would fall into the void when the tomb is placed: bed it on sandstone.
    for (x, y, z), b in list(d.blocks.items()):
        if b == "minecraft:sand" and d.is_air((x, y - 1, z)):
            d.set((x, y - 1, z), "minecraft:sandstone")

    d.view("overview", (100, 105, 110), (CX, 5, 44), ortho=40, clip_y=F + 6, caption="The whole tomb from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 76), (CX, S + 1, 64), fov=75, caption="Arrival on the Tomb Steps")
    d.view("drift", (CX, S + 1.6, steps.z0 + 3), (CX, S + 0.5, steps.z1), fov=75, caption="The sand drift in the Steps' south niche")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S, hall.z0), fov=80, caption="The Hall of Kings and the two locks to the north")
    d.view("gods", (gx1 - 0.5, S + 2.5, gods.cz), (gods.x0, S + 2, gods.cz), fov=80, caption="The Gods' Floor and the procession mural over the bars")
    d.view("gods_top", (gods.cx, 60, gods.cz + 0.01), (gods.cx, F, gods.cz), ortho=10, clip_y=F + 3, caption="The Gods' Floor from above")
    d.view("offering", (ox0 + 0.5, S + 1.6, offer.cz), (offer.x1, S + 1, offer.cz), fov=80, caption="The Offering Room: three mourners and their altars")
    d.view("king", (CX, S + 3, ante.z0 - 1.5), (CX, S + 2, king.z0), fov=80, caption="The King's Chamber: the sun shaft, the mirrors and the throne")
    return d
