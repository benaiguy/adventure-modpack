#!/usr/bin/env python3
"""Compiles the story questline (spoilers/quests/*.toml) into FTB Quests files.

Usage:
  compile_quests.py            write pack/config/ftbquests/quests/ and update pack/index.toml
  compile_quests.py --check    fail if the generated files are out of date or the sources are invalid
  compile_quests.py --items    print every item id the quests use (one per line), for the server check
  compile_quests.py --summary  print the "Loaded ..." numbers FTB Quests should log for these files

Target: FTB Quests 2101.1.x (Minecraft 1.21.1). Text lives in lang/en_us.snbt, as that version
expects; object ids are derived from the source ids, so they stay stable between builds and
players' progress survives edits. Needs only the Python 3.11+ standard library.

Source format (one TOML file per chapter):

  [chapter]  id, title, subtitle (list), icon, order, hide_until_deps_complete (bool)
  [[quest]]  id (unique across all chapters), title, subtitle, icon, x, y, shape, size,
             deps (quest ids, any chapter), desc (text; one line per line, & colour codes)
  [[quest.task]]    item = "<id>" [count]  |  advancement = "<id>"  |  type = "checkmark";  title
  [[quest.reward]]  item = "<id>" [count]  |  xp = <n>  |  command = "/..."; title; team (bool)

Checks: unique ids, every dependency exists, no dependency cycles, item and advancement ids look
valid, and every incursions advancement used is defined in the mod or spoilers/data.
"""
import argparse
import hashlib
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "spoilers" / "quests"
PACK = ROOT / "pack"
OUT_REL = Path("config/ftbquests/quests")
OUT = PACK / OUT_REL
ADVANCEMENT_ROOTS = [
    ROOT / "mod/src/main/resources/data",
    ROOT / "spoilers/data",
]
FILE_VERSION = 13  # BaseQuestFile.VERSION in FTB Quests 2101.1.x
RL = re.compile(r"^[a-z0-9_.-]+:[a-z0-9_./-]+$")
SHAPES = {"", "circle", "square", "rsquare", "diamond", "pentagon", "hexagon", "octagon", "heart", "gear"}


class QuestError(Exception):
    pass


def oid(*parts: str) -> str:
    """Stable 16-hex-digit FTB Quests id for an object."""
    h = int.from_bytes(hashlib.sha256("/".join(parts).encode()).digest()[:8], "big") & 0x7FFFFFFFFFFFFFFF
    if h <= 1:
        h += 2
    return f"{h:016X}"


# --------------------------------------------------------------------------- SNBT

def snbt_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


class D(float):
    """A double (written with a d suffix)."""


class L(int):
    """A long (written with an L suffix)."""


def snbt(v, indent=0) -> str:
    pad = "\t" * indent
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, D):
        return f"{float(v)!r}d"
    if isinstance(v, L):
        return f"{int(v)}L"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, str):
        return snbt_str(v)
    if isinstance(v, list):
        if not v:
            return "[ ]"
        if all(isinstance(x, str) for x in v):
            return "[\n" + "".join(f"{pad}\t{snbt_str(x)}\n" for x in v) + f"{pad}]"
        return "[\n" + "".join(f"{pad}\t{snbt(x, indent + 1)}\n" for x in v) + f"{pad}]"
    if isinstance(v, dict):
        if not v:
            return "{ }"
        lines = [f"{pad}\t{k}: {snbt(v[k], indent + 1)}\n" for k in sorted(v)]
        return "{\n" + "".join(lines) + f"{pad}}}"
    raise TypeError(f"can't write {type(v)}")


# --------------------------------------------------------------------------- load + check

def load_chapters():
    chapters = []
    for path in sorted(SRC.glob("*.toml")):
        with path.open("rb") as f:
            data = tomllib.load(f)
        if "chapter" not in data:
            raise QuestError(f"{path.name}: missing [chapter]")
        data["_file"] = path.name
        chapters.append(data)
    if not chapters:
        raise QuestError(f"no chapters in {SRC}")
    return chapters


