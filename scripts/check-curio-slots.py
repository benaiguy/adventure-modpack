#!/usr/bin/env python3
"""Checks that every Curios slot an item can go in is actually given to players.

Usage: check-curio-slots.py <mods-dir> [<datapack-dir> ...]

Curios 9 (1.21) gives players no slots by itself. Each mod tags its items for a slot
(data/curios/tags/item/<slot>.json), may define the slot (data/<ns>/curios/slots/<slot>.json) and
should hand it to players (data/<ns>/curios/entities/<file>.json). When a mod tags an item for a
slot that players never get (not assigned, or size 0), the item shows up as a curio with nowhere to
wear it. L_Ender's Cataclysm ships "talisman" at size 0, which is what players hit on 2026-12-09.

Reads every jar (and jars nested in META-INF/jarjar) plus any extra datapack folders (the pack's
own kubejs/data). Prints, per slot: who tags items for it, who defines it, whether players get it.
Exits 1 if any tagged slot is not given to players.
"""
import io
import json
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

TAG_RE = re.compile(r"^data/curios/tags/items?/(.+)\.json$")
SLOT_RE = re.compile(r"^data/([^/]+)/curios/slots/(.+)\.json$")
ENTITY_RE = re.compile(r"^data/([^/]+)/curios/entities/(.+)\.json$")

tagged = defaultdict(lambda: defaultdict(list))   # slot -> source -> [items]
defined = defaultdict(list)                       # slot -> [source]
raw = []                                          # (path, source, text) of slot/entity files
slot_files = {}                                   # path -> (slot, source, json); later wins
on_player = defaultdict(list)                     # slot -> [source]
removed = defaultdict(list)                       # slot -> [source] (replace/remove entries)


def load(data: bytes):
    try:
        return json.loads(data.decode("utf-8-sig"))
    except Exception:
        return None


def handle(path: str, data: bytes, source: str):
    m = TAG_RE.match(path)
    if m:
        j = load(data) or {}
        items = []
        for v in j.get("values", []):
            items.append(v if isinstance(v, str) else f"{v.get('id')}{'' if v.get('required', True) else ' (optional)'}")
        tagged[m.group(1)][source].extend(items)
        return
    m = SLOT_RE.match(path)
    if m:
        raw.append((path, source, data.decode("utf-8-sig", "replace")))
        slot_files[path] = (m.group(2), source, load(data) or {})
        return
    m = ENTITY_RE.match(path)
    if m:
        raw.append((path, source, data.decode("utf-8-sig", "replace")))
        j = load(data) or {}
        ents = j.get("entities", [])
        if "player" in ents or "minecraft:player" in ents:
            for s in j.get("slots", []):
                (removed if j.get("replace") else on_player)[s].append(f"{source} ({m.group(2)})")


def scan_zip(zf: zipfile.ZipFile, source: str):
    for name in zf.namelist():
        if name.startswith("data/") and name.endswith(".json"):
            handle(name, zf.read(name), source)
        elif name.startswith("META-INF/jarjar/") and name.endswith(".jar"):
            try:
                scan_zip(zipfile.ZipFile(io.BytesIO(zf.read(name))), f"{source} > {Path(name).name}")
            except zipfile.BadZipFile:
                pass


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    for jar in sorted(Path(sys.argv[1]).glob("*.jar")):
        try:
            scan_zip(zipfile.ZipFile(jar), jar.name)
        except zipfile.BadZipFile:
            print(f"WARN: {jar.name} is not a zip")
    for extra in sys.argv[2:]:
        root = Path(extra)  # a folder that contains data/, e.g. pack/kubejs
        for f in root.rglob("*.json"):
            handle(f.relative_to(root).as_posix(), f.read_bytes(), f"pack:{extra}")

    sizes = defaultdict(list)                     # slot -> [(size, operation, source)]
    for slot, src, j in slot_files.values():
        defined[slot].append(src)
        if "size" in j:
            sizes[slot].append((int(j["size"]), str(j.get("operation", "SET")).upper(), src))

    def size_of(slot):
        # Curios: SET takes the largest set value (1 if none set), then ADD/REMOVE apply.
        sets = [n for n, op, _ in sizes[slot] if op == "SET"]
        n = max(sets) if sets else 1
        n += sum(x for x, op, _ in sizes[slot] if op == "ADD")
        n -= sum(x for x, op, _ in sizes[slot] if op == "REMOVE")
        return max(n, 0)

    slots = sorted(set(tagged) | set(defined) | set(on_player))
    missing = []
    for s in slots:
        print(f"== {s}")
        print(f"   defined by:  {', '.join(defined[s]) or '-'}")
        print(f"   on players:  {', '.join(on_player[s]) or '-'}")
        print(f"   size:        {size_of(s)}  {sizes[s] or ''}")
        for src, items in tagged[s].items():
            print(f"   items from {src}: {', '.join(items[:12])}{' ...' if len(items) > 12 else ''}")
        if tagged[s] and s != "curio" and (not on_player[s] or size_of(s) == 0):  # "curio" = any slot
            missing.append(s)
    if "-v" in sys.argv[0:1] or __import__("os").environ.get("CURIO_VERBOSE"):
        print("\n--- slot and entity files ---")
        for path, src, text in raw:
            print(f"{src}: {path}\n   {' '.join(text.split())}")
    print()
    if missing:
        print("ERROR: items can be tagged for these slots, but players don't have them: " + ", ".join(missing))
        print("Fix: override or add the slot file under pack/kubejs/data/ (see docs/curios-slots.md).")
        sys.exit(1)
    print("OK: every tagged curio slot is available to players.")


if __name__ == "__main__":
    main()
