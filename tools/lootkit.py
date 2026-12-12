"""Shared building blocks for loot dungeons (spoilers/dungeons/<name>/build.py with id loot/<name>).

A loot dungeon is a set of box rooms joined by doors on their centre lines. Plan them, then build:

    import lootkit
    st = lootkit.Style(kit, wall=..., floor=..., ...)
    p = lootkit.Plan(d, st, F)
    hall = p.room("hall", x0, z0, x1, z1, height)
    p.door(hall, "n", width=3)            # a door on the room's north wall, on its centre line
    p.build()                             # rooms, then every door (arches), then wall columns

Rooms that touch share a wall; a door between them is cut once and recorded for both, so the wall
columns of both rooms frame it. Everything else (decoration, mechanics) goes on top after build().
"""

CENTRE = None


class Style:
    """Materials of one dungeon. Any argument can be a block string or a kit.Mix."""

    def __init__(self, kit, wall, floor, ceil, base=None, trim=None, border=None, stair=None,
                 pillar=None, pillar_foot=None, pillar_cap=None, pillar_band=None, band_every=4, skin=None):
        self.kit = kit
        self.wall, self.floor, self.ceil = wall, floor, ceil
        self.base, self.trim, self.border, self.stair = base, trim, border, stair
        self.pillar = pillar
        self.pillar_foot = pillar_foot or pillar
        self.pillar_cap = pillar_cap or pillar
        self.pillar_band = pillar_band
        self.band_every = band_every
        self.skin = skin


class Room:
    def __init__(self, name, x0, z0, x1, z1, h, y0, columns, step, floor, cornice):
        self.name, self.x0, self.z0, self.x1, self.z1, self.h, self.y0 = name, x0, z0, x1, z1, h, y0
        self.columns, self.step, self.floor, self.cornice = columns, step, floor, cornice
        self.cols = {}

    @property
    def cx(self):
        return (self.x0 + self.x1) // 2

    @property
    def cz(self):
        return (self.z0 + self.z1) // 2

    @property
    def top(self):
        """y of the ceiling block."""
        return self.y0 + self.h

    def inside(self, pad=1):
        return self.x0 + pad, self.z0 + pad, self.x1 - pad, self.z1 - pad


