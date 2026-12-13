"""Write the chest loot tables of every loot dungeon (spoilers/data/incursions/loot_table/chests/loot/).

Each dungeon gets two tables:
  <name>.json            one roll of a themed vanilla structure table, 2-4 supplies, 15% artifact
  <name>_reliquary.json  two vanilla rolls, 2-3 supplies, one treasure roll, 60% artifact (boss room)

Run: python3 tools/make_loot_tables.py   (add --check to only compare)
"""
import json
import pathlib
import sys

OUT = pathlib.Path(__file__).resolve().parent.parent / "spoilers/data/incursions/loot_table/chests/loot"

# (item, weight, (min, max) or None, or "enchant")
SUPPLIES = [
    ("iron_ingot", 5, (2, 5)), ("gold_ingot", 3, (1, 4)), ("arrow", 4, (6, 16)), ("bread", 4, (2, 5)),
    ("cooked_beef", 3, (2, 4)), ("torch", 3, (4, 10)), ("lapis_lazuli", 2, (3, 7)), ("emerald", 3, (1, 4)),
    ("experience_bottle", 2, (2, 5)), ("golden_carrot", 2, (2, 4)), ("ender_pearl", 1, (1, 2)),
    ("name_tag", 1, None), ("book", 1, "enchant"),
]

# name: (vanilla tables with weights, themed extra supplies, treasure tier)
THEMES = {
    "mossbound_shrine": ([("jungle_temple", 3), ("simple_dungeon", 3), ("abandoned_mineshaft", 2)],
                         [("moss_block", 2, (2, 6)), ("glow_berries", 3, (3, 8)), ("bamboo", 2, (4, 10)),
                          ("cocoa_beans", 2, (2, 6))], 0),
    "drowned_cistern": ([("shipwreck_treasure", 3), ("underwater_ruin_big", 3), ("buried_treasure", 1)],
                        [("prismarine_shard", 3, (3, 8)), ("prismarine_crystals", 2, (2, 6)),
                         ("nautilus_shell", 1, None), ("cooked_cod", 3, (3, 6))], 0),
    "cinder_vault": ([("ruined_portal", 3), ("nether_bridge", 3), ("bastion_other", 2)],
                     [("blaze_rod", 2, (1, 3)), ("magma_cream", 2, (1, 3)), ("gold_block", 1, None),
                      ("obsidian", 2, (2, 4))], 0),
    "frostbound_barrow": ([("igloo_chest", 2), ("simple_dungeon", 3), ("ancient_city_ice_box", 2)],
                          [("packed_ice", 2, (2, 6)), ("blue_ice", 1, (1, 3)), ("powder_snow_bucket", 1, None),
                           ("leather", 3, (2, 6)), ("baked_potato", 3, (2, 5))], 0),
    "sandswept_tomb": ([("desert_pyramid", 4), ("simple_dungeon", 2), ("buried_treasure", 1)],
                       [("gold_nugget", 3, (4, 12)), ("bone", 3, (2, 6)), ("cactus", 2, (2, 5)),
                        ("dried_kelp", 2, (3, 8))], 0),
    "amethyst_hollow": ([("abandoned_mineshaft", 3), ("simple_dungeon", 2), ("ruined_portal", 1)],
                        [("amethyst_shard", 4, (3, 9)), ("glow_ink_sac", 2, (1, 3)), ("redstone", 3, (4, 10)),
                         ("spyglass", 1, None)], 0),
    "webbed_archive": ([("stronghold_library", 3), ("stronghold_corridor", 2), ("woodland_mansion", 1)],
                       [("string", 4, (3, 9)), ("paper", 3, (3, 9)), ("ink_sac", 2, (1, 4)),
                        ("spider_eye", 2, (1, 3)), ("writable_book", 1, None)], 0),
    "fungal_deep": ([("abandoned_mineshaft", 3), ("simple_dungeon", 2), ("jungle_temple", 1)],
                    [("brown_mushroom", 3, (2, 6)), ("red_mushroom", 3, (2, 6)), ("mushroom_stew", 2, None),
                     ("bone_meal", 3, (3, 9)), ("glow_lichen", 2, (2, 6))], 0),
    "shattered_observatory": ([("stronghold_library", 2), ("end_city_treasure", 1), ("woodland_mansion", 2),
                               ("pillager_outpost", 2)],
                              [("amethyst_shard", 3, (3, 8)), ("glowstone_dust", 3, (3, 9)), ("spyglass", 1, None),
                               ("compass", 1, None), ("clock", 1, None)], 1),
    "sunken_necropolis": ([("ancient_city", 2), ("stronghold_corridor", 2), ("shipwreck_treasure", 2),
                           ("simple_dungeon", 2)],
                          [("bone", 3, (3, 8)), ("echo_shard", 1, None), ("prismarine_shard", 2, (3, 8)),
                           ("candle", 2, (2, 5))], 1),
}

TREASURE = [
    [("diamond", 3, (1, 3)), ("golden_apple", 3, (1, 2)), ("book", 3, (15, 30), "levels"),
     ("iron_sword", 1, (10, 25), "levels"), ("bow", 1, (10, 25), "levels")],
    # tier 1: the big dungeons
    [("diamond", 3, (2, 4)), ("golden_apple", 2, (1, 3)), ("book", 3, (20, 30), "levels"),
     ("diamond_sword", 1, (15, 30), "levels"), ("crossbow", 1, (15, 30), "levels"),
     ("enchanted_golden_apple", 1, None), ("totem_of_undying", 1, None)],
]


def uniform(lo, hi):
    return {"type": "minecraft:uniform", "min": lo, "max": hi}


def item(spec):
    name, weight, arg = spec[0], spec[1], spec[2]
    e = {"type": "minecraft:item", "name": "minecraft:" + name, "weight": weight}
    if len(spec) > 3 and spec[3] == "levels":
        e["functions"] = [{"function": "minecraft:enchant_with_levels", "levels": uniform(*arg)}]
    elif arg == "enchant":
        e["functions"] = [{"function": "minecraft:enchant_randomly"}]
    elif arg:
        e["functions"] = [{"function": "minecraft:set_count", "count": uniform(*arg)}]
    return e


def artifact(chance):
    return {"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": "incursions:chests/loot/artifact", "weight": 1}],
            "conditions": [{"condition": "minecraft:random_chance", "chance": chance}]}


def tables(name):
    vanilla, extra, tier = THEMES[name]
    v = {"rolls": 1, "entries": [{"type": "minecraft:loot_table", "value": "minecraft:chests/" + t, "weight": w}
                                 for t, w in vanilla]}
    supplies = [item(s) for s in SUPPLIES + extra]
    chest = {"type": "minecraft:chest", "pools": [v, {"rolls": uniform(2, 4), "entries": supplies}, artifact(0.15)]}
    rel = {"type": "minecraft:chest", "pools": [dict(v, rolls=2), {"rolls": uniform(2, 3), "entries": supplies},
                                                {"rolls": 1, "entries": [item(s) for s in TREASURE[tier]]},
                                                artifact(0.6)]}
    return {name + ".json": chest, name + "_reliquary.json": rel}


def main():
    check = "--check" in sys.argv
    bad = 0
    for name in THEMES:
        for fn, data in tables(name).items():
            text = json.dumps(data, indent=2) + "\n"
            p = OUT / fn
            if check:
                if not p.exists() or json.loads(p.read_text()) != data:
                    print("differs:", fn)
                    bad += 1
            else:
                p.write_text(text)
    if check and bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
