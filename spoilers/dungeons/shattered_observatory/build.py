"""The Shattered Observatory: a medium loot dungeon (no story), from difficulty tier 1. Won random rifts
sometimes hold open into it.

A star-watchers' observatory from Vael, two floors high, its great telescope still pointed at a sky
that isn't there any more. Three Rift Keys, three Rift Locks.

Size M. Ground floor
  Gatehouse (arrival) -> the Great Rotunda (fight, seals) and its orrery: three planets on pedestals round the
    sun, four sockets each. Strike a planet and it steps on a socket clockwise, and the gearing drags the next
    planet inward along a step with it. Line all three up north, between the sun and the great lens -> the
    orrery's base opens -> ladder down to the sun vault -> Rift Key I.
    west  the Lens Workshop: grind a lens the proper way: coarse wheel, fine wheel, wash basin, brass mount, in
          that order (a step out of turn cracks it) -> the cage opens -> Rift Key II
    east  the Clockwork Gallery: its keepers, then its prize exhibit, the Prowler (Cataclysm mini-boss) -> chest
    north Rift Lock I -> the Stair Hall: a grand double stair up to the landing
Upper floor (from the landing)
    west  the Star Archive: twenty copper star-lamps in the west wall; strike one to light or snuff it. Light
          the constellation framed in gold on the ceiling above -> Rift Key III
    east  the Armillary Room: its keepers (fight) -> two chests
    north the Vestibule: Rift Locks II and III one after the other -> the Telescope Dome: the Stargazer (an
          evoker). Starlight is the only thing that touches him: crank open all three dome shutters (the
          wheels on the west, east and north walls) and he is exposed for twelve seconds before they slam.
Secrets: the cubby under the landing (a dark doorway in the Stair Hall's north wall); the clock works behind the
  Gallery's pendulum case (the one weathered copper panel in a wall of polished copper).
"""
import lootkit

