"""The Mossbound Shrine: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A shrine-shard of Vael where pilgrims once brought relics. The forest grew in long ago; the Hollow's
dead walk it now. Light comes from glow berries hanging from the vaults.

Size S. Route: Pilgrims' Stair (arrival) -> the Nave (fight + two spawners on root shrines; seals until
both are smashed) with two chapels either side:
  west  Kneeling Chapel: two pressure plates in front of two kneeling statues must be held at once
        (two players, or one player and a dropped item) -> the wall opens -> Rift Key + chest + Aldo's note
  east  Vine Garden (optional): five root knots in the vine wall; the three under weeping spore blossoms
        are gate-roots (cut all three: the root cage opens -> chest), the two dry ones are thorn-roots
        (cutting one wakes spiders)
  north Rift Lock -> the Reliquary: the Mossback, an iron golem weapons can't hurt. Three moss boulders
        hang over the hall; break a boulder's post (west, east) or shoot its rotten beam (north) while the
        Mossback stands beneath: three crushes and it's down. A missed boulder is hung again after 10 s.
Secrets: the hollow behind the rooted crack in the arrival hall; the loft up the glow-berry vine in the
nave; the grotto behind the tall ferns in the garden's fern niche.
Hints: the pilgrim's diary (pilgrim law: two by two; Aldo "hung the roof over it"), Tomas's note in the
chapel, Aldo's note behind the shrine wall (never knock the posts), the gardener's note (blossoms).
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
        "size": "S",
    })
    SECRET_LOOT = "incursions:chests/loot/mossbound_shrine_reliquary"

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
    d.open_area((CX - 1, S, ez0), (CX + 1, S, ez1), "the path from the arrival to the nave")
    d.arch(CX - 1, S, ez0, 3, 4, "x", STAIR)
    d.opening((CX - 2, S, ez1), (CX + 2, S + 3, ez1), "offering niche", reserve=False)
    # Secret: roots have pushed through a crack in the west wall from a hollow behind it.
    d.opening((ex0, S, 79), (ex0, S + 1, 79), "rooted crack", axis="z")
    d.opening((ex1, S, 79), (ex1, S + 1, 79), "shrine of the east wall", axis="z", reserve=False)
    wall_columns(ex0, ez0, ex1, ez1, ey1, step=4)
    d.room((ex0 - 5, F, 77), (ex0, F + 4, 81), WALL, floor=FLOOR, ceiling=CEIL)
    for y in (S, S + 1):
        d.set((ex0, y, 79), "minecraft:cracked_stone_bricks")
    d.breakable("rooted_crack", [(ex0, S, 79), (ex0, S + 1, 79)], hits=3)
    d.set((ex0 + 1, S + 2, 79), "minecraft:hanging_roots")       # roots spill out of the crack above it
    d.set((ex0, S + 2, 79), "minecraft:rooted_dirt")
    d.chest((ex0 - 4, S, 79), "east", loot_table=SECRET_LOOT)
    d.set((ex0 - 4, S, 78), "minecraft:moss_carpet")
    d.set((ex0 - 4, S, 80), "minecraft:moss_carpet")
    d.set((ex0 - 3, S, 78), "minecraft:candle[candles=2,lit=true]")
    for z in range(78, 81):
        d.set((ex0 - 2, F + 4 - 1, z), "minecraft:hanging_roots")
    d.secret("rooted_hollow", (ex0 - 4, S, 78), (ex0 - 1, S + 1, 80), message="A pilgrim's hidden cache, sealed in by the roots.")
    # The east wall answers the crack with a little shrine, so the hall stays symmetric.
    d.set((ex1, S, 79), "minecraft:chiseled_stone_bricks")
    d.set((ex1, S + 1, 79), "minecraft:chiseled_stone_bricks")
    d.set((ex1 - 1, S, 79), "minecraft:polished_andesite")
    d.set((ex1 - 1, S + 1, 79), "minecraft:candle[candles=2,lit=true]")
    # The offering niche on the back wall: an altar under a moss hood, candles and flowers.
    for x in range(CX - 2, CX + 3):
        d.set((x, S + 3, ez1 - 1), bs(STAIR, facing="south", half="top"))
    for x in range(CX - 1, CX + 2):
        d.set((x, S, ez1 - 1), "minecraft:polished_andesite")
    d.set((CX, S + 1, ez1 - 1), "minecraft:candle[candles=3,lit=true]")
    d.set((CX - 1, S + 1, ez1 - 1), "minecraft:potted_azure_bluet")
    d.set((CX + 1, S + 1, ez1 - 1), "minecraft:potted_azure_bluet")
    d.set_entry((CX, S, 80))
    d.lectern((CX - 3, S, 81), "east", "Mira's Diary", [
        "Third day of the climb. The forest has the shrine now, the brothers say, but the relics are still "
        "inside, and so are we.",
        "Brother Aldo met us in the nave and made us recite pilgrim law before he'd let us any further:\n\n"
        "\"None goes to the inner chapel alone. Two by two, or not at all.\"\n\nTomas and I laughed. "
        "We've never done anything apart.",
        "Aldo won't say what sleeps in the reliquary. Only that he \"hung the roof over it\" and that the moss "
        "keeps it calm.\n\nI don't think he was joking.",
    ], author="Mira")
    # Pilgrims' rest: benches either side of the path, packs and bedrolls left where they were dropped.
    for x0_, x1_ in ((ex0 + 2, CX - 2), (CX + 2, ex1 - 2)):
        for z in (75, 77):
            for x in range(x0_, x1_ + 1):
                d.set((x, S, z), bs("minecraft:spruce_stairs", facing="south"))
    for x in (ex0 + 1, ex1 - 1):
        d.set((x, S, 74), "minecraft:barrel[facing=up]")
        d.set((x, S + 1, 74), "minecraft:brown_carpet")
        d.set((x, S, 76), "minecraft:barrel[facing=up]")
        d.set((x, S, 82), "minecraft:hay_block")
    for x in (CX - 4, CX + 4):
        d.set((x, S, 80), "minecraft:brown_carpet")
        d.set((x - 1 if x < CX else x + 1, S, 80), "minecraft:brown_carpet")
        d.set((x, S, 81), "minecraft:green_carpet")
    berries(CX - 4, ey1, 78, 3)
    berries(CX + 4, ey1, 78, 3)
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
    # Secret: a loft in the west wall, high up, reached by one long glow-berry vine.
    LZ = NZ + 12
    d.opening((nx0, S + 6, LZ - 1), (nx0, S + 8, LZ + 1), "loft", reserve=False)
    d.opening((nx1, S + 6, LZ - 1), (nx1, S + 8, LZ + 1), "east loft window", reserve=False)
    cols = wall_columns(nx0, nz0, nx1, nz1, ny1, step=6)
    d.room((nx0 - 4, S + 5, LZ - 2), (nx0, S + 9, LZ + 2), WALL, floor=FLOOR, ceiling=CEIL)
    d.clear((nx0, S + 6, LZ - 1), (nx0, S + 8, LZ + 1))
    for z in (LZ - 1, LZ + 1):
        d.set((nx0 + 1, S + 5, z), bs("minecraft:mossy_stone_brick_slab", type="top"))   # the loft's lip
    # The vine hangs from a corbel under the roof and runs past the loft's mouth, so a climber can step
    # straight off it into the loft (Ben, 2026-12-18: hung from the lip, it stopped a block short).
    d.set((nx0 + 1, S + 9, LZ), "minecraft:mossy_stone_bricks")   # a corbel under the cornice to hang it from
    for y in range(S, S + 9):
        d.set((nx0 + 1, y, LZ), "minecraft:cave_vines_plant[berries=" + ("true" if y % 2 else "false") + "]")
    d.set((nx0 + 1, S, LZ), "minecraft:cave_vines[age=25,berries=true]")
    d.chest((nx0 - 3, S + 6, LZ), "east", loot_table=SECRET_LOOT)
    d.set((nx0 - 3, S + 6, LZ - 1), "minecraft:white_carpet")
    d.set((nx0 - 2, S + 6, LZ + 1), "minecraft:candle[candles=1,lit=true]")
    d.set((nx0 - 3, S + 6, LZ + 1), "minecraft:spruce_slab[type=bottom]")
    d.secret("vine_loft", (nx0 - 3, S + 6, LZ - 1), (nx0, S + 7, LZ + 1), message="Brother Aldo's reading loft. He liked to be left alone.")
    # The east wall gets a matching blind window (bars over stone) so the nave stays symmetric.
    for z in range(LZ - 1, LZ + 2):
        for y in range(S + 6, S + 9):
            d.set((nx1, y, z), "minecraft:chiseled_stone_bricks" if y == S + 8 else "minecraft:mossy_stone_bricks")
        d.set((nx1 - 1, S + 5, z), bs("minecraft:mossy_stone_brick_slab", type="top"))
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
    # Pews facing the reliquary door, in rows down both aisles; some knocked over by the roots.
    for x in list(range(CX - 10, CX - 7)) + list(range(CX + 8, CX + 11)):
        for z in (NZ + 7, NZ + 12):
            d.set((x, S, z), bs("minecraft:spruce_stairs", facing="south"))
    for xs in (range(CX - 5, CX - 1), range(CX + 2, CX + 6)):
        for z in (NZ + 1, NZ + 6, NZ + 9, NZ + 14):
            for x in xs:
                d.set((x, S, z), bs("minecraft:spruce_stairs", facing="south"))
    for x in (CX - 9, CX + 9):                   # roots heaved these over
        for z in (NZ + 2, NZ + 3):
            d.set((x, S, z), bs("minecraft:spruce_slab", type="bottom"))
        d.set((x, S, NZ + 4), "minecraft:rooted_dirt")
    # Root shrines: two spawners grown into mossy altars, ringed by thorny berry bushes, with one gap on
    # the nave side so a sword can reach the spawner (adventure mode can't clear the bushes).
    spawners = []
    for x in (CX - 9, CX + 9):
        z = nz0 + 5
        gap = (1 if x < CX else -1, 0)
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                d.set((x + dx, S, z + dz), "minecraft:moss_block")
                if (dx or dz) and (dx, dz) != gap:
                    d.set((x + dx, S + 1, z + dz), "minecraft:sweet_berry_bush[age=3]")
        d.spawner((x, S + 1, z), "minecraft:zombie", delay=(160, 320), count=1, max_nearby=3, player_range=12)
        d.set((x, S + 2, z), "minecraft:mangrove_roots")
        spawners.append((x, S + 1, z))
    # Rubble from a fallen column at the north end, behind the shrines.
    for x in (CX - 4, CX + 4):
        for z in (nz0 + 2, nz0 + 3):
            d.set((x, S, z), "minecraft:mossy_cobblestone")
        d.set((x, S + 1, nz0 + 2), bs("minecraft:mossy_cobblestone_slab", type="bottom"))
        d.set((x + (1 if x > CX else -1), S, nz0 + 2), bs("minecraft:mossy_stone_brick_stairs", facing="west" if x > CX else "east"))
    d.open_area((CX - 1, S, nz0 + 1), (CX + 1, S, nz1 - 1), "the pilgrims' path up the nave")
    # Relic tables in the side aisles, where pilgrims laid their offerings.
    for x in (nx0 + 3, nx1 - 3):
        for z in (NZ - 6, NZ - 7):
            d.set((x, S, z), "minecraft:spruce_planks")
        d.set((x, S + 1, NZ - 6), "minecraft:candle[candles=3,lit=true]")
        d.set((x, S + 1, NZ - 7), "minecraft:potted_azure_bluet")
        d.set((x + (1 if x < CX else -1), S, NZ - 6), bs("minecraft:spruce_stairs", facing="west" if x < CX else "east"))
        d.set((x, S, NZ - 9), "minecraft:barrel[facing=up]")
    d.pots([(nx0 + 1, S, nz0 + 1), (nx0 + 2, S, nz0 + 1), (nx0 + 1, S, nz0 + 2),
            (nx1 - 1, S, nz0 + 1), (nx1 - 2, S, nz0 + 1), (nx1 - 1, S, nz0 + 2),
            (nx0 + 1, S, nz1 - 1), (nx1 - 1, S, nz1 - 1)])
    moss_carpet(nx0 + 1, nz0 + 1, nx1 - 1, nz1 - 1, 0.10)
    d.scatter((nx0 + 1, S, nz0 + 1), (nx1 - 1, S, nz0 + 12), "minecraft:moss_carpet", 0.03)   # not ferns: they pop off stone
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
        title="The overgrown stir", cleared_message="The nave is still again.",
        until=d.when(blocks=[(p, "minecraft:air", {}) for p in spawners]))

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
    d.lectern((wx0 - 5, S, NZ + 2), "east", "Brother Aldo's Ledger", [
        "Hung the third stone today, over the north end. That makes one for each wall and one for the roof. "
        "It sleeps under all three now.",
        "If it ever wakes, the roof will remind it who keeps this shrine.\n\nNote for the novices: the posts "
        "hold the ropes. NEVER knock the posts. And keep your bows off that old beam at the north end; "
        "it's half rotten as it is.",
    ], author="Brother Aldo")
    d.gate("kneelers", [((wx0, y, z), "minecraft:air") for z in range(NZ - 1, NZ + 2) for y in range(S, S + 3)],
           {"blocks": [(p, "minecraft:oak_pressure_plate", {"powered": "true"}) for p in plates]},
           message="Stone grinds on stone. The shrine wall sinks into the floor.")
    d.lectern((wx1 - 3, S, NZ + 3), "west", "A Note, Folded Twice", [
        "Mira,\n\nI waited at that wall until my knees gave out. You KNOW it won't open for one of us. "
        "Aldo told us both.\n\nWhere were you?",
        "If you're reading this, I've gone back to the garden to help the old man with his roots. Come find me. "
        "Don't you dare go into the reliquary without me.\n\n- Tomas",
    ], author="Tomas")
    # Prayer benches facing the shrine wall, either side of the aisle; candle stands along the walls.
    d.open_area((wx0 + 1, S, NZ - 1), (wx1 - 1, S, NZ + 1), "the chapel aisle")
    for x in (wx0 + 7, wx0 + 10):
        for z in list(range(wz0 + 1, NZ - 2)) + list(range(NZ + 3, wz1)):
            d.set((x, S, z), bs("minecraft:spruce_stairs", facing="east"))
    for z in (wz0 + 2, wz1 - 2):
        d.set((wx0 + 13, S, z), "minecraft:spruce_fence")
        d.set((wx0 + 13, S + 1, z), "minecraft:candle[candles=2,lit=true]")
    for z in (NZ - 4, NZ + 4):                 # cushions where the kneelers knelt
        d.set((wx0 + 5, S, z), bs("minecraft:spruce_slab", type="bottom"))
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
    # The east wall is a curtain of vines with five root knots grown through it. Three are gate-roots
    # (they feed the root cage; spore blossoms weep over them), two are thorn-roots (dry, and bitter).
    knots_z = (NZ - 6, NZ - 3, NZ, NZ + 3, NZ + 6)
    gate_roots = (NZ - 6, NZ, NZ + 3)
    knots = {z: (gx1 - 1, S + 1, z) for z in knots_z}
    for z in range(gz0 + 1, gz1):
        for y in range(S, gy1 - 1):
            if z in knots_z and y in (S, S + 1, S + 2):
                continue
            if d.rng.random() < 0.85:
                d.set((gx1 - 1, y, z), "minecraft:vine[east=true]")
    for z, p in knots.items():
        d.set(p, "minecraft:muddy_mangrove_roots")
        d.set((p[0], S, z), "minecraft:mangrove_roots")
        d.set((p[0], S + 2, z), "minecraft:mangrove_roots")
        d.breakable(f"knot_{z - NZ}", [p], hits=2)
        d.reserve((gx1 - 2, S, z), (gx1 - 2, S + 1, z), "standing room in front of a root knot")
        if z in gate_roots:
            d.set((gx1 - 1, gy1 - 1, z), "minecraft:spore_blossom")
        else:
            d.set((gx1 - 1, gy1 - 1, z), "minecraft:hanging_roots")
    thorn = [z for z in knots_z if z not in gate_roots]
    for z in thorn:
        d.trigger(f"thorn_{z - NZ}", d.when(flags=[f"broken:knot_{z - NZ}"]), [
            d.act_spawn([((gx1 - 4, S, z), {"entity": "minecraft:spider", "count": 1, "per_extra_player": 1}),
                         ((gx1 - 5, S, z + 1), {"entity": "minecraft:cave_spider", "count": 1})]),
            d.act_message("The thorn-root splits, and something skitters out of it."),
        ], repeat=False)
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
           d.when(flags=[f"broken:knot_{z - NZ}" for z in gate_roots]),
           message="The roots shudder and pull back into the stone.")
    # The fern niche opposite, so the garden stays symmetric. Behind its tall ferns, a gap in the back wall
    # leads to a little grotto (a secret): the ferns grow suspiciously well for a dark corner.
    d.room((gcx - 2, F, gz1), (gcx + 2, F + 5, gz1 + 3), WALL, floor="minecraft:moss_block", ceiling=CEIL)
    d.clear((gcx - 1, S, gz1), (gcx + 1, S + 2, gz1))
    d.room((gcx - 3, F, gz1 + 3), (gcx + 3, F + 5, gz1 + 8), WALL, floor="minecraft:moss_block", ceiling=CEIL)
    d.clear((gcx, S, gz1 + 3), (gcx, S + 1, gz1 + 3))
    for x in range(gcx - 2, gcx + 3):
        d.set((x, F, gz1 + 6), "minecraft:water")
        d.set((x, F, gz1 + 7), "minecraft:clay")
    d.set((gcx - 2, S, gz1 + 5), "minecraft:small_dripleaf[facing=north,half=lower]")
    d.set((gcx - 2, S + 1, gz1 + 5), "minecraft:small_dripleaf[facing=north,half=upper]")
    d.chest((gcx + 2, S, gz1 + 5), "west", loot_table=SECRET_LOOT)
    berries(gcx, F + 5, gz1 + 5, 2)
    d.secret("fern_grotto", (gcx - 2, S, gz1 + 4), (gcx + 2, S + 1, gz1 + 5), message="Old Wend's grotto, where the good ferns come from.")
    for x in range(gcx - 1, gcx + 2):
        for z in range(gz1 + 1, gz1 + 3):
            d.set((x, S, z), "minecraft:fern" if (x + z) % 2 else "minecraft:large_fern[half=lower]")
            if (x + z) % 2 == 0:
                d.set((x, S + 1, z), "minecraft:large_fern[half=upper]")
    d.lectern((gx0 + 3, S, NZ - 3), "east", "Gardener's Almanac", [
        "Moon of Rain. The cage has my good chest in it again. The roots that feed it come through the east "
        "wall with the rest, and they're greedy.",
        "Gate-roots drink where the blossoms weep. The thorn-roots drink nothing, and it's made them bitter. "
        "Cut the wrong one and you'll hear about it.\n\nTomas helped today. He's quick with a knife.",
    ], author="Old Wend, gardener")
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
    BZ = 31                                      # the side boulders' line; their posts stand at the walls
    for x in (rx0, rx1):
        d.opening((x, S, BZ), (x, S + 1, BZ), "boulder post", axis="z", reserve=False)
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
    # --- The Mossback's hall: three moss boulders hang over it. Weapons can't hurt the Mossback; a boulder
    # dropped on it can. West and east boulders hang from chains run to posts at the walls (break a post:
    # the boulder drops); the north one hangs from a rotten beam under the vault (shoot it).
    BY = ry1 - 4
    boulders = {"west": (CX - 6, BZ), "east": (CX + 6, BZ), "north": (CX, rz0 + 8)}
    hung = {}
    for name, (bx, bz) in boulders.items():
        cells = []
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = (bx + dx, BY, bz + dz)
                d.set(c, "minecraft:moss_block" if (dx + dz) % 2 else "minecraft:mossy_cobblestone")
                cells.append(c)
        top = (bx, BY + 1, bz)
        cells.append(top)
        d.set(top, "minecraft:mossy_cobblestone")
        chains = [(bx, y, bz) for y in range(BY + 2, ry1 - (1 if name == "north" else 0))]
        for c in chains:
            d.set(c, "minecraft:chain[axis=y]")
        hung[name] = (cells, chains)
    posts = {}
    for name, x, inward in (("west", rx0 + 1, 1), ("east", rx1 - 1, -1)):
        bx = boulders[name][0]
        post = [(x, S, BZ), (x, S + 1, BZ)]
        for c in post:
            d.set(c, "minecraft:stripped_spruce_log[axis=y]")
        rope = [(x, y, BZ) for y in range(S + 2, ry1)]
        rope += [(xx, ry1 - 1, BZ) for xx in range(x + inward, bx, inward)]
        for c in rope:
            d.set(c, "minecraft:chain[axis=y]" if c[0] == x else "minecraft:chain[axis=x]")
        d.breakable(f"post_{name}", post, hits=3)
        posts[name] = post
        hung[name] = (hung[name][0], hung[name][1] + rope)
    beam = [(x, ry1 - 1, boulders["north"][1]) for x in range(CX - 1, CX + 2)]
    for c in beam:
        d.set(c, "minecraft:stripped_dark_oak_log[axis=x]")
    d.breakable("beam_north", beam, hits=2)
    for name, (cells, chains) in hung.items():
        broken = f"broken:{'beam' if name == 'north' else 'post'}_{name}"
        release = beam if name == "north" else posts[name]
        release_block = "minecraft:stripped_dark_oak_log[axis=x]" if name == "north" else "minecraft:stripped_spruce_log[axis=y]"
        d.trigger(f"drop_{name}", d.when(flags=[broken]), [
            d.act_place([(c, "minecraft:air") for c in chains]),
            d.act_drop(cells),
            d.act_sound("minecraft:block.chain.break", pos=cells[4], volume=2.0, pitch=0.7),
        ])
        # Ten seconds later the brothers' old magic hangs it again (so a missed drop never strands you).
        d.trigger(f"rehang_{name}", d.when(flags=[broken]), [
            d.act_place([(c, "minecraft:moss_block" if i % 2 else "minecraft:mossy_cobblestone") for i, c in enumerate(cells)]
                        + [(c, d.get(c)) for c in chains] + [(c, release_block) for c in release]),
            d.act_clear_flag(broken),
            d.act_sound("minecraft:block.chain.place", pos=cells[4], volume=1.5, pitch=0.6),
        ], hold_ticks=200)
    mossback = {"entity": "minecraft:iron_golem", "fallback": "minecraft:iron_golem", "count": 1, "name": "The Mossback",
                "boss": True, "attributes": {"minecraft:generic.attack_damage": 0.4, "minecraft:generic.movement_speed": 1.1}}
    script = d.boss_script(
        hits=3, crush=True, return_to=(CX, S, rz0 + 13),
        phases=[(0.67, [d.act_sound("minecraft:block.rooted_dirt.break", pos=(CX, S, rz0 + 13), volume=2.0, pitch=0.5)],
                 "The Mossback tears its roots free of the floor. It's faster now."),
                (0.34, [], "Moss sloughs off the Mossback. It stamps; the hall shakes.")],
        abilities=[d.ability("aggro", every=20),
                   d.ability("leap", every=140, strength=1.0, from_phase=1),
                   d.ability("shockwave", every=200, radius=4.5, strength=1.2, amount=2.0, from_phase=2)])
    d.encounter("mossback", (rx0 + 1, S, rz0 + 1), (rx1 - 1, ry1 - 1, rz1 - 1), [
        [((CX, S, rz0 + 13), mossback)],
    ], seal=[(x, y, nz0) for x in range(CX - 1, CX + 2) for y in range(S, S + 4)], required=True, boss=True,
        boss_bar="The Mossback", boss_script=script,
        title="The Mossback wakes", cleared_message="The Mossback crumbles into loam. The heart lies open.")
    # Moss beds and broken columns give cover (and somewhere to stand while the Mossback charges).
    for x in (CX - 4, CX + 4):
        for z in (rz1 - 4,):
            d.set((x, S, z), "minecraft:mossy_cobblestone")
            d.set((x, S + 1, z), "minecraft:mossy_cobblestone_wall")
            d.set((x, S, z - 1), bs("minecraft:mossy_cobblestone_slab", type="bottom"))

    d.skin("minecraft:stone_bricks")

    # ------------------------------------------------------------------ preview cameras
    d.view("overview", (110, 110, 120), (CX, 5, 52), ortho=34, clip_y=F + 6, caption="The whole shrine from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 81), (CX, S + 1, 70), fov=75, caption="Arrival on the Pilgrims' Stair")
    d.view("arrival_back", (CX, S + 1.6, 76), (CX, S + 1.5, 84), fov=80, caption="The offering niche behind the arrival point")
    d.view("nave", (CX, S + 2.5, 70), (CX, S + 1, 41), fov=80, caption="The Nave: colonnade, glow berries, the Rift Lock at the far end")
    d.view("nave_side", (CX + 9, S + 2, NZ), (nx0, S + 2, NZ), fov=85, caption="The Nave's west wall: the Kneeling Chapel door, framed")
    d.view("kneeling", (nx0 - 1, S + 1.6, NZ), (wx0, S + 1, NZ), fov=80, caption="The Kneeling Chapel: two statues, two plates, the shrine wall")
    d.view("garden", (nx1 + 1, S + 1.6, NZ), (gx1, S + 1, NZ), fov=80, caption="The Vine Garden: the vine wall with its root knots")
    d.view("garden_cage", (gcx, S + 2, NZ + 5), (gcx, S + 1, gz0), fov=75, caption="The root cage in the garden's north wall")
    d.view("reliquary", (CX, S + 3, nz0 - 1.5), (CX, S + 2, rz0), fov=80, caption="The Reliquary: the Mossback's hall, the heart on its dais")
    d.view("boulders", (CX, S + 1.6, rz1 - 2), (CX, BY, BZ - 2), fov=85, caption="The three moss boulders over the Mossback's hall")
    d.view("post", (CX - 2, S + 1.6, BZ + 3), (rx0 + 1, S + 2, BZ), fov=75, caption="The west post and its chain up the wall")
    d.view("nave_shrines", (CX - 4.5, S + 2.6, nz0 + 5.5), (CX - 8.5, S + 1, nz0 + 5.5), fov=80, caption="A root shrine: a spawner ringed by berry bushes, open on the nave side")
    d.view("loft", (CX - 4, S + 2, NZ + 12), (nx0, S + 4, NZ + 12), fov=80, caption="Secret: the glow-berry vine up to Aldo's loft")
    d.view("crack", (CX, S + 1.6, 79), (ex0, S + 1, 79), fov=75, caption="Secret: roots through a crack in the arrival hall")
    d.view("knots", (gx0 + 3, S + 2, NZ), (gx1, S + 2, NZ), fov=85, caption="The vine wall: five root knots, blossoms over three")
    d.view("kneelers2", (wx1 - 2, S + 2.5, NZ + 5), (wx0, S + 1, NZ - 2), fov=85, caption="The Kneeling Chapel, furnished")
    return d
