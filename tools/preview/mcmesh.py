#!/usr/bin/env python3
"""Turns a Minecraft structure (.nbt) into a textured triangle mesh for preview renders.

Block models, blockstates and textures come from the real game assets: vanilla from a public mirror
of the 1.21.1 client assets, Create from its GitHub sources, Incursions from this repo. They are
downloaded on first use into a cache folder (~/.cache/mcpreview) and never committed.

Output: mesh.json (positions, uvs, per-vertex light) + atlas.png, read by render.mjs.
Block light is computed the way Minecraft does (flood fill from light sources), so a render shows
how dark a room really is in game.
"""
import gzip
import io
import json
import math
import os
import struct
import sys
import urllib.request
from pathlib import Path

from PIL import Image

CACHE = Path(os.environ.get("MCPREVIEW_CACHE", Path.home() / ".cache" / "mcpreview"))
REPO = Path(__file__).resolve().parents[2]
SOURCES = {
    "minecraft": ["https://raw.githubusercontent.com/InventivetalentDev/minecraft-assets/1.21.1/assets/minecraft/{kind}/{path}"],
    "create": [
        "https://raw.githubusercontent.com/Creators-of-Create/Create/mc1.21.1/dev/src/generated/resources/assets/create/{kind}/{path}",
        "https://raw.githubusercontent.com/Creators-of-Create/Create/mc1.21.1/dev/src/main/resources/assets/create/{kind}/{path}",
    ],
    "incursions": ["file://" + str(REPO / "mod/src/main/resources/assets/incursions") + "/{kind}/{path}"],
}

# --------------------------------------------------------------------------- NBT reading

def read_nbt(path):
    data = gzip.decompress(Path(path).read_bytes())
    buf = io.BytesIO(data)

    def rd(fmt):
        return struct.unpack(fmt, buf.read(struct.calcsize(fmt)))[0]

    def payload(tid):
        if tid == 1: return rd(">b")
        if tid == 2: return rd(">h")
        if tid == 3: return rd(">i")
        if tid == 4: return rd(">q")
        if tid == 5: return rd(">f")
        if tid == 6: return rd(">d")
        if tid == 7: return buf.read(rd(">i"))
        if tid == 8: return buf.read(rd(">H")).decode("utf-8")
        if tid == 9:
            it, n = rd(">b"), rd(">i")
            return [payload(it) for _ in range(n)]
        if tid == 10:
            out = {}
            while True:
                t = rd(">b")
                if t == 0: return out
                name = buf.read(rd(">H")).decode("utf-8")
                out[name] = payload(t)
        if tid == 11: return [rd(">i") for _ in range(rd(">i"))]
        if tid == 12: return [rd(">q") for _ in range(rd(">i"))]
        raise ValueError(tid)

    assert rd(">b") == 10
    buf.read(rd(">H"))
    return payload(10)


# --------------------------------------------------------------------------- assets

_missing = set()


def fetch(ns, kind, path, binary=False):
    """kind: blockstates | models | textures. Returns bytes/str or None."""
    local = CACHE / ns / kind / path
    if local.exists():
        b = local.read_bytes()
        return b if binary else b.decode("utf-8")
    miss = CACHE / ns / kind / (path + ".missing")
    if miss.exists():
        return None
    for tpl in SOURCES.get(ns, []):
        url = tpl.format(kind=kind, path=path)
        try:
            if url.startswith("file://"):
                p = Path(url[7:])
                if not p.exists():
                    continue
                b = p.read_bytes()
            else:
                with urllib.request.urlopen(url, timeout=30) as r:
                    b = r.read()
            if not url.startswith("file://"):
                local.parent.mkdir(parents=True, exist_ok=True)
                local.write_bytes(b)
            return b if binary else b.decode("utf-8")
        except Exception:
            continue
    if ns in SOURCES and not SOURCES[ns][0].startswith("file://"):
        miss.parent.mkdir(parents=True, exist_ok=True)
        miss.write_text("")
    return None


