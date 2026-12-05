#!/usr/bin/env python3
"""Checks the dependency rules NeoForge enforces at load time, without launching the game.

Usage: check-mod-deps.py <side> <mods-dir> [<mods-dir> ...]
  side: client or server (decides which dependency sides apply)

Reads META-INF/neoforge.mods.toml from every jar (and the jars nested in META-INF/jarjar), works
out which version of each mod id would load, then checks every declared dependency:
  required    must be present and in range
  optional    if present, must be in range
  incompatible  must not be present in range
  discouraged   warning only
This is the check that crashed the client on 2026-12-05 (the server boot test never loads
client-only mods, so it could not catch it). Exits 1 on any error.
"""
import io
import re
import sys
import tomllib
import zipfile
from pathlib import Path

ALWAYS_PRESENT = {"minecraft", "neoforge", "forge", "java", "javafml", "lowcodefml", "mixinextras"}


# --- Maven ComparableVersion (simplified but faithful for common cases) ---------------------------
QUALIFIERS = {"alpha": 0, "a": 0, "beta": 1, "b": 1, "milestone": 2, "m": 2, "rc": 3, "cr": 3,
              "snapshot": 4, "": 5, "ga": 5, "final": 5, "release": 5, "sp": 6}


def _tokens(v: str):
    v = v.lower()
    out = []
    for part in re.findall(r"\d+|[a-z]+", v):
        out.append(int(part) if part.isdigit() else part)
    while out and out[-1] == 0:
        out.pop()
    return out


def _key(tok):
    # numbers sort above qualifiers; known qualifiers by rank; unknown strings after release.
    if isinstance(tok, int):
        return (2, tok, "")
    if tok in QUALIFIERS:
        return (0 if QUALIFIERS[tok] < 5 else 1, QUALIFIERS[tok], "")
    return (1, 7, tok)


def vcmp(a: str, b: str) -> int:
    ta, tb = _tokens(a), _tokens(b)
    for i in range(max(len(ta), len(tb))):
        ka = _key(ta[i]) if i < len(ta) else (1, 5, "")
        kb = _key(tb[i]) if i < len(tb) else (1, 5, "")
        if ka != kb:
            return -1 if ka < kb else 1
    return 0


def in_range(version: str, spec: str) -> bool:
    spec = (spec or "").strip()
    if spec in ("", "*"):
        return True
    # Union of ranges: [1,2),[3,4)
    ranges = re.findall(r"[\[(][^\])]*[\])]", spec)
    if not ranges:
        return vcmp(version, spec) >= 0  # a bare version means "at least"
    for r in ranges:
        lo_inc, hi_inc = r[0] == "[", r[-1] == "]"
        body = r[1:-1]
        if "," not in body:
            if vcmp(version, body.strip()) == 0:
                return True
            continue
        lo, hi = (s.strip() for s in body.split(",", 1))
        ok = True
        if lo:
            c = vcmp(version, lo)
            ok &= c > 0 or (lo_inc and c == 0)
        if hi:
            c = vcmp(version, hi)
            ok &= c < 0 or (hi_inc and c == 0)
        if ok:
            return True
    return False


# --- Jar reading --------------------------------------------------------------------------------
def manifest_version(zf: zipfile.ZipFile) -> str:
    try:
        text = zf.read("META-INF/MANIFEST.MF").decode("utf-8", "replace")
    except KeyError:
        return "0"
    m = re.search(r"^Implementation-Version:\s*(\S+)", text, re.M)
    return m.group(1) if m else "0"


def read_jar(data: bytes, label: str, nested: bool, found: list):
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        print(f"WARN: {label} is not a valid jar")
        return
    with zf:
        names = set(zf.namelist())
        for meta in ("META-INF/neoforge.mods.toml",):
            if meta not in names:
                continue
            try:
                toml = tomllib.loads(zf.read(meta).decode("utf-8", "replace"))
            except tomllib.TOMLDecodeError as e:
                print(f"WARN: {label}: cannot parse {meta}: {e}")
                continue
            jar_version = manifest_version(zf)
            deps = toml.get("dependencies", {})
            for mod in toml.get("mods", []):
                mod_id = mod.get("modId")
                if not mod_id:
                    continue
                ver = str(mod.get("version", "0"))
                if "${file.jarVersion}" in ver:
                    ver = ver.replace("${file.jarVersion}", jar_version)
                found.append({"id": mod_id, "version": ver, "file": label, "nested": nested,
                              "deps": deps.get(mod_id, [])})
        for n in names:
            if n.startswith("META-INF/jarjar/") and n.endswith(".jar"):
                read_jar(zf.read(n), f"{label}!/{n}", True, found)


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ("client", "server"):
        print(__doc__)
        sys.exit(2)
    side = sys.argv[1].upper()
    jars = sorted(p for d in sys.argv[2:] for p in Path(d).glob("*.jar"))
    found = []
    for jar in jars:
        read_jar(jar.read_bytes(), jar.name, False, found)

    # Which copy of each mod id loads: a top-level jar wins over nested ones; among nested
    # copies NeoForge's JarJar picks the highest version.
    chosen = {}
    for m in found:
        cur = chosen.get(m["id"])
        if cur is None:
            chosen[m["id"]] = m
        elif cur["nested"] and not m["nested"]:
            chosen[m["id"]] = m
        elif cur["nested"] == m["nested"] and vcmp(m["version"], cur["version"]) > 0:
            chosen[m["id"]] = m

    errors, warnings = [], []
    for m in chosen.values():
        for d in m["deps"]:
            dep = d.get("modId")
            if not dep or dep in ALWAYS_PRESENT:
                continue
            dside = str(d.get("side", "BOTH")).upper()
            if dside not in ("BOTH", side):
                continue
            dtype = str(d.get("type", "")).lower()
            if not dtype:
                dtype = "required" if d.get("mandatory", False) else "optional"
            rng = str(d.get("versionRange", ""))
            have = chosen.get(dep)
            where = f"{m['id']} {m['version']} ({m['file']})"
            if dtype == "required":
                if have is None:
                    errors.append(f"{where} needs {dep} {rng}, which is missing")
                elif not in_range(have["version"], rng):
                    errors.append(f"{where} needs {dep} {rng}, but {dep} is {have['version']} ({have['file']})")
            elif dtype == "optional":
                if have is not None and not in_range(have["version"], rng):
                    errors.append(f"{where} only supports {dep} {rng}, but {dep} is {have['version']} ({have['file']})")
            elif dtype == "incompatible":
                if have is not None and in_range(have["version"], rng):
                    reason = d.get("reason", "")
                    errors.append(f"{where} is incompatible with {dep} {rng}, and {dep} is {have['version']} ({have['file']}) {reason}".rstrip())
            elif dtype == "discouraged":
                if have is not None and in_range(have["version"], rng):
                    warnings.append(f"{where} discourages {dep} {rng}; {dep} is {have['version']}")

    print(f"Checked {len(jars)} jars, {len(chosen)} mod ids, side {side.lower()}")
    for w in warnings:
        print(f"WARN: {w}")
    for e in errors:
        print(f"::error::{e}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
