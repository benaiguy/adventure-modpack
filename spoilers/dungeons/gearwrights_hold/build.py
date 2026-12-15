"""The Gearwright's Hold: the dungeon behind the story rift The Muster Breach (quest chapter 4).

A Maker workshop-fortress, a shard of Vael. Tobin Hale, its gearwright, kept the Hold's seal-core here
and built an automaton, the Iron Warden, to guard it. The Sundered Host has taken the Hold as a muster
hall for its vanguard and twisted the seal-core into a Rift Heart; the Hollow's taint woke the Warden.

Size S. Route: Entry Hall -> Muster Hall (fight, locks shut) -> Gear Court (hub) with three wings:
  east  Counterweight Yard: the drawbridge over the chasm stands on end; its counterweight cage (a pit by
        the edge) is empty. Anything alive and not a player in the cage brings it down: lure a husk out of
        the old kennel (a fresh one wanders in whenever the near side is empty) and let it fall in, or knock
        it in -> bridge -> Rift Key + ambush.
  south-east  Dark corridor (spider jump scare) -> the Gear Pit: down the ladder into the spiders' nest,
        two breakable spawners, and Tobin's stolen toolbox with a cogwheel in it. The old pillar route
        across the pit (optional) reaches Tobin's catwalk (a secret).
  west  Tobin's Study: the winch that lifts the bars over the alcove is missing one small cog (the gear train
        on the wall has a bare axle). Use the axle while carrying a cogwheel (or toss one in front of it):
        the cog goes on, the bars wind up -> Rift Key + bow + arrows.
  north Warden's Gate (two Rift Locks) -> Engine Hall: the Iron Warden (Ferrous Wroughtnaut, hit it from
        behind). At half health the Great Engine runs hot: the slag gantry over the hall loads (warning
        clank) and drops copper slag in two staggered lines every 10 s or so; it hits the Warden too.
Secrets: the shrine cog in the Entry Hall (strike it: the panel behind slides open); Tobin's catwalk.
Hints: Tobin's journal (give the cog a turn), the Gear Court journal (something carries off small parts,
skittering under the floor), the study note (the winch skips a tooth, replace the small cog), Yard Notes
(the counterweight's been light since the Host made off with the ballast; whatever wanders in), Pit
Maintenance (it took my toolbox), On the Warden (strike his back; watch the gantry when the engine runs hot).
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
        "size": "S",
    })
    LOOT = "incursions:chests/gearwrights_hold"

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
        # Down to whatever is below (a pillar over a chasm rises from the bottom, it doesn't float).
        y = y0 - 1
        while y > 0 and d.is_air((x, y, z)):
            d.set((x, y, z), "minecraft:polished_tuff")
            y -= 1
        for y in range(y0, y1):
            d.set((x, y, z), "minecraft:polished_tuff" if (y - y0) % 4 else "minecraft:chiseled_tuff")
        d.set((x, y0, z), "minecraft:polished_deepslate")
        d.set((x, y1 - 1, z), "minecraft:chiseled_tuff_bricks")

    def centred(lo, hi, step):
        """Positions step apart, mirrored about the middle of lo..hi."""
        c2 = lo + hi
        left, right = (c2 // 2, c2 // 2) if c2 % 2 == 0 else (c2 // 2, c2 // 2 + 1)
        if c2 % 2:
            left, right = left - step // 2 + 1, right + step // 2 - 1
        out = set()
        while left >= lo:
            out |= {left, right}
            left, right = left - step, right + step
        return sorted(out)

    def wall_pillars(x0, z0, x1, z1, y0, y1, step=6, beams=True, lanterns=True, soul=False, walls="nsew"):
        """Pillars against the walls (laid out by the kit around the doors: even, symmetric), joined by
        ceiling beams where they face each other, with lanterns between the beams."""
        cols = d.wall_columns((x0, F, z0), (x1, F, z1), y0, y1, wall_pillar, step=step, walls=walls)
        xs = sorted(set(cols["n"]) & set(cols["s"]))
        if beams:
            for x in xs:
                for z in range(z0 + 1, z1):
                    d.set((x, y1, z), bs(BEAM, axis="z"))
        if lanterns:
            centre2 = x0 + x1
            for a, b in zip(xs, xs[1:]):
                if (a + b) % 2:
                    continue        # no whole block halfway: skip rather than sit off-centre
                lx = (a + b) // 2
                for lz in centred(z0 + 3, z1 - 3, 6):
                    d.hanging_lantern(lx, y1, lz, chain=max(1, (y1 - y0) - 5), soul=soul)
        return cols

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
    # Entry and Muster Hall are written one block west of where they stand, so their doors line up with
    # the Gear Court's centre line (x=44): shift them.
    d.set_offset(dx=1)
    ex0, ez0, ex1, ez1, ey1 = 36, 86, 50, 98, F + 7
    d.room((ex0, F, ez0), (ex1, ey1, ez1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(ex0 + 1, ez0 + 1, ex1 - 1, ez1 - 1)
    # A copper runner leading to the door.
    for z in range(ez0 + 1, ez1):
        d.set((43, F, z), COPPER_OLD)
    d.open_area((42, S, ez0 + 1), (44, S, ez1 - 3), "the copper runner from the arrival to the door")
    d.arch(42, S, ez0, 3, 4, "x", STAIR)
    d.opening((41, S, ez1), (45, S + 4, ez1), "shrine", reserve=False)   # columns frame the shrine too
    wall_pillars(ex0, ez0, ex1, ez1, S, ey1, step=6, lanterns=False)
    d.hanging_lantern(43, ey1, 92, chain=2)
    d.hanging_lantern(40, ey1, 89, chain=3)
    d.hanging_lantern(46, ey1, 89, chain=3)
    d.set_entry((43, S, 95))
    # Brass-and-cog shrine on the back wall behind the entry.
    for x in range(41, 46):
        for y in range(S, S + 4):
            d.set((x, y, ez1 - 1), "create:brass_casing" if x in (41, 45) or y == S + 3 else "create:andesite_casing")
    d.set((43, S + 2, ez1 - 2), "create:large_cogwheel[axis=z]")
    d.set((43, S + 4, ez1 - 1), "create:brass_casing")
    # Secret: give the shrine cog a turn (strike it) and the panel under it slides away: Tobin's cubby.
    d.room((41, F, ez1), (45, S + 3, ez1 + 2), WALL, floor=FLOOR, ceiling=CEIL)
    for y in (S, S + 1):
        d.set((43, y, ez1), "minecraft:air")
    d.chest((43, S, ez1 + 1), "south", loot_table=LOOT)
    d.set((42, S, ez1 + 1), "minecraft:candle[candles=2,lit=true]")
    d.gate("shrine_cubby", [((43, y, ez1 - 1), "minecraft:air") for y in (S, S + 1)],
           d.when(touched=[((43, S + 2, ez1 - 2), 10)]),
           message="The cog clicks round a tooth. Something behind the shrine slides aside.")
    d.secret("shrine_cubby", (43, S, ez1), (43, S + 1, ez1 + 1), message="Tobin's cubby. Even Makers keep a stash.")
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
        "The seal-core still holds. While it holds, the Hold stands.\n\nGave the shrine cog a turn for luck.",
        "If you are reading this, I am gone, and you came in through a rift.\n\n"
        "The Warden will not know you. Bring a bow. Bring friends.\n\n- T. Hale, Maker",
    ])
    # Host occupation: torn black banners either side of the door.
    banner_wall(41, S + 3, ez0 + 1, "south")
    banner_wall(45, S + 3, ez0 + 1, "south")
    cobweb_corners(ex0, ez0, ex1, ez1, ey1 - 1, 0.6)

    # ================================================================== 2. Muster Hall
    mx0, mz0, mx1, mz1, my1 = 30, 62, 56, 86, F + 9
    d.room((mx0, F, mz0), (mx1, my1, mz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(mx0 + 1, mz0 + 1, mx1 - 1, mz1 - 1)
    d.arch(42, S, ez0, 3, 4, "x", STAIR)       # re-cut the shared doorway
    d.arch(41, S, mz0, 5, 5, "x", STAIR)
    for z in (68, 74, 80):
        for x in (mx0, mx1):
            d.opening((x, S, z), (x, S + 2, z), "spawn alcove", reserve=False, axis="z")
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
    d.open_area((41, S, mz0 + 1), (45, S, mz1 - 1), "the muster aisle")
    # Bunks (hay and planks: never wool, by order of the Crown), grass rations in troughs, weapon racks.
    for x in (39, 47):
        for z in (65, 69, 78, 82):
            d.set((x, S, z), "minecraft:hay_block")
            d.set((x, S + 1, z), bs("minecraft:spruce_slab", type="bottom"))
            d.set((x, S, z + 1), bs("minecraft:spruce_slab", type="bottom"))
    for x in (39, 47):
        for z in (73, 75):
            d.set((x, S, z), "minecraft:grass_block")
            d.set((x, S + 1, z), "minecraft:short_grass")
        d.set((x, S, 74), "minecraft:water_cauldron[level=2]")
    for z in (67, 80):
        for x in (33, 53):
            d.set((x, S, z), "minecraft:spruce_fence")
            d.set((x, S + 1, z), "minecraft:lightning_rod[facing=up]")
            d.set((x, S, z + 1), "minecraft:spruce_fence")
            d.set((x, S + 1, z + 1), "minecraft:lightning_rod[facing=up]")
    d.scatter((mx0 + 1, S, mz0 + 1), (mx1 - 1, S, mz1 - 1), "minecraft:cobweb", 0.01)
    cobweb_corners(mx0, mz0, mx1, mz1, my1 - 1, 0.7)
    seal = doorway_cells(42, S, ez0, 44, S + 3, ez0) + doorway_cells(41, S, mz0, 45, S + 4, mz0)
    sp = alcoves
    d.encounter("muster", (mx0 + 1, S, mz0 + 1), (mx1 - 1, my1 - 1, 80), [
        [(sp[0], sword_husk()), (sp[1], husk()), (sp[2], husk(1, 1)), (sp[3], husk())],
        [(sp[4], sword_husk(1, 1)), (sp[5], {"entity": "minecraft:pillager", "count": 1}),
         ((43, S, 66), {"entity": "minecraft:husk", "count": 1, "name": "Host Drillmaster", "health_multiplier": 2.0,
                         "equipment": {"mainhand": "minecraft:stone_axe"}})],
    ], seal=seal, title="The vanguard's barracks!", cleared_message="The barracks fall quiet. The way north opens.")
    d.set_offset()

    # ================================================================== 3. Gear Court (hub)
    hx0, hz0, hx1, hz1, hy1 = 28, 30, 60, 62, F + 14
    d.room((hx0, F, hz0), (hx1, hy1, hz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(hx0 + 1, hz0 + 1, hx1 - 1, hz1 - 1, inlay=False)
    d.arch(42, S, mz0, 5, 5, "x", STAIR)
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
    # Doorways first, so the wall columns frame them: west (study) and east (range) on the centre line,
    # north (Warden's Gate), south (Muster Hall), and the corridor door in the east wall, mirrored by a
    # niche in the west wall.
    d.arch(hx0, S, 45, 3, 4, "z", STAIR)
    d.arch(hx1, S, 45, 3, 4, "z", STAIR)
    d.door((hx1, S, 58), (hx1, S + 2, 59), "corridor door")
    d.opening((44 - 1, S, hz0), (44 + 1, S + 3, hz0), "Warden's Gate")
    for z in (58, 59):
        for y in range(S - 1, S + 4):
            d.set((hx0 - 1, y, z), "minecraft:polished_deepslate")
        for y in range(S, S + 3):
            d.set((hx0, y, z), "minecraft:air")
        d.set((hx0, S - 1, z), "minecraft:polished_deepslate")
    d.opening((hx0, S, 58), (hx0, S + 2, 59), "niche", reserve=False)
    d.pots([(hx0, S, 58), (hx0, S, 59), (hx0, S + 1, 58)])
    wall_pillars(hx0, hz0, hx1, hz1, S, hy1, step=6, beams=False, lanterns=False)
    # Upper gallery ledge (decorative) with copper railing.
    for x in range(hx0 + 1, hx1):
        for z in range(hz0 + 1, hz1):
            if x in (hx0 + 1, hx1 - 1) or z in (hz0 + 1, hz1 - 1):
                d.set((x, S + 6, z), bs("minecraft:polished_tuff_slab", type="top"))
    # Doorways: west (study), east (range), north (warden's gate), south-east (dark corridor).
    # Tobin's journal by the west door.
    d.lectern((hx0 + 2, S, 41), "east", "Tobin's Journal", [
        "Something has been carrying off my small parts. Cogs, nuts, two lanterns, most of a spool of chain.\n\n"
        "Not the Host. They only take what shines, and they leave boot prints.",
        "Whatever it is, I hear it skittering under the floor at night.\n\nThe Gear Pit lamps are out again too.\n\n- T.H.",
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
    d.open_area((cx - 10, S, cz - 10), (cx + 10, S, cz + 10), "the great gear in the floor")
    d.open_area((hx0 + 1, S, 44), (hx1 - 1, S, 48), "the way across the court, west door to east")
    d.open_area((42, S, hz0 + 1), (46, S, hz1 - 1), "the way across the court, gate to barracks")
    # Workbenches round the walls: Tobin's half-built machines under dust sheets of cobweb.
    for z in (hz0 + 4, hz0 + 9, hz1 - 9, hz1 - 4):
        for x, inward in ((hx0 + 2, 1), (hx1 - 2, -1)):
            d.set((x, S, z), "create:andesite_casing")
            d.set((x + inward, S, z), bs("minecraft:spruce_slab", type="top"))
            d.set((x, S + 1, z), "create:shaft[axis=y]" if z % 2 else "minecraft:lantern")
            if z % 2:
                d.set((x, S + 2, z), "create:andesite_casing")
            d.set((x, S, z + 1), "minecraft:barrel[facing=up]")
    for x in (cx - 6, cx + 6):
        for z in (hz0 + 2, hz1 - 2):
            d.set((x, S, z), "create:brass_casing")
            d.set((x, S + 1, z), "create:cogwheel[axis=y]")
            d.set((x + 1, S, z), "minecraft:barrel[facing=up]")

    # ================================================================== 4. Tobin's Study (west, lever riddle)
    # Written one block north of where it stands, so the study's centre line meets the Gear Court's (z=46).
    d.set_offset(dz=1)
    wx0, wz0, wx1, wz1, wy1 = 8, 36, 28, 54, F + 7
    d.room((wx0, F, wz0), (wx1, wy1, wz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    for x in range(wx0 + 1, wx1):
        for z in range(wz0 + 1, wz1):
            d.set((x, F, z), "minecraft:spruce_planks" if (x + z) % 7 else "minecraft:stripped_spruce_log[axis=x]")
    d.arch(hx0, S, 44, 3, 4, "z", STAIR)
    d.opening((wx0, S, 44), (wx0, S + 2, 46), "barred alcove")
    cols = wall_pillars(wx0, wz0, wx1, wz1, S, wy1, step=5, lanterns=False, walls="nse")   # the west wall carries the winch
    # Bookshelves along north and south walls, between the columns.
    for x in range(wx0 + 2, wx1 - 1):
        if x in cols["n"]:
            continue
        for y in range(S, S + 3):
            d.set((x, y, wz0 + 1), "minecraft:bookshelf" if (x + y) % 4 else "minecraft:chiseled_bookshelf[facing=south]")
            d.set((x, y, wz1 - 1), "minecraft:bookshelf" if (x + y) % 5 else "minecraft:chiseled_bookshelf[facing=north]")
    # Desk with candles and a lectern.
    for x in range(16, 21):
        d.set((x, S, 41), bs("minecraft:dark_oak_slab", type="top"))
    d.set((16, S + 1, 41), "minecraft:candle[candles=3,lit=true]")
    d.set((20, S + 1, 41), "minecraft:candle[candles=3,lit=true]")
    d.set((18, S, 42), bs("minecraft:spruce_stairs", facing="south"))
    d.lectern((14, S, 49), "east", "Workshop Notes", [
        "The study winch skips a tooth again. Replace the small cog before the bars jam shut for good.\n\n"
        "Spares are in my toolbox, wherever my toolbox has got to.",
        "Left my bow behind the bars with the spare key. I never could aim.\n\n- T.H.",
    ])
    d.set((22, S, 49), "minecraft:cauldron")
    d.set((22, S + 1, 49), "create:fluid_pipe[up=true,down=true,north=false,south=false,east=false,west=false]")
    d.set((22, S + 2, 49), "create:fluid_pipe[up=true,down=true,north=false,south=false,east=false,west=false]")
    d.set((24, S, 40), "minecraft:anvil[facing=north]")
    d.open_area((wx0 + 1, S, 42), (wx0 + 4, S, 48), "the floor in front of the winch")
    d.open_area((wx0 + 5, S, 44), (wx1 - 1, S, 46), "the way in from the Gear Court")
    # Reading stacks: free-standing shelves either side of the room, a drafting corner, a parts bench.
    for x in (12, 24):
        for z in (38, 39, 51, 52):
            for y in (S, S + 1):
                d.set((x, y, z), "minecraft:bookshelf")
        d.set((x, S + 2, 38), "minecraft:candle[candles=2,lit=true]")
        d.set((x, S + 2, 52), "minecraft:candle[candles=2,lit=true]")
    for x in (16, 20):
        d.set((x, S, 50), "minecraft:cartography_table" if x == 16 else "minecraft:fletching_table")
        d.set((x, S, 51), bs("minecraft:spruce_stairs", facing="north"))
    d.set((18, S, 50), bs("minecraft:dark_oak_slab", type="top"))
    d.set((18, S + 1, 50), "minecraft:candle[candles=1,lit=true]")
    d.set((26, S, 38), "minecraft:barrel[facing=up]")
    d.set((26, S, 52), "minecraft:barrel[facing=up]")
    d.set((26, S + 1, 52), "create:andesite_casing")
    d.set((22, S, 39), "minecraft:crafting_table")
    d.set((22, S, 51), "create:depot")
    d.set((16, S, 39), "minecraft:barrel[facing=up]")
    d.set((20, S, 39), "minecraft:smithing_table")
    d.hanging_lantern(14, wy1, 45, chain=2)
    d.hanging_lantern(22, wy1, 45, chain=2)
    d.set((18, S, 45), "minecraft:red_carpet")
    for x in range(16, 21):
        for z in range(43, 48):
            d.set((x, S, z), "minecraft:red_carpet")
    # The winch over the barred alcove: a gear train on the west wall, mirrored about the alcove, driving the
    # winch drum above the bars. One small cog on the south side is missing: a bare axle where it should be.
    WZ = 45                                   # the alcove's centre line
    train = {41: "large", 42: "cog", 43: "cog", 44: "gap", 46: "cog", 47: "cog", 48: "cog", 49: "large"}
    gap = None
    for z, kind in train.items():
        y = S + 2 if kind == "large" else S + 3
        if kind == "large":
            d.set((wx0 + 1, y, z), "create:large_cogwheel[axis=x]")
        elif kind == "cog":
            d.set((wx0 + 1, y, z), "create:cogwheel[axis=x]")
        else:
            gap = (wx0 + 1, y, z)                  # left empty; the axle's mount shows in the wall behind it
            d.set((wx0, y, z), "create:andesite_casing")
    d.set((wx0 + 1, S + 3, WZ), "create:cogwheel[axis=x]")             # the drum's own cog, over the bars
    for z in (WZ - 1, WZ, WZ + 1):
        d.set((wx0 + 1, S + 4, z), "create:shaft[axis=z]" if z != WZ else "create:andesite_casing")
    d.set((wx0 + 1, S + 4, WZ - 2), "create:andesite_casing")
    d.set((wx0 + 1, S + 4, WZ + 2), "create:andesite_casing")
    # Behind iron bars in the west wall: the alcove with the Rift Key and the bow.
    for z in range(44, 47):
        for y in range(S, S + 3):
            d.set((wx0, y, z), "minecraft:iron_bars")
    d.room((wx0 - 6, F, 42), (wx0, F + 5, 48), WALL, floor=FLOOR, ceiling=CEIL)
    for z in range(44, 47):
        for y in range(S, S + 3):
            d.set((wx0, y, z), "minecraft:iron_bars[east=false,west=false,north=true,south=true]")
    d.chest((wx0 - 4, S, 45), "east", items=[
        {"slot": 13, "id": "incursions:rift_key"},
        {"slot": 11, "id": "minecraft:bow"},
        {"slot": 15, "id": "minecraft:arrow", "count": 32},
    ])
    d.set((wx0 - 4, S, 44), "minecraft:candle[candles=1,lit=true]")
    d.set((wx0 - 4, S, 46), "minecraft:candle[candles=1,lit=true]")
    d.set((wx0 - 4, S + 1, 45), "minecraft:air")
    d.hanging_lantern(wx0 - 3, F + 5, 45, chain=1)
    front = ((wx0 + 1, S, WZ - 3), (wx0 + 4, S + 3, WZ + 3))           # the floor in front of the winch
    mount = (wx0, gap[1], gap[2])
    has_cog = d.when(touched=[(mount, 10)], entities=[d.in_box(*front, players=True, item="create:cogwheel")])
    tossed = d.when(entities=[d.in_box(*front, item="create:cogwheel")])
    d.gate("winch", [(gap, "create:cogwheel[axis=x]")] + [((wx0, y, z), "minecraft:air") for z in range(44, 47) for y in range(S, S + 3)],
           d.when(any=[has_cog, tossed]),
           actions=[d.act_take("create:cogwheel", *front),   # the cog goes into the winch, not back in a pocket
                    d.act_sound("minecraft:block.chain.place", pos=(wx0 + 1, S + 4, WZ), volume=2.0, pitch=0.8)],
           message="The cog bites. The winch turns, and the bars wind up into the ceiling.")
    d.trigger("bare_axle", d.when(touched=[(mount, 10)], not_=d.when(any=[has_cog, tossed])), [
        d.act_sound("minecraft:block.chain.hit", pos=mount),
    ], message="A bare axle. The train is missing a tooth here.", cooldown_ticks=100)
    d.pots([(wx1 - 2, S, wz0 + 2), (wx1 - 2, S, wz1 - 2)])
    cobweb_corners(wx0, wz0, wx1, wz1, wy1 - 1, 0.5)
    d.set_offset()

    # ================================================================== 5. Counterweight Yard (east)
    # Written two blocks north of where it stands, so its centre line (the drawbridge) meets the
    # Gear Court's (z=46).
    d.set_offset(dz=2)
    rx0, rz0, rx1, rz1, ry1 = 60, 34, 94, 54, F + 12
    d.room((rx0, F, rz0), (rx1, ry1, rz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(rx0 + 1, rz0 + 1, rx1 - 1, rz1 - 1)
    d.arch(hx1, S, 43, 3, 4, "z", STAIR)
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
    # Railing (copper bars) along both chasm edges, open in the middle where the drawbridge lands.
    for z in range(rz0 + 1, rz1):
        if 43 <= z <= 45 or z == 38:
            continue
        d.set((chasm_x0 - 1, S, z), "create:copper_bars[north=true,south=true,east=false,west=false]")
        d.set((chasm_x1 + 1, S, z), "create:copper_bars[north=true,south=true,east=false,west=false]")
    # The drawbridge: two leaves standing on end, one at each edge. Chains run from the near leaf's top over
    # the ceiling to the counterweight hook, which hangs over an empty cage (a pit by the near edge).
    leaves = []
    for lx, height in ((chasm_x0 - 2, 9), (chasm_x1 + 2, 10)):
        for y in range(S, S + height):
            for z in (43, 44, 45):
                c = (lx, y, z)
                d.set(c, "minecraft:spruce_planks" if z == 44 else bs("minecraft:stripped_dark_oak_log", axis="y"))
                leaves.append(c)
    bridge = []
    for x in range(chasm_x0, chasm_x1 + 1):
        bridge.append(((x, F, 43), bs("minecraft:stripped_dark_oak_log", axis="x")))
        bridge.append(((x, F, 44), "minecraft:spruce_planks"))
        bridge.append(((x, F, 45), bs("minecraft:stripped_dark_oak_log", axis="x")))
    # The cage: a pit two deep, three across, against the near edge south of the bridge.
    CZ = 50
    cage_x = chasm_x0 - 4                     # 63: the cage's centre
    for x in range(cage_x - 2, cage_x + 3):
        for z in range(CZ - 2, CZ + 3):
            for y in range(F - 3, F + 1):
                d.set((x, y, z), BASE if y < F else BORDER)
    for x in range(cage_x - 1, cage_x + 2):
        for z in range(CZ - 1, CZ + 2):
            d.set((x, F - 2, z), "minecraft:iron_block" if (x, z) == (cage_x, CZ) else "minecraft:polished_deepslate")
            d.set((x, F - 1, z), "minecraft:air")
            d.set((x, F, z), "minecraft:air")
    for y in (F - 1, F):                                  # a ladder out, for players who fall in
        d.set((cage_x - 1, y, CZ + 1), "minecraft:ladder[facing=north]")
    for y in range(S + 2, ry1):
        d.set((cage_x, y, CZ), "minecraft:chain[axis=y]")
    d.set((cage_x, S + 1, CZ), "minecraft:lightning_rod[facing=down]")   # the empty hook
    for z in range(44, CZ):
        d.set((cage_x, ry1 - 1, z), "minecraft:chain[axis=z]")
    for x in range(cage_x, chasm_x0 - 2):
        d.set((x, ry1 - 1, 44), "minecraft:chain[axis=x]")
    for y in range(S + 9, ry1):
        d.set((chasm_x0 - 2, y, 44), "minecraft:chain[axis=y]")
    d.open_area((cage_x - 1, S, CZ - 1), (cage_x + 1, S, CZ + 1), "the counterweight cage (a pit)")
    near = ((rx0 + 1, F - 1, rz0 + 1), (chasm_x0 - 1, S + 3, rz1 - 1))
    cage = ((cage_x - 1, F - 1, CZ - 1), (cage_x + 1, F, CZ + 1))
    d.gate("drawbridge", bridge + [(c, "minecraft:air") for c in leaves], d.when(entities=[d.in_box(*cage)]),
           actions=[d.act_flag("bridge_down"),
                    d.act_sound("minecraft:block.chain.break", pos=(cage_x, S + 3, CZ), volume=2.0, pitch=0.6),
                    d.act_sound("minecraft:entity.zombie.break_wooden_door", pos=(76, S, 44), volume=2.0, pitch=0.5)],
           message="The cage sinks under the weight. The drawbridge thunders down across the chasm.")
    # The old kennel in the north-west corner: whenever the near side has nobody in it but players, something
    # shambles in from the dark within a few seconds.
    kennel = (rx0 + 3, S, rz0 + 2)
    for x in range(rx0 + 1, rx0 + 6):
        d.set((x, S, rz0 + 1), "minecraft:hay_block" if x % 2 else "minecraft:iron_bars[east=true,west=true]")
    d.set((rx0 + 1, S, rz0 + 3), "minecraft:bone_block[axis=y]")
    d.set((rx0 + 5, S, rz0 + 3), "minecraft:composter[level=3]")
    d.sign((rx0 + 3, S + 2, rz0 + 1), "south", ["KENNEL", "", "(do not feed)"], wood="spruce")
    shambler = {"entity": "minecraft:husk", "count": 1}
    nobody_else = d.when(not_=d.when(any=[d.when(flags=["bridge_down"]), d.when(entities=[d.in_box(*near)])]))
    d.trigger("kennel", d.when(entities=[d.in_box(*near, players=True)], all=[nobody_else]), [
        d.act_spawn([(kennel, shambler)]),
        d.act_sound("minecraft:entity.husk.ambient", pos=kennel, volume=1.5),
    ], hold_ticks=100, cooldown_ticks=60)
    d.trigger("kennel_first", d.when(entities=[d.in_box(*near, players=True)], all=[nobody_else]), [],
              repeat=False, hold_ticks=100, message="Something stirs in the old kennel.")
    d.lectern((rx0 + 2, S, 47), "east", "Yard Notes", [
        "The drawbridge counterweight has been light since the Host made off with the ballast.\n\n"
        "Iron's iron. They melt it down for those dreadful masks.",
        "Until I can cast a new one I've been weighting it with whatever wanders into the yard.\n\n"
        "It doesn't have to be clever. It only has to be heavy.\n\n- T.H.",
    ])
    # Far ledge: key chest and an ambush.
    d.chest((rx1 - 2, S, 44), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((rx1 - 2, S, 40), "west", loot_table=LOOT)
    d.set((rx1 - 2, S, 48), "minecraft:barrel[facing=up]")
    d.set((rx1 - 3, S, 48), "minecraft:hay_block")
    d.encounter("range_ambush", (chasm_x1 + 1, S, rz0 + 1), (rx1 - 1, ry1 - 1, rz1 - 1), [
        [((rx1 - 3, S, 37), {"entity": "minecraft:skeleton", "count": 1}),
         ((rx1 - 3, S, 51), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1})],
    ], title="Ambush!")
    wall_pillars(rx0, rz0, rx1, rz1, S, ry1, step=7, beams=True, lanterns=False)
    # Yard clutter on the near side: crates, a cart of scrap, coils of chain.
    for z in (rz0 + 6, rz1 - 6):
        d.set((rx0 + 1, S, z), "minecraft:barrel[facing=up]")
        d.set((rx0 + 1, S + 1, z), "minecraft:barrel[facing=up]")
        d.set((rx0 + 2, S, z), "create:andesite_casing")
    for z in (rz0 + 9, rz1 - 9):
        d.set((rx0 + 2, S, z), "minecraft:iron_bars[east=true,west=true]")
        d.set((rx0 + 1, S, z), "minecraft:anvil[facing=north]")
    d.pots([(rx1 - 1, S, rz0 + 1), (rx1 - 2, S, rz0 + 1), (rx1 - 1, S, rz1 - 1), (rx1 - 1, S, rz1 - 2)])
    for x in (70, 77, 84):
        for z in (38, 50):
            d.hanging_lantern(x, ry1, z, chain=3)
    cobweb_corners(rx0, rz0, rx1, rz1, ry1 - 1, 0.6)
    d.set_offset()

    # ================================================================== 6. Dark corridor and Gear Pit
    # Corridor from the Gear Court's south-east door, east then south into the pit room.
    d.room((60, F, 57), (72, F + 5, 62), WALL, floor=FLOOR, ceiling=CEIL, base=BASE)
    d.room((68, F, 57), (72, F + 5, 64), WALL, floor=FLOOR, ceiling=CEIL, base=BASE)
    d.clear((61, S, 58), (71, S + 3, 61))
    d.clear((69, S, 58), (71, S + 3, 63))
    d.clear((hx1, S, 58), (hx1, S + 2, 59))     # re-cut the Gear Court door (recorded there)
    for z in (58, 61):
        for x in range(62, 70, 2):
            d.set((x, S + 3, z), "minecraft:cobweb")
    d.scatter((61, S, 58), (71, S, 63), "minecraft:cobweb", 0.08)
    d.set((64, S, 58), "minecraft:skeleton_skull")
    d.set((66, S, 61), "minecraft:bone_block")
    d.encounter("corridor_ambush", (65, S, 58), (71, S + 3, 61), [
        [((70, S + 2, 59), {"entity": "minecraft:spider", "count": 1}),
         ((62, S + 2, 60), {"entity": "minecraft:spider", "count": 1})],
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
    for x in range(px0 + 2, px1 - 1, 4):            # web drifts and the nest's hoard: nowhere stays bare for long
        for z in range(pz0 + 6, pz1 - 4, 4):
            if d.is_air((x, PIT + 1, z)):
                d.set((x, PIT + 1, z), "minecraft:cobweb" if (x + z) % 3 else "minecraft:hay_block")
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
    # End ledge: Tobin's catwalk, a secret. Only the old pillar route reaches it now.
    d.set((88, S, pz1 - 2), "minecraft:waxed_copper_block")
    d.set((88, S + 1, pz1 - 2), "minecraft:lantern")
    d.chest((90, S, pz1 - 2), "north", loot_table=LOOT)
    d.set((91, S, pz1 - 2), "minecraft:barrel[facing=up]")
    d.set((89, S, pz1 - 1), bs("minecraft:spruce_stairs", facing="south"))
    d.secret("catwalk", (86, S, pz1 - 3), (94, S + 1, pz1 - 1), message="Tobin's catwalk. He never could resist a shortcut.")
    d.lectern((73, S, pz0 + 1), "west", "Pit Maintenance", [
        "The lamps are out again.\n\nWhatever lives down there now has taken my toolbox, two lanterns and most "
        "of a spool of chain.\n\nDo NOT go down after it alone.\n\n- T.H.",
    ])
    d.pots([(px1 - 1, S, pz1 - 1), (px1 - 2, S, pz1 - 1), (px0 + 1, S, pz1 - 1), (px0 + 1, S, pz1 - 2)])
    d.hanging_lantern(90, py1, pz1 - 3, chain=4)
    d.hanging_lantern(70, py1, pz0 + 3, chain=4)
    # The nest on the pit floor: two spawners grown over with web, and Tobin's toolbox in the middle of it.
    nest = [(70, PIT + 1, 88), (90, PIT + 1, 74)]
    for (x, y, z) in nest:
        d.spawner((x, y, z), "minecraft:spider", delay=(200, 360), count=1, max_nearby=3, player_range=10)
        # Webbed over on every side but the one facing the middle of the pit: adventure mode can't cut web,
        # so that side stays open for a sword.
        open_side = (1 if x < 80 else -1, 0)
        for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            if (dx, dz) != open_side and d.is_air((x + dx, y, z + dz)):
                d.set((x + dx, y, z + dz), "minecraft:cobweb")
        d.set((x, y + 1, z), "minecraft:cobweb")
    d.chest((80, PIT + 1, 90), "north", items=[
        {"slot": 13, "id": "create:cogwheel", "count": 2},   # a spare, in case one goes down the chasm
        {"slot": 11, "id": "minecraft:lantern", "count": 2},
        {"slot": 15, "id": "minecraft:chain", "count": 9},
        {"slot": 22, "id": "create:andesite_alloy", "count": 4},
    ])
    d.set((79, PIT + 1, 90), "minecraft:bone_block[axis=x]")
    d.set((81, PIT + 1, 90), "minecraft:cobweb")
    d.encounter("spider_nest", (px0 + 1, PIT + 1, pz0 + 5), (px1 - 1, PIT + 4, pz1 - 5), [
        [((px0 + 3, PIT + 1, pz1 - 7), {"entity": "minecraft:spider", "count": 1}),
         ((px1 - 3, PIT + 1, pz0 + 8), {"entity": "minecraft:spider", "count": 1}),
         ((80, PIT + 1, 80), {"entity": "minecraft:spider", "count": 1, "per_extra_player": 1})],
    ], title="The nest wakes", cleared_message="The nest is quiet.", until=d.when(blocks=[(p, "minecraft:air", {}) for p in nest]))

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
        "If he wakes against you, strike his back. He is slow to turn.\n\nAnd if the engine runs hot, mind the "
        "slag gantry. It was never meant to run with anyone underneath.\n\nI am sorry.\n\n- T.H.",
    ])
    d.pots([(gx1 - 1, S, gz0 + 1), (gx1 - 1, S, gz1 - 1), (gx1 - 2, S, gz1 - 1)])
    d.hanging_lantern(44, gy1, 26, chain=2, soul=True)
    for x in (40, 48):
        banner_wall(x, S + 3, gz1 - 1, "north", "black")
    d.set((gx0 + 1, S, gz0 + 1), "minecraft:skeleton_skull")
    d.open_area((43, S, gz0 + 1), (45, S, gz1 - 1), "the way between the locks")
    # Spare Warden parts laid out on benches: an iron arm, a helm, a crate of rivets.
    for x in (gx0 + 2, gx1 - 2):
        d.set((x, S, gz0 + 2), "minecraft:iron_block")
        d.set((x, S, gz0 + 3), "minecraft:anvil[facing=east]")
        d.set((x, S, gz1 - 2), "create:industrial_iron_block")
        d.set((x, S + 1, gz1 - 2), "minecraft:chain[axis=y]")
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
    for (x, z) in ((32, 7), (56, 7), (32, 15), (56, 15)):   # mirrored about the hall's centre (44, 11)
        for y in range(S, by1):
            d.set((x, y, z), "create:andesite_casing" if y in (S, by1 - 1) else ("minecraft:chiseled_tuff" if (y - S) % 5 == 0 else "minecraft:polished_tuff"))
        lz = z + 1 if z < 11 else z - 1     # bracket lanterns face the middle of the hall
        d.set((x, S + 7, lz), bs("minecraft:polished_tuff_slab", type="top"))
        d.set((x, S + 8, lz), "minecraft:soul_lantern[hanging=false]")
    for x in (38, 44, 50):
        d.hanging_lantern(x, by1, 11, chain=5, soul=True)
    d.hanging_lantern(44, by1, 18, chain=6)
    for x in range(bx0 + 1, bx1):
        d.set((x, by1 - 1, 11), bs(BEAM, axis="x"))
    d.scatter((bx0 + 1, S, bz0 + 1), (bx1 - 1, S, bz1 - 1), "minecraft:cobweb", 0.008)
    # The slag gantry: two copper rails across the vault. When the engine runs hot (the Warden at half health)
    # its hoppers load over the hall (a warning clank), drop copper slag in two staggered lines, and the slag
    # is cleared away; again every ten seconds or so. It hits the Warden as readily as anyone.
    GY = by1 - 2
    lines = {8: range(30, 59, 2), 14: range(31, 58, 2)}
    for z in lines:
        for x in range(bx0 + 1, bx1):
            d.set((x, by1 - 1, z), "minecraft:waxed_cut_copper")
    slag = [(x, GY, z) for z, xs in lines.items() for x in xs if d.is_air((x, GY, z))]
    landing = [(x, S, z) for (x, _, z) in slag]
    d.trigger("gantry_load", d.when(flags=["engine_hot"], not_=d.when(flags=["gantry"])), [
        d.act_place([(c, "minecraft:waxed_exposed_copper") for c in slag]),
        d.act_flag("gantry"),
        d.act_sound("minecraft:block.anvil.place", pos=(44, GY, 11), volume=2.5, pitch=0.6),
    ], hold_ticks=140)
    d.trigger("gantry_drop", d.when(flags=["gantry"]), [
        d.act_drop(slag),
        d.act_sound("minecraft:block.chain.break", pos=(44, GY, 11), volume=2.5, pitch=0.5),
    ], hold_ticks=40)
    d.trigger("gantry_clear", d.when(flags=["gantry"]), [
        d.act_place([(c, "minecraft:air") for c in landing]),
        d.act_clear_flag("gantry"),
    ], hold_ticks=100)
    d.open_area((bx0 + 1, S, bz0 + 6), (bx1 - 1, S, bz1 - 1), "the Warden's arena")
    warden = {"entity": "mowziesmobs:ferrous_wroughtnaut", "fallback": "minecraft:vindicator", "count": 1,
              "name": "The Iron Warden", "boss": True}
    seal = [(x, y, gz0) for x in range(43, 46) for y in range(S, S + 4)]
    script = d.boss_script(phases=[(0.5, [d.act_flag("engine_hot"),
                                          d.act_sound("minecraft:block.fire.extinguish", pos=(44, S + 5, bz0 + 3), volume=3.0, pitch=0.5)],
                                    "The Great Engine shudders and runs hot. Overhead, the slag gantry clanks into life.")])
    d.encounter("warden", (bx0 + 1, S, bz0 + 1), (bx1 - 1, by1 - 1, bz1 - 2), [
        [((44, S, 11), warden)],
    ], seal=seal, required=True, boss=True, boss_bar="The Iron Warden", boss_script=script,
        title="The Iron Warden", cleared_message="The Warden falls. The engine coughs and dies. The heart is exposed.")
    d.trigger("engine_cools", d.when(encounter="warden"), [d.act_clear_flag("engine_hot")], repeat=False)

    # Close every gap a player could see the void through (behind grates, alcoves, stair backs).
    d.skin("minecraft:deepslate_tiles")

    # ------------------------------------------------------------------ preview cameras
    d.view("overview", (150, 120, 150), (50, 5, 48), ortho=62, clip_y=F + 5, caption="The whole Hold from above, roofs cut away")
    d.view("entry", (44, S + 1.6, 94), (44, S + 1, 80), fov=75, caption="Arrival in the Entry Hall")
    d.view("entry_back", (44, S + 1.6, 89), (44, S + 1.5, 98), fov=80, caption="Entry Hall back wall: columns frame the shrine")
    d.view("muster", (44, S + 2.5, 84), (44, S, 64), fov=80, caption="The Muster Hall: the Host barracks, bunks, grass rations, weapon racks")
    d.view("muster_side", (50, S + 2, 74), (31, S + 2, 74), fov=80, caption="Muster Hall west wall: alcoves framed evenly")
    d.view("hub", (44, S + 4, 60), (44, S + 1, 40), fov=80, caption="The Gear Court, the hub: every door on a centre line")
    d.view("hub_west", (52, S + 3, 46), (28, S + 2, 46), fov=85, caption="Gear Court west wall: the study door framed, a niche mirroring the corridor door")
    d.view("study", (26, S + 1.6, 46), (9, S + 1, 46), fov=80, caption="Tobin's Study: the winch over the barred alcove, one cog missing on the left")
    d.view("winch", (13, S + 2, 46), (9, S + 3, 46), fov=80, caption="The winch's gear train: the bare axle mount, second from the bars")
    d.view("study_room", (10, S + 3, 52), (26, S, 39), fov=85, caption="Tobin's Study from the winch: reading stacks, the desk, the drafting corner")
    d.view("yard", (62, S + 3, 39), (94, S + 3, 47), fov=80, caption="The Counterweight Yard: the drawbridge stands on end, both leaves raised")
    d.view("cage", (66.5, S + 3.5, 55.5), (63, F - 1, 51.5), fov=80, caption="The counterweight cage by the near edge, its empty hook hanging over it; the kennel is behind")
    d.view("kennel", (66, S + 1.6, 44), (62, S, 36), fov=75, caption="The old kennel in the yard's north-west corner")
    d.view("corridor", (61.5, S + 1.6, 59.5), (71, S + 1, 60), fov=75, caption="The dark corridor to the Gear Pit")
    d.view("pit", (70, S + 2, pz0 + 2), (82, F - 2, 88), fov=80, caption="The Gear Pit: the nest below, the old pillar route to Tobin's catwalk")
    d.view("nest", (64, PIT + 3, 80), (71, PIT + 0.5, 88), fov=80, caption="The nest on the pit floor: web-grown spawners and Tobin's stolen toolbox")
    d.view("gate", (44, S + 1.6, 29), (44, S + 1, 22), fov=80, caption="The Warden's Gate: two Rift Locks, spare Warden parts on the benches")
    d.view("boss", (44, S + 3, 20.5), (44, S + 2, 2), fov=85, caption="The Engine Hall: the Iron Warden's arena under the slag gantry")
    d.view("gantry", (44, S + 1.6, 19), (44, by1 - 1, 11), fov=90, caption="Looking up at the slag gantry's two copper rails")
    d.view("cubby", (44, S + 1.6, 94), (44, S + 1.5, 98), fov=80, caption="Entry Hall shrine: strike the cog and the panel under it opens on Tobin's cubby")
    return d