class Plan:
    def __init__(self, d, st, F):
        self.d, self.st, self.F, self.S = d, st, F, F + 1
        self.rooms, self.doors, self.extra_openings = [], [], []

    def room(self, name, x0, z0, x1, z1, h, y0=None, columns="nsew", step=6, floor=True, cornice=True):
        r = Room(name, x0, z0, x1, z1, h, self.F if y0 is None else y0, columns, step, floor, cornice)
        self.rooms.append(r)
        return r

    def door(self, room, side, width=3, height=4, at=None, kind="arch"):
        """A door in a room's wall: side n/s/e/w, centred on the room's centre line unless at= gives
        the centre along the wall. kind: arch (stair corners), plain, or none (recorded, not cut)."""
        c = at if at is not None else (room.cx if side in "ns" else room.cz)
        lo = c - width // 2
        if side in "ns":
            z = room.z0 if side == "n" else room.z1
            dd = {"axis": "x", "x": lo, "z": z}
        else:
            x = room.x0 if side == "w" else room.x1
            dd = {"axis": "z", "x": x, "z": lo}
        dd.update(width=width, height=height, kind=kind, room=room, side=side, centre=c)
        self.doors.append(dd)
        return dd

    def niche(self, room, side, width=3, height=3, at=None, reserve=False, why="niche"):
        """Record a feature in a wall (alcove, shrine, barred cell) so the columns frame it."""
        c = at if at is not None else (room.cx if side in "ns" else room.cz)
        lo = c - width // 2
        S = self.S if room.y0 == self.F else room.y0 + 1
        if side in "ns":
            z = room.z0 if side == "n" else room.z1
            a, b = (lo, S, z), (lo + width - 1, S + height - 1, z)
        else:
            x = room.x0 if side == "w" else room.x1
            a, b = (x, S, lo), (x, S + height - 1, lo + width - 1)
        self.extra_openings.append((a, b, why, reserve))
        return a, b

    def build(self):
        d, st, F = self.d, self.st, self.F
        for r in self.rooms:
            d.room((r.x0, r.y0, r.z0), (r.x1, r.top, r.z1), st.wall, floor=st.floor, ceiling=st.ceil, base=st.base,
                   trim=st.trim, cornice=st.stair if r.cornice else None)
            if r.floor and st.border:
                for x in range(r.x0 + 1, r.x1):
                    for z in range(r.z0 + 1, r.z1):
                        if x in (r.x0 + 1, r.x1 - 1) or z in (r.z0 + 1, r.z1 - 1):
                            d.set((x, r.y0, z), st.border)
        self._mend_shared_walls()
        for a, b, why, reserve in self.extra_openings:
            d.opening(a, b, why, reserve=reserve)
        for dd in self.doors:
            S = dd["room"].y0 + 1
            if dd["kind"] == "arch":
                d.arch(dd["x"], S, dd["z"], dd["width"], dd["height"], dd["axis"], st.stair)
            elif dd["kind"] == "plain":
                far = (dd["x"] + dd["width"] - 1, S + dd["height"] - 1, dd["z"]) if dd["axis"] == "x" else \
                      (dd["x"], S + dd["height"] - 1, dd["z"] + dd["width"] - 1)
                d.door((dd["x"], S, dd["z"]), far, axis=dd["axis"])
            else:
                far = (dd["x"] + dd["width"] - 1, S + dd["height"] - 1, dd["z"]) if dd["axis"] == "x" else \
                      (dd["x"], S + dd["height"] - 1, dd["z"] + dd["width"] - 1)
                d.opening((dd["x"], S, dd["z"]), far, "door", axis=dd["axis"])
        for r in self.rooms:
            if r.columns and st.pillar:
                r.cols = d.wall_columns((r.x0, r.y0, r.z0), (r.x1, r.y0, r.z1), r.y0 + 1, r.top, self.pillar,
                                        step=r.step, walls=r.columns)
        return self

    def _mend_shared_walls(self):
        """Where two rooms share a wall but differ in height (or floor level), the lower room's
        ceiling and floor rows would show as a stripe across the other room's wall. Make them wall."""
        st = self.st
        for a in self.rooms:
            for b in self.rooms:
                if a is b:
                    continue
                for y in (a.y0, a.top):
                    if not (b.y0 < y < b.top):
                        continue
                    block = st.base if (st.base and y == b.y0 + 1) else st.trim if (st.trim and y == b.top - 1) else st.wall
                    for x in range(max(a.x0, b.x0), min(a.x1, b.x1) + 1):
                        for z in (b.z0, b.z1):
                            if a.z0 <= z <= a.z1 and (z in (a.z0, a.z1) or a.x0 <= x <= a.x1):
                                if z in (a.z0, a.z1) or x in (a.x0, a.x1):
                                    self.d.set((x, y, z), block)
                    for z in range(max(a.z0, b.z0), min(a.z1, b.z1) + 1):
                        for x in (b.x0, b.x1):
                            if a.x0 <= x <= a.x1 and (x in (a.x0, a.x1) or z in (a.z0, a.z1)):
                                self.d.set((x, y, z), block)

    def pillar(self, x, z, y0, y1):
        d, st = self.d, self.st
        for y in range(y0, y1):
            band = st.pillar_band and (y - y0) % st.band_every == 0 and y not in (y0, y1 - 1)
            d.set((x, y, z), st.pillar_band if band else st.pillar)
        d.set((x, y0, z), st.pillar_foot)
        d.set((x, y1 - 1, z), st.pillar_cap)

    # ------------------------------------------------------------------ door fillings
    def cells(self, dd):
        S = dd["room"].y0 + 1
        out = []
        for i in range(dd["width"]):
            for h in range(dd["height"]):
                out.append((dd["x"] + i, S + h, dd["z"]) if dd["axis"] == "x" else (dd["x"], S + h, dd["z"] + i))
        return out

    def open_cells(self, dd):
        """The door's cells that are air now (an arch's stair corners stay)."""
        return [c for c in self.cells(dd) if self.d.is_air(c)]

    def fill_door(self, dd, block):
        cells = self.open_cells(dd)
        for c in cells:
            self.d.set(c, block)
        return cells

    def lock(self, dd, frame, cap=None):
        """A Rift Lock filling the doorway, framed either side and capped."""
        d = self.d
        cells = self.fill_door(dd, "incursions:rift_lock")
        S = dd["room"].y0 + 1
        H, W = dd["height"], dd["width"]
        for h in range(H + 1):
            for k in (-1, W):
                p = (dd["x"] + k, S + h, dd["z"]) if dd["axis"] == "x" else (dd["x"], S + h, dd["z"] + k)
                d.set(p, frame)
        for i in range(W):
            p = (dd["x"] + i, S + H, dd["z"]) if dd["axis"] == "x" else (dd["x"], S + H, dd["z"] + i)
            d.set(p, cap or frame)
        return cells

    def bars(self, dd, gid, when, message, block=None):
        """Bars across a doorway that open (to air) when the condition holds."""
        axis = dd["axis"]
        block = block or ("minecraft:iron_bars[east=true,west=true,north=false,south=false]" if axis == "x"
                          else "minecraft:iron_bars[east=false,west=false,north=true,south=true]")
        cells = self.fill_door(dd, block)
        self.d.gate(gid, [(c, "minecraft:air") for c in cells], when, message=message)
        return cells


