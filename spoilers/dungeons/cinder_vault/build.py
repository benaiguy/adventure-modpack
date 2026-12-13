"""The Cinder Vault: a loot dungeon (no story), from difficulty tier 1. Won random rifts sometimes hold
open into it.

A smithy-shard of Vael: a forge-hall and the strongroom where its smiths kept their best work. It
burned when the shard broke away and never quite went out.

Route: Ash Stair (arrival) -> the Forge Hall (fight, seals; a blaze joins the second wave) with two wings:
  west  Slag Pit: basalt pillars climb out of a pit of soul soil to a high ledge -> Rift Key
        (a fall costs a little and a ladder back)
  east  Furnace Room: light all three blast furnaces at once (coal and raw iron in the bin) -> the
        strongroom bars lift -> Rift Key + chest
  north two Rift Locks -> the Vault: the Cinder Smith (mini-boss, required) -> the heart + reliquary chest.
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
    d.lectern((CX - 3, S, 75), "east", "Forge Ledger", [
        "Strongroom keys: one with the pit crew (they will have climbed up to the high shelf again), "
        "one in the furnace room strongroom.",
        "Furnace room strongroom: all three furnaces burning together, or the bars stay down. "
        "Coal and iron in the bin.\n\nThe Smith does not like visitors.",
    ], author="The forge clerk")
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

    # ================================================================== 3. The Slag Pit (west)
    PIT = F - 6
    px0, pz0, px1, pz1, py1 = hx0 - 18, HZ - 9, hx0, HZ + 9, F + 13
    d.room((px0, PIT, pz0), (px1, py1, pz1), WALL, floor="minecraft:soul_soil", ceiling=CEIL, base=BASE)
    d.arch(hx0, S, HZ - 1, 3, 4, "z", STAIR)
    # The landing inside the door, solid down to the pit floor.
    for x in range(px1 - 3, px1):
        for z in range(pz0 + 1, pz1):
            for y in range(PIT + 1, F):
                d.set((x, y, z), "minecraft:polished_basalt[axis=y]" if (x + z) % 4 == 0 else "minecraft:blackstone")
            d.set((x, F, z), FLOOR)
    # A low wall along the landing's edge, with a gap at the ladder.
    for z in range(pz0 + 1, pz1):
        if z in (HZ - 1, HZ, HZ + 1):
            continue
        end = z in (pz0 + 1, HZ - 2, HZ + 2, pz1 - 1)
        d.set((px1 - 3, S, z), wall_block("minecraft:polished_blackstone_wall", post=end,
                                          north=z not in (pz0 + 1, HZ + 2), south=z not in (HZ - 2, pz1 - 1)))
    # Ladder up from the pit floor to the landing.
    for y in range(PIT + 1, F + 1):
        d.set((px1 - 4, y, HZ), "minecraft:ladder[facing=west]")
    d.set((px1 - 3, S, HZ), "minecraft:air")
    # The high shelf across the far wall: the key chest on it.
    SHELF = F + 5
    for x in range(px0 + 1, px0 + 4):
        for z in range(HZ - 3, HZ + 4):
            d.set((x, SHELF, z), "minecraft:polished_blackstone_bricks")
            for y in range(PIT + 1, SHELF):
                d.set((x, y, z), "minecraft:blackstone")
    d.chest((px0 + 1, SHELF + 1, HZ), "east", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((px0 + 1, SHELF + 1, HZ - 2), "east", loot_table="incursions:chests/loot/cinder_vault")
    d.set((px0 + 1, SHELF + 1, HZ + 2), "minecraft:lantern[hanging=false]")
    # Basalt pillars climbing out of the pit toward the shelf.
    path = [(px1 - 6, F, HZ + 2), (px1 - 8, F + 1, HZ + 3), (px1 - 10, F + 2, HZ + 2), (px1 - 12, F + 3, HZ),
            (px1 - 14, F + 4, HZ - 2)]
    for i, (x, y, z) in enumerate(path):
        for yy in range(PIT + 1, y):
            d.set((x, yy, z), "minecraft:basalt[axis=y]")
        d.set((x, y, z), "minecraft:polished_basalt[axis=y]" if i % 2 else "minecraft:chiseled_polished_blackstone")
        d.reserve((x, y + 1, z), (x, y + 2, z), f"head room over pit pillar {i + 1}")
    # A few smouldering magma blocks down in the pit.
    d.scatter((px0 + 4, PIT, pz0 + 1), (px1 - 5, PIT, pz1 - 1), "minecraft:magma_block", 0.06, only_air=False, need_floor=False)
    d.lectern((px1 - 2, S, HZ - 4), "west", "Pit Crew Notice", [
        "Shelf is for the strongroom key and NOTHING ELSE.\n\nYou climb up, you climb down. "
        "Fall in, use the ladder. Mind the hot spots.",
    ], author="The forge clerk")
    for z in (HZ - 5, HZ + 5):
        d.hanging_lantern(px0 + 8, py1, z, chain=5)
    d.hanging_lantern(px0 + 2, py1, HZ, chain=4)
    d.encounter("pit", (px0 + 1, PIT + 1, pz0 + 1), (px1 - 4, PIT + 4, pz1 - 1), [
        [((px0 + 6, PIT + 1, HZ - 6), skeleton()), ((px0 + 6, PIT + 1, HZ + 6), skeleton(1, 1))],
    ], title="Bones stir in the slag")

    # ================================================================== 4. The Furnace Room (east)
    fx0, fz0, fx1, fz1, fy1 = hx1, HZ - 9, hx1 + 18, HZ + 9, F + 9
    d.room((fx0, F, fz0), (fx1, fy1, fz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(fx0 + 1, fz0 + 1, fx1 - 1, fz1 - 1)
    d.arch(hx1, S, HZ - 1, 3, 4, "z", STAIR)
    d.opening((fx1, S, HZ - 1), (fx1, S + 2, HZ + 1), "strongroom bars")
    wall_columns(fx0, fz0, fx1, fz1, fy1, step=5, walls="ns")
    # Three blast furnaces on the north wall, each under a hood, each lit with its own copper chimney.
    furnaces = []
    for x in (fx0 + 5, fx0 + 9, fx0 + 13):
        d.set((x, S, fz0 + 1), "minecraft:blast_furnace[facing=south,lit=false]")
        furnaces.append((x, S, fz0 + 1))
        d.set((x, S + 1, fz0 + 1), "minecraft:polished_blackstone_bricks")
        d.set((x, S + 2, fz0 + 1), bs("minecraft:polished_blackstone_brick_stairs", facing="north", half="bottom"))
        for y in range(S + 3, fy1):
            d.set((x, y, fz0 + 1), "minecraft:waxed_cut_copper" if y % 2 else "minecraft:waxed_exposed_cut_copper")
        d.reserve((x, S, fz0 + 2), (x, S + 1, fz0 + 2), f"room to use the furnace at x={x}")
    # The fuel bin by the door: coal and raw iron for the furnaces.
    d.chest((fx0 + 2, S, HZ + 4), "east", items=[
        {"slot": 10, "id": "minecraft:coal", "count": 16},
        {"slot": 12, "id": "minecraft:raw_iron", "count": 12},
        {"slot": 14, "id": "minecraft:coal", "count": 16},
        {"slot": 16, "id": "minecraft:raw_iron", "count": 12},
    ])
    d.lectern((fx0 + 2, S, HZ - 4), "east", "Strongroom Orders", [
        "The strongroom opens for one thing only: all three furnaces burning at once.\n\n"
        "Ore in the top, coal in the bottom. Do it quickly, the coal does not last.",
    ], author="The forge clerk")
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
           {"blocks": [(p, "minecraft:blast_furnace", {"lit": "true"}) for p in furnaces]},
           message="All three furnaces roar. The strongroom bars grind upward.")
    for x in (fx0 + 7, fx0 + 11):
        d.hanging_lantern(x, fy1, HZ, chain=3)
    d.pots([(fx1 - 1, S, fz1 - 1), (fx1 - 2, S, fz1 - 1), (fx1 - 1, S, fz1 - 2)])

    # ================================================================== 5. Lock vestibule and the Vault (boss)
    vz0 = hz0 - 6
    d.room((CX - 5, F, vz0), (CX + 5, F + 7, hz0), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(CX - 4, vz0 + 1, CX + 4, hz0 - 1)
    lock_door(hz0)
    lock_door(vz0)
    d.opening((CX - 1, S, vz0), (CX + 1, S + 3, vz0), "inner vault door")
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
    smith = {"entity": "minecraft:wither_skeleton", "count": 1, "name": "The Cinder Smith", "health_multiplier": 3.0,
             "equipment": {"mainhand": "minecraft:stone_sword", "head": "minecraft:iron_helmet"}}
    d.encounter("smith", (rx0 + 1, S, rz0 + 1), (rx1 - 1, ry1 - 1, rz1 - 1), [
        [((CX, S, rz0 + 10), smith), ((CX - 6, S, rz0 + 12), husk()), ((CX + 6, S, rz0 + 12), husk(1, 1))],
        [((CX - 8, S, rz0 + 6), skeleton()), ((CX + 8, S, rz0 + 6), skeleton(1, 1))],
    ], seal=[(x, y, vz0) for x in range(CX - 1, CX + 2) for y in range(S, S + 4)], required=True, boss=True,
        title="The Cinder Smith", cleared_message="The Smith's fire goes out. The heart lies open.")

    d.skin("minecraft:blackstone")

    # ------------------------------------------------------------------ preview cameras
    d.view("overview", (110, 110, 115), (CX, 5, 45), ortho=36, clip_y=F + 6, caption="The whole vault from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 77), (CX, S + 1, 64), fov=75, caption="Arrival on the Ash Stair")
    d.view("forge", (CX, S + 3, hz1 - 1.5), (CX, S, hz0), fov=80, caption="The Forge Hall: the great hearth, the vault door beyond")
    d.view("forge_side", (CX + 10, S + 2, HZ + 6), (hx0, S + 1, HZ), fov=85, caption="The Forge Hall's west wall and the Slag Pit door")
    d.view("pit", (px1 - 2, S + 2, HZ + 6), (px0 + 2, F, HZ - 2), fov=85, caption="The Slag Pit: basalt pillars up to the key shelf")
    d.view("furnaces", (fx0 + 9, S + 2, HZ + 6), (fx0 + 9, S + 1, fz0), fov=80, caption="The Furnace Room: three blast furnaces to light")
    d.view("strongroom", (fx0 + 4, S + 1.6, HZ), (fx1, S + 1, HZ), fov=75, caption="The strongroom bars in the east wall")
    d.view("vestibule", (CX, S + 1.6, hz0 + 4), (CX, S + 1, vz0), fov=75, caption="The vault door: two Rift Locks")
    d.view("vault", (CX, S + 3, vz0 - 1.5), (CX, S + 2, rz0), fov=80, caption="The Vault: the Cinder Smith's hall, the heart on the great anvil")
    return d
