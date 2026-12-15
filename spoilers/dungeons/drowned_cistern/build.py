"""The Drowned Cistern: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A cistern-shard of Vael: a great vaulted reservoir that once fed a city. Hessa the sluice keeper and her
hapless assistant Pell are long gone; the drowned of the Hollow keep it now. Sea lanterns glow under the water.

Size S. Route: Keeper's Landing (arrival) -> the Great Cistern: towpaths either side of a deep channel (fight,
seals the way back). The only way on is the canal lock in the north wall:
  The lock   strike the INFLOW valve: the gate slams shut behind you and the lock fills; swim up to the
             top ledge. OUTFLOW drains it and opens the gate again. The lock draws from the channel, so it
             won't fill while the channel is dry. At the top: the CHANNEL DRAIN wheel and the Rift Lock door.
  The drain  the wheel empties the channel, level by level. With the water gone the two store grates at the
             bottom of the channel walls swing open (west: the Rift Key; east: a chest). Two drowned asleep
             in the silt wake up. After about 55 s the channel refills on its own, bottom first: get out.
  Then       ride the lock up again, open the Rift Lock with the key -> the Pump Chamber.
  The Tide Captain (drowned boss): can't be hurt while the sump is full (regenerates, calls drowned). The
             two sump valves on the far west and east walls must be thrown within two seconds of each other
             (two players, or one with a bow: shoot one, strike the other); the sump drains for 15 s and the
             Captain is exposed. Halfway down it starts blinking between the intake pools.
Secrets: the keeper's nap spot, a dive away through a tunnel at the bottom of the channel's south end
("Mind the deep end."); the high alcove in the lock, reachable only while the lock is full.
Hints: Hessa's log (gate first; stores below where no one can walk; the channel comes back on its own;
the Captain minds the water gone), the pump watch roster (both valves together; Hessa does it alone with
her bow), Hessa's note in the nap spot (flavour).
"""

