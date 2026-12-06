"""Test dungeon for the GameTests: one encounter (sealed, required), a gate that opens when it's
cleared, a lever gate and a two-block Rift Lock. Layout along x at y=1 (floor at y=0):

 x: 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16
    wall E . . . S [ fight box 6..10 ] G  .  H  wall      (z=3; S seal, G gate opened by the fight)
    lever at (2,1,6); lever gate cells at (4,1..2,6); lock at (8,1..2,6)
"""


def build(kit):
    d = kit.Dungeon("Mechanics Test", seed=1)
    d.spec.update({"id": "test/mechanics", "rewards": ["incursions:test/reward"]})
    d.room((0, 0, 0), (16, 4, 8), "minecraft:stone")
    d.fill((1, 1, 4), (15, 3, 4), "minecraft:stone")        # wall between the two lanes
    d.fill((1, 1, 4), (1, 3, 4), "minecraft:air")           # gap so the lever lane is reachable
    d.set_entry((1, 1, 2))
    d.fill((5, 1, 1), (5, 3, 5), "minecraft:stone")         # wall with a doorway into the fight room
    d.fill((5, 1, 3), (5, 2, 3), "minecraft:air")
    d.fill((11, 1, 1), (11, 3, 5), "minecraft:stone")       # wall with the gate
    d.fill((11, 1, 3), (11, 2, 3), "minecraft:iron_bars")
    d.set_heart((14, 1, 3))
    d.encounter("fight", (6, 1, 1), (10, 3, 3), [[((8, 1, 2), {"entity": "minecraft:zombie", "count": 1})]],
                seal=[(5, 1, 3), (5, 2, 3)], required=True, title="Test fight", cleared_message="Fight cleared")
    d.gate("after_fight", [((11, 1, 3), "minecraft:air"), ((11, 2, 3), "minecraft:air")], {"encounter": "fight"})
    d.set((2, 1, 6), "minecraft:lever[face=floor,facing=north,powered=false]")
    d.fill((4, 1, 5), (4, 3, 7), "minecraft:stone")
    d.gate("lever_gate", [((4, 1, 6), "minecraft:air"), ((4, 2, 6), "minecraft:air")],
           {"blocks": [((2, 1, 6), "minecraft:lever", {"powered": "true"})]}, message="Lever gate open")
    d.fill((8, 1, 5), (8, 3, 7), "minecraft:stone")
    d.set((8, 1, 6), "incursions:rift_lock")
    d.set((8, 2, 6), "incursions:rift_lock")
    d.chest((14, 1, 6), "west", items=[{"slot": 0, "id": "incursions:rift_key"}])
    return d