def defined_advancements():
    found = set()
    for root in ADVANCEMENT_ROOTS:
        for f in root.glob("*/advancement/**/*.json"):
            ns = f.relative_to(root).parts[0]
            rel = f.relative_to(root / ns / "advancement").with_suffix("")
            found.add(f"{ns}:{rel.as_posix()}")
    return found


def validate(chapters):
    errors = []
    quests = {}
    chapter_ids = set()
    for ch in chapters:
        c = ch["chapter"]
        where = ch["_file"]
        for key in ("id", "title"):
            if key not in c:
                errors.append(f"{where}: [chapter] needs {key}")
        if c.get("id") in chapter_ids:
            errors.append(f"{where}: duplicate chapter id {c.get('id')}")
        chapter_ids.add(c.get("id"))
        for q in ch.get("quest", []):
            qid = q.get("id")
            if not qid or not re.fullmatch(r"[a-z0-9_]+", qid):
                errors.append(f"{where}: quest id {qid!r} must be lower_snake_case")
                continue
            if qid in quests:
                errors.append(f"{where}: duplicate quest id {qid}")
            quests[qid] = (ch, q)
            if not q.get("title"):
                errors.append(f"{where}/{qid}: missing title")
            if q.get("shape", "") not in SHAPES:
                errors.append(f"{where}/{qid}: unknown shape {q.get('shape')}")
            if not q.get("task"):
                errors.append(f"{where}/{qid}: needs at least one task")
    advancements = defined_advancements()
    for qid, (ch, q) in quests.items():
        where = f"{ch['_file']}/{qid}"
        for dep in q.get("deps", []):
            if dep not in quests:
                errors.append(f"{where}: unknown dependency {dep}")
        for item in quest_items(q):
            if not RL.match(item):
                errors.append(f"{where}: bad item id {item!r}")
        for t in q.get("task", []):
            kinds = [k for k in ("item", "advancement") if k in t] + (["checkmark"] if t.get("type") == "checkmark" else [])
            if len(kinds) != 1:
                errors.append(f"{where}: each task needs exactly one of item, advancement, type = \"checkmark\"")
                continue
            if "advancement" in t:
                adv = t["advancement"]
                if not RL.match(adv):
                    errors.append(f"{where}: bad advancement id {adv!r}")
                elif adv.startswith("incursions:") and adv not in advancements:
                    errors.append(f"{where}: advancement {adv} isn't defined in the mod or spoilers/data")
        for r in q.get("reward", []):
            kinds = [k for k in ("item", "xp", "command") if k in r]
            if len(kinds) != 1:
                errors.append(f"{where}: each reward needs exactly one of item, xp, command")
            if "command" in r and not r["command"].startswith("/"):
                errors.append(f"{where}: commands start with /")
    # cycles
    state = {}

    def visit(qid, stack):
        if state.get(qid) == 1:
            errors.append("dependency cycle: " + " -> ".join(stack + [qid]))
            return
        if state.get(qid) == 2 or qid not in quests:
            return
        state[qid] = 1
        for dep in quests[qid][1].get("deps", []):
            visit(dep, stack + [qid])
        state[qid] = 2

    for qid in quests:
        visit(qid, [])
    if errors:
        raise QuestError("\n".join(errors))
    return quests


def quest_items(q):
    items = []
    if q.get("icon"):
        items.append(q["icon"])
    for t in q.get("task", []):
        if "item" in t:
            items.append(t["item"])
    for r in q.get("reward", []):
        if "item" in r:
            items.append(r["item"])
    return items


def all_items(chapters):
    items = set()
    for ch in chapters:
        if ch["chapter"].get("icon"):
            items.add(ch["chapter"]["icon"])
        for q in ch.get("quest", []):
            items.update(quest_items(q))
    return sorted(items)


# --------------------------------------------------------------------------- build

def item(id_, count=1):
    return {"id": id_, "count": count}