def split_id(rid, default_ns="minecraft"):
    if ":" in rid:
        ns, p = rid.split(":", 1)
    else:
        ns, p = default_ns, rid
    return ns, p


_model_cache = {}


def load_model(rid):
    """Fully resolved model: {'textures': {...}, 'elements': [...]} (parents merged)."""
    if rid in _model_cache:
        return _model_cache[rid]
    ns, p = split_id(rid)
    txt = fetch(ns, "models", p + ".json")
    if txt is None:
        _model_cache[rid] = None
        return None
    m = json.loads(txt)
    textures, elements, ambient = {}, None, True
    _model_cache[rid] = None  # cycle guard
    if "parent" in m and not m["parent"].startswith("builtin/"):
        parent = load_model(m["parent"])
        if parent:
            textures.update(parent["textures"])
            elements = parent["elements"]
    textures.update(m.get("textures", {}))
    if "elements" in m:
        elements = m["elements"]
    res = {"textures": textures, "elements": elements or [], "ns": ns}
    _model_cache[rid] = res
    return res


def resolve_tex(textures, ref, depth=0):
    while ref.startswith("#") and depth < 10:
        ref = textures.get(ref[1:], "")
        depth += 1
    return ref or None


_bs_cache = {}


def blockstate_models(name, props):
    """List of (model_id, x, y, uvlock) for a block state."""
    if name not in _bs_cache:
        ns, p = split_id(name)
        txt = fetch(ns, "blockstates", p + ".json")
        _bs_cache[name] = json.loads(txt) if txt else None
    bs = _bs_cache[name]
    if bs is None:
        return None
    out = []

    def pick(v):
        v = v[0] if isinstance(v, list) else v
        return (v["model"], v.get("x", 0), v.get("y", 0), v.get("uvlock", False))

    if "variants" in bs:
        # A property the structure leaves out takes the game's default (stairs are straight, not the
        # first variant listed, which for stairs is an inner corner).
        values = {}
        for key in bs["variants"]:
            for kv in key.split(","):
                if "=" in kv:
                    k, val = kv.split("=", 1)
                    values.setdefault(k, set()).add(val)
        props = dict(props)
        for k, val in VARIANT_DEFAULTS.items():
            if k not in props and val in values.get(k, ()):
                props[k] = val
        best, best_score = None, -1
        for key, v in bs["variants"].items():
            conds = dict(kv.split("=", 1) for kv in key.split(",") if "=" in kv)
            if all(props.get(k, val) == val for k, val in conds.items()):
                score = sum(1 for k in conds if k in props)
                if score > best_score:
                    best, best_score = v, score
        if best is not None:
            out.append(pick(best))
    elif "multipart" in bs:
        def test(when):
            if "OR" in when:
                return any(test(w) for w in when["OR"])
            if "AND" in when:
                return all(test(w) for w in when["AND"])
            for k, val in when.items():
                allowed = str(val).split("|")
                if props.get(k, MULTIPART_DEFAULTS.get(k, "false")) not in allowed:
                    return False
            return True
        for part in bs["multipart"]:
            if "when" not in part or test(part["when"]):
                ap = part["apply"]
                ap = ap if isinstance(ap, list) else [ap]
                out.append(pick(ap))
    return out


VARIANT_DEFAULTS = {"shape": "straight", "half": "bottom", "waterlogged": "false", "powered": "false", "open": "false",
                    "hinge": "left", "type": "bottom", "face": "wall", "attachment": "floor", "lit": "false"}
MULTIPART_DEFAULTS = {"north": "none", "south": "none", "east": "none", "west": "none", "up": "false"}

# --------------------------------------------------------------------------- textures / atlas

TILE = 32


