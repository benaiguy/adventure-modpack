"""The Frostbound Barrow: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A burial mound of a cold shard of Vael, sealed under ice. Its thane still keeps his hall.

Route: Barrow Mouth (arrival) -> the Ice Hall: a slippery packed-ice floor (fight, seals) with
  west  the Ossuary: the dead rise from the niches (fight) -> Rift Key + chest
  east  the Shutter Room: five shutters under five panes of ice and snow; open the ones under clear
        ice, leave the snowy ones shut -> bars lift -> treasure closet (chest)
  north Rift Lock -> the Thane's Hall: the Rime Thane (mini-boss, required) -> the heart + reliquary.
"""
import lootkit

F = 5
S = F + 1
CX = 34


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Frostbound Barrow", seed=1301)
    d.spec.update({
        "id": "loot/frostbound_barrow",
        "intro_title": "The Frostbound Barrow",
        "intro_subtitle": "Bring a coat.",
        "completion_title": "The barrow thaws",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 3,
        "min_tier": 0,
    })
    st = lootkit.Style(kit,
                       wall=Mix(("minecraft:deepslate_bricks", 8), ("minecraft:cracked_deepslate_bricks", 1.5), ("minecraft:deepslate_tiles", 1)),
                       floor=Mix(("minecraft:polished_deepslate", 4), ("minecraft:snow_block", 2), ("minecraft:deepslate_tiles", 2)),
                       ceil=Mix(("minecraft:deepslate_bricks", 6), ("minecraft:packed_ice", 1)),
                       base="minecraft:polished_deepslate", trim="minecraft:chiseled_deepslate",
                       border="minecraft:deepslate_tiles", stair="minecraft:deepslate_brick_stairs",
                       pillar="minecraft:packed_ice", pillar_foot="minecraft:polished_deepslate",
                       pillar_cap="minecraft:chiseled_deepslate", pillar_band="minecraft:pearlescent_froglight")
    p = lootkit.Plan(d, st, F)
    mouth = p.room("mouth", CX - 6, 70, CX + 6, 80, 7, step=4)
    hall = p.room("hall", CX - 12, 44, CX + 12, 70, 11, step=6)
    oss = p.room("ossuary", CX - 28, 49, CX - 12, 65, 8, step=5, columns="ns")
    shut = p.room("shutters", CX + 12, 49, CX + 28, 65, 9, step=5, columns="ns")
    thane = p.room("thane", CX - 10, 22, CX + 10, 44, 12, step=5)
    d_mouth = p.door(mouth, "n")            # shared wall: one door serves both rooms
    d_oss = p.door(hall, "w")
    d_shut = p.door(hall, "e")
    d_thane = p.door(hall, "n", width=3, height=4, kind="plain")
    p.niche(mouth, "s", why="cairn")
    p.niche(oss, "w", width=5, why="bone wall")
    p.niche(shut, "n", width=9, height=4, why="shutters")
    p.niche(shut, "e", why="treasure bars", reserve=True)
    p.niche(thane, "n", width=5, height=6, why="heart cairn")
    p.build()

    def froze(x0, z0, x1, z1, chance=0.15):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, S, z)) and not d.is_air((x, F, z)):
                    d.set((x, S, z), "minecraft:snow[layers=1]")


    # ================================================================== Barrow Mouth
    d.set_entry((CX, S, 76))
    for x in range(CX - 1, CX + 2):
        d.set((x, S, mouth.z1 - 1), "minecraft:packed_ice")
        d.set((x, S + 1, mouth.z1 - 1), "minecraft:snow_block" if x != CX else "minecraft:skeleton_skull")
    d.set((CX - 1, S + 1, mouth.z1 - 1), "minecraft:snow_block")
    d.set((CX + 1, S + 1, mouth.z1 - 1), "minecraft:snow_block")
    d.lectern((CX - 3, S, 75), "east", "Frozen Journal", [
        "The barrow takes the cold and keeps it.\n\nThe thane sleeps beyond the lock. "
        "His key went to the bone-room to the west.",
        "The shutter room to the east hides his hoard.\n\nOpen the shutters under clear ice. "
        "Leave the ones under snow alone.\n\nAnd mind the floor in the great hall.",
    ], author="A frozen wanderer")
    lootkit.lanterns(d, mouth, chain=2, soul=True, step=6, pad=4)
    lootkit.mirror_pots(d, mouth, "s")
    froze(*mouth.inside(), 0.1)

    # ================================================================== Ice Hall (slippery fight)
    x0, z0, x1, z1 = hall.inside()
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            d.set((x, F, z), "minecraft:blue_ice" if (x - CX) % 6 == 0 or (z - hall.cz) % 6 == 0 else "minecraft:packed_ice")
    # Frozen warriors standing guard in rows (ice blocks with a helmet of snow), mirrored.
    for sx in (-1, 1):
        for z in (hall.cz - 8, hall.cz, hall.cz + 8):
            x = CX + sx * 7
            if z == hall.cz:
                continue
            d.set((x, S, z), "minecraft:polished_deepslate")
            d.set((x, S + 1, z), "minecraft:ice")
            d.set((x, S + 2, z), "minecraft:packed_ice")
            d.set((x, S + 3, z), "minecraft:snow[layers=2]")
    lootkit.lanterns(d, hall, chain=3, soul=True, step=8, pad=4)
    lootkit.mirror_pots(d, hall, "n")
    seal = p.open_cells(d_mouth) + p.open_cells(d_oss) + p.open_cells(d_shut)
    d.encounter("hall", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 5, S, hall.cz - 4), {"entity": "minecraft:stray", "count": 1}),
         ((CX + 5, S, hall.cz - 4), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX, S, z0 + 2), {"entity": "minecraft:zombie", "count": 1})],
        [((CX - 9, S, z0 + 2), {"entity": "minecraft:stray", "count": 1, "per_extra_player": 1}),
         ((CX + 9, S, z0 + 2), {"entity": "minecraft:zombie", "count": 1, "equipment": {"mainhand": "minecraft:stone_sword"}})],
    ], seal=seal, title="The ice cracks", cleared_message="The hall falls silent and cold.")

    # ================================================================== Ossuary (west)
    ox0, oz0, ox1, oz1 = oss.inside()
    # Burial niches in the north and south walls, a bone wall to the west.
    for z, face in ((oss.z0, "south"), (oss.z1, "north")):
        for x in range(ox0 + 2, ox1 - 1, 3):
            if x in oss.cols.get("n", []):
                continue
            dz = 1 if z == oss.z0 else -1
            d.set((x, S, z + dz), "minecraft:polished_deepslate")
            d.set((x, S + 1, z + dz), "minecraft:skeleton_skull")
    for z in range(oss.cz - 2, oss.cz + 3):
        for y in range(S, S + 3):
            d.set((oss.x0, y, z), "minecraft:bone_block[axis=y]" if (y + z) % 2 else "minecraft:bone_block[axis=x]")
    # Sarcophagus in the middle with the key on it.
    for x in range(oss.cx - 1, oss.cx + 2):
        for z in (oss.cz - 1, oss.cz + 1):
            d.set((x, S, z), "minecraft:polished_deepslate")
    d.set((oss.cx - 1, S, oss.cz), "minecraft:polished_deepslate")
    d.set((oss.cx + 1, S, oss.cz), "minecraft:polished_deepslate")
    d.chest((oss.cx, S, oss.cz), "east", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((oss.x0 + 2, S, oss.cz + 4), "east", loot_table="incursions:chests/loot/frostbound_barrow")
    d.hanging_lantern(oss.cx, oss.top, oss.cz - 4, chain=2, soul=True)
    d.hanging_lantern(oss.cx, oss.top, oss.cz + 4, chain=2, soul=True)
    froze(ox0, oz0, ox1, oz1, 0.06)
    d.encounter("ossuary", (ox0, S, oz0), (ox1 - 2, oss.top - 1, oz1), [
        [((oss.cx - 4, S, oz0 + 1), {"entity": "minecraft:skeleton", "count": 1}),
         ((oss.cx + 2, S, oz1 - 1), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1}),
         ((oss.cx - 4, S, oz1 - 1), {"entity": "minecraft:zombie", "count": 1})],
    ], title="The dead stir in their niches")

    # ================================================================== Shutter Room (east)
    sx0, sz0, sx1, sz1 = shut.inside()
    pattern = [True, False, True, False, True]          # True = clear ice above = open it
    xs = [shut.cx - 4, shut.cx - 2, shut.cx, shut.cx + 2, shut.cx + 4]
    checks = []
    for x in range(shut.cx - 6, shut.cx + 7):        # a plain panel so the ice and snow read clearly
        for y in range(S, S + 5):
            d.set((x, y, shut.z0), "minecraft:polished_deepslate")
    for x, clear in zip(xs, pattern):
        d.set((x, S + 3, shut.z0), "minecraft:ice" if clear else "minecraft:snow_block")
        d.set((x, S + 1, shut.z0 + 1), "minecraft:spruce_trapdoor[facing=south,half=top,open=false,powered=false,waterlogged=false]")
        checks.append(((x, S + 1, shut.z0 + 1), "minecraft:spruce_trapdoor", {"open": "true" if clear else "false"}))
        d.reserve((x, S, shut.z0 + 2), (x, S + 1, shut.z0 + 2), f"room to reach the shutter at x={x}")
    # The treasure closet behind bars in the east wall.
    box, wall_cells = lootkit.side_room(d, st, "e", shut, 3, 5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "z"))
    d.gate("shutters", [(c, "minecraft:air") for c in wall_cells], {"blocks": checks},
           message="The shutters click into place. Bars slide away in the east wall.")
    d.chest((box[2] - 2, S, shut.cz), "west", loot_table="incursions:chests/loot/frostbound_barrow")
    d.set((box[2] - 2, S, shut.cz - 1), "minecraft:snow[layers=2]")
    d.set((box[2] - 2, S, shut.cz + 1), "minecraft:snow[layers=2]")
    d.hanging_lantern(box[2] - 2, F + 5, shut.cz, chain=1, soul=True)
    d.lectern((sx0 + 2, S, shut.cz + 3), "east", "Shutter Rhyme", [
        "Where the ice is clear,\nlet the light come near.\n\nWhere the snow lies deep,\nlet the shutter sleep.",
    ], author="A frozen wanderer")
    d.hanging_lantern(shut.cx, shut.top, shut.cz + 2, chain=3, soul=True)
    lootkit.mirror_pots(d, shut, "s")
    froze(sx0, sz0 + 3, sx1, sz1, 0.06)

    # ================================================================== Thane's Hall (boss)
    p.lock(d_thane, "minecraft:chiseled_deepslate", "minecraft:packed_ice")
    tx0, tz0, tx1, tz1 = thane.inside()
    # The heart on a cairn of packed ice against the north wall.
    for step in range(3):
        for x in range(CX - 3 - step, CX + 4 + step):
            for y in range(S, S + 3 - step):
                d.set((x, y, thane.z0 + 1 + step), "minecraft:packed_ice" if step else "minecraft:polished_deepslate")
            d.set((x, S + 2 - step, thane.z0 + 2 + step), bs("minecraft:deepslate_tile_stairs", facing="north"))
    for x in range(CX - 3, CX + 4):
        d.set((x, S + 2, thane.z0 + 1), "minecraft:polished_deepslate")
    d.set_heart((CX, S + 3, thane.z0 + 1))
    for x in (CX - 2, CX + 2):
        for y in range(S + 3, S + 6):
            d.set((x, y, thane.z0 + 1), "minecraft:blue_ice")
    for x in range(CX - 2, CX + 3):
        d.set((x, S + 6, thane.z0 + 1), "minecraft:blue_ice")
    # The thane's throne row: two frozen banners of war, reliquary chests either side.
    d.chest((CX - 6, S, thane.z0 + 2), "south", loot_table="incursions:chests/loot/frostbound_barrow_reliquary")
    d.chest((CX + 6, S, thane.z0 + 2), "south", loot_table="incursions:chests/loot/frostbound_barrow")
    for x in (CX - 6, CX + 6):
        d.set((x, S + 3, thane.z0 + 1), "minecraft:light_blue_wall_banner[facing=south]")
    lootkit.lanterns(d, thane, chain=4, soul=True, step=8, pad=4)
    lootkit.mirror_pots(d, thane, "s")
    froze(tx0, tz0 + 4, tx1, tz1, 0.06)
    thane_mob = {"entity": "minecraft:stray", "count": 1, "name": "The Rime Thane", "health_multiplier": 4.0,
                 "equipment": {"mainhand": "minecraft:bow", "head": "minecraft:chainmail_helmet"}}
    d.encounter("thane", (tx0, S, tz0), (tx1, thane.top - 1, tz1), [
        [((CX, S, thane.cz), thane_mob), ((CX - 6, S, thane.cz + 3), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 6, S, thane.cz + 3), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
        [((CX - 7, S, thane.cz - 3), {"entity": "minecraft:stray", "count": 1}),
         ((CX + 7, S, thane.cz - 3), {"entity": "minecraft:stray", "count": 1, "per_extra_player": 1})],
    ], seal=p.cells(d_thane), required=True, boss=True,
        title="The Rime Thane", cleared_message="The Thane shatters like old ice. The heart lies open.")

    lootkit.clear_scatter(d)
    d.skin("minecraft:deepslate_bricks")

    d.view("overview", (100, 105, 110), (CX, 5, 48), ortho=32, clip_y=F + 6, caption="The whole barrow from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 77), (CX, S + 1, 64), fov=75, caption="Arrival at the Barrow Mouth")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S, hall.z0), fov=80, caption="The Ice Hall: slippery floor, frozen guards, the Rift Lock beyond")
    d.view("ossuary", (oss.x1 - 1, S + 1.6, oss.cz), (oss.x0, S + 1, oss.cz), fov=80, caption="The Ossuary: the key on the sarcophagus")
    d.view("shutters", (shut.cx, S + 1.6, shut.z1 - 2), (shut.cx, S + 2, shut.z0), fov=75, caption="The Shutter Room: open the shutters under clear ice")
    d.view("thane", (CX, S + 3, hall.z0 - 1.5), (CX, S + 2, thane.z0), fov=80, caption="The Thane's Hall and the heart on its ice cairn")
    return d
