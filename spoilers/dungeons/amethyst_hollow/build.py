"""The Amethyst Hollow: a loot dungeon (no story), from difficulty tier 1. Won random rifts sometimes
hold open into it.

The inside of a geode the size of a cathedral. Something sings in it.

Size S. Route: Crystal Mouth (arrival) -> the Geode Hall (fight, seals) with
  east  the Echo Range: four singing crystals on the near ledge, each its own size (smaller sings higher), and a
        chasm. Strike the tuning stone and the hollow sings a five-note hymn on the crystals, lighting each lamp
        as it sounds. Strike them back in the same order -> a crystal bridge grows -> Rift Key + chest (ambush).
  west  the Crystal Garden: spiders in the crystals (fight) -> the cluster cage opens -> chest
  north Rift Lock -> the Choir: the Hollow Chorister (Cataclysm's Amethyst Crab). Its shell shrugs off weapons
        unless the three resonators are in tune: each grows a size when struck, and the one, two and three
        candles mark the first three notes of the hollow's hymn. It shrieks them out of tune every 15 seconds
        in tune, and at 2/3 and 1/3 health.
Secrets: the glowing pocket seen through the stained-glass window in the Geode Hall's west wall (its way in hides
  behind the tall spire in the Crystal Garden's north-east corner); the organ loft over the Choir's door (a
  ladder behind the east stalls).
"""
import lootkit

F = 8
S = F + 1
CX = 40


