#!/usr/bin/env python3
"""Compiles one dungeon and renders the camera views it defines (d.view(...) in build.py).

    python3 tools/preview/preview_dungeon.py spoilers/dungeons/gearwrights_hold OUT_DIR [--only name,name]

Needs Pillow, Node and Playwright (with Chromium), and three.js (npm install three in tools/preview).
Writes OUT_DIR/<view>.png and OUT_DIR/views.json (names + captions).
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))

import compile_content  # noqa: E402
import mcmesh  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("out")
    ap.add_argument("--only")
    ap.add_argument("--flat", action="store_true", help="ignore lighting (everything fully bright)")
    a = ap.parse_args()
    folder, out = Path(a.folder), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        d = compile_content.compile_built_dungeon(folder, tmp / "content")
        nbt = next((tmp / "content").rglob("*.nbt"))
        views = d.views
        if a.only:
            keep = set(a.only.split(","))
            views = [v for v in views if v["name"] in keep]
        info = mcmesh.build_mesh(mcmesh.read_nbt(nbt), tmp / "mesh", flat=a.flat)
        if info["unknown"]:
            print("blocks without models (pink):", ", ".join(info["unknown"]))
        (tmp / "views.json").write_text(json.dumps(views))
        subprocess.run(["node", str(HERE / "render.mjs"), str(tmp / "mesh"), str(tmp / "views.json"), str(out)], check=True)
    (out / "views.json").write_text(json.dumps([{"name": v["name"], "caption": v.get("caption", "")} for v in d.views], indent=2))


if __name__ == "__main__":
    main()
