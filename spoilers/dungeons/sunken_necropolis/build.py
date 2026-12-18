"""The Sunken Necropolis: a medium loot dungeon (no story), from difficulty tier 1. Won random rifts
sometimes hold open into it.

A city of the dead from Vael that sank into the sea and kept its abbot. Four crypts, four Rift Keys,
four Rift Locks, and an abbot who is only mortal at low tide.

Size M. Flooded Stair (arrival) -> the Hall of Tides: water channels, drowned rise (fight, seals). Four crypts:
  south-west  the Crypt of Bells: its watch (fight). Four bells, each by a brother's grave. Ring them in the order
              the brothers died (the Burial Register has the years) -> the cage opens -> Rift Key
  north-west  the Tide Crypt: the sea breathes in and out of a deep basin, about forty seconds a breath. At low
              tide, run down the ladders and through the low arch in the west wall to the brothers' vault
              -> Rift Key (an air pocket saves anyone caught by the tide; a drowned comes in with it)
  south-east  the Reef Chapel: the Reef Warden (Cataclysm's Coral Golem, mini-boss) -> the cage opens -> Rift Key
  north-east  the Crypt of Names: four brothers' effigies round a casket. Strike one and it turns a quarter, and
              its contrary partner opposite turns back a quarter. All four facing the lamp over the casket
              -> the bars sink -> Rift Key
North: two Rift Locks -> the Ossuary Nave (fight, chests) -> two more Rift Locks -> the Abbot's Throne:
  the Drowned Abbot. The tide floods the throne room every so often: while the water's in, he can't be hurt
  and heals. At low tide he's mortal. Beaten, the bars to the Sanctum lift -> the heart + reliquary.
Secrets: the reef grotto, through the deep end of the west channel in the Hall of Tides (the glowing pickles);
  the undercroft, down through the one sarcophagus in the Nave whose lid lies beside it.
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
        "size": "M",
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
        "THE ABBEY OF THE DEEP\n\nThe brothers keep four keys, one to a crypt, and the Abbot keeps the rest.",
        "The Abbot has kept the abbey since it sank. He says the sea is a blessing. He says it every time the "
        "tide comes in, while it heals his bad knee.\n\nWe have stopped arguing with him at high tide.",
    ], author="Brother Kelp")
    lootkit.lanterns(d, stairs, chain=2, soul=True, step=6, pad=4)
    lootkit.mirror_pots(d, stairs, "s")
    d.open_area((CX - 2, S, stairs.z0 + 1), (CX + 2, S, stairs.z1 - 2), "the arrival walk")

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
    d.open_area((CX - 2, S, z0), (CX + 2, S, z1), "the aisle from the stair to the locks")
    for sx in (-1, 1):                                   # holy-water fonts at the crossing, mirrored
        d.set((CX + sx * 5, S, HZ), "minecraft:water_cauldron[level=3]")
        d.set((CX + sx * 5, S, HZ - 1), "minecraft:dark_prismarine")
        d.set((CX + sx * 5, S, HZ + 1), "minecraft:dark_prismarine")
    for zc in (bells.cz, flood.cz):
        d.open_area((x0, S, zc - 2), (x1, S, zc + 2), "the cross walk between the crypt doors")
    # The reef grotto (a secret): the west channel runs deep at its north end and on under the wall.
    GX = CX - 9
    for z in range(hall.z0 - 6, z0 + 4):
        for y in (F - 1, F):
            if z >= hall.z0:
                d.set((GX, y, z), "minecraft:water")
        if z >= hall.z0:
            d.set((GX, F - 2, z), "minecraft:dark_prismarine")
    d.set((GX, S, hall.z0), "minecraft:prismarine_bricks")
    d.set((GX, F - 1, z0 + 2), "minecraft:sea_pickle[pickles=3,waterlogged=true]")
    d.set((GX, F - 1, z0), "minecraft:sea_pickle[pickles=2,waterlogged=true]")
    d.room((GX - 3, F - 2, hall.z0 - 6), (GX + 3, F + 3, hall.z0), st.wall, floor="minecraft:dark_prismarine",
           ceiling="minecraft:prismarine_bricks")
    for y in (F - 1, F):
        d.set((GX, y, hall.z0), "minecraft:water")
        for x in range(GX - 2, GX + 3):
            d.set((x, y, hall.z0 - 1), "minecraft:water")
            for z in range(hall.z0 - 5, hall.z0 - 1):
                d.set((x, y, z), "minecraft:sand" if y == F and (x + z) % 3 == 0 else "minecraft:prismarine")
    d.set((GX, S + 2, hall.z0), "minecraft:prismarine_bricks")
    d.set((GX, S + 1, hall.z0), "minecraft:prismarine_bricks")
    d.chest((GX, S, hall.z0 - 4), "south", loot_table="incursions:chests/loot/sunken_necropolis_reliquary")
    d.set((GX - 2, S, hall.z0 - 4), "minecraft:sea_lantern")
    d.set((GX + 2, S, hall.z0 - 3), "minecraft:dead_tube_coral_block")
    d.set((GX + 2, S + 1, hall.z0 - 3), "minecraft:dead_tube_coral[waterlogged=false]")
    d.secret("reef_grotto", (GX - 2, S, hall.z0 - 5), (GX + 2, S + 1, hall.z0 - 2),
             message="The reef grotto: the sea's own reliquary.")
    seal = sum((p.open_cells(dd) for dd in (d_stairs, d_bells, d_flood, d_echo, d_names)), [])
    d.encounter("tides", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 3, S, HZ - 4), drowned()), ((CX + 3, S, HZ - 4), drowned(1, 1)), ((CX, S, z0 + 2), skel())],
        [((CX - 11, S, z0 + 2), drowned(1, 1)), ((CX + 11, S, z0 + 2), skel()), ((CX, S, HZ - 8), drowned())],
    ], seal=seal, title="The tide brings them in", cleared_message="The water stills.")

    # ================================================================== Crypt of Bells (SW, fight)
    bx0, bz0, bx1, bz1 = bells.inside()
    # Four bells, each before a brother's headstone with his name on it.
    BROTHERS = [("Brother Wick", 340), ("Sister Marl", 212), ("Oswin, Clerk", 389), ("Brother Silt", 251)]
    bell_at = [(bells.cx - 4, bells.cz - 4), (bells.cx - 4, bells.cz + 4), (bells.cx + 2, bells.cz - 4), (bells.cx + 2, bells.cz + 4)]
    bell_pos = []
    for (name, year), (x, z) in zip(BROTHERS, bell_at):
        d.set((x - 1, S, z), "minecraft:chiseled_stone_bricks")
        d.set((x - 1, S + 1, z), "minecraft:mossy_stone_bricks")
        d.set((x - 1, S + 2, z), bs("minecraft:mossy_stone_brick_slab", type="bottom"))
        d.sign((x, S + 1, z), "east", ["Here lies", name, "", "Rest in the deep"])
        d.set((x, S, z), "minecraft:bell[attachment=floor,facing=east,powered=false]")
        bell_pos.append((x, S, z))
    order = sorted(range(4), key=lambda i: BROTHERS[i][1])
    d.sequence("bells", [d.when(touched=[(bell_pos[i], 6)]) for i in order],
               fail=[d.act_message("A sour toll. Something answers from the graves."),
                     d.act_spawn([((bells.cx - 1, S, bells.cz), skel())])])
    d.lectern((bells.cx + 5, S, bells.cz), "west", "Burial Register", [
        "Called home to the deep:\n\nBrother Silt, in the year 251\nBrother Wick, in the year 340\n"
        "Sister Marl, in the year 212\nOswin, Clerk, in the year 389",
        "The bells are rung for each of them, every evening, in the order they went into the water. "
        "Getting it wrong upsets them.",
    ], author="Brother Kelp")
    d.open_area((bells.cx - 2, S, bz0), (bells.cx + 1, S, bz1), "the walk between the bells")
    d.open_area((bx1 - 4, S, bells.cz - 2), (bx1, S, bells.cz + 2), "the landing inside the door")
    d.open_area((bx0, S, bells.cz - 2), (bx0 + 4, S, bells.cz + 2), "the floor before the key cage")
    for sz in (-1, 1):                                   # mourners' benches by the door, mirrored
        for dx in (0, 1):
            d.set((bx1 - 2 + dx, S, bells.cz + sz * 5), bs("minecraft:prismarine_brick_stairs", facing="north" if sz < 0 else "south"))
    key_cage(bells, "w", "bells_cage", d.when(flags=["bells"]), "The last bell fades. The cage in the west wall opens.", "z")
    d.chest((bells.cx + 5, S, bz1), "north", loot_table="incursions:chests/loot/sunken_necropolis")
    d.hanging_lantern(bells.cx, bells.top, bells.cz - 4, chain=2, soul=True)
    d.hanging_lantern(bells.cx, bells.top, bells.cz + 4, chain=2, soul=True)
    d.encounter("bells", (bx0 + 1, S, bz0), (bx1, bells.top - 1, bz1), [
        [((bells.cx - 4, S, bz0 + 1), skel()), ((bells.cx - 4, S, bz1 - 1), drowned(1, 1))],
        [((bells.cx + 2, S, bz0 + 1), drowned()), ((bells.cx + 2, S, bz1 - 1), skel(1, 1))],
    ], title="The bell-watch stirs")

    # ================================================================== Flooded Crypt (NW, gravestone hop)
    fx0, fz0, fx1, fz1 = flood.inside()
    px0, px1 = flood.x0 + 4, flood.x1 - 3            # the basin between the west floor and the door
    TZ = flood.cz
    LOW = F - 5                                     # the basin floor
    for x in range(px0 - 1, px1 + 2):
        for z in range(flood.z0, flood.z1 + 1):
            for y in range(LOW, F + 1):
                d.set((x, y, z), "minecraft:prismarine_bricks")
    basin = [(x, y, z) for x in range(px0, px1 + 1) for z in range(fz0, fz1 + 1) for y in range(LOW + 1, F + 1)]
    for c in basin:
        d.set(c, "minecraft:air")
    for x in range(px0, px1 + 1):
        for z in range(fz0, fz1 + 1):
            d.set((x, LOW, z), "minecraft:sand" if d.rng.random() < 0.25 else "minecraft:dark_prismarine")
    for x in range(px0, px1 + 1):
        for z in range(fz0, fz1 + 1):
            if d.get((x, LOW, z)) == "minecraft:sand":
                d.set((x, LOW - 1, z), "minecraft:dark_prismarine")
    ladders = set()
    for z in (fz0 + 1, fz1 - 1):                      # ladders down and up on both sides: the west floor has no other way in
        for y in range(LOW + 1, F + 1):
            d.set((px1, y, z), "minecraft:ladder[facing=west,waterlogged=false]")
            d.set((px0, y, z), "minecraft:ladder[facing=east,waterlogged=false]")
            ladders.update({(px1, y, z), (px0, y, z)})
    # A low rail round the basin's edge, open at the ladders.
    for z in range(fz0, fz1 + 1):
        if z in (fz0 + 1, fz1 - 1):
            continue
        d.set((px1 + 1, S, z), lootkit.wall_block(kit, "minecraft:prismarine_wall", north=z > fz0 and z - 1 not in (fz0 + 1, fz1 - 1),
                                                  south=z < fz1 and z + 1 not in (fz0 + 1, fz1 - 1)))
    for z in range(fz0, fz1 + 1):
        if z in (fz0 + 1, fz1 - 1):
            continue
        d.set((px0 - 1, S, z), lootkit.wall_block(kit, "minecraft:prismarine_wall", north=z > fz0 and z - 1 not in (fz0 + 1, fz1 - 1),
                                                  south=z < fz1 and z + 1 not in (fz0 + 1, fz1 - 1)))
    # The low arch in the basin's west wall, and the brothers' vault beyond it under the west floor.
    vx0 = flood.x0 - 4
    d.room((vx0, LOW, TZ - 3), (px0 - 1, LOW + 4, TZ + 3), "minecraft:prismarine_bricks", floor="minecraft:dark_prismarine",
           ceiling="minecraft:prismarine_bricks")
    for y in (LOW + 1, LOW + 2):
        d.set((px0 - 1, y, TZ), "minecraft:air")
    vault = [(x, y, z) for x in range(vx0 + 1, px0 - 1) for z in range(TZ - 2, TZ + 3) for y in (LOW + 1, LOW + 2)]
    vault += [(px0 - 1, y, TZ) for y in (LOW + 1, LOW + 2)]
    for z in (TZ - 2, TZ + 2):
        d.set((vx0 + 1, LOW + 1, z), "minecraft:dark_prismarine")
        d.set((vx0 + 1, LOW + 2, z), "minecraft:skeleton_skull[rotation=4]")
    d.chest((vx0 + 1, LOW + 1, TZ), "east", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((vx0 + 1, LOW + 1, TZ - 1), "east", loot_table="incursions:chests/loot/sunken_necropolis")
    d.set((vx0 + 2, LOW + 3, TZ), "minecraft:sea_lantern")
    vault = [c for c in vault if d.is_air(c)]
    flood_cells = [c for c in basin if c[1] <= F - 1 and c not in ladders] + vault
    TIDE_IN, TIDE_OUT = 460, 320
    d.trigger("tide_in", d.when(not_=d.when(flags=["tide_high"])),
              [d.act_place([(c, "minecraft:water") for c in flood_cells]), d.act_flag("tide_high"),
               d.act_sound("minecraft:ambient.underwater.enter", (flood.cx, S, TZ), 2.0, 0.6),
               d.act_spawn([((px0 + 2, LOW + 1, TZ), drowned())])], hold_ticks=TIDE_IN)
    d.trigger("tide_turning", d.when(not_=d.when(flags=["tide_high"])),
              [d.act_sound("minecraft:block.bubble_column.upwards_ambient", (flood.cx, S, TZ), 2.0, 0.5)], hold_ticks=TIDE_IN - 80)
    d.trigger("tide_out", d.when(flags=["tide_high"]),
              [d.act_place([(c, "minecraft:air") for c in flood_cells]), d.act_clear_flag("tide_high"),
               d.act_sound("minecraft:ambient.underwater.exit", (flood.cx, S, TZ), 2.0, 0.6)], hold_ticks=TIDE_OUT)
    d.chest((flood.x0 + 1, S, TZ - 3), "east", loot_table="incursions:chests/loot/sunken_necropolis")
    for sz in (-1, 1):
        grave(flood.x0 + 2, TZ + sz * 5)
        d.set((flood.x0 + 1, S, TZ + sz * 2), "minecraft:dark_prismarine")
        d.set((flood.x0 + 1, S + 1, TZ + sz * 2), "minecraft:skeleton_skull[rotation=4]")
    d.lectern((px1 + 2, S, TZ + 3), "west", "Brother Silt's Note", [
        "The sea breathes in and out of the old crypt like a sleeper. Not quite twice a minute.\n\n"
        "Our founders lie under the west wall, where it runs deepest. Visit them between breaths.",
    ], author="Brother Silt")
    d.open_area((px1 + 1, S, fz0), (fx1, S, fz1), "the walk round the basin")
    d.open_area((fx0, S, fz0), (px0 - 1, S, fz1), "the west floor")
    d.open_area((px0, LOW + 1, fz0), (px1, LOW + 1, fz1), "the basin floor (the tide's)")
    d.hanging_lantern(flood.cx, flood.top, TZ - 4, chain=2, soul=True)
    d.hanging_lantern(flood.cx, flood.top, TZ + 4, chain=2, soul=True)

    # ================================================================== the Reef Chapel (SE, mini-boss)
    ex0, ez0, ex1, ez1 = echo.inside()
    for sx in (-1, 1):                                    # coral pillars grown through the pews, mirrored
        for z in (echo.cz - 4, echo.cz + 4):
            x = echo.cx + sx * 4
            for y in range(S, S + 3):
                d.set((x, y, z), ("minecraft:dead_brain_coral_block", "minecraft:dead_tube_coral_block", "minecraft:dead_horn_coral_block")[y - S])
            d.set((x, S + 3, z), "minecraft:sea_lantern")
        for dz in (-1, 1):
            for k in range(2, 4):
                d.set((echo.cx + sx * 7, S, echo.cz + dz * k), bs("minecraft:prismarine_brick_stairs", facing="west" if sx > 0 else "east"))
    key_cage(echo, "s", "echo_cage", {"encounter": "reef"}, "The Reef Warden crumbles to coral. The bars in the south wall lift.", "x")
    d.chest((echo.x1 - 2, S, ez0), "south", loot_table="incursions:chests/loot/sunken_necropolis")
    d.hanging_lantern(echo.cx - 4, echo.top, echo.cz, chain=2, soul=True)
    d.hanging_lantern(echo.cx + 4, echo.top, echo.cz, chain=2, soul=True)
    d.open_area((ex0, S, ez0), (ex1, S, ez1), "the Reef Chapel: room to fight in")
    warden = {"entity": "cataclysm:coral_golem", "fallback": "minecraft:drowned", "count": 1, "name": "The Reef Warden", "boss": True}
    d.encounter("reef", (ex0, S, ez0), (ex1, echo.top - 1, ez1), [
        [((echo.cx + 3, S, echo.cz), warden), ((echo.cx, S, ez0 + 1), drowned()), ((echo.cx, S, ez1 - 1), drowned(1, 1))],
    ], seal=p.open_cells(d_echo), boss=True, boss_bar="The Reef Warden", title="The Reef Warden",
        cleared_message="The chapel is quiet but for the drip of water.",
        boss_script=d.boss_script(abilities=[d.ability("aggro", every=20)]))

    # ================================================================== the Crypt of Names (NE, effigies)
    nx0, nz0, nx1, nz1 = names.inside()
    ROT = [f"minecraft:skeleton_skull[rotation={r}]" for r in (0, 4, 8, 12)]     # facing south, west, north, east
    # Striking one turns it a quarter clockwise and its partner a quarter back, so each pair's rotations sum
    # to a constant: the starts must share the target's sum (mod 4) or the crypt can't be solved.
    effigies = {"n": ((names.cx, S + 1, names.cz - 4), 2, 0), "s": ((names.cx, S + 1, names.cz + 4), 0, 2),
                "w": ((names.cx - 4, S + 1, names.cz), 2, 3), "e": ((names.cx + 4, S + 1, names.cz), 2, 1)}
    partner = {"n": "s", "s": "n", "w": "e", "e": "w"}
    for key, (pos, start, _target) in effigies.items():
        x, y, z = pos
        d.set((x, S, z), "minecraft:dark_prismarine")
        d.set(pos, ROT[start])
    for key, (pos, _start, _t) in effigies.items():
        other = effigies[partner[key]][0]
        d.trigger(f"effigy_{key}", d.when(touched=[(pos, 4)], not_=d.when(flags=["names"])),
                  [d.act_cycle({pos: ROT, other: ROT[::-1]}), d.act_sound("minecraft:block.stone.place", pos, 1.0, 0.6)])
    facing_lamp = d.when(blocks=[(pos, "minecraft:skeleton_skull", {"rotation": str((0, 4, 8, 12)[t])})
                                 for pos, _s, t in effigies.values()])
    cage = []
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            if dx == 0 and dz == 0:
                continue
            c = (names.cx + dx, S, names.cz + dz)
            d.set(c, "minecraft:iron_bars[east=true,north=true,south=true,west=true,waterlogged=false]")
            cage.append(c)
    d.chest((names.cx, S, names.cz), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.hanging_lantern(names.cx, names.top, names.cz, chain=names.top - S - 3, soul=True)
    d.gate("names", [(c, "minecraft:air") for c in cage], facing_lamp, hold_ticks=10, actions=[d.act_flag("names")],
           message="The four brothers look to the lamp. The bars round the casket sink away.")
    d.lectern((names.x0 + 2, S, names.cz + 3), "east", "Rite of Names", [
        "In death the brothers turn their faces to the lamp.\n\nThey were buried in pairs, each across from the "
        "one he could least stand, and to this day when one turns his head, the other turns away.",
    ], author="Brother Kelp")
    for sx in (-1, 1):
        for sz in (-1, 1):
            grave(names.cx + sx * 6, names.cz + sz * 5)
            d.set((names.cx + sx * 6, S, names.cz + sz * 3), "minecraft:dark_prismarine")
    d.chest((names.cx, S, nz0), "south", loot_table="incursions:chests/loot/sunken_necropolis")
    d.open_area((names.cx - 5, S, names.cz - 5), (names.cx + 5, S, names.cz + 5), "the walk round the effigies")
    d.open_area((nx0, S, names.cz - 1), (nx1, S, names.cz + 1), "the walk in from the hall")

    # ================================================================== locks I and II, the Ossuary Nave
    for dd in (d_l1, d_l2, d_l3, d_l4):
        p.lock(dd, "minecraft:chiseled_stone_bricks", "minecraft:sea_lantern")
    d.hanging_lantern(CX, vest1.top, vest1.cz, chain=1, soul=True)
    d.hanging_lantern(CX, vest2.top, vest2.cz, chain=1, soul=True)
    for v in (vest1, vest2):
        d.open_area((v.x0 + 1, S, v.z0 + 1), (v.x1 - 1, S, v.z1 - 1), "a lock vestibule")
    vx0, vz0, vx1, vz1 = nave.inside()
    for sx in (-1, 1):                        # rows of sarcophagi down both sides
        for z in range(vz0 + 3, vz1 - 2, 5):
            for dx in range(3):
                d.set((CX + sx * (6 + dx), S, z), "minecraft:dark_prismarine")
            d.set((CX + sx * 7, S + 1, z), "minecraft:skeleton_skull")
    for z in range(vz0 + 1, vz1):
        d.set((CX, F, z), "minecraft:dark_prismarine")
    # The undercroft (a secret): one sarcophagus on the west side has its lid off, lying beside it, and a ladder
    # going down inside.
    UX, UZ = CX - 7, vz0 + 8
    d.room((UX - 3, F - 5, UZ - 3), (UX + 3, F, UZ + 3), "minecraft:prismarine_bricks", floor="minecraft:dark_prismarine",
           ceiling="minecraft:mossy_stone_bricks")
    d.set((UX, S, UZ), "minecraft:air")
    d.set((UX, S + 1, UZ), "minecraft:air")
    d.set((UX + 3, S, UZ + 1), bs("minecraft:dark_prismarine_slab", type="bottom"))
    for y in range(F - 4, F + 1):
        d.set((UX, y, UZ + 1), "minecraft:dark_prismarine")
        d.set((UX, y, UZ), "minecraft:ladder[facing=north,waterlogged=false]")
    d.set((UX, F + 1, UZ + 1), "minecraft:dark_prismarine")
    d.chest((UX - 2, F - 4, UZ - 1), "east", loot_table="incursions:chests/loot/sunken_necropolis_reliquary")
    d.set((UX + 2, F - 4, UZ - 2), "minecraft:sea_lantern")
    d.set((UX - 2, F - 4, UZ + 2), "minecraft:skeleton_skull[rotation=6]")
    d.secret("undercroft", (UX - 2, F - 4, UZ - 2), (UX + 2, F - 3, UZ + 2), message="The undercroft: the Abbot's private cellar.")
    d.open_area((CX - 2, S, vz0), (CX + 2, S, vz1), "the aisle down the Nave")
    for sx in (-1, 1):                                   # wall tombs in the outer bays, mirrored
        for zc in (nave.cz - 8, nave.cz + 4, nave.cz + 9):
            for dz in (-1, 0, 1):
                d.set((CX + sx * 13, S, zc + dz), "minecraft:dark_prismarine")
            d.set((CX + sx * 13, S + 1, zc), "minecraft:candle[candles=3,lit=true]")
    d.open_area((vx0, S, nave.cz - 1), (CX - 9, S, nave.cz + 1), "the cross walk")
    d.open_area((CX + 9, S, nave.cz - 1), (vx1, S, nave.cz + 1), "the cross walk")
    d.chest((CX - 13, S, nave.cz), "east", loot_table="incursions:chests/loot/sunken_necropolis")
    d.chest((CX + 13, S, nave.cz), "west", loot_table="incursions:chests/loot/sunken_necropolis")
    lootkit.lanterns(d, nave, chain=4, soul=True, step=8, pad=4)
    lootkit.mirror_pots(d, nave, "ns")
    kelp(vx0 + 1, vz0 + 1, vx1 - 1, vz1 - 1, 0.03)
    d.set((UX, S, UZ), "minecraft:air")                 # keep the open sarcophagus clear of scatter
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
    # The throne room's tide: every so often the sea pours in over the floor and the Abbot heals in it, untouchable.
    tide_cells = []
    for x in range(tx0, tx1 + 1):
        for z in range(throne.z0 + 4, tz1 + 1):
            if d.is_air((x, S, z)):
                tide_cells.append((x, S, z))
    for x in (tx0, tx1):                                # drains along the side walls, where the water comes in
        for z in (throne.cz - 4, throne.cz + 4):
            water(x, z)
    T_LOW, T_HIGH = 300, 180
    d.trigger("throne_tide_in", d.when(not_=d.when(flags=["throne_high"])),
              [d.act_place([(c, "minecraft:water") for c in tide_cells]), d.act_flag("throne_high"),
               d.act_sound("minecraft:ambient.underwater.enter", (CX, S, throne.cz), 2.0, 0.5)], hold_ticks=T_LOW)
    d.trigger("throne_tide_out", d.when(flags=["throne_high"]),
              [d.act_place([(c, "minecraft:air") for c in tide_cells]), d.act_clear_flag("throne_high"),
               d.act_sound("minecraft:ambient.underwater.exit", (CX, S, throne.cz), 2.0, 0.5)], hold_ticks=T_HIGH)
    d.open_area((tx0, S, throne.z0 + 4), (tx1, S, tz1), "the Abbot's floor: room to fight (and to flood)")
    abbot = drowned(1, 0, name="The Drowned Abbot", health_multiplier=6.0, boss=True,
                    equipment={"mainhand": "minecraft:trident", "head": "minecraft:golden_helmet"})
    d.encounter("throne", (tx0, S, tz0), (tx1 - 1, throne.top - 1, tz1), [
        [((CX, S, throne.cz - 3), abbot), ((CX - 6, S, throne.cz + 6), skel()), ((CX + 6, S, throne.cz + 6), drowned(1, 1))],
    ], seal=p.cells(d_l4), required=True, boss=True, boss_bar="The Drowned Abbot", title="The Drowned Abbot",
        cleared_message="The Abbot sinks for the last time, and the tide goes out. The bars to the Sanctum lift.",
        boss_script=d.boss_script(
            shield=d.when(not_=d.when(flags=["throne_high"])),
            exposed_message="The tide is out. The Abbot is only mortal now!",
            phases=[(0.5, [d.act_spawn([((CX - 9, S, tz1 - 2), drowned()), ((CX + 9, S, tz1 - 2), drowned())])],
                     "The Abbot raises his trident. The drowned brothers rise.")],
            abilities=[d.ability("aggro", every=20),
                       d.ability("regen", every=20, amount=2.0, when="shielded"),
                       d.ability("blink", every=200, when="shielded",
                                 points=[(CX - 8, S, throne.cz), (CX + 8, S, throne.cz), (CX, S, throne.cz - 4)])]))
    p.bars(d_sanct, "sanctum_bars", {"encounter": "throne"}, "The bars to the Sanctum lift.")

    # ================================================================== the Sanctum (heart and reliquary)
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
        for x in (sanct.cx - 6, sanct.cx - 2, sanct.cx + 2):
            grave(x, sanct.cz + sz * 3)
    d.hanging_lantern(sanct.cx - 3, sanct.top, sanct.cz, chain=3, soul=True)
    d.open_area((sanct.x0 + 1, S, sanct.cz - 2), (sanct.x1 - 5, S, sanct.cz + 2), "the walk to the heart")

    lootkit.clear_scatter(d)
    d.skin("minecraft:prismarine_bricks")

    d.view("overview", (130, 115, 140), (CX, 8, 56), ortho=46, clip_y=F + 7, caption="The whole necropolis from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 107), (CX, S + 2, 90), fov=75, caption="Arrival on the Flooded Stair")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S + 1, hall.z0), fov=85, caption="The Hall of Tides: channels, gravestones, the first locks ahead")
    d.view("bells", (bells.x1 - 1, S + 1.6, bells.cz + 0.5), (bells.x0, S + 1.5, bells.cz + 0.5), fov=80, caption="The Crypt of Bells: four bells before four headstones")
    d.view("tide", (flood.x1 - 1, S + 2.5, flood.cz + 0.5), (flood.x0 + 4, F - 4, flood.cz + 0.5), fov=80, caption="The Tide Crypt at low tide: the basin and the low arch in its west wall")
    d.view("reef", (echo.x0 + 1, S + 1.6, echo.cz + 0.5), (echo.x1, S + 2, echo.cz + 0.5), fov=80, caption="The Reef Chapel: dead coral grown through the pews, where the Reef Warden waits")
    d.view("names", (names.x0 + 1, S + 2.5, names.cz + 0.5), (names.cx, S, names.cz + 0.5), fov=80, caption="The Crypt of Names: four effigies round the caged casket")
    d.view("nave", (CX, S + 3, nave.z1 - 1.5), (CX, S + 2, nave.z0), fov=85, caption="The Ossuary Nave (one lid lies beside its sarcophagus)")
    d.view("throne", (CX, S + 3, throne.z1 - 1.5), (CX, S + 2, throne.z0), fov=85, caption="The Abbot's Throne, where the tide comes in")
    d.view("sanctum", (sanct.x0 + 1, S + 2, sanct.cz + 0.5), (sanct.x1, S + 3, sanct.cz + 0.5), fov=80, caption="The Sanctum: the heart and the reliquary")
    return d
