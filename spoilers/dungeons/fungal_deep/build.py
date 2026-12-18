"""The Fungal Deep: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A swamp-shard of Vael gone underground and mouldy. The mushrooms are bigger than the houses.

Size S. Route: the Burrow (arrival) -> the Mushroom Grotto: giant mushrooms (fight, seals; bogged archers) with
  east  the Glowcap Bed: nine glowcaps on stalks. Strike one and it and its four neighbours flip, lit to dark
        or dark to lit. Light all nine -> bars lift -> Rift Key + chest.
  west  the Mycelium Maze: dark, walls of stalk and mud. Pale glow lichen marks the way through; the bright
        shroomlights at the dead ends are bait, and something waits by each. The far side -> Rift Key.
  north two Rift Locks -> the Sporecap's Hollow: the Sporecap (Mowzie's Foliaath, grown huge, rooted in its
        bed). It shrugs off weapons unless it's eating: throw rotten flesh into its bed (its zombie servants
        drop plenty) and it chews, open, for eight seconds. Its servants keep coming; it bursts spores at
        anyone close.
Secrets: the hollow stalk in the Grotto (a dark doorway in the big brown mushroom's stem; a ladder inside
  climbs to the cap); the forager's camp in the maze, through the hanging roots at one dead end.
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
        "size": "S",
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
    pool = p.room("maze", CX - 30, 48, CX - 12, 66, 8, columns="")
    ante = p.room("ante", CX - 4, 38, CX + 4, 44, 6, columns="")
    hollow = p.room("hollow", CX - 10, 14, CX + 10, 38, 12, step=5)
    d_burrow = p.door(burrow, "n")
    d_pens = p.door(hall, "e")
    d_pool = p.door(hall, "w")
    d_lock1 = p.door(hall, "n", width=3, height=4, kind="plain")
    d_hollow = p.door(ante, "n", width=3, height=4, kind="plain")
    p.niche(burrow, "s", why="root tangle")
    p.niche(pool, "w", at=58, why="key closet", reserve=True)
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
                soil = d.get((x, F, z)).split("[")[0] in ("minecraft:moss_block", "minecraft:mycelium", "minecraft:podzol")
                if d.rng.random() < chance and d.is_air((x, S, z)) and soil:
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
        "Mushrooms the size of houses. Bony archers that smell like a pond.\n\nThe west passages are dark "
        "as a pocket. The pale lichen grows where the air moves, and the air moves toward the way out.",
        "Bright caps in the dark look like safety. They are not. Things that eat foragers know foragers "
        "like a light.\n\nThe big one to the north will eat anything. Anything at all.",
    ], author="A damp forager")
    lootkit.lanterns(d, burrow, chain=2, step=6, pad=4)
    lootkit.mirror_pots(d, burrow, "s")
    d.open_area((CX - 2, S, burrow.z0 + 1), (CX + 2, S, burrow.z1 - 2), "the arrival walk")
    sprouts(*burrow.inside(), 0.05)

    # ================================================================== Mushroom Grotto (fight)
    x0, z0, x1, z1 = hall.inside()
    for sx in (-1, 1):
        giant(CX + sx * 7, hall.cz - 7, 6, "red")
        giant(CX + sx * 7, hall.cz + 6, 5, "brown")
    # The hollow stalk (a secret): the big brown mushroom west of the aisle grew round a hollow. A dark doorway
    # in its fat stem; a ladder inside climbs up through the cap.
    TX, TZ, TH = CX - 7, hall.cz + 6, 7
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            for y in range(S, S + TH):
                d.set((TX + dx, y, TZ + dz), STEM)
    for dx in range(-3, 4):
        for dz in range(-3, 4):
            if abs(dx) == 3 and abs(dz) == 3:
                continue
            d.set((TX + dx, S + TH, TZ + dz), cap_block("brown"))
    for y in range(S, S + TH + 1):
        d.set((TX, y, TZ), "minecraft:ladder[facing=north,waterlogged=false]")
    for y in (S, S + 1):
        d.set((TX, y, TZ - 1), "minecraft:air")
    d.reserve((TX, S, TZ - 1), (TX, S + 1, TZ - 1), "the doorway into the hollow stalk")
    d.chest((TX + 2, S + TH + 1, TZ + 1), "west", loot_table="incursions:chests/loot/fungal_deep")
    d.set((TX - 2, S + TH + 1, TZ - 1), "minecraft:red_mushroom")
    d.secret("hollow_stalk", (TX - 2, S + TH + 1, TZ - 2), (TX + 2, S + TH + 2, TZ + 2),
             message="The hollow stalk: the best view in the deep, and somebody's stash.")
    for z in range(z0 + 1, z1):
        d.set((CX, F, z), "minecraft:dirt_path")
    lootkit.lanterns(d, hall, chain=2, step=8, pad=4)
    lootkit.mirror_pots(d, hall, "n")
    d.open_area((CX - 2, S, z0), (CX + 2, S, z1), "the path from the Burrow to the locks")
    # Fallen mossy logs either side of the path, sprouting.
    for sx in (-1, 1):
        for zc in (hall.cz - 10, hall.cz + 9):
            for dz in (-1, 0, 1):
                d.set((CX + sx * 4, S, zc + dz), "minecraft:oak_log[axis=z]")
            d.set((CX + sx * 4, S + 1, zc - 1), "minecraft:moss_carpet")
            d.set((CX + sx * 4, S + 1, zc + 1), "minecraft:brown_mushroom" if sx < 0 else "minecraft:red_mushroom")
    d.open_area((x0, S, hall.cz - 2), (x1, S, hall.cz + 2), "the cross path to the wings")
    sprouts(x0 + 1, z0 + 1, x1 - 1, z1 - 1, 0.05)
    seal = p.open_cells(d_burrow) + p.open_cells(d_pens) + p.open_cells(d_pool)
    d.encounter("grotto", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 3, S, hall.cz - 2), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 3, S, hall.cz - 2), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX, S, z0 + 2), {"entity": "minecraft:bogged", "count": 1})],
        [((CX - 9, S, z0 + 2), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX + 9, S, z0 + 2), {"entity": "minecraft:bogged", "count": 1})],
    ], seal=seal, title="The spores stir", cleared_message="The grotto drips quietly again.")

    # ================================================================== the Glowcap Bed (east, lights out)
    px0, pz0, px1, pz1 = pens.inside()
    LIT = "minecraft:shroomlight"
    DARK = cap_block("brown")
    grid = {(i, j): (pens.cx - 2 + 2 * i, S + 1, pens.cz - 2 + 2 * j) for i in range(3) for j in range(3)}
    start_dark = {(0, 0), (1, 1), (2, 2)}      # all lit after striking (0,0), (1,1) and (2,2): the only solution
    for (i, j), pos in grid.items():
        x, y, z = pos
        d.set((x, S, z), STEM)
        d.set(pos, DARK if (i, j) in start_dark else LIT)
    for (i, j), pos in grid.items():
        flips = {grid[n]: [LIT, DARK] for n in ((i, j), (i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if n in grid}
        d.trigger(f"glowcap_{i}{j}", d.when(touched=[(pos, 4)], not_=d.when(flags=["glowcaps"])),
                  [d.act_cycle(flips), d.act_sound("minecraft:block.fungus.place", pos, 1.0, 1.2)])
    all_lit = d.when(blocks=[(pos, LIT, {}) for pos in grid.values()])
    box, wall_cells = lootkit.side_room(d, st, "e", pens, 3, 5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "z"))
    d.gate("glowcaps", [(c, "minecraft:air") for c in wall_cells], all_lit, hold_ticks=10, actions=[d.act_flag("glowcaps")],
           message="Nine glowcaps shine together. The bars in the east wall slide away.")
    d.chest((box[2] - 2, S, pens.cz), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((box[2] - 2, S, pens.cz - 1), "west", loot_table="incursions:chests/loot/fungal_deep")
    d.hanging_lantern(box[2] - 2, F + 5, pens.cz, chain=1)
    d.lectern((px0 + 2, S, pens.cz + 4), "east", "Grower's Notes", [
        "Glowcaps sulk. Knock one and it goes out, and its neighbours go out with it in sympathy, or come back "
        "on out of spite.\n\nA full bed shines like noon. I have managed it twice.",
    ], author="A damp forager")
    # Planting tables and spore baskets round the bed, mirrored.
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = pens.cx + sx * 5, pens.cz + sz * 5
            d.set((x, S, z), "minecraft:composter[level=7]")
            d.set((x + sx, S, z), "minecraft:barrel[facing=up]")
            d.set((x, S, z - sz), bs("minecraft:spruce_slab", type="top"))
            d.set((x, S + 1, z - sz), "minecraft:brown_mushroom")
    d.set((pens.cx, S, pens.z0 + 1), "minecraft:mossy_cobblestone")
    d.set((pens.cx, S + 1, pens.z0 + 1), "minecraft:red_mushroom")
    d.open_area((pens.cx - 3, S, pens.cz - 3), (pens.cx + 3, S, pens.cz + 3), "the glowcap bed (walk between the stalks)")
    d.open_area((px0, S, pens.cz - 1), (px1, S, pens.cz + 1), "the walk from the door to the bars")
    d.hanging_lantern(pens.cx, pens.top, pens.cz + 6, chain=3)
    lootkit.mirror_pots(d, pens, "n")
    sprouts(px0, pz0, px1, pz1, 0.04)

    # ================================================================== the Mycelium Maze (west, dark)
    qx0, qz0, qx1, qz1 = pool.inside()          # x 5..21, z 49..65; the door is on the east wall at z 57
    MX0, MX1 = qx0, qx1 - 3                     # the maze: x 5..18 is 14 wide -> use 5..17 (13), cells at odd offsets
    MX1 = MX0 + 12
    MZ0, MZ1 = qz0, qz1                         # 17 deep: cells at odd offsets 1..15
    MWALL = Mix(("minecraft:mud_bricks", 3), ("minecraft:packed_mud", 2),
                (STEM, 2), ("minecraft:mossy_stone_bricks", 1))
    cols = list(range(1, MX1 - MX0, 2))         # cell offsets along x (6 cells)
    rows = list(range(1, MZ1 - MZ0, 2))         # along z (8 cells)
    for x in range(MX0, MX1 + 1):
        for z in range(MZ0, MZ1 + 1):
            for y in range(S, S + 3):
                d.set((x, y, z), MWALL)
            d.set((x, F, z), "minecraft:mycelium")
    rng_m = d.rng
    cells = [(i, j) for i in range(len(cols)) for j in range(len(rows))]
    at = lambda i, j: (MX0 + cols[i], MZ0 + rows[j])
    seen, stack, links = {(len(cols) - 1, 3)}, [(len(cols) - 1, 3)], {}
    while stack:
        i, j = stack[-1]
        nb = [(i + di, j + dj) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= i + di < len(cols) and 0 <= j + dj < len(rows) and (i + di, j + dj) not in seen]
        if not nb:
            stack.pop()
            continue
        n = rng_m.choice(nb)
        links.setdefault((i, j), []).append(n)
        links.setdefault(n, []).append((i, j))
        seen.add(n)
        stack.append(n)
    def carve(x, z):
        for y in range(S, S + 3):
            d.set((x, y, z), "minecraft:air")
    for (i, j) in cells:
        x, z = at(i, j)
        carve(x, z)
        for (k, l) in links.get((i, j), []):
            x2, z2 = at(k, l)
            carve((x + x2) // 2, (z + z2) // 2)
    START, GOAL = (len(cols) - 1, 3), (0, 4)
    # The entrance from the landing by the door, and the exit by the key closet.
    sx_, sz_ = at(*START)
    for x in range(sx_ + 1, MX1 + 1):
        carve(x, sz_)
    gx_, gz_ = at(*GOAL)
    for x in range(MX0, gx_):
        carve(x, gz_)
    # The true path (breadth-first from the entrance) gets the lichen; dead ends get bright bait and a lurker.
    prev, queue = {START: None}, [START]
    while queue:
        c = queue.pop(0)
        for n in links.get(c, []):
            if n not in prev:
                prev[n] = c
                queue.append(n)
    path, c = [], GOAL
    while c:
        path.append(c)
        c = prev[c]
    path.reverse()
    for k, (i, j) in enumerate(path):
        if k % 2 == 0:
            x, z = at(i, j)
            d.set((x, S, z), "minecraft:glow_lichen[down=true,up=false,north=false,south=false,east=false,west=false,waterlogged=false]")
    dead = [c for c in cells if len(links.get(c, [])) == 1 and c not in (START, GOAL) and c not in path]
    rng_m.shuffle(dead)
    # The forager's camp (a secret): hanging roots at the end of a dead end on the maze's north edge hide a gap
    # through the outer wall into a dry hollow beyond.
    north = [c for c in dead if c[1] == 0] or [c for c in cells if c[1] == 0 and c not in path]
    camp = north[0]
    for n, (i, j) in enumerate([c for c in dead if c != camp][:6]):
        x, z = at(i, j)
        d.set((x, S + 2, z), "minecraft:shroomlight")
        d.trigger(f"maze_bait_{n}", d.when(entities=[d.in_box((x, S, z), (x, S + 1, z), players=True)]),
                  [d.act_spawn([((x, S, z), {"entity": "minecraft:zombie" if n % 2 else "minecraft:spider", "count": 1})])],
                  cooldown_ticks=600, message="Something was waiting by the light.")
    cx_, cz_ = at(*camp)
    d.room((cx_ - 2, F, pool.z0 - 5), (cx_ + 2, F + 4, pool.z0), st.wall, floor="minecraft:podzol", ceiling="minecraft:mud_bricks")
    for z in (MZ0, pool.z0):
        d.set((cx_, S, z), "minecraft:air")
        d.set((cx_, S + 1, z), "minecraft:hanging_roots" if z == MZ0 else "minecraft:air")
        d.set((cx_, S + 2, z), "minecraft:mud_bricks")
    d.reserve((cx_, S, pool.z0), (cx_, S + 1, pool.z0), "the gap into the forager's camp")
    d.chest((cx_, S, pool.z0 - 3), "south", loot_table="incursions:chests/loot/fungal_deep")
    d.set((cx_ - 1, S, pool.z0 - 3), "minecraft:brown_mushroom")
    d.set((cx_ + 1, S, pool.z0 - 2), "minecraft:lantern[hanging=false]")
    d.set((cx_ - 1, S, pool.z0 - 1), "minecraft:moss_carpet")
    d.secret("foragers_camp", (cx_ - 1, S, pool.z0 - 4), (cx_ + 1, S + 1, pool.z0 - 1),
             message="The forager's camp: a dry corner, a bedroll and a stash.")
    # The landing between the door and the maze, and the key closet past the maze's west end.
    for x in range(MX1 + 1, qx1 + 1):
        for z in range(qz0, qz1 + 1):
            d.set((x, F, z), "minecraft:moss_block")
    for z in (qz0 + 2, qz1 - 2):
        d.set((qx1 - 1, S, z), "minecraft:barrel[facing=up]")
    d.lectern((qx1 - 1, S, pool.cz + 3), "west", "Scrawled Warning", [
        "Lost my lamp in there. Don't go after it.",
    ], author="A damp forager")
    d.open_area((MX1 + 1, S, qz0), (qx1, S, qz1), "the landing at the maze mouth")
    d.open_area((MX0, S, MZ0), (MX1, S, MZ1), "the maze (narrow corridors)")
    assert gz_ == 58, gz_                         # the closet niche above is recorded at z 58
    box, wall_cells = lootkit.side_room(d, st, "w", pool, 3, 4, at=gz_)
    for c in wall_cells:
        d.set(c, "minecraft:air")
    for z in (gz_ - 1, gz_ + 1):                 # a little mouth in the maze's outer wall before the closet
        carve(MX0, z)
    d.chest((box[0] + 2, S, gz_), "east", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.set((box[0] + 2, S, gz_ - 1), "minecraft:soul_lantern[hanging=false]")
    d.hanging_lantern(pool.cx + 8, pool.top, pool.cz, chain=2)
    d.encounter("maze", (MX1 + 1, S, qz0), (qx1, pool.top - 1, qz1), [
        [((qx1 - 1, S, qz0 + 1), {"entity": "minecraft:zombie", "count": 1}),
         ((qx1 - 1, S, qz1 - 1), {"entity": "minecraft:bogged", "count": 1, "per_extra_player": 1})],
    ], title="Something comes out of the dark")

    # ================================================================== the locks and the Sporecap's Hollow (boss)
    p.lock(d_lock1, "minecraft:chiseled_stone_bricks", "minecraft:packed_mud")
    p.lock(d_hollow, "minecraft:chiseled_stone_bricks", "minecraft:packed_mud")
    for sx in (-1, 1):
        d.set((CX + sx * 3, S, ante.cz), "minecraft:shroomlight")
    d.open_area((ante.x0 + 1, S, ante.z0 + 1), (ante.x1 - 1, S, ante.z1 - 1), "the antechamber")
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
        giant(CX + sx * 7, hollow.cz - 4, 7, "red")
        giant(CX + sx * 7, hollow.cz + 7, 5, "brown")
    # The Sporecap's bed: a ring of mud and roots in the middle of the hollow.
    BZ = hollow.cz + 1
    for x in range(CX - 2, CX + 3):
        for z in range(BZ - 2, BZ + 3):
            ring = abs(x - CX) == 2 or abs(z - BZ) == 2
            d.set((x, F, z), "minecraft:muddy_mangrove_roots[axis=y]" if ring else "minecraft:mud")
    bed = ((CX - 2, S, BZ - 2), (CX + 2, S + 2, BZ + 2))
    d.trigger("sporecap_eats", d.when(entities=[d.in_box(*bed, item="minecraft:rotten_flesh")], not_=d.when(flags=["chewing"])),
              [d.act_take("minecraft:rotten_flesh", *bed), d.act_flag("chewing"),
               d.act_sound("minecraft:entity.generic.eat", (CX, S, BZ), 1.5, 0.5)],
              message="The Sporecap snaps up the flesh and chews, wide open.")
    d.trigger("sporecap_swallows", d.when(flags=["chewing"]), [d.act_clear_flag("chewing")], hold_ticks=160)
    d.chest((CX - 6, S, hollow.z0 + 2), "south", loot_table="incursions:chests/loot/fungal_deep_reliquary")
    d.chest((CX + 6, S, hollow.z0 + 2), "south", items=[{"slot": 11, "id": "minecraft:rotten_flesh", "count": 4}])
    lootkit.lanterns(d, hollow, chain=2, step=8, pad=4)
    lootkit.mirror_pots(d, hollow, "s")
    sprouts(hx0, hz0 + 4, hx1, hz1, 0.04)
    d.open_area((hx0, S, hz0 + 4), (hx1, S, hz1), "the Sporecap's hollow: room to fight in")
    servant = lambda: {"entity": "minecraft:zombie", "count": 1}
    boss = {"entity": "mowziesmobs:foliaath", "fallback": "minecraft:bogged", "count": 1, "name": "The Sporecap",
            "boss": True, "health_multiplier": 8.0, "attributes": {"minecraft:generic.scale": 2.5}}
    d.encounter("hollow", (hx0, S, hz0), (hx1, hollow.top - 1, hz1), [
        [((CX, S, BZ), boss), ((CX - 4, S, hollow.cz + 8), servant()),
         ((CX + 4, S, hollow.cz + 8), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
    ], seal=p.cells(d_hollow), required=True, boss=True, boss_bar="The Sporecap",
        title="The Sporecap", cleared_message="The Sporecap goes soft and still. The heart lies open.",
        boss_script=d.boss_script(
            shield=d.when(flags=["chewing"]),
            exposed_message="The Sporecap is chewing. Strike now!",
            phases=[(0.5, [d.act_spawn([((CX - 8, S, hz1 - 2), {"entity": "minecraft:bogged", "count": 1}),
                                        ((CX + 8, S, hz1 - 2), {"entity": "minecraft:bogged", "count": 1})])],
                     "The Sporecap shudders. Bony archers climb out of the mud.")],
            abilities=[d.ability("summon", every=300, max=3,
                                 mobs=[((CX - 8, S, hz1 - 3), servant()), ((CX + 8, S, hz1 - 3), servant())]),
                       d.ability("shockwave", every=160, radius=4.0, strength=0.8, amount=2.0)]))

    lootkit.clear_scatter(d)
    d.skin("minecraft:mud_bricks")

    d.view("overview", (100, 105, 110), (CX, 5, 48), ortho=32, clip_y=F + 6, caption="The whole deep from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 77), (CX, S + 1, 64), fov=75, caption="Arrival in the Burrow")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S + 2, hall.z0), fov=80, caption="The Mushroom Grotto and the Rift Lock to the north")
    d.view("glowcaps", (pens.x0 + 1.5, S + 2.6, pens.cz + 0.5), (pens.cx, S + 0.5, pens.cz + 0.5), fov=75, caption="The Glowcap Bed: light all nine")
    d.view("maze_top", (pool.cx, 60, pool.cz + 0.01), (pool.cx, F, pool.cz), ortho=11, clip_y=F + 3, caption="The Mycelium Maze from above (lichen on the way through)")
    d.view("maze", (qx1 - 0.5, S + 1.6, sz_ + 0.5), (MX0, S + 1, sz_ + 0.5), fov=80, caption="The maze mouth from the landing")
    d.view("stalk", (CX - 2, S + 1.6, hall.cz + 1), (TX, S + 1, TZ - 1), fov=75, caption="The big brown mushroom in the Grotto, and its dark doorway")
    d.view("hollow", (CX, S + 3, ante.z0 - 1.5), (CX, S + 2, hollow.z0), fov=80, caption="The Sporecap's Hollow and its bed")
    return d
