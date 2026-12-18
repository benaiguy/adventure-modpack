"""The Cinder Vault: a loot dungeon (no story), from difficulty tier 1. Won random rifts sometimes hold
open into it.

A smithy-shard of Vael: a forge-hall and the strongroom where its smiths kept their best work. It
burned when the shard broke away and never quite went out.

Size S. Route: Ash Stair (arrival) -> the Forge Hall (fight, seals; a blaze joins the second wave) with two wings:
  west  the Casting Floor: slag runs from the crucible through floor trenches split by three sluice wheels
        (grindstones; strike one to turn it). Set them so the slag reaches the key bed and holds there a few
        seconds -> the key sets and its alcove's bars lift -> Rift Key. The scrap moulds spit magma cubes.
  east  the Bellows Room: work the bellows by stepping from one treadle to the other; each step in rhythm
        lights one of eight heat lamps (two players standing still does nothing; idling or standing still
        cools it). Magma cubes come out of the vents at lamps 3 and 6. Eight lamps -> the strongroom bars lift
        -> Rift Key + chest.
  north two Rift Locks -> the Vault: the Cinder Smith (Cataclysm's Ignited Revenant; weapons do nothing).
        Two quench troughs cross the hall wall to wall; each time the Smith wades through one it cracks
        (three times). It leaps from 2/3 health and calls magma cubes from 1/3.
Secrets: the clerk's cubby behind cracked brick under a lit grille (Ash Stair west wall); the mould store
  through the old banner on the Casting Floor's west wall.
"""

