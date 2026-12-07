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
        self.reserved = []     # (cells, why): must stay passable (walkways, lever access, head room)
        self.sightlines = []   # (eye, target_cell, why): a clear shot is needed (targets for arrows)
        self.skin_block = None # solid block the kit puts behind see-through shell blocks (see skin())
        self.finished = False
        self.off = (0, 0, 0)    # see offset()
        self.openings = []     # doors and main openings: {"axis", "plane", "lo", "hi", "y0", "y1", "why"}
        self.columns = []      # wall columns placed by wall_columns(): {"axis", "plane", "at", "room"}

    # ---------------------------------------------------------------- local coordinates
    def T(self, p):
        """Structure position of a position given in the current offset() frame."""
        return (p[0] + self.off[0], p[1] + self.off[1], p[2] + self.off[2])

    def set_offset(self, dx=0, dy=0, dz=0):
        """Like offset() without a with-block: everything placed from now on moves by (dx, dy, dz) until
        the next set_offset() (no arguments = back to structure coordinates)."""
        self.off = (dx, dy, dz)

    def offset(self, dx=0, dy=0, dz=0):
        """with d.offset(dx=1): ...  Everything placed inside is moved by (dx, dy, dz): blocks, markers,
        encounters, gates, checks, cameras. Use it to shift a whole room without rewriting its numbers."""
        d = self

        class _Ctx:
            def __enter__(self_):
                self_.prev = d.off
                d.off = (d.off[0] + dx, d.off[1] + dy, d.off[2] + dz)
                return d

            def __exit__(self_, *exc):
                d.off = self_.prev
        return _Ctx()

    # ---------------------------------------------------------------- basic placement
    def set(self, p, block):
        if block is None:
            return
        if isinstance(block, Mix):
            block = block.pick(self.rng)
        p = self.T(p)
        self.blocks[p] = block
        self.nbt.pop(p, None)

    def get(self, p):
        return self.blocks.get(self.T(p), "minecraft:air")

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

    def door(self, a, b, why="door", axis=None):
        """Opening (air) through a wall. Recorded as an opening (columns keep clear and frame it)."""
        self.clear(a, b)
        self.opening(a, b, why, axis=axis)

    def opening(self, a, b, why="opening", reserve=True, axis=None):
        """Record a door or main opening in a wall (a, b: its cells; one of x or z must be equal in both).
        Wall columns frame it symmetrically and stay out of it, and nothing solid may stand right in
        front of it. arch() and door() call this; call it yourself for barred alcoves, lock doors, etc."""
        a, b = self.T(a), self.T(b)
        if axis is None and a[0] == b[0] and a[2] == b[2]:
            raise ValueError(f"opening at {a} is one block wide: say which way its wall runs with axis='x' or 'z'")
        if axis == "x" or (axis is None and a[2] == b[2]):
            axis, plane, lo, hi = "x", a[2], min(a[0], b[0]), max(a[0], b[0])
        elif axis == "z" or a[0] == b[0]:
            axis, plane, lo, hi = "z", a[0], min(a[2], b[2]), max(a[2], b[2])
        else:
            raise ValueError(f"opening {a}..{b} is not in one wall plane")
        y0, y1 = min(a[1], b[1]), max(a[1], b[1])
        self.openings.append({"axis": axis, "plane": plane, "lo": lo, "hi": hi, "y0": y0, "y1": y1, "why": why})
        if not reserve:
            return
        # Nothing solid right in front of it, on either side.
        cells = []
        for depth in (-1, 1):
            for c in range(lo, hi + 1):
                for y in range(y0, y1 + 1):
                    cells.append((c, y, plane + depth) if axis == "x" else (plane + depth, y, c))
        self.reserved.append((cells, f"the way through the {why} at {a[0]},{a[1]},{a[2]}"))

    def wall_columns(self, a, b, y0, y1, draw, step=6, walls="nsew", min_gap=3):
        """Columns against the inside of a room's walls, laid out the way a builder would:
        every door or main opening (see opening()) gets a column either side of it, the rest of each wall
        is divided evenly, the layout is mirrored about the wall's centre when its doors are, and opposite
        walls get columns at the same spots (so beams can join them). a, b: the room box as passed to room().
        draw(x, z, y0, y1) builds one column at (x, z). Returns {"n"|"s"|"w"|"e": [positions along the wall]}."""
        import math
        A, B = self.T(a), self.T(b)
        x0, z0, x1, z1 = min(A[0], B[0]), min(A[2], B[2]), max(A[0], B[0]), max(A[2], B[2])
        wy0, wy1 = y0 + self.off[1], y1 + self.off[1]
        room_id = (x0, z0, x1, z1)
        out = {"n": [], "s": [], "w": [], "e": []}
        for names, axis, planes, c0, c1 in ((("n", "s"), "x", (z0, z1), x0, x1), (("w", "e"), "z", (x0, x1), z0, z1)):
            lo, hi = c0 + 1, c1 - 1
            spans = sorted((max(o["lo"], lo), min(o["hi"], hi)) for o in self.openings
                           if o["axis"] == axis and o["plane"] in planes and o["hi"] >= lo and o["lo"] <= hi
                           and o["y1"] >= wy0 and o["y0"] <= wy1)
            merged = []
            for sp in spans:
                if merged and sp[0] <= merged[-1][1] + 3:
                    merged[-1] = (merged[-1][0], max(merged[-1][1], sp[1]))
                else:
                    merged.append(sp)
            # Breakpoints: the corners and each opening's two flanking columns.
            points = [(lo - 1, False)]
            for s_, e_ in merged:
                points += [(s_ - 1, True), (e_ + 1, True)]
            points.append((hi + 1, False))
            pos = {p for p, is_col in points if is_col and lo <= p <= hi}
            for (pa, _), (pb, _) in zip(points, points[1:]):
                if any(s_ <= pa + 1 and pb - 1 <= e_ for s_, e_ in merged) or pb <= pa:
                    continue   # this stretch is the opening itself
                g = pb - pa
                best = None
                for n in range(1, max(2, g)):
                    if n > 1 and g / n < min_gap:
                        break
                    cost = abs(g / n - step) + (0 if g % n == 0 else 0.5) + (3 if (n % 2 == 0 and g % 2 == 1) else 0)
                    if best is None or cost < best[0]:
                        best = (cost, n)
                n = best[1] if g >= 2 * min_gap else 1
                mid = (pa + pb) / 2
                for i in range(1, n):
                    exact = pa + g * i / n
                    pos.add(math.floor(exact + 0.5) if exact < mid else math.ceil(exact - 0.5) if exact > mid else int(exact))
            for name, plane in zip(names, planes):
                if name not in walls:
                    continue
                inner = plane + 1 if plane == planes[0] else plane - 1
                for p in sorted(pos):
                    if any(o["axis"] == axis and o["plane"] == plane and o["lo"] <= p <= o["hi"] for o in self.openings):
                        continue
                    wx, wz = (p, inner) if axis == "x" else (inner, p)
                    draw(wx - self.off[0], wz - self.off[2], y0, y1)
                    self.columns.append({"axis": axis, "plane": plane, "at": p, "lo": lo, "hi": hi, "room": room_id,
                                         "y0": wy0, "y1": wy1})
                    out[name].append(p - (self.off[0] if axis == "x" else self.off[2]))
        return out

    def arch(self, x, y, z, width, height, axis, stair):
        """Doorway opening with upside-down stairs in its top corners. axis: 'x' if the wall runs along x."""
        far = (x + width - 1, y + height - 1, z) if axis == "x" else (x, y + height - 1, z + width - 1)
        if not any(o["axis"] == axis and (o["plane"], o["lo"], o["hi"]) == ((self.T((x, y, z))[2], self.T((x, y, z))[0], self.T(far)[0]) if axis == "x" else (self.T((x, y, z))[0], self.T((x, y, z))[2], self.T(far)[2])) for o in self.openings):
            self.opening((x, y, z), far, "arch", axis=axis)
        for i in range(width):
            for h in range(height):
                p = (x + i, y + h, z) if axis == "x" else (x, y + h, z + i)
                self.set(p, "minecraft:air")
        if width >= 3:
            # The tall back of each stair goes against the jamb beside it, so the corner reads as a curve.
            if axis == "x":
                self.set((x, y + height - 1, z), block_str(stair, facing="west", half="top"))
                self.set((x + width - 1, y + height - 1, z), block_str(stair, facing="east", half="top"))
            else:
                self.set((x, y + height - 1, z), block_str(stair, facing="north", half="top"))
                self.set((x, y + height - 1, z + width - 1), block_str(stair, facing="south", half="top"))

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
        self.entry = self.T(p)
        self.set(p, "minecraft:air")

    def set_heart(self, p):
        self.heart = self.T(p)
        self.set(p, "incursions:rift_heart")

    def sign(self, p, facing, lines, wood="dark_oak"):
        """Wall sign hanging on the block behind it; facing = the way the text faces (towards the reader)."""
        self.set(p, f"minecraft:{wood}_wall_sign[facing={facing}]")
        self.nbt[self.T(p)] = ("sign", list(lines))

    def hanging_sign(self, p, lines, wood="dark_oak", facing=None, rotation=None):
        """Real signage only (a name plate, a posted order), never a note: notes are books on lecterns.
        facing: a wall hanging sign on a bracket; the sign's face looks this way and the bracket fixes to
        the wall beside it (left or right). rotation: 0-15, a sign hanging under the block above
        (0 = text faces south, 4 = west, 8 = north, 12 = east)."""
        if facing:
            self.set(p, f"minecraft:{wood}_wall_hanging_sign[facing={facing}]")
        else:
            self.set(p, f"minecraft:{wood}_hanging_sign[rotation={rotation or 0},attached=false]")
        self.nbt[self.T(p)] = ("hanging_sign", list(lines))

    def lectern(self, p, facing, title, pages, author="Tobin Hale"):
        """A lectern with a written book open on it. facing = the side the reader stands on.
        pages: list of strings (about 14 lines of 19 characters fit on a page; use \\n for line breaks)."""
        self.set(p, f"minecraft:lectern[facing={facing},has_book=true,powered=false]")
        self.nbt[self.T(p)] = ("lectern", {"title": title, "author": author, "pages": list(pages)})

    def pot(self, p, facing="north"):
        """A decorated pot. In a dungeon players smash pots (swing or arrow) for a small loot roll."""
        self.set(p, f"minecraft:decorated_pot[facing={facing}]")

    def pots(self, cells, rng_facing=True):
        for c in cells:
            self.pot(c, self.rng.choice(sorted(STAIR_FACE)) if rng_facing else "north")

    def chest(self, p, facing, loot_table=None, items=None):
        self.set(p, f"minecraft:chest[facing={facing}]")
        data = {}
        if loot_table:
            data["loot_table"] = loot_table
        if items:
            data["items"] = items
        self.nbt[self.T(p)] = ("chest", data)

    def guardian(self, p, mob):
        self.guardians.append((self.T(p), mob))

    def encounter(self, eid, a, b, waves, seal=(), seal_block="minecraft:iron_bars", required=False, boss=False, boss_bar=None,
                  title=None, cleared_message=None):
        """waves: list of lists of (pos, mob). seal: cells that close while the fight runs."""
        T = self.T
        self.encounters.append({
            "id": eid, "min": list(T(a)), "max": list(T(b)),
            "waves": [[{"pos": list(T(p)), "mob": m} for p, m in wave] for wave in waves],
            "seal": [list(T(c)) for c in seal], "seal_block": seal_block, "required": required, "boss": boss,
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
            cond["blocks"] = [{"pos": list(self.T(p)), "block": blk, "properties": props} for p, blk, props in when["blocks"]]
        self.gates.append({"id": gid, "cells": [{"pos": list(self.T(p)), "open": o} for p, o in cells], "when": cond,
                           **({"message": message} if message else {})})

    def reserve(self, a, b, why):
        """Cells that must stay passable (no solid block), e.g. a walkway, the space in front of a lever,
        head room over a parkour platform. The compiler fails if anything was built into them."""
        (x0, y0, z0), (x1, y1, z1) = a, b
        cells = [(x, y, z) for x in range(min(x0, x1), max(x0, x1) + 1) for y in range(min(y0, y1), max(y0, y1) + 1)
                 for z in range(min(z0, z1), max(z0, z1) + 1)]
        self.reserved.append(([self.T(c) for c in cells], why))

    def sightline(self, eye, target, why):
        """A clear straight line from eye (a float point, e.g. a player's eye) to the block at target
        (e.g. an archery target). The compiler fails if a block other than air sits on the line."""
        self.sightlines.append((self.T(eye), self.T(target), why))

    def skin(self, block):
        """Ask the kit to close every gap to the void: wherever a non-full block (stairs, slabs, grates,
        bars, cogs...) in the shell would let a player see outside, a block of this kind goes behind it."""
        self.skin_block = block

    def view(self, name, eye, target, fov=70, clip_y=None, ortho=None, caption=""):
        v = {"name": name, "eye": list(self.T(eye)), "target": list(self.T(target)), "fov": fov, "caption": caption}
        if clip_y is not None:
            v["clip_y"] = clip_y
        if ortho:
            v["ortho"] = ortho
        self.views.append(v)

    # ---------------------------------------------------------------- finishing and checks
    def finish(self):
        """Run once after building (the compiler calls it): shapes stair corners the way the game would,
        then puts the skin behind see-through shell blocks."""
        if self.finished:
            return
        self.finished = True
        shape_stairs(self)
        if self.skin_block:
            for p in leak_cells(self):
                self.set(p, self.skin_block)

    def lint(self):
        """Problems the game would show: wrong facing, floating or clipping parts, gaps to the void,
        blocked walkways and sightlines. Returns a list of messages; the compiler fails on any."""
        return lint(self)


# =============================================================================== block knowledge
# Name-based, so it works offline and for modded blocks. When unsure a block counts as see-through:
# the skin then adds a block behind it, which is harmless.
SEE_THROUGH_PARTS = (
    "stairs", "slab", "fence", "bars", "pane", "glass", "chain", "lantern", "door", "grate", "cobweb", "sign",
    "banner", "ladder", "lever", "carpet", "candle", "pot", "skull", "head", "cogwheel", "shaft", "pipe", "rod",
    "campfire", "anvil", "grindstone", "lectern", "cauldron", "chest", "water", "lava", "air", "light", "torch",
    "button", "pressure_plate", "rail", "flower", "sapling", "leaves", "ice", "scaffolding", "bell", "hopper",
    "brewing", "enchanting", "heart", "portal", "path", "farmland", "snow", "cake", "bed", "vine", "lily", "kelp",
    "seagrass", "coral", "cluster", "bud", "dripstone", "lichen", "sculk_vein", "roots", "tripwire", "conduit",
    "beacon", "spawner", "vault", "stonecutter", "belt", "funnel", "chute", "tunnel", "depot", "valve", "handle",
    "crank", "gauge", "sail", "track", "girder", "copycat", "hay_bale_slab", "mesh", "window", "catwalk",
    "railing", "scaffold", "frame", "plate", "bracket", "lamp_post", "sconce", "trapdoor")
OPAQUE_CREATE = ("_casing", "_block", "brass_tunnel_base")


def short_name(block):
    return block.split("[")[0]


def props_of(block):
    if "[" not in block:
        return {}
    return dict(kv.split("=", 1) for kv in block.split("[", 1)[1].rstrip("]").split(",") if kv)


def is_air(block):
    return short_name(block) in ("minecraft:air", "minecraft:cave_air", "minecraft:light")


def is_opaque(block):
    """True for full, solid, non-see-through cubes."""
    name = short_name(block)
    ns, path = name.split(":", 1) if ":" in name else ("minecraft", name)
    if path.endswith("_wall") or "_wall_" in path or path == "wall":
        return False
    if ns == "create":
        return path.endswith(OPAQUE_CREATE) and not any(k in path for k in ("window", "glass", "mesh"))
    if ns == "incursions":
        return path in ("rift_stone", "rift_lock")
    return not any(k in path for k in SEE_THROUGH_PARTS)


def is_stairs(block):
    return short_name(block).endswith("_stairs")


def is_kinetic(block):
    p = short_name(block)
    return p.endswith(("shaft", "cogwheel"))


CCW = {"north": "west", "west": "south", "south": "east", "east": "north"}
CW = {v: k for k, v in CCW.items()}
AXIS_OF = {"north": "z", "south": "z", "east": "x", "west": "x"}
STEP = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}
FACE3 = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
OPPOSITE3 = {"north": "south", "south": "north", "east": "west", "west": "east", "up": "down", "down": "up"}


def add(p, d, k=1):
    return (p[0] + d[0] * k, p[1] + d[1] * k, p[2] + d[2] * k)


# =============================================================================== stair corners
def shape_stairs(d):
    """Vanilla's stair-shape rule (StairBlock.getStairsShape), for stairs that don't set a shape."""
    def stair_props(p):
        b = d.get(p)
        return props_of(b) if is_stairs(b) else None

    def can_take(p, face, me):
        o = stair_props(add(p, FACE3[face]))
        return o is None or o.get("facing") != me["facing"] or o.get("half", "bottom") != me.get("half", "bottom")

    updates = {}
    for p, b in d.blocks.items():
        if not is_stairs(b):
            continue
        me = props_of(b)
        if "shape" in me or "facing" not in me:
            continue
        f, half = me["facing"], me.get("half", "bottom")
        shape = "straight"
        front = stair_props(add(p, FACE3[f]))
        back = stair_props(add(p, FACE3[OPPOSITE3[f]]))
        if front and front.get("half", "bottom") == half and AXIS_OF[front["facing"]] != AXIS_OF[f] \
                and can_take(p, OPPOSITE3[front["facing"]], me):
            shape = "outer_left" if front["facing"] == CCW[f] else "outer_right"
        elif back and back.get("half", "bottom") == half and AXIS_OF[back["facing"]] != AXIS_OF[f] \
                and can_take(p, back["facing"], me):
            shape = "inner_left" if back["facing"] == CCW[f] else "inner_right"
        if shape != "straight":
            updates[p] = block_str(short_name(b), **me, shape=shape)
    for p, b in updates.items():
        d.blocks[p] = b


# =============================================================================== see-through check
def _bounds(d):
    xs = [p[0] for p in d.blocks]; ys = [p[1] for p in d.blocks]; zs = [p[2] for p in d.blocks]
    return (min(xs) - 1, min(ys) - 1, min(zs) - 1), (max(xs) + 1, max(ys) + 1, max(zs) + 1)


def _states(d, p):
    """Every block a cell can hold during a run: as built, a gate's open block, a seal block."""
    out = [d.get(p)]
    for g in d.gates:
        for c in g["cells"]:
            if tuple(c["pos"]) == p:
                out.append(c["open"])
    return out


def leak_cells(d):
    """Void cells a player could see from inside through a non-full shell block. Also raises if the
    inside is open to the void through plain air (a real hole)."""
    gate_cells = {tuple(c["pos"]) for g in d.gates for c in g["cells"]}
    (x0, y0, z0), (x1, y1, z1) = _bounds(d)

    def inside_box(p):
        return x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and z0 <= p[2] <= z1

    def all_air(p):
        return all(is_air(b) for b in _states(d, p)) if p in gate_cells else is_air(d.get(p))

    # The void: plain air reachable from the edge of the padded box.
    from collections import deque
    void = set()
    q = deque()
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in (z0, z1):
                q.append((x, y, z))
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            for y in (y0, y1):
                q.append((x, y, z))
    for y in range(y0, y1 + 1):
        for z in range(z0, z1 + 1):
            for x in (x0, x1):
                q.append((x, y, z))
    while q:
        p = q.popleft()
        if p in void or not inside_box(p) or not all_air(p):
            continue
        void.add(p)
        for f in FACE3.values():
            q.append(add(p, f))
    if d.entry in void:
        raise ValueError("the inside is open to the void through air: there is a hole in the shell")

    # What a player can see: everything reachable from the entry through blocks that are not full cubes.
    def see_through(p):
        return any(not is_opaque(b) for b in (_states(d, p) if p in gate_cells else [d.get(p)]))

    seen = {d.entry}
    q = deque([d.entry])
    leaks = set()
    while q:
        p = q.popleft()
        for f in FACE3.values():
            n = add(p, f)
            if n in void:
                leaks.add(n)
                continue
            if n not in seen and inside_box(n) and see_through(n):
                seen.add(n)
                q.append(n)
    return sorted(leaks)


# =============================================================================== lint
def _segment_cells(a, b, step=0.05):
    import math
    n = max(1, int(math.dist(a, b) / step))
    cells = []
    for i in range(n + 1):
        t = i / n
        c = tuple(int(math.floor(a[k] + (b[k] - a[k]) * t)) for k in range(3))
        if not cells or cells[-1] != c:
            cells.append(c)
    return cells


def lint(d):
    errs = []
    blocks = d.blocks

    def get(p):
        return blocks.get(p, "minecraft:air")

    def where(p):
        return f"{p[0]},{p[1]},{p[2]}"

    for p, b in blocks.items():
        name, pr = short_name(b), props_of(b)
        path = name.split(":", 1)[1]

        # Stairs: the tall back must sit against something.
        if is_stairs(b) and "facing" in pr:
            back = get(add(p, FACE3[pr["facing"]]))
            front = get(add(p, FACE3[OPPOSITE3[pr["facing"]]]))
            if pr.get("half") == "top" and is_air(back):
                errs.append(f"upside-down stairs at {where(p)} face {pr['facing']} into thin air (their back should be against the wall)")
            elif pr.get("half", "bottom") == "bottom" and is_air(back) and is_opaque(front):
                errs.append(f"stairs at {where(p)} look backwards: the slope faces the wall behind them (facing={pr['facing']})")

        # Shafts and cogwheels: shared axes, no dangling ends, room for a large cog to turn.
        if is_kinetic(b) and "axis" in pr:
            ax = pr["axis"]
            for k in (1, -1):
                n = add(p, STEP[ax], k)
                nb = get(n)
                if is_kinetic(nb):
                    if props_of(nb).get("axis") != ax:
                        errs.append(f"{path} at {where(p)} (axis {ax}) runs into {short_name(nb)} at {where(n)} with axis {props_of(nb).get('axis')}")
                elif path.endswith("shaft") and not is_opaque(nb):
                    errs.append(f"shaft at {where(p)} ends in mid-air at {where(n)}: end it in a casing, a gearbox or a cog")
            if path.endswith("cogwheel"):
                ends = [get(add(p, STEP[ax], k)) for k in (1, -1)]
                if not any(is_opaque(e) or is_kinetic(e) for e in ends):
                    errs.append(f"{path} at {where(p)} floats: nothing holds it along its axis {ax}")
            if path == "large_cogwheel":
                others = [a for a in "xyz" if a != ax]
                for i in (-1, 0, 1):
                    for j in (-1, 0, 1):
                        if i == j == 0:
                            continue
                        n = add(add(p, STEP[others[0]], i), STEP[others[1]], j)
                        nb = get(n)
                        ok = is_air(nb) or short_name(nb) == "minecraft:water" or (
                            i != 0 and j != 0 and short_name(nb) == "create:cogwheel" and props_of(nb).get("axis") == ax)
                        if not ok:
                            errs.append(f"large cogwheel at {where(p)} (axis {ax}) clips {short_name(nb)} at {where(n)}")

        # Logs in a run lie along the run.
        if "axis" in pr and (path.endswith("_log") or path.endswith("_wood") or path.endswith("_stem")):
            for horiz in ("x", "z"):
                if horiz == pr["axis"]:
                    continue
                a, c = get(add(p, STEP[horiz], 1)), get(add(p, STEP[horiz], -1))
                if short_name(a) == name and short_name(c) == name and props_of(a).get("axis") != horiz \
                        and props_of(c).get("axis") != horiz and short_name(get(add(p, STEP[pr["axis"]], 1))) != name:
                    errs.append(f"{path} at {where(p)} lies across its run (axis {pr['axis']}, the run goes along {horiz})")
                    break

        # Things that hang on or stand on something need that something.
        support = None
        if path.endswith(("_wall_sign", "_wall_banner", "ladder", "wall_torch", "_wall_skull", "_wall_head")) and "facing" in pr:
            support = [add(p, FACE3[OPPOSITE3[pr["facing"]]])]
        elif path.endswith("_wall_hanging_sign"):
            support = [add(p, FACE3[CW[pr["facing"]]]), add(p, FACE3[CCW[pr["facing"]]])]
        elif path.endswith("_hanging_sign"):
            support = [add(p, FACE3["up"])]
        elif path == "lever" or path.endswith("_button"):
            face = pr.get("face", "wall")
            support = [add(p, FACE3["down"] if face == "floor" else FACE3["up"] if face == "ceiling" else FACE3[OPPOSITE3[pr["facing"]]])]
        elif path.endswith("lantern") and "hanging" in pr:
            support = [add(p, FACE3["up"] if pr["hanging"] == "true" else FACE3["down"])]
        elif path.endswith(("carpet", "candle", "torch", "decorated_pot", "lectern", "_skull", "_head")) and not path.startswith("wall"):
            support = [add(p, FACE3["down"])]
        if support is not None and all(is_air(get(s)) for s in support):
            errs.append(f"{path} at {where(p)} hangs on nothing")

        # Chests need room above to open.
        if path in ("chest", "trapped_chest", "ender_chest") and is_opaque(get(add(p, FACE3["up"]))):
            errs.append(f"chest at {where(p)} can't open: a solid block sits on top of it")

    # Wall columns: out of doorways, framing each door evenly, evenly spaced, symmetric with the doors.
    walls = {}
    for c in d.columns:
        walls.setdefault((c["room"], c["axis"], c["plane"]), []).append(c)
    for (room, axis, plane), cols in walls.items():
        lo, hi = cols[0]["lo"], cols[0]["hi"]
        at = sorted({c["at"] for c in cols})
        ops = [o for o in d.openings if o["axis"] == axis and o["plane"] == plane and o["hi"] >= lo and o["lo"] <= hi
               and o["y1"] >= cols[0]["y0"] and o["y0"] <= cols[0]["y1"]]
        label = f"wall {axis}-run at {'z' if axis == 'x' else 'x'}={plane}"
        for o in ops:
            inside = [p for p in at if o["lo"] <= p <= o["hi"]]
            if inside:
                errs.append(f"{label}: column at {inside[0]} stands in the {o['why']} ({o['lo']}..{o['hi']})")
            left = [p for p in at if p < o["lo"]]
            right = [p for p in at if p > o["hi"]]
            if left and right and (o["lo"] - left[-1]) != (right[0] - o["hi"]):
                errs.append(f"{label}: columns sit unevenly either side of the {o['why']} {o['lo']}..{o['hi']} "
                            f"({o['lo'] - left[-1]} vs {right[0] - o['hi']} blocks)")
        # Even spacing within each stretch between openings.
        stretch = [[]]
        for p in at:
            if stretch[-1] and any(stretch[-1][-1] < o["lo"] and o["hi"] < p for o in ops):
                stretch.append([])
            stretch[-1].append(p)
        for run in stretch:
            gaps = [b_ - a_ for a_, b_ in zip(run, run[1:])]
            if gaps and max(gaps) - min(gaps) > 1:
                errs.append(f"{label}: uneven column spacing {gaps}")
        # Mirror symmetry when the wall's openings are symmetric about its centre.
        # (Opposite walls share one layout, so look at the doors in both.)
        mirror = lambda p: lo + hi - p
        planes = (room[1], room[3]) if axis == "x" else (room[0], room[2])
        pair_ops = [o for o in d.openings if o["axis"] == axis and o["plane"] in planes and o["hi"] >= lo and o["lo"] <= hi
                    and o["y1"] >= cols[0]["y0"] and o["y0"] <= cols[0]["y1"]]
        spans = sorted((max(o["lo"], lo), min(o["hi"], hi)) for o in pair_ops)
        if sorted((mirror(e_), mirror(s_)) for s_, e_ in spans) == spans and sorted(mirror(p) for p in at) != at:
            errs.append(f"{label}: columns {at} aren't symmetric about the wall's centre, but its doors are")

    # Gates build into air (a bridge must not run through a pillar).
    for g in d.gates:
        for c in g["cells"]:
            p = tuple(c["pos"])
            cur = get(p)
            if not is_air(c["open"]) and not (is_air(cur) or short_name(cur) in ("minecraft:water", "minecraft:cobweb")):
                errs.append(f"gate {g['id']} would build {short_name(c['open'])} into {short_name(cur)} at {where(p)}")

    # Reserved space stays free.
    for cells, why in d.reserved:
        bad = [c for c in cells if is_opaque(get(c)) or is_stairs(get(c)) or "slab" in get(c)]
        if bad:
            errs.append(f"{why}: blocked by {short_name(get(bad[0]))} at {where(bad[0])}" + (f" (+{len(bad) - 1} more)" if len(bad) > 1 else ""))

    # Sightlines are clear.
    for eye, target, why in d.sightlines:
        aim = (target[0] + 0.5, target[1] + 0.5, target[2] + 0.5)
        for c in _segment_cells(eye, aim):
            if c == tuple(target):
                break
            b = get(c)
            if not is_air(b):
                errs.append(f"{why}: the line from {eye} to {where(target)} is blocked by {short_name(b)} at {where(c)}")
                break

    # Nothing left that lets a player see out.
    if d.skin_block or True:
        try:
            leaks = leak_cells(d)
        except ValueError as e:
            errs.append(str(e))
            leaks = []
        if leaks:
            errs.append(f"{len(leaks)} gap(s) to the void, e.g. {', '.join(where(p) for p in leaks[:5])}: call d.skin(block)")
    return errs