class Atlas:
    def __init__(self):
        self.index = {}
        self.images = []
        self.transparent = {}

    def get(self, rid):
        if rid in self.index:
            return self.index[rid]
        ns, p = split_id(rid)
        b = fetch(ns, "textures", p + ".png", binary=True)
        if b is None:
            img = Image.new("RGBA", (16, 16), (255, 0, 255, 255))
        else:
            img = Image.open(io.BytesIO(b)).convert("RGBA")
            if img.height > img.width:  # animated strip: first frame
                img = img.crop((0, 0, img.width, img.width))
        alpha = img.getchannel("A").getextrema()
        self.transparent[rid] = alpha[0] < 255
        img = img.resize((TILE, TILE), Image.NEAREST)
        self.index[rid] = len(self.images)
        self.images.append(img)
        return self.index[rid]

    def save(self, path):
        n = max(1, len(self.images))
        cols = math.ceil(math.sqrt(n))
        rows = math.ceil(n / cols)
        sheet = Image.new("RGBA", (cols * TILE, rows * TILE), (0, 0, 0, 0))
        for i, img in enumerate(self.images):
            sheet.paste(img, ((i % cols) * TILE, (i // cols) * TILE))
        sheet.save(path)
        return cols, rows


# --------------------------------------------------------------------------- light

LIGHT = {
    "lantern": 15, "soul_lantern": 10, "torch": 14, "wall_torch": 14, "soul_torch": 10, "soul_wall_torch": 10,
    "glowstone": 15, "sea_lantern": 15, "pearlescent_froglight": 15, "ochre_froglight": 15, "verdant_froglight": 15,
    "shroomlight": 15, "jack_o_lantern": 15, "end_rod": 14, "crying_obsidian": 10, "magma_block": 3,
    "redstone_torch": 7, "redstone_wall_torch": 7, "amethyst_cluster": 5, "beacon": 15, "conduit": 15,
    "respawn_anchor": 0, "sculk_catalyst": 6, "glow_lichen": 7, "lava": 15, "fire": 15, "soul_fire": 10,
    "rift_heart": 12, "rift_portal": 11, "rift_anchor": 7, "light": 15, "trial_spawner": 4, "vault": 6,
    "copper_lantern": 15,
}
OPAQUE_EXCEPT = ("glass", "leaves", "ice", "slime", "honey", "barrier", "spawner", "beacon", "pane", "bars", "grate",
                 "casing_window", "framed_glass", "_door", "trapdoor", "chain", "fence", "wall", "lantern", "scaffold")


def light_of(name, props):
    short = name.split(":")[1]
    if short.endswith("copper_bulb"):
        return 15 if props.get("lit") == "true" else 0
    if short.endswith("candle") or short.endswith("candles"):
        return 3 * int(props.get("candles", "1")) if props.get("lit") == "true" else 0
    if short in ("campfire",):
        return 15 if props.get("lit", "true") == "true" else 0
    if short == "soul_campfire":
        return 10 if props.get("lit", "true") == "true" else 0
    if short == "redstone_lamp":
        return 15 if props.get("lit") == "true" else 0
    if short == "light":
        return int(props.get("level", "15"))
    for k, v in LIGHT.items():
        if short == k:
            return v
    if short.endswith("_lamp") and name.startswith("create"):
        return 15
    return 0


def brightness(level, ambient=0.1, gamma=0.5):
    f = level / 15.0
    g = f / (4.0 - 3.0 * f)
    b = ambient + (1 - ambient) * g
    boosted = 1 - (1 - b) ** 4
    return max(0.0, min(1.0, b + (boosted - b) * gamma))


# --------------------------------------------------------------------------- meshing

FACE_DIRS = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}
FACE_SHADE = {"down": 0.5, "up": 1.0, "north": 0.8, "south": 0.8, "west": 0.6, "east": 0.6}


def face_quad(f, t, face):
    """Corners (in 0..16 space) of a face, ordered to match uv (u0,v0) top-left, ccw from outside."""
    x0, y0, z0 = f
    x1, y1, z1 = t
    if face == "up":    return [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)]
    if face == "down":  return [(x0, y0, z1), (x0, y0, z0), (x1, y0, z0), (x1, y0, z1)]
    if face == "north": return [(x1, y1, z0), (x1, y0, z0), (x0, y0, z0), (x0, y1, z0)]
    if face == "south": return [(x0, y1, z1), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1)]
    if face == "west":  return [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)]
    if face == "east":  return [(x1, y1, z1), (x1, y0, z1), (x1, y0, z0), (x1, y1, z0)]