def desc_lines(text: str):
    lines = text.strip("\n").split("\n")
    return [ln.rstrip() for ln in lines]


def build(chapters):
    """Returns {relative path: text} for every generated file."""
    validate(chapters)
    files = {}
    lang = {"file.0000000000000001.title": "Adventure Pack"}

    data = {
        "version": FILE_VERSION,
        "default_reward_team": False,
        "default_consume_items": False,
        "default_autoclaim_rewards": "disabled",
        "default_quest_shape": "circle",
        "default_quest_disable_jei": False,
        "emergency_items_cooldown": 300,
        "drop_loot_crates": False,
        "disable_gui": False,
        "grid_scale": D(0.5),
        "pause_game": False,
        "lock_message": "",
        "detection_delay": 20,
        "show_lock_icons": True,
        "drop_book_on_death": False,
        "hide_excluded_quests": False,
        "fallback_locale": "en_us",
    }
    files["data.snbt"] = snbt(data) + "\n"
    files["chapter_groups.snbt"] = snbt({"chapter_groups": []}) + "\n"

    for ch in chapters:
        c = ch["chapter"]
        cid = oid("chapter", c["id"])
        lang[f"chapter.{cid}.title"] = c["title"]
        if c.get("subtitle"):
            lang[f"chapter.{cid}.chapter_subtitle"] = list(c["subtitle"])
        quests_nbt = []
        for q in ch.get("quest", []):
            qid = oid("quest", q["id"])
            lang[f"quest.{qid}.title"] = q["title"]
            if q.get("subtitle"):
                lang[f"quest.{qid}.quest_subtitle"] = q["subtitle"]
            if q.get("desc"):
                lang[f"quest.{qid}.quest_desc"] = desc_lines(q["desc"])
            tasks = []
            for i, t in enumerate(q.get("task", [])):
                tid = oid("task", q["id"], str(i))
                nbt = {"id": tid}
                if "item" in t:
                    nbt.update(type="item", item=item(t["item"]), count=L(t.get("count", 1)))
                elif "advancement" in t:
                    nbt.update(type="advancement", advancement=t["advancement"], criterion="")
                else:
                    nbt.update(type="checkmark")
                if t.get("title"):
                    lang[f"task.{tid}.title"] = t["title"]
                tasks.append(nbt)
            rewards = []
            for i, r in enumerate(q.get("reward", [])):
                rid = oid("reward", q["id"], str(i))
                nbt = {"id": rid}
                if "item" in r:
                    nbt.update(type="item", item=item(r["item"]), count=int(r.get("count", 1)))
                elif "xp" in r:
                    nbt.update(type="xp", xp=int(r["xp"]))
                else:
                    nbt.update(type="command", command=r["command"], permission_level=2)
                if "team" in r:
                    nbt["team_reward"] = bool(r["team"])
                if r.get("title"):
                    lang[f"reward.{rid}.title"] = r["title"]
                rewards.append(nbt)
            qn = {
                "id": qid,
                "x": D(q.get("x", 0.0)),
                "y": D(q.get("y", 0.0)),
                "tasks": tasks,
                "rewards": rewards,
            }
            if q.get("deps"):
                qn["dependencies"] = [oid("quest", d) for d in q["deps"]]
            if q.get("icon"):
                qn["icon"] = item(q["icon"])
            if q.get("shape"):
                qn["shape"] = q["shape"]
            if q.get("size"):
                qn["size"] = D(q["size"])
            quests_nbt.append(qn)
        chapter_nbt = {
            "id": cid,
            "group": "",
            "filename": c["id"],
            "order_index": int(c.get("order", 0)),
            "default_hide_dependency_lines": False,
            "default_quest_shape": "",
            "hide_quest_until_deps_complete": bool(c.get("hide_until_deps_complete", False)),
            "quest_links": [],
            "quests": quests_nbt,
        }
        if c.get("icon"):
            chapter_nbt["icon"] = item(c["icon"])
        files[f"chapters/{c['id']}.snbt"] = snbt(chapter_nbt) + "\n"

    files["lang/en_us.snbt"] = snbt(lang) + "\n"
    return files


