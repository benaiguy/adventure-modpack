#!/usr/bin/env python3
"""Makes the Sundered Host's mask items: textures and 3D item models.

Every Host raider and dungeon guardian wears one of these on its head. Minecraft draws a head-slot
item that isn't armour on the mob's head (the way a carved pumpkin is drawn), so the masks need no
renderer code: an item, a model and a texture.

  incursions:host_mask        carved bone sheep face, curled ram horns, painted purple war marks
  incursions:bellwether_mask  the same with bigger horns, gold trim and a bell (Host officers)

Wool is sacred to the Host, so the masks are bone and horn, never wool.

Model space: 16 units = the size of a block; on a mob's head 16 units are drawn 10 pixels wide, so an
8 pixel head spans 1.6 to 14.4. The face is on the north side (low z), like a carved pumpkin.

Run: python3 tools/make_host_masks.py   (writes into mod/src/main/resources/assets/incursions)
"""
import json
import random
from pathlib import Path

from PIL import Image

OUT = Path(__file__).resolve().parents[1] / "mod/src/main/resources/assets/incursions"

# ---------------------------------------------------------------- texture (32x32)

BONE = (226, 214, 186)
BONE_DARK = (176, 160, 132)
HORN = (184, 164, 128)
HORN_DARK = (138, 118, 90)
DARK = (34, 22, 38)
GLOW = (206, 96, 255)
PAINT = (128, 52, 168)
PINK = (214, 150, 150)
GOLD = (232, 186, 60)
GOLD_DARK = (176, 128, 30)
LEATHER = (96, 62, 40)

# Regions: name -> (u, v, w, h)
R = {
    "face": (0, 0, 10, 11),
    "snout": (10, 0, 6, 6),
    "bone": (16, 0, 8, 8),
    "horn": (24, 0, 8, 8),
    "dark": (16, 8, 4, 4),
    "pink": (20, 8, 4, 4),
    "gold": (24, 8, 4, 4),
    "leather": (28, 8, 4, 4),
    "paint": (16, 12, 4, 4),
    "face_gold": (0, 16, 10, 11),
}


def texture():
    rnd = random.Random(7)
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    px = img.load()

    def jitter(c, amount=8):
        return tuple(max(0, min(255, int(v + rnd.uniform(-amount, amount)))) for v in c) + (255,)

    def fill(region, color, amount=8):
        u, v, w, h = R[region]
        for y in range(v, v + h):
            for x in range(u, u + w):
                px[x, y] = jitter(color, amount)

    fill("bone", BONE, 7)
    u, v, w, h = R["horn"]
    for y in range(v, v + h):
        for x in range(u, u + w):
            px[x, y] = jitter(HORN_DARK if y % 2 == 0 else HORN, 6)
    fill("dark", DARK, 4)
    fill("pink", PINK, 8)
    u, v, w, h = R["gold"]
    for y in range(v, v + h):
        for x in range(u, u + w):
            px[x, y] = jitter(GOLD_DARK if (x + y) % 3 == 0 else GOLD, 6)
    fill("leather", LEATHER, 6)
    fill("paint", PAINT, 6)

    def face(region, trim):
        fu, fv, fw, fh = R[region]
        art = [
            "BBBBPPBBBB",
            "BBBBPPBBBB",
            "BBBBPPBBBB",
            "BkkkPPkkkB",
            "BBDDBBDDBB",
            "BBGDBBDGBB",
            "BBPBBBBPBB",
            "BBPBBBBPBB",
            "BBBBBBBBBB",
            "kBBBBBBBBk",
            "kkBBBBBBkk",
        ]
        colors = {"B": BONE, "k": BONE_DARK, "D": DARK, "G": GLOW, "P": PAINT}
        for y, row in enumerate(art):
            for x, ch in enumerate(row):
                c = colors[ch]
                if trim and (y == 0 or x in (0, fw - 1)) and ch in "Bk":
                    c = GOLD if (x + y) % 2 else GOLD_DARK
                px[fu + x, fv + y] = jitter(c, 0 if ch in "DG" else 6)

    face("face", False)
    face("face_gold", True)

    su, sv, sw, sh = R["snout"]
    snout = [
        "BnnnnB",
        "nNnnNn",
        "BnnnnB",
        "BBmmBB",
        "BmBBmB",
        "kBBBBk",
    ]
    for y, row in enumerate(snout):
        for x, ch in enumerate(row):
            c = {"B": BONE, "k": BONE_DARK, "n": (120, 84, 92), "N": (52, 30, 40), "m": (96, 64, 72)}[ch]
            px[su + x, sv + y] = jitter(c, 0 if ch in "nNm" else 6)
    return img


# ---------------------------------------------------------------- model