def default_uv(f, t, face):
    x0, y0, z0 = f
    x1, y1, z1 = t
    if face in ("up",): return [x0, z0, x1, z1]
    if face in ("down",): return [x0, 16 - z1, x1, 16 - z0]
    if face == "north": return [16 - x1, 16 - y1, 16 - x0, 16 - y0]
    if face == "south": return [x0, 16 - y1, x1, 16 - y0]
    if face == "west": return [z0, 16 - y1, z1, 16 - y0]
    if face == "east": return [16 - z1, 16 - y1, 16 - z0, 16 - y0]


def rot_point(p, axis, angle, origin, rescale=False):
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    x, y, z = p[0] - origin[0], p[1] - origin[1], p[2] - origin[2]
    if axis == "x":
        y, z = y * c - z * s, y * s + z * c
    elif axis == "y":
        x, z = x * c + z * s, -x * s + z * c
    else:
        x, y = x * c - y * s, x * s + y * c
    if rescale and angle % 90:
        k = 1 / math.cos(math.radians(abs(angle) if abs(angle) <= 45 else 90 - abs(angle)))
        if axis == "x": y, z = y * k, z * k
        elif axis == "y": x, z = x * k, z * k
        else: x, y = x * k, y * k
    return (x + origin[0], y + origin[1], z + origin[2])


