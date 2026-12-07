"""The Gearwright's Hold: the dungeon behind the story rift The Muster Breach (quest chapter 4).

A Maker workshop-fortress, a shard of Vael. Tobin Hale, its gearwright, kept the Hold's seal-core here
and built an automaton, the Iron Warden, to guard it. The Sundered Host has taken the Hold as a muster
hall for its vanguard and twisted the seal-core into a Rift Heart; the Hollow's taint woke the Warden.

Route: Entry Hall -> Muster Hall (fight, locks shut) -> Gear Court (hub) with three wings:
  west  Tobin's Study: lever riddle (clue in the Gear Court) -> bow + arrows
  east  Target Range: shoot three targets to light three bulbs -> bridge -> Rift Key + ambush
  south-east  Dark corridor (spider jump scare) -> Gear Pit parkour -> lever (bridge for everyone) -> Rift Key
  north Warden's Gate (two Rift Locks) -> Engine Hall: the Iron Warden (boss) -> the heart.
"""

F = 10          # floor level of the main storey (blocks at y=F, players stand at y=F+1)
S = F + 1       # standing height

# ----------------------------------------------------------------------------- materials
TUFF_WALL = None  # set in build() once the kit is known


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Gearwright's Hold", seed=1207)
    d.spec.update({
        "intro_title": "The Gearwright's Hold",
        "intro_subtitle": "A Maker's workshop. The Host has moved in.",
        "completion_title": "The Hold's engine stills",
        "rewards": ["incursions:dungeon/gearwrights_hold", "incursions:dungeon/gearwrights_hold_create"],
    })

    WALL = Mix(("minecraft:tuff_bricks", 12), ("minecraft:polished_tuff", 2), ("minecraft:tuff", 1.5),
               ("minecraft:chiseled_tuff_bricks", 0.5))
    BASE = Mix(("minecraft:polished_deepslate", 6), ("minecraft:deepslate_tiles", 3), ("minecraft:cracked_deepslate_tiles", 1))
    FLOOR = Mix(("minecraft:polished_deepslate", 6), ("minecraft:deepslate_tiles", 2), ("minecraft:cracked_deepslate_tiles", 0.6))
    BORDER = Mix(("minecraft:deepslate_tiles", 5), ("minecraft:cracked_deepslate_tiles", 1))
    CEIL = Mix(("minecraft:tuff_bricks", 6), ("minecraft:polished_tuff", 2))
    TRIM = "minecraft:polished_tuff"
    COPPER = "minecraft:waxed_cut_copper"
    COPPER_OLD = Mix(("minecraft:waxed_exposed_cut_copper", 3), ("minecraft:waxed_weathered_cut_copper", 2), ("minecraft:waxed_cut_copper", 1))
    GRATE = Mix(("minecraft:waxed_copper_grate", 3), ("minecraft:waxed_exposed_copper_grate", 2), ("minecraft:waxed_weathered_copper_grate", 1))
    BEAM = "minecraft:stripped_dark_oak_log"
    STAIR = "minecraft:tuff_brick_stairs"
    TAINT = Mix(("incursions:rift_stone", 3), ("minecraft:crying_obsidian", 1))

    def husk(n=1, extra=0, **kw):
        return {"entity": "minecraft:husk", "count": n, "per_extra_player": extra, **kw}

    def sword_husk(n=1, extra=0):
        return husk(n, extra, equipment={"mainhand": "minecraft:stone_sword"})

    # ------------------------------------------------------------------ shared brushes
    def floor_pattern(x0, z0, x1, z1, y=F, inlay=True):
        """Tile border ring, polished centre, copper grate inlay grid."""
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                edge = x in (x0, x1) or z in (z0, z1)
                if edge:
                    d.set((x, y, z), BORDER)
                elif inlay and (x - x0) % 6 == 3 and (z - z0) % 6 == 3:
                    d.set((x, y, z), GRATE)
                else:
                    d.set((x, y, z), FLOOR)

    def wall_pillar(x, z, y0, y1):
        for y in range(y0, y1):
            d.set((x, y, z), "minecraft:polished_tuff" if (y - y0) % 4 else "minecraft:chiseled_tuff")
        d.set((x, y0, z), "minecraft:polished_deepslate")
        d.set((x, y1 - 1, z), "minecraft:chiseled_tuff_bricks")

    def wall_pillars(x0, z0, x1, z1, y0, y1, step=6, beams=True, lanterns=True, soul=False, skip_east=False):
        """Pillars stuck to the inside of the walls, joined by ceiling beams; lanterns between."""
        def pillar(x, z, beam_dir):
            if skip_east and x == x1 - 1:
                return
            wall_pillar(x, z, y0, y1)
        xs = list(range(x0 + 2, x1 - 1, step))
        zs = list(range(z0 + 2, z1 - 1, step))
        for x in xs:
            pillar(x, z0 + 1, "z")
            pillar(x, z1 - 1, "z")
            # capitals: upside-down stairs either side
            for zz, face in ((z0 + 1, "north"), (z1 - 1, "south")):
                pass
            if beams:
                for z in range(z0 + 1, z1):
                    d.set((x, y1, z), bs(BEAM, axis="z"))
        for z in zs:
            pillar(x0 + 1, z, "x")
            pillar(x1 - 1, z, "x")
        if lanterns:
            for i in range(len(xs) - 1):
                lx = (xs[i] + xs[i + 1]) // 2
                for lz in range(z0 + 4, z1 - 3, 6):
                    d.hanging_lantern(lx, y1, lz, chain=max(1, (y1 - y0) - 5), soul=soul)

    def cobweb_corners(x0, z0, x1, z1, y_top, chance=0.5):
        for (x, z) in ((x0 + 1, z0 + 1), (x1 - 1, z0 + 1), (x0 + 1, z1 - 1), (x1 - 1, z1 - 1)):
            for dy in range(0, 2):
                if d.rng.random() < chance and d.is_air((x, y_top - dy, z)):
                    d.set((x, y_top - dy, z), "minecraft:cobweb")

    def banner_wall(x, y, z, facing, color="black"):
        d.set((x, y, z), f"minecraft:{color}_wall_banner[facing={facing}]")

    def doorway_cells(x0, y0, z0, x1, y1, z1):
        return [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)
                if d.is_air((x, y, z))]

    # ================================================================== 1. Entry Hall
    ex0, ez0, ex1, ez1, ey1 = 36, 86, 50, 98, F + 7
    d.room((ex0, F, ez0), (ex1, ey1, ez1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(ex0 + 1, ez0 + 1, ex1 - 1, ez1 - 1)
    # A copper runner leading to the door.
    for z in range(ez0 + 1, ez1):
        d.set((43, F, z), COPPER_OLD)
    wall_pillars(ex0, ez0, ex1, ez1, S, ey1, step=6, lanterns=False)
    d.hanging_lantern(43, ey1, 92, chain=2)
    d.hanging_lantern(40, ey1, 89, chain=3)
    d.hanging_lantern(46, ey1, 89, chain=3)
    d.set_entry((43, S, 95))
    # Brass-and-cog shrine on the back wall behind the entry.
    for x in range(41, 46):
        for y in range(S, S + 4):
            d.set((x, y, ez1 - 1), "create:brass_casing" if x in (41, 45) or y == S + 3 else "create:andesite_casing")
    d.set((43, S + 1, ez1 - 2), "create:large_cogwheel[axis=z]")
    d.set((43, S + 4, ez1 - 1), "create:brass_casing")
    # Benches and crates.
    for z in (90, 91, 92):
        d.set((ex0 + 2, S, z), bs("minecraft:spruce_stairs", facing="west"))
        d.set((ex1 - 2, S, z), bs("minecraft:spruce_stairs", facing="east"))
    d.set((ex0 + 1, S, 96), "minecraft:barrel[facing=up]")
    d.set((ex0 + 1, S + 1, 96), "minecraft:barrel[facing=up]")
    d.set((ex0 + 2, S, 96), "minecraft:barrel[facing=up]")
    d.pots([(ex1 - 1, S, 96), (ex1 - 1, S, 95), (ex1 - 2, S, 96)])
    # Name plate hanging over the shrine, and Tobin's journal by the arrival point.
    d.hanging_sign((43, ey1 - 1, ez1 - 2), ["GEARWRIGHT'S", "HOLD", "T. Hale, Maker", "Wipe your boots"], rotation=8)
    d.lectern((41, S, 93), "east", "Tobin's Journal", [
        "Day 412.\n\nThe Hollow took the east wing last night. I sealed the doors behind me.\n\n"
        "The seal-core still holds. While it holds, the Hold stands.",
        "If you are reading this, I am gone, and you came in through a rift.\n\n"
        "The Warden will not know you. Bring a bow. Bring friends.\n\n- T. Hale, Maker",
    ])
    # Host occupation: torn black banners either side of the door.
    banner_wall(41, S + 3, ez0 + 1, "south")
    banner_wall(45, S + 3, ez0 + 1, "south")
    d.arch(42, S, ez0, 3, 4, "x", STAIR)
    cobweb_corners(ex0, ez0, ex1, ez1, ey1 - 1, 0.6)

    # ================================================================== 2. Muster Hall
    mx0, mz0, mx1, mz1, my1 = 30, 62, 56, 86, F + 9
    d.room((mx0, F, mz0), (mx1, my1, mz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(mx0 + 1, mz0 + 1, mx1 - 1, mz1 - 1)
    d.arch(42, S, ez0, 3, 4, "x", STAIR)       # re-cut the shared doorway
    wall_pillars(mx0, mz0, mx1, mz1, S, my1, step=6, soul=True)
    # Spawn alcoves in the side walls (3 per side).
    alcoves = []
    for z in (68, 74, 80):
        for x, face, inner in ((mx0, "east", mx0 + 1), (mx1, "west", mx1 - 1)):
            dx = -1 if x == mx0 else 1
            for y in range(S - 1, S + 5):
                d.set((x + dx, y, z), "minecraft:polished_deepslate")
            for y in range(S, S + 3):
                d.set((x, y, z), "minecraft:air")
            d.set((x, S - 1, z), "minecraft:polished_deepslate")
            d.set((x, S + 3, z), bs(STAIR, facing="west" if dx < 0 else "east", half="top"))
            alcoves.append((x, S, z))
    # The Host's camp: weapon racks (grindstones), barrels, hay, a soul campfire, war banners.
    for z in range(66, 83, 4):
        d.set((36, S, z), "minecraft:hay_block")
        d.set((50, S, z), "minecraft:barrel[facing=up]")
    d.set((43, S, 74), "minecraft:soul_campfire[lit=true,facing=north]")
    for x, z in ((42, 73), (44, 73), (42, 75), (44, 75)):
        d.set((x, S, z), bs("minecraft:spruce_slab", type="bottom"))
    d.set((38, S, 70), "minecraft:grindstone[face=floor,facing=north]")
    d.set((48, S, 78), "minecraft:anvil[facing=east]")
    d.set((48, S, 70), "minecraft:smithing_table")
    for x in (34, 38, 48, 52):
        banner_wall(x, S + 5, mz0 + 1, "south", "black")
        banner_wall(x, S + 5, mz1 - 1, "north", "purple")
    # The Host's posted orders: real signage, on brackets either side of the way in.
    d.hanging_sign((mx0 + 1, S + 2, 84), ["VANGUARD", "MUSTER HERE", "BY ORDER OF", "THE CROWN"], wood="crimson", facing="south")
    d.hanging_sign((mx1 - 1, S + 2, 84), ["STANDING ORDERS", "1. No shears.", "2. No wool. EVER.", "3. Grass: 2/day."], wood="crimson", facing="south")
    d.pots([(mx0 + 1, S, 63), (mx0 + 2, S, 63), (mx0 + 1, S, 64), (mx1 - 1, S, 63), (mx1 - 1, S, 64), (mx1 - 2, S, 63)])
    d.pots([(37, S, 66), (37, S, 78), (49, S, 74)])
    d.scatter((mx0 + 1, S, mz0 + 1), (mx1 - 1, S, mz1 - 1), "minecraft:cobweb", 0.01)
    cobweb_corners(mx0, mz0, mx1, mz1, my1 - 1, 0.7)
    d.arch(41, S, mz0, 5, 5, "x", STAIR)
    seal = doorway_cells(42, S, ez0, 44, S + 3, ez0) + doorway_cells(41, S, mz0, 45, S + 4, mz0)
    sp = alcoves
    d.encounter("muster", (mx0 + 1, S, mz0 + 1), (mx1 - 1, my1 - 1, 80), [
        [(sp[0], sword_husk()), (sp[1], husk()), (sp[2], husk(1, 1)), (sp[3], husk())],
        [(sp[4], sword_husk(1, 1)), (sp[5], {"entity": "minecraft:pillager", "count": 1}),
         ((43, S, 66), {"entity": "minecraft:husk", "count": 1, "name": "Host Drillmaster", "health_multiplier": 2.0,
                         "equipment": {"mainhand": "minecraft:stone_axe"}})],
    ], seal=seal, title="The vanguard's barracks!", cleared_message="The barracks fall quiet. The way north opens.")

    # ================================================================== 3. Gear Court (hub)
    hx0, hz0, hx1, hz1, hy1 = 28, 30, 60, 62, F + 14
    d.room((hx0, F, hz0), (hx1, hy1, hz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(hx0 + 1, hz0 + 1, hx1 - 1, hz1 - 1, inlay=False)
    d.arch(41, S, mz0, 5, 5, "x", STAIR)
    cx, cz = 44, 46
    # The great gear inlaid in the floor: copper ring with teeth, brass hub.
    import math
    for x in range(cx - 10, cx + 11):
        for z in range(cz - 10, cz + 11):
            r = math.hypot(x - cx, z - cz)
            ang = math.atan2(z - cz, x - cx)
            tooth = (math.cos(ang * 12) > 0.3)
            if 6.5 <= r <= 8.2 or (8.2 < r <= 9.4 and tooth):
                d.set((x, F, z), "minecraft:waxed_cut_copper" if r <= 8.2 else "minecraft:waxed_exposed_cut_copper")
            elif 5.5 <= r < 6.5:
                d.set((x, F, z), "minecraft:waxed_copper_grate")
            elif r < 2.6:
                d.set((x, F, z), "create:brass_block")
            elif r < 5.5 and abs(math.sin(ang * 3)) < 0.18:
                d.set((x, F, z), "minecraft:waxed_exposed_cut_copper")   # spokes
    # Centre plinth with a standing gear.
    for x in range(cx - 1, cx + 2):
        for z in range(cz - 1, cz + 2):
            d.set((x, S, z), "create:brass_casing")
    d.set((cx, S + 1, cz), "create:andesite_casing")
    d.set((cx, S + 2, cz), "create:large_cogwheel[axis=y]")
    for y in range(S + 3, hy1):
        d.set((cx, y, cz), "create:shaft[axis=y]")
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        d.set((cx + dx, S + 1, cz + dz), bs("minecraft:lantern", hanging="false"))
    # Four great pillars around the gear, linked by beams; lanterns hang from the beams.
    for px, pz in ((cx - 9, cz - 9), (cx + 9, cz - 9), (cx - 9, cz + 9), (cx + 9, cz + 9)):
        for y in range(S, hy1):
            for ox in (0, 1):
                for oz in (0, 1):
                    blk = "create:andesite_casing" if y in (S, hy1 - 1) else ("minecraft:chiseled_tuff" if (y - S) % 5 == 0 else "minecraft:polished_tuff")
                    d.set((px + ox - (1 if px < cx else 0), y, pz + oz - (1 if pz < cz else 0)), blk)
    for x in range(cx - 9, cx + 10):
        d.set((x, hy1 - 1, cz - 9), bs(BEAM, axis="x"))
        d.set((x, hy1 - 1, cz + 9), bs(BEAM, axis="x"))
    for z in range(cz - 9, cz + 10):
        d.set((cx - 9, hy1 - 1, z), bs(BEAM, axis="z"))
        d.set((cx + 9, hy1 - 1, z), bs(BEAM, axis="z"))
    for x, z in ((cx - 4, cz - 9), (cx + 4, cz - 9), (cx - 4, cz + 9), (cx + 4, cz + 9), (cx - 9, cz), (cx + 9, cz)):
        d.hanging_lantern(x, hy1 - 1, z, chain=4)
    wall_pillars(hx0, hz0, hx1, hz1, S, hy1, step=8, beams=False, lanterns=False)
    # Upper gallery ledge (decorative) with copper railing.
    for x in range(hx0 + 1, hx1):
        for z in range(hz0 + 1, hz1):
            if x in (hx0 + 1, hx1 - 1) or z in (hz0 + 1, hz1 - 1):
                d.set((x, S + 6, z), bs("minecraft:polished_tuff_slab", type="top"))
    # Doorways: west (study), east (range), north (warden's gate), south-east (dark corridor).
    d.arch(hx0, S, 44, 3, 4, "z", STAIR)
    d.arch(hx1, S, 44, 3, 4, "z", STAIR)
    d.door((hx1, S, 57), (hx1, S + 2, 58))
    # Tobin's journal by the west door: the clue for the study's lever lock.
    d.lectern((hx0 + 2, S, 41), "east", "Tobin's Journal", [
        "I keyed the study lock to the morning.\n\nSun and sea wake first.\n\nForest and night sleep on.",
        "The Gear Pit lamps are out, and something skitters down there.\n\nThe spare key can stay where it is.\n\n- T.H.",
    ])
    # Benches, pots, a dead Host camp in one corner.
    for x in (33, 34, 35, 53, 54, 55):
        d.set((x, S, hz1 - 2), bs("minecraft:spruce_stairs", facing="south"))
    d.pots([(hx0 + 2, S, hz0 + 2), (hx0 + 2, S, hz0 + 3), (hx0 + 3, S, hz0 + 3), (hx1 - 2, S, hz0 + 2), (hx1 - 2, S, hz0 + 3),
            (hx1 - 3, S, hz0 + 3), (hx0 + 2, S, hz1 - 2), (hx1 - 2, S, hz1 - 2), (hx1 - 2, S, hz1 - 3)])
    d.set((hx0 + 3, S, hz0 + 2), "minecraft:barrel[facing=up]")
    d.set((hx1 - 3, S, hz0 + 2), "minecraft:barrel[facing=up]")
    for x in (36, 52):
        banner_wall(x, S + 4, hz0 + 1, "south", "black")
    cobweb_corners(hx0, hz0, hx1, hz1, hy1 - 1, 0.8)

    # ================================================================== 4. Tobin's Study (west, lever riddle)
    wx0, wz0, wx1, wz1, wy1 = 8, 36, 28, 54, F + 7
    d.room((wx0, F, wz0), (wx1, wy1, wz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    for x in range(wx0 + 1, wx1):
        for z in range(wz0 + 1, wz1):
            d.set((x, F, z), "minecraft:spruce_planks" if (x + z) % 7 else "minecraft:stripped_spruce_log[axis=x]")
    d.arch(hx0, S, 44, 3, 4, "z", STAIR)
    wall_pillars(wx0, wz0, wx1, wz1, S, wy1, step=5, lanterns=False)
    # Bookshelves along north and south walls.
    for x in range(wx0 + 2, wx1 - 1):
        if (x - wx0) % 5 == 2:
            continue
        for y in range(S, S + 3):
            d.set((x, y, wz0 + 1), "minecraft:bookshelf" if (x + y) % 4 else "minecraft:chiseled_bookshelf[facing=south]")
            d.set((x, y, wz1 - 1), "minecraft:bookshelf" if (x + y) % 5 else "minecraft:chiseled_bookshelf[facing=north]")
    # Desk with candles and a lectern.
    for x in range(17, 21):
        d.set((x, S, 41), bs("minecraft:dark_oak_slab", type="top"))
    d.set((17, S + 1, 41), "minecraft:candle[candles=3,lit=true]")
    d.set((20, S + 1, 41), "minecraft:candle[candles=2,lit=true]")
    d.set((19, S, 42), bs("minecraft:spruce_stairs", facing="south"))
    d.lectern((14, S, 49), "east", "Workshop Notes", [
        "For the range: three marks. Light every lamp and the bridge comes out.\n\n"
        "I left a bow behind the bars. I never could aim.\n\n- T.H.",
    ])
    d.set((22, S, 49), "minecraft:cauldron")
    d.set((22, S + 1, 49), "create:fluid_pipe[up=true,down=true,north=false,south=false,east=false,west=false]")
    d.set((22, S + 2, 49), "create:fluid_pipe[up=true,down=true,north=false,south=false,east=false,west=false]")
    d.set((24, S, 40), "minecraft:anvil[facing=north]")
    d.hanging_lantern(14, wy1, 45, chain=2)
    d.hanging_lantern(22, wy1, 45, chain=2)
    d.set((18, S, 45), "minecraft:red_carpet")
    for x in range(16, 21):
        for z in range(44, 48):
            d.set((x, S, z), "minecraft:red_carpet")
    # The lever lock on the west wall: four levers under four colours (sun, sea, forest, night).
    lever_x = wx0 + 1
    colors = [("yellow", 39), ("blue", 41), ("lime", 47), ("black", 49)]
    levers = []
    for color, z in colors:
        d.set((wx0, S + 2, z), f"minecraft:{color}_glazed_terracotta")
        d.set((wx0, S + 3, z), f"minecraft:{color}_wool")
        d.set((lever_x, S + 1, z), "minecraft:lever[face=wall,facing=east,powered=false]")
        levers.append((lever_x, S + 1, z))
    # Behind iron bars in the west wall: the alcove with the bow.
    for z in range(43, 46):
        for y in range(S, S + 3):
            d.set((wx0, y, z), "minecraft:iron_bars")
    d.room((wx0 - 6, F, 41), (wx0, F + 5, 47), WALL, floor=FLOOR, ceiling=CEIL)
    for z in range(43, 46):
        for y in range(S, S + 3):
            d.set((wx0, y, z), "minecraft:iron_bars[east=false,west=false,north=true,south=true]")
    d.chest((wx0 - 4, S, 44), "east", items=[
        {"slot": 11, "id": "minecraft:bow"},
        {"slot": 13, "id": "minecraft:arrow", "count": 32},
        {"slot": 15, "id": "minecraft:bread", "count": 4},
    ])
    d.set((wx0 - 4, S, 43), "minecraft:candle[candles=1,lit=true]")
    d.set((wx0 - 4, S, 45), "minecraft:candle[candles=1,lit=true]")
    d.hanging_lantern(wx0 - 3, F + 5, 44, chain=1)
    d.gate("study_lock", [((wx0, y, z), "minecraft:air") for z in range(43, 46) for y in range(S, S + 3)],
           {"blocks": [(levers[0], "minecraft:lever", {"powered": "true"}),
                       (levers[1], "minecraft:lever", {"powered": "true"}),
                       (levers[2], "minecraft:lever", {"powered": "false"}),
                       (levers[3], "minecraft:lever", {"powered": "false"})]},
           message="Somewhere in the walls, gears turn. The bars slide away.")
    d.pots([(wx1 - 2, S, wz0 + 2), (wx1 - 2, S, wz1 - 2)])
    cobweb_corners(wx0, wz0, wx1, wz1, wy1 - 1, 0.5)

    # ================================================================== 5. Target Range (east)
    rx0, rz0, rx1, rz1, ry1 = 60, 34, 94, 54, F + 12
    d.room((rx0, F, rz0), (rx1, ry1, rz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(rx0 + 1, rz0 + 1, rx1 - 1, rz1 - 1)
    d.arch(hx1, S, 44, 3, 4, "z", STAIR)
    chasm_x0, chasm_x1 = 67, 85
    # The chasm: walls down to water.
    for x in range(chasm_x0, chasm_x1 + 1):
        for z in range(rz0 + 1, rz1):
            for y in range(F - 5, F + 1):
                d.set((x, y, z), "minecraft:air")
            d.set((x, F - 6, z), "minecraft:mud_bricks" if (x + z) % 3 else "minecraft:packed_mud")
            d.set((x, F - 5, z), "minecraft:water")
            d.set((x, F - 4, z), "minecraft:water")
    for x in range(chasm_x0 - 1, chasm_x1 + 2):
        for z in (rz0, rz1):
            for y in range(F - 6, F + 1):
                d.set((x, y, z), WALL)
    for z in range(rz0, rz1 + 1):
        for y in range(F - 6, F + 1):
            d.set((chasm_x0 - 1, y, z), BASE if y < F else BORDER)
            d.set((chasm_x1 + 1, y, z), BASE if y < F else BORDER)
    # Ladder back up on the near side.
    for y in range(F - 3, F + 1):
        d.set((chasm_x0, y, 38), "minecraft:ladder[facing=east]")
    # Balcony railing (copper bars) along the chasm edge, gap in the middle for the bridge.
    for z in range(rz0 + 1, rz1):
        if 43 <= z <= 45 or z == 38:
            continue
        d.set((chasm_x0 - 1, S, z), "create:copper_bars[north=true,south=true,east=false,west=false]")
        d.set((chasm_x1 + 1, S, z), "create:copper_bars[north=true,south=true,east=false,west=false]")
    # Targets with copper bulbs above them, set into the far wall.
    targets = [(rx1, S + 3, 38), (rx1, S + 7, 44), (rx1, S + 2, 50)]
    bulbs = []
    for (x, y, z) in targets:
        d.set((x, y, z), "minecraft:target")
        d.set((x, y + 1, z), "minecraft:waxed_copper_bulb[lit=false,powered=false]")
        d.set((x, y - 1, z), "minecraft:waxed_copper_block")
        bulbs.append((x, y + 1, z))
        for dz in (-1, 1):
            d.set((x, y, z + dz), "minecraft:waxed_cut_copper")
    # Every target must be hittable from the near balcony: three standing spots, all three targets.
    for (x, y, z) in targets:
        for ez in (40.5, 44.5, 48.5):
            d.sightline((chasm_x0 - 1.5, S + 1.62, ez), (x, y, z), f"range target {x},{y},{z} seen from z={ez}")
    d.lectern((rx0 + 2, S, 47), "east", "Range Rules", [
        "1. Three marks.\n2. Light every lamp.\n3. The bridge comes out for those who hit.\n\n"
        "Hit a mark twice and its lamp goes out again. Count your shots.",
    ])
    # The bridge appears across the chasm.
    bridge = []
    for x in range(chasm_x0, chasm_x1 + 1):
        bridge.append(((x, F, 43), bs("minecraft:stripped_dark_oak_log", axis="x")))
        bridge.append(((x, F, 44), "minecraft:spruce_planks"))
        bridge.append(((x, F, 45), bs("minecraft:stripped_dark_oak_log", axis="x")))
    d.gate("range_bridge", bridge, {"blocks": [(b, "minecraft:waxed_copper_bulb", {"lit": "true"}) for b in bulbs]},
           message="Three lights! A bridge rumbles out across the chasm.")
    # Far ledge: key chest and an ambush.
    d.chest((rx1 - 2, S, 44), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((rx1 - 2, S, 40), "west", loot_table="incursions:chests/gearwrights_hold")
    d.set((rx1 - 2, S, 48), "minecraft:barrel[facing=up]")
    d.set((rx1 - 3, S, 48), "minecraft:hay_block")
    d.encounter("range_ambush", (chasm_x1 + 1, S, rz0 + 1), (rx1 - 1, ry1 - 1, rz1 - 1), [
        [((rx1 - 3, S, 37), {"entity": "minecraft:skeleton", "count": 1}),
         ((rx1 - 3, S, 51), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1})],
    ], title="Ambush!")
    wall_pillars(rx0, rz0, rx1, rz1, S, ry1, step=7, beams=True, lanterns=False, skip_east=True)
    for z in (41, 47):   # far wall: pillars between the targets, never in front of them
        wall_pillar(rx1 - 1, z, S, ry1)
    d.pots([(rx1 - 1, S, rz0 + 1), (rx1 - 2, S, rz0 + 1), (rx1 - 1, S, rz1 - 1), (rx1 - 1, S, rz1 - 2)])
    for x in (63, 76, 89):
        for z in (38, 50):
            d.hanging_lantern(x, ry1, z, chain=3)
    d.hanging_lantern(76, ry1, 44, chain=2)
    cobweb_corners(rx0, rz0, rx1, rz1, ry1 - 1, 0.6)

    # ================================================================== 6. Dark corridor and Gear Pit
    # Corridor from the Gear Court's south-east door, east then south into the pit room.
    d.room((60, F, 55), (72, F + 5, 60), WALL, floor=FLOOR, ceiling=CEIL, base=BASE)
    d.room((68, F, 55), (72, F + 5, 64), WALL, floor=FLOOR, ceiling=CEIL, base=BASE)
    d.clear((61, S, 56), (71, S + 3, 59))
    d.clear((69, S, 56), (71, S + 3, 63))
    d.door((hx1, S, 57), (hx1, S + 2, 58))
    for z in (56, 59):
        for x in range(62, 70, 2):
            d.set((x, S + 3, z), "minecraft:cobweb")
    d.scatter((61, S, 56), (71, S, 63), "minecraft:cobweb", 0.08)
    d.set((64, S, 56), "minecraft:skeleton_skull")
    d.set((66, S, 59), "minecraft:bone_block")
    d.encounter("corridor_ambush", (65, S, 56), (71, S + 3, 59), [
        [((70, S + 2, 57), {"entity": "minecraft:spider", "count": 1}),
         ((62, S + 2, 58), {"entity": "minecraft:spider", "count": 1})],
    ])
    # The pit room.
    px0, pz0, px1, pz1, py1 = 60, 64, 96, 96, F + 10
    PIT = 1
    d.room((px0, PIT, pz0), (px1, py1, pz1), WALL, floor="minecraft:mud", ceiling=CEIL, base=BASE)
    d.door((69, S, pz0), (71, S + 3, pz0))
    # Start ledge (north) and end ledge (south) at the main level, solid down to the pit floor.
    def ledge(x0, z0, x1, z1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                for y in range(PIT + 1, F):
                    d.set((x, y, z), BASE if y < F - 1 else "minecraft:polished_deepslate")
                d.set((x, F, z), FLOOR)
    ledge(px0 + 1, pz0 + 1, px1 - 1, pz0 + 4)
    ledge(px0 + 1, pz1 - 4, px1 - 1, pz1 - 1)
    # Ladder from the pit floor to the start ledge.
    for y in range(PIT + 1, F + 1):
        d.set((63, y, pz0 + 5), "minecraft:ladder[facing=south]")
        d.set((63, y, pz0 + 4), "minecraft:polished_deepslate")
    d.set((63, S, pz0 + 4), "minecraft:air")
    d.set((63, S, pz0 + 5), "minecraft:air")
    # Pit floor dressing: hay and webs soften falls, bones and a spider nest.
    d.scatter((px0 + 1, PIT + 1, pz0 + 5), (px1 - 1, PIT + 1, pz1 - 5), "minecraft:cobweb", 0.10)
    d.scatter((px0 + 1, PIT + 1, pz0 + 5), (px1 - 1, PIT + 1, pz1 - 5), "minecraft:hay_block", 0.05)
    d.scatter((px0 + 1, PIT + 1, pz0 + 5), (px1 - 1, PIT + 1, pz1 - 5), "minecraft:bone_block", 0.02)
    # Parkour: pillars rising from the pit with capped platforms.
    path = [(66, F, 71), (66, F, 74), (69, F + 1, 76), (72, F + 1, 78), (75, F + 2, 78), (77, F + 1, 81),
            (80, F + 2, 83), (83, F + 2, 85), (86, F + 1, 87), (88, F, 89)]
    caps = ["create:brass_casing", "create:andesite_casing", "minecraft:waxed_copper_block"]
    for i, (x, y, z) in enumerate(path):
        for yy in range(PIT + 1, y):
            d.set((x, yy, z), Mix(("minecraft:tuff_bricks", 4), ("minecraft:polished_deepslate", 1), ("minecraft:tuff", 1)))
        d.set((x, y, z), caps[i % 3])
        d.reserve((x, y + 1, z), (x, y + 2, z), f"head room over parkour platform {i + 1}")
        # chain-hung lantern above every other platform for a pool of light
        if i % 3 == 1:
            d.hanging_lantern(x, py1, z, chain=py1 - y - 4)
    # Decorative gears on the pit walls.
    for z in (72, 80, 88):
        d.set((px0 + 1, F - 3, z), "create:large_cogwheel[axis=x]")
        d.set((px1 - 1, F - 2, z), "create:large_cogwheel[axis=x]")
    for x in (70, 80, 90):
        d.set((x, F + 4, pz1 - 1), "create:large_cogwheel[axis=z]")
    # End ledge: lever and chest.
    d.set((88, S, pz1 - 2), "minecraft:waxed_copper_block")
    d.set((87, S, pz1 - 2), "minecraft:lever[face=floor,facing=north,powered=false]")
    lever_pit = (87, S, pz1 - 2)
    d.chest((90, S, pz1 - 2), "north", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((92, S, pz1 - 2), "north", loot_table="incursions:chests/gearwrights_hold")
    d.lectern((73, S, pz0 + 1), "west", "Pit Maintenance", [
        "Mind the gap.\n\nWhoever crosses first: pull the lever on the far side and the walkway comes out "
        "for everyone else.",
    ])
    d.pots([(px1 - 1, S, pz1 - 1), (px1 - 2, S, pz1 - 1), (px0 + 1, S, pz1 - 1), (px0 + 1, S, pz1 - 2)])
    d.reserve((86, S, pz1 - 3), (88, S + 1, pz1 - 3), "standing room in front of the pit lever")
    d.hanging_lantern(90, py1, pz1 - 3, chain=4)
    d.hanging_lantern(70, py1, pz0 + 3, chain=4)
    pit_bridge = []
    # The walkway runs down the east side, clear of the parkour pillars (the compiler checks it).
    for z in range(pz0 + 5, pz1 - 4):
        pit_bridge.append(((92, F, z), bs("minecraft:stripped_dark_oak_log", axis="z")))
        pit_bridge.append(((93, F, z), "minecraft:spruce_planks"))
        pit_bridge.append(((94, F, z), bs("minecraft:stripped_dark_oak_log", axis="z")))
    d.gate("pit_bridge", pit_bridge, {"blocks": [(lever_pit, "minecraft:lever", {"powered": "true"})]},
           message="A walkway clanks out across the Gear Pit.")
    d.encounter("spider_nest", (px0 + 1, PIT + 1, pz0 + 5), (px1 - 1, PIT + 4, pz1 - 5), [
        [((px0 + 3, PIT + 1, pz1 - 7), {"entity": "minecraft:spider", "count": 1}),
         ((px1 - 3, PIT + 1, pz0 + 8), {"entity": "minecraft:spider", "count": 1}),
         ((80, PIT + 1, 80), {"entity": "minecraft:cave_spider", "count": 1})],
    ])

    # ================================================================== 7. Warden's Gate (two locks)
    gx0, gz0, gx1, gz1, gy1 = 38, 22, 50, 30, F + 7
    d.room((gx0, F, gz0), (gx1, gy1, gz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(gx0 + 1, gz0 + 1, gx1 - 1, gz1 - 1, inlay=False)
    for x in range(43, 46):
        for y in range(S, S + 4):
            d.set((x, y, gz1), "incursions:rift_lock")
            d.set((x, y, gz0), "incursions:rift_lock")
    for z in (gz0, gz1):
        for x in (42, 46):
            for y in range(S, S + 5):
                d.set((x, y, z), "create:brass_casing")
        for x in range(42, 47):
            d.set((x, S + 4, z), "create:brass_casing")
    d.lectern((gx0 + 2, S, 26), "east", "On the Warden", [
        "Two keys for the Warden's hall: one past the range, one past the pit.\n\n"
        "I built him to guard the seal-core. He guards it still.",
        "If he wakes against you, strike his back. He is slow to turn.\n\nI am sorry.\n\n- T.H.",
    ])
    d.pots([(gx1 - 1, S, gz0 + 1), (gx1 - 1, S, gz1 - 1), (gx1 - 2, S, gz1 - 1)])
    d.hanging_lantern(44, gy1, 26, chain=2, soul=True)
    for x in (40, 48):
        banner_wall(x, S + 3, gz1 - 1, "north", "black")
    d.set((gx0 + 1, S, gz0 + 1), "minecraft:skeleton_skull")
    cobweb_corners(gx0, gz0, gx1, gz1, gy1 - 1, 0.7)

    # ================================================================== 8. Engine Hall (boss)
    bx0, bz0, bx1, bz1, by1 = 26, 0, 62, 22, F + 16
    d.room((bx0, F, bz0), (bx1, by1, bz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(bx0 + 1, bz0 + 1, bx1 - 1, bz1 - 1)
    for x in range(43, 46):
        for y in range(S, S + 4):
            d.set((x, y, gz0), "incursions:rift_lock")
    for x in (42, 46):
        for y in range(S, S + 5):
            d.set((x, y, gz0), "create:brass_casing")
    for x in range(42, 47):
        d.set((x, S + 4, gz0), "create:brass_casing")
    # Cut the corners to make the hall an octagon.
    for i in range(6):
        for y in range(S, by1):
            for (x, z) in ((bx0 + 1 + i, bz0 + 1 + (5 - i)), (bx1 - 1 - i, bz0 + 1 + (5 - i)),
                           (bx0 + 1 + i, bz1 - 1 - (5 - i)), (bx1 - 1 - i, bz1 - 1 - (5 - i))):
                for k in range(0, 6 - i):
                    zz = z - k if z < 11 else z + k
                    d.set((x, y, zz), WALL)
    # The Great Engine along the north wall: a brass frame, iron body, copper bands, gears and shafts.
    for x in range(34, 55):
        for y in range(S, S + 10):
            for z in range(bz0 + 1, bz0 + 3):
                if x in (34, 54) or y == S + 9:
                    blk = "create:brass_casing"
                elif y == S + 4 or y == S + 8:
                    blk = "minecraft:waxed_cut_copper"
                elif x in (38, 44, 50):
                    blk = "create:railway_casing"
                else:
                    blk = "create:industrial_iron_block"
                d.set((x, y, z), blk)
    # Gear train on the engine face: a low great gear drives a run of small cogs up to a high one.
    for side in (1, -1):
        def gx(x):
            return x if side == 1 else 88 - x
        d.set((gx(37), S + 2, bz0 + 3), "create:large_cogwheel[axis=z]")
        for x, y in ((38, S + 3), (39, S + 3), (39, S + 4), (40, S + 4)):
            d.set((gx(x), y, bz0 + 3), "create:cogwheel[axis=z]")
        d.set((gx(41), S + 5, bz0 + 3), "create:large_cogwheel[axis=z]")
    # Exhaust stacks up to the roof.
    for x in (35, 53):
        for y in range(S + 10, by1):
            d.set((x, y, bz0 + 2), "minecraft:waxed_copper_grate" if y % 3 else "create:brass_casing")
    for x in range(36, 53):
        d.set((x, S + 10, bz0 + 1), bs("minecraft:polished_deepslate_stairs", facing="north", half="bottom"))
    # Heart dais: steps up to the heart, set into the engine's core.
    for step in range(3):
        for x in range(41 - step, 48 + step):
            d.set((x, S + 2 - step, bz0 + 3 + step), "minecraft:polished_deepslate")
        for x in range(41 - step, 48 + step):
            d.set((x, S + 2 - step, bz0 + 3 + step), bs("minecraft:polished_deepslate_stairs", facing="north"))
    for x in range(41, 48):
        d.set((x, S + 2, bz0 + 3), "minecraft:polished_deepslate")
    d.clear((43, S + 3, bz0 + 2), (45, S + 6, bz0 + 2))
    d.set_heart((44, S + 3, bz0 + 3))
    for x in (43, 45):
        d.set((x, S + 3, bz0 + 3), "minecraft:end_rod[facing=up]")
    for y in range(S + 4, S + 7):
        d.set((44, y, bz0 + 2), "minecraft:crying_obsidian")
    # Taint spreading out from the heart.
    for _ in range(140):
        r = d.rng.random() ** 1.5 * 11
        a = d.rng.uniform(0, math.pi)
        x, z = int(44 + math.cos(a) * r), int(bz0 + 5 + math.sin(a) * r)
        if bx0 < x < bx1 and bz0 < z < bz1 and d.get((x, F, z)).startswith("minecraft:"):
            d.set((x, F, z), TAINT)
    d.pots([(bx0 + 7, S, bz1 - 2), (bx0 + 8, S, bz1 - 2), (bx1 - 7, S, bz1 - 2), (bx1 - 8, S, bz1 - 2)])
    # Columns around the arena, soul lanterns (the Hollow's light) and one warm lantern by the door.
    for (x, z) in ((32, 8), (56, 8), (32, 16), (56, 16)):
        for y in range(S, by1):
            d.set((x, y, z), "create:andesite_casing" if y in (S, by1 - 1) else ("minecraft:chiseled_tuff" if (y - S) % 5 == 0 else "minecraft:polished_tuff"))
        d.set((x, S + 7, z + 1), bs("minecraft:polished_tuff_slab", type="top"))
        d.set((x, S + 8, z + 1), "minecraft:soul_lantern[hanging=false]")
    for x in (38, 44, 50):
        d.hanging_lantern(x, by1, 12, chain=5, soul=True)
    d.hanging_lantern(44, by1, 18, chain=6)
    for x in range(bx0 + 1, bx1):
        d.set((x, by1 - 1, 12), bs(BEAM, axis="x"))
    d.scatter((bx0 + 1, S, bz0 + 1), (bx1 - 1, S, bz1 - 1), "minecraft:cobweb", 0.008)
    warden = {"entity": "mowziesmobs:ferrous_wroughtnaut", "fallback": "minecraft:vindicator", "count": 1,
              "name": "The Iron Warden"}
    seal = [(x, y, gz0) for x in range(43, 46) for y in range(S, S + 4)]
    d.encounter("warden", (bx0 + 1, S, bz0 + 1), (bx1 - 1, by1 - 1, bz1 - 2), [
        [((44, S, 11), warden)],
    ], seal=seal, required=True, boss=True, title="The Iron Warden", cleared_message="The Warden falls. The heart is exposed.")

    # Close every gap a player could see the void through (behind grates, alcoves, stair backs).
    d.skin("minecraft:deepslate_tiles")

    # ------------------------------------------------------------------ preview cameras
    d.view("overview", (150, 120, 150), (50, 5, 48), ortho=62, clip_y=F + 5, caption="The whole Hold from above, roofs cut away")
    d.view("entry", (43, S + 1.6, 94), (43, S + 1, 80), fov=75, caption="Arrival in the Entry Hall")
    d.view("muster", (43, S + 2.5, 84), (43, S, 64), fov=80, caption="The Muster Hall: the doors bar shut and the Host pours out of the alcoves")
    d.view("hub", (44, S + 4, 60), (44, S + 1, 40), fov=80, caption="The Gear Court, the hub")
    d.view("study", (26, S + 1.6, 45), (9, S + 1, 45), fov=80, caption="Tobin's Study: the four levers and the barred alcove")
    d.view("range", (62, S + 1.6, 44), (94, S + 4, 44), fov=75, caption="The Target Range: three targets, three bulbs, no bridge (yet)")
    d.view("corridor", (61.5, S + 1.6, 57.5), (71, S + 1, 58), fov=75, caption="The dark corridor to the Gear Pit")
    d.view("pit", (70, S + 2, pz0 + 2), (82, F - 2, 88), fov=80, caption="The Gear Pit parkour")
    d.view("gate", (44, S + 1.6, 29), (44, S + 1, 22), fov=80, caption="The Warden's Gate: two Rift Locks")
    d.view("boss", (44, S + 3, 20.5), (44, S + 2, 2), fov=85, caption="The Engine Hall, where the Iron Warden stands guard over the heart")
    d.view("alcove", (36, S + 2, 72), (30, S + 1.5, 68), fov=70, caption="Muster Hall spawn alcoves: cap stairs now curve into the wall, backed")
    d.view("arch", (43, S + 1.6, 66), (43, S + 3, 62), fov=70, caption="A doorway arch: the corner stairs sit against the jambs")
    d.view("plinth", (49, S + 3, 52), (44, S + 3, 46), fov=70, caption="Gear Court plinth: a flat great gear on a drive shaft into the roof")
    d.view("gears", (44, S + 4, 12), (44, S + 4, 3), fov=75, caption="The engine's gear train")
    d.view("range_far", (66, S + 1.6, 44.5), (94, S + 4, 44), fov=55, caption="The far wall: pillars between the targets, nothing in front")
    d.view("pit_walkway", (93, S + 2, pz0 + 2), (93, F, 90), fov=75, caption="Where the pit walkway comes out: down the east side, clear of the parkour pillars")
    d.view("lectern", (44, S + 1.6, 28.5), (40, S, 26), fov=60, caption="Tobin's notes are books on lecterns now")
    return d
