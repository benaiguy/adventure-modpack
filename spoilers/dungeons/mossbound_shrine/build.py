"""The Mossbound Shrine: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A shrine-shard of Vael where pilgrims once brought relics. The forest grew in long ago; the Hollow's
dead walk it now. Light comes from glow berries hanging from the vaults.

Route: Pilgrims' Stair (arrival) -> the Nave (fight, seals) with two chapels either side:
  west  Kneeling Chapel: two pressure plates in front of two kneeling statues must be held at once
        (two players, or one player and a dropped item) -> the wall opens -> Rift Key + chest
  east  Vine Garden (optional): a lever hidden in the vines opens a root cage -> chest; spiders
  north Rift Lock -> the Reliquary: the Mossback (mini-boss, required) -> the heart + reliquary chest.
"""

F = 5           # floor level: blocks at y=F, players stand at y=S
S = F + 1
CX = 40         # the shrine's centre line (x)
NZ = 56         # the nave's centre line (z): side doors and chapels line up on it


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Mossbound Shrine", seed=1212)
    d.spec.update({
        "id": "loot/mossbound_shrine",
        "intro_title": "The Mossbound Shrine",
        "intro_subtitle": "The forest got here first.",
        "completion_title": "The shrine falls quiet",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 3,
        "min_tier": 0,
    })

    WALL = Mix(("minecraft:mossy_stone_bricks", 6), ("minecraft:stone_bricks", 5), ("minecraft:cracked_stone_bricks", 2),
               ("minecraft:mossy_cobblestone", 0.7))
    BASE = Mix(("minecraft:mossy_cobblestone", 3), ("minecraft:cobblestone", 1), ("minecraft:mossy_stone_bricks", 2))
    FLOOR = Mix(("minecraft:stone_bricks", 5), ("minecraft:mossy_stone_bricks", 4), ("minecraft:cracked_stone_bricks", 1),
                ("minecraft:moss_block", 1.2))
    BORDER = Mix(("minecraft:polished_andesite", 4), ("minecraft:andesite", 1))
    CEIL = Mix(("minecraft:stone_bricks", 4), ("minecraft:mossy_stone_bricks", 4), ("minecraft:moss_block", 1))
    TRIM = "minecraft:chiseled_stone_bricks"
    STAIR = "minecraft:mossy_stone_brick_stairs"
    BEAM = "minecraft:stripped_spruce_log"

    def zombie(n=1, extra=0, **kw):
        return {"entity": "minecraft:zombie", "count": n, "per_extra_player": extra, **kw}

    def skeleton(n=1, extra=0):
        return {"entity": "minecraft:skeleton", "count": n, "per_extra_player": extra}

    # ------------------------------------------------------------------ brushes
    def floor_pattern(x0, z0, x1, z1):
        """Andesite border ring, mossy brick field, moss creeping in."""
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                d.set((x, F, z), BORDER if x in (x0, x1) or z in (z0, z1) else FLOOR)

    def wall_pillar(x, z, y0, y1):
        for y in range(y0, y1):
            d.set((x, y, z), "minecraft:stone_bricks" if (y - y0) % 4 else "minecraft:chiseled_stone_bricks")
        d.set((x, y0, z), "minecraft:polished_andesite")
        d.set((x, y1 - 1, z), "minecraft:chiseled_stone_bricks")

    def wall_columns(x0, z0, x1, z1, y1, step=6, walls="nsew"):
        return d.wall_columns((x0, F, z0), (x1, F, z1), S, y1, wall_pillar, step=step, walls=walls)

    def berries(x, y_ceiling, z, length):
        """Glow berries hanging from the vault: the shrine's light."""
        for i in range(1, length):
            d.set((x, y_ceiling - i, z), "minecraft:cave_vines_plant[berries=" + ("true" if i % 2 == 0 else "false") + "]")
        d.set((x, y_ceiling - length, z), "minecraft:cave_vines[age=25,berries=true]")

    def roots_under(x0, z0, x1, z1, y_ceiling, chance):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, y_ceiling - 1, z)) and not d.is_air((x, y_ceiling, z)):
                    d.set((x, y_ceiling - 1, z), "minecraft:hanging_roots")  # sparse: they read as clutter in numbers

    def moss_carpet(x0, z0, x1, z1, chance):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, S, z)) and not d.is_air((x, F, z)):
                    d.set((x, S, z), "minecraft:moss_carpet")

    def planter(x, z, plant):
        d.set((x, S, z), "minecraft:moss_block")
        d.set((x, S + 1, z), plant)

    def statue(x, z, facing):
        """A kneeling pilgrim in pale stone on an andesite plinth, head bowed toward the shrine wall,
        moss settled on its shoulders."""
        d.set((x, S, z), "minecraft:polished_andesite")
        d.set((x, S + 1, z), "minecraft:polished_diorite")
        d.set((x, S + 2, z), bs("minecraft:polished_diorite_stairs", facing=facing, half="bottom"))
        d.set((x, S + 3, z), "minecraft:moss_carpet")

    def doorway_cells(a, b):
        (x0, y0, z0), (x1, y1, z1) = a, b
        return [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1) if d.is_air((x, y, z))]

    # ================================================================== 1. Pilgrims' Stair (arrival)
    ex0, ez0, ex1, ez1, ey1 = CX - 7, 72, CX + 7, 84, F + 7
    d.room((ex0, F, ez0), (ex1, ey1, ez1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(ex0 + 1, ez0 + 1, ex1 - 1, ez1 - 1)
    for z in range(ez0 + 1, ez1):              # a worn andesite path to the nave
        d.set((CX, F, z), "minecraft:polished_andesite")
    d.arch(CX - 1, S, ez0, 3, 4, "x", STAIR)
    d.opening((CX - 2, S, ez1), (CX + 2, S + 3, ez1), "offering niche", reserve=False)
    wall_columns(ex0, ez0, ex1, ez1, ey1, step=4)
    # The offering niche on the back wall: an altar under a moss hood, candles and flowers.
    for x in range(CX - 2, CX + 3):
        d.set((x, S + 3, ez1 - 1), bs(STAIR, facing="south", half="top"))
    for x in range(CX - 1, CX + 2):
        d.set((x, S, ez1 - 1), "minecraft:polished_andesite")
    d.set((CX, S + 1, ez1 - 1), "minecraft:candle[candles=3,lit=true]")
    d.set((CX - 1, S + 1, ez1 - 1), "minecraft:potted_azure_bluet")
    d.set((CX + 1, S + 1, ez1 - 1), "minecraft:potted_azure_bluet")
    d.set_entry((CX, S, 80))
    d.lectern((CX - 3, S, 79), "east", "A Pilgrim's Page", [
        "We came for the relics, as pilgrims always have.\n\nThe forest came too. It does not leave.\n\n"
        "The chapel to the west answers only to two who kneel together.",
        "Something big sleeps in the reliquary now, under a crown of flowers.\n\nThe key is with the kneelers.\n\n"
        "Do not wake it alone.",
    ], author="A pilgrim")
    berries(CX - 4, ey1, 77, 3)
    berries(CX + 4, ey1, 77, 3)
    berries(CX, ey1, 82, 2)
    d.pots([(ex0 + 1, S, ez1 - 1), (ex0 + 2, S, ez1 - 1), (ex0 + 1, S, ez1 - 2),
            (ex1 - 1, S, ez1 - 1), (ex1 - 2, S, ez1 - 1), (ex1 - 1, S, ez1 - 2)])
    moss_carpet(ex0 + 1, ez0 + 1, ex1 - 1, ez1 - 1, 0.12)
    roots_under(ex0 + 1, ez0 + 1, ex1 - 1, ez1 - 1, ey1, 0.02)

    # ================================================================== 2. The Nave (fight)
    nx0, nz0, nx1, nz1, ny1 = CX - 12, 40, CX + 12, 72, F + 12
    d.room((nx0, F, nz0), (nx1, ny1, nz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(nx0 + 1, nz0 + 1, nx1 - 1, nz1 - 1)
    for z in range(nz0 + 1, nz1):              # the pilgrims' path up the middle
        for x in (CX - 1, CX, CX + 1):
            d.set((x, F, z), "minecraft:polished_andesite" if x == CX else "minecraft:andesite")
    d.arch(CX - 1, S, ez0, 3, 4, "x", STAIR)               # re-cut the arrival door
    d.arch(nx0, S, NZ - 1, 3, 4, "z", STAIR)               # Kneeling Chapel
    d.arch(nx1, S, NZ - 1, 3, 4, "z", STAIR)               # Vine Garden
    d.opening((CX - 1, S, nz0), (CX + 1, S + 3, nz0), "Reliquary door")
    cols = wall_columns(nx0, nz0, nx1, nz1, ny1, step=6)
    # The colonnade: two rows of free-standing columns, mirrored about the path and the side doors,
    # spruce beams joining them across the nave and down each row.
    row_x = (CX - 6, CX + 6)
    row_z = (NZ - 10, NZ - 5, NZ + 5, NZ + 10)
    for x in row_x:
        for z in row_z:
            d.set((x, S, z), "minecraft:polished_andesite")
            for y in range(S + 1, ny1 - 1):
                d.set((x, y, z), "minecraft:chiseled_stone_bricks" if (y - S) % 4 == 0 else "minecraft:stone_bricks")
            d.set((x, ny1 - 1, z), "minecraft:chiseled_stone_bricks")
    for z in row_z:
        for x in range(nx0 + 1, nx1):
            if x not in row_x:
                d.set((x, ny1 - 1, z), bs(BEAM, axis="x"))
    for x in row_x:
        for z in range(nz0 + 1, nz1):
            if z not in row_z:
                d.set((x, ny1 - 1, z), bs(BEAM, axis="z"))
    # Glow berries between the beams, roots and moss everywhere.
    for x in (CX - 9, CX, CX + 9):
        for z in (NZ - 13, NZ - 8, NZ, NZ + 8, NZ + 13):
            berries(x, ny1, z, 3 if x == CX else 5)
    roots_under(nx0 + 1, nz0 + 1, nx1 - 1, nz1 - 1, ny1, 0.02)
    # Planters with azaleas between the columns, mirrored.
    for x in row_x:
        for z in (NZ - 3, NZ + 3):
            planter(x, z, "minecraft:flowering_azalea" if z < NZ else "minecraft:azalea")
    # Pews facing the reliquary door.
    for x in list(range(CX - 10, CX - 7)) + list(range(CX + 8, CX + 11)):
        for z in (NZ + 7, NZ + 12):
            d.set((x, S, z), bs("minecraft:spruce_stairs", facing="south"))
    d.pots([(nx0 + 1, S, nz0 + 1), (nx0 + 2, S, nz0 + 1), (nx0 + 1, S, nz0 + 2),
            (nx1 - 1, S, nz0 + 1), (nx1 - 2, S, nz0 + 1), (nx1 - 1, S, nz0 + 2),
            (nx0 + 1, S, nz1 - 1), (nx1 - 1, S, nz1 - 1)])
    moss_carpet(nx0 + 1, nz0 + 1, nx1 - 1, nz1 - 1, 0.10)
    d.scatter((nx0 + 1, S, nz0 + 1), (nx1 - 1, S, nz1 - 1), "minecraft:fern", 0.02)
    # The Reliquary door: a Rift Lock framed in chiseled stone under a hood of mossy stairs.
    for y in range(S, S + 4):
        for x in range(CX - 1, CX + 2):
            d.set((x, y, nz0), "incursions:rift_lock")
    for y in range(S, S + 5):
        d.set((CX - 2, y, nz0), "minecraft:chiseled_stone_bricks")
        d.set((CX + 2, y, nz0), "minecraft:chiseled_stone_bricks")
    for x in range(CX - 1, CX + 2):
        d.set((x, S + 4, nz0), "minecraft:chiseled_stone_bricks")
    d.encounter("nave", (nx0 + 1, S, nz0 + 1), (nx1 - 1, ny1 - 1, nz1 - 6), [
        [((CX - 6, S, NZ - 7), zombie()), ((CX + 6, S, NZ - 7), zombie(1, 1)), ((CX, S, nz0 + 3), skeleton())],
        [((CX - 9, S, nz0 + 3), zombie(1, 1, equipment={"mainhand": "minecraft:stone_sword"})),
         ((CX + 9, S, nz0 + 3), skeleton()), ((CX, S, NZ - 2), {"entity": "minecraft:spider", "count": 1})],
    ], seal=doorway_cells((CX - 1, S, ez0), (CX + 1, S + 3, ez0)) + doorway_cells((nx0, S, NZ - 1), (nx0, S + 3, NZ + 1))
        + doorway_cells((nx1, S, NZ - 1), (nx1, S + 3, NZ + 1)),
        title="The overgrown stir", cleared_message="The nave is still again.")

    # ================================================================== 3. The Kneeling Chapel (west)
    wx0, wz0, wx1, wz1, wy1 = nx0 - 16, NZ - 8, nx0, NZ + 8, F + 8
    d.room((wx0, F, wz0), (wx1, wy1, wz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(wx0 + 1, wz0 + 1, wx1 - 1, wz1 - 1)
    d.arch(nx0, S, NZ - 1, 3, 4, "z", STAIR)
    d.opening((wx0, S, NZ - 1), (wx0, S + 2, NZ + 1), "shrine wall")
    wall_columns(wx0, wz0, wx1, wz1, wy1, step=5, walls="ns")
    # Two kneeling pilgrims face the shrine wall, a wooden pressure plate before each (wood: a dropped
    # item holds it down too, so a lone player can still do it).
    plates = []
    for z in (NZ - 4, NZ + 4):
        statue(wx0 + 2, z, "east")
        d.set((wx0 + 4, S, z), "minecraft:oak_pressure_plate[powered=false]")
        plates.append((wx0 + 4, S, z))
        d.set((wx0 + 2, S + 4, z), "minecraft:air")
        berries(wx0 + 2, wy1, z, 2)
    # The shrine wall: a panel of chiseled stone that slides away.
    for z in range(NZ - 1, NZ + 2):
        for y in range(S, S + 3):
            d.set((wx0, y, z), "minecraft:chiseled_stone_bricks")
    for z in range(NZ - 2, NZ + 3):
        d.set((wx0, S + 3, z), "minecraft:polished_andesite")
    d.room((wx0 - 6, F, NZ - 3), (wx0, F + 5, NZ + 3), WALL, floor=FLOOR, ceiling=CEIL)
    for z in range(NZ - 1, NZ + 2):
        for y in range(S, S + 3):
            d.set((wx0, y, z), "minecraft:chiseled_stone_bricks")
    d.chest((wx0 - 3, S, NZ - 1), "east", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((wx0 - 3, S, NZ + 1), "east", loot_table="incursions:chests/loot/mossbound_shrine")
    d.set((wx0 - 3, S, NZ), "minecraft:candle[candles=4,lit=true]")
    d.hanging_lantern(wx0 - 3, F + 5, NZ, chain=1)
    d.gate("kneelers", [((wx0, y, z), "minecraft:air") for z in range(NZ - 1, NZ + 2) for y in range(S, S + 3)],
           {"blocks": [(p, "minecraft:oak_pressure_plate", {"powered": "true"}) for p in plates]},
           message="Stone grinds on stone. The shrine wall sinks into the floor.")
    d.lectern((wx1 - 3, S, NZ + 3), "west", "The Kneeling Chapel", [
        "Here the pilgrims knelt two by two.\n\nThe wall heard them only when both knelt at once.\n\n"
        "One alone, it ignores. Bring a friend, or leave something of yours in the other's place.",
    ], author="A pilgrim")
    berries(wx0 + 8, wy1, NZ, 3)
    d.pots([(wx1 - 1, S, wz0 + 1), (wx1 - 2, S, wz0 + 1), (wx1 - 1, S, wz1 - 1), (wx1 - 2, S, wz1 - 1)])
    moss_carpet(wx0 + 5, wz0 + 1, wx1 - 1, wz1 - 1, 0.12)
    roots_under(wx0 + 1, wz0 + 1, wx1 - 1, wz1 - 1, wy1, 0.02)

    # ================================================================== 4. The Vine Garden (east, optional)
    gx0, gz0, gx1, gz1, gy1 = nx1, NZ - 8, nx1 + 16, NZ + 8, F + 9
    gcx = (gx0 + gx1) // 2
    d.room((gx0, F, gz0), (gx1, gy1, gz1), WALL, floor="minecraft:moss_block", ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    d.arch(nx1, S, NZ - 1, 3, 4, "z", STAIR)
    d.opening((gcx - 1, S, gz0), (gcx + 1, S + 2, gz0), "root cage")
    d.opening((gcx - 1, S, gz1), (gcx + 1, S + 2, gz1), "fern niche", reserve=False)
    wall_columns(gx0, gz0, gx1, gz1, gy1, step=5, walls="ns")
    # A stone path in a plus, a dry fountain at the crossing, flower beds in the quarters.
    for x in range(gx0 + 1, gx1):
        d.set((x, F, NZ), "minecraft:polished_andesite")
    for z in range(gz0 + 1, gz1):
        d.set((gcx, F, z), "minecraft:polished_andesite")
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if dx or dz:
                d.set((gcx + dx, S, NZ + dz), bs("minecraft:mossy_stone_brick_slab", type="bottom"))
    d.set((gcx, S, NZ), "minecraft:mossy_stone_bricks")
    d.set((gcx, S + 1, NZ), "minecraft:potted_flowering_azalea_bush")
    for sx in (-1, 1):
        for sz in (-1, 1):
            for i in range(2, 6):
                for j in range(2, 6):
                    x, z = gcx + sx * i, NZ + sz * j
                    if (i + j) % 3 == 0:
                        planter(x, z, d.rng.choice(["minecraft:azalea", "minecraft:flowering_azalea", "minecraft:fern"]))
                    elif d.rng.random() < 0.5:
                        d.set((x, S, z), d.rng.choice(["minecraft:short_grass", "minecraft:fern", "minecraft:lily_of_the_valley",
                                                       "minecraft:blue_orchid", "minecraft:moss_carpet"]))
    # The east wall is a curtain of vines; somewhere in it, a lever.
    lever = (gx1 - 1, S + 1, NZ + 3)
    for z in range(gz0 + 1, gz1):
        for y in range(S, gy1 - 1):
            if (gx1 - 1, y, z) != lever and d.rng.random() < 0.85:
                d.set((gx1 - 1, y, z), "minecraft:vine[east=true]")
    d.set(lever, "minecraft:lever[face=wall,facing=west,powered=false]")
    d.reserve((gx1 - 2, S, NZ + 2), (gx1 - 2, S + 1, NZ + 4), "standing room in front of the vine lever")
    # The root cage in the north wall: mangrove roots over an alcove with a chest.
    d.room((gcx - 2, F, gz0 - 5), (gcx + 2, F + 5, gz0), WALL, floor=FLOOR, ceiling=CEIL)
    for x in range(gcx - 1, gcx + 2):
        for y in range(S, S + 3):
            d.set((x, y, gz0), "minecraft:mangrove_roots")
    d.chest((gcx, S, gz0 - 3), "south", loot_table="incursions:chests/loot/mossbound_shrine")
    d.set((gcx - 1, S, gz0 - 3), "minecraft:moss_carpet")
    d.set((gcx + 1, S, gz0 - 3), "minecraft:moss_carpet")
    berries(gcx, F + 5, gz0 - 2, 1)
    d.gate("root_cage", [((x, y, gz0), "minecraft:air") for x in range(gcx - 1, gcx + 2) for y in range(S, S + 3)],
           {"blocks": [(lever, "minecraft:lever", {"powered": "true"})]},
           message="The roots shudder and pull back into the stone.")
    # The fern niche opposite, so the garden stays symmetric.
    d.room((gcx - 2, F, gz1), (gcx + 2, F + 5, gz1 + 3), WALL, floor="minecraft:moss_block", ceiling=CEIL)
    d.clear((gcx - 1, S, gz1), (gcx + 1, S + 2, gz1))
    for x in range(gcx - 1, gcx + 2):
        for z in range(gz1 + 1, gz1 + 3):
            d.set((x, S, z), "minecraft:fern" if (x + z) % 2 else "minecraft:large_fern[half=lower]")
            if (x + z) % 2 == 0:
                d.set((x, S + 1, z), "minecraft:large_fern[half=upper]")
    d.lectern((gx0 + 3, S, NZ - 3), "east", "Gardener's Note", [
        "Pruned the east wall again. Third time this moon.\n\nLeft the cage lever in there somewhere. "
        "The vines will have it by now.\n\nIf you find it, the roots will let go of my good chest.",
    ], author="The gardener")
    for x in (gcx - 5, gcx + 5):
        for z in (NZ - 5, NZ + 5):
            berries(x, gy1, z, 3)
    roots_under(gx0 + 1, gz0 + 1, gx1 - 1, gz1 - 1, gy1, 0.03)
    d.encounter("garden", (gx0 + 2, S, gz0 + 1), (gx1 - 1, gy1 - 1, gz1 - 1), [
        [((gcx + 4, S, NZ - 4), {"entity": "minecraft:spider", "count": 1}),
         ((gcx + 4, S, NZ + 4), {"entity": "minecraft:spider", "count": 1, "per_extra_player": 1}),
         ((gcx + 6, S, NZ), zombie())],
    ], title="Something rustles in the beds")

    # ================================================================== 5. The Reliquary (boss)
    rx0, rz0, rx1, rz1, ry1 = CX - 10, 18, CX + 10, nz0, F + 12
    d.room((rx0, F, rz0), (rx1, ry1, rz1), WALL, floor=FLOOR, ceiling=CEIL, base=BASE, trim=TRIM, cornice=STAIR)
    floor_pattern(rx0 + 1, rz0 + 1, rx1 - 1, rz1 - 1)
    for y in range(S, S + 4):                 # the lock seen from inside
        for x in range(CX - 1, CX + 2):
            d.set((x, y, nz0), "incursions:rift_lock")
    for y in range(S, S + 5):
        d.set((CX - 2, y, nz0), "minecraft:chiseled_stone_bricks")
        d.set((CX + 2, y, nz0), "minecraft:chiseled_stone_bricks")
    for x in range(CX - 1, CX + 2):
        d.set((x, S + 4, nz0), "minecraft:chiseled_stone_bricks")
    d.opening((CX - 2, S, rz0), (CX + 2, S + 5, rz0), "heart shrine", reserve=False)
    wall_columns(rx0, rz0, rx1, rz1, ry1, step=5)
    # The heart on a three-step dais against the north wall, under a great tree of roots.
    for step in range(3):
        for x in range(CX - 3 - step, CX + 4 + step):
            d.set((x, S + 2 - step, rz0 + 1 + step), "minecraft:polished_andesite")
            d.set((x, S + 2 - step, rz0 + 2 + step), bs("minecraft:andesite_stairs", facing="north"))
            for y in range(S, S + 2 - step):
                d.set((x, y, rz0 + 1 + step), "minecraft:polished_andesite")
    for x in range(CX - 3, CX + 4):
        d.set((x, S + 2, rz0 + 1), "minecraft:polished_andesite")
    d.set_heart((CX, S + 3, rz0 + 1))
    for x in (CX - 2, CX + 2):
        d.set((x, S + 3, rz0 + 1), "minecraft:candle[candles=4,lit=true]")
    for y in range(S + 4, ry1):
        d.set((CX, y, rz0 + 1), "minecraft:mangrove_roots" if y < ry1 - 1 else "minecraft:muddy_mangrove_roots")
    for x in (CX - 1, CX + 1):
        for y in range(S + 6, ry1):
            d.set((x, y, rz0 + 1), "minecraft:mangrove_roots")
    d.set((CX - 2, ry1 - 1, rz0 + 1), "minecraft:mangrove_roots")
    d.set((CX + 2, ry1 - 1, rz0 + 1), "minecraft:mangrove_roots")
    # Reliquary chests either side of the dais.
    d.chest((CX - 7, S, rz0 + 2), "south", loot_table="incursions:chests/loot/mossbound_shrine_reliquary")
    d.chest((CX + 7, S, rz0 + 2), "south", loot_table="incursions:chests/loot/mossbound_shrine")
    for x in (CX - 7, CX + 7):
        d.set((x, S + 1, rz0 + 1), "minecraft:polished_andesite")
        d.set((x, S, rz0 + 1), "minecraft:polished_andesite")
        d.set((x, S + 2, rz0 + 1), "minecraft:potted_flowering_azalea_bush")
    for x in (CX - 6, CX + 6):
        for z in (rz0 + 9, rz1 - 6):
            berries(x, ry1, z, 4)
    berries(CX, ry1, rz1 - 9, 3)
    d.pots([(rx0 + 1, S, rz1 - 1), (rx0 + 2, S, rz1 - 1), (rx0 + 1, S, rz1 - 2),
            (rx1 - 1, S, rz1 - 1), (rx1 - 2, S, rz1 - 1), (rx1 - 1, S, rz1 - 2)])
    moss_carpet(rx0 + 1, rz0 + 5, rx1 - 1, rz1 - 1, 0.15)
    roots_under(rx0 + 1, rz0 + 1, rx1 - 1, rz1 - 1, ry1, 0.03)
    mossback = {"entity": "minecraft:zombie", "count": 1, "name": "The Mossback", "health_multiplier": 4.0,
                "equipment": {"head": "minecraft:flowering_azalea", "mainhand": "minecraft:iron_sword"}}
    d.encounter("mossback", (rx0 + 1, S, rz0 + 1), (rx1 - 1, ry1 - 1, rz1 - 1), [
        [((CX, S, rz0 + 9), mossback), ((CX - 6, S, rz0 + 6), zombie()), ((CX + 6, S, rz0 + 6), zombie(1, 1))],
        [((CX - 6, S, rz0 + 6), skeleton()), ((CX + 6, S, rz0 + 6), skeleton(1, 1))],
    ], seal=[(x, y, nz0) for x in range(CX - 1, CX + 2) for y in range(S, S + 4)], required=True, boss=True,
        title="The Mossback wakes", cleared_message="The Mossback crumbles into loam. The heart lies open.")

    d.skin("minecraft:stone_bricks")

    # ------------------------------------------------------------------ preview cameras
    d.view("overview", (110, 110, 120), (CX, 5, 52), ortho=34, clip_y=F + 6, caption="The whole shrine from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 81), (CX, S + 1, 70), fov=75, caption="Arrival on the Pilgrims' Stair")
    d.view("arrival_back", (CX, S + 1.6, 76), (CX, S + 1.5, 84), fov=80, caption="The offering niche behind the arrival point")
    d.view("nave", (CX, S + 2.5, 70), (CX, S + 1, 41), fov=80, caption="The Nave: colonnade, glow berries, the Rift Lock at the far end")
    d.view("nave_side", (CX + 9, S + 2, NZ), (nx0, S + 2, NZ), fov=85, caption="The Nave's west wall: the Kneeling Chapel door, framed")
    d.view("kneeling", (nx0 - 1, S + 1.6, NZ), (wx0, S + 1, NZ), fov=80, caption="The Kneeling Chapel: two statues, two plates, the shrine wall")
    d.view("garden", (nx1 + 1, S + 1.6, NZ), (gx1, S + 1, NZ), fov=80, caption="The Vine Garden; the lever is in the vines")
    d.view("garden_cage", (gcx, S + 2, NZ + 5), (gcx, S + 1, gz0), fov=75, caption="The root cage in the garden's north wall")
    d.view("reliquary", (CX, S + 3, nz0 - 1.5), (CX, S + 2, rz0), fov=80, caption="The Reliquary: the Mossback's hall, the heart on its dais")
    return d