def rot_block(p, rx, ry):
    """Blockstate rotation: x then y, clockwise looking down the axis (MC convention), about block centre."""
    x, y, z = p
    for _ in range((rx // 90) % 4):
        y, z = z, 16 - y
    for _ in range((ry // 90) % 4):
        x, z = 16 - z, x
    return (x, y, z)


def rot_dir(d, rx, ry):
    x, y, z = d
    for _ in range((rx // 90) % 4):
        y, z = z, -y
    for _ in range((ry // 90) % 4):
        x, z = -z, x
    return (x, y, z)


DIR_NAME = {v: k for k, v in FACE_DIRS.items()}

TINTS = {"water": (0.25, 0.46, 0.89), "grass": (0.55, 0.74, 0.35), "leaves": (0.45, 0.65, 0.25), "redstone": (0.9, 0.1, 0.05), "default": (0.5, 0.7, 0.3)}


def tint_for(name):
    if name == "minecraft:water":
        return TINTS["water"]
    if "redstone_wire" in name:
        return TINTS["redstone"]
    if "leaves" in name or "vine" in name:
        return TINTS["leaves"]
    return TINTS["grass"]


# Block-entity-rendered blocks get simple stand-in boxes.
def builtin_elements(name, props):
    short = name.split(":")[1]
    if short in ("chest", "trapped_chest"):
        return [{"from": [1, 0, 1], "to": [15, 14, 15], "faces": {d: {"texture": "minecraft:block/oak_planks"} for d in FACE_DIRS}},
                {"from": [7, 7, 0], "to": [9, 11, 1], "faces": {d: {"texture": "minecraft:block/gold_block"} for d in FACE_DIRS}}], \
               {"north": 180, "south": 0, "west": 90, "east": 270}.get(props.get("facing", "north"), 0)
    if short.endswith("_wall_sign"):
        wood = short[:-len("_wall_sign")]
        return [{"from": [0, 4.5, 14], "to": [16, 12.5, 16], "faces": {d: {"texture": f"minecraft:block/{wood}_planks"} for d in FACE_DIRS}}], \
               {"north": 0, "south": 180, "west": 270, "east": 90}.get(props.get("facing", "north"), 0)
    if short.endswith("_wall_banner"):
        color = short[:-len("_wall_banner")]
        return [{"from": [1, -16, 15], "to": [15, 12, 16], "faces": {d: {"texture": f"minecraft:block/{color}_wool"} for d in FACE_DIRS}},
                {"from": [0, 12, 14], "to": [16, 14, 16], "faces": {d: {"texture": "minecraft:block/dark_oak_planks"} for d in FACE_DIRS}}], \
               {"north": 0, "south": 180, "west": 270, "east": 90}.get(props.get("facing", "north"), 0)
    if short.endswith("_banner"):
        color = short[:-len("_banner")]
        return [{"from": [1, 2, 7], "to": [15, 30, 8], "faces": {d: {"texture": f"minecraft:block/{color}_wool"} for d in FACE_DIRS}},
                {"from": [7, 0, 7], "to": [9, 32, 9], "faces": {d: {"texture": "minecraft:block/dark_oak_planks"} for d in FACE_DIRS}}], 0
    if short.endswith("_wall_hanging_sign"):
        wood = short[:-len("_wall_hanging_sign")]
        return [{"from": [1, 0, 7], "to": [15, 10, 9], "faces": {d: {"texture": f"minecraft:block/stripped_{wood}_log" if wood in ("crimson", "warped") else f"minecraft:block/{wood}_planks"} for d in FACE_DIRS}},
                {"from": [0, 14, 6], "to": [16, 16, 10], "faces": {d: {"texture": "minecraft:block/dark_oak_log"} for d in FACE_DIRS}}], \
               {"north": 0, "south": 180, "west": 270, "east": 90}.get(props.get("facing", "north"), 0)
    if short.endswith("_hanging_sign"):
        wood = short[:-len("_hanging_sign")]
        rot = int(props.get("rotation", "0"))
        return [{"from": [1, 0, 7], "to": [15, 10, 9], "faces": {d: {"texture": f"minecraft:block/stripped_{wood}_log" if wood in ("crimson", "warped") else f"minecraft:block/{wood}_planks"} for d in FACE_DIRS}},
                {"from": [3, 10, 7.5], "to": [4, 16, 8.5], "faces": {d: {"texture": "minecraft:block/chain"} for d in FACE_DIRS}},
                {"from": [12, 10, 7.5], "to": [13, 16, 8.5], "faces": {d: {"texture": "minecraft:block/chain"} for d in FACE_DIRS}}], \
               (round(rot / 4) % 4) * 90
    if short == "decorated_pot":
        return [{"from": [1, 0, 1], "to": [15, 13, 15], "faces": {d: {"texture": "minecraft:block/terracotta"} for d in FACE_DIRS}},
                {"from": [4, 13, 4], "to": [12, 16, 12], "faces": {d: {"texture": "minecraft:block/terracotta"} for d in FACE_DIRS}}], 0
    if short.endswith("_sign"):
        wood = short[:-len("_sign")]
        return [{"from": [0, 8, 7], "to": [16, 16, 9], "faces": {d: {"texture": f"minecraft:block/{wood}_planks"} for d in FACE_DIRS}},
                {"from": [7, 0, 7], "to": [9, 8, 9], "faces": {d: {"texture": "minecraft:block/stripped_oak_log"} for d in FACE_DIRS}}], 0
    if short in ("skeleton_skull", "wither_skeleton_skull"):
        t = "minecraft:block/bone_block_side" if short == "skeleton_skull" else "minecraft:block/blackstone"
        return [{"from": [4, 0, 4], "to": [12, 8, 12], "faces": {d: {"texture": t} for d in FACE_DIRS}}], 0
    if short in ("skeleton_wall_skull",):
        return [{"from": [4, 4, 8], "to": [12, 12, 16], "faces": {d: {"texture": "minecraft:block/bone_block_side"} for d in FACE_DIRS}}], \
               {"north": 0, "south": 180, "west": 270, "east": 90}.get(props.get("facing", "north"), 0)
    return None, 0


def is_full_opaque(name, models):
    short = name.split(":")[1]
    if any(k in short for k in OPAQUE_EXCEPT):
        return False
    if not models:
        return False
    for mid, rx, ry, _ in models:
        m = load_model(mid)
        if not m or len(m["elements"]) != 1:
            return False
        e = m["elements"][0]
        if e["from"] != [0, 0, 0] or e["to"] != [16, 16, 16] or "rotation" in e:
            return False
    return True


def build_mesh(structure, out_dir, ambient=0.1, gamma=0.5, cut_y=None, flat=False, hide=()):
    pal = structure["palette"]
    size = structure["size"]
    W, H, D = size
    states = []
    for p in pal:
        name = p["Name"]
        props = p.get("Properties", {})
        states.append((name, props))
    grid = {}
    for b in structure["blocks"]:
        x, y, z = b["pos"]
        name, props = states[b["state"]]
        if name in ("minecraft:air", "minecraft:structure_void", "minecraft:cave_air"):
            continue
        if cut_y is not None and y > cut_y:
            continue
        if name.split(":")[1] in hide:
            continue
        grid[(x, y, z)] = b["state"]

    model_info = {}
    for sid, (name, props) in enumerate(states):
        if name.split(":")[1] in ("barrier", "light", "structure_void"):
            model_info[sid] = ([], False)
            continue
        models = blockstate_models(name, props)
        model_info[sid] = (models, is_full_opaque(name, models) if models else False)

    # Block light flood fill over the structure (plus a 1 block margin).
    light = {}
    from collections import deque
    q = deque()
    for pos, sid in grid.items():
        lv = light_of(*states[sid])
        if lv > 0:
            light[pos] = lv
            q.append(pos)
    while q:
        pos = q.popleft()
        lv = light[pos]
        if lv <= 1:
            continue
        for d in FACE_DIRS.values():
            n = (pos[0] + d[0], pos[1] + d[1], pos[2] + d[2])
            if not (-1 <= n[0] <= W and -1 <= n[1] <= H and -1 <= n[2] <= D):
                continue
            sid = grid.get(n)
            if sid is not None and model_info[sid][1]:
                continue
            if light.get(n, 0) < lv - 1:
                light[n] = lv - 1
                q.append(n)

    atlas = Atlas()
    pos_out, uv_out, col_out, alpha_flags = [], [], [], []
    tri_opaque, tri_cut = [], []

    def add_quad(corners, uvs, tex_idx, shade, lv, tint, cutout):
        bright = 1.0 if flat else brightness(lv, ambient, gamma)
        c = tuple(min(1.0, shade * bright * t) for t in tint)
        base = len(pos_out) // 3
        for (x, y, z), (u, v) in zip(corners, uvs):
            pos_out.extend((round(x, 4), round(y, 4), round(z, 4)))
            uv_out.extend((tex_idx, round(u, 4), round(v, 4)))
            col_out.extend((round(c[0], 3), round(c[1], 3), round(c[2], 3)))
        tris = tri_cut if cutout else tri_opaque
        tris.extend((base, base + 1, base + 2, base, base + 2, base + 3))

    stats = {"blocks": len(grid), "unknown": set()}
    for (bx, by, bz), sid in grid.items():
        name, props = states[sid]
        models, _ = model_info[sid]
        parts = []
        if name in ("minecraft:water", "minecraft:lava"):
            # Fluids have no block model: a surface 2px below the top unless the same fluid is above,
            # and side faces wherever the fluid meets air or a see-through block.
            tex = "minecraft:block/" + ("water_still" if name == "minecraft:water" else "lava_still")
            same = lambda n: (grid.get(n) is not None and states[grid[n]][0] == name)
            top = 16 if same((bx, by + 1, bz)) else 14
            faces = {}
            for face, dv in FACE_DIRS.items():
                n = (bx + dv[0], by + dv[1], bz + dv[2])
                if face == "down" or same(n):
                    continue
                nsid = grid.get(n)
                if face != "up" and nsid is not None and model_info[nsid][1]:
                    continue
                if face == "up" and top == 16:
                    continue
                faces[face] = {"texture": tex, "tintindex": 0}
            if faces:
                parts.append(([{"from": [0, 0, 0], "to": [16, top, 16], "faces": faces}], {}, 0, 0))
        elif models and not name.endswith("decorated_pot") and builtin_elements(name, props)[0] is None:
            for mid, rx, ry, uvlock in models:
                m = load_model(mid)
                if m is None:
                    continue
                parts.append((m["elements"], m["textures"], rx, ry))
        else:
            els, ry = builtin_elements(name, props)
            if els is None:
                if models is None:
                    stats["unknown"].add(name)
                    els = [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": {d: {"texture": "minecraft:block/pink_concrete"} for d in FACE_DIRS}}]
                else:
                    continue
            parts.append((els, {}, 0, ry))
        for elements, textures, rx, ry in parts:
            for e in elements:
                f, t = e["from"], e["to"]
                rot = e.get("rotation")
                for face, fd in e.get("faces", {}).items():
                    tex = resolve_tex(textures, fd.get("texture", ""))
                    if not tex:
                        continue
                    if ":" not in tex:
                        tex = "minecraft:" + tex
                    world_dir = rot_dir(FACE_DIRS[face], rx, ry)
                    cull = fd.get("cullface")
                    if cull:
                        cd = rot_dir(FACE_DIRS[cull], rx, ry)
                        n = (bx + cd[0], by + cd[1], bz + cd[2])
                        nsid = grid.get(n)
                        if nsid is not None and model_info[nsid][1]:
                            continue
                    corners = face_quad(f, t, face)
                    if rot:
                        corners = [rot_point(c, rot["axis"], rot["angle"], rot["origin"], rot.get("rescale", False)) for c in corners]
                    corners = [rot_block(c, rx, ry) for c in corners]
                    corners = [(bx + c[0] / 16, by + c[1] / 16, bz + c[2] / 16) for c in corners]
                    uv = fd.get("uv") or default_uv(f, t, face)
                    u0, v0, u1, v1 = [c / 16 for c in uv]
                    uvs = [(u0, v0), (u0, v1), (u1, v1), (u1, v0)]
                    r = (fd.get("rotation", 0) // 90) % 4
                    uvs = uvs[r:] + uvs[:r] if r else uvs
                    idx = atlas.get(tex)
                    # Light: the block the face looks into (or the block itself for inset faces).
                    n = (bx + world_dir[0], by + world_dir[1], bz + world_dir[2])
                    nsid = grid.get(n)
                    lv = light.get(n, 0) if (nsid is None or not model_info[nsid][1]) else light.get((bx, by, bz), 0)
                    lv = max(lv, light.get((bx, by, bz), 0), light_of(name, props))
                    shade = FACE_SHADE[DIR_NAME.get(world_dir, "up")] if e.get("shade", True) else 1.0
                    tint = tint_for(name) if "tintindex" in fd else (1, 1, 1)
                    add_quad(corners, uvs, idx, shade, lv, tint, atlas.transparent.get(tex, False))
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    cols, rows = atlas.save(out_dir / "atlas.png")
    mesh = {"size": size, "atlas": [cols, rows], "pos": pos_out, "uv": uv_out, "col": col_out,
            "opaque": tri_opaque, "cutout": tri_cut}
    (out_dir / "mesh.json").write_text(json.dumps(mesh, separators=(",", ":")))
    return {"blocks": stats["blocks"], "unknown": sorted(stats["unknown"]), "quads": len(pos_out) // 12}


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("nbt")
    ap.add_argument("out")
    ap.add_argument("--cut-y", type=int)
    ap.add_argument("--flat", action="store_true")
    a = ap.parse_args()
    print(build_mesh(read_nbt(a.nbt), a.out, cut_y=a.cut_y, flat=a.flat))
