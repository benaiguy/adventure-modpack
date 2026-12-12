"""The Fungal Deep: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A swamp-shard of Vael gone underground and mouldy. The mushrooms are bigger than the houses.

Route: the Burrow (arrival) -> the Mushroom Grotto: giant mushrooms (fight, seals; bogged archers) with
  east  the Spore Pens: five fence gates under five mushroom caps; open the gates under red caps,
        keep the brown ones shut -> bars lift -> chest
  west  the Dripping Pool: hop the big dripleaves (they tip!) up to the island -> Rift Key + chest
  north Rift Lock -> the Sporecap's Hollow: the Sporecap (mini-boss, required) -> heart + reliquary.
"""
import lootkit

F = 5
S = F + 1
CX = 34


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Fungal Deep", seed=1305)
    d.spec.update({
        "id": "loot/fungal_deep",
        "intro_title": "The Fungal Deep",
        "intro_subtitle": "Don't lick anything.",
        "completion_title": "The spores settle",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 3,
        "min_tier": 0,
    })
    st = lootkit.Style(kit,
                       wall=Mix(("minecraft:mud_bricks", 7), ("minecraft:packed_mud", 2), ("minecraft:mossy_cobblestone", 1)),
                       floor=Mix(("minecraft:moss_block", 7), ("minecraft:mycelium", 1), ("minecraft:podzol", 1)),
                       ceil=Mix(("minecraft:mud_bricks", 4), ("minecraft:moss_block", 2), ("minecraft:shroomlight", 0.3)),
                       base="minecraft:mossy_stone_bricks", trim="minecraft:chiseled_stone_bricks",
                       border="minecraft:packed_mud", stair="minecraft:mud_brick_stairs",
                       pillar="minecraft:mushroom_stem[down=true,east=true,north=true,south=true,up=true,west=true]",
                       pillar_foot="minecraft:mossy_stone_bricks", pillar_cap="minecraft:shroomlight")
    p = lootkit.Plan(d, st, F)
    burrow = p.room("burrow", CX - 6, 70, CX + 6, 80, 7, step=4)
    hall = p.room("hall", CX - 12, 44, CX + 12, 70, 12, step=6)
    pens = p.room("pens", CX + 12, 49, CX + 28, 65, 9, step=5, columns="ns")
    pool = p.room("pool", CX - 30, 48, CX - 12, 66, 10, step=6, columns="ns")
    hollow = p.room("hollow", CX - 10, 22, CX + 10, 44, 12, step=5)
    d_burrow = p.door(burrow, "n")
    d_pens = p.door(hall, "e")
    d_pool = p.door(hall, "w")
    d_hollow = p.door(hall, "n", width=3, height=4, kind="plain")
    p.niche(burrow, "s", why="root tangle")
    p.niche(pens, "n", width=11, height=4, why="pen fence")
    p.niche(pens, "e", why="treasure bars", reserve=True)
    p.niche(hollow, "n", width=5, height=6, why="heart stump")
    p.build()

    STEM = "minecraft:mushroom_stem[down=true,east=true,north=true,south=true,up=true,west=true]"

    def cap_block(kind):
        return f"minecraft:{kind}_mushroom_block[down=false,east=true,north=true,south=true,up=true,west=true]"

    def giant(x, z, h, kind, r=2):
        """A giant mushroom: a stem h tall, a flat cap of radius r (corners cut)."""
        for y in range(S, S + h):
            d.set((x, y, z), STEM)
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) == r and abs(dz) == r:
                    continue
                d.set((x + dx, S + h, z + dz), cap_block(kind))
        if kind == "red":
            d.set((x, S + h - 1, z), "minecraft:shroomlight")

    def sprouts(x0, z0, x1, z1, chance=0.07):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, S, z)) and not d.is_air((x, F, z)):
                    d.set((x, S, z), d.rng.choice(["minecraft:red_mushroom", "minecraft:brown_mushroom",
                                                   "minecraft:short_grass", "minecraft:fern"]))

    # ================================================================== the Burrow (arrival)
    d.set_entry((CX, S, 76))
    for x in range(CX - 2, CX + 3):
        d.set((x, S, burrow.z1 - 1), "minecraft:rooted_dirt")
        if x != CX:
            d.set((x, S + 1, burrow.z1 - 1), "minecraft:mangrove_roots[waterlogged=false]")
    d.set((CX, S + 1, burrow.z1 - 1), "minecraft:brown_mushroom")
    d.lectern((CX - 3, S, 75), "east", "Forager's Log", [
        "Mushrooms the size of houses. Bony archers that smell like a pond.\n\nThe pens to the east: "
        "open the gates under the red caps, never the brown. Brown means the bad spores.",
        "The key is on the island in the west pool. The big leaves will carry you, but not for long. "
        "Keep hopping.",
    ], author="A damp forager")
    lootkit.lanterns(d, burrow, chain=2, step=6, pad=4)
    lootkit.mirror_pots(d, burrow, "s")
    sprouts(*burrow.inside(), 0.05)

    # ================================================================== Mushroom Grotto (fight)
    x0, z0, x1, z1 = hall.inside()
    for sx in (-1, 1):
        giant(CX + sx * 7, hall.cz - 7, 6, "red")
        giant(CX + sx * 7, hall.cz + 6, 5, "brown")
    for z in range(z0 + 1, z1):
        d.set((CX, F, z), "minecraft:dirt_path")
    lootkit.lanterns(d, hall, chain=2, step=8, pad=4)
    lootkit.mirror_pots(d, hall, "n")
    sprouts(x0 + 1, z0 + 1, x1 - 1, z1 - 1, 0.05)
    seal = p.open_cells(d_burrow) + p.open_cells(d_pens) + p.open_cells(d_pool)
    d.encounter("grotto", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 3, S, hall.cz - 2), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 3, S, hall.cz - 2), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX, S, z0 + 2), {"entity": "minecraft:bogged", "count": 1})],
        [((CX - 9, S, z0 + 2), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX + 9, S, z0 + 2), {"entity": "minecraft:bogged", "count": 1})],
    ], seal=seal, title="The spores stir", cleared_message="The grotto drips quietly again.")

    # ================================================================== Spore Pens (east)
    px0, pz0, px1, pz1 = pens.inside()
    pattern = [True, False, True, True, False]       # True = red cap above = open it
    xs = [pens.cx - 4, pens.cx - 2, pens.cx, pens.cx + 2, pens.cx + 4]
    checks = []
    # A mossy fence line with five gates, two blocks out from the north wall, little pens behind.
    for x in range(pens.cx - 5, pens.cx + 6):
        if x in xs:
            continue
        d.set((x, S, pens.z0 + 3), bs("minecraft:spruce_fence", east="true", west="true", north="false", south="false", waterlogged="false"))
    for x in (pens.cx - 6, pens.cx + 6):
        for z in range(pens.z0 + 1, pens.z0 + 4):
            d.set((x, S, z), "minecraft:mossy_cobblestone")
    for x in range(pens.cx - 5, pens.cx + 6):
        for y in range(S, S + 4):
            d.set((x, y, pens.z0), "minecraft:stone_bricks")
    for x, red in zip(xs, pattern):
        d.set((x, S, pens.z0 + 3), "minecraft:spruce_fence_gate[facing=south,in_wall=false,open=false,powered=false]")
        checks.append(((x, S, pens.z0 + 3), "minecraft:spruce_fence_gate", {"open": "true" if red else "false"}))
        d.set((x, S + 2, pens.z0), cap_block("red" if red else "brown"))
        d.set((x, S, pens.z0 + 1), "minecraft:red_mushroom" if red else "minecraft:brown_mushroom")
        d.reserve((x, S, pens.z0 + 4), (x, S + 1, pens.z0 + 4), f"room to reach the gate at x={x}")
    box, wall_cells = lootkit.side_room(d, st, "e", pens, 3, 5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "z"))
    d.gate("pens", [(c, "minecraft:air") for c in wall_cells], {"blocks": checks},
           message="The pens creak. Bars slide away in the east wall.")
    d.chest((box[2] - 2, S, pens.cz), "west", loot_table="incursions:chests/loot/fungal_deep")
    d.hanging_lantern(box[2] - 2, F + 5, pens.cz, chain=1)
    d.lectern((px0 + 2, S, pens.cz + 3), "east", "Pen Keeper's Rule", [
        "Red caps out to graze.\nBrown caps stay in.\n\nAnd for pity's sake, close the brown pens.",
    ], author="A damp forager")
    d.hanging_lantern(pens.cx, pens.top, pens.cz + 2, chain=3)
    lootkit.mirror_pots(d, pens, "s")
    sprouts(px0, pz0 + 5, px1, pz1, 0.05)

    # ================================================================== Dripping Pool (west, dripleaf hop)
    qx0, qz0, qx1, qz1 = pool.inside()
    wx0, wx1 = pool.x0 + 4, pool.x1 - 4             # the pool, between a landing (east) and the island (west)
    for x in range(wx0, wx1 + 1):
        for z in range(pool.cz - 4, pool.cz + 5):
            d.set((x, F - 2, z), "minecraft:clay")
            d.set((x, F - 1, z), "minecraft:water")
            d.set((x, F, z), "minecraft:water")
    # The island against the west wall: two blocks up, the key on top.
    for x in range(pool.x0 + 1, wx0):
        for z in range(pool.cz - 2, pool.cz + 3):
            for y in range(F, S + 2):
                d.set((x, y, z), "minecraft:moss_block" if y == S + 1 else "minecraft:packed_mud")
    d.chest((pool.x0 + 2, S + 2, pool.cz), "east", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((pool.x0 + 2, S + 2, pool.cz - 2), "east", loot_table="incursions:chests/loot/fungal_deep")
    d.set((pool.x0 + 2, S + 2, pool.cz + 2), "minecraft:red_mushroom")
    # Big dripleaves rising west: leaf heights F (in the water), S, S+1, S+1.
    hops = [(wx1 - 1, pool.cz, F), (wx1 - 4, pool.cz - 1, S), (wx0 + 4, pool.cz + 1, S + 1), (wx0 + 1, pool.cz, S + 1)]
    for x, z, ly in hops:
        for y in range(F, ly):
            d.set((x, y, z), bs("minecraft:big_dripleaf_stem", facing="west", waterlogged="true" if y <= F else "false"))
        d.set((x, ly, z), bs("minecraft:big_dripleaf", facing="west", tilt="none", waterlogged="true" if ly <= F else "false"))
        d.reserve((x, ly + 1, z), (x, ly + 2, z), "head room over a dripleaf")
    for x in range(wx0 + 1, wx1, 4):           # lily pads float on the edges
        for z in (pool.cz - 4, pool.cz + 4):
            d.set((x, S, z), "minecraft:lily_pad")
    # Drips from the roof: dripstone over the pool edges.
    for x in (wx0, wx1):
        for z in (pool.cz - 4, pool.cz + 4):
            d.set((x, pool.top - 1, z), "minecraft:pointed_dripstone[thickness=tip,vertical_direction=down,waterlogged=false]")
    d.lectern((wx1 + 2, S, pool.cz + 3), "west", "Scrawled Warning", [
        "The leaves tip if you stand on them.\n\nDon't stand. Hop.",
    ], author="A damp forager")
    d.hanging_lantern(pool.cx, pool.top, pool.cz - 6, chain=2)
    d.hanging_lantern(pool.cx, pool.top, pool.cz + 6, chain=2)
    sprouts(wx1 + 1, qz0, qx1, qz1, 0.05)
    d.encounter("pool", (wx1 + 1, S, qz0), (qx1, pool.top - 1, qz1), [
        [((qx1 - 1, S, qz0 + 1), {"entity": "minecraft:zombie", "count": 1}),
         ((qx1 - 1, S, qz1 - 1), {"entity": "minecraft:bogged", "count": 1, "per_extra_player": 1})],
    ], title="Something climbs out of the pool")

    # ================================================================== the Sporecap's Hollow (boss)
    p.lock(d_hollow, "minecraft:chiseled_stone_bricks", "minecraft:packed_mud")
    hx0, hz0, hx1, hz1 = hollow.inside()
    for step in range(3):
        for x in range(CX - 3 - step, CX + 4 + step):
            for y in range(S, S + 3 - step):
                d.set((x, y, hollow.z0 + 1 + step), "minecraft:moss_block" if step else "minecraft:mossy_stone_bricks")
            d.set((x, S + 2 - step, hollow.z0 + 2 + step), bs("minecraft:mossy_stone_brick_stairs", facing="north"))
    for x in range(CX - 3, CX + 4):
        d.set((x, S + 2, hollow.z0 + 1), "minecraft:mossy_stone_bricks")
    d.set_heart((CX, S + 3, hollow.z0 + 1))
    for x in (CX - 2, CX + 2):
        for y in range(S + 3, S + 6):
            d.set((x, y, hollow.z0 + 1), STEM)
    for x in range(CX - 2, CX + 3):
        d.set((x, S + 6, hollow.z0 + 1), cap_block("red"))
    for sx in (-1, 1):
        giant(CX + sx * 6, hollow.cz + 2, 7, "red")
    d.chest((CX - 6, S, hollow.z0 + 2), "south", loot_table="incursions:chests/loot/fungal_deep_reliquary")
    d.chest((CX + 6, S, hollow.z0 + 2), "south", loot_table="incursions:chests/loot/fungal_deep")
    lootkit.lanterns(d, hollow, chain=2, step=8, pad=4)
    lootkit.mirror_pots(d, hollow, "s")
    sprouts(hx0, hz0 + 4, hx1, hz1, 0.05)
    boss = {"entity": "minecraft:bogged", "count": 1, "name": "The Sporecap", "health_multiplier": 3.0,
            "equipment": {"head": "minecraft:red_mushroom_block"}}
    d.encounter("hollow", (hx0, S, hz0), (hx1, hollow.top - 1, hz1), [
        [((CX, S, hollow.cz - 2), boss), ((CX - 3, S, hollow.cz + 7), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 3, S, hollow.cz + 7), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
        [((CX - 8, S, hollow.cz + 7), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 8, S, hollow.cz + 7), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
    ], seal=p.cells(d_hollow), required=True, boss=True,
        title="The Sporecap", cleared_message="The Sporecap goes soft and still. The heart lies open.")

    lootkit.clear_scatter(d)
    d.skin("minecraft:mud_bricks")

    d.view("overview", (100, 105, 110), (CX, 5, 48), ortho=32, clip_y=F + 6, caption="The whole deep from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 77), (CX, S + 1, 64), fov=75, caption="Arrival in the Burrow")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S + 2, hall.z0), fov=80, caption="The Mushroom Grotto and the Rift Lock to the north")
    d.view("pens", (pens.cx + 0.5, S + 1.6, pens.z1 - 2), (pens.cx + 0.5, S + 1, pens.z0), fov=75, caption="The Spore Pens: open the gates under red caps")
    d.view("pool", (pool.x1 - 1, S + 2, pool.cz + 0.5), (pool.x0, S + 1, pool.cz + 0.5), fov=80, caption="The Dripping Pool: hop the dripleaves to the island")
    d.view("hollow", (CX, S + 3, hall.z0 - 1.5), (CX, S + 2, hollow.z0), fov=80, caption="The Sporecap's Hollow")
    return d
