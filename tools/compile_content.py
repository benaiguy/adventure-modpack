#!/usr/bin/env python3
"""Compiles Incursions content from readable text into a datapack tree.

Usage: compile_content.py --out DIR ROOT [ROOT ...]

Each ROOT may contain:
  data/...                     copied verbatim (raids, loot tables, anything datapack-shaped)
  dungeons/<folder>/dungeon.json   a dungeon: layout text -> structure .nbt + dungeon JSON
  structures/<folder>/structure.json   a bare structure (e.g. GameTest templates) -> .nbt only

Layout files list layers bottom-up. Each layer starts with a line "=== <anything>", then one row per
z (north to south), one character per x (west to east). Lines starting with ";" are comments.

Reserved characters:
  . or space   air
  E            entry: where players arrive (air; needs a solid block below and air above)
  H            the rift heart (the objective)

Everything else comes from the "palette" (char -> block string such as
"minecraft:chest[facing=north]"), "guardians" (char -> mob spawn entry, cell is air), "signs" and
"chests" in dungeon.json. Checks: unknown characters, exactly one E and H, the heart and every chest
reachable from the entry. Needs only the Python standard library.
"""
import argparse
import gzip
import io
import json
import shutil
import struct
import sys
from collections import deque
from pathlib import Path

DATA_VERSION = 3955  # Minecraft 1.21.1

DEFAULT_PALETTE = {
    ".": "minecraft:air",
    " ": "minecraft:air",
    "E": "minecraft:air",
    "H": "incursions:rift_heart",
}
PASSABLE_BLOCKS = {"minecraft:air", "minecraft:cave_air", "minecraft:light", "minecraft:cobweb"}
PASSABLE_SUFFIXES = ("_carpet", "_wall_sign", "_sign", "_button", "_pressure_plate", "torch", "_banner",
                     "lantern", "_rail", "rail", "candle", "_door", "ladder", "vine", "scaffolding")


class CompileError(Exception):
    pass


# --------------------------------------------------------------------------- NBT

class Tag:
    def __init__(self, tid, value):
        self.tid, self.value = tid, value


def t_byte(v): return Tag(1, v)
def t_int(v): return Tag(3, v)
def t_str(v): return Tag(8, v)
def t_list(tid, items): return Tag(9, (tid, items))
def t_comp(d): return Tag(10, d)


def _write_payload(out, tag):
    tid, v = tag.tid, tag.value
    if tid == 1:
        out.write(struct.pack(">b", v))
    elif tid == 3:
        out.write(struct.pack(">i", v))
    elif tid == 8:
        b = v.encode("utf-8")
        out.write(struct.pack(">H", len(b)) + b)
    elif tid == 9:
        item_tid, items = v
        out.write(struct.pack(">bi", item_tid if items else (item_tid or 0), len(items)))
        for it in items:
            _write_payload(out, it)
    elif tid == 10:
        for name, child in v.items():
            out.write(struct.pack(">b", child.tid))
            nb = name.encode("utf-8")
            out.write(struct.pack(">H", len(nb)) + nb)
            _write_payload(out, child)
        out.write(b"\x00")
    else:
        raise ValueError(tid)