def build(kit):
    Mix, bs = kit.Mix, kit.block_str
    d = kit.Dungeon("The Amethyst Hollow", seed=1303)
    d.spec.update({
        "id": "loot/amethyst_hollow",
        "intro_title": "The Amethyst Hollow",
        "intro_subtitle": "It hums.",
        "completion_title": "The singing stops",
        "rewards": ["incursions:dungeon/loot"],
        "random_weight": 2,
        "min_tier": 1,
        "size": "S",
    })
    st = lootkit.Style(kit,
                       wall=Mix(("minecraft:calcite", 12), ("minecraft:tuff", 1)),
                       floor=Mix(("minecraft:smooth_basalt", 4), ("minecraft:tuff", 3)),
                       ceil=Mix(("minecraft:calcite", 5), ("minecraft:amethyst_block", 2), ("minecraft:budding_amethyst", 1)),
                       base="minecraft:smooth_basalt", trim="minecraft:chiseled_tuff",
                       border="minecraft:polished_tuff", stair="minecraft:tuff_brick_stairs",
                       pillar="minecraft:amethyst_block", pillar_foot="minecraft:smooth_basalt",
                       pillar_cap="minecraft:chiseled_tuff_bricks", pillar_band="minecraft:polished_tuff")
    p = lootkit.Plan(d, st, F)
    mouth = p.room("mouth", CX - 6, 72, CX + 6, 82, 7, step=4)
    hall = p.room("hall", CX - 12, 46, CX + 12, 72, 12, step=6)
    rng = p.room("range", CX + 12, 48, CX + 36, 70, 12, step=6, columns="nsw")
    gard = p.room("garden", CX - 30, 50, CX - 12, 68, 10, step=5, columns="ns")
    choir = p.room("choir", CX - 10, 22, CX + 10, 46, 14, step=5)
    d_mouth = p.door(mouth, "n")
    d_rng = p.door(hall, "e")
    d_gard = p.door(hall, "w")
    d_choir = p.door(hall, "n", width=3, height=4, kind="plain")
    p.niche(mouth, "s", why="crystal shrine")
    p.niche(gard, "w", width=5, height=4, why="cluster cage", reserve=True)
    p.niche(choir, "n", width=5, height=6, why="heart altar")
    p.build()

    def clusters(x0, z0, x1, z1, chance=0.05):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if d.rng.random() < chance and d.is_air((x, S, z)) and not d.is_air((x, F, z)):
                    kind = d.rng.choice(["amethyst_cluster", "large_amethyst_bud", "medium_amethyst_bud"])
                    d.set((x, S, z), f"minecraft:{kind}[facing=up,waterlogged=false]")

    def crystal_spire(x, z, h):
        """A spire of amethyst with a cluster on top."""
        d.set((x, S, z), "minecraft:smooth_basalt")
        for y in range(S + 1, S + h):
            d.set((x, y, z), "minecraft:amethyst_block")
        d.set((x, S + h, z), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")

    # ================================================================== Crystal Mouth (arrival)
    d.set_entry((CX, S, 78))
    for x in range(CX - 1, CX + 2):
        d.set((x, S, mouth.z1 - 1), "minecraft:calcite")
    d.set((CX, S + 1, mouth.z1 - 1), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")
    d.lectern((CX - 3, S, 77), "east", "Miner's Notes", [
        "Broke into a geode and kept going. It goes on forever.\n\nIt hums. Not all over: it hums in the "
        "east room, where the crystals stand in a row like they're waiting for someone.",
        "The singing comes from behind the lock to the north.\n\nI tried humming along. The crystals did not "
        "care for my humming.",
    ], author="A lost miner")
    lootkit.lanterns(d, mouth, chain=2, step=6, pad=4)
    lootkit.mirror_pots(d, mouth, "s")
    d.open_area((CX - 2, S, mouth.z0 + 1), (CX + 2, S, mouth.z1 - 2), "the arrival walk")

    # ================================================================== Geode Hall (fight)
    x0, z0, x1, z1 = hall.inside()
    for sx in (-1, 1):
        for z, h in ((hall.cz - 8, 4), (hall.cz, 6), (hall.cz + 8, 4)):
            crystal_spire(CX + sx * 6, z, h)
    for z in range(z0 + 1, z1):
        d.set((CX, F, z), "minecraft:polished_tuff")
    lootkit.lanterns(d, hall, chain=3, step=8, pad=4)
    lootkit.mirror_pots(d, hall, "n")
    # Crystal beds in the four quarters: a calcite mound with amethyst breaking through, mirrored.
    def bed(x, z):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                d.set((x + dx, S, z + dz), "minecraft:calcite" if (dx or dz) else "minecraft:amethyst_block")
        d.set((x, S + 1, z), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")
        for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            d.set((x + dx, S + 1, z + dz), "minecraft:medium_amethyst_bud[facing=up,waterlogged=false]" if (dx + dz) % 2
                  else "minecraft:small_amethyst_bud[facing=up,waterlogged=false]")
    for sx in (-1, 1):
        for z in (hall.cz - 5, hall.cz + 5):
            bed(CX + sx * 9, z)
        for z in (hall.cz - 11, hall.cz + 9):
            crystal_spire(CX + sx * 3, z, 3)
        d.set((CX + sx * 4, S, hall.cz - 4), "minecraft:amethyst_block")
        d.set((CX + sx * 4, S, hall.cz + 4), "minecraft:amethyst_block")
        d.set((CX + sx * 4, S + 1, hall.cz - 4), "minecraft:large_amethyst_bud[facing=up,waterlogged=false]")
        d.set((CX + sx * 4, S + 1, hall.cz + 4), "minecraft:large_amethyst_bud[facing=up,waterlogged=false]")
    d.open_area((CX - 2, S, z0), (CX + 2, S, z1), "the aisle from the Mouth to the lock")
    d.open_area((x0, S, hall.cz - 2), (x1, S, hall.cz + 2), "the cross aisle to the wings")
    clusters(x0 + 1, z0 + 1, x1 - 1, z1 - 1, 0.03)
    # The glowing pocket (a secret), seen through a tinted window in the west wall north of the garden.
    WALL = st.wall
    d.room((hall.x0 - 6, F, hall.z0 - 1), (hall.x0, F + 5, gard.z0), WALL, floor="minecraft:amethyst_block",
           ceiling="minecraft:calcite")
    for z in (hall.z0 + 1, hall.z0 + 2):
        for y in (S + 1, S + 2):
            d.set((hall.x0, y, z), "minecraft:purple_stained_glass")
    for c in ((hall.x0 - 2, S, hall.z0 + 1), (hall.x0 - 4, S, hall.z0)):
        d.set(c, "minecraft:amethyst_cluster[facing=up,waterlogged=false]")
    d.set((hall.x0 - 3, S, hall.z0 + 2), "minecraft:pearlescent_froglight")
    d.chest((hall.x0 - 5, S, hall.z0 + 1), "east", loot_table="incursions:chests/loot/amethyst_hollow")
    gap_x = gard.x1 - 2
    for y in (S, S + 1):
        d.set((gap_x, y, gard.z0), "minecraft:air")
    d.reserve((gap_x, S, gard.z0), (gap_x, S + 1, gard.z0), "the way into the glowing pocket")
    d.secret("glowing_pocket", (hall.x0 - 5, S, hall.z0), (hall.x0 - 1, S + 1, hall.z0 + 2),
             message="The glowing pocket: the hollow's own little treasury.")
    seal = p.open_cells(d_mouth) + p.open_cells(d_rng) + p.open_cells(d_gard)
    d.encounter("hall", (x0, S, z0), (x1, hall.top - 1, z1 - 4), [
        [((CX - 3, S, hall.cz - 4), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 3, S, hall.cz - 4), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1}),
         ((CX, S, z0 + 2), {"entity": "minecraft:skeleton", "count": 1})],
        [((CX - 9, S, z0 + 2), {"entity": "minecraft:spider", "count": 1, "per_extra_player": 1}),
         ((CX + 9, S, z0 + 2), {"entity": "minecraft:zombie", "count": 1})],
    ], seal=seal, title="The crystals shriek", cleared_message="The hall hums quietly again.")

    # ================================================================== Echo Range (east)
    rx0, rz0, rx1, rz1 = rng.inside()
    RZ = rng.cz
    ch0, ch1 = rng.x0 + 6, rng.x1 - 5          # the chasm
    for x in range(ch0, ch1 + 1):
        for z in range(rz0, rz1 + 1):
            for y in range(F - 5, F + 1):
                d.set((x, y, z), "minecraft:air")
            d.set((x, F - 6, z), "minecraft:smooth_basalt")
            d.set((x, F - 5, z), "minecraft:water")
            d.set((x, F - 4, z), "minecraft:water")
    for x in range(ch0 - 1, ch1 + 2):
        for z in (rng.z0, rng.z1):
            for y in range(F - 6, F + 1):
                d.set((x, y, z), "minecraft:calcite")
    for z in range(rng.z0, rng.z1 + 1):
        for y in range(F - 6, F + 1):
            d.set((ch0 - 1, y, z), "minecraft:smooth_basalt" if y < F else "minecraft:polished_tuff")
            d.set((ch1 + 1, y, z), "minecraft:smooth_basalt" if y < F else "minecraft:polished_tuff")
    for z in (rz0 + 1, rz1 - 1):                 # ladders back up, mirrored
        for y in range(F - 3, F + 1):
            d.set((ch0, y, z), "minecraft:ladder[facing=east,waterlogged=false]")
    # Low tuff wall along the near edge, a gap for the bridge and one at each ladder.
    for z in range(rz0, rz1 + 1):
        if RZ - 1 <= z <= RZ + 1 or z in (rz0 + 1, rz1 - 1):
            continue
        d.set((ch0 - 1, S, z), lootkit.wall_block(kit, "minecraft:tuff_brick_wall", north=z > rz0, south=z < rz1))
    # The singing crystals on the near ledge: four pillars, each with a copper lamp and a crystal of its own
    # size on top (the smaller the crystal, the higher it sings). Strike the tuning stone and the hollow sings
    # its hymn on them, lighting each as it sounds; then it listens. Strike them back in the same order and
    # the bridge grows across the chasm.
    SIZES = ["small_amethyst_bud", "medium_amethyst_bud", "large_amethyst_bud", "amethyst_cluster"]
    PITCH = [1.6, 1.25, 0.95, 0.7]
    SONG = [2, 0, 3, 1, 2]
    TONE = "minecraft:block.note_block.chime"
    cxr = ch0 - 3
    crystal_z = [RZ - 7, RZ - 4, RZ + 4, RZ + 7]
    crystals, lamps = [], []
    for k, z in enumerate(crystal_z):
        d.set((cxr, S, z), "minecraft:smooth_basalt")
        d.set((cxr, S + 1, z), "minecraft:waxed_copper_bulb[lit=false,powered=false]")
        d.set((cxr, S + 2, z), f"minecraft:{SIZES[k]}[facing=up,waterlogged=false]")
        crystals.append((cxr, S + 2, z))
        lamps.append((cxr, S + 1, z))
        d.reserve((cxr + 1, S, z), (cxr + 1, S + 1, z), f"room to strike crystal {k}")
        d.trigger(f"crystal_tone_{k}", d.when(touched=[((cxr, S + 2, z), 4)]),
                  [d.act_sound(TONE, (cxr, S + 2, z), 1.0, PITCH[k])])
    lit = lambda k, on: (lamps[k], f"minecraft:waxed_copper_bulb[lit={'true' if on else 'false'},powered=false]")
    fork = (rng.x0 + 2, S + 1, rz0 + 1)
    d.set((fork[0], S, fork[2]), "minecraft:smooth_basalt")
    d.set(fork, "minecraft:budding_amethyst")
    d.set((fork[0], S + 2, fork[2]), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")
    song_done = d.when(flags=["echo_song"])
    d.trigger("hymn_start", d.when(touched=[(fork, 4)], not_=d.when(any=[d.when(flags=[f"hymn{i}"]) for i in range(len(SONG))] + [song_done])),
              [d.act_reset_sequence("echo_song"), d.act_flag("hymn0"),
               d.act_sound("minecraft:block.amethyst_block.resonate", fork, 1.0, 1.0)])
    for i, k in enumerate(SONG):
        acts = [d.act_clear_flag(f"hymn{i}"), d.act_sound(TONE, crystals[k], 1.2, PITCH[k]),
                d.act_place([lit(j, j == k) for j in range(4)])]
        if i + 1 < len(SONG):
            acts.append(d.act_flag(f"hymn{i + 1}"))
        else:
            acts.append(d.act_flag("hymn_end"))
        d.trigger(f"hymn_note_{i}", d.when(flags=[f"hymn{i}"]), acts, hold_ticks=18)
    d.trigger("hymn_rest", d.when(flags=["hymn_end"]), [d.act_clear_flag("hymn_end"), d.act_place([lit(j, False) for j in range(4)])],
              hold_ticks=18)
    d.sequence("echo_song", [d.when(touched=[(crystals[k], 4)]) for k in SONG],
               fail=[d.act_message("The hollow falls silent. It will sing again for the tuning stone.")])
    d.lectern((rng.x0 + 2, S, rz1 - 1), "north", "Echoes", [
        "The hollow sings first, and then it listens.\n\nIt has sung the same hymn for longer than there "
        "have been miners to hear it. It is very patient with a wrong note. Mostly.",
    ], author="A lost miner")
    for z in (rz0 + 3, rz1 - 3):
        d.set((rng.x0 + 1, S, z), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")
    d.set((rng.x0 + 2, S, rz0 + 3), "minecraft:smooth_basalt")
    d.set((rng.x0 + 2, S, rz1 - 3), "minecraft:smooth_basalt")
    d.open_area((rng.x0 + 1, S, RZ - 2), (ch0 - 1, S, RZ + 2), "the walk from the door to the bridge")
    d.open_area((ch0, S, rz0), (ch1, S, rz1), "the chasm")
    bridge = []
    for x in range(ch0, ch1 + 1):
        bridge.append(((x, F, RZ - 1), "minecraft:polished_tuff"))
        bridge.append(((x, F, RZ), "minecraft:amethyst_block"))
        bridge.append(((x, F, RZ + 1), "minecraft:polished_tuff"))
    d.gate("range_bridge", bridge, song_done, message="The hollow sings the hymn back to you, and a crystal bridge grows across the chasm.")
    d.chest((rng.x1 - 2, S, RZ - 2), "west", items=[{"slot": 13, "id": "incursions:rift_key"}])
    d.chest((rng.x1 - 2, S, RZ + 2), "west", loot_table="incursions:chests/loot/amethyst_hollow")
    d.encounter("range_ambush", (ch1 + 2, S, rz0), (rx1, rng.top - 1, rz1), [
        [((rng.x1 - 2, S, rz0 + 1), {"entity": "minecraft:skeleton", "count": 1}),
         ((rng.x1 - 2, S, rz1 - 1), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
    ], title="Ambush!")
    for x in (ch0 + 3, ch1 - 3):
        for z in (rz0 + 3, rz1 - 3):
            d.hanging_lantern(x, rng.top, z, chain=4)

    # ================================================================== Crystal Garden (west)
    gx0, gz0, gx1, gz1 = gard.inside()
    for sx in (-1, 1):
        for sz in (-1, 1):
            crystal_spire(gard.cx + sx * 4, gard.cz + sz * 4, 3)
            crystal_spire(gard.cx + sx * 5, gard.cz + sz * 5, 2)
    crystal_spire(gard.cx, gard.cz, 5)
    clusters(gx0 + 1, gz0 + 1, gx1 - 1, gz1 - 1, 0.06)
    cage_cells = []
    box, wall_cells = lootkit.side_room(d, st, "w", gard, 5, 5, height=5)
    for c in wall_cells:
        d.set(c, lootkit.pane(kit, "minecraft:iron_bars", "z"))
        cage_cells.append(c)
    d.gate("cage", [(c, "minecraft:air") for c in cage_cells], {"encounter": "garden"},
           message="The spiders are gone. The cluster cage opens in the west wall.")
    d.chest((box[0] + 2, S, gard.cz), "east", loot_table="incursions:chests/loot/amethyst_hollow")
    d.set((box[0] + 2, S, gard.cz - 1), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")
    d.set((box[0] + 2, S, gard.cz + 1), "minecraft:amethyst_cluster[facing=up,waterlogged=false]")
    d.hanging_lantern(box[0] + 2, F + 5, gard.cz, chain=1)
    d.encounter("garden", (gx0 + 1, S, gz0), (gx1, gard.top - 1, gz1), [
        [((gard.cx - 2, S, gz0 + 1), {"entity": "minecraft:spider", "count": 1}),
         ((gard.cx + 2, S, gz1 - 1), {"entity": "minecraft:spider", "count": 1, "per_extra_player": 1})],
        [((gard.cx, S, gz0 + 1), {"entity": "minecraft:cave_spider", "count": 1}),
         ((gard.cx, S, gz1 - 1), {"entity": "minecraft:spider", "count": 1})],
    ], title="Something skitters in the crystals")
    d.hanging_lantern(gard.cx, gard.top, gard.cz - 6, chain=2)
    d.hanging_lantern(gard.cx, gard.top, gard.cz + 6, chain=2)

    crystal_spire(gap_x, gard.z0 + 2, 6)
    d.open_area((gx0, S, gard.cz - 2), (gx0 + 5, S, gard.cz + 2), "the floor before the cluster cage")
    d.open_area((gard.cx - 2, S, gz0), (gard.cx + 2, S, gz1), "the garden's middle walk")
    d.open_area((gard.cx, S, gard.cz - 2), (gx1, S, gard.cz + 2), "the walk in from the hall")

    # ================================================================== the Choir (boss)
    p.lock(d_choir, "minecraft:chiseled_tuff_bricks", "minecraft:amethyst_block")
    cx0, cz0, cx1, cz1 = choir.inside()
    for step in range(3):
        for x in range(CX - 3 - step, CX + 4 + step):
            for y in range(S, S + 3 - step):
                d.set((x, y, choir.z0 + 1 + step), "minecraft:calcite" if step else "minecraft:smooth_basalt")
            d.set((x, S + 2 - step, choir.z0 + 2 + step), bs("minecraft:tuff_brick_stairs", facing="north"))
    for x in range(CX - 3, CX + 4):
        d.set((x, S + 2, choir.z0 + 1), "minecraft:smooth_basalt")
    d.set_heart((CX, S + 3, choir.z0 + 1))
    for x in (CX - 2, CX + 2):
        for y in range(S + 3, S + 6):
            d.set((x, y, choir.z0 + 1), "minecraft:amethyst_block")
    for x in range(CX - 2, CX + 3):
        d.set((x, S + 6, choir.z0 + 1), "minecraft:amethyst_block")
    # Choir stalls: rows of tuff benches facing the altar, mirrored.
    for sx in (-1, 1):
        for z in (choir.cz + 2, choir.cz + 5, choir.cz + 8):
            for k in range(3, 7):
                d.set((CX + sx * k, S, z), bs("minecraft:tuff_brick_stairs", facing="south"))
    d.chest((CX - 6, S, choir.z0 + 2), "south", loot_table="incursions:chests/loot/amethyst_hollow_reliquary")
    d.chest((CX + 6, S, choir.z0 + 2), "south", loot_table="incursions:chests/loot/amethyst_hollow")
    for x in (CX - 6, CX + 6):
        d.set((x, S + 3, choir.z0 + 1), "minecraft:purple_wall_banner[facing=south]")
    for sx in (-1, 1):
        crystal_spire(CX + sx * 8, choir.cz - 3, 6)
    lootkit.lanterns(d, choir, chain=5, step=8, pad=4)
    lootkit.mirror_pots(d, choir, "s")
    # The three resonators: a crystal on a pedestal that grows a size each time it's struck (small, medium,
    # large, cluster, then small again), singing its note. One, two and three candles mark the choir's first,
    # second and third voices. Tuned to the opening of the hollow's hymn, they still the Chorister's shell.
    # Every so often it shrieks them back out of tune.
    voices = [((CX - 7, S + 1, choir.cz + 3), 1), ((CX + 7, S + 1, choir.cz + 3), 2), ((CX, S + 1, choir.z0 + 7), 3)]
    tuned, detune = [], []
    for n, (pos, candles) in enumerate(voices):
        x, y, z = pos
        d.set((x, S, z), "minecraft:smooth_basalt")
        d.set(pos, "minecraft:small_amethyst_bud[facing=up,waterlogged=false]")
        d.set((x + (1 if x <= CX else -1), S, z), "minecraft:polished_tuff")
        d.set((x + (1 if x <= CX else -1), S + 1, z), f"minecraft:purple_candle[candles={candles},lit=true]")
        states = [f"minecraft:{sz}[facing=up,waterlogged=false]" for sz in SIZES]
        d.trigger(f"resonate_{n}", d.when(touched=[(pos, 4)]), [d.act_cycle({pos: states})])
        for k in range(4):
            d.trigger(f"resonate_{n}_tone_{k}", d.when(touched=[(pos, 4)], blocks=[(pos, f"minecraft:{SIZES[k]}", {})]),
                      [d.act_sound(TONE, pos, 1.0, PITCH[k])])
        tuned.append((pos, f"minecraft:{SIZES[SONG[n]]}", {}))
        detune.append((pos, "minecraft:small_amethyst_bud[facing=up,waterlogged=false]"))
    in_tune = d.when(blocks=tuned)
    shriek = [d.act_place(detune), d.act_sound("minecraft:block.amethyst_cluster.break", (CX, S, choir.cz), 1.5, 0.5)]
    d.trigger("chorister_shrieks", d.when(all=[in_tune], encounter=None, entities=[d.in_box((cx0, S, cz0), (cx1, choir.top - 1, cz1), boss="choir")]),
              shriek, hold_ticks=300, message="The Chorister shrieks. The resonators ring out of tune.")
    # The organ loft (a secret) over the door, reached by a ladder behind the east stalls.
    LY = S + 4
    for x in range(CX - 8, cx1):
        for z in (cz1 - 1, cz1):
            d.set((x, LY, z), "minecraft:tuff_brick_slab[type=top,waterlogged=false]")
    for y in range(S, LY + 2):
        d.set((cx1, y, cz1), "minecraft:ladder[facing=west,waterlogged=false]")
    d.chest((CX - 6, LY + 1, cz1), "north", loot_table="incursions:chests/loot/amethyst_hollow_reliquary")
    for x in (CX - 4, CX + 4):
        d.set((x, LY + 1, cz1), "minecraft:purple_candle[candles=3,lit=true]")
    d.secret("organ_loft", (CX - 8, LY + 1, cz1 - 1), (CX + 8, LY + 2, cz1), message="The organ loft: the choirmaster's best seat.")
    d.lectern((CX + 3, S, choir.z1 - 2), "north", "Order of Service", [
        "First voice, second voice, third voice: they open with the hollow's hymn, as the hollow taught it.\n\n"
        "When the choir is in tune, even the Chorister must listen.",
    ], author="The choirmaster")
    d.open_area((cx0, S, cz0 + 4), (cx1, S, cz1), "the Choir: room to fight in")
    boss = {"entity": "cataclysm:amethyst_crab", "fallback": "minecraft:zombie", "count": 1, "name": "The Hollow Chorister",
            "boss": True}
    d.encounter("choir", (cx0, S, cz0), (cx1, choir.top - 1, cz1), [
        [((CX, S, choir.cz - 3), boss), ((CX - 4, S, choir.cz + 10), {"entity": "minecraft:zombie", "count": 1}),
         ((CX + 4, S, choir.cz + 10), {"entity": "minecraft:zombie", "count": 1, "per_extra_player": 1})],
    ], seal=p.cells(d_choir), required=True, boss=True, boss_bar="The Hollow Chorister",
        title="The Hollow Chorister", cleared_message="The last note fades. The heart lies open.",
        boss_script=d.boss_script(
            shield=in_tune,
            exposed_message="The choir is in tune. The Chorister's shell rings hollow!",
            phases=[(0.66, shriek, "The Chorister shrieks the choir out of tune."),
                    (0.33, shriek + [d.act_spawn([((CX - 8, S, cz1 - 2), {"entity": "minecraft:spider", "count": 1}),
                                                  ((CX + 8, S, cz1 - 2), {"entity": "minecraft:spider", "count": 1})])],
                     "The Chorister shrieks, and something answers from the walls.")],
            abilities=[d.ability("aggro", every=20),
                       d.ability("shockwave", every=200, radius=5.0, strength=0.9, amount=3.0, when="exposed")]))

    lootkit.clear_scatter(d)
    d.skin("minecraft:calcite")

    d.view("overview", (105, 110, 112), (CX + 3, 8, 50), ortho=34, clip_y=F + 6, caption="The whole hollow from above, roofs cut away")
    d.view("arrival", (CX, S + 1.6, 79), (CX, S + 1, 64), fov=75, caption="Arrival at the Crystal Mouth")
    d.view("hall", (CX, S + 3, hall.z1 - 1.5), (CX, S, hall.z0), fov=80, caption="The Geode Hall and the Rift Lock to the north")
    d.view("range", (rng.x0 + 1.5, S + 2, RZ + 0.5), (rng.x1, S + 3, RZ + 0.5), fov=80, caption="The Echo Range: four singing crystals, the chasm and the key beyond")
    d.view("crystals", (ch0 - 0.5, S + 2.4, RZ + 0.5), (cxr - 1, S + 1, rz0 + 1), fov=75, caption="The singing crystals, smallest to largest, and the tuning stone")
    d.view("pocket", (hall.x0 + 3, S + 1.6, hall.z0 + 2), (hall.x0, S + 1.5, hall.z0 + 1.5), fov=70, caption="The stained-glass window in the Geode Hall's west wall")
    d.view("garden", (gard.x1 - 1, S + 1.6, gard.cz + 0.5), (gard.x0, S + 1.5, gard.cz + 0.5), fov=80, caption="The Crystal Garden and the cluster cage")
    d.view("choir", (CX, S + 3, hall.z0 - 1.5), (CX, S + 2, choir.z0), fov=80, caption="The Choir: the three resonators, stalls and the heart on its altar")
    d.view("loft", (CX, S + 2, choir.cz), (CX, S + 5, choir.z1), fov=80, caption="The organ loft over the Choir's door")
    return d