F = 5
S = F + 1
CX = 50
UP = F + 8          # upper floor level (blocks at UP, players stand at UP + 1)
US = UP + 1


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Shattered Observatory", seed=1401)
    d.spec.update({
        "id": "loot/shattered_observatory",
        "intro_title": "The Shattered Observatory",
        "intro_subtitle": "The stars went out. The watchers didn't notice.",
        "completion_title": "The great lens goes dark",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 2,
        "min_tier": 1,
        "size": "M",
    })
    SKY = Mix(("minecraft:black_concrete", 12), ("minecraft:sea_lantern", 0.6))
    st = lootkit.Style(kit,
                       wall=Mix(("minecraft:quartz_bricks", 6), ("minecraft:smooth_quartz", 2), ("minecraft:calcite", 1)),
                       floor=Mix(("minecraft:polished_blackstone", 6), ("minecraft:polished_blackstone_bricks", 2)),
                       ceil=SKY,
                       base="minecraft:polished_blackstone_bricks", trim="minecraft:chiseled_quartz_block",
                       border="minecraft:waxed_cut_copper", stair="minecraft:quartz_stairs",
                       pillar="minecraft:quartz_pillar[axis=y]", pillar_foot="minecraft:polished_blackstone_bricks",
                       pillar_cap="minecraft:chiseled_quartz_block", pillar_band="minecraft:waxed_cut_copper")
    p = lootkit.Plan(d, st, F)
    gate = p.room("gate", CX - 6, 100, CX + 6, 110, 7, step=4)
    rot = p.room("rotunda", CX - 14, 70, CX + 14, 100, 16, step=6)
    lens = p.room("lens", CX - 34, 75, CX - 14, 95, 9, step=5, columns="ns")
    gall = p.room("gallery", CX + 14, 75, CX + 34, 95, 9, step=5, columns="ns")
    stair = p.room("stair", CX - 8, 54, CX + 8, 70, 18, columns="")
    arch = p.room("archive", CX - 28, 50, CX - 8, 64, 12, y0=UP, step=5, columns="ns")
    armil = p.room("armillary", CX + 8, 50, CX + 28, 64, 10, y0=UP, step=5, columns="ns")
    vest = p.room("vestibule", CX - 4, 46, CX + 4, 54, 6, y0=UP, columns="", cornice=False)
    dome = p.room("dome", CX - 14, 16, CX + 14, 46, 18, y0=UP, step=6)
    d_gate = p.door(gate, "n")
    d_lens = p.door(rot, "w")
    d_gall = p.door(rot, "e")
    d_l1 = p.door(rot, "n", kind="plain")
    d_arch = p.door(arch, "e", at=57)
    d_armil = p.door(armil, "w", at=57)
    d_l2 = p.door(vest, "s", kind="plain")
    d_l3 = p.door(vest, "n", kind="plain")
    p.niche(gate, "s", why="gate shrine")
    p.niche(lens, "n", why="key cage", reserve=True)
    p.niche(gall, "e", why="pendulum case", reserve=True)
    p.niche(arch, "s", why="key cage", reserve=True)
    p.niche(dome, "n", width=7, height=8, why="telescope")
    p.build()

    def star_floor(r, chance=0.02):
        x0, z0, x1, z1 = r.inside(2)
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, r.y0 + 1, z)):
                    d.set((x, r.y0, z), "minecraft:gold_block")

    def planet(x, z, y_ceiling, chain, block):
        for i in range(1, chain + 1):
            d.set((x, y_ceiling - i, z), "minecraft:chain[axis=y]")
        d.set((x, y_ceiling - chain - 1, z), block)

    # ================================================================== Gatehouse (arrival)
    d.set_entry((CX, S, 106))
    for x in range(CX - 1, CX + 2):
        d.set((x, S, gate.z1 - 1), "minecraft:polished_blackstone_bricks")
    d.set((CX, S + 1, gate.z1 - 1), "minecraft:lodestone")
    d.lectern((CX - 3, S, 105), "east", "Duty Roster", [
        "OBSERVATORY OF THE LAST SKY\n\nNight watch. Nothing to report. Nothing to report for four hundred "
        "years, since the sky went out.",
        "The Stargazer still won't leave the dome. Says the light will come back if he watches hard enough.\n\n"
        "He hates the shutters open. Says starlight 'goes right through him'. Well, it would.",
    ], author="The Night Warden")
    lootkit.lanterns(d, gate, chain=2, step=6, pad=4)
    lootkit.mirror_pots(d, gate, "s")
    d.open_area((CX - 2, S, gate.z0 + 1), (CX + 2, S, gate.z1 - 2), "the arrival walk")

    # ================================================================== Great Rotunda (hub fight)
    x0, z0, x1, z1 = rot.inside()
    RZ = rot.cz
    # The orrery: a glowing sun on a chain over a dais, planets hanging round it.
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            if abs(dx) + abs(dz) <= 3:
                d.set((CX + dx, S, RZ + dz), "minecraft:polished_blackstone_bricks")
    d.set((CX, S + 1, RZ), "minecraft:lodestone")
    sun_y = S + 7
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            for dz in range(-1, 2):
                if abs(dx) + abs(dy) + abs(dz) <= 2:
                    d.set((CX + dx, sun_y + dy, RZ + dz), "minecraft:glowstone")
    for y in range(sun_y + 2, rot.top):
        d.set((CX, y, RZ), "minecraft:chain[axis=y]")
    # The orrery: three planets on pedestals round the sun, four sockets a ring (north, east, south, west).
    RINGS = [(5, "minecraft:waxed_copper_block"), (8, "minecraft:lapis_block"), (11, "minecraft:emerald_block")]
    DIRS = [(0, -1), (1, 0), (0, 1), (-1, 0)]            # N, E, S, W: clockwise seen from above
    START = [2, 3, 1]                                    # each planet's starting socket
    sock = lambda r, k: (CX + DIRS[k][0] * RINGS[r][0], S + 1, RZ + DIRS[k][1] * RINGS[r][0])
    for r, (rad, block) in enumerate(RINGS):
        for dx in range(-rad - 1, rad + 2):
            for dz in range(-rad - 1, rad + 2):
                if rad * rad - rad <= dx * dx + dz * dz <= rad * rad + rad:
                    d.set((CX + dx, F, RZ + dz), "minecraft:waxed_cut_copper")
        for k in range(4):
            x, y, z = sock(r, k)
            d.set((x, S, z), "minecraft:chiseled_quartz_block")
            if k == START[r]:
                d.set((x, y, z), block)
    AIR = "minecraft:air"

    def moves(r, k):
        return [(sock(r, k), AIR), (sock(r, (k + 1) % 4), RINGS[r][1])]
    for r in range(3):
        for k in range(4):
            here = d.when(touched=[(sock(r, k), 4)], blocks=[(sock(r, k), RINGS[r][1], {})])
            snd = d.act_sound("minecraft:block.grindstone.use", sock(r, k), 0.8, 1.3)
            if r == 0:
                d.trigger(f"orrery_{r}{k}", here, [d.act_place(moves(r, k)), snd])
                continue
            for m in range(4):          # the gearing drags the next planet in one socket along too
                d.trigger(f"orrery_{r}{k}_{m}", d.when(all=[here], blocks=[(sock(r - 1, m), RINGS[r - 1][1], {})]),
                          [d.act_place(moves(r, k) + moves(r - 1, m)), snd])
    aligned = d.when(blocks=[(sock(r, 0), RINGS[r][1], {}) for r in range(3)])
    # The sun vault under the dais: the orrery's base opens on a ladder down.
    d.room((CX - 3, F - 5, RZ - 5), (CX + 3, F, RZ + 1), st.wall, floor=st.floor, ceiling=st.floor)
    d.set((CX, F, RZ), "minecraft:polished_blackstone_bricks")
    for y in range(F - 4, F):
        d.set((CX, y, RZ), "minecraft:ladder[facing=north,waterlogged=false]")
    LADDER = "minecraft:ladder[facing=north,waterlogged=false]"
    d.gate("orrery", [((CX, S + 1, RZ), AIR)], aligned, hold_ticks=10,
           actions=[d.act_place([((CX, S, RZ), LADDER), ((CX, F, RZ), LADDER)])],
           message="Sun, three worlds and the great lens stand in a line. The orrery's base slides open.")
    d.chest((CX, F - 4, RZ - 3), "south", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((CX - 1, F - 4, RZ - 3), "south", loot_table="incursions:chests/loot/shattered_observatory")
    d.set((CX + 1, F - 4, RZ - 3), "minecraft:lantern[hanging=false,waterlogged=false]")
    d.set((CX - 2, F - 4, RZ - 1), "minecraft:glowstone")
    d.set((CX + 2, F - 4, RZ - 1), "minecraft:glowstone")
    d.open_area((x0, S, RZ - 12), (x1, S, RZ + 12), "the orrery: its rings need walking room")
    d.open_area((CX - 2, S, z0), (CX + 2, S, z1), "the aisle from the gate to the stair")
    for sx in (-1, 1):
        for sz in (-1, 1):
            x, z = CX + sx * 11, RZ + sz * 12
            d.set((x, S, z), "minecraft:polished_blackstone_bricks")
            d.set((x, S + 1, z), "minecraft:lodestone")
    lootkit.mirror_pots(d, rot, "ns")
    for sx in (-1, 1):
        for sz in (-1, 1):
            d.hanging_lantern(CX + sx * 9, rot.top, RZ + sz * 9, chain=5)
    star_floor(rot)
    seal = p.open_cells(d_gate) + p.open_cells(d_lens) + p.open_cells(d_gall)
    d.encounter("rotunda", (x0, S, z0), (x1, rot.top - 1, z1 - 4), [
        [((CX - 6, S, RZ - 6), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 6, S, RZ - 6), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX, S, z0 + 2), {"entity": "minecraft:skeleton", "count": 1})],
        [((CX - 10, S, z0 + 2), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1}),
         ((CX + 10, S, z0 + 2), {"entity": "minecraft:pillager", "count": 1}),
         ((CX, S, RZ - 8), {"entity": "minecraft:zombie", "count": 1})],
    ], seal=seal, title="The watchers wake", cleared_message="The orrery creaks round once more.")

    # ================================================================== Lens Workshop (west, star levers)
    lx0, lz0, lx1, lz1 = lens.inside()
    # The four stations of the grinding, round the room; two of them look alike.
    coarse = (lens.x0 + 1, S + 1, lens.cz - 4)
    fine = (lens.x0 + 1, S + 1, lens.cz + 4)
    basin = (lens.cx + 4, S, lens.z1 - 1)
    mount = (lens.cx, S + 1, lens.z0 + 3)
    d.set((coarse[0], S, coarse[2]), "minecraft:cobblestone")
    d.set(coarse, "minecraft:grindstone[face=floor,facing=east]")
    d.set((coarse[0], S, coarse[2] + 1), "minecraft:gravel")
    d.set((fine[0], S, fine[2]), "minecraft:smooth_stone")
    d.set(fine, "minecraft:grindstone[face=floor,facing=east]")
    d.set((fine[0], S, fine[2] - 1), "minecraft:smooth_stone_slab[type=bottom,waterlogged=false]")
    d.set(basin, "minecraft:water_cauldron[level=3]")
    d.set((mount[0], S, mount[2]), "minecraft:waxed_copper_block")
    d.set(mount, lootkit.pane(kit, "minecraft:glass_pane", "x"))
    for x in (mount[0] - 1, mount[0] + 1):
        d.set((x, S, mount[2]), "minecraft:waxed_cut_copper")
        d.set((x, S + 1, mount[2]), "minecraft:lightning_rod[facing=up,powered=false,waterlogged=false]")
    for c in (coarse, fine, mount):
        d.reserve((c[0] + (1 if c[0] == lens.x0 + 1 else 0), S, c[2] + (1 if c == mount else 0)),
                  (c[0] + (1 if c[0] == lens.x0 + 1 else 0), S + 1, c[2] + (1 if c == mount else 0)), "room at a station")
    d.sequence("lens", [d.when(touched=[(coarse, 6)]), d.when(touched=[(fine, 6)]), d.when(touched=[(basin, 6)]),
                        d.when(touched=[(mount, 6)])],
               fail=[d.act_sound("minecraft:block.glass.break", mount, 1.0, 1.0), d.act_message("The lens cracks. Start again.")])
    box, wall_cells = lootkit.side_room(d, st, "n", lens, 3, 5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "x"))
    d.gate("lens_cage", [(c, "minecraft:air") for c in wall_cells], d.when(flags=["lens"]),
           message="A perfect lens. The cage in the north wall opens.")
    d.chest((lens.cx, S, box[1] + 2), "south", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.hanging_lantern(lens.cx, F + 5, box[1] + 2, chain=1)
    d.lectern((lens.cx + 3, S, lens.cz), "west", "Grinding Notes", [
        "Apprentice: a lens is ground rough before it is ground true, and no grit goes into the brass.\n\n"
        "If I find one more scratched lens in a mount I will mount YOU.",
    ], author="The Lens-Grinder")
    for sz in (-1, 1):
        d.set((lens.cx - 4, S, lens.cz + sz * 3), "minecraft:anvil[facing=north]")
        d.set((lens.cx - 5, S, lens.cz + sz * 3), "minecraft:smithing_table")
        d.set((lens.cx + 6, S, lens.cz + sz * 4), "minecraft:barrel[facing=up]")
    d.open_area((lens.cx - 2, S, lens.z0 + 4), (lens.x1 - 1, S, lens.z1 - 2), "the workshop floor between the stations")
    d.open_area((lens.x0 + 1, S, coarse[2] + 2), (lens.x0 + 5, S, fine[2] - 2), "the walk between the two wheels")
    for sz in (-1, 1):                                  # glass racks by the west wall, mirrored
        for dz in (5, 6, 7):
            z = lens.cz + sz * dz
            d.set((lens.x0 + 4, S, z), bs("minecraft:polished_blackstone_slab", type="top"))
            d.set((lens.x0 + 4, S + 1, z), lootkit.pane(kit, "minecraft:glass_pane", "z") if dz != 6 else "minecraft:candle[candles=2,lit=true]")
    # Workbenches with lenses (glass panes) along the south wall.
    for x in (lens.cx - 4,):
        d.set((x, S, lens.z1 - 1), bs("minecraft:polished_blackstone_slab", type="top"))
        d.set((x, S + 1, lens.z1 - 1), lootkit.pane(kit, "minecraft:glass_pane", "x"))
    d.chest((lens.cx, S, lens.z1 - 1), "north", loot_table="incursions:chests/loot/shattered_observatory")
    d.hanging_lantern(lens.cx - 3, lens.top, lens.cz, chain=2)
    d.hanging_lantern(lens.cx + 3, lens.top, lens.cz, chain=2)

    # ================================================================== Clockwork Gallery (east, gauntlet)
    gx0, gz0, gx1, gz1 = gall.inside()
    for sx in (-1, 1):                                   # display plinths with copper "clockwork"
        for sz in (-1, 1):
            x, z = gall.cx + sx * 4, gall.cz + sz * 4
            d.set((x, S, z), "minecraft:polished_blackstone_bricks")
            d.set((x, S + 1, z), "minecraft:waxed_copper_grate")
            d.set((x, S + 2, z), "minecraft:lightning_rod[facing=up,powered=false,waterlogged=false]")
    # The great clock on the east wall, its pendulum case below: the one panel of weathered copper in a wall
    # of polished copper gives way when struck (the clock works behind it are a secret).
    for z in range(gall.cz - 3, gall.cz + 4):
        for y in range(S, S + 7):
            d.set((gall.x1, y, z), "minecraft:waxed_cut_copper")
    for dz in range(-2, 3):
        for dy in range(-2, 3):
            if dz * dz + dy * dy in (4, 5):
                d.set((gall.x1, S + 4 + dy, gall.cz + dz), "minecraft:waxed_copper_block")
    d.set((gall.x1, S + 4, gall.cz), "minecraft:gold_block")
    d.set((gall.x1, S + 5, gall.cz), "minecraft:waxed_copper_grate")
    box2, wall2 = lootkit.side_room(d, st, "e", gall, 3, 5)
    case = [c for c in wall2 if c[1] < S + 2]
    for c in wall2:
        d.set(c, "minecraft:weathered_cut_copper" if c in case else "minecraft:waxed_cut_copper")
    d.breakable("clock_works", case, hits=4)
    for z in range(box2[1] + 1, box2[3]):
        d.set((box2[2] - 1, S + 1, z), "minecraft:waxed_copper_grate")
    d.chest((box2[2] - 2, S, gall.cz), "west", loot_table="incursions:chests/loot/shattered_observatory_reliquary")
    d.set((box2[2] - 2, S, gall.cz - 1), "minecraft:grindstone[face=floor,facing=north]")
    d.hanging_lantern(box2[2] - 2, F + 5, gall.cz, chain=1)
    d.secret("clock_works", (box2[0] + 1, S, gall.cz - 1), (box2[2] - 1, S + 1, gall.cz + 1),
             message="The clock works: still ticking, and still guarding the curator's best piece.")
    d.chest((gall.cx - 4, S, gall.cz), "east", loot_table="incursions:chests/loot/shattered_observatory")
    d.hanging_lantern(gall.cx, gall.top, gall.cz - 4, chain=2)
    d.hanging_lantern(gall.cx, gall.top, gall.cz + 4, chain=2)
    d.open_area((gx0, S, gall.cz - 2), (gx1, S, gall.cz + 2), "the gallery's middle walk")
    prowler = {"entity": "cataclysm:the_prowler", "fallback": "minecraft:zombie", "count": 1, "name": "The Prize Exhibit",
               "boss": True}
    d.encounter("gauntlet", (gx0, S, gz0), (gx1, gall.top - 1, gz1), [
        [((gall.cx + 4, S, gz0 + 1), {"entity": "minecraft:skeleton", "count": 1}),
         ((gall.cx + 4, S, gz1 - 1), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
        [((gall.cx + 6, S, gall.cz), prowler)],
    ], seal=p.open_cells(d_gall), boss=True, boss_bar="The Prize Exhibit",
        title="The gallery's exhibits come to life", cleared_message="The Prize Exhibit winds down for good.",
        boss_script=d.boss_script(abilities=[d.ability("aggro", every=20)]))

    # ================================================================== Stair Hall (lock I, double stair)
    p.lock(d_l1, "minecraft:chiseled_quartz_block", "minecraft:waxed_copper_block")
    SZ = stair.cz
    # Landing across the north part of the hall at the upper floor, held up by quartz columns.
    land_edge = stair.z0 + 7
    for x in range(stair.x0 + 1, stair.x1):
        for z in range(stair.z0 + 1, land_edge + 1):
            d.set((x, UP, z), "minecraft:polished_blackstone" if (x + z) % 2 else "minecraft:waxed_cut_copper")
        d.set((x, UP, land_edge), "minecraft:chiseled_quartz_block")
    for x in (CX - 4, CX, CX + 4):
        for y in range(S, UP):
            d.set((x, y, land_edge), "minecraft:quartz_pillar[axis=y]")
        d.set((x, S, land_edge), "minecraft:polished_blackstone_bricks")
    d.hanging_lantern(CX - 2, UP, stair.z0 + 4, chain=1)
    d.hanging_lantern(CX + 2, UP, stair.z0 + 4, chain=1)
    # Two flights up the side walls, rising north to the landing.
    for fx in ((stair.x0 + 1, stair.x0 + 2), (stair.x1 - 2, stair.x1 - 1)):
        for k in range(1, UP - F):
            z = land_edge + (UP - F - k)
            for x in fx:
                for y in range(S, F + k):
                    d.set((x, y, z), "minecraft:polished_blackstone_bricks")
                d.set((x, F + k, z), bs("minecraft:polished_blackstone_brick_stairs", facing="north"))
    # Balustrade along the landing edge between the flights.
    for x in range(stair.x0 + 3, stair.x1 - 2):
        d.set((x, US, land_edge), lootkit.wall_block(kit, "minecraft:polished_blackstone_brick_wall",
                                                      east=x < stair.x1 - 3, west=x > stair.x0 + 3))
    d.set((stair.x0 + 3, US + 1, land_edge), "minecraft:lantern[hanging=false,waterlogged=false]")
    d.set((stair.x1 - 3, US + 1, land_edge), "minecraft:lantern[hanging=false,waterlogged=false]")
    for x in (CX - 3, CX + 3):
        d.hanging_lantern(x, stair.top, SZ + 4, chain=4)
    d.reserve((stair.x0 + 1, US, stair.z0 + 1), (stair.x1 - 1, US + 2, land_edge - 1), "the landing")
    d.reserve((CX - 1, S, land_edge + 1), (CX + 1, S + 1, stair.z1 - 1), "the way from the lock to the stairs")
    # The cubby under the landing (a secret): a dark doorway in the north wall, in the landing's shadow.
    d.room((CX - 2, F, stair.z0 - 5), (CX + 2, F + 4, stair.z0), st.wall, floor=st.floor, ceiling="minecraft:polished_blackstone")
    d.fill((CX - 2, F + 5, stair.z0 - 5), (CX + 2, UP - 1, stair.z0 - 1), "minecraft:polished_blackstone_bricks", only_air=True)
    for y in (S, S + 1):
        d.set((CX, y, stair.z0), "minecraft:air")
    d.reserve((CX, S, stair.z0), (CX, S + 1, stair.z0), "the doorway into the cubby")
    d.chest((CX, S, stair.z0 - 3), "south", loot_table="incursions:chests/loot/shattered_observatory")
    d.set((CX - 1, S, stair.z0 - 3), "minecraft:red_bed[facing=south,part=head,occupied=false]")
    d.set((CX - 1, S, stair.z0 - 2), "minecraft:red_bed[facing=south,part=foot,occupied=false]")
    d.set((CX + 1, S, stair.z0 - 3), "minecraft:lantern[hanging=false,waterlogged=false]")
    d.secret("cubby", (CX - 1, S, stair.z0 - 4), (CX + 1, S + 1, stair.z0 - 1),
             message="The night warden's cubby: so that's where he slept on watch.")
    d.open_area((stair.x0 + 3, S, stair.z0 + 1), (stair.x1 - 3, S, stair.z1 - 1), "the hall under the landing")

    # ================================================================== Star Archive (upper west, climb)
    ax0, az0, ax1, az1 = arch.inside()
    # The star-lamps: twenty copper bulbs in the west wall, five across and four high. Strike one to light or
    # snuff it. The constellation to light hangs framed in gold in the ceiling overhead.
    PATTERN = [".X.X.", "X.X.X", "X.X.X", ".X.X."]      # top row first; the same read any way round
    lamps_ok = []
    for r_i, row in enumerate(PATTERN):
        for c_i, ch in enumerate(row):
            pos = (arch.x0, US + 3 - r_i, arch.cz - 2 + c_i)
            d.set(pos, "minecraft:waxed_copper_bulb[lit=false,powered=false]")
            on, off = "minecraft:waxed_copper_bulb[lit=true,powered=false]", "minecraft:waxed_copper_bulb[lit=false,powered=false]"
            d.trigger(f"star_{r_i}{c_i}", d.when(touched=[(pos, 4)]), [d.act_cycle({pos: [off, on]}),
                                                                         d.act_sound("minecraft:block.copper_bulb.turn_on", pos, 0.8, 1.2)])
            lamps_ok.append((pos, "minecraft:waxed_copper_bulb", {"lit": "true" if ch == "X" else "false"}))
    for z in range(arch.cz - 3, arch.cz + 4):
        for y in (US - 1 + 0, US + 4):
            if d.get((arch.x0, y, z)) != "minecraft:air":
                d.set((arch.x0, y, z), "minecraft:gold_block" if y == US + 4 else "minecraft:polished_blackstone_bricks")
    for y in range(US, US + 4):
        d.set((arch.x0, y, arch.cz - 3), "minecraft:gold_block")
        d.set((arch.x0, y, arch.cz + 3), "minecraft:gold_block")
    # The constellation in the ceiling, framed in gold.
    for r_i in range(-1, 5):
        for c_i in range(-1, 6):
            pos = (arch.cx - 2 + r_i, arch.top, arch.cz - 2 + c_i)
            if r_i in (-1, 4) or c_i in (-1, 5):
                d.set(pos, "minecraft:gold_block")
            else:
                d.set(pos, "minecraft:sea_lantern" if PATTERN[r_i][c_i] == "X" else "minecraft:black_concrete")
    box3, wall3 = lootkit.side_room(d, st, "s", arch, 3, 5)
    for c in wall3:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "x"))
    d.gate("constellation", [(c, "minecraft:air") for c in wall3], d.when(blocks=lamps_ok), hold_ticks=10,
           message="The Lantern-Bearer shines in the wall as it does overhead. The cage in the south wall opens.")
    d.chest((arch.cx, US, box3[3] - 2), "north", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.hanging_lantern(arch.cx, UP + 5, box3[3] - 2, chain=1)
    d.chest((ax0 + 1, US, az0 + 1), "south", loot_table="incursions:chests/loot/shattered_observatory")
    d.lectern((ax0 + 3, US, arch.cz + 4), "east", "Archivist's Complaint", [
        "Four hundred years of copying the same sky off the ceiling. The Lantern-Bearer, the one in the gold frame. "
        "My favourite. Its lamps in the wall are the only ones that still work.\n\nNobody visits.",
    ], author="The Archivist")
    for sx in (-1, 1):
        for dz in (-1, 0, 1):
            d.set((arch.cx + 3, US, arch.cz + sx * 5 + dz), bs("minecraft:dark_oak_slab", type="top"))
        d.set((arch.cx + 3, US + 1, arch.cz + sx * 5), "minecraft:candle[candles=2,lit=true]")
        for k in range(3):
            for y in range(US, US + 3):
                d.set((arch.cx + 6, y, arch.cz + sx * (2 + k)), "minecraft:bookshelf")
    d.open_area((ax0, US, arch.cz - 3), (ax0 + 3, US, arch.cz + 3), "the floor before the star-lamps")
    d.open_area((arch.cx - 2, US, az0), (ax1, US, arch.cz + 1), "the walk in from the landing")
    for r_ in (arch,):
        for y in range(US, r_.top - 1):
            for x in range(r_.x0 + 1, r_.x1):
                for z in (r_.z0, r_.z1):
                    if d.get((x, y, z)) in ("minecraft:quartz_bricks", "minecraft:smooth_quartz", "minecraft:calcite") and y < US + 4:
                        d.set((x, y, z), "minecraft:bookshelf")
    d.hanging_lantern(arch.cx + 4, arch.top, arch.cz, chain=3)
    d.hanging_lantern(arch.cx - 4, arch.top, arch.cz + 4, chain=2)

    # ================================================================== Armillary Room (upper east, fight)
    mx0, mz0, mx1, mz1 = armil.inside()
    # The armillary sphere: copper rings round a gold core, on a plinth.
    mcx, mcz = armil.cx + 1, armil.cz
    d.set((mcx, US, mcz), "minecraft:polished_blackstone_bricks")
    d.set((mcx, US + 1, mcz), "minecraft:waxed_copper_grate")
    core = US + 4
    d.set((mcx, core, mcz), "minecraft:gold_block")
    for dx in range(-2, 3):
        for dy in range(-2, 3):
            if dx * dx + dy * dy in (4, 5):
                d.set((mcx + dx, core + dy, mcz), "minecraft:waxed_cut_copper")
    for dz in range(-2, 3):
        for dy in range(-2, 3):
            if dz * dz + dy * dy in (4, 5):
                d.set((mcx, core + dy, mcz + dz), "minecraft:waxed_cut_copper")
    d.chest((armil.x1 - 1, US, armil.cz - 3), "west", loot_table="incursions:chests/loot/shattered_observatory")
    d.chest((armil.x1 - 1, US, armil.cz + 3), "west", loot_table="incursions:chests/loot/shattered_observatory")
    for sz in (-1, 1):                                   # star globes and chart tables, mirrored
        for x in (armil.x0 + 3, armil.x0 + 8):
            d.set((x, US, armil.cz + sz * 4), "minecraft:polished_blackstone_bricks")
            d.set((x, US + 1, armil.cz + sz * 4), "minecraft:lodestone")
        for dx in (0, 1, 2):
            d.set((armil.x1 - 6 + dx, US, armil.cz + sz * 4), bs("minecraft:dark_oak_slab", type="top"))
        d.set((armil.x1 - 5, US + 1, armil.cz + sz * 4), "minecraft:candle[candles=3,lit=true]")
    d.open_area((armil.x0 + 1, US, armil.cz - 2), (mcx - 3, US, armil.cz + 2), "the walk in from the landing")
    d.open_area((mcx + 3, US, armil.cz - 2), (armil.x1 - 1, US, armil.cz + 2), "the keepers' floor round the sphere")
    d.hanging_lantern(armil.cx - 5, armil.top, armil.cz, chain=2)
    d.hanging_lantern(armil.cx + 6, armil.top, armil.cz, chain=2)
    d.encounter("armillary", (mx0 + 2, US, mz0), (mx1, armil.top - 1, mz1), [
        [((armil.x1 - 2, US, mz0 + 1), {"entity": "minecraft:skeleton", "count": 1}),
         ((armil.x1 - 2, US, mz1 - 1), {"entity": "minecraft:skeleton", "count": 1, "per_extra_player": 1}),
         ((armil.cx, US, mz1 - 1), {"entity": "minecraft:witch", "count": 1})],
    ], title="The keepers of the sphere")

    # ================================================================== Vestibule (locks II and III)
    p.lock(d_l2, "minecraft:chiseled_quartz_block", "minecraft:waxed_copper_block")
    p.lock(d_l3, "minecraft:chiseled_quartz_block", "minecraft:waxed_copper_block")
    d.hanging_lantern(CX, vest.top, vest.cz, chain=1)
    d.open_area((vest.x0 + 1, US, vest.z0 + 1), (vest.x1 - 1, US, vest.z1 - 1), "the vestibule between the locks")
    d.open_area((stair.x0 + 1, US, stair.z0 + 1), (stair.x1 - 1, US, stair.z0 + 7), "the landing")

    # ================================================================== Telescope Dome (boss)
    ox0, oz0, ox1, oz1 = dome.inside()
    # The great telescope: a copper tube leaning up from its mount against the north wall.
    mount_z = dome.z0 + 2
    for x in range(CX - 2, CX + 3):
        for z in range(dome.z0 + 1, mount_z + 3):
            for y in range(US, US + 2):
                d.set((x, y, z), "minecraft:polished_blackstone_bricks")
    for i in range(10):
        y = US + 2 + i
        z = mount_z + 2 - i // 2
        if z <= dome.z0:
            break
        for dx in (-1, 0, 1):
            d.set((CX + dx, y, z), "minecraft:waxed_copper_block" if dx == 0 else "minecraft:waxed_cut_copper")
    d.set_heart((CX, US + 2, mount_z + 3))
    for x in (CX - 1, CX + 1):
        d.set((x, US + 1, mount_z + 3), "minecraft:polished_blackstone_bricks")
    d.set((CX, US + 1, mount_z + 3), "minecraft:polished_blackstone_bricks")
    for x in range(CX - 1, CX + 2):
        d.set((x, US, mount_z + 4), bs("minecraft:polished_blackstone_brick_stairs", facing="north"))
    d.reserve((CX, US + 3, mount_z + 3), (CX, US + 3, mount_z + 3), "the heart stays reachable")
    d.chest((CX - 6, US, dome.z0 + 2), "south", loot_table="incursions:chests/loot/shattered_observatory_reliquary")
    d.chest((CX + 6, US, dome.z0 + 2), "south", loot_table="incursions:chests/loot/shattered_observatory_reliquary")
    for sx in (-1, 1):
        for z in (dome.cz - 4, dome.cz + 6):
            x = CX + sx * 8
            d.set((x, US, z), "minecraft:polished_blackstone_bricks")
            d.set((x, US + 1, z), "minecraft:lodestone")
    for dx in range(-7, 8):                          # a star chart inlaid in the floor
        for dz in range(-7, 8):
            r2 = dx * dx + dz * dz
            if 42 <= r2 <= 49 and d.is_air((CX + dx, US, dome.cz + 2 + dz)):
                d.set((CX + dx, UP, dome.cz + 2 + dz), "minecraft:waxed_cut_copper")
    star_floor(dome, 0.03)
    for sx in (-1, 1):
        for sz in (-1, 1):
            d.hanging_lantern(CX + sx * 9, dome.top, dome.cz + sz * 8, chain=6)
    lootkit.mirror_pots(d, dome, "s")
    # The dome shutters: a slit along the roof in three leaves, each worked by its own wheel. All three open lets
    # the starlight in on the Stargazer.
    SHUT = "minecraft:waxed_copper_block"
    OPEN = "minecraft:glass"
    leaves = {"west": range(dome.cz - 9, dome.cz - 3), "north": range(dome.cz - 3, dome.cz + 3), "east": range(dome.cz + 3, dome.cz + 9)}
    wheels = {"west": (ox0, US + 1, dome.cz + 2), "east": (ox1, US + 1, dome.cz + 2), "north": (CX + 7, US + 1, dome.z0 + 1)}
    faces = {"west": "east", "east": "west", "north": "south"}
    closing, flags = [], []
    for name, zs in leaves.items():
        cells = [(x, dome.top, z) for x in range(CX - 1, CX + 2) for z in zs]
        for c in cells:
            d.set(c, SHUT)
            d.set((c[0], dome.top + 1, c[2]), "minecraft:sea_lantern")
        closing += [(c, SHUT) for c in cells]
        w = wheels[name]
        d.set(w, f"minecraft:grindstone[face=wall,facing={faces[name]}]")
        flag = f"shutter_{name}"
        flags.append(flag)
        d.trigger(f"crank_{name}", d.when(touched=[(w, 4)], not_=d.when(flags=[flag])),
                  [d.act_flag(flag), d.act_place([(c, OPEN) for c in cells]),
                   d.act_sound("minecraft:block.piston.extend", (CX, dome.top - 1, zs[2]), 1.5, 0.6)],
                  message=f"A shutter grinds open overhead.")
    d.open_area((ox0, US, oz0 + 6), (ox1, US, oz1), "the dome floor: room to fight in")
    boss = {"entity": "minecraft:evoker", "count": 1, "name": "The Stargazer", "boss": True, "health_multiplier": 3.0}
    d.encounter("dome", (ox0, US, oz0), (ox1, dome.top - 1, oz1), [
        [((CX, US, dome.cz), boss), ((CX - 5, US, dome.cz + 8), {"entity": "minecraft:skeleton", "count": 1}),
         ((CX + 5, US, dome.cz + 8), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
    ], seal=p.cells(d_l3), required=True, boss=True, boss_bar="The Stargazer",
        title="The Stargazer", cleared_message="The Stargazer looks away from the lens at last. The heart lies open.",
        boss_script=d.boss_script(
            shield=d.when(flags=flags), vulnerable_ticks=240,
            shield_reset=[*(d.act_clear_flag(f) for f in flags), d.act_place(closing),
                          d.act_sound("minecraft:block.iron_door.close", (CX, dome.top - 1, dome.cz), 2.0, 0.5),
                          d.act_message("The Stargazer flings out a hand. The shutters slam shut.")],
            exposed_message="Starlight floods the dome. The Stargazer flickers, exposed!",
            phases=[(0.5, [d.act_spawn([((CX - 9, US, oz1 - 2), {"entity": "minecraft:pillager", "count": 1}),
                                        ((CX + 9, US, oz1 - 2), {"entity": "minecraft:skeleton", "count": 1})])],
                     "The Stargazer calls the night watch to his side.")],
            abilities=[d.ability("aggro", every=20),
                       d.ability("blink", every=200, when="shielded",
                                 points=[(CX - 8, US, dome.cz - 4), (CX + 8, US, dome.cz - 4), (CX, US, dome.cz + 6)])]))

    lootkit.clear_scatter(d)
    d.skin("minecraft:quartz_bricks")

    d.view("overview", (125, 115, 140), (CX, 8, 64), ortho=40, clip_y=F + 7, caption="The ground floor from above, roofs cut away")
    d.view("upper", (120, 130, 130), (CX, UP + 4, 46), ortho=40, clip_y=UP + 7, caption="The upper floor from above")
    d.view("arrival", (CX, S + 1.6, 107), (CX, S + 2, 90), fov=75, caption="Arrival at the Gatehouse")
    d.view("rotunda", (CX, S + 3, rot.z1 - 1.5), (CX, S + 5, rot.z0), fov=85, caption="The Great Rotunda and its orrery")
    d.view("orrery", (CX, 30, RZ + 0.01), (CX, F, RZ), ortho=14, clip_y=S + 3, caption="The orrery from above: three planets, four sockets a ring")
    d.view("lens", (lens.x1 - 1, S + 1.6, lens.cz + 0.5), (lens.x0, S + 1.5, lens.cz + 0.5), fov=80, caption="The Lens Workshop: two grinding wheels, a basin and the brass mount")
    d.view("gallery", (gall.x0 + 1, S + 1.6, gall.cz + 0.5), (gall.x1, S + 2.5, gall.cz + 0.5), fov=80, caption="The Clockwork Gallery: the great clock and its weathered pendulum case")
    d.view("stair", (CX, S + 2, stair.z1 - 1.5), (CX, UP, stair.z0), fov=85, caption="The Stair Hall: the double stair up to the landing")
    d.view("archive", (arch.x1 - 2, US + 2, arch.cz + 0.5), (arch.x0, US + 2, arch.cz + 0.5), fov=80, caption="The Star Archive: the star-lamps in the west wall")
    d.view("archive_sky", (arch.cx + 4, US + 1.6, arch.cz), (arch.cx - 2, arch.top, arch.cz), fov=80, caption="The Lantern-Bearer, framed in gold on the Archive ceiling")
    d.view("armillary", (armil.x0 + 1, US + 1.6, armil.cz + 0.5), (armil.x1, US + 3, armil.cz + 0.5), fov=80, caption="The Armillary Room")
    d.view("dome", (CX, US + 3, dome.z1 - 1.5), (CX, US + 4, dome.z0), fov=85, caption="The Telescope Dome and the heart under the great lens")
    return d
