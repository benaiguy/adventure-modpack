"""The Drowned Cistern: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A cistern-shard of Vael: a great vaulted reservoir that once fed a city. The sluice keeper is long
gone; the drowned of the Hollow keep it now. Sea lanterns glow under the water.

Route: Keeper's Landing (arrival) -> the Great Cistern: walkways either side of a deep channel (fight,
seals the way back). Three sluice wheels (levers) stand on islands in the channel, reached by stepping
stones; turning all three raises the sluice at the north end. Falling in costs nothing but a swim.
Alcoves along the walkways hold chests. Sluice -> the Pump Chamber: the Tide Captain (mini-boss,
required) -> the heart + reliquary chest.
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
    })

    WALL = Mix(("minecraft:prismarine_bricks", 8), ("minecraft:prismarine", 2))
    BASE = "minecraft:dark_prismarine"
    FLOOR = Mix(("minecraft:polished_diorite", 3), ("minecraft:calcite", 2), ("minecraft:diorite", 1))
    BORDER = "minecraft:dark_prismarine"
    CEIL = Mix(("minecraft:prismarine_bricks", 6), ("minecraft:prismarine", 1))
    TRIM = "minecraft:dark_prismarine"
    STAIR = "minecraft:prismarine_brick_stairs"
    BED = Mix(("minecraft:prismarine_bricks", 4), ("minecraft:dark_prismarine", 2), ("minecraft:sand", 1), ("minecraft:gravel", 1))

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
    d.lectern((CX - 3, S, 71), "east", "Sluice Keeper's Log", [
        "Cistern level: high.\n\nThe sluice to the pump chamber opens only when all three wheels are turned. "
        "The wheels stand on the islands. Use the stepping stones.",
        "If you fall in, swim to the side. The water is deep but kind.\n\nThe drowned are neither.\n\n"
        "Their captain keeps the pump chamber now.",
    ], author="The sluice keeper")
    d.hanging_lantern(CX, ey1, 70, chain=2)
    d.pots([(ex0 + 1, S, ez1 - 1), (ex0 + 2, S, ez1 - 1), (ex1 - 1, S, ez1 - 1), (ex1 - 2, S, ez1 - 1)])

    # ================================================================== 2. The Great Cistern
    hx0, hz0, hx1, hz1, hy1 = CX - 13, 20, CX + 13, ez0, F + 13
    HZ = (hz0 + hz1) // 2          # 43: the hall's centre line (z)
    d.room((hx0, F, hz0), (hx1, hy1, hz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(hx0 + 1, hz0 + 1, hx1 - 1, hz1 - 1)
    d.arch(CX - 1, S, ez0, 3, 4, "x", STAIR)                            # re-cut the arrival door
    d.opening((CX - 2, S, hz0), (CX + 2, S + 4, hz0), "sluice")
    for x in (hx0, hx1):                                               # chest alcoves, mirrored
        d.opening((x, S, HZ - 1), (x, S + 2, HZ + 1), "chest alcove", reserve=False)
    cols = wall_columns(hx0, hz0, hx1, hz1, hy1, step=6, walls="we")
    # Great arches: dark prismarine ribs across the vault at every pair of wall columns.
    for z in sorted(set(cols["w"]) & set(cols["e"])):
        for x in range(hx0 + 2, hx1 - 1):
            d.set((x, hy1 - 1, z), "minecraft:dark_prismarine")
        d.set((hx0 + 2, hy1 - 2, z), bs(STAIR, facing="west", half="top"))
        d.set((hx1 - 2, hy1 - 2, z), bs(STAIR, facing="east", half="top"))
    # Sea lanterns set into the vault between the ribs.
    for z in range(hz0 + 4, hz1 - 2, 6):
        for x in (CX - 6, CX, CX + 6):
            d.set((x, hy1, z), "minecraft:sea_lantern")
    # The channel: 11 wide, four deep, its bed lit by sea lanterns.
    c0, c1, cz0, cz1 = CX - 5, CX + 5, hz0 + 3, hz1 - 3
    for x in range(c0 - 1, c1 + 2):
        for z in range(cz0 - 1, cz1 + 2):
            edge = x in (c0 - 1, c1 + 1) or z in (cz0 - 1, cz1 + 1)
            for y in range(F - 5, F + 1):
                if edge:
                    d.set((x, y, z), BASE if y < F else BORDER)
                elif y == F - 5:
                    d.set((x, y, z), "minecraft:sea_lantern" if (x - CX) % 5 == 0 and (z - cz0) % 5 == 2 else BED)
                else:
                    d.set((x, y, z), "minecraft:water")
    # Islands with the three sluice wheels, mirrored about the hall's centre line, and stepping stones
    # out to each from both walkways.
    levers = []
    for iz in (HZ - 12, HZ, HZ + 12):
        for x in range(CX - 1, CX + 2):
            for z in range(iz - 1, iz + 2):
                for y in range(F - 4, F + 1):
                    d.set((x, y, z), "minecraft:dark_prismarine" if y < F else "minecraft:prismarine_bricks")
        d.set((CX, S, iz), "minecraft:dark_prismarine")
        d.set((CX, S + 1, iz), "minecraft:waxed_copper_block")
        d.set((CX, S + 1, iz + 1), "minecraft:lever[face=wall,facing=south,powered=false]")
        levers.append((CX, S + 1, iz + 1))
        d.set((CX, S + 2, iz), "minecraft:lightning_rod[facing=up]")
        d.reserve((CX, S, iz + 1), (CX, S + 1, iz + 1), f"standing room at the sluice wheel at z={iz}")
        for sx in (CX - 4, CX + 4):
            for y in range(F - 4, F + 1):
                d.set((sx, y, iz), "minecraft:dark_prismarine" if y < F else "minecraft:prismarine_bricks")
            d.reserve((sx, S, iz), (sx, S + 1, iz), f"head room over the stepping stone at {sx},{iz}")
    for i, (x, y, z) in enumerate(levers):      # numbered from the landing: I nearest, III by the sluice
        d.sign((CX, S, z - 2), "north", ["SLUICE WHEEL", ["III", "II", "I"][i]], wood="mangrove")
    # Kelp and sea grass in the channel, clear of the stepping stones.
    for _ in range(40):
        x, z = d.rng.randint(c0, c1), d.rng.randint(cz0, cz1)
        if abs(x - CX) in (3, 4, 5) and all(abs(z - iz) > 1 for iz in (HZ - 12, HZ, HZ + 12)) and d.get((x, F - 4, z)) == "minecraft:water":
            if d.rng.random() < 0.5:
                kelp(x, z, F - 4, F - 4 + d.rng.randint(1, 3))
            else:
                d.set((x, F - 4, z), "minecraft:seagrass")
    # Walkway dressing: barrels, pots, mooring posts.
    for x in (hx0 + 1, hx1 - 1):
        for z in (hz1 - 8, hz0 + 8):
            d.set((x, S, z), "minecraft:barrel[facing=up]")
    d.pots([(hx0 + 1, S, hz0 + 1), (hx0 + 2, S, hz0 + 1), (hx0 + 1, S, hz0 + 2),
            (hx1 - 1, S, hz0 + 1), (hx1 - 2, S, hz0 + 1), (hx1 - 1, S, hz0 + 2),
            (hx0 + 1, S, hz1 - 1), (hx1 - 1, S, hz1 - 1)])
    # Chest alcoves in the side walls.
    for x, dx, facing in ((hx0, -1, "east"), (hx1, 1, "west")):
        d.room((x + dx * 4 if dx < 0 else x, F, HZ - 2), (x if dx < 0 else x + 4, F + 5, HZ + 2), WALL, floor=FLOOR, ceiling=CEIL)
        d.clear((x, S, HZ - 1), (x, S + 2, HZ + 1))
        d.chest((x + dx * 2, S, HZ), facing, loot_table="incursions:chests/loot/drowned_cistern")
        d.set((x + dx * 2, S, HZ - 1), "minecraft:sea_pickle[pickles=3,waterlogged=false]")
        d.set((x + dx * 2, S, HZ + 1), "minecraft:sea_pickle[pickles=3,waterlogged=false]")
        d.set((x, S + 3, HZ), "minecraft:sea_lantern")
    # The sluice: a copper grate filling the north door, opened by the three wheels.
    for x in range(CX - 2, CX + 3):
        for y in range(S, S + 5):
            d.set((x, y, hz0), "minecraft:waxed_copper_grate")
    for y in range(S, S + 6):
        d.set((CX - 3, y, hz0), "minecraft:waxed_cut_copper")
        d.set((CX + 3, y, hz0), "minecraft:waxed_cut_copper")
    for x in range(CX - 2, CX + 3):
        d.set((x, S + 5, hz0), "minecraft:waxed_cut_copper")
    d.gate("sluice", [((x, y, hz0), "minecraft:air") for x in range(CX - 2, CX + 3) for y in range(S, S + 5)],
           {"blocks": [(p, "minecraft:lever", {"powered": "true"}) for p in levers]},
           message="Three wheels turned. The sluice grinds up into the wall.")
    d.encounter("cistern", (hx0 + 1, F - 4, hz0 + 1), (hx1 - 1, hy1 - 1, hz1 - 5), [
        [((CX - 2, F - 3, HZ + 6), drowned()), ((CX + 2, F - 3, HZ - 6), drowned(1, 1)), ((hx0 + 3, S, hz0 + 3), drowned())],
        [((hx1 - 3, S, hz0 + 3), {"entity": "minecraft:stray", "count": 1}),
         ((CX, F - 3, HZ + 6), {"entity": "minecraft:guardian", "count": 1}),
         ((CX + 2, F - 3, HZ + 18), drowned(1, 1))],
    ], seal=doorway_cells((CX - 1, S, ez0), (CX + 1, S + 3, ez0)),
        title="Something stirs in the water", cleared_message="The water goes still.")

    # ================================================================== 3. The Pump Chamber (boss)
    px0, pz0, px1, pz1, py1 = CX - 10, 2, CX + 10, hz0, F + 12
    d.room((px0, F, pz0), (px1, py1, pz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(px0 + 1, pz0 + 1, px1 - 1, pz1 - 1)
    for x in range(CX - 2, CX + 3):           # the sluice seen from inside
        for y in range(S, S + 5):
            d.set((x, y, hz0), "minecraft:waxed_copper_grate")
    for y in range(S, S + 6):
        d.set((CX - 3, y, hz0), "minecraft:waxed_cut_copper")
        d.set((CX + 3, y, hz0), "minecraft:waxed_cut_copper")
    for x in range(CX - 2, CX + 3):
        d.set((x, S + 5, hz0), "minecraft:waxed_cut_copper")
    d.opening((CX - 2, S, pz0), (CX + 2, S + 5, pz0), "great pump", reserve=False)
    wall_columns(px0, pz0, px1, pz1, py1, step=5)
    # The great pump against the north wall: a copper housing with the heart in its intake.
    for x in range(CX - 2, CX + 3):
        for y in range(S, S + 6):
            d.set((x, y, pz0 + 1), "minecraft:waxed_copper_block" if x in (CX - 2, CX + 2) or y == S + 5 else "minecraft:waxed_exposed_copper")
    for x in range(CX - 1, CX + 2):
        d.set((x, S + 5, pz0 + 2), bs("minecraft:waxed_cut_copper_stairs", facing="north", half="top"))
    for x in range(CX - 1, CX + 2):
        for y in range(S + 1, S + 4):
            d.set((x, y, pz0 + 1), "minecraft:air")
            d.set((x, y, pz0), "minecraft:waxed_copper_grate")
    for x in range(CX - 2, CX + 3):
        d.set((x, S, pz0 + 2), "minecraft:dark_prismarine")
        d.set((x, S, pz0 + 3), bs("minecraft:dark_prismarine_stairs", facing="north"))
    d.set_heart((CX, S + 1, pz0 + 1))
    d.set((CX - 1, S + 1, pz0 + 1), "minecraft:sea_pickle[pickles=4,waterlogged=false]")
    d.set((CX + 1, S + 1, pz0 + 1), "minecraft:sea_pickle[pickles=4,waterlogged=false]")
    # Pipes rising from the pump to the vault.
    for x in (CX - 2, CX + 2):
        for y in range(S + 6, py1):
            d.set((x, y, pz0 + 1), "minecraft:waxed_copper_grate" if y % 3 else "minecraft:waxed_cut_copper")
    # Two intake pools either side, sunk into the floor (one block deep, lit from below).
    pools = []
    for sx in (-1, 1):
        pcx = CX + sx * 6
        for x in range(pcx - 1, pcx + 2):
            for z in range(pz0 + 8, pz0 + 11):
                d.set((x, F - 1, z), "minecraft:sea_lantern" if (x, z) == (pcx, pz0 + 9) else "minecraft:prismarine_bricks")
                d.set((x, F, z), "minecraft:water")
        for x in range(pcx - 2, pcx + 3):
            for z in range(pz0 + 7, pz0 + 12):
                if x in (pcx - 2, pcx + 2) or z in (pz0 + 7, pz0 + 11):
                    d.set((x, F, z), "minecraft:dark_prismarine")
        pools.append((pcx, F, pz0 + 9))
    # Reliquary chests by the pump, mirrored.
    d.chest((CX - 5, S, pz0 + 2), "south", loot_table="incursions:chests/loot/drowned_cistern_reliquary")
    d.chest((CX + 5, S, pz0 + 2), "south", loot_table="incursions:chests/loot/drowned_cistern")
    d.pots([(px0 + 1, S, pz1 - 1), (px0 + 2, S, pz1 - 1), (px0 + 1, S, pz1 - 2),
            (px1 - 1, S, pz1 - 1), (px1 - 2, S, pz1 - 1), (px1 - 1, S, pz1 - 2)])
    for x in (CX - 5, CX + 5):
        d.set((x, py1, pz0 + 10), "minecraft:sea_lantern")
        d.set((x, py1, pz1 - 5), "minecraft:sea_lantern")
    d.hanging_lantern(CX, py1, pz0 + 12, chain=4, soul=True)
    captain = drowned(name="The Tide Captain", health_multiplier=4.0,
                      equipment={"head": "minecraft:turtle_helmet", "mainhand": "minecraft:trident"})
    d.encounter("captain", (px0 + 1, S, pz0 + 1), (px1 - 1, py1 - 1, pz1 - 1), [
        [((CX, S, pz0 + 12), captain), (pools[0], drowned()), (pools[1], drowned(1, 1))],
        [(pools[0], drowned(1, 1)), (pools[1], drowned())],
    ], seal=[(x, y, hz0) for x in range(CX - 2, CX + 3) for y in range(S, S + 5)], required=True, boss=True,
        title="The Tide Captain", cleared_message="The Captain sinks. The pump's heart lies open.")

    d.skin("minecraft:prismarine_bricks")

    # ------------------------------------------------------------------ preview cameras
    d.view("overview", (100, 110, 110), (CX, 5, 38), ortho=32, clip_y=F + 6, caption="The whole cistern from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 73), (CX, S + 1, 60), fov=75, caption="Arrival at Keeper's Landing")
    d.view("cistern", (CX, S + 3, hz1 - 1.5), (CX, S - 1, hz0 + 4), fov=80, caption="The Great Cistern: walkways, the channel, three islands")
    d.view("cistern_side", (hx1 - 2, S + 2, HZ + 6), (hx0, S, HZ - 2), fov=85, caption="Across the channel: stepping stones to the middle island, the west chest alcove")
    d.view("island", (CX + 4, S + 1.6, HZ + 3), (CX, S + 1, HZ + 1), fov=75, caption="A sluice wheel on its island")
    d.view("sluice", (CX, S + 2, hz0 + 6), (CX, S + 2, hz0), fov=75, caption="The sluice at the north end, shut")
    d.view("pump", (CX, S + 3, hz0 - 1.5), (CX, S + 2, pz0), fov=80, caption="The Pump Chamber: the Tide Captain's hall, the heart in the pump")
    return d
