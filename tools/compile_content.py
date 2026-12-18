#!/usr/bin/env python3
"""Compiles Incursions content from readable text into a datapack tree.

Usage: compile_content.py --out DIR ROOT [ROOT ...]

Each ROOT may contain:
  data/...                     copied verbatim (raids, loot tables, anything datapack-shaped)
  dungeons/<folder>/dungeon.json   a dungeon: layout text -> structure .nbt + dungeon JSON
  dungeons/<folder>/build.py   a dungeon written with tools/dungeonkit.py (rooms, decoration, mechanics)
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
PASSABLE_BLOCKS = {"minecraft:air", "minecraft:cave_air", "minecraft:light", "minecraft:cobweb", "minecraft:water"}
PASSABLE_SUFFIXES = ("_carpet", "_wall_sign", "_sign", "_button", "_pressure_plate", "torch", "_banner",
                     "lantern", "_rail", "rail", "candle", "_door", "ladder", "vine", "scaffolding", "chain", "lever",
                     "skull", "end_rod", "sweet_berry_bush", "short_grass", "fern", "_sapling", "flower",
                     "hanging_roots", "glow_lichen", "sculk_vein", "crimson_roots", "warped_roots", "dead_bush",
                     "_mushroom", "seagrass", "kelp", "kelp_plant", "_coral", "_coral_fan", "tall_grass",
                     "spore_blossom", "pink_petals", "sugar_cane", "nether_sprouts", "torchflower", "_tulip")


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


def is_climbable(block_name):
    return "ladder" in block_name or "vine" in block_name or block_name.endswith("scaffolding")


def is_passable(block_name):
    return block_name in PASSABLE_BLOCKS or block_name.endswith(PASSABLE_SUFFIXES) or is_climbable(block_name)


def text_json(line):
    return json.dumps({"text": line})


def sign_nbt(lines, block_entity="minecraft:sign"):
    lines = (list(lines) + ["", "", "", ""])[:4]
    face = lambda ls: t_comp({
        "messages": t_list(8, [t_str(text_json(l)) for l in ls]),
        "color": t_str("black"),
        "has_glowing_text": t_byte(0),
    })
    return {"id": t_str(block_entity), "is_waxed": t_byte(1),
            "front_text": face(lines), "back_text": face(["", "", "", ""])}


def lectern_nbt(book):
    """A lectern holding a written book (1.21 item components; pages are JSON text components)."""
    pages = [t_str(text_json(pg)) for pg in book["pages"]]
    content = {"title": t_str(book["title"][:32]), "author": t_str(book.get("author", "")), "pages": t_list(8, pages),
               "resolved": t_byte(1)}
    item = {"id": t_str("minecraft:written_book"), "count": t_int(1),
            "components": t_comp({"minecraft:written_book_content": t_comp(content)})}
    return {"id": t_str("minecraft:lectern"), "Book": t_comp(item), "Page": t_int(0)}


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


def check_walkable(folder, start, targets, passable, climb, water):
    """Reachability for a player, not a ghost: walk, step or jump up one block, fall, climb ladders and vines,
    swim, and jump gaps of up to three blocks. Catches ledges and lofts that the air flood above calls
    reachable but nobody can get onto without an ender pearl."""
    def up(c, n=1):
        return (c[0], c[1] + n, c[2])

    def fits(c):                   # a player can be here: two cells of room, or one if swimming
        return c in passable and (up(c) in passable or c in water)

    def held(c):                   # standing, climbing or swimming here, not falling
        return (c[0], c[1] - 1, c[2]) not in passable or c in climb or c in water or (c[0], c[1] - 1, c[2]) in water

    def land(c):
        while not held(c):
            c = (c[0], c[1] - 1, c[2])
        return c

    s0 = land(start)
    seen = {s0}
    q = deque([s0])
    while q:
        c = q.popleft()
        nxt = []
        if c in climb or c in water:
            if fits(up(c)):
                nxt.append(up(c))
            if (c[0], c[1] - 1, c[2]) in passable:
                nxt.append((c[0], c[1] - 1, c[2]))
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + dx, c[1], c[2] + dz)
            if fits(n):
                nxt.append(land(n))
            if up(c, 2) in passable and fits(up(n)):          # step or jump up one block
                nxt.append(land(up(n)))
        # Running jumps off an edge: about three blocks of gap (two and a half landing a block higher), any direction.
        standing = (c[0], c[1] - 1, c[2]) not in passable
        if standing and up(c, 2) in passable and any(fits(e) and not held(e) for e in
                                                     ((c[0] + 1, c[1], c[2]), (c[0] - 1, c[1], c[2]), (c[0], c[1], c[2] + 1), (c[0], c[1], c[2] - 1))):
            for dx in range(-4, 5):
                for dz in range(-4, 5):
                    gap = (max(abs(dx) - 1, 0) ** 2 + max(abs(dz) - 1, 0) ** 2) ** 0.5
                    for dy in (-2, -1, 0, 1):
                        far = (c[0] + dx, c[1] + dy, c[2] + dz)
                        if gap <= (2.5 if dy > 0 else 3.3) and fits(far) and held(far) and \
                                (c[0] + dx, c[1] + dy - 1, c[2] + dz) not in passable:
                            nxt.append(far)
        for n in nxt:
            if n not in seen:
                seen.add(n)
                q.append(n)
    zone = seen | {up(c) for c in seen}
    stuck = []
    for name, (x, y, z) in targets:
        near = [(x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1), (x, y, z)]
        if not any(n in zone for n in near):
            stuck.append(f"{name} at {x},{y},{z}")
    if stuck:
        raise CompileError(f"{folder}: a player can't walk, jump, climb or swim to: {', '.join(stuck)}")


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


# --------------------------------------------------------------------------- dungeonkit builds

def state_json(block):
    name, props = parse_block(block)
    return {"Name": name, **({"Properties": props} if props else {})}


def load_build(folder):
    """Runs <folder>/build.py and returns its dungeonkit.Dungeon."""
    import importlib.util
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import dungeonkit
    spec = importlib.util.spec_from_file_location(f"dungeon_build_{folder.name}", folder / "build.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build(dungeonkit)


def json_nbt(v):
    """Plain JSON to NBT (strings, ints, bools as bytes, lists of one kind, objects): enough for item
    components such as {"minecraft:can_place_on": {"blocks": "minecraft:campfire"}}."""
    if isinstance(v, bool):
        return t_byte(1 if v else 0)
    if isinstance(v, int):
        return t_int(v)
    if isinstance(v, str):
        return t_str(v)
    if isinstance(v, dict):
        return t_comp({k: json_nbt(x) for k, x in v.items()})
    if isinstance(v, list):
        items = [json_nbt(x) for x in v]
        return t_list(items[0].tid if items else 0, items)
    raise CompileError(f"can't write {v!r} as NBT")


def item_nbt(slot, item):
    tag = {"Slot": t_byte(slot), "id": t_str(item["id"]), "count": t_int(item.get("count", 1))}
    if item.get("components"):
        tag["components"] = json_nbt(item["components"])
    return t_comp(tag)


def spawner_nbt(sp):
    return {"id": t_str("minecraft:mob_spawner"),
            "SpawnData": t_comp({"entity": t_comp({"id": t_str(sp["entity"])})}),
            "Delay": t_int(40), "MinSpawnDelay": t_int(sp["min_delay"]), "MaxSpawnDelay": t_int(sp["max_delay"]),
            "SpawnCount": t_int(sp["count"]), "MaxNearbyEntities": t_int(sp["max_nearby"]),
            "RequiredPlayerRange": t_int(sp["range"]), "SpawnRange": t_int(3)}


def fix_states(obj):
    """Turns every {"pos", "open": "<block string>"} cell inside actions into the game's block state JSON."""
    if isinstance(obj, dict):
        out = {k: fix_states(v) for k, v in obj.items()}
        if "pos" in out and isinstance(out.get("open"), str):
            out["open"] = state_json(out["open"])
        return out
    if isinstance(obj, list):
        return [fix_states(x) for x in obj]
    return obj