F = 7           # floor level: blocks at y=F, players stand at y=S
S = F + 1
CX = 30         # the cistern's centre line (x)


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Drowned Cistern", seed=1213)
    d.spec.update({
        "id": "loot/drowned_cistern",
        "intro_title": "The Drowned Cistern",
        "intro_subtitle": "Mind the deep end.",
        "completion_title": "The cistern drains quiet",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 3,
        "min_tier": 0,
        "size": "S",
    })
    # Everything moves 14 blocks south so the pump chamber can sit north of z=0 in these numbers.
    d.set_offset(0, 0, 14)
    LOOT = "incursions:chests/loot/drowned_cistern"
    RELIQUARY = "incursions:chests/loot/drowned_cistern_reliquary"

    WALL = Mix(("minecraft:prismarine_bricks", 8), ("minecraft:prismarine", 2))
    BASE = "minecraft:dark_prismarine"
    FLOOR = Mix(("minecraft:polished_diorite", 3), ("minecraft:calcite", 2), ("minecraft:diorite", 1))
    BORDER = "minecraft:dark_prismarine"
    CEIL = Mix(("minecraft:prismarine_bricks", 6), ("minecraft:prismarine", 1))
    TRIM = "minecraft:dark_prismarine"
    STAIR = "minecraft:prismarine_brick_stairs"
    BED = Mix(("minecraft:prismarine_bricks", 4), ("minecraft:dark_prismarine", 2), ("minecraft:sand", 1), ("minecraft:gravel", 1))
    GRATE = "minecraft:waxed_copper_grate"
    WATER = "minecraft:water"
    AIR = "minecraft:air"

    def drowned(n=1, extra=0, **kw):
        return {"entity": "minecraft:drowned", "count": n, "per_extra_player": extra, **kw}

    # ------------------------------------------------------------------ brushes
    def floor_pattern(x0, z0, x1, z1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                d.set((x, F, z), BORDER if x in (x0, x1) or z in (z0, z1) else FLOOR)

    def wall_pillar(x, z, y0, y1):
        for y in range(y0, y1):
            d.set((x, y, z), "minecraft:dark_prismarine" if (y - y0) % 5 else "minecraft:sea_lantern")
        d.set((x, y0, z), "minecraft:dark_prismarine")
        d.set((x, y1 - 1, z), "minecraft:dark_prismarine")

    def wall_columns(x0, z0, x1, z1, y1, step=6, walls="nsew"):
        return d.wall_columns((x0, F, z0), (x1, F, z1), S, y1, wall_pillar, step=step, walls=walls)

    def kelp(x, z, y_bottom, y_top):
        for y in range(y_bottom, y_top):
            d.set((x, y, z), "minecraft:kelp_plant")
        d.set((x, y_top, z), "minecraft:kelp[age=25]")

    def doorway_cells(a, b):
        (x0, y0, z0), (x1, y1, z1) = a, b
        return [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1) if d.is_air((x, y, z))]

    def wet(p):
        b = d.get(p)
        return b.startswith(("minecraft:water", "minecraft:kelp", "minecraft:seagrass"))

    def crate(x, z, facing):
        """A keeper's crate: spruce planks under a trapdoor lid."""
        d.set((x, S, z), "minecraft:spruce_planks")
        d.set((x, S + 1, z), bs("minecraft:spruce_trapdoor", facing=facing, half="bottom", open="false"))

    def kelp_rack(x, z):
        d.set((x, S, z), "minecraft:dried_kelp_block")
        d.set((x, S + 1, z), "minecraft:dried_kelp_block")

    # ================================================================== 0. The keeper's nap spot (secret)
    # Under the landing floor, reached by a one-high tunnel at the bottom of the channel's south end, coming
    # up through a hole in the floor. Built first: the landing's floor is its ceiling.
    gx0, gz0, gx1, gz1 = CX - 4, 67, CX + 4, 72
    d.room((gx0, F - 3, gz0), (gx1, F, gz1), WALL, floor=BASE, ceiling=CEIL)
    tunnel = [(CX, F - 4, z) for z in range(64, 69)] + [(CX, F - 3, 68)]
    for x in range(CX - 1, CX + 2):
        for y in range(F - 5, F - 2):
            for z in range(64, 69):
                if d.is_air((x, y, z)) or z < gz0 or y < F - 3:
                    d.set((x, y, z), BASE)
    for c in tunnel:
        d.set(c, WATER)
    d.set((CX - 1, F - 4, 63), "minecraft:glow_lichen[south=true]")      # a faint glow at the tunnel mouth
    d.set((CX + 1, F - 4, 63), "minecraft:glow_lichen[south=true]")
    d.chest((CX + 3, F - 2, 70), "west", loot_table=RELIQUARY)
    d.set((CX + 3, F - 2, 71), "minecraft:barrel[facing=up]")
    for x in range(CX - 3, CX):                                          # a bedroll and a pillow of kelp
        d.set((x, F - 2, 71), "minecraft:light_blue_carpet")
    d.set((CX - 3, F - 2, 70), "minecraft:dried_kelp_block")
    d.set((CX - 3, F - 2, 68), "minecraft:lantern")
    d.set((CX + 3, F - 2, 68), "minecraft:lantern")
    d.lectern((CX + 1, F - 2, 71), "north", "Hessa's Note", [
        "If you're reading this you found my nap spot, which means you can hold your breath longer than Pell.",
        "Tell him about it and you're on valve duty for life.\n\n- H.",
    ], author="Hessa, sluice keeper")
    d.secret("nap_spot", (CX - 3, F - 2, 68), (CX + 3, F - 1, 71), message="Hessa's nap spot. She was never 'checking the outflow'.")

    # ================================================================== 1. Keeper's Landing (arrival)
    ex0, ez0, ex1, ez1, ey1 = CX - 6, 66, CX + 6, 76, F + 7
    d.room((ex0, F, ez0), (ex1, ey1, ez1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(ex0 + 1, ez0 + 1, ex1 - 1, ez1 - 1)
    d.arch(CX - 1, S, ez0, 3, 4, "x", STAIR)
    d.opening((CX - 1, S, ez1), (CX + 1, S + 2, ez1), "keeper's niche", reserve=False)
    wall_columns(ex0, ez0, ex1, ez1, ey1, step=4)
    # The keeper's niche: a dry basin under a copper spout.
    d.set((CX, S, ez1 - 1), "minecraft:cauldron")
    d.set((CX, S + 2, ez1 - 1), "minecraft:lightning_rod[facing=down]")
    d.set((CX - 1, S, ez1 - 1), "minecraft:barrel[facing=up]")
    d.set((CX + 1, S, ez1 - 1), "minecraft:barrel[facing=up]")
    d.set_entry((CX, S, 72))
    d.open_area((CX - 1, S, ez0 + 1), (CX + 1, S, ez1 - 2), "the way from the arrival to the cistern")
    d.lectern((CX - 3, S, 71), "east", "Sluice Keeper's Log", [
        "Day 212. Pell flooded the towpath again. Third time this month.\n\n\"Gate first, Pell,\" I tell him. "
        "\"A lock can't hold water with its mouth open.\"",
        "Ran the drain to get at the stores. The good stores we keep down below, where no thief can walk to them.\n\n"
        "Channel came back on its own, same as always. Pell nearly had to swim for it.",
        "The Captain's lot have the pump chamber now. They don't mind the water.\n\nI'd wager they'd mind it gone.",
    ], author="Hessa, sluice keeper")
    # The keeper's office: a desk of crates and kelp racks down the west side, stores down the east.
    crate(ex0 + 1, 68, "east")
    crate(ex0 + 1, 69, "east")
    d.set((ex0 + 2, S, 68), "minecraft:barrel[facing=up]")
    kelp_rack(ex0 + 2, 74)
    d.set((ex0 + 1, S, 74), "minecraft:barrel[facing=east]")
    d.set((CX - 3, S, 73), bs("minecraft:spruce_stairs", facing="west"))     # the keeper's stool at the lectern
    kelp_rack(ex1 - 2, 68)
    d.set((ex1 - 1, S, 68), "minecraft:barrel[facing=west]")
    crate(ex1 - 1, 71, "west")
    crate(ex1 - 1, 72, "west")
    d.set((ex1 - 2, S, 71), "minecraft:water_cauldron[level=3]")
    d.set((CX + 3, S, 74), "minecraft:barrel[facing=up]")
    d.set((CX + 3, S + 1, 74), "minecraft:lantern")
    d.hanging_lantern(CX, ey1, 70, chain=2)
    d.pots([(ex0 + 1, S, ez1 - 1), (ex0 + 2, S, ez1 - 1), (ex1 - 1, S, ez1 - 1), (ex1 - 2, S, ez1 - 1)])

    # ================================================================== 2. The Great Cistern
    hx0, hz0, hx1, hz1, hy1 = CX - 13, 20, CX + 13, ez0, F + 13
    HZ = (hz0 + hz1) // 2          # 43: the hall's centre line (z)
    d.room((hx0, F, hz0), (hx1, hy1, hz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(hx0 + 1, hz0 + 1, hx1 - 1, hz1 - 1)
    d.arch(CX - 1, S, ez0, 3, 4, "x", STAIR)                            # re-cut the arrival door
    d.opening((CX - 1, S, hz0), (CX + 1, S + 2, hz0), "lock gate")
    for x in (hx0, hx1):                                               # chest alcoves, mirrored
        d.opening((x, S, HZ - 1), (x, S + 2, HZ + 1), "chest alcove", reserve=False)
    cols = wall_columns(hx0, hz0, hx1, hz1, hy1, step=6, walls="we")
    # Great arches: dark prismarine ribs across the vault at every pair of wall columns.
    for z in sorted(set(cols["w"]) & set(cols["e"])):
        for x in range(hx0 + 2, hx1 - 1):
            d.set((x, hy1 - 1, z), "minecraft:dark_prismarine")
        d.set((hx0 + 2, hy1 - 2, z), bs(STAIR, facing="west", half="top"))
        d.set((hx1 - 2, hy1 - 2, z), bs(STAIR, facing="east", half="top"))
    for z in range(hz0 + 4, hz1 - 2, 6):
        for x in (CX - 6, CX, CX + 6):
            d.set((x, hy1, z), "minecraft:sea_lantern")
    # The channel: 11 wide, five deep, its bed lit by sea lanterns.
    c0, c1, cz0, cz1 = CX - 5, CX + 5, hz0 + 3, hz1 - 3
    for x in range(c0 - 1, c1 + 2):
        for z in range(cz0 - 1, cz1 + 2):
            edge = x in (c0 - 1, c1 + 1) or z in (cz0 - 1, cz1 + 1)
            for y in range(F - 5, F + 1):
                if (x, y, z) in tunnel:
                    continue
                if edge:
                    d.set((x, y, z), BASE if y < F else BORDER)
                elif y == F - 5:
                    d.set((x, y, z), "minecraft:sea_lantern" if (x - CX) % 5 == 0 and (z - cz0) % 5 == 2 else BED)
                    if (x, y - 1, z) not in tunnel:
                        d.set((x, y - 1, z), BASE)   # under the bed: its sand and gravel would fall out of the floor
                else:
                    d.set((x, y, z), WATER)
    # Three islands (the old sluice wheels, long seized) and stepping stones out to them from both towpaths.
    islands = (HZ - 12, HZ, HZ + 12)
    for iz in islands:
        for x in range(CX - 1, CX + 2):
            for z in range(iz - 1, iz + 2):
                for y in range(F - 4, F + 1):
                    d.set((x, y, z), "minecraft:dark_prismarine" if y < F else "minecraft:prismarine_bricks")
        d.set((CX, S, iz), "minecraft:dark_prismarine")
        d.set((CX, S + 1, iz), "minecraft:waxed_oxidized_copper")
        d.set((CX, S + 2, iz), "minecraft:lightning_rod[facing=up]")
        d.pot((CX - 1, S, iz - 1))
        d.pot((CX + 1, S, iz + 1))
        for sx in (CX - 4, CX + 4):
            for y in range(F - 4, F + 1):
                d.set((sx, y, iz), "minecraft:dark_prismarine" if y < F else "minecraft:prismarine_bricks")
            d.reserve((sx, S, iz), (sx, S + 1, iz), f"head room over the stepping stone at {sx},{iz}")
    # Ladders down the channel walls (for when it's dry), mirrored.
    LZ = HZ + 3
    for x, facing in ((c0, "east"), (c1, "west")):
        for y in range(F - 4, F + 1):
            d.set((x, y, LZ), f"minecraft:ladder[facing={facing},waterlogged=false]")
    # The stores: two rooms under the towpaths, behind copper grates at the bottom of the channel walls.
    SZ = HZ + 7
    stores = []
    for side, (rx0, rx1, wx, inward) in {"west": (c0 - 7, c0 - 1, c0 - 1, -1), "east": (c1 + 1, c1 + 7, c1 + 1, 1)}.items():
        d.room((rx0, F - 5, SZ - 2), (rx1, F - 1, SZ + 2), WALL, floor=BASE, ceiling=CEIL)
        door = [(wx, F - 4, SZ), (wx, F - 3, SZ)]
        for c in door:
            d.set(c, GRATE)
        stores += door
        back = wx + inward * 5
        d.set((wx + inward * 3, F - 1, SZ), "minecraft:sea_lantern")
        facing = "east" if inward < 0 else "west"
        if side == "west":
            d.chest((back, F - 4, SZ), facing, items=[{"slot": 13, "id": "incursions:rift_key"}])
            d.chest((back, F - 4, SZ - 1), facing, loot_table=LOOT)
        else:
            d.chest((back, F - 4, SZ), facing, loot_table=LOOT)
            d.set((back, F - 4, SZ - 1), "minecraft:barrel[facing=up]")
        d.set((back, F - 4, SZ + 1), "minecraft:barrel[facing=up]")
        d.set((back, F - 3, SZ + 1), "minecraft:barrel[facing=up]")
        d.set((back - inward, F - 4, SZ + 1), "minecraft:dried_kelp_block")
        d.pot((back - inward, F - 4, SZ - 1))
    # Kelp and sea grass in the channel, clear of the stones, ladders, store doors and the tunnel mouth.
    for _ in range(40):
        x, z = d.rng.randint(c0, c1), d.rng.randint(cz0, cz1)
        if abs(x - CX) in (3, 4, 5) and all(abs(z - iz) > 1 for iz in islands) and abs(z - LZ) > 1 and abs(z - SZ) > 1 \
                and d.get((x, F - 4, z)) == WATER:
            if d.rng.random() < 0.5:
                kelp(x, z, F - 4, F - 4 + d.rng.randint(1, 3))
            else:
                d.set((x, F - 4, z), "minecraft:seagrass")
    channel = [(x, y, z) for y in range(F - 4, F + 1) for x in range(c0, c1 + 1) for z in range(cz0, cz1 + 1) if wet((x, y, z))]
    channel += tunnel
    # A low prismarine railing along both channel edges, open at the stones and the ladders, posts at its ends
    # and every four blocks.
    gaps = set(islands) | {LZ}
    for ex in (c0 - 1, c1 + 1):
        for z in range(cz0, cz1 + 1):
            if z in gaps:
                continue
            north = "none" if z - 1 in gaps or z == cz0 else "low"
            south = "none" if z + 1 in gaps or z == cz1 else "low"
            up = "true" if "none" in (north, south) or (z - cz0) % 4 == 0 else "false"
            d.set((ex, S, z), f"minecraft:prismarine_wall[north={north},south={south},up={up},east=none,west=none]")
    # Towpath dressing: crates, kelp racks, barrels and nets along the outer walls, leaving the towpath clear.
    d.open_area((c0 - 4, S, hz0 + 1), (c0 - 2, S, hz1 - 1), "the west towpath")
    d.open_area((c1 + 2, S, hz0 + 1), (c1 + 4, S, hz1 - 1), "the east towpath")
    d.open_area((hx0 + 1, S, hz0 + 1), (hx1 - 1, S, cz0 - 1), "the north quay")
    d.open_area((hx0 + 1, S, cz1 + 1), (hx1 - 1, S, hz1 - 1), "the south quay")
    props = [(hz0 + 4, "crate"), (hz0 + 7, "rack"), (hz0 + 10, "barrels"), (hz0 + 13, "crate"), (hz0 + 16, "cauldron"),
             (hz0 + 19, "barrels"), (HZ + 4, "rack"), (HZ + 7, "crate"), (HZ + 10, "barrels"), (HZ + 13, "rack"),
             (HZ + 16, "crate"), (HZ + 19, "barrels")]
    for wx, inward, facing in ((hx0 + 1, 1, "east"), (hx1 - 1, -1, "west")):
        for z, kind in props:
            x2 = wx + inward
            if kind == "crate":
                crate(wx, z, facing)
                crate(x2, z, facing)
            elif kind == "rack":
                kelp_rack(wx, z)
                d.set((x2, S, z), "minecraft:dried_kelp_block")
            elif kind == "barrels":
                d.set((wx, S, z), "minecraft:barrel[facing=up]")
                d.set((wx, S + 1, z), "minecraft:barrel[facing=up]")
                d.set((x2, S, z), f"minecraft:barrel[facing={facing}]")
            else:
                d.set((wx, S, z), "minecraft:water_cauldron[level=3]")
                d.set((x2, S, z), "minecraft:barrel[facing=up]")
    d.pots([(hx0 + 1, S, hz0 + 1), (hx0 + 2, S, hz0 + 1), (hx0 + 1, S, hz0 + 2),
            (hx1 - 1, S, hz0 + 1), (hx1 - 2, S, hz0 + 1), (hx1 - 1, S, hz0 + 2),
            (hx0 + 1, S, hz1 - 1), (hx1 - 1, S, hz1 - 1)])
    # Chest alcoves in the side walls.
    for x, dx, facing in ((hx0, -1, "east"), (hx1, 1, "west")):
        d.room((x + dx * 4 if dx < 0 else x, F, HZ - 2), (x if dx < 0 else x + 4, F + 5, HZ + 2), WALL, floor=FLOOR, ceiling=CEIL)
        d.clear((x, S, HZ - 1), (x, S + 2, HZ + 1))
        d.chest((x + dx * 2, S, HZ), facing, loot_table=LOOT)
        d.set((x + dx * 2, S, HZ - 1), "minecraft:barrel[facing=up]")
        d.set((x + dx * 2, S, HZ + 1), "minecraft:barrel[facing=up]")
        d.set((x, S + 3, HZ), "minecraft:sea_lantern")
    d.encounter("cistern", (hx0 + 1, F - 4, hz0 + 1), (hx1 - 1, hy1 - 1, hz1 - 5), [
        [((CX - 2, F - 3, HZ + 6), drowned()), ((CX + 2, F - 3, HZ - 6), drowned(1, 1)), ((hx0 + 3, S, hz0 + 3), drowned())],
        [((hx1 - 3, S, hz0 + 3), {"entity": "minecraft:stray", "count": 1}),
         ((CX, F - 3, HZ + 6), {"entity": "minecraft:guardian", "count": 1}),
         ((CX + 2, F - 3, HZ + 18), drowned(1, 1))],
    ], seal=doorway_cells((CX - 1, S, ez0), (CX + 1, S + 3, ez0)),
        title="Something stirs in the water", cleared_message="The water goes still.")

    # ================================================================== 3. The canal lock (north wall)
    lx0, lz0, lx1, lz1, ly1 = CX - 3, 12, CX + 3, hz0, F + 10
    d.room((lx0, F, lz0), (lx1, ly1, lz1), WALL, floor=FLOOR, ceiling=CEIL)
    gate_cells = [(x, y, hz0) for x in range(CX - 1, CX + 2) for y in range(S, S + 3)]
    for c in gate_cells:
        d.set(c, AIR)
    for y in range(S, S + 4):                                           # copper jambs and lintel
        d.set((CX - 2, y, hz0), "minecraft:waxed_cut_copper")
        d.set((CX + 2, y, hz0), "minecraft:waxed_cut_copper")
    for x in range(CX - 1, CX + 2):
        d.set((x, S + 3, hz0), "minecraft:waxed_cut_copper")
    d.sign((CX, S + 4, hz0 + 1), "south", ["CANAL LOCK", "", "keep clear", "of the gate"], wood="mangrove")
    # The top ledge: a dark prismarine landing at the north end, seven up. The water never reaches its top.
    for x in range(lx0 + 1, lx1):
        for z in (lz0 + 1, lz0 + 2):
            for y in range(S, S + 7):
                d.set((x, y, z), BASE)
    for x in range(lx0 + 1, lx1):
        d.set((x, S + 6, lz0 + 3), bs("minecraft:dark_prismarine_slab", type="top"))   # its lip
    d.set((lx0 + 1, S + 6, lz0 + 3), bs("minecraft:dark_prismarine_slab", type="top"))
    # The valves: copper bulbs set in the side walls, pipes running up from them.
    inflow, outflow = (lx0, S + 1, 17), (lx1, S + 1, 17)
    d.set(inflow, "minecraft:waxed_copper_bulb[lit=false,powered=false]")
    d.set(outflow, "minecraft:waxed_oxidized_copper_bulb[lit=false,powered=false]")
    for (vx, _, vz), name, facing in ((inflow, "INFLOW", "east"), (outflow, "OUTFLOW", "west")):
        for y in range(S + 3, ly1):
            d.set((vx, y, vz), GRATE if y % 2 else "minecraft:waxed_cut_copper")
        d.sign((vx + (1 if facing == "east" else -1), S + 2, vz), facing, ["", name, ""], wood="mangrove")
    # The channel drain wheel on the ledge, beside the Rift Lock door into the pump chamber.
    wheel = (lx0 + 1, S + 7, lz0 + 2)
    wheel_off = "minecraft:lever[face=wall,facing=east,powered=false]"
    d.set(wheel, wheel_off)
    d.sign((lx0 + 1, S + 8, lz0 + 2), "east", ["CHANNEL", "DRAIN"], wood="mangrove")
    d.set((lx1 - 1, S + 7, lz0 + 2), "minecraft:barrel[facing=up]")
    # Secret: a high alcove in the east wall, a dark mouth five up that only the water can take you to.
    # The west wall answers it with a barred niche (a sea lantern behind bars), so the lock stays symmetric.
    d.room((lx1, S + 4, 15), (lx1 + 4, S + 7, 19), WALL, floor=BASE, ceiling=CEIL)
    d.clear((lx1, S + 5, 17), (lx1, S + 6, 17))
    d.chest((lx1 + 3, S + 5, 17), "west", loot_table=RELIQUARY)
    d.set((lx1 + 3, S + 5, 16), "minecraft:sea_pickle[pickles=3,waterlogged=false]")
    d.set((lx1 + 2, S + 7, 17), "minecraft:sea_lantern")
    d.secret("high_alcove", (lx1 + 1, S + 5, 16), (lx1 + 3, S + 6, 18), message="A smuggler's shelf, high and dry. Well, high.")
    for y in (S + 5, S + 6):
        d.set((lx0, y, 17), "minecraft:iron_bars")
        d.set((lx0 - 1, y, 17), "minecraft:sea_lantern")
    lock_water = [(x, y, z) for y in range(S, S + 7) for x in range(lx0 + 1, lx1) for z in range(lz0 + 3, lz1)
                  if d.is_air((x, y, z))]
    d.open_area((lx0 + 1, S, lz0 + 3), (lx1 - 1, S, lz1 - 1), "the lock floor: it floods")

    # ---- the lock's workings
    def flag(f):
        return d.when(flags=[f])

    busy = d.when(any=[flag("drained"), flag("refilling")])
    d.trigger("lock_in", d.when(touched=[(inflow, 10)], not_=d.when(any=[flag("lock_full"), flag("drained"), flag("refilling")])), [
        d.act_place([(c, GRATE) for c in gate_cells]),
        d.act_flag("lock_full"),
        d.act_sound("minecraft:block.iron_door.close", pos=(CX, S + 1, hz0), volume=2.0, pitch=0.6),
        d.act_sound("minecraft:block.water.ambient", pos=(CX, S + 6, 16), volume=2.0, pitch=0.8),
    ], message="The lock gate slams shut. Water pours in from above.")
    d.trigger("lock_dry", d.when(touched=[(inflow, 10)], all=[busy], not_=flag("lock_full")), [
        d.act_sound("minecraft:block.pointed_dripstone.drip_water", pos=(CX, S + 6, 16), volume=2.0),
    ], message="The inflow coughs up a trickle and nothing more. Its water comes from the channel.", cooldown_ticks=60)
    for k in range(7):
        d.trigger(f"lock_fill_{k}", flag("lock_full"),
                  [d.act_place([(c, WATER) for c in lock_water if c[1] == S + k])], hold_ticks=30 + 25 * k)
    d.trigger("lock_out", d.when(touched=[(outflow, 10)], flags=["lock_full"]), [
        d.act_clear_flag("lock_full"),
        d.act_sound("minecraft:block.bubble_column.whirlpool_inside", pos=(CX, S + 1, 17), volume=2.0, pitch=0.7),
    ], message="The lock drains with a long gurgle.")
    not_full = d.when(not_=flag("lock_full"))
    for k in range(7):
        d.trigger(f"lock_drain_{k}", not_full,
                  [d.act_place([(c, AIR) for c in lock_water if c[1] == S + k])], hold_ticks=10 * (6 - k))
    d.trigger("lock_gate_open", not_full, [d.act_place([(c, AIR) for c in gate_cells])], hold_ticks=80)

    # ---- the channel drain: a wheel at the top of the lock empties the channel; it comes back on its own
    wheel_on = d.when(blocks=[(wheel, "minecraft:lever", {"powered": "true"})])
    d.trigger("drain", d.when(all=[wheel_on], not_=busy), [
        d.act_flag("drained"),
        d.act_place([(wheel, wheel_off)]),
        d.act_sound("minecraft:block.grindstone.use", pos=wheel, volume=2.0, pitch=0.5),
        d.act_sound("minecraft:block.bubble_column.whirlpool_inside", pos=(CX, F - 2, HZ), volume=3.0, pitch=0.6),
    ], message="Far below, something huge unplugs. The channel begins to drain.")
    d.trigger("drain_busy", d.when(all=[wheel_on, busy]), [d.act_place([(wheel, wheel_off)])],
              message="The wheel won't turn: the channel is still working.")
    for k, y in enumerate(range(F, F - 5, -1)):
        d.trigger(f"drain_{y}", flag("drained"), [d.act_place([(c, AIR) for c in channel if c[1] == y])],
                  hold_ticks=15 * k)
    d.gate("stores", [(c, AIR) for c in stores], flag("drained"), hold_ticks=80,
           message="With the water gone, the store grates at the bottom of the channel swing open.")
    d.trigger("silt", flag("drained"), [
        d.act_spawn([((CX - 3, F - 4, HZ - 6), drowned()), ((CX + 3, F - 4, HZ + 9), drowned())]),
    ], repeat=False, hold_ticks=100, message="Two drowned were sleeping in the silt.")
    d.trigger("refill_warn", flag("drained"), [
        d.act_sound("minecraft:block.iron_door.open", pos=(CX, F - 2, cz1), volume=3.0, pitch=0.5),
    ], hold_ticks=800, message="Somewhere upstream, a sluice groans.")
    d.trigger("refill", flag("drained"), [
        d.act_clear_flag("drained"), d.act_flag("refilling"),
        d.act_sound("minecraft:block.water.ambient", pos=(CX, F - 2, HZ), volume=3.0, pitch=0.6),
    ], hold_ticks=1100, message="Water roars in through the inlets: the channel is refilling!")
    for k, y in enumerate(range(F - 4, F + 1)):
        last = y == F
        d.trigger(f"refill_{y}", flag("refilling"),
                  [d.act_place([(c, WATER) for c in channel if c[1] == y])] + ([d.act_clear_flag("refilling")] if last else []),
                  hold_ticks=30 * k)

    # ================================================================== 4. The Pump Chamber (boss)
    px0, pz0, px1, pz1, py1 = CX - 12, -12, CX + 12, lz0, F + 12
    d.room((px0, F, pz0), (px1, py1, pz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(px0 + 1, pz0 + 1, px1 - 1, pz1 - 1)
    door = [(x, y, lz0) for x in range(CX - 1, CX + 2) for y in (S + 7, S + 8)]
    for c in door:
        d.set(c, "incursions:rift_lock")
    for y in range(S + 7, S + 9):
        d.set((CX - 2, y, lz0), "minecraft:dark_prismarine")
        d.set((CX + 2, y, lz0), "minecraft:dark_prismarine")
    d.opening((CX - 2, S, pz0), (CX + 2, S + 5, pz0), "great pump", reserve=False)
    VZ = 0                                                              # the sump valves' line
    for x in (px0, px1):
        d.opening((x, S, VZ - 1), (x, S + 2, VZ + 1), "sump valve", reserve=False, axis="z")
    wall_columns(px0, pz0, px1, pz1, py1, step=5, walls="new")
    # The gallery along the south wall: you come through the Rift Lock onto it, seven up, and take the stairs
    # down either side.
    for x in range(CX - 4, CX + 5):
        for z in range(pz1 - 3, pz1):
            d.set((x, S + 6, z), BASE)
        d.set((x, S + 7, pz1 - 3), "minecraft:prismarine_wall")
    for x in (CX - 4, CX + 4):
        for y in range(S, S + 6):
            d.set((x, y, pz1 - 3), "minecraft:dark_prismarine")
    for sx in (-1, 1):
        for i in range(6):
            x, y = CX + sx * (5 + i), S + 5 - i
            for z in (pz1 - 2, pz1 - 1):
                d.set((x, y, z), bs("minecraft:dark_prismarine_stairs", facing="east" if sx < 0 else "west"))
                for yy in range(S, y):
                    d.set((x, yy, z), BASE)
        d.set((CX + sx * 5, S + 6, pz1 - 3), "minecraft:prismarine_wall")
    d.reserve((CX - 3, S + 7, pz1 - 2), (CX + 3, S + 8, pz1 - 1), "the gallery walk")
    d.lectern((CX + 2, S + 7, pz1 - 1), "north", "Pump Watch Roster", [
        "VALVE DUTY\nTwo to a shift.\n\nThe sump only drains if both valves are thrown together, and they're a "
        "whole chamber apart. Whoever built this never had to work it.",
        "Hessa does the valves alone. Nobody's seen how. She just takes her bow on shift.\n\nPell is not to "
        "take his bow on shift.",
    ], author="The pump watch")
    # The great pump against the north wall: a copper housing with the heart in its intake.
    for x in range(CX - 2, CX + 3):
        for y in range(S, S + 6):
            d.set((x, y, pz0 + 1), "minecraft:waxed_copper_block" if x in (CX - 2, CX + 2) or y == S + 5 else "minecraft:waxed_exposed_copper")
    for x in range(CX - 1, CX + 2):
        d.set((x, S + 5, pz0 + 2), bs("minecraft:waxed_cut_copper_stairs", facing="north", half="top"))
    for x in range(CX - 1, CX + 2):
        for y in range(S + 1, S + 4):
            d.set((x, y, pz0 + 1), AIR)
            d.set((x, y, pz0), GRATE)
    for x in range(CX - 2, CX + 3):
        d.set((x, S, pz0 + 2), "minecraft:dark_prismarine")
        d.set((x, S, pz0 + 3), bs("minecraft:dark_prismarine_stairs", facing="north"))
    d.set_heart((CX, S + 1, pz0 + 1))
    d.set((CX - 1, S + 1, pz0 + 1), "minecraft:sea_pickle[pickles=4,waterlogged=false]")
    d.set((CX + 1, S + 1, pz0 + 1), "minecraft:sea_pickle[pickles=4,waterlogged=false]")
    for x in (CX - 2, CX + 2):
        for y in range(S + 6, py1):
            d.set((x, y, pz0 + 1), GRATE if y % 3 else "minecraft:waxed_cut_copper")
    # The sump: a wide basin in the middle of the floor, and two intake pools behind it, lit from below.
    sump = []
    for x in range(CX - 4, CX + 5):
        for z in range(VZ - 4, VZ + 5):
            if abs(x - CX) == 4 or abs(z - VZ) == 4:
                d.set((x, F, z), "minecraft:dark_prismarine")
            else:
                d.set((x, F - 1, z), "minecraft:sea_lantern" if (x - CX) % 3 == 0 and (z - VZ) % 3 == 0 else "minecraft:prismarine_bricks")
                d.set((x, F, z), WATER)
                sump.append((x, F, z))
    pools = []
    for sx in (-1, 1):
        pcx, pcz = CX + sx * 7, pz0 + 8
        for x in range(pcx - 1, pcx + 2):
            for z in range(pcz - 1, pcz + 2):
                d.set((x, F - 1, z), "minecraft:sea_lantern" if (x, z) == (pcx, pcz) else "minecraft:prismarine_bricks")
                d.set((x, F, z), WATER)
                sump.append((x, F, z))
        for x in range(pcx - 2, pcx + 3):
            for z in range(pcz - 2, pcz + 3):
                if abs(x - pcx) == 2 or abs(z - pcz) == 2:
                    d.set((x, F, z), "minecraft:dark_prismarine")
        pools.append((pcx, S, pcz))
    # The sump valves: copper bulbs in the far west and east walls, pipes up to the vault and across it.
    valves = [(px0 + 1, S + 1, VZ), (px1 - 1, S + 1, VZ)]
    for (vx, vy, vz), facing in zip(valves, ("east", "west")):
        d.set((vx, S, vz), "minecraft:dark_prismarine")
        d.set((vx, vy, vz), "minecraft:waxed_weathered_copper_bulb[lit=false,powered=false]")
        d.sign((vx, S + 2, vz), facing, ["", "SUMP VALVE", ""], wood="mangrove")
        for y in range(S + 3, py1):
            d.set((vx, y, vz), GRATE if y % 2 else "minecraft:waxed_cut_copper")
    for x in range(px0 + 2, px1 - 1):
        d.set((x, py1 - 1, VZ), GRATE if x % 2 else "minecraft:waxed_cut_copper")
    for y in range(F + 6, py1 - 1):
        d.set((CX, y, VZ), GRATE if y % 2 else "minecraft:waxed_cut_copper")
    d.set((CX, F + 5, VZ), "minecraft:lightning_rod[facing=down]")       # the sump's spout
    d.trigger("sump_drain", d.when(touched=[(valves[0], 40), (valves[1], 40)], not_=flag("sump_drained")), [
        d.act_flag("sump_drained"),
        d.act_place([(c, AIR) for c in sump]),
        d.act_sound("minecraft:block.bubble_column.whirlpool_inside", pos=(CX, F, VZ), volume=3.0, pitch=0.6),
    ])
    d.trigger("sump_refill", flag("sump_drained"), [
        d.act_place([(c, WATER) for c in sump]),
        d.act_clear_flag("sump_drained"),
        d.act_sound("minecraft:block.water.ambient", pos=(CX, F, VZ), volume=3.0, pitch=0.8),
    ], hold_ticks=300, message="The sump gurgles full again.")
    # Reliquary chests by the pump, mirrored; crates and pots in the corners.
    d.chest((CX - 5, S, pz0 + 2), "south", loot_table=RELIQUARY)
    d.chest((CX + 5, S, pz0 + 2), "south", loot_table=LOOT)
    for x, facing in ((px0 + 1, "east"), (px1 - 1, "west")):
        crate(x, pz0 + 1, facing)
        kelp_rack(x, pz0 + 2)
        d.set((x, S, pz1 - 5), "minecraft:barrel[facing=up]")
    d.pots([(px0 + 2, S, pz0 + 1), (px1 - 2, S, pz0 + 1), (px0 + 1, S, pz1 - 6), (px1 - 1, S, pz1 - 6)])
    for x in (CX - 6, CX + 6):
        d.set((x, py1, pz0 + 6), "minecraft:sea_lantern")
        d.set((x, py1, pz1 - 6), "minecraft:sea_lantern")
    # Cover from the Captain's tridents: two pump-pillars south of the sump and crate stacks by the walls.
    for x in (CX - 7, CX + 7):
        for y in range(S, py1):
            d.set((x, y, VZ + 6), "minecraft:waxed_cut_copper" if (y - S) % 4 == 3 else "minecraft:dark_prismarine")
        d.set((x, S, VZ + 7), bs("minecraft:dark_prismarine_stairs", facing="north"))
    for x, facing in ((px0 + 3, "east"), (px1 - 3, "west")):
        for z in (VZ + 4, VZ - 4):
            crate(x, z, facing)
        d.set((x, S, VZ + 5), "minecraft:barrel[facing=up]")
        d.set((x, S + 1, VZ + 5), "minecraft:barrel[facing=up]")
    d.hanging_lantern(CX - 6, py1, VZ, chain=4, soul=True)
    d.hanging_lantern(CX + 6, py1, VZ, chain=4, soul=True)
    captain = drowned(name="The Tide Captain", health_multiplier=3.0, boss=True,
                      equipment={"head": "minecraft:turtle_helmet", "mainhand": "minecraft:trident"})
    crew = [(pools[0], drowned()), (pools[1], drowned())]
    script = d.boss_script(
        shield=flag("sump_drained"),
        exposed_message="The sump runs dry. The Captain flounders on the wet stone!",
        phases=[(0.5, [], "The Captain bellows for the tide. It moves with the water now.")],
        abilities=[d.ability("aggro", every=20),
                   d.ability("regen", every=40, amount=1.0, when="shielded"),
                   d.ability("summon", every=220, mobs=crew, max=3, when="shielded"),
                   d.ability("blink", every=160, points=[pools[0], pools[1], (CX, S, VZ)], from_phase=1, when="shielded")])
    d.encounter("captain", (px0 + 1, S, pz0 + 1), (px1 - 1, py1 - 1, pz1 - 1), [
        [((CX, S, VZ), captain), (pools[0], drowned()), (pools[1], drowned(1, 1))],
    ], seal=door, required=True, boss=True, boss_bar="The Tide Captain", boss_script=script,
        title="The Tide Captain", cleared_message="The Captain sinks. The pump's heart lies open.")

    d.skin("minecraft:prismarine_bricks")
    d.set_offset()

    # ------------------------------------------------------------------ preview cameras (structure coordinates)
    Z = 14
    d.view("overview", (100, 110, 110 + Z), (CX, 5, 32 + Z), ortho=40, clip_y=F + 6, caption="The whole cistern from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 73 + Z), (CX, S + 1, 60 + Z), fov=75, caption="Arrival at Keeper's Landing")
    d.view("cistern", (CX, S + 3, hz1 - 1.5 + Z), (CX, S - 1, hz0 + 4 + Z), fov=80, caption="The Great Cistern: towpaths, the channel, three islands, the lock gate at the far end")
    d.view("towpath", (hx0 + 3, S + 1.6, hz1 - 3 + Z), (hx0 + 4, S + 0.5, hz0 + 10 + Z), fov=80, caption="The west towpath: crates, kelp racks, the railing")
    d.view("stores", (c0 - 2, F - 2.4, SZ + Z), (c0 - 6, F - 3.8, SZ + Z), fov=85, caption="Inside the west store, under the towpath: the Rift Key chest")
    d.view("lock_gate", (CX, S + 1.6, hz0 + 7 + Z), (CX, S + 1, hz0 + Z), fov=75, caption="The canal lock's gate in the north wall")
    d.view("lock", (CX, S + 1.6, lz1 + 2 + Z), (CX, S + 3.5, lz0 + 2 + Z), fov=90, caption="Inside the lock: INFLOW (left), OUTFLOW (right), the ledge, the high alcove and its barred twin")
    d.view("ledge", (CX + 1, S + 8.6, lz0 + 1.5 + Z), (lx0, S + 7.5, lz0 + 2 + Z), fov=80, caption="The ledge: the drain wheel and the Rift Lock door")
    d.view("pump", (CX, S + 8.6, pz1 - 2 + Z), (CX, S, pz0 + 2 + Z), fov=85, caption="The Pump Chamber from the gallery: the sump, the intake pools, the great pump")
    d.view("valve", (CX - 8, S + 1.6, VZ + 3 + Z), (px0, S + 1, VZ + Z), fov=75, caption="The west sump valve")
    d.view("nap_spot", (CX - 2, F - 1.4, 69 + Z), (CX + 3, F - 2, 71 + Z), fov=85, caption="Secret: Hessa's nap spot under the landing")
    return d