F = 8           # floor level: blocks at y=F, players stand at y=S
S = F + 1
CX = 40         # the vault's centre line (x)
HZ = 55         # the Forge Hall's centre line (z): side doors and wings line up on it


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Cinder Vault", seed=1214)
    d.spec.update({
        "id": "loot/cinder_vault",
        "intro_title": "The Cinder Vault",
        "intro_subtitle": "Still warm.",
        "completion_title": "The forge fires gutter out",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 2,
        "min_tier": 1,
        "size": "S",
    })

    WALL = Mix(("minecraft:polished_blackstone_bricks", 8), ("minecraft:cracked_polished_blackstone_bricks", 2),
               ("minecraft:blackstone", 1))
    BASE = Mix(("minecraft:basalt[axis=y]", 1), ("minecraft:polished_basalt[axis=y]", 1))
    FLOOR = Mix(("minecraft:polished_blackstone", 5), ("minecraft:polished_blackstone_bricks", 3), ("minecraft:blackstone", 1))
    BORDER = "minecraft:polished_basalt[axis=y]"
    CEIL = Mix(("minecraft:polished_blackstone_bricks", 6), ("minecraft:blackstone", 1))
    TRIM = "minecraft:chiseled_polished_blackstone"
    STAIR = "minecraft:polished_blackstone_brick_stairs"
    GOLD = "minecraft:gilded_blackstone"

    def husk(n=1, extra=0, **kw):
        return {"entity": "minecraft:husk", "count": n, "per_extra_player": extra, **kw}

    def skeleton(n=1, extra=0):
        return {"entity": "minecraft:skeleton", "count": n, "per_extra_player": extra}

    # ------------------------------------------------------------------ brushes
    def floor_pattern(x0, z0, x1, z1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                d.set((x, F, z), BORDER if x in (x0, x1) or z in (z0, z1) else FLOOR)

    def wall_pillar(x, z, y0, y1):
        for y in range(y0, y1):
            d.set((x, y, z), "minecraft:polished_basalt[axis=y]")
        d.set((x, y0, z), "minecraft:chiseled_polished_blackstone")
        d.set((x, y1 - 1, z), "minecraft:chiseled_polished_blackstone")

    def wall_columns(x0, z0, x1, z1, y1, step=6, walls="nsew"):
        return d.wall_columns((x0, F, z0), (x1, F, z1), S, y1, wall_pillar, step=step, walls=walls)

    def wall_block(name, post=False, north=False, south=False, east=False, west=False, **_):
        """A wall block with its connections spelled out (a structure doesn't connect them for us)."""
        side = lambda on: "low" if on else "none"
        return bs(name, up="true" if post else "false", north=side(north), south=side(south), east=side(east),
                  west=side(west), waterlogged="false")

    def doorway_cells(a, b):
        (x0, y0, z0), (x1, y1, z1) = a, b
        return [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1) if d.is_air((x, y, z))]

    def lock_door(z):
        """A Rift Lock, 3 wide and 4 high, in a gilded frame across the vault's centre line."""
        for y in range(S, S + 4):
            for x in range(CX - 1, CX + 2):
                d.set((x, y, z), "incursions:rift_lock")
        for y in range(S, S + 5):
            d.set((CX - 2, y, z), "minecraft:chiseled_polished_blackstone")
            d.set((CX + 2, y, z), "minecraft:chiseled_polished_blackstone")
        for x in range(CX - 1, CX + 2):
            d.set((x, S + 4, z), GOLD)

    # ================================================================== 1. Ash Stair (arrival)
    ex0, ez0, ex1, ez1, ey1 = CX - 6, 70, CX + 6, 80, F + 7
    d.room((ex0, F, ez0), (ex1, ey1, ez1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(ex0 + 1, ez0 + 1, ex1 - 1, ez1 - 1)
    d.arch(CX - 1, S, ez0, 3, 4, "x", STAIR)
    d.opening((CX - 1, S, ez1), (CX + 1, S + 2, ez1), "brazier niche", reserve=False)
    wall_columns(ex0, ez0, ex1, ez1, ey1, step=4)
    d.set((CX, S, ez1 - 1), "minecraft:campfire[lit=true,facing=north]")
    d.set((CX - 1, S, ez1 - 1), "minecraft:polished_blackstone")
    d.set((CX + 1, S, ez1 - 1), "minecraft:polished_blackstone")
    d.set_entry((CX, S, 76))
    d.open_area((CX - 2, S, ez0 + 1), (CX + 2, S, ez1 - 2), "the arrival stair")
    d.lectern((CX - 3, S, 75), "east", "Forge Ledger", [
        "Week's complaints:\n\n- Pour crew cast scrap twice. Again.\n- Gil fell asleep on a treadle. Again.\n"
        "- The Smith threw a husk through the quench trough and stood there glaring at the steam.",
        "Strongroom keys: two. One is cast fresh each shift and one never leaves the strongroom. "
        "I have stopped asking why.\n\nThe Smith does not like visitors.",
    ], author="The forge clerk")
    # The clerk's cubby (a secret): warm light through a grille high in the west wall, cracked brick below it.
    d.room((ex0 - 4, F, 74), (ex0, F + 4, 78), WALL, floor=FLOOR, ceiling=CEIL)
    crack = [(ex0, S, 76), (ex0, S + 1, 76)]
    for c in crack:
        d.set(c, "minecraft:cracked_polished_blackstone_bricks")
    for z in (75, 76, 77):
        d.set((ex0, S + 1 if z != 76 else S + 2, z), "minecraft:polished_blackstone_bricks")
    d.set((ex0, S + 2, 76), "minecraft:iron_bars[east=false,west=false,north=false,south=false]")
    d.breakable("clerk_cubby", crack, hits=3)
    d.set((ex0 - 2, S, 75), "minecraft:soul_lantern[hanging=false]")
    d.set((ex0 - 2, S, 77), "minecraft:barrel[facing=up]")
    d.chest((ex0 - 3, S, 76), "east", loot_table="incursions:chests/loot/cinder_vault")
    d.secret("clerk_cubby", (ex0 - 3, S, 75), (ex0 - 1, S + 1, 77), message="The clerk's cubby: where the ledger's missing ingots went.")
    d.hanging_lantern(CX, ey1, 74, chain=2)
    d.pots([(ex0 + 1, S, ez1 - 1), (ex0 + 2, S, ez1 - 1), (ex1 - 1, S, ez1 - 1), (ex1 - 2, S, ez1 - 1)])

    # ================================================================== 2. The Forge Hall (fight)
    hx0, hz0, hx1, hz1, hy1 = CX - 14, 40, CX + 14, ez0, F + 12
    d.room((hx0, F, hz0), (hx1, hy1, hz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(hx0 + 1, hz0 + 1, hx1 - 1, hz1 - 1)
    d.arch(CX - 1, S, ez0, 3, 4, "x", STAIR)
    d.arch(hx0, S, HZ - 1, 3, 4, "z", STAIR)
    d.arch(hx1, S, HZ - 1, 3, 4, "z", STAIR)
    d.opening((CX - 1, S, hz0), (CX + 1, S + 3, hz0), "vault door")
    lock_door(hz0)
    cols = wall_columns(hx0, hz0, hx1, hz1, hy1, step=6)
    # Blackstone beams across the hall between paired columns, lanterns hung from them.
    for x in sorted(set(cols["n"]) & set(cols["s"])):
        for z in range(hz0 + 1, hz1):
            d.set((x, hy1 - 1, z), "minecraft:polished_blackstone_bricks")
    # The great hearth in the middle: a lava bed inside a basalt rim, a chimney hood above it.
    for x in range(CX - 3, CX + 4):
        for z in range(HZ - 3, HZ + 4):
            rim = x in (CX - 3, CX + 3) or z in (HZ - 3, HZ + 3)
            d.set((x, F, z), "minecraft:polished_blackstone")
            # A blackstone wall round the lava: too high to step or jump over, low enough to see the glow.
            if rim:
                corner = x in (CX - 3, CX + 3) and z in (HZ - 3, HZ + 3)
                d.set((x, S, z), wall_block("minecraft:polished_blackstone_brick_wall",
                                            x=x > CX - 3 and (x < CX + 3) or (corner and False),
                                            z=(z > HZ - 3 and z < HZ + 3), post=corner,
                                            east=x < CX + 3 and z in (HZ - 3, HZ + 3), west=x > CX - 3 and z in (HZ - 3, HZ + 3),
                                            south=z < HZ + 3 and x in (CX - 3, CX + 3), north=z > HZ - 3 and x in (CX - 3, CX + 3)))
            else:
                d.set((x, S, z), "minecraft:lava")
            if not rim:
                d.set((x, F, z), "minecraft:magma_block")
    for x in (CX - 3, CX + 3):
        for z in (HZ - 3, HZ + 3):
            for y in range(S + 1, S + 5):
                d.set((x, y, z), "minecraft:polished_basalt[axis=y]")
    for x in range(CX - 3, CX + 4):
        for z in range(HZ - 3, HZ + 4):
            if x in (CX - 3, CX + 3) or z in (HZ - 3, HZ + 3):
                d.set((x, S + 5, z), "minecraft:polished_blackstone_bricks")
    for x in range(CX - 2, CX + 3):
        for z in range(HZ - 2, HZ + 3):
            d.set((x, S + 6, z), "minecraft:polished_blackstone_bricks")
    for y in range(S + 7, hy1):
        for x in range(CX - 1, CX + 2):
            for z in range(HZ - 1, HZ + 2):
                d.set((x, y, z), "minecraft:polished_blackstone_bricks" if (x, z) != (CX, HZ) or y == hy1 - 1 else "minecraft:polished_blackstone_bricks")
    # Anvils and grindstones around the hearth, mirrored.
    for sx in (-1, 1):
        d.set((CX + sx * 6, S, HZ - 2), "minecraft:anvil[facing=north]")
        d.set((CX + sx * 6, S, HZ + 2), "minecraft:anvil[facing=north]")
        d.set((CX + sx * 6, S, HZ), "minecraft:grindstone[face=floor,facing=east]")
        for z in (hz0 + 3, hz1 - 3):
            d.set((CX + sx * 10, S, z), "minecraft:smithing_table")
            d.set((CX + sx * 11, S, z), "minecraft:barrel[facing=up]")
    for x in (CX - 9, CX + 9):
        for z in (HZ - 12, HZ - 6, HZ, HZ + 6, HZ + 12):
            d.hanging_lantern(x, hy1, z, chain=3)
    # Work stations round the hall, mirrored: a bench with tools, a coal heap, a rack of half-made blades.
    def station(x, z, kind):
        if kind == "bench":
            d.set((x, S, z), "minecraft:smithing_table")
            d.set((x + 1, S, z), bs("minecraft:polished_blackstone_brick_slab", type="top"))
            d.set((x + 1, S + 1, z), "minecraft:lantern[hanging=false]")
        elif kind == "coal":
            d.set((x, S, z), "minecraft:coal_block")
            d.set((x + 1, S, z), bs("minecraft:polished_blackstone_brick_slab", type="bottom"))
            d.set((x, S, z + 1), "minecraft:barrel[facing=up]")
        elif kind == "rack":
            for dz in (0, 1):
                d.set((x, S, z + dz), "minecraft:polished_blackstone_brick_wall")
                d.set((x, S + 1, z + dz), "minecraft:lightning_rod[facing=up]")
        elif kind == "quench":
            d.set((x, S, z), "minecraft:water_cauldron[level=3]")
            d.set((x + 1, S, z), "minecraft:grindstone[face=floor,facing=north]")
    for sx in (-1, 1):
        for dz, kind in ((-12, "bench"), (-7, "coal"), (-1, "rack"), (5, "quench"), (8, "rack"), (11, "coal")):
            x = CX + sx * 11 - (1 if sx > 0 else 0)
            station(x, HZ + dz, kind)
        for dz, kind in ((-13, "rack"), (12, "bench")):
            station(CX + sx * 5 - (1 if sx > 0 else 0), HZ + dz, kind)
        for dz, kind in ((-9, "bench"), (-5, "rack"), (6, "coal")):
            station(CX + sx * 6 - (1 if sx > 0 else 0), HZ + dz, kind)
    d.open_area((CX - 2, S, HZ + 4), (CX + 2, S, hz1 - 1), "the aisle from the Ash Stair to the hearth")
    d.open_area((CX - 2, S, hz0 + 1), (CX + 2, S, HZ - 4), "the aisle from the hearth to the vault door")
    d.open_area((hx0 + 1, S, HZ - 2), (hx1 - 1, S, HZ + 2), "the cross aisle to the wings")
    d.pots([(hx0 + 1, S, hz0 + 1), (hx0 + 2, S, hz0 + 1), (hx0 + 1, S, hz0 + 2),
            (hx1 - 1, S, hz0 + 1), (hx1 - 2, S, hz0 + 1), (hx1 - 1, S, hz0 + 2)])
    d.encounter("forge", (hx0 + 1, S, hz0 + 1), (hx1 - 1, hy1 - 1, hz1 - 5), [
        [((CX - 8, S, HZ - 6), husk(1, 1)), ((CX + 8, S, HZ - 6), husk()), ((CX - 8, S, HZ + 6), skeleton()),
         ((CX + 8, S, HZ + 6), skeleton(1, 1))],
        [((CX, S, hz0 + 3), {"entity": "minecraft:blaze", "count": 1}),
         ((CX - 10, S, hz0 + 5), husk(1, 1, equipment={"mainhand": "minecraft:iron_sword"})), ((CX + 10, S, hz0 + 5), husk())],
    ], seal=doorway_cells((CX - 1, S, ez0), (CX + 1, S + 3, ez0)) + doorway_cells((hx0, S, HZ - 1), (hx0, S + 3, HZ + 1))
        + doorway_cells((hx1, S, HZ - 1), (hx1, S + 3, HZ + 1)),
        title="The forge-hands turn", cleared_message="The forge hall goes quiet but for the hearth.")

    # ================================================================== 3. The Casting Floor (west)
    # The forge's slag runs out through trenches in the floor, split by sluice wheels (grindstones: strike one
    # and it turns, sending the slag down its other branch). Only one way of setting the wheels fills the key
    # mould by the south wall; the key sets in it after a few seconds and its alcove's bars lift. The other
    # moulds cast scrap, and scrap has a way of crawling back out as magma cubes.
    px0, pz0, px1, pz1, py1 = hx0 - 18, HZ - 9, hx0, HZ + 9, F + 10
    d.room((px0, F, pz0), (px1, py1, pz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(px0 + 1, pz0 + 1, px1 - 1, pz1 - 1)
    d.arch(hx0, S, HZ - 1, 3, 4, "z", STAIR)
    d.opening((14, S, pz1), (16, S + 2, pz1), "key alcove bars")
    d.opening((px0, S, 57), (px0, S + 1, 57), "store gap", reserve=False, axis="z")
    wall_columns(px0, pz0, px1, pz1, py1, step=6, walls="ns")
    SLAG = "minecraft:lava"
    CRUST = "minecraft:magma_block"            # an empty trench: the last pour cooled to a crust in it
    SPOUT = [(x, F, 48) for x in range(24, 17, -1)]
    JA, JB, JC, JJ = (17, F, 48), (12, F, 48), (17, F, 54), (14, F, 58)
    M1 = [(10, F, 48), (9, F, 48), (9, F, 47), (10, F, 47)]
    M2 = [(21, F, 51), (22, F, 51), (21, F, 52), (22, F, 52)]
    KEY = [(x, F, z) for x in (13, 14, 15) for z in (61, 62)]
    seg = {
        "A1": [(x, F, 48) for x in range(16, 12, -1)] + [JB],
        "A2": [(17, F, z) for z in range(49, 54)] + [JC],
        "B1": [(11, F, 48)] + M1,
        "B2": [(12, F, z) for z in range(49, 59)] + [(13, F, 58), JJ],
        "C1": [(17, F, z) for z in range(55, 59)] + [(16, F, 58), (15, F, 58), JJ],
        "C2": [(x, F, 54) for x in range(18, 22)] + [(21, F, 53)] + M2,
        "K": [(14, F, 59), (14, F, 60)] + KEY,
    }
    network = sorted({c for cells in seg.values() for c in cells} | set(SPOUT) | {JA})
    for c in network:
        d.set((c[0], F - 1, c[2]), "minecraft:blackstone")
        d.set(c, CRUST)
    # The crucible the slag pours from: a basalt hood over the trench head, a lava cauldron beside it.
    for c in SPOUT[:1] + [JA]:
        pass
    d.set((25, F, 48), "minecraft:polished_blackstone_bricks")
    d.set((25, S, 48), "minecraft:lava_cauldron")
    for y in range(S, S + 3):
        d.set((25, y, 47), "minecraft:polished_basalt[axis=y]")
        d.set((25, y, 49), "minecraft:polished_basalt[axis=y]")
    d.set((25, S + 3, 48), "minecraft:chiseled_polished_blackstone")
    for x in (24, 25):
        d.set((x, S + 3, 47), bs("minecraft:polished_blackstone_brick_slab", type="top"))
        d.set((x, S + 3, 49), bs("minecraft:polished_blackstone_brick_slab", type="top"))
    # Sluice wheels: grindstones by each split. Facing says which branch is open.
    WHEEL = {"A": ((18, S, 49), "west", "south"), "B": ((11, S, 49), "west", "south"), "C": ((16, S, 53), "south", "east")}
    wheel_state = lambda k, way: bs("minecraft:grindstone", face="floor", facing={"west": "west", "south": "south", "east": "east"}[way])
    start = {"A": "south", "B": "west", "C": "east"}       # as the last pour left them: slag into the east scrap mould
    for k, (pos, a, b) in WHEEL.items():
        d.set(pos, wheel_state(k, start[k]))
        d.set((pos[0], F, pos[2]), "minecraft:chiseled_polished_blackstone")
        d.trigger(f"wheel_{k}", d.when(touched=[(pos, 4)]), [
            d.act_cycle({pos: [wheel_state(k, a), wheel_state(k, b)]}),
            d.act_sound("minecraft:block.grindstone.use", pos=pos, volume=1.2, pitch=0.7),
        ])

    def active(a, b, c):
        on = set(SPOUT) | {JA}
        if a == "west":
            on |= set(seg["A1"])
            on |= set(seg["B1"] if b == "west" else seg["B2"] + seg["K"])
        else:
            on |= set(seg["A2"])
            on |= set(seg["C2"] if c == "east" else seg["C1"] + seg["K"])
        return on

    import itertools
    for a, b, c in itertools.product(("west", "south"), ("west", "south"), ("south", "east")):
        on = active(a, b, c)
        cond = d.when(blocks=[(WHEEL[k][0], "minecraft:grindstone", {"facing": v}) for k, v in (("A", a), ("B", b), ("C", c))])
        d.trigger(f"pour_{a}_{b}_{c}", cond, [d.act_place([(p, SLAG if p in on else CRUST) for p in network])])
    for p in active(start["A"], start["B"], start["C"]):
        d.set(p, SLAG)
    # The key mould sets after a few seconds full; its alcove's bars lift.
    d.room((12, F, pz1), (18, F + 5, pz1 + 5), WALL, floor=FLOOR, ceiling=CEIL)
    key_bars = [(x, y, pz1) for x in (14, 15, 16) for y in range(S, S + 3)]
    for c in key_bars:
        d.set(c, "minecraft:iron_bars[east=true,west=true,north=false,south=false]")
    d.chest((15, S, pz1 + 3), "north", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.set((14, S, pz1 + 3), "minecraft:polished_blackstone_bricks")
    d.set((16, S, pz1 + 3), "minecraft:polished_blackstone_bricks")
    d.set((14, S + 1, pz1 + 3), "minecraft:candle[candles=3,lit=true]")
    d.set((16, S + 1, pz1 + 3), "minecraft:candle[candles=2,lit=true]")
    d.gate("key_mould", [(c, "minecraft:air") for c in key_bars],
           d.when(blocks=[(p, "minecraft:lava", {"level": "0"}) for p in KEY]), hold_ticks=100,
           message="The slag in the key mould darkens and sets. Behind it, the alcove bars rattle up.",
           actions=[d.act_sound("minecraft:block.lava.extinguish", pos=KEY[2], volume=2.0, pitch=0.8)])
    for name, mould in (("west", M1), ("east", M2)):
        d.trigger(f"scrap_{name}", d.when(blocks=[(p, "minecraft:lava", {"level": "0"}) for p in mould]), [
            d.act_spawn([((mould[0][0], S, mould[0][2]), {"entity": "minecraft:magma_cube", "count": 1})]),
            d.act_sound("minecraft:entity.magma_cube.squish", pos=mould[0], volume=1.5),
        ], hold_ticks=80, cooldown_ticks=400)
    # Bridges where the walkway crosses a trench.
    for c in ((17, S, 56), (12, S, 55)):
        d.set(c, bs("minecraft:polished_blackstone_brick_slab", type="bottom"))
    # Casting benches, ingot racks and the pour master's desk.
    for x in (20, 21, 22, 23):
        d.set((x, S, 61), "minecraft:polished_blackstone_bricks" if x in (20, 23) else bs("minecraft:polished_blackstone_brick_slab", type="top"))
    d.set((21, S + 1, 61), "minecraft:anvil[facing=east]")
    d.set((22, S + 1, 61), "minecraft:chain[axis=x]")
    for z in (50, 52):
        d.set((px0 + 1, S, z), "minecraft:barrel[facing=east]")
        d.set((px0 + 1, S + 1, z), "minecraft:iron_block" if z == 50 else "minecraft:barrel[facing=up]")
    for z in (60, 61, 62):
        d.set((px0 + 1, S, z), "minecraft:smithing_table" if z == 61 else "minecraft:barrel[facing=up]")
    for c in ((10, S, 61), (10, S, 62), (11, S, 62)):
        d.set(c, "minecraft:barrel[facing=up]")
    d.set((18, S, 61), "minecraft:smithing_table")
    d.set((19, S, 61), bs("minecraft:polished_blackstone_brick_slab", type="top"))
    d.set((19, S, 59), "minecraft:water_cauldron[level=3]")
    d.set((20, S, 57), "minecraft:cauldron")
    d.set((21, S, 57), "minecraft:polished_blackstone_bricks")
    d.set((21, S + 1, 57), "minecraft:lantern[hanging=false]")
    d.set((23, S, 59), "minecraft:smithing_table")
    d.set((24, S, 59), "minecraft:grindstone[face=floor,facing=north]")
    d.lectern((23, S, 52), "west", "Pour Book", [
        "Third pour: east mould again. Scrap. The bench says the wheels were where the night crew left them. "
        "The night crew says the wheels were where the day crew left them.",
        "Fourth pour: west mould. Scrap, and it bit Orvin on the way out.\n\n"
        "Fifth pour: I walked every trench from the crucible to the key bed with my finger before I touched a wheel. "
        "Clean cast. Nobody asked me how.",
    ], author="Dace, pour master")
    # The mould store behind the old banner (a secret): the draught moves it.
    d.room((px0 - 5, F, 55), (px0, F + 4, 59), WALL, floor=FLOOR, ceiling=CEIL)
    for y in (S, S + 1):
        d.set((px0, y, 57), "minecraft:air")
    d.set((px0 + 1, S + 2, 57), "minecraft:black_wall_banner[facing=east]")
    d.chest((px0 - 3, S, 57), "east", loot_table="incursions:chests/loot/cinder_vault")
    d.set((px0 - 3, S, 56), "minecraft:barrel[facing=up]")
    d.set((px0 - 3, S, 58), "minecraft:anvil[facing=north]")
    d.set((px0 - 4, S, 57), "minecraft:lantern[hanging=false]")
    d.secret("mould_store", (px0 - 4, S, 56), (px0 - 1, S + 1, 58), message="The mould store. Somebody's been keeping the good castings back.")
    for x in (px0 + 7, px1 - 6):
        for z in (HZ - 5, HZ + 5):
            d.hanging_lantern(x, py1, z, chain=4)
    d.open_area((px1 - 4, S, HZ - 2), (px1 - 1, S, HZ + 2), "the landing inside the door")
    d.open_area((13, S, 49), (16, S, 57), "the floor between the trenches")
    d.open_area((12, S, 58), (16, S, 62), "the key bed and its trenches")

    # ================================================================== 4. The Bellows Room (east)
    # The strongroom only opens to a forge running white hot. The great bellows are worked by two treadles:
    # step from one to the other and back, and every step that keeps the rhythm lights the next of eight heat
    # lamps. Stop, or stand still on one, and the forge cools. The vents spit magma cubes as it heats.
    fx0, fz0, fx1, fz1, fy1 = hx1, HZ - 9, hx1 + 18, HZ + 9, F + 9
    d.room((fx0, F, fz0), (fx1, fy1, fz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(fx0 + 1, fz0 + 1, fx1 - 1, fz1 - 1)
    d.arch(hx1, S, HZ - 1, 3, 4, "z", STAIR)
    d.opening((fx1, S, HZ - 1), (fx1, S + 2, HZ + 1), "strongroom bars")
    d.opening((fx0 + 7, S, fz0), (fx0 + 11, S + 3, fz0), "forge mouth", reserve=False)
    wall_columns(fx0, fz0, fx1, fz1, fy1, step=5, walls="ns")
    BX = fx0 + 9                                  # the forge's centre line
    # The great forge in the north wall: a firebox under a hood, its chimney of copper.
    for x in range(BX - 2, BX + 3):
        d.set((x, S, fz0 + 1), "minecraft:polished_blackstone_bricks")
        d.set((x, S + 3, fz0 + 1), bs(STAIR, facing="north", half="top"))
        for y in range(S + 4, fy1):
            d.set((x, y, fz0 + 1), "minecraft:waxed_cut_copper" if x in (BX - 2, BX + 2) else "minecraft:polished_blackstone_bricks")
    for x in range(BX - 1, BX + 2):
        d.set((x, S + 1, fz0 + 1), "minecraft:magma_block")
        d.set((x, S + 2, fz0 + 1), "minecraft:air")
    d.set((BX, S + 1, fz0 + 2), "minecraft:air")
    for x in (BX - 2, BX + 2):
        d.set((x, S + 1, fz0 + 1), "minecraft:polished_basalt[axis=y]")
        d.set((x, S + 2, fz0 + 1), "minecraft:polished_basalt[axis=y]")
    # Eight heat lamps in a row over the firebox.
    lamps = [(BX - 4 + i + (1 if i >= 4 else 0), S + 4, fz0 + 2) for i in range(8)]
    for p in lamps:
        d.set((p[0], p[1], p[2] - 1), "minecraft:polished_blackstone_bricks")
        d.set(p, "minecraft:waxed_copper_bulb[lit=false,powered=false]")
    lit = lambda on: f"minecraft:waxed_copper_bulb[lit={'true' if on else 'false'},powered=false]"
    # The bellows: a leather-and-board body on the floor before the forge, a treadle either side of it.
    for z in range(fz0 + 4, fz0 + 7):
        for x in range(BX - 1, BX + 2):
            d.set((x, S, z), "minecraft:brown_terracotta" if z != fz0 + 4 else "minecraft:stripped_dark_oak_wood")
        d.set((BX, S + 1, z), bs("minecraft:dark_oak_slab", type="bottom"))
    for z in range(fz0 + 2, fz0 + 4):
        d.set((BX, S, z), "minecraft:chain[axis=z]")
    TL = ((BX - 4, S, fz0 + 5), (BX - 3, S + 1, fz0 + 6))
    TR = ((BX + 3, S, fz0 + 5), (BX + 4, S + 1, fz0 + 6))
    for (a, _b) in (TL, TR):
        for x in (a[0], a[0] + 1):
            for z in (a[2], a[2] + 1):
                d.set((x, F, z), "minecraft:stripped_dark_oak_wood")
                d.set((x, S, z), "minecraft:dark_oak_pressure_plate")
    on = {"L": d.in_box(*TL, players=True), "R": d.in_box(*TR, players=True)}
    for k in range(8, 0, -1):                       # top-down, so one step lights one lamp
        side = "L" if k % 2 else "R"
        acts = [d.act_flag(f"heat{k}"), d.act_place([(lamps[k - 1], lit(True))]),
                d.act_sound("minecraft:block.fire.extinguish" if k < 8 else "minecraft:block.blastfurnace.fire_crackle",
                            pos=(BX, S + 1, fz0 + 2), volume=0.8 + 0.1 * k, pitch=0.6 + 0.08 * k)]
        if k in (3, 6):
            acts.append(d.act_spawn([((BX - 6, S, fz0 + 2), {"entity": "minecraft:magma_cube", "count": 1}),
                                     ((BX + 6, S, fz0 + 2), {"entity": "minecraft:magma_cube", "count": 1 if k == 3 else 2})]))
        other = "R" if side == "L" else "L"
        d.trigger(f"heat{k}", d.when(flags=[f"heat{k - 1}"] if k > 1 else [], entities=[on[side]],
                                     not_=d.when(any=[d.when(flags=[f"heat{k}"]), d.when(flags=["forged"]),
                                                      d.when(entities=[on[other]])])), acts)
    cool = [d.act_clear_flag(f"heat{k}") for k in range(1, 9)] + [d.act_place([(p, lit(False)) for p in lamps]),
            d.act_sound("minecraft:block.fire.extinguish", pos=(BX, S + 1, fz0 + 2), volume=1.5, pitch=0.5)]
    idle = d.when(flags=["heat1"], not_=d.when(any=[d.when(flags=["forged"]), d.when(entities=[on["L"]]), d.when(entities=[on["R"]])]))
    d.trigger("cool_idle", idle, cool, hold_ticks=40, message="The bellows sigh empty and the forge dims.")
    for s in ("L", "R"):
        d.trigger(f"cool_still_{s}", d.when(flags=["heat1"], entities=[on[s]], not_=d.when(flags=["forged"])), cool,
                  hold_ticks=70, message="The bellows stay squashed flat. The forge dims.")
    # Magma vents either side of the forge (the cubes come out of these).
    for x in (BX - 6, BX + 6):
        d.set((x, F, fz0 + 2), "minecraft:magma_block")
        d.set((x, S + 2, fz0 + 1), "minecraft:polished_blackstone_brick_wall")
    # The strongroom behind bars in the east wall.
    d.room((fx1, F, HZ - 3), (fx1 + 6, F + 5, HZ + 3), WALL, floor=FLOOR, ceiling=CEIL)
    for z in range(HZ - 1, HZ + 2):
        for y in range(S, S + 3):
            d.set((fx1, y, z), "minecraft:iron_bars[east=false,west=false,north=true,south=true]")
    d.chest((fx1 + 3, S, HZ - 1), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((fx1 + 3, S, HZ + 1), "west", loot_table="incursions:chests/loot/cinder_vault")
    d.set((fx1 + 3, S, HZ), GOLD)
    d.hanging_lantern(fx1 + 3, F + 5, HZ, chain=1)
    d.gate("strongroom", [((fx1, y, z), "minecraft:air") for z in range(HZ - 1, HZ + 2) for y in range(S, S + 3)],
           d.when(flags=["heat8"]), actions=[d.act_flag("forged")],
           message="The forge roars white. In the east wall, the strongroom bars grind upward.")
    # Racks, quench barrels and coal along the walls.
    for x in range(fx0 + 2, fx1 - 1, 3):
        if d.is_air((x, S, fz1 - 1)):
            d.set((x, S, fz1 - 1), "minecraft:barrel[facing=up]" if x % 2 else "minecraft:coal_block")
    for z in (fz0 + 3, fz1 - 4):
        d.set((fx0 + 2, S, z), "minecraft:smithing_table")
        d.set((fx1 - 2, S, z), "minecraft:anvil[facing=north]")
    d.set((BX - 3, S, fz1 - 4), "minecraft:water_cauldron[level=3]")
    d.set((BX + 3, S, fz1 - 4), "minecraft:water_cauldron[level=3]")
    d.set((BX, S, fz1 - 4), "minecraft:polished_blackstone_bricks")
    d.set((BX, S + 1, fz1 - 4), "minecraft:chain[axis=y]")
    d.lectern((fx0 + 2, S, HZ - 3), "east", "Bellows Rota", [
        "BELLOWS ROTA\n\nMarta and Gil this week.\n\nGil, it is a dance, not a nap. Left foot, right foot. The "
        "forge does not care how hard you stamp, only that you keep the time.",
        "The strongroom's cheap lock: it only lets go when the forge is as hot as it gets. Eight lamps, the "
        "old man says. I have only ever seen six.",
    ], author="The forge clerk")
    for x in (fx0 + 5, fx1 - 5):
        d.hanging_lantern(x, fy1, HZ + 3, chain=3)
    d.pots([(fx1 - 1, S, fz1 - 2), (fx1 - 2, S, fz1 - 2), (fx1 - 1, S, fz1 - 3)])
    d.open_area((BX - 5, S, fz0 + 3), (BX + 5, S, fz0 + 8), "the bellows floor")
    d.open_area((fx0 + 1, S, HZ - 1), (fx1 - 1, S, HZ + 1), "the walk from the door to the strongroom")

    # ================================================================== 5. Lock vestibule and the Vault (boss)
    vz0 = hz0 - 6
    d.room((CX - 5, F, vz0), (CX + 5, F + 7, hz0), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(CX - 4, vz0 + 1, CX + 4, hz0 - 1)
    lock_door(hz0)
    lock_door(vz0)
    d.opening((CX - 1, S, vz0), (CX + 1, S + 3, vz0), "inner vault door")
    d.open_area((CX - 3, S, vz0 + 1), (CX + 3, S, hz0 - 1), "the lock vestibule")
    for x in (CX - 4, CX + 4):
        d.set((x, S, vz0 + 3), "minecraft:polished_basalt[axis=y]")
        d.set((x, S + 1, vz0 + 3), "minecraft:soul_lantern[hanging=false]")
    rx0, rz0, rx1, rz1, ry1 = CX - 11, 12, CX + 11, vz0, F + 12
    d.room((rx0, F, rz0), (rx1, ry1, rz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(rx0 + 1, rz0 + 1, rx1 - 1, rz1 - 1)
    lock_door(vz0)
    d.opening((CX - 2, S, rz0), (CX + 2, S + 5, rz0), "heart anvil", reserve=False)
    wall_columns(rx0, rz0, rx1, rz1, ry1, step=5)
    # Gilded strongroom shelves along the side walls (between the columns): gold, ingots on display.
    for x in (rx0 + 1, rx1 - 1):
        for z in range(rz0 + 3, rz1 - 2):
            if d.is_air((x, S, z)):
                d.set((x, S, z), GOLD if z % 3 == 0 else "minecraft:polished_blackstone_bricks")
    # The heart on the great anvil: a stepped basalt dais under a gilded hood, lava falls either side.
    for step in range(3):
        for x in range(CX - 3 - step, CX + 4 + step):
            for y in range(S, S + 3 - step):
                d.set((x, y, rz0 + 1 + step), "minecraft:polished_blackstone")
            d.set((x, S + 2 - step, rz0 + 2 + step), bs("minecraft:polished_blackstone_stairs", facing="north"))
    for x in range(CX - 3, CX + 4):
        d.set((x, S + 2, rz0 + 1), "minecraft:polished_blackstone")
    d.set_heart((CX, S + 3, rz0 + 1))
    d.set((CX - 1, S + 3, rz0 + 1), "minecraft:anvil[facing=east]")
    d.set((CX + 1, S + 3, rz0 + 1), "minecraft:anvil[facing=east]")
    for x in range(CX - 2, CX + 3):
        d.set((x, S + 7, rz0 + 1), GOLD)
        d.set((x, S + 7, rz0 + 2), bs(STAIR, facing="north", half="top"))
    for y in range(S + 3, S + 7):
        d.set((CX - 2, y, rz0 + 1), "minecraft:chiseled_polished_blackstone")
        d.set((CX + 2, y, rz0 + 1), "minecraft:chiseled_polished_blackstone")
    # Lava falls behind glass-like iron bars either side of the dais.
    for sx in (-1, 1):
        x = CX + sx * 7
        for y in range(S, ry1):
            d.set((x, y, rz0), "minecraft:lava" if y > S else "minecraft:magma_block")
        d.set((x, ry1 - 1, rz0), "minecraft:lava")
        for y in range(S, ry1 - 1):
            d.set((x, y, rz0 + 1), "minecraft:iron_bars[east=false,west=false,north=false,south=false]")
        d.set((x - 1, S, rz0 + 1), "minecraft:polished_blackstone_bricks")
        d.set((x + 1, S, rz0 + 1), "minecraft:polished_blackstone_bricks")
    d.chest((CX - 5, S, rz0 + 2), "south", loot_table="incursions:chests/loot/cinder_vault_reliquary")
    d.chest((CX + 5, S, rz0 + 2), "south", loot_table="incursions:chests/loot/cinder_vault")
    for x in (CX - 5, CX + 5):
        d.hanging_lantern(x, ry1, rz0 + 9, chain=4, soul=True)
    d.hanging_lantern(CX, ry1, rz1 - 5, chain=4)
    d.pots([(rx0 + 1, S, rz1 - 1), (rx0 + 2, S, rz1 - 1), (rx1 - 1, S, rz1 - 1), (rx1 - 2, S, rz1 - 1)])
    # The quench troughs: two channels of water wall to wall across the vault. The Smith can't be hurt by
    # weapons (its iron is too hot to bite); drive it through a trough and the water cracks it. Three times.
    TROUGHS = [(rz0 + 6, rz0 + 8), (rz0 + 15, rz0 + 17)]
    for (za, zb) in TROUGHS:
        for x in range(rx0 + 1, rx1):
            for z in range(za, zb + 1):
                d.set((x, F - 1, z), "minecraft:polished_blackstone")
                d.set((x, F, z), "minecraft:water")
            d.set((x, F, za - 1), "minecraft:chiseled_polished_blackstone" if x % 4 == 0 else BORDER)
            d.set((x, F, zb + 1), "minecraft:chiseled_polished_blackstone" if x % 4 == 0 else BORDER)
    MIDZ = (TROUGHS[0][1] + TROUGHS[1][0]) // 2
    smith = {"entity": "cataclysm:ignited_revenant", "fallback": "minecraft:wither_skeleton", "count": 1,
             "name": "The Cinder Smith", "boss": True}
    hazards = [d.when(entities=[d.in_box((rx0 + 1, F, za), (rx1 - 1, S, zb), boss="smith")]) for za, zb in TROUGHS]
    script = d.boss_script(
        hits=3, hazards=hazards, return_to=(CX, S, MIDZ),
        after_hit=[d.act_sound("minecraft:block.fire.extinguish", pos=(CX, S, MIDZ), volume=3.0, pitch=0.5)],
        phases=[(0.67, [], "Steam pours off the Smith. It comes on faster, angrier."),
                (0.34, [], "The Smith's iron is cracked through. It calls the forge's last embers.")],
        abilities=[d.ability("aggro", every=20),
                   d.ability("leap", every=120, strength=1.1, from_phase=1),
                   d.ability("summon", every=300, max=3, from_phase=2,
                             mobs=[((CX - 8, S, MIDZ), {"entity": "minecraft:magma_cube", "count": 1}),
                                   ((CX + 8, S, MIDZ), {"entity": "minecraft:magma_cube", "count": 1})])],
    )
    d.encounter("smith", (rx0 + 1, S, rz0 + 1), (rx1 - 1, ry1 - 1, rz1 - 1), [
        [((CX, S, MIDZ), smith)],
    ], seal=[(x, y, vz0) for x in range(CX - 1, CX + 2) for y in range(S, S + 4)], required=True, boss=True,
        boss_bar="The Cinder Smith", boss_script=script,
        title="The Cinder Smith", cleared_message="The Smith's fire goes out in a last hiss of steam. The heart lies open.")
    d.open_area((rx0 + 1, S, rz0 + 1), (rx1 - 1, S, rz1 - 1), "the Smith's arena")

    d.skin("minecraft:blackstone")

    # ------------------------------------------------------------------ preview cameras
    d.view("overview", (110, 110, 115), (CX, 5, 45), ortho=36, clip_y=F + 6, caption="The whole vault from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 77), (CX, S + 1, 64), fov=75, caption="Arrival on the Ash Stair")
    d.view("forge", (CX, S + 3, hz1 - 1.5), (CX, S, hz0), fov=80, caption="The Forge Hall: the great hearth, the vault door beyond")
    d.view("forge_side", (CX + 10, S + 2, HZ + 6), (hx0, S + 1, HZ), fov=85, caption="The Forge Hall's west wall and the Slag Pit door")
    d.view("casting", (24.5, S + 4, 62.5), (12, F, 49), fov=85, caption="The Casting Floor: the slag trenches, three sluice wheels, the key bed (bottom left)")
    d.view("casting_top", (17, F + 26, 55), (17, F, 55), ortho=11, clip_y=F + 4, caption="The Casting Floor from above: crucible top right, the key bed at the bottom")
    d.view("keybed", (14.5, S + 2, 57), (15, S, pz1 + 3), fov=75, caption="The key bed and the barred alcove behind it")
    d.view("bellows", (fx0 + 9.5, S + 3, fz1 - 2), (fx0 + 9.5, S + 1.5, fz0), fov=80, caption="The Bellows Room: the forge, its eight heat lamps, the bellows and two treadles")
    d.view("strongroom", (fx0 + 4, S + 1.6, HZ), (fx1, S + 1, HZ), fov=75, caption="The strongroom bars in the east wall")
    d.view("cubby", (CX - 2, S + 1.6, 76.5), (ex0, S + 1.5, 76.5), fov=75, caption="Secret: the grille and cracked brick in the Ash Stair's west wall")
    d.view("store", (px0 + 5, S + 1.6, 57.5), (px0, S + 1, 57.5), fov=75, caption="Secret: the old banner on the Casting Floor's west wall")
    d.view("vestibule", (CX, S + 1.6, hz0 + 4), (CX, S + 1, vz0), fov=75, caption="The vault door: two Rift Locks")
    d.view("vault", (CX, S + 4, vz0 - 1.5), (CX, S + 2, rz0), fov=80, caption="The Vault: two quench troughs across the Smith's hall, the heart on the great anvil")
    return d
