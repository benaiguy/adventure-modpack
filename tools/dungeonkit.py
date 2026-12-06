"""Dungeon building kit: write a dungeon as Python (rooms, decoration brushes, mechanics) instead of
text grids. A dungeon folder with a build.py is compiled by compile_content.py:

    def build(kit):
        d = kit.Dungeon("The Example", seed=1)
        d.fill((0, 0, 0), (10, 0, 10), "minecraft:stone")
        ...
        return d

Coordinates are structure-relative: x east, y up, z south. Boxes are inclusive (min and max corner).
Mechanics the mod runs (see docs/dungeon-authoring.md):
  - encounters: a box; when a player walks in, its seal closes and its waves spawn; clearing it reopens
    the seal. Required encounters must be cleared before the heart can be used.
  - gates: blocks that change once a condition holds (an encounter cleared, levers/bulbs in a state).
  - rift locks: incursions:rift_lock blocks; a Rift Key (from a chest) removes a whole connected lock.
"""
import random

STAIR_FACE = {"north", "south", "east", "west"}
OPPOSITE = {"north": "south", "south": "north", "east": "west", "west": "east"}
DIR = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


def block_str(name, **props):
    if not props:
        return name
    return name + "[" + ",".join(f"{k}={v}" for k, v in props.items()) + "]"


class Mix:
    """A weighted random block choice, e.g. Mix(("minecraft:tuff_bricks", 8), ("minecraft:polished_tuff", 2))."""

    def __init__(self, *choices):
        self.choices = [(c, 1) if isinstance(c, str) else c for c in choices]
        self.total = sum(w for _, w in self.choices)

    def pick(self, rng):
        r = rng.uniform(0, self.total)
        for c, w in self.choices:
            r -= w
            if r <= 0:
                return c
        return self.choices[-1][0]


