"""Test dungeon for the puzzle and boss GameTests (PuzzleMechanicsGameTests). One flat room, floor at y=0,
air at y=1..3. Positions (x, y, z):

  entry (1,1,1)                          heart (22,1,10)
  lever sequence: levers (3,1,3) (5,1,3) (7,1,3), order 2nd, 3rd, 1st -> flag "levers", opens (9,1..2,3)
  tithe: 3 gold ingots dropped in (2..4,1,6..8) -> glowstone at (3,3,9), and one ingot is taken
  cracked wall (12,1..2,6), 2 hits -> secret "nook" (13..14,1..2,6..7)
  spawner (10,1,10) (zombie)
  "crusher": box (15..21,1..3,1..4), boss zombie (hits 2, crush; short enough that the cobblestone at y=3 falls onto it, not into it), drop trigger: lever (16,1,4) drops it
             (18,3,2); hazard: boss in pit box (20..21,1..2,1..2)
  missed drop: lever (6,1,10) drops the mossy cobblestone at (7,3,9) onto bare floor; it must shatter, not stay
  flood: lever (19,1,5) on puts water at (21,1,5), off takes it away; the ladder at (22,1,5) follows it
  "warded": box (15..21,1..3,7..10), boss zombie shielded until the bell (17,1,10) is rung, open 40 ticks
  cycle: each time lever (1,1,10) goes on, (3,1,10) steps stone -> andesite -> diorite -> stone and (4,1,10) steps
         through the same list backwards (it starts as granite, in neither, so it takes the first: diorite)
"""


def build(kit):
    d = kit.Dungeon("Puzzle Test", seed=1)
    d.spec.update({"id": "test/puzzles", "rewards": ["incursions:test/reward"]})
    d.room((0, 0, 0), (23, 4, 11), "minecraft:stone")
    d.set_entry((1, 1, 1))
    d.set_heart((22, 1, 10))

    levers = [(3, 1, 3), (5, 1, 3), (7, 1, 3)]
    off = "minecraft:lever[face=floor,facing=north,powered=false]"
    for p in levers:
        d.set(p, off)
    d.fill((9, 1, 2), (9, 3, 4), "minecraft:stone")
    on = lambda p: d.when(blocks=[(p, "minecraft:lever", {"powered": "true"})])
    d.sequence("levers", [on(levers[1]), on(levers[2]), on(levers[0])],
               fail=[d.act_place([(p, off) for p in levers])])
    d.gate("lever_door", [((9, 1, 3), "minecraft:air"), ((9, 2, 3), "minecraft:air")], d.when(flags=["levers"]),
           message="Levers solved")

    d.gate("tithe", [((3, 3, 9), "minecraft:glowstone")],
           d.when(entities=[d.in_box((2, 1, 6), (4, 1, 8), item="minecraft:gold_ingot", count=3)]),
           actions=[d.act_take("minecraft:gold_ingot", (2, 1, 6), (4, 1, 8))])

    d.fill((12, 1, 5), (12, 3, 8), "minecraft:stone")
    d.set((12, 1, 6), "minecraft:cracked_stone_bricks")
    d.set((12, 2, 6), "minecraft:cracked_stone_bricks")
    d.breakable("crack", [(12, 1, 6), (12, 2, 6)], hits=2)
    d.secret("nook", (13, 1, 6), (14, 2, 7), message="A test nook")

    d.spawner((10, 1, 10), "minecraft:zombie", player_range=2)

    d.set((18, 3, 2), "minecraft:cobblestone")  # not gravel: unsupported gravel falls when the dungeon is placed
    d.set((16, 1, 4), off)
    d.trigger("drop", d.when(blocks=[((16, 1, 4), "minecraft:lever", {"powered": "true"})]), [d.act_drop([(18, 3, 2)])])
    crusher = d.boss_script(hits=2, crush=True, hazards=[d.when(entities=[d.in_box((20, 1, 1), (21, 2, 2), boss="crusher")])])
    d.encounter("crusher", (15, 1, 1), (21, 3, 4), [[((18, 1, 2), {"entity": "minecraft:zombie", "boss": True})]],
                boss=True, boss_script=crusher)

    d.set((7, 3, 9), "minecraft:mossy_cobblestone")
    d.set((6, 1, 10), off)
    d.trigger("miss", d.when(blocks=[((6, 1, 10), "minecraft:lever", {"powered": "true"})]), [d.act_drop([(7, 3, 9)])])

    flood_lever = (19, 1, 5)
    d.set(flood_lever, off)
    d.set((22, 1, 5), "minecraft:ladder[facing=west,waterlogged=false]")
    d.trigger("flood", d.when(blocks=[(flood_lever, "minecraft:lever", {"powered": "true"})]),
              [d.act_place([((21, 1, 5), "minecraft:water")])])
    d.trigger("unflood", d.when(blocks=[(flood_lever, "minecraft:lever", {"powered": "false"})]),
              [d.act_place([((21, 1, 5), "minecraft:air")])])

    d.set((17, 1, 10), "minecraft:bell[attachment=floor,facing=north,powered=false]")
    warded = d.boss_script(shield=d.when(touched=[(17, 1, 10)]), vulnerable_ticks=40)
    d.encounter("warded", (15, 1, 7), (21, 3, 9), [[((18, 1, 8), {"entity": "minecraft:zombie", "boss": True})]],
                boss=True, boss_script=warded)
    cycle_lever = (1, 1, 10)
    d.set(cycle_lever, off)
    d.set((3, 1, 10), "minecraft:stone")
    d.set((4, 1, 10), "minecraft:granite")
    seq = ["minecraft:stone", "minecraft:andesite", "minecraft:diorite"]
    d.trigger("cycle", d.when(blocks=[(cycle_lever, "minecraft:lever", {"powered": "true"})]),
              [d.act_cycle({(3, 1, 10): seq, (4, 1, 10): seq[::-1]})])
    return d