def write_nbt(path, root):
    buf = io.BytesIO()
    buf.write(b"\x0a\x00\x00")  # compound, empty name
    _write_payload(buf, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.GzipFile(filename="", mode="wb", fileobj=open(path, "wb"), mtime=0) as f:
        f.write(buf.getvalue())


# --------------------------------------------------------------------------- blocks

def parse_block(s):
    """'minecraft:chest[facing=north]' -> ('minecraft:chest', {'facing': 'north'})"""
    s = s.strip()
    props = {}
    if "[" in s:
        name, rest = s.split("[", 1)
        if not rest.endswith("]"):
            raise CompileError(f"bad block string {s!r}")
        for kv in filter(None, rest[:-1].split(",")):
            k, v = kv.split("=", 1)
            props[k.strip()] = v.strip()
    else:
        name = s
    if ":" not in name:
        name = "minecraft:" + name
    return name, props


def is_passable(block_name):
    return block_name in PASSABLE_BLOCKS or block_name.endswith(PASSABLE_SUFFIXES)


def text_json(line):
    return json.dumps({"text": line})


def sign_nbt(lines):
    lines = (list(lines) + ["", "", "", ""])[:4]
    face = lambda ls: t_comp({
        "messages": t_list(8, [t_str(text_json(l)) for l in ls]),
        "color": t_str("black"),
        "has_glowing_text": t_byte(0),
    })
    return {"id": t_str("minecraft:sign"), "is_waxed": t_byte(1),
            "front_text": face(lines), "back_text": face(["", "", "", ""])}


# --------------------------------------------------------------------------- layouts

def read_layout(path):
    layers, cur = [], None
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.startswith(";"):
            continue
        if raw.startswith("==="):
            cur = []
            layers.append(cur)
            continue
        if cur is None:
            if raw.strip():
                raise CompileError(f"{path}: text before the first '===' layer header")
            continue
        cur.append(raw.rstrip("\n"))
    # Drop trailing blank rows per layer, then pad rows to the widest.
    for layer in layers:
        while layer and not layer[-1].strip():
            layer.pop()
    if not layers:
        raise CompileError(f"{path}: no layers")
    depth = max(len(l) for l in layers)
    width = max((len(r) for l in layers for r in l), default=0)
    grid = []  # grid[y][z][x]
    for layer in layers:
        rows = [r.ljust(width, ".") for r in layer] + ["." * width] * (depth - len(layer))
        grid.append(rows)
    return grid, width, len(layers), depth


class Built:
    def __init__(self):
        self.palette = []   # list of (name, props)
        self.index = {}
        self.blocks = []    # (x, y, z, state, nbt dict or None)

    def state(self, name, props):
        key = (name, tuple(sorted(props.items())))
        if key not in self.index:
            self.index[key] = len(self.palette)
            self.palette.append((name, props))
        return self.index[key]


def compile_structure(folder, spec, grid, w, h, d, out_nbt, namespace):
    palette = dict(DEFAULT_PALETTE)
    for ch, val in spec.get("palette", {}).items():
        palette[ch] = val["block"] if isinstance(val, dict) else val
    guardians = spec.get("guardians", {})
    signs = spec.get("signs", {})
    chests = spec.get("chests", {})
    for group in (guardians, signs, chests):
        for ch in group:
            if len(ch) != 1:
                raise CompileError(f"{folder}: marker {ch!r} must be one character")
            if ch in palette and ch not in (".", " "):
                raise CompileError(f"{folder}: marker {ch!r} is also in the palette")

    built = Built()
    markers = {"E": [], "H": []}
    guardian_cells, chest_cells = [], []
    passable = set()
    errors = []
    for y in range(h):
        for z in range(d):
            for x in range(w):
                ch = grid[y][z][x]
                nbt = None
                if ch in markers:
                    markers[ch].append((x, y, z))
                if ch in guardians:
                    guardian_cells.append((ch, (x, y, z)))
                    name, props = "minecraft:air", {}
                elif ch in signs:
                    s = signs[ch]
                    name, props = parse_block(s.get("block", "minecraft:dark_oak_wall_sign[facing=south]"))
                    nbt = sign_nbt(s.get("lines", []))
                elif ch in chests:
                    c = chests[ch]
                    name, props = parse_block(c.get("block", "minecraft:chest[facing=north]"))
                    nbt = {"id": t_str("minecraft:chest")}
                    if "loot_table" in c:
                        nbt["LootTable"] = t_str(c["loot_table"])
                    chest_cells.append((x, y, z))
                elif ch in palette:
                    name, props = parse_block(palette[ch])
                else:
                    errors.append(f"unknown character {ch!r} at x={x} y={y} z={z}")
                    continue
                if is_passable(name) or ch in guardians:
                    passable.add((x, y, z))
                if name != "minecraft:air":
                    built.blocks.append((x, y, z, built.state(name, props), nbt))
    if errors:
        raise CompileError(f"{folder}: " + "; ".join(errors[:10]))

    root = {
        "DataVersion": t_int(DATA_VERSION),
        "size": t_list(3, [t_int(w), t_int(h), t_int(d)]),
        "palette": t_list(10, [t_comp({"Name": t_str(n), **({"Properties": t_comp({k: t_str(v) for k, v in p.items()})} if p else {})})
                               for n, p in built.palette]),
        "blocks": t_list(10, [t_comp({"pos": t_list(3, [t_int(x), t_int(y), t_int(z)]), "state": t_int(s),
                                      **({"nbt": t_comp(n)} if n else {})})
                              for x, y, z, s, n in built.blocks]),
        "entities": t_list(10, []),
    }
    write_nbt(out_nbt, t_comp(root))
    return markers, guardian_cells, chest_cells, passable


def check_reachable(folder, start, targets, passable, w, h, d):
    seen = {start}
    q = deque([start])
    while q:
        x, y, z = q.popleft()
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            n = (x + dx, y + dy, z + dz)
            if n in passable and n not in seen:
                seen.add(n)
                q.append(n)
    unreachable = []
    for name, (x, y, z) in targets:
        near = [(x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)]
        if not any(n in seen for n in near) and (x, y, z) not in seen:
            unreachable.append(f"{name} at {x},{y},{z}")
    if unreachable:
        raise CompileError(f"{folder}: not reachable from the entry: {', '.join(unreachable)}")


def compile_dungeon(folder, out):
    spec = json.loads((folder / "dungeon.json").read_text(encoding="utf-8"))
    did = spec.get("id", folder.name)
    ns = spec.get("namespace", "incursions")
    grid, w, h, d = read_layout(folder / spec.get("layout", "layout.txt"))
    struct_path = f"dungeons/{did}"
    markers, guardian_cells, chest_cells, passable = compile_structure(
        folder, spec, grid, w, h, d, out / "data" / ns / "structure" / f"{struct_path}.nbt", ns)
    if len(markers["E"]) != 1 or len(markers["H"]) != 1:
        raise CompileError(f"{folder}: needs exactly one E (entry) and one H (heart); "
                           f"found {len(markers['E'])} E and {len(markers['H'])} H")
    entry, heart = markers["E"][0], markers["H"][0]
    ex, ey, ez = entry
    if ey == 0 or grid[ey - 1][ez][ex] in (".", " ") or (ey + 1 < h and (ex, ey + 1, ez) not in passable):
        raise CompileError(f"{folder}: entry needs a solid block below and air above")
    targets = [("heart", heart)] + [("chest", c) for c in chest_cells] + [(f"guardian {ch}", p) for ch, p in guardian_cells]
    check_reachable(folder, entry, targets, passable, w, h, d)

    guardians = spec.get("guardians", {})
    out_spec = {
        "name": spec.get("name", did),
        "structure": f"{ns}:{struct_path}",
        "entry": list(entry),
        "heart": list(heart),
        "guardians": [{"pos": list(p), "mob": guardians[ch]} for ch, p in guardian_cells],
        "rewards": spec.get("rewards", []),
    }
    for key in ("intro_title", "intro_subtitle", "completion_title"):
        if key in spec:
            out_spec[key] = spec[key]
    dst = out / "data" / ns / "incursions" / "dungeons" / f"{did}.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out_spec, indent=2) + "\n", encoding="utf-8")
    print(f"dungeon {ns}:{did}: {w}x{h}x{d}, {len(guardian_cells)} guardian(s), {len(chest_cells)} chest(s)")


def compile_bare_structure(folder, out):
    spec = json.loads((folder / "structure.json").read_text(encoding="utf-8"))
    sid = spec.get("id", folder.name)
    ns = spec.get("namespace", "incursions")
    grid, w, h, d = read_layout(folder / spec.get("layout", "layout.txt"))
    compile_structure(folder, spec, grid, w, h, d, out / "data" / ns / "structure" / f"{sid}.nbt", ns)
    print(f"structure {ns}:{sid}: {w}x{h}x{d}")


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("roots", nargs="+")
    args = ap.parse_args(argv)
    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    failures = []
    for root in map(Path, args.roots):
        if (root / "data").is_dir():
            for f in sorted((root / "data").rglob("*")):
                if f.is_file():
                    if f.suffix == ".json":
                        try:
                            json.loads(f.read_text(encoding="utf-8"))
                        except json.JSONDecodeError as e:
                            failures.append(f"{f}: invalid JSON: {e}")
                            continue
                    dst = out / f.relative_to(root)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(f, dst)
        for kind, fn, marker in (("dungeons", compile_dungeon, "dungeon.json"), ("structures", compile_bare_structure, "structure.json")):
            for folder in sorted((root / kind).glob("*")) if (root / kind).is_dir() else []:
                if (folder / marker).is_file():
                    try:
                        fn(folder, out)
                    except (CompileError, json.JSONDecodeError, KeyError, ValueError) as e:
                        failures.append(str(e) if isinstance(e, CompileError) else f"{folder}: {e!r}")
    if failures:
        for f in failures:
            print("ERROR:", f, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
