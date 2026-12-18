"""The Frostbound Barrow: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A burial mound of a cold shard of Vael, sealed under ice. Its thane still keeps his hall.

Size S. Route: Barrow Mouth (arrival) -> the Ice Hall: a slippery floor among the frozen guard (fight, seals) with
  west  the Ossuary: the dead rise from their niches (fight). A housecarl's footlocker holds soft leather boots.
        North of it, the Drift Field: a wide floor of powder snow over a pit. Without leather boots you sink
        through into the pit (no harm; ladders lead back up). With them you walk across to the housecarls'
        rest: Rift Key. The first player across wakes an ice causeway so the rest can follow.
  east  the Gallery of the Housecarls: the dead sleep along the walls and sculk sensors listen for them.
        Any sound out in the gallery (walking, jumping, an arrow landing) wakes two of them and the floor must
        go quiet again before you can try once more. Sneak the length of it to the reliquary -> Rift Key + chest.
  north two Rift Locks -> the Thane's Hall: the Rime Thane (Cataclysm's Royal Draugr). Weapons do nothing
        while any of the three rime pillars stands; break all three and he is open for fifteen seconds, then
        the pillars grow back. He calls up his dead from half health.
Secrets: the wanderer's cache behind the cracked wall where the snow drifts in (Barrow Mouth, east wall);
  the frozen cellar in the Drift Field's pit, found only by falling in.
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
        "size": "S",
    })
    WALL = Mix(("minecraft:deepslate_bricks", 8), ("minecraft:cracked_deepslate_bricks", 1.5), ("minecraft:deepslate_tiles", 1))
    st = lootkit.Style(kit,
                       wall=WALL,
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
    drift = p.room("drift", CX - 28, 21, CX - 12, 49, 9, step=6, columns="ew")
    gal = p.room("gallery", CX + 12, 52, CX + 38, 62, 7, step=4, columns="ns")
    vest = p.room("vestibule", CX - 4, 38, CX + 4, 44, 6, columns="")
    thane = p.room("thane", CX - 10, 14, CX + 10, 38, 12, step=5)
    d_mouth = p.door(mouth, "n")            # shared wall: one door serves both rooms
    d_oss = p.door(hall, "w")
    d_gal = p.door(hall, "e")
    d_drift = p.door(oss, "n")
    d_lock1 = p.door(hall, "n", width=3, height=4, kind="plain")
    d_lock2 = p.door(vest, "n", width=3, height=4, kind="plain")
    p.niche(mouth, "s", why="cairn")
    p.niche(oss, "w", width=5, why="bone wall")
    p.niche(gal, "e", why="reliquary bars", reserve=True)
    p.niche(thane, "n", width=5, height=6, why="heart cairn")
    p.build()

    def froze(x0, z0, x1, z1, chance=0.15):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, S, z)) and not d.is_air((x, F, z)) \
                        and d.get((x, F, z)).split("[")[0] not in ("minecraft:powder_snow", "minecraft:sculk_sensor"):
                    d.set((x, S, z), "minecraft:snow[layers=1]")

    def draugr(n=1, extra=0, **kw):
        return {"entity": "cataclysm:draugr", "fallback": "minecraft:zombie", "count": n, "per_extra_player": extra, **kw}

    def bier(x, z, axis="x", skull=True):
        """A stone bier 3 long with a skull at its head and a candle at its foot."""
        cells = [(x + i, S, z) for i in (-1, 0, 1)] if axis == "x" else [(x, S, z + i) for i in (-1, 0, 1)]
        for c in cells:
            d.set(c, bs("minecraft:polished_deepslate_slab", type="bottom", waterlogged="false"))
        if skull:
            hx, _, hz = cells[0]
            d.set((hx, S, hz), "minecraft:polished_deepslate")
            d.set((hx, S + 1, hz), "minecraft:skeleton_skull" if axis == "x" else "minecraft:skeleton_skull[rotation=0]")
        fx, _, fz = cells[-1]
        d.set((fx, S, fz), "minecraft:polished_deepslate")
        d.set((fx, S + 1, fz), "minecraft:white_candle[candles=2,lit=true]")

    def ice_spike(x, z, h=3):
        for y in range(S, S + h):
            d.set((x, y, z), "minecraft:packed_ice" if y < S + h - 1 else "minecraft:ice")
        d.set((x, S + h, z), "minecraft:snow[layers=2]")

    # ================================================================== Barrow Mouth
    d.set_entry((CX, S, 76))
    for x in range(CX - 1, CX + 2):
        d.set((x, S, mouth.z1 - 1), "minecraft:packed_ice")
        d.set((x, S + 1, mouth.z1 - 1), "minecraft:snow_block" if x != CX else "minecraft:skeleton_skull")
    d.lectern((CX - 3, S, 75), "east", "Frozen Journal", [
        "The barrow keeps the cold, and the cold keeps the Thane.\n\n"
        "His housecarls lie in the long gallery to the east. They always did sleep light.",
        "Crossed the drift field today and lost a boot to it, very nearly the rest of me too.\n\n"
        "The old carls went about in soft hide out there. I see why now.",
        "The Thane keeps three pillars of rime about his hall and never strays far from them. "
        "Nothing I threw at him so much as scratched.\n\nI did not stay.",
    ], author="A frozen wanderer")
    for sx in (-1, 1):
        d.set((CX + sx * 4, S, mouth.z1 - 1), "minecraft:soul_campfire[lit=true,facing=north]")
        d.set((CX + sx * 4, S, mouth.z0 + 2), "minecraft:barrel[facing=up]")
        d.set((CX + sx * 5, S, mouth.z0 + 2), "minecraft:spruce_planks")
        d.set((CX + sx * 5, S + 1, mouth.z0 + 2), "minecraft:snow[layers=3]")
    d.open_area((CX - 2, S, mouth.z0 + 1), (CX + 2, S, mouth.z1 - 2), "the arrival walk")
    lootkit.lanterns(d, mouth, chain=2, soul=True, step=6, pad=4)
    # The wanderer's cache (a secret): snow drifts across the floor from a crack in the east wall.
    mx1 = mouth.x1
    # Off-centre so the wall pilaster at z=75 doesn't stand in front of the crack.
    CZ = 77
    d.room((mx1, F, CZ - 2), (mx1 + 5, F + 4, CZ + 2), WALL, floor="minecraft:snow_block", ceiling="minecraft:deepslate_bricks")
    crack = [(mx1, S, CZ), (mx1, S + 1, CZ)]
    for c in crack:
        d.set(c, "minecraft:cracked_deepslate_bricks")
    d.set((mx1, S + 2, CZ), "minecraft:cracked_deepslate_tiles")
    d.breakable("wanderer_cache", crack, hits=3)
    for x, layers in ((mx1 - 1, 4), (mx1 - 2, 3), (mx1 - 3, 2), (mx1 - 4, 1)):
        d.set((x, S, CZ), f"minecraft:snow[layers={layers}]")
    d.set((mx1 - 1, S, CZ - 1), "minecraft:snow[layers=2]")
    d.set((mx1 - 1, S, CZ + 1), "minecraft:snow[layers=1]")
    d.chest((mx1 + 3, S, CZ), "west", loot_table="incursions:chests/loot/frostbound_barrow")
    d.set((mx1 + 3, S, CZ - 1), "minecraft:snow[layers=6]")
    d.set((mx1 + 3, S, CZ + 1), "minecraft:skeleton_skull[rotation=12]")
    d.set((mx1 + 4, S, CZ), "minecraft:soul_lantern[hanging=false]")
    d.secret("wanderer_cache", (mx1 + 1, S, CZ - 1), (mx1 + 4, S + 1, CZ + 1),
             message="The wanderer's cache: whoever wrote the journal meant to come back for this.")

    # ================================================================== Ice Hall (slippery fight)
    x0, z0, x1, z1 = hall.inside()
    for x in range(x0 + 1, x1):
        for z in range(z0 + 1, z1):
            d.set((x, F, z), "minecraft:blue_ice" if (x - CX) % 6 == 0 or (z - hall.cz) % 6 == 0 else "minecraft:packed_ice")
    # The frozen guard: ice warriors in two files either side of the aisle, biers between them, mirrored.
    for sx in (-1, 1):
        for z in (hall.cz - 9, hall.cz - 5, hall.cz + 5, hall.cz + 9):
            x = CX + sx * 5
            d.set((x, S, z), "minecraft:polished_deepslate")
            d.set((x, S + 1, z), "minecraft:ice")
            d.set((x, S + 2, z), "minecraft:packed_ice")
            d.set((x, S + 3, z), "minecraft:snow[layers=2]")
        for z in (hall.cz - 9, hall.cz - 4, hall.cz + 4, hall.cz + 9):
            bier(CX + sx * 9, z, axis="z")
        for z in (z0 + 1, z1 - 1):
            ice_spike(CX + sx * 10, z, 4)
            ice_spike(CX + sx * 7, z, 2)
        d.set((CX + sx * 10, S, hall.cz), "minecraft:soul_campfire[lit=true,facing=east]")
        d.set((CX + sx * 7, S, hall.cz - 2), "minecraft:soul_lantern[hanging=false]")
        d.set((CX + sx * 7, S, hall.cz + 2), "minecraft:soul_lantern[hanging=false]")
    d.open_area((CX - 2, S, z0), (CX + 2, S, z1), "the aisle from the Mouth to the locks")
    d.open_area((x0, S, hall.cz - 2), (x1, S, hall.cz + 2), "the cross aisle to the wings")
    lootkit.lanterns(d, hall, chain=3, soul=True, step=8, pad=4)
    lootkit.mirror_pots(d, hall, "n")
    seal = p.open_cells(d_mouth) + p.open_cells(d_oss) + p.open_cells(d_gal)
    d.encounter("hall", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 3, S, hall.cz - 6), {"entity": "minecraft:stray", "count": 1}),
         ((CX + 3, S, hall.cz - 6), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX, S, z0 + 2), {"entity": "minecraft:zombie", "count": 1})],
        [((CX - 8, S, z0 + 2), {"entity": "minecraft:stray", "count": 1, "per_extra_player": 1}),
         ((CX + 8, S, z0 + 2), {"entity": "minecraft:zombie", "count": 1, "equipment": {"mainhand": "minecraft:stone_sword"}})],
    ], seal=seal, title="The ice cracks", cleared_message="The hall falls silent and cold.")

    # ================================================================== Ossuary (west): fight, and the boots
    ox0, oz0, ox1, oz1 = oss.inside()
    for z, dz in ((oss.z0, 1), (oss.z1, -1)):
        for x in range(ox0 + 2, ox1 - 1, 3):
            if x in oss.cols.get("n", []) or abs(x - oss.cx) <= 1:
                continue
            d.set((x, S, z + dz), "minecraft:polished_deepslate")
            d.set((x, S + 1, z + dz), "minecraft:skeleton_skull")
    for z in range(oss.cz - 2, oss.cz + 3):
        for y in range(S, S + 3):
            d.set((oss.x0, y, z), "minecraft:bone_block[axis=y]" if (y + z) % 2 else "minecraft:bone_block[axis=x]")
    for sz in (-1, 1):
        bier(oss.cx - 4, oss.cz + sz * 4)
        bier(oss.cx + 4, oss.cz + sz * 4)
    # The housecarl's footlocker before the bone wall: his boots, still soft.
    d.chest((ox0 + 1, S, oss.cz), "east", items=[{"slot": 13, "id": "minecraft:leather_boots"}])
    d.set((ox0 + 1, S, oss.cz - 1), "minecraft:spruce_planks")
    d.set((ox0 + 1, S + 1, oss.cz - 1), "minecraft:candle[candles=3,lit=true]")
    d.set((ox0 + 1, S, oss.cz + 1), "minecraft:spruce_planks")
    d.chest((ox1 - 1, S, oz1 - 1), "west", loot_table="incursions:chests/loot/frostbound_barrow")
    d.set((ox1 - 2, S, oz1 - 1), "minecraft:barrel[facing=up]")
    d.hanging_lantern(oss.cx, oss.top, oss.cz - 4, chain=2, soul=True)
    d.hanging_lantern(oss.cx, oss.top, oss.cz + 4, chain=2, soul=True)
    d.open_area((oss.cx - 1, S, oz0), (oss.cx + 1, S, oz1), "the walk from the Drift Field door")
    d.open_area((ox0, S, oss.cz - 1), (ox1, S, oss.cz + 1), "the walk from the hall to the bone wall")
    froze(ox0, oz0, ox1, oz1, 0.06)
    d.encounter("ossuary", (ox0, S, oz0), (ox1 - 2, oss.top - 1, oz1), [
        [((oss.cx - 4, S, oz0 + 1), {"entity": "minecraft:skeleton", "count": 1}),
         ((oss.cx + 2, S, oz1 - 1), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1}),
         ((oss.cx - 4, S, oz1 - 1), draugr())],
    ], seal=p.open_cells(d_oss) + p.open_cells(d_drift), title="The dead stir in their niches")

    # ================================================================== Drift Field (north of the Ossuary)
    # Powder snow over a pit: leather boots walk on it, anything else sinks through into the pit below
    # (a 3-block drop, no harm; ladders at both ends lead back up). The far shelf holds the key.
    fx0, fz0, fx1, fz1 = drift.inside()
    PZ0, PZ1 = 30, 43                        # the snow field (z); the near shelf is south of it, the key shelf north
    PIT = F - 3                              # the pit's floor
    d.fill((drift.x0, PIT, PZ0 - 1), (drift.x1, F, PZ1 + 1), "minecraft:deepslate_bricks")
    d.clear((fx0, PIT + 1, PZ0), (fx1, F - 1, PZ1))
    for x in range(fx0, fx1 + 1):
        for z in range(PZ0, PZ1 + 1):
            d.set((x, F, z), "minecraft:powder_snow")
            d.set((x, PIT, z), "minecraft:snow_block" if (x + z) % 3 else "minecraft:packed_ice")
    for lx in (fx0 + 2, fx1 - 2):            # ladders up from the pit, against the near shelf
        for y in range(PIT + 1, F + 1):
            d.set((lx, y, PZ1), "minecraft:ladder[facing=north,waterlogged=false]")
    for x in range(fx0 + 1, fx1, 4):
        d.set((x, PIT + 1, PZ0 + 1), "minecraft:soul_lantern[hanging=false]")
        d.set((x, PIT + 1, PZ1 - 1), "minecraft:soul_lantern[hanging=false]")
    # The frozen cellar (a secret) off the pit's west side: only those who fell in will find it.
    d.room((drift.x0 - 5, PIT, 35), (drift.x0, F + 1, 39), WALL, floor="minecraft:packed_ice", ceiling="minecraft:deepslate_bricks")
    for y in (PIT + 1, PIT + 2):
        for z in (36, 37, 38):
            d.set((drift.x0, y, z), "minecraft:air")
    d.reserve((drift.x0, PIT + 1, 37), (drift.x0, PIT + 2, 37), "the way into the frozen cellar")
    d.chest((drift.x0 - 3, PIT + 1, 37), "east", loot_table="incursions:chests/loot/frostbound_barrow")
    d.set((drift.x0 - 3, PIT + 1, 36), "minecraft:soul_lantern[hanging=false]")
    d.set((drift.x0 - 3, PIT + 1, 38), "minecraft:skeleton_skull[rotation=4]")
    d.secret("frozen_cellar", (drift.x0 - 4, PIT + 1, 36), (drift.x0 - 1, PIT + 2, 38),
             message="The frozen cellar: someone else went through the snow before you.")
    # The near shelf: a frozen warrior who tried it without boots (his helmet on the edge), and a bench.
    for sx in (-1, 1):
        ice_spike(drift.cx + sx * 6, fz1 - 1, 3)
        d.set((drift.cx + sx * 4, S, fz1 - 1), "minecraft:spruce_stairs[facing=north]")
        d.set((drift.cx + sx * 6, S, PZ1 + 2), "minecraft:soul_lantern[hanging=false]")
    d.set((drift.cx - 2, S, PZ1 + 1), "minecraft:skeleton_skull[rotation=8]")
    d.set((drift.cx + 3, S, PZ1 + 1), "minecraft:snow[layers=2]")
    d.open_area((fx0, S, PZ0), (fx1, S, PZ1), "the drift field itself")
    d.open_area((drift.cx - 1, S, PZ1 + 1), (drift.cx + 1, S, fz1), "the walk in from the Ossuary")
    d.open_area((fx0, S, PZ1 + 1), (fx1, S, PZ1 + 2), "the snow's edge")
    # The housecarls' rest: biers along the far shelf, the key on a cairn between them.
    for sx in (-1, 1):
        bier(drift.cx + sx * 5, fz0 + 2)
        ice_spike(drift.cx + sx * 7, fz0 + 5, 3)
    for x in range(drift.cx - 1, drift.cx + 2):
        d.set((x, S, fz0), "minecraft:packed_ice")
    d.chest((drift.cx, S, fz0 + 1), "south", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.set((drift.cx, S + 1, fz0), "minecraft:light_blue_wall_banner[facing=south]")
    d.open_area((fx0, S, fz0 + 3), (fx1, S, PZ0 - 1), "the landing on the far shelf")
    lootkit.lanterns(d, drift, chain=3, soul=True, step=6, pad=3)
    froze(fx0, PZ1 + 1, fx1, fz1, 0.08)
    froze(fx0, fz0, fx1, PZ0 - 1, 0.08)
    # The first one across wakes a causeway of ice so the rest can follow (and go back).
    causeway = [((x, F, z), "minecraft:packed_ice") for x in range(drift.cx - 1, drift.cx + 2) for z in range(PZ0, PZ1 + 1)]
    d.gate("drift_causeway", [], d.when(entities=[d.in_box((fx0, S, fz0), (fx1, S + 2, PZ0 - 1), players=True)]),
           actions=[d.act_place(causeway), d.act_sound("minecraft:block.glass.break", (drift.cx, S, 36), 1.0, 0.6)],
           message="The snow hardens into a causeway of ice behind you.")

    # ================================================================== Gallery of the Housecarls (east)
    gx0, gz0, gx1, gz1 = gal.inside()
    QUIET_X = gx0 + 7                       # the threshold (no sensors near it) ends here
    sensors = []
    for x in range(QUIET_X + 3, gx1 - 1, 4):
        for z in (gz0, gz1):
            sensors.append((x, S, z))
    for (x, y, z) in sensors:
        d.set((x, y, z), "minecraft:sculk_sensor[power=0,sculk_sensor_phase=inactive,waterlogged=false]")
        d.set((x, F, z), "minecraft:sculk")
    # Biers in the wall bays between the sensors, each with a sleeper's skull; sculk creeps over the floor.
    for x in range(QUIET_X + 1, gx1 - 2, 4):
        for z, dz in ((gz0, 1), (gz1, -1)):
            if (x, S, z) in sensors:
                continue
            d.set((x, S, z), "minecraft:polished_deepslate")
            d.set((x + 1, S, z), bs("minecraft:polished_deepslate_slab", type="bottom", waterlogged="false"))
            d.set((x, S + 1, z), "minecraft:skeleton_skull[rotation=0]" if dz > 0 else "minecraft:skeleton_skull[rotation=8]")
    rng = d.rng
    for x in range(QUIET_X, gx1 + 1):
        for z in range(gz0, gz1 + 1):
            if rng.random() < 0.22 and d.get((x, F, z)).split("[")[0] != "minecraft:sculk":
                d.set((x, F, z), "minecraft:sculk")
    # The threshold: a lectern, a pair of braziers, the warning in the room itself.
    for sz in (-1, 1):
        d.set((gx0 + 2, S, gal.cz + sz * 3), "minecraft:soul_campfire[lit=true,facing=east]")
        d.set((gx0 + 5, S, gal.cz + sz * 4), "minecraft:polished_deepslate")
        d.set((gx0 + 5, S + 1, gal.cz + sz * 4), "minecraft:skeleton_skull[rotation=4]")
    d.lectern((gx0 + 4, S, gal.cz - 2), "east", "Rite of the Gallery", [
        "Here the Thane's housecarls take their rest.\n\nTread as the mourners did, who wept without a sound.",
    ], author="The barrow-wardens")
    d.open_area((gx0, S, gz0), (gx1, S, gz1), "the gallery floor (its sleepers want it bare)")
    lootkit.lanterns(d, gal, chain=1, soul=True, step=8, pad=4)
    # The reliquary behind bars at the far end.
    box, wall_cells = lootkit.side_room(d, st, "e", gal, 3, 5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "z"))
    d.chest((box[2] - 2, S, gal.cz), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((box[2] - 2, S, gal.cz - 1), "west", loot_table="incursions:chests/loot/frostbound_barrow")
    d.set((box[2] - 2, S, gal.cz + 1), "minecraft:polished_deepslate")
    d.set((box[2] - 2, S + 1, gal.cz + 1), "minecraft:white_candle[candles=3,lit=true]")
    d.hanging_lantern(box[2] - 2, F + 5, gal.cz, chain=1, soul=True)
    zone_a, zone_b = (QUIET_X, S, gz0), (gx1, S + 3, gz1)
    in_zone = d.in_box(zone_a, zone_b, players=True)
    heard = d.when(any=[d.when(blocks=[(c, "minecraft:sculk_sensor", {"sculk_sensor_phase": "active"})]) for c in sensors])
    quiet = d.when(any=[d.when(flags=["woken"]), d.when(flags=["gallery_done"])])
    d.trigger("gallery_wakes", d.when(all=[heard], entities=[in_zone], not_=quiet), [
        d.act_flag("woken"),
        d.act_spawn([((gx1 - 3, S, gal.cz - 2), draugr()), ((gx1 - 3, S, gal.cz + 2), draugr())]),
        d.act_sound("minecraft:block.sculk_shrieker.shriek", (gal.cx, S, gal.cz), 1.0, 0.8),
    ], message="Something heard you. Two of the sleepers rise.")
    d.trigger("gallery_settles", d.when(flags=["woken"], entities=[d.in_box((gx0, S, gz0), (QUIET_X - 1, S + 3, gz1), players=True)],
                                        not_=d.when(entities=[in_zone])),
              [d.act_clear_flag("woken")], hold_ticks=60, message="The gallery is still again.")
    d.gate("reliquary", [(c, "minecraft:air") for c in wall_cells],
           d.when(entities=[d.in_box((gx1 - 3, S, gz0), (gx1, S + 2, gz1), players=True)], not_=d.when(flags=["woken"])),
           actions=[d.act_flag("gallery_done")], message="Not one sleeper stirred. The reliquary bars slide away.")

    # ================================================================== Vestibule and the two locks
    p.lock(d_lock1, "minecraft:chiseled_deepslate", "minecraft:packed_ice")
    p.lock(d_lock2, "minecraft:chiseled_deepslate", "minecraft:packed_ice")
    for sx in (-1, 1):
        d.set((CX + sx * 3, S, vest.cz), "minecraft:soul_lantern[hanging=false]")
    d.open_area((vest.x0 + 1, S, vest.z0 + 1), (vest.x1 - 1, S, vest.z1 - 1), "the lock vestibule")

    # ================================================================== Thane's Hall (boss)
    tx0, tz0, tx1, tz1 = thane.inside()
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
    d.chest((CX - 7, S, thane.z0 + 2), "south", loot_table="incursions:chests/loot/frostbound_barrow_reliquary")
    d.chest((CX + 7, S, thane.z0 + 2), "south", loot_table="incursions:chests/loot/frostbound_barrow")
    for x in (CX - 7, CX + 7):
        d.set((x, S + 3, thane.z0 + 1), "minecraft:light_blue_wall_banner[facing=south]")
    lootkit.lanterns(d, thane, chain=4, soul=True, step=8, pad=4)
    lootkit.mirror_pots(d, thane, "s")
    froze(tx0, tz0 + 5, tx1, tz1, 0.05)
    # The three rime pillars: while any stands, the Thane can't be hurt. They grow back.
    rime = {"rime_w": (CX - 6, 30), "rime_e": (CX + 6, 30), "rime_n": (CX, 21)}
    PILLAR = ["minecraft:packed_ice", "minecraft:blue_ice", "minecraft:packed_ice"]
    regrow = []
    for bid, (x, z) in rime.items():
        cells = [(x, S + i, z) for i in range(3)]
        for c, b in zip(cells, PILLAR):
            d.set(c, b)
            regrow.append((c, b))
        d.set((x, F, z), "minecraft:blue_ice")
        d.breakable(bid, cells, hits=4)
    d.open_area((tx0, S, tz0 + 4), (tx1, S, tz1), "the Thane's hall: room to fight round the pillars")
    thane_mob = {"entity": "cataclysm:royal_draugr", "fallback": "minecraft:stray", "count": 1, "name": "The Rime Thane",
                 "boss": True, "equipment": {"head": "minecraft:chainmail_helmet"}}
    d.encounter("thane", (tx0, S, tz0), (tx1, thane.top - 1, tz1), [
        [((CX, S, thane.cz), thane_mob), ((CX - 6, S, thane.cz + 4), draugr()),
         ((CX + 6, S, thane.cz + 4), draugr(extra=1))],
    ], seal=p.cells(d_lock2), required=True, boss=True, boss_bar="The Rime Thane",
        title="The Rime Thane", cleared_message="The Thane shatters like old ice. The heart lies open.",
        boss_script=d.boss_script(
            shield=d.when(flags=[f"broken:{b}" for b in rime]), vulnerable_ticks=300,
            shield_reset=[*(d.act_clear_flag(f"broken:{b}") for b in rime), d.act_place(regrow),
                          d.act_sound("minecraft:block.glass.place", (CX, S, thane.cz), 1.0, 0.6),
                          d.act_message("Rime creeps back up the three pillars. The Thane stands untouched again.")],
            phases=[(0.5, [d.act_spawn([((CX - 8, S, tz1 - 2), draugr()), ((CX + 8, S, tz1 - 2), draugr())])],
                     "The Thane strikes the floor and his dead answer.")],
            abilities=[d.ability("aggro", every=20),
                       d.ability("shockwave", every=160, radius=5.0, strength=0.8, amount=2.0, when="shielded"),
                       d.ability("summon", every=400, max=2, from_phase=1,
                                 mobs=[((CX - 6, S, tz1 - 3), draugr()), ((CX + 6, S, tz1 - 3), draugr())])]))

    lootkit.clear_scatter(d)
    d.skin("minecraft:deepslate_bricks")

    d.view("overview", (100, 105, 110), (CX, 5, 44), ortho=40, clip_y=F + 6, caption="The whole barrow from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 77), (CX, S + 1, 64), fov=75, caption="Arrival at the Barrow Mouth")
    d.view("cache", (mouth.x0 + 2, S + 1.6, 75), (mx1, S + 1, 75), fov=70, caption="Snow drifting in from a crack in the Mouth's east wall")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S, hall.z0), fov=80, caption="The Ice Hall: slippery floor, the frozen guard, the two locks beyond")
    d.view("ossuary", (oss.x1 - 1, S + 1.6, oss.cz), (oss.x0, S + 1, oss.cz), fov=80, caption="The Ossuary, and the housecarl's footlocker before the bone wall")
    d.view("drift", (drift.cx, S + 2.5, fz1), (drift.cx, S, fz0), fov=80, caption="The Drift Field: powder snow over a pit, the key on the far shelf")
    d.view("pit", (drift.cx + 4, PIT + 2.6, 40), (drift.x0, PIT + 1, 37), fov=80, caption="In the pit under the snow, and the way into the frozen cellar")
    d.view("gallery", (gx0 + 1, S + 1.6, gal.cz), (gx1, S + 0.5, gal.cz), fov=75, caption="The Gallery of the Housecarls: sculk sensors listen between the biers")
    d.view("thane", (CX, S + 3, vest.z0 - 1.5), (CX, S + 2, thane.z0), fov=80, caption="The Thane's Hall: three rime pillars and the heart on its ice cairn")
    return d