class Dungeon:
    def __init__(self, name, seed=0):
        self.name = name
        self.rng = random.Random(seed)
        self.blocks = {}       # (x,y,z) -> block string
        self.nbt = {}          # (x,y,z) -> ("sign", lines) | ("chest", {"loot_table"|"items"})
        self.entry = None
        self.heart = None
        self.guardians = []    # (pos, mob)
        self.encounters = []
        self.gates = []
        self.spec = {}         # extra dungeon.json-like fields: titles, rewards
        self.notes = []        # walkthrough notes for the preview page: (title, text, camera)
        self.views = []

    # ---------------------------------------------------------------- basic placement
    def set(self, p, block):
        if block is None:
            return
        if isinstance(block, Mix):
            block = block.pick(self.rng)
        self.blocks[tuple(p)] = block
        self.nbt.pop(tuple(p), None)

    def get(self, p):
        return self.blocks.get(tuple(p), "minecraft:air")

    def is_air(self, p):
        return self.get(p) in ("minecraft:air", "minecraft:cave_air")

    def clear(self, a, b):
        self.fill(a, b, "minecraft:air")

    def fill(self, a, b, block, only_air=False, where=None):
        (x0, y0, z0), (x1, y1, z1) = a, b
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for y in range(min(y0, y1), max(y0, y1) + 1):
                for z in range(min(z0, z1), max(z0, z1) + 1):
                    if only_air and not self.is_air((x, y, z)):
                        continue
                    if where and not where(x, y, z):
                        continue
                    self.set((x, y, z), block)

    def replace(self, a, b, old, new):
        def match(x, y, z):
            cur = self.get((x, y, z))
            return cur.split("[")[0] == old if "[" not in old else cur == old
        self.fill(a, b, new, where=match)

    # ---------------------------------------------------------------- rooms
    def room(self, a, b, walls, floor=None, ceiling=None, base=None, trim=None, cornice=None):
        """Hollow box: walls on the sides, floor at y0, ceiling at y1, air inside.
        base: block course for the bottom wall row. trim: block course for the top wall row.
        cornice: a stairs block; upside-down stairs run round the top of the walls inside the room."""
        (x0, y0, z0), (x1, y1, z1) = a, b
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    side = x in (x0, x1) or z in (z0, z1)
                    if y == y0:
                        self.set((x, y, z), floor or walls)
                    elif y == y1:
                        self.set((x, y, z), ceiling or walls)
                    elif side:
                        if base and y == y0 + 1:
                            self.set((x, y, z), base)
                        elif trim and y == y1 - 1:
                            self.set((x, y, z), trim)
                        else:
                            self.set((x, y, z), walls)
                    else:
                        self.set((x, y, z), "minecraft:air")
        if cornice:
            y = y1 - 1
            for x in range(x0 + 1, x1):
                self.set((x, y, z0 + 1), block_str(cornice, facing="north", half="top"))
                self.set((x, y, z1 - 1), block_str(cornice, facing="south", half="top"))
            for z in range(z0 + 2, z1 - 1):
                self.set((x0 + 1, y, z), block_str(cornice, facing="west", half="top"))
                self.set((x1 - 1, y, z), block_str(cornice, facing="east", half="top"))

    def door(self, a, b):
        """Opening (air) through a wall."""
        self.clear(a, b)

    def arch(self, x, y, z, width, height, axis, stair):
        """Doorway opening with upside-down stairs in its top corners. axis: 'x' if the wall runs along x."""
        for i in range(width):
            for h in range(height):
                p = (x + i, y + h, z) if axis == "x" else (x, y + h, z + i)
                self.set(p, "minecraft:air")
        if width >= 3:
            if axis == "x":
                self.set((x, y + height - 1, z), block_str(stair, facing="east", half="top"))
                self.set((x + width - 1, y + height - 1, z), block_str(stair, facing="west", half="top"))
            else:
                self.set((x, y + height - 1, z), block_str(stair, facing="south", half="top"))
                self.set((x, y + height - 1, z + width - 1), block_str(stair, facing="north", half="top"))

    def column(self, x, z, y0, y1, block, cap=None, foot=None):
        for y in range(y0, y1 + 1):
            self.set((x, y, z), block)
        if foot:
            self.set((x, y0, z), foot)
        if cap:
            self.set((x, y1, z), cap)

    def hanging_lantern(self, x, y_ceiling, z, chain=2, soul=False):
        """Chain hanging down from the block at y_ceiling, lantern at the bottom."""
        for i in range(1, chain + 1):
            self.set((x, y_ceiling - i, z), "minecraft:chain[axis=y]")
        self.set((x, y_ceiling - chain - 1, z), block_str("minecraft:soul_lantern" if soul else "minecraft:lantern", hanging="true"))

    def scatter(self, a, b, block, chance, only_air=True, need_floor=True):
        (x0, y0, z0), (x1, y1, z1) = a, b
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                for z in range(z0, z1 + 1):
                    if self.rng.random() >= chance:
                        continue
                    if only_air and not self.is_air((x, y, z)):
                        continue
                    if need_floor and self.is_air((x, y - 1, z)):
                        continue
                    self.set((x, y, z), block)

    # ---------------------------------------------------------------- content markers
    def set_entry(self, p):
        self.entry = tuple(p)
        self.set(p, "minecraft:air")

    def set_heart(self, p):
        self.heart = tuple(p)
        self.set(p, "incursions:rift_heart")

    def sign(self, p, facing, lines, wood="dark_oak"):
        """Wall sign hanging on the block behind it; facing = the way the text faces (towards the reader)."""
        self.set(p, f"minecraft:{wood}_wall_sign[facing={facing}]")
        self.nbt[tuple(p)] = ("sign", list(lines))

    def chest(self, p, facing, loot_table=None, items=None):
        self.set(p, f"minecraft:chest[facing={facing}]")
        data = {}
        if loot_table:
            data["loot_table"] = loot_table
        if items:
            data["items"] = items
        self.nbt[tuple(p)] = ("chest", data)

    def guardian(self, p, mob):
        self.guardians.append((tuple(p), mob))

    def encounter(self, eid, a, b, waves, seal=(), seal_block="minecraft:iron_bars", required=False, boss=False, boss_bar=None,
                  title=None, cleared_message=None):
        """waves: list of lists of (pos, mob). seal: cells that close while the fight runs."""
        self.encounters.append({
            "id": eid, "min": list(a), "max": list(b),
            "waves": [[{"pos": list(p), "mob": m} for p, m in wave] for wave in waves],
            "seal": [list(c) for c in seal], "seal_block": seal_block, "required": required, "boss": boss,
            **({"boss_bar": boss_bar} if boss_bar else {}),
            **({"title": title} if title else {}),
            **({"cleared_message": cleared_message} if cleared_message else {}),
        })

    def gate(self, gid, cells, when, message=None):
        """cells: list of (pos, open_block). The structure keeps whatever is there now (the closed look).
        when: {"encounter": id} and/or {"blocks": [(pos, block, {prop: value})]}."""
        cond = {}
        if "encounter" in when:
            cond["encounter"] = when["encounter"]
        if "blocks" in when:
            cond["blocks"] = [{"pos": list(p), "block": blk, "properties": props} for p, blk, props in when["blocks"]]
        self.gates.append({"id": gid, "cells": [{"pos": list(p), "open": o} for p, o in cells], "when": cond,
                           **({"message": message} if message else {})})

    def view(self, name, eye, target, fov=70, clip_y=None, ortho=None, caption=""):
        v = {"name": name, "eye": list(eye), "target": list(target), "fov": fov, "caption": caption}
        if clip_y is not None:
            v["clip_y"] = clip_y
        if ortho:
            v["ortho"] = ortho
        self.views.append(v)