def summary(chapters):
    n_quests = sum(len(ch.get("quest", [])) for ch in chapters)
    # FTB Quests counts its built-in default group too.
    return f"Loaded 1 chapter groups, {len(chapters)} chapters, {n_quests} quests, 0 reward tables"


# --------------------------------------------------------------------------- packwiz index

def update_index(rel_paths):
    """Adds/updates pack/index.toml entries for files under pack/, drops stale quest entries, and
    refreshes the index hash in pack/pack.toml (what packwiz refresh would do for these files)."""
    index = PACK / "index.toml"
    text = index.read_text()
    head, *blocks = text.split("[[files]]")
    prefix = OUT_REL.as_posix() + "/"
    entries = {}
    for b in blocks:
        m = re.search(r'file = "([^"]+)"', b)
        if not m:
            continue
        if m.group(1).startswith(prefix):
            continue
        entries[m.group(1)] = "[[files]]" + b.rstrip("\n") + "\n"
    for rel in rel_paths:
        sha = hashlib.sha256((PACK / rel).read_bytes()).hexdigest()
        entries[rel] = f'[[files]]\nfile = "{rel}"\nhash = "{sha}"\n'
    ordered = [entries[k] for k in sorted(entries)]
    new = head.rstrip("\n") + "\n\n" + "\n".join(ordered)
    if new != text:
        index.write_text(new)
    idx_sha = hashlib.sha256(index.read_bytes()).hexdigest()
    pt = PACK / "pack.toml"
    ptext = pt.read_text()
    pnew = re.sub(r'(\[index\][^\[]*?hash = ")[0-9a-f]+(")', lambda m: m.group(1) + idx_sha + m.group(2), ptext, count=1)
    if pnew != ptext:
        pt.write_text(pnew)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--items", action="store_true")
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()
    try:
        chapters = load_chapters()
        files = build(chapters)
    except QuestError as e:
        print(f"Quest errors:\n{e}", file=sys.stderr)
        return 1
    if args.items:
        print("\n".join(all_items(chapters)))
        return 0
    if args.summary:
        print(summary(chapters))
        return 0
    if args.check:
        stale = []
        for rel, content in files.items():
            p = OUT / rel
            if not p.exists() or p.read_text() != content:
                stale.append(rel)
        existing = {p.relative_to(OUT).as_posix() for p in OUT.rglob("*") if p.is_file()} if OUT.exists() else set()
        extra = sorted(existing - set(files))
        index = (PACK / "index.toml").read_text()
        unindexed = [rel for rel in files if f'file = "{(OUT_REL / rel).as_posix()}"' not in index]
        for rel in files:
            p = OUT / rel
            if p.exists():
                sha = hashlib.sha256(p.read_bytes()).hexdigest()
                if f'file = "{(OUT_REL / rel).as_posix()}"\nhash = "{sha}"' not in index:
                    unindexed.append(rel)
        if stale or extra or unindexed:
            print("Quest files are out of date. Run: python3 tools/compile_quests.py", file=sys.stderr)
            for rel in stale:
                print(f"  stale: {rel}", file=sys.stderr)
            for rel in extra:
                print(f"  not generated (delete it): {rel}", file=sys.stderr)
            for rel in sorted(set(unindexed)):
                print(f"  missing/stale in pack/index.toml: {rel}", file=sys.stderr)
            return 1
        print(f"Quest files up to date. {summary(chapters)}")
        return 0
    if OUT.exists():
        for p in OUT.rglob("*.snbt"):
            if p.relative_to(OUT).as_posix() not in files:
                p.unlink()
    for rel, content in files.items():
        p = OUT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)
    update_index([(OUT_REL / rel).as_posix() for rel in files])
    print(f"Wrote {len(files)} files to {OUT.relative_to(ROOT)}. {summary(chapters)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
