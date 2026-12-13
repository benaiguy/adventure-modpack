"""The Sunken Necropolis: a LARGE loot dungeon (no story), from difficulty tier 1. Won random rifts
sometimes hold open into it.

A city of the dead from Vael that sank into the sea and kept its abbot. Four crypts, four Rift Keys,
four Rift Locks, and a boss that gets back up.

Flooded Stair (arrival) -> the Hall of Tides: water channels, drowned rise (fight, seals). Four crypts:
  south-west  the Crypt of Bells: its watch (fight) -> the cage opens -> Rift Key
  north-west  the Flooded Crypt: hop the gravestones over the sunken water -> Rift Key on the far tomb
  south-east  the Crypt of Echoes: three targets, three lamps -> the bars lift -> Rift Key
  north-east  the Crypt of Names: four levers under four heads; pull under the bare skulls -> Rift Key
North: two Rift Locks -> the Ossuary Nave (fight, chests) -> two more Rift Locks -> the Abbot's Throne:
  the Drowned Abbot (boss, required) -> when he falls, the bars to the Sanctum lift and he rises again
  there (boss, required) -> the heart + reliquary.
"""
import lootkit

F = 8
S = F + 1
CX = 50


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Sunken Necropolis", seed=1402)
    d.spec.update({
        "id": "loot/sunken_necropolis",
        "intro_title": "The Sunken Necropolis",
        "intro_subtitle": "The dead here are damp and cranky.",
        "completion_title": "The tide goes out",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 2,
        "min_tier": 1,
    })
    st = lootkit.Style(kit,
                       wall=Mix(("minecraft:prismarine_bricks", 6), ("minecraft:prismarine", 3), ("minecraft:mossy_stone_bricks", 1)),
                       floor=Mix(("minecraft:mossy_stone_bricks", 4), ("minecraft:stone_bricks", 3), ("minecraft:cracked_stone_bricks", 1)),
                       ceil=Mix(("minecraft:dark_prismarine", 5), ("minecraft:prismarine_bricks", 1)),
                       base="minecraft:dark_prismarine", trim="minecraft:dark_prismarine",
                       border="minecraft:dark_prismarine", stair="minecraft:prismarine_brick_stairs",
                       pillar="minecraft:dark_prismarine", pillar_foot="minecraft:mossy_stone_bricks",
                       pillar_cap="minecraft:sea_lantern", pillar_band="minecraft:prismarine")
    p = lootkit.Plan(d, st, F)
    stairs = p.room("stairs", CX - 6, 100, CX + 6, 110, 7, step=4)
    hall = p.room("hall", CX - 14, 66, CX + 14, 100, 12, step=6)
    bells = p.room("bells", CX - 32, 83, CX - 14, 99, 9, step=5, columns="ns")
    flood = p.room("flood", CX - 32, 67, CX - 14, 83, 9, step=5, columns="ns")
    echo = p.room("echo", CX + 14, 83, CX + 32, 99, 10, step=5, columns="ns")
    names = p.room("names", CX + 14, 67, CX + 32, 83, 9, step=5, columns="ns")
    vest1 = p.room("vest1", CX - 4, 58, CX + 4, 66, 6, columns="", cornice=False)
    nave = p.room("nave", CX - 16, 34, CX + 16, 58, 14, step=6)
    vest2 = p.room("vest2", CX - 4, 26, CX + 4, 34, 6, columns="", cornice=False)
    throne = p.room("throne", CX - 12, 4, CX + 12, 26, 12, step=6, columns="nsw")
    sanct = p.room("sanctum", CX + 12, 6, CX + 32, 24, 12, step=5, columns="ns")
    d_stairs = p.door(stairs, "n")
    d_bells = p.door(hall, "w", at=bells.cz)
    d_flood = p.door(hall, "w", at=flood.cz)
    d_echo = p.door(hall, "e", at=echo.cz)
    d_names = p.door(hall, "e", at=names.cz)
    d_l1 = p.door(vest1, "s", kind="plain")
    d_l2 = p.door(vest1, "n", kind="plain")
    d_l3 = p.door(vest2, "s", kind="plain")
    d_l4 = p.door(vest2, "n", kind="plain")
    d_sanct = p.door(throne, "e")
    p.niche(stairs, "s", why="drowned shrine")
    p.niche(bells, "w", why="key cage", reserve=True)
    p.niche(echo, "s", why="key cage", reserve=True)
    p.niche(names, "e", width=9, height=4, why="head wall")
    p.niche(throne, "n", width=7, height=6, why="throne")
    p.niche(sanct, "e", width=5, height=6, why="heart altar")
    p.build()

    def grave(x, z):
        d.set((x, S, z), lootkit.wall_block(kit, "minecraft:mossy_stone_brick_wall", post=True))

    def water(x, z, y=F):
        d.set((x, y, z), "minecraft:water")
        d.set((x, y - 1, z), "minecraft:dark_prismarine")

    def drowned(n=1, extra=0, **kw):
        m = {"entity": "minecraft:drowned", "count": n}
        if extra:
            m["per_extra_player"] = extra
        m.update(kw)
        return m

    def skel(n=1, extra=0):
        m = {"entity": "minecraft:skeleton", "count": n}
        if extra:
            m["per_extra_player"] = extra
        return m

    def kelp(x0, z0, x1, z1, chance=0.04):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, S, z)) and not d.is_air((x, F, z)):
                    d.set((x, S, z), d.rng.choice(["minecraft:sea_pickle[pickles=2,waterlogged=false]",
                                                   "minecraft:dead_brain_coral", "minecraft:dead_tube_coral",
                                                   "minecraft:dead_fire_coral"]))

    def key_cage(r, side, gid, when, message, axis):
        box, cells = lootkit.side_room(d, st, side, r, 3, 5)
        for c in cells:
            d.set(c, lootkit.pane(kit, "minecraft:iron_bars", axis))
        d.gate(gid, [(c, "minecraft:air") for c in cells], when, message=message)
        if side == "w":
            pos, face = (box[0] + 2, S, r.cz), "east"
        elif side == "e":
            pos, face = (box[2] - 2, S, r.cz), "west"
        elif side == "n":
            pos, face = (r.cx, S, box[1] + 2), "south"
        else:
            pos, face = (r.cx, S, box[3] - 2), "north"
        d.chest(pos, face, items=[{"slot": 13, "id": "incursions:rift_key"}])
        d.hanging_lantern(pos[0], F + 5, pos[2], chain=1)

    # ================================================================== Flooded Stair (arrival)
    d.set_entry((CX, S, 106))
    for x in range(CX - 1, CX + 2):
        d.set((x, S, stairs.z1 - 1), "minecraft:dark_prismarine")
    d.set((CX, S + 1, stairs.z1 - 1), "minecraft:conduit[waterlogged=false]")
    d.lectern((CX - 3, S, 105), "east", "Abbey Register", [
        "THE ABBEY OF THE DEEP\n\nFour crypts, four keys: Bells, the Flooded Crypt, Echoes and Names.\n\n"
        "Two locks to the Nave. Two more to the Abbot.",
        "The Abbot does not stay dead. When he falls, he goes to the Sanctum and gets back up.\n\n"
        "Follow him. Finish it there.",
    ], author="Brother Silt")
    lootkit.lanterns(d, stairs, chain=2, soul=True, step=6, pad=4)
    lootkit.mirror_pots(d, stairs, "s")

    # ================================================================== Hall of Tides (hub fight)
    x0, z0, x1, z1 = hall.inside()
    HZ = hall.cz
    for sx in (-1, 1):                     # two water channels down the hall, bridged at the doors
        for z in range(z0 + 2, z1 - 1):
            if abs(z - flood.cz) <= 1 or abs(z - bells.cz) <= 1:
                continue
            water(CX + sx * 9, z)
    for sx in (-1, 1):                     # gravestones in rows between channel and centre
        for z in range(z0 + 4, z1 - 3, 4):
            if abs(z - HZ) <= 1:
                continue
            grave(CX + sx * 5, z)
    for z in range(z0 + 1, z1):
        d.set((CX, F, z), "minecraft:dark_prismarine")
    lootkit.lanterns(d, hall, chain=3, soul=True, step=8, pad=4)
    lootkit.mirror_pots(d, hall, "n")
    kelp(x0 + 1, z0 + 1, x1 - 1, z1 - 1)
    seal = sum((p.open_cells(dd) for dd in (d_stairs, d_bells, d_flood, d_echo, d_names)), [])
    d.encounter("tides", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 3, S, HZ - 4), drowned()), ((CX + 3, S, HZ - 4), drowned(1, 1)), ((CX, S, z0 + 2), skel())],
        [((CX - 11, S, z0 + 2), drowned(1, 1)), ((CX + 11, S, z0 + 2), skel()), ((CX, S, HZ - 8), drowned())],
    ], seal=seal, title="The tide brings them in", cleared_message="The water stills.")

    # ================================================================== Crypt of Bells (SW, fight)
    bx0, bz0, bx1, bz1 = bells.inside()
    for sx in (-1, 1):
        x = bells.cx + sx * 3
        d.set((x, S, bells.cz), "minecraft:dark_prismarine")
        d.set((x, S + 1, bells.cz), "minecraft:bell[attachment=floor,facing=east,powered=false]")
    for x in (bells.cx - 5, bells.cx + 5):
        for z in (bz0 + 1, bz1 - 1):
            grave(x, z)
    key_cage(bells, "w", "bells_cage", {"encounter": "bells"}, "The bell-watch is down. The cage in the west wall opens.", "z")
    d.chest((bells.cx, S, bz1), "north", loot_table="incursions:chests/loot/sunken_necropolis")
    d.hanging_lantern(bells.cx, bells.top, bells.cz - 4, chain=2, soul=True)
    d.hanging_lantern(bells.cx, bells.top, bells.cz + 4, chain=2, soul=True)
    d.encounter("bells", (bx0 + 1, S, bz0), (bx1, bells.top - 1, bz1), [
        [((bells.cx - 4, S, bz0 + 1), skel()), ((bells.cx - 4, S, bz1 - 1), drowned(1, 1))],
        [((bells.cx + 2, S, bz0 + 1), drowned()), ((bells.cx + 2, S, bz1 - 1), skel(1, 1))],
    ], title="The bell-watch stirs")

    # ================================================================== Flooded Crypt (NW, gravestone hop)
    fx0, fz0, fx1, fz1 = flood.inside()
    px0, px1 = flood.x0 + 4, flood.x1 - 3            # the sunken pool between the tomb (west) and the door
    for x in range(px0, px1 + 1):
        for z in range(fz0, fz1 + 1):
            for y in range(F - 2, F + 1):
                d.set((x, y, z), "minecraft:air")
            d.set((x, F - 5, z), "minecraft:dark_prismarine")
            d.set((x, F - 4, z), "minecraft:water")
            d.set((x, F - 3, z), "minecraft:water")
    for x in (px0 - 1, px1 + 1):                      # pool walls
        for z in range(fz0, fz1 + 1):
            for y in range(F - 5, F + 1):
                d.set((x, y, z), "minecraft:dark_prismarine" if y < F else "minecraft:prismarine_bricks")
    for z in (flood.z0, flood.z1):
        for x in range(px0, px1 + 1):
            for y in range(F - 5, F):
                d.set((x, y, z), "minecraft:prismarine_bricks")
    for z in (fz0 + 1, fz1 - 1):                      # ladders out of the water, on the door side
        for y in range(F - 3, F + 1):
            d.set((px1, y, z), "minecraft:ladder[facing=west,waterlogged=false]")
    # Gravestone pillars, a two-block gap between each, zig-zagging west.
    hop = [(px1 - 2, flood.cz), (px1 - 5, flood.cz - 2), (px1 - 8, flood.cz), (px1 - 11, flood.cz + 2)]
    hop = [(x, z) for x, z in hop if x > px0]
    for (x, z) in hop:
        for y in range(F - 4, F + 1):
            d.set((x, y, z), "minecraft:mossy_stone_bricks")
        d.reserve((x, S, z), (x, S + 2, z), "head room on a gravestone")
    # The far tomb with the key.
    tz = flood.cz
    for z in range(tz - 1, tz + 2):
        d.set((flood.x0 + 2, S, z), "minecraft:dark_prismarine")
    d.chest((flood.x0 + 2, S + 1, tz), "east", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((flood.x0 + 1, S, tz - 3), "east", loot_table="incursions:chests/loot/sunken_necropolis")
    d.lectern((px1 + 2, S, tz + 3), "west", "Brother Silt's Note", [
        "The crypt floor gave way and the sea came in.\n\nHop the gravestones. If you fall, the ladders "
        "are on this side. Try again.",
    ], author="Brother Silt")
    d.hanging_lantern(flood.cx, flood.top, tz - 4, chain=2, soul=True)
    d.hanging_lantern(flood.cx, flood.top, tz + 4, chain=2, soul=True)

    # ================================================================== Crypt of Echoes (SE, targets)
    ex0, ez0, ex1, ez1 = echo.inside()
    targets = [(echo.x1, S + 3, echo.cz - 4), (echo.x1, S + 5, echo.cz), (echo.x1, S + 3, echo.cz + 4)]
    bulbs = []
    for (x, y, z) in targets:
        d.set((x, y, z), "minecraft:target")
        d.set((x, y + 1, z), "minecraft:waxed_copper_bulb[lit=false,powered=false]")
        d.set((x, y - 1, z), "minecraft:dark_prismarine")
        bulbs.append((x, y + 1, z))
    for (x, y, z) in targets:
        for ez in (echo.cz - 3 + 0.5, echo.cz + 0.5, echo.cz + 3 + 0.5):
            d.sightline((echo.x0 + 3.5, S + 1.62, ez), (x, y, z), f"echo target {x},{y},{z} seen from z={ez}")
    d.reserve((echo.x0 + 1, S, echo.cz - 4), (echo.x1 - 1, S + 1, echo.cz + 4), "the firing floor")
    key_cage(echo, "s", "echo_cage", {"blocks": [(b, "minecraft:waxed_copper_bulb", {"lit": "true"}) for b in bulbs]},
             "Three lamps! The bars in the south wall lift.", "x")
    d.chest((echo.x0 + 2, S, ez0), "south", items=[{"slot": 12, "id": "minecraft:bow"},
                                                 {"slot": 14, "id": "minecraft:arrow", "count": 32}])
    d.chest((echo.x1 - 2, S, ez0), "south", loot_table="incursions:chests/loot/sunken_necropolis")
    d.lectern((echo.cx, S, ez0), "south", "Echo Rite", [
        "Wake the three lamps of the dead with an arrow each.\n\nStrike one twice and it sleeps again.",
    ], author="Brother Silt")
    d.hanging_lantern(echo.cx - 4, echo.top, echo.cz, chain=2, soul=True)

    # ================================================================== Crypt of Names (NE, head levers)
    nx0, nz0, nx1, nz1 = names.inside()
    heads = ["skeleton", "zombie", "skeleton", "creeper"]
    checks = []
    for z in range(names.cz - 4, names.cz + 5):
        for y in range(S, S + 4):
            d.set((names.x1, y, z), "minecraft:dark_prismarine")
    for head, z in zip(heads, (names.cz - 3, names.cz - 1, names.cz + 1, names.cz + 3)):
        lever = (names.x1 - 1, S + 1, z)
        d.set(lever, "minecraft:lever[face=wall,facing=west,powered=false]")
        d.set((names.x1 - 1, S + 3, z), f"minecraft:{head}_wall_{'skull' if head == 'skeleton' else 'head'}[facing=west]")
        checks.append((lever, "minecraft:lever", {"powered": "true" if head == "skeleton" else "false"}))
        d.reserve((names.x1 - 2, S, z), (names.x1 - 2, S + 1, z), "standing room at a head lever")
    # The key rises from the floor in a cage of bars in the middle of the crypt.
    cage = []
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if dx == 0 and dz == 0:
                continue
            c = (names.cx + dx, S, names.cz + dz)
            d.set(c, "minecraft:iron_bars[east=true,north=true,south=true,west=true,waterlogged=false]")
            cage.append(c)
    d.chest((names.cx, S, names.cz), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.gate("names", [(c, "minecraft:air") for c in cage], {"blocks": checks},
           message="The honoured dead approve. The bars round the casket sink away.")
    d.lectern((names.x0 + 2, S, names.cz), "east", "Rite of Names", [
        "Honour the bones.\n\nPull the levers beneath the bare skulls. The rotten and the green "
        "are no kin of ours.",
    ], author="Brother Silt")
    d.chest((names.cx, S, nz0), "south", loot_table="incursions:chests/loot/sunken_necropolis")
    d.hanging_lantern(names.cx - 4, names.top, names.cz, chain=2, soul=True)
    d.hanging_lantern(names.cx + 4, names.top, names.cz, chain=2, soul=True)

    # ================================================================== locks I and II, the Ossuary Nave
    for dd in (d_l1, d_l2, d_l3, d_l4):
        p.lock(dd, "minecraft:chiseled_stone_bricks", "minecraft:sea_lantern")
    d.hanging_lantern(CX, vest1.top, vest1.cz, chain=1, soul=True)
    d.hanging_lantern(CX, vest2.top, vest2.cz, chain=1, soul=True)
    vx0, vz0, vx1, vz1 = nave.inside()
    for sx in (-1, 1):                        # rows of sarcophagi down both sides
        for z in range(vz0 + 3, vz1 - 2, 5):
            for dx in range(3):
                d.set((CX + sx * (6 + dx), S, z), "minecraft:dark_prismarine")
            d.set((CX + sx * 7, S + 1, z), "minecraft:skeleton_skull")
    for z in range(vz0 + 1, vz1):
        d.set((CX, F, z), "minecraft:dark_prismarine")
    d.chest((CX - 13, S, nave.cz), "east", loot_table="incursions:chests/loot/sunken_necropolis")
    d.chest((CX + 13, S, nave.cz), "west", loot_table="incursions:chests/loot/sunken_necropolis")
    lootkit.lanterns(d, nave, chain=4, soul=True, step=8, pad=4)
    lootkit.mirror_pots(d, nave, "ns")
    kelp(vx0 + 1, vz0 + 1, vx1 - 1, vz1 - 1, 0.03)
    d.encounter("nave", (vx0, S, vz0), (vx1, nave.top - 1, vz1), [
        [((CX - 4, S, nave.cz), drowned()), ((CX + 4, S, nave.cz), drowned(1, 1)), ((CX, S, vz0 + 2), skel())],
        [((CX - 10, S, vz0 + 2), skel(1, 1)), ((CX + 10, S, vz0 + 2), drowned(1, 0, equipment={"mainhand": "minecraft:stone_sword"}))],
    ], seal=p.cells(d_l2), title="The Nave's dead sit up", cleared_message="The Nave is still.")

    # ================================================================== the Abbot's Throne (phase one)
    tx0, tz0, tx1, tz1 = throne.inside()
    for step in range(2):
        for x in range(CX - 3 - step, CX + 4 + step):
            for y in range(S, S + 2 - step):
                d.set((x, y, throne.z0 + 1 + step), "minecraft:dark_prismarine")
            d.set((x, S + 1 - step, throne.z0 + 2 + step), bs("minecraft:prismarine_brick_stairs", facing="north"))
    d.set((CX, S + 2, throne.z0 + 1), bs("minecraft:prismarine_brick_stairs", facing="north"))
    for x in (CX - 1, CX + 1):
        d.set((x, S + 2, throne.z0 + 1), "minecraft:dark_prismarine")
        d.set((x, S + 3, throne.z0 + 1), "minecraft:sea_lantern")
    for sx in (-1, 1):
        for z in (throne.cz - 2, throne.cz + 5):
            grave(CX + sx * 7, z)
    lootkit.lanterns(d, throne, chain=3, soul=True, step=8, pad=4)
    abbot1 = drowned(1, 0, name="The Drowned Abbot", health_multiplier=3.0,
                     equipment={"mainhand": "minecraft:stone_sword", "head": "minecraft:golden_helmet"})
    d.encounter("throne", (tx0, S, tz0), (tx1 - 1, throne.top - 1, tz1), [
        [((CX, S, throne.cz - 3), abbot1), ((CX - 6, S, throne.cz + 6), skel()), ((CX + 6, S, throne.cz + 6), drowned(1, 1))],
        [((CX - 9, S, throne.cz), drowned(1, 1)), ((CX + 9, S, throne.cz - 6), skel())],
    ], seal=p.cells(d_l4), required=True, boss=True, title="The Drowned Abbot",
        cleared_message="The Abbot falls... and his body slides away east. The bars to the Sanctum lift.")
    p.bars(d_sanct, "sanctum_bars", {"encounter": "throne"}, "The bars to the Sanctum lift.")

    # ================================================================== the Sanctum (phase two)
    sx0, sz0, sx1, sz1 = sanct.inside()
    for step in range(3):
        for z in range(sanct.cz - 3 - step, sanct.cz + 4 + step):
            for y in range(S, S + 3 - step):
                d.set((sanct.x1 - 1 - step, y, z), "minecraft:prismarine_bricks" if step else "minecraft:dark_prismarine")
            d.set((sanct.x1 - 2 - step, S + 2 - step, z), bs("minecraft:prismarine_brick_stairs", facing="east"))
    for z in range(sanct.cz - 3, sanct.cz + 4):
        d.set((sanct.x1 - 1, S + 2, z), "minecraft:dark_prismarine")
    d.set_heart((sanct.x1 - 1, S + 3, sanct.cz))
    for z in (sanct.cz - 2, sanct.cz + 2):
        for y in range(S + 3, S + 6):
            d.set((sanct.x1 - 1, y, z), "minecraft:dark_prismarine")
    for z in range(sanct.cz - 2, sanct.cz + 3):
        d.set((sanct.x1 - 1, S + 6, z), "minecraft:sea_lantern")
    d.chest((sanct.x1 - 2, S, sanct.cz - 6), "west", loot_table="incursions:chests/loot/sunken_necropolis_reliquary")
    d.chest((sanct.x1 - 2, S, sanct.cz + 6), "west", loot_table="incursions:chests/loot/sunken_necropolis_reliquary")
    for sz in (-1, 1):
        for x in range(sanct.cx - 4, sanct.cx + 1, 2):
            water(x, sanct.cz + sz * 5)
    d.hanging_lantern(sanct.cx - 3, sanct.top, sanct.cz, chain=3, soul=True)
    abbot2 = drowned(1, 0, name="The Drowned Abbot, Risen", health_multiplier=2.5,
                     equipment={"mainhand": "minecraft:trident", "head": "minecraft:golden_helmet"})
    d.encounter("sanctum", (sanct.x0 + 1, S, sz0), (sx1, sanct.top - 1, sz1), [
        [((sanct.cx + 2, S, sanct.cz), abbot2), ((sanct.cx - 3, S, sz0 + 1), drowned()),
         ((sanct.cx - 3, S, sz1 - 1), drowned(1, 1))],
    ], seal=p.cells(d_sanct), required=True, boss=True, title="The Drowned Abbot, Risen",
        cleared_message="The Abbot sinks for the last time. The heart lies open.")

    lootkit.clear_scatter(d)
    d.skin("minecraft:prismarine_bricks")

    d.view("overview", (130, 115, 140), (CX, 8, 56), ortho=46, clip_y=F + 7, caption="The whole necropolis from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 107), (CX, S + 2, 90), fov=75, caption="Arrival on the Flooded Stair")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S + 1, hall.z0), fov=85, caption="The Hall of Tides: channels, gravestones, the first locks ahead")
    d.view("bells", (bells.x1 - 1, S + 1.6, bells.cz + 0.5), (bells.x0, S + 1.5, bells.cz + 0.5), fov=80, caption="The Crypt of Bells and its key cage")
    d.view("flood", (flood.x1 - 1, S + 2, flood.cz + 0.5), (flood.x0, S, flood.cz + 0.5), fov=80, caption="The Flooded Crypt: hop the gravestones to the far tomb")
    d.view("echo", (echo.x0 + 1, S + 1.6, echo.cz + 0.5), (echo.x1, S + 3, echo.cz + 0.5), fov=80, caption="The Crypt of Echoes: three targets, three lamps")
    d.view("names", (names.x0 + 1, S + 1.6, names.cz + 0.5), (names.x1, S + 2, names.cz + 0.5), fov=80, caption="The Crypt of Names: pull the levers under the bare skulls")
    d.view("nave", (CX, S + 3, nave.z1 - 1.5), (CX, S + 2, nave.z0), fov=85, caption="The Ossuary Nave")
    d.view("throne", (CX, S + 3, throne.z1 - 1.5), (CX, S + 2, throne.z0), fov=85, caption="The Abbot's Throne (phase one)")
    d.view("sanctum", (sanct.x0 + 1, S + 2, sanct.cz + 0.5), (sanct.x1, S + 3, sanct.cz + 0.5), fov=80, caption="The Sanctum: the Abbot rises again, the heart behind him")
    return d