def faces_for(frm, to, region, north=None, overrides=None):
    """All six faces of a box, each mapped onto a region of the texture (face size, capped)."""
    size = [abs(t - f) for f, t in zip(frm, to)]
    dims = {  # (width, height) of each face in model units
        "north": (size[0], size[1]), "south": (size[0], size[1]),
        "east": (size[2], size[1]), "west": (size[2], size[1]),
        "up": (size[0], size[2]), "down": (size[0], size[2]),
    }
    out = {}
    for face, (w, h) in dims.items():
        reg = (overrides or {}).get(face, region)
        if face == "north" and north:
            reg = north
        u, v, rw, rh = R[reg]
        if face == "north" and reg in ("face", "face_gold", "snout"):
            uv = [u, v, u + rw, v + rh]  # art regions are stretched over the whole face
        else:
            uv = [u, v, u + min(rw, max(1, round(w))), v + min(rh, max(1, round(h)))]
        out[face] = {"uv": [c / 2 for c in uv], "texture": "#mask"}  # model UVs are 0..16, the texture is 32 px
    return out


def box(frm, to, region, north=None, rotation=None, overrides=None):
    e = {"from": frm, "to": to, "faces": faces_for(frm, to, region, north, overrides)}
    if rotation:
        e["rotation"] = rotation
    return e


def mirror(e):
    """The same element on the other side of the face (x -> 16 - x)."""
    m = json.loads(json.dumps(e))
    m["from"], m["to"] = [16 - e["to"][0], *e["from"][1:]], [16 - e["from"][0], *e["to"][1:]]
    m["faces"]["east"], m["faces"]["west"] = e["faces"]["west"], e["faces"]["east"]
    if "rotation" in e:
        r = m["rotation"]
        r["origin"] = [16 - r["origin"][0], *r["origin"][1:]]
        if r["axis"] in ("y", "z"):
            r["angle"] = -r["angle"]
    return m


def horns(big):
    """Left horn as a chain of boxes curling back, down and forward around the ear."""
    s = [
        box([1, 12, 1.5], [4, 15, 5], "horn"),
        box([-0.5, 11.25, 4.5], [2.25, 14.5, 8.5], "horn"),
        box([-1.25, 7, 6], [1.25, 11.5, 9], "horn"),
        box([-1, 4.5, 3], [1, 7.5, 6.5], "horn"),
        box([-0.5, 5, 1], [1, 6.5, 3], "horn"),
    ]
    if big:  # the officer's horns sweep up and out first, and curl wider
        s = [
            box([1, 12, 1.5], [4.5, 16, 5], "horn"),
            box([-1.5, 13, 3.5], [1.75, 16.75, 8.5], "horn"),
            box([-3.5, 9, 6], [-0.25, 14.5, 10], "horn"),
            box([-3.75, 4.5, 4], [-0.75, 9.5, 8.5], "horn"),
            box([-3.25, 2.5, 1], [-0.75, 5.5, 4.5], "horn"),
            box([-2.75, 4.5, -1], [-1, 6.25, 1.25], "gold"),  # gilded tips
        ]
    return s


def mask(big):
    face_region = "face_gold" if big else "face"
    els = [
        box([3, 3, 0], [13, 14, 1], "bone", north=face_region),
        box([5, 1, -2.5], [11, 7, 0], "bone", north="snout"),
        # head straps, so the mask is tied on
        box([1.1, 8.5, 1], [1.6, 10, 14.9], "leather"),
        box([14.4, 8.5, 1], [14.9, 10, 14.9], "leather"),
        box([1.6, 8.5, 14.4], [14.4, 10, 14.9], "leather"),
    ]
    ear = box([-1.5, 8.5, 1.5], [3, 10.5, 4], "bone", rotation={"origin": [3, 9.5, 2.75], "axis": "z", "angle": 22.5},
              overrides={"down": "pink"})
    els += [ear, mirror(ear)]
    for h in horns(big):
        els += [h, mirror(h)]
    if big:
        els += [
            box([4.5, 0, 0.5], [11.5, 1, 3], "leather"),           # collar under the chin
            box([6.5, -3.5, 0.5], [9.5, 0, 3.5], "gold"),          # the bell
            box([7.25, -4.25, 1.25], [8.75, -3.5, 2.75], "dark"),  # its clapper
        ]
    return {
        "parent": "minecraft:block/block",
        "textures": {"mask": "incursions:item/host_mask", "particle": "incursions:item/host_mask"},
        "display": {
            "gui": {"rotation": [20, 160, 0], "translation": [0, 0, 0], "scale": [0.55, 0.55, 0.55]},
            "ground": {"rotation": [0, 0, 0], "translation": [0, 3, 0], "scale": [0.25, 0.25, 0.25]},
            "fixed": {"rotation": [0, 180, 0], "translation": [0, 0, 0], "scale": [0.5, 0.5, 0.5]},
        },
        "elements": els,
    }


def main():
    tex = OUT / "textures/item/host_mask.png"
    tex.parent.mkdir(parents=True, exist_ok=True)
    texture().save(tex)
    for name, big in (("host_mask", False), ("bellwether_mask", True)):
        p = OUT / f"models/item/{name}.json"
        p.write_text(json.dumps(mask(big), indent=1) + "\n")
        print("wrote", p)
    print("wrote", tex)


if __name__ == "__main__":
    main()
