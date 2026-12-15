"""The Sandswept Tomb: a loot dungeon (no story). Won random rifts sometimes hold open into it.

A desert king's tomb, half buried, still guarded by the wrapped dead.

Route: Tomb Steps (arrival) -> the Hall of Kings: obelisks and braziers, husks rise (fight, seals) with
  west  the Crypt of the Sun: husks (fight); three levers under three glyphs, pull the one under gold
  east  the Crypt of the Moon: the same, mirrored
  Both right levers pulled (and no wrong ones) -> the sealed door in the north wall slides open
  north the King's Chamber: the Sand-Wrapped King (boss, required) -> the heart + reliquary.
"""
import lootkit

F = 5
S = F + 1
CX = 34


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Sandswept Tomb", seed=1302)
    d.spec.update({
        "id": "loot/sandswept_tomb",
        "intro_title": "The Sandswept Tomb",
        "intro_subtitle": "Mind the wrappings.",
        "completion_title": "The king sleeps again",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 3,
        "min_tier": 0,
    })
    st = lootkit.Style(kit,
                       wall=Mix(("minecraft:sandstone", 6), ("minecraft:cut_sandstone", 3), ("minecraft:smooth_sandstone", 1)),
                       floor=Mix(("minecraft:smooth_sandstone", 5), ("minecraft:sandstone", 2), ("minecraft:sand", 1)),
                       ceil=Mix(("minecraft:cut_sandstone", 4), ("minecraft:sandstone", 2)),
                       base="minecraft:smooth_red_sandstone", trim="minecraft:chiseled_sandstone",
                       border="minecraft:cut_red_sandstone", stair="minecraft:sandstone_stairs",
                       pillar="minecraft:cut_sandstone", pillar_foot="minecraft:smooth_red_sandstone",
                       pillar_cap="minecraft:chiseled_sandstone", pillar_band="minecraft:orange_terracotta")
    p = lootkit.Plan(d, st, F)
    steps = p.room("steps", CX - 6, 70, CX + 6, 80, 7, step=4)
    hall = p.room("hall", CX - 12, 46, CX + 12, 70, 10, step=6)
    sun = p.room("sun", CX - 28, 50, CX - 12, 66, 8, step=5, columns="ns")
    moon = p.room("moon", CX + 12, 50, CX + 28, 66, 8, step=5, columns="ns")
    king = p.room("king", CX - 10, 22, CX + 10, 46, 12, step=5)
    d_steps = p.door(steps, "n")
    d_sun = p.door(hall, "w")
    d_moon = p.door(hall, "e")
    d_king = p.door(hall, "n", width=3, height=4, kind="plain")
    p.niche(steps, "s", why="sand drift")
    p.niche(sun, "w", width=9, height=4, why="lever wall")
    p.niche(moon, "e", width=9, height=4, why="lever wall")
    p.niche(king, "n", width=5, height=6, why="throne")
    p.build()

    def drift(x0, z0, x1, z1, chance=0.08):
        """Sand blown in over the floor, with the odd dead bush."""
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, S, z)) and not d.is_air((x, F, z)):
                    d.set((x, F, z), "minecraft:sand")
                    if d.rng.random() < 0.1:
                        d.set((x, S, z), "minecraft:dead_bush")

    # ================================================================== Tomb Steps (arrival)
    d.set_entry((CX, S, 76))
    for x in range(CX - 2, CX + 3):          # a drift of sand against the south wall
        h = 2 if abs(x - CX) < 2 else 1
        for y in range(S, S + h):
            d.set((x, y, steps.z1 - 1), "minecraft:sand")
    d.lectern((CX - 3, S, 75), "east", "Robber's Diary", [
        "Got in. The great hall is all statues and fire bowls.\n\nThe north door is sealed. Two crypts, "
        "sun and moon, each with three levers.",
        "Pulled the wrong one in the sun crypt and the wall laughed at me.\n\nThe old tablets say: "
        "the king trusts only gold. Pull the lever under the gold. Leave the rest.",
    ], author="A sandy robber")
    lootkit.lanterns(d, steps, chain=2, step=6, pad=4)
    lootkit.mirror_pots(d, steps, "s")
    drift(*steps.inside(), 0.06)

    # ================================================================== Hall of Kings (fight)
    x0, z0, x1, z1 = hall.inside()
    # Two rows of obelisks with braziers on top, mirrored.
    for sx in (-1, 1):
        for z in (hall.cz - 8, hall.cz + 8):
            x = CX + sx * 7
            d.set((x, S, z), "minecraft:chiseled_red_sandstone")
            d.set((x, S + 1, z), "minecraft:cut_sandstone")
            d.set((x, S + 2, z), "minecraft:chiseled_sandstone")
            d.set((x, S + 3, z), "minecraft:campfire[facing=south,lit=true,signal_fire=false,waterlogged=false]")
    # A strip of red sandstone down the middle like a processional carpet.
    for z in range(z0 + 1, z1):
        d.set((CX, F, z), "minecraft:cut_red_sandstone")
    lootkit.lanterns(d, hall, chain=3, step=8, pad=4)
    lootkit.mirror_pots(d, hall, "n")
    drift(x0 + 1, z0 + 1, x1 - 1, z1 - 1, 0.05)
    seal = p.open_cells(d_steps) + p.open_cells(d_sun) + p.open_cells(d_moon)
    d.encounter("hall", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 5, S, hall.cz - 4), {"entity": "minecraft:husk", "count": 1}),
         ((CX + 5, S, hall.cz - 4), {"entity": "minecraft:husk", "count": 1, "per_extra_player": 1}),
         ((CX, S, z0 + 2), {"entity": "minecraft:husk", "count": 1})],
        [((CX - 9, S, z0 + 2), {"entity": "minecraft:husk", "count": 1, "per_extra_player": 1}),
         ((CX + 9, S, z0 + 2), {"entity": "minecraft:skeleton", "count": 1})],
    ], seal=seal, title="The wrapped dead wake", cleared_message="Sand settles over the hall.")

    # ================================================================== Crypts of the Sun and Moon
    levers_ok = []

    def crypt(r, side, name, right_index, glyph_block):
        cx0, cz0, cx1, cz1 = r.inside()
        wall_x = r.x0 if side == "w" else r.x1
        face = "east" if side == "w" else "west"
        into = 1 if side == "w" else -1
        # A plain panel for the lever puzzle, three levers under three glyphs.
        for z in range(r.cz - 4, r.cz + 5):
            for y in range(S, S + 4):
                d.set((wall_x, y, z), "minecraft:smooth_sandstone")
        for i, z in enumerate((r.cz - 3, r.cz, r.cz + 3)):
            lever = (wall_x + into, S + 1, z)
            d.set(lever, f"minecraft:lever[face=wall,facing={face},powered=false]")
            d.set((wall_x, S + 3, z), "minecraft:gold_block" if i == right_index else glyph_block)
            levers_ok.append((lever, "minecraft:lever", {"powered": "true" if i == right_index else "false"}))
            d.reserve((wall_x + 2 * into, S, z), (wall_x + 2 * into, S + 1, z), f"standing room at the {name} lever")
        # Sarcophagi in the north and south walls, between the columns.
        for z, dz in ((r.z0, 1), (r.z1, -1)):
            for x in (r.cx - 3, r.cx + 3):
                d.set((x, S, z + dz), "minecraft:smooth_sandstone")
                d.set((x + 1, S, z + dz), "minecraft:smooth_sandstone")
                d.set((x - 1, S, z + dz), "minecraft:smooth_sandstone")
                d.set((x, S + 1, z + dz), "minecraft:skeleton_skull")
        d.chest((r.cx, S, r.z0 + 1), "south", loot_table="incursions:chests/loot/sandswept_tomb")
        d.hanging_lantern(r.cx, r.top, r.cz - 3, chain=2)
        d.hanging_lantern(r.cx, r.top, r.cz + 3, chain=2)
        drift(cx0, cz0 + 1, cx1, cz1 - 1, 0.05)
        mobs = [((r.cx - 3, S, r.cz - 4), {"entity": "minecraft:husk", "count": 1}),
                ((r.cx + 3, S, r.cz + 4), {"entity": "minecraft:husk", "count": 1, "per_extra_player": 1}),
                ((r.cx, S, r.cz + 4), {"entity": "minecraft:skeleton", "count": 1})]
        lo_x = cx0 + (2 if side == "w" else 0)
        hi_x = cx1 - (0 if side == "w" else 2)
        d.encounter(name, (lo_x, S, cz0), (hi_x, r.top - 1, cz1), [mobs], title=f"The {name} crypt stirs")

    crypt(sun, "w", "sun", 0, "minecraft:chiseled_sandstone")
    crypt(moon, "e", "moon", 2, "minecraft:chiseled_sandstone")
    for r, side in ((sun, "w"), (moon, "e")):
        d.lectern((r.cx, S, r.cz), "west" if side == "w" else "east", "Tablet of " + ("the Sun" if side == "w" else "the Moon"), [
            "Three hands reach for the king.\n\nOne carries gold. Two carry lies.\n\nThe door opens for the honest hand only.",
        ], author="The tomb priests")

    # ================================================================== the sealed door and the King's Chamber
    door_cells = p.fill_door(d_king, "minecraft:chiseled_sandstone")
    d.gate("seal", [(c, "minecraft:air") for c in door_cells], {"blocks": levers_ok},
           message="Stone grinds on stone. The king's door slides open.")
    kx0, kz0, kx1, kz1 = king.inside()
    # The throne: a stepped dais against the north wall, the heart on top.
    for step in range(3):
        for x in range(CX - 3 - step, CX + 4 + step):
            for y in range(S, S + 3 - step):
                d.set((x, y, king.z0 + 1 + step), "minecraft:smooth_sandstone" if step else "minecraft:cut_red_sandstone")
            d.set((x, S + 2 - step, king.z0 + 2 + step), bs("minecraft:smooth_sandstone_stairs", facing="north"))
    for x in range(CX - 3, CX + 4):
        d.set((x, S + 2, king.z0 + 1), "minecraft:cut_red_sandstone")
    d.set_heart((CX, S + 3, king.z0 + 1))
    for x in (CX - 2, CX + 2):
        for y in range(S + 3, S + 6):
            d.set((x, y, king.z0 + 1), "minecraft:gold_block" if y == S + 5 else "minecraft:chiseled_red_sandstone")
    for x in range(CX - 1, CX + 2):
        d.set((x, S + 5, king.z0 + 1), "minecraft:gold_block")
    # Guardian statues either side of the throne and the treasure.
    d.chest((CX - 6, S, king.z0 + 2), "south", loot_table="incursions:chests/loot/sandswept_tomb_reliquary")
    d.chest((CX + 6, S, king.z0 + 2), "south", loot_table="incursions:chests/loot/sandswept_tomb")
    for x in (CX - 6, CX + 6):
        d.set((x, S + 3, king.z0 + 1), "minecraft:orange_wall_banner[facing=south]")
    for sx in (-1, 1):
        for z in (king.cz - 2, king.cz + 6):
            x = CX + sx * 6
            d.set((x, S, z), "minecraft:chiseled_red_sandstone")
            d.set((x, S + 1, z), "minecraft:cut_sandstone")
            d.set((x, S + 2, z), "minecraft:campfire[facing=south,lit=true,signal_fire=false,waterlogged=false]")
    lootkit.lanterns(d, king, chain=4, step=8, pad=4)
    lootkit.mirror_pots(d, king, "s")
    drift(kx0, kz0 + 4, kx1, kz1, 0.05)
    king_mob = {"entity": "minecraft:husk", "count": 1, "name": "The Sand-Wrapped King", "health_multiplier": 4.0,
                "equipment": {"mainhand": "minecraft:golden_sword", "head": "minecraft:golden_helmet"}}
    d.encounter("king", (kx0, S, kz0), (kx1, king.top - 1, kz1), [
        [((CX, S, king.cz), king_mob), ((CX - 4, S, king.cz + 4), {"entity": "minecraft:husk", "count": 1}),
         ((CX + 4, S, king.cz + 4), {"entity": "minecraft:husk", "count": 1, "per_extra_player": 1})],
        [((CX - 8, S, king.cz - 4), {"entity": "minecraft:skeleton", "count": 1}),
         ((CX + 8, S, king.cz - 4), {"entity": "minecraft:husk", "count": 1, "per_extra_player": 1})],
    ], seal=p.cells(d_king), required=True, boss=True,
        title="The Sand-Wrapped King", cleared_message="The king crumbles into sand. The heart lies open.")

    lootkit.clear_scatter(d)
    d.skin("minecraft:sandstone")
    # Sand on the bottom layer would fall into the void when the tomb is placed: bed it on sandstone.
    for (x, y, z), b in list(d.blocks.items()):
        if b == "minecraft:sand" and d.is_air((x, y - 1, z)):
            d.set((x, y - 1, z), "minecraft:sandstone")

    d.view("overview", (100, 105, 110), (CX, 5, 48), ortho=32, clip_y=F + 6, caption="The whole tomb from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 77), (CX, S + 1, 64), fov=75, caption="Arrival on the Tomb Steps")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S, hall.z0), fov=80, caption="The Hall of Kings and the sealed north door")
    d.view("sun", (sun.x1 - 1, S + 1.6, sun.cz), (sun.x0, S + 1.5, sun.cz), fov=80, caption="The Crypt of the Sun: pull the lever under the gold")
    d.view("moon", (moon.x0 + 1, S + 1.6, moon.cz), (moon.x1, S + 1.5, moon.cz), fov=80, caption="The Crypt of the Moon, mirrored")
    d.view("king", (CX, S + 3, hall.z0 - 1.5), (CX, S + 2, king.z0), fov=80, caption="The King's Chamber and the heart on the throne")
    return d