def wall_block(kit, name, post=False, north=False, south=False, east=False, west=False):
    """A wall block with its connections spelled out (a structure doesn't connect them for us)."""
    side = lambda on: "low" if on else "none"
    return kit.block_str(name, up="true" if post else "false", north=side(north), south=side(south), east=side(east),
                         west=side(west), waterlogged="false")


def pane(kit, name, axis):
    """Bars or a pane running along an axis (x: east-west, z: north-south)."""
    if axis == "x":
        return kit.block_str(name, east="true", west="true", north="false", south="false", waterlogged="false")
    return kit.block_str(name, east="false", west="false", north="true", south="true", waterlogged="false")


def centred(lo, hi, step):
    """Positions step apart, mirrored about the middle of lo..hi."""
    c2 = lo + hi
    out = set()
    if c2 % 2 == 0:
        a = b = c2 // 2
    else:
        a, b = c2 // 2 - step // 2 + 1, c2 // 2 + 1 + step // 2 - 1
    while a >= lo:
        out |= {a, b}
        a, b = a - step, b + step
    return sorted(p for p in out if lo <= p <= hi)


def lanterns(d, r, chain=2, soul=False, step=6, pad=3):
    """Hanging lanterns in a grid mirrored about the room's centre lines."""
    x0, z0, x1, z1 = r.inside(pad)
    for x in centred(x0, x1, step):
        for z in centred(z0, z1, step):
            if d.is_air((x, r.top - 1, z)):
                d.hanging_lantern(x, r.top, z, chain=chain, soul=soul)


def mirror_pots(d, r, corners="nsew", S=None):
    """Three pots in each chosen corner (n = both north corners, s = both south)."""
    S = S if S is not None else r.y0 + 1
    cells = []
    for side in corners:
        if side == "n":
            cells += [(r.x0 + 1, S, r.z0 + 1), (r.x0 + 2, S, r.z0 + 1), (r.x1 - 1, S, r.z0 + 1), (r.x1 - 2, S, r.z0 + 1)]
        if side == "s":
            cells += [(r.x0 + 1, S, r.z1 - 1), (r.x0 + 2, S, r.z1 - 1), (r.x1 - 1, S, r.z1 - 1), (r.x1 - 2, S, r.z1 - 1)]
    cells = [c for c in cells if d.is_air(c)]
    d.pots(cells)


def side_room(d, st, wall_side, r, width, depth, height=5, at=None):
    """A small closet behind one wall of room r, centred on its centre line (or at=). Returns its box
    (x0, z0, x1, z1) and the cells of the wall between, which the caller cuts or fills."""
    c = at if at is not None else (r.cx if wall_side in "ns" else r.cz)
    hw = width // 2 + 1
    y0 = r.y0
    if wall_side == "n":
        box = (c - hw, r.z0 - depth, c + hw, r.z0)
    elif wall_side == "s":
        box = (c - hw, r.z1, c + hw, r.z1 + depth)
    elif wall_side == "w":
        box = (r.x0 - depth, c - hw, r.x0, c + hw)
    else:
        box = (r.x1, c - hw, r.x1 + depth, c + hw)
    d.room((box[0], y0, box[1]), (box[2], y0 + height, box[3]), st.wall, floor=st.floor, ceiling=st.ceil)
    # The closet's ceiling row runs through the big room's wall: keep that part wall.
    if wall_side in "ns":
        for x in range(box[0], box[2] + 1):
            d.set((x, y0 + height, r.z0 if wall_side == "n" else r.z1), st.wall)
    else:
        for z in range(box[1], box[3] + 1):
            d.set((r.x0 if wall_side == "w" else r.x1, y0 + height, z), st.wall)
    S = y0 + 1
    lo = c - width // 2
    if wall_side in "ns":
        z = r.z0 if wall_side == "n" else r.z1
        cells = [(x, y, z) for x in range(lo, lo + width) for y in range(S, S + 3)]
    else:
        x = r.x0 if wall_side == "w" else r.x1
        cells = [(x, y, z) for z in range(lo, lo + width) for y in range(S, S + 3)]
    return box, cells


SCATTER = ("minecraft:red_mushroom", "minecraft:brown_mushroom", "minecraft:short_grass", "minecraft:fern",
           "minecraft:dead_bush", "minecraft:snow[", "minecraft:amethyst_cluster", "minecraft:large_amethyst_bud",
           "minecraft:medium_amethyst_bud", "minecraft:cobweb")


def clear_scatter(d):
    """Random scatter (plants, snow, clusters, webs) never blocks a doorway or other reserved space.
    Call it at the end of a build (cells are structure positions, so use it with no offset set)."""
    for cells, _why in d.reserved:
        for c in cells:
            b = d.blocks.get(c, "minecraft:air")
            if b.split("[")[0] in {k.rstrip("[") for k in SCATTER}:
                d.blocks[c] = "minecraft:air"
