#!/usr/bin/env python3
"""Renders the Sundered Host's raiders wearing their masks (see tools/make_host_masks.py).

    python3 tools/preview/preview_masks.py OUT_DIR [--calibrate]

Uses the real vanilla mob textures (downloaded into the preview cache) and the mask item models and
texture from the mod. --calibrate puts carved pumpkins on instead, to check the head-item placement
against the game (the pumpkin's face must sit square on the mob's face).
Needs Pillow, Node and Playwright, and three.js (npm install three in tools/preview).
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mcmesh  # noqa: E402

ASSETS = HERE.parents[1] / "mod/src/main/resources/assets/incursions"
TEXTURES = ["entity/zombie/husk", "entity/zombie/drowned", "entity/zombie/drowned_outer_layer",
            "entity/skeleton/stray", "entity/skeleton/stray_overlay", "entity/illager/pillager",
            "block/carved_pumpkin", "block/pumpkin_side", "block/pumpkin_top"]


def pumpkin():
    f = lambda t: {"uv": [0, 0, 16, 16], "texture": t}
    faces = {"north": f("#front"), "south": f("#side"), "east": f("#side"), "west": f("#side"), "up": f("#top"), "down": f("#top")}
    return {"elements": [{"from": [0, 0, 0], "to": [16, 16, 16], "faces": faces}]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--calibrate", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for t in TEXTURES:
            b = mcmesh.fetch("minecraft", "textures", t + ".png", binary=True)
            if b is None:
                sys.exit(f"could not download {t}")
            (tmp / (t.split("/")[-1] + ".png")).write_bytes(b)
        shutil.copy(ASSETS / "textures/item/host_mask.png", tmp / "host_mask.png")
        for name in ("host_mask", "bellwether_mask"):
            m = json.loads((ASSETS / f"models/item/{name}.json").read_text())
            m["texture_file"] = "host_mask.png"
            (tmp / f"{name}.json").write_text(json.dumps(m))
        if a.calibrate:
            # A single-texture stand-in: the carved face on every side would hide mistakes, so only north.
            from PIL import Image
            atlas = Image.new("RGBA", (16, 16))
            atlas.paste(Image.open(tmp / "carved_pumpkin.png").convert("RGBA").crop((0, 0, 16, 16)))
            atlas.save(tmp / "pumpkin_front.png")
            m = pumpkin()
            for face in m["elements"][0]["faces"].values():
                face["texture"] = "#x"
            m["elements"][0]["faces"] = {"north": m["elements"][0]["faces"]["north"]}
            m["texture_file"] = "pumpkin_front.png"
            (tmp / "pumpkin.json").write_text(json.dumps(m))
        grunt = "pumpkin.json" if a.calibrate else "host_mask.json"
        officer = "pumpkin.json" if a.calibrate else "bellwether_mask.json"
        scene = {
            "mobs": [
                {"kind": "zombie", "texture": "husk.png", "mirror_limbs": True, "scale": 1.0625, "x": -2.4, "yaw": 15, "head_item": grunt},
                {"kind": "zombie", "texture": "drowned.png", "overlay": "drowned_outer_layer.png", "x": -0.8, "yaw": 5, "head_item": grunt},
                {"kind": "illager", "texture": "pillager.png", "x": 0.8, "yaw": -5, "head_item": officer},
                {"kind": "skeleton", "texture": "stray.png", "overlay": "stray_overlay.png", "arms": "bow", "x": 2.4, "yaw": -15, "head_item": grunt},
            ],
            "views": [
                {"name": "lineup", "eye": [0, 1.5, -6.2], "target": [0, 1.05, 0], "fov": 40, "width": 1400, "height": 800},
                {"name": "officer_close", "eye": [1.6, 2.0, -1.9], "target": [0.8, 1.75, 0], "fov": 35, "width": 900, "height": 900},
                {"name": "grunt_side", "eye": [-3.6, 1.95, -1.4], "target": [-2.4, 1.8, 0], "fov": 35, "width": 900, "height": 900},
                {"name": "back", "eye": [0.5, 2.2, 4.5], "target": [0, 1.4, 0], "fov": 40, "width": 1400, "height": 800},
            ],
        }
        (tmp / "scene.json").write_text(json.dumps(scene))
        subprocess.run(["node", str(HERE / "render_mobs.mjs"), str(tmp / "scene.json"), str(tmp), str(out)], check=True)


if __name__ == "__main__":
    main()