def action_cells(obj, found):
    """Collects (pos, block) of every cell any action places, anywhere in a dungeon's mechanics."""
    if isinstance(obj, dict):
        if obj.get("type") in ("place", "cycle"):
            for c in obj.get("cells", []):
                found.append((tuple(c["pos"]), c["open"]))
        for v in obj.values():
            action_cells(v, found)
    elif isinstance(obj, list):
        for v in obj:
            action_cells(v, found)
    return found


def compile_built_dungeon(folder, out, d=None):
    d = d or load_build(folder)
    d.finish()
    problems = d.lint()
    if problems:
        raise CompileError(f"{folder}: {len(problems)} build problem(s):\n  " + "\n  ".join(problems[:40]))
    did = d.spec.get("id", folder.name)
    ns = d.spec.get("namespace", "incursions")
    if d.entry is None or d.heart is None:
        raise CompileError(f"{folder}: build needs an entry and a heart")
    positions = list(d.blocks)
    minx = min(p[0] for p in positions); miny = min(p[1] for p in positions); minz = min(p[2] for p in positions)
    if (minx, miny, minz) != (0, 0, 0) and min(minx, miny, minz) < 0:
        raise CompileError(f"{folder}: blocks below 0 (min {minx},{miny},{minz})")
    w = max(p[0] for p in positions) + 1
    h = max(p[1] for p in positions) + 1
    dd = max(p[2] for p in positions) + 1

    built = Built()
    passable = set()
    chest_cells = []
    gate_open = {}
    for g in d.gates:
        for c in g["cells"]:
            gate_open[tuple(c["pos"])] = c["open"]
    # Cells an action can clear (a trap door, a drained pool) and breakable walls count as open too.
    for pos, blk in action_cells([d.gates, d.sequences, d.encounters], []):
        if is_passable(parse_block(blk)[0]) and pos not in gate_open:
            gate_open[pos] = blk
    for b in d.breakables:
        for c in b["cells"]:
            gate_open[tuple(c)] = "minecraft:air"
    seal_cells = {tuple(c) for e in d.encounters for c in e["seal"]}
    climb, water = set(), set()
    for x in range(w):
        for y in range(h):
            for z in range(dd):
                p = (x, y, z)
                block = d.blocks.get(p, "minecraft:air")
                name, props = parse_block(block)
                nbt = None
                extra = d.nbt.get(p)
                if extra and extra[0] == "sign":
                    nbt = sign_nbt(extra[1])
                elif extra and extra[0] == "hanging_sign":
                    nbt = sign_nbt(extra[1], "minecraft:hanging_sign")
                elif extra and extra[0] == "lectern":
                    nbt = lectern_nbt(extra[1])
                elif extra and extra[0] == "spawner":
                    nbt = spawner_nbt(extra[1])
                elif extra and extra[0] == "chest":
                    nbt = {"id": t_str("minecraft:chest")}
                    if "loot_table" in extra[1]:
                        nbt["LootTable"] = t_str(extra[1]["loot_table"])
                    if "items" in extra[1]:
                        nbt["Items"] = t_list(10, [item_nbt(i["slot"], i) for i in extra[1]["items"]])
                    chest_cells.append(p)
                # Movement check: gates count as open, locks and seals as passable.
                check_name = parse_block(gate_open[p])[0] if p in gate_open else name
                low_snow = check_name == "minecraft:snow" and p not in gate_open and int(props.get("layers", "1")) <= 4
                if is_passable(check_name) or low_snow or check_name == "incursions:rift_lock" or p in seal_cells:
                    passable.add(p)
                if is_climbable(check_name) or is_climbable(name):
                    climb.add(p)
                if check_name == "minecraft:water" or name == "minecraft:water" or props.get("waterlogged") == "true":
                    water.add(p)
                if name != "minecraft:air":
                    built.blocks.append((x, y, z, built.state(name, props), nbt))
    root = {
        "DataVersion": t_int(DATA_VERSION),
        "size": t_list(3, [t_int(w), t_int(h), t_int(dd)]),
        "palette": t_list(10, [t_comp({"Name": t_str(n), **({"Properties": t_comp({k: t_str(v) for k, v in pr.items()})} if pr else {})})
                               for n, pr in built.palette]),
        "blocks": t_list(10, [t_comp({"pos": t_list(3, [t_int(x), t_int(y), t_int(z)]), "state": t_int(s),
                                      **({"nbt": t_comp(n)} if n else {})})
                              for x, y, z, s, n in built.blocks]),
        "entities": t_list(10, []),
    }
    struct_path = f"dungeons/{did}"
    write_nbt(out / "data" / ns / "structure" / f"{struct_path}.nbt", t_comp(root))

    ex, ey, ez = d.entry
    if d.blocks.get((ex, ey - 1, ez), "minecraft:air") == "minecraft:air" or (ex, ey + 1, ez) not in passable:
        raise CompileError(f"{folder}: entry needs a solid block below and air above")
    passable.add(d.entry)
    targets = [("heart", d.heart)] + [("chest", c) for c in chest_cells]
    targets += [(f"guardian at {p}", p) for p, _ in d.guardians]
    for e in d.encounters:
        for wave in e["waves"]:
            targets += [(f"encounter {e['id']} spawn", tuple(s["pos"])) for s in wave]
    for g in d.gates:
        for b in g["when"].get("blocks", []):
            if b["block"].endswith(("lever", "_button")):
                targets.append((f"gate {g['id']} {b['block'].split(':')[1]}", tuple(b["pos"])))
    targets += [(f"spawner ({e})", p) for p, e in d.spawners]
    for sc in d.secrets:
        lo, hi = sc["min"], sc["max"]
        targets.append((f"secret {sc['id']}", ((lo[0] + hi[0]) // 2, min(lo[1], hi[1]), (lo[2] + hi[2]) // 2)))
    check_reachable(folder, d.entry, targets, passable, w, h, dd)
    check_walkable(folder, d.entry, targets, passable, climb, water)

    def mob_json(m):
        return dict(m)

    out_spec = {
        "name": d.name,
        "structure": f"{ns}:{struct_path}",
        "entry": list(d.entry),
        "heart": list(d.heart),
        "guardians": [{"pos": list(p), "mob": mob_json(m)} for p, m in d.guardians],
        "rewards": d.spec.get("rewards", []),
        "encounters": fix_states([{**e, "seal_block": state_json(e["seal_block"])} for e in d.encounters]),
        "gates": fix_states(d.gates),
    }
    if d.sequences:
        out_spec["sequences"] = fix_states(d.sequences)
    if d.breakables:
        out_spec["breakables"] = d.breakables
    if d.secrets:
        out_spec["secrets"] = d.secrets
    for key in ("intro_title", "intro_subtitle", "completion_title", "random_weight", "min_tier", "size"):
        if key in d.spec:
            out_spec[key] = d.spec[key]
    dst = out / "data" / ns / "incursions" / "dungeons" / f"{did}.json"
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_text(json.dumps(out_spec, indent=2) + "\n", encoding="utf-8")
    n_spawns = sum(len(w_) for e in d.encounters for w_ in e["waves"])
    print(f"dungeon {ns}:{did}: {w}x{h}x{dd}, {len(d.encounters)} encounter(s) ({n_spawns} spawn point(s)), "
          f"{len(d.gates)} gate(s), {len(chest_cells)} chest(s)"
          + (f", {len(d.sequences)} sequence(s), {len(d.spawners)} spawner(s), {len(d.secrets)} secret(s)"
             if d.sequences or d.spawners or d.secrets else ""))
    return d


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
                if kind == "dungeons" and (folder / "build.py").is_file():
                    try:
                        compile_built_dungeon(folder, out)
                    except (CompileError, KeyError, ValueError) as e:
                        failures.append(str(e) if isinstance(e, CompileError) else f"{folder}: {e!r}")
                    continue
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
