#!/usr/bin/env bash
# Puts the built Incursions jar (mod/build/libs/) into the pack and updates packwiz's index hashes.
#
#   update-mod-jar.sh           copy the jar into pack/mods/ and refresh pack/index.toml + pack/pack.toml
#   update-mod-jar.sh --check   warn if the jar in pack/mods/ differs from the one just built
#
# Only run the copy after the "Server boot test" Action passed for this build (GameTests + full-pack
# self-test). The jar is stored in the repo because it isn't on Modrinth/CurseForge; packwiz-installer
# downloads it from this repo like any other pack file, on clients and the server.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
built="$(ls "$ROOT"/mod/build/libs/incursions-*.jar 2>/dev/null | grep -v -- '-sources' | head -1 || true)"
[[ -n "$built" ]] || { echo "No built jar in mod/build/libs (run ./gradlew build in mod/)"; exit 1; }

if [[ "${1:-}" == "--check" ]]; then
  current="$(ls "$ROOT"/pack/mods/incursions-*.jar 2>/dev/null | head -1 || true)"
  if [[ -z "$current" ]]; then
    echo "No Incursions jar in the pack yet."
  elif cmp -s "$built" "$current"; then
    echo "pack/mods/$(basename "$current") matches this build."
  else
    echo "::warning::pack/mods/$(basename "$current") differs from this build. After tests pass, run scripts/update-mod-jar.sh with the CI-built jar and commit."
  fi
  exit 0
fi

rm -f "$ROOT"/pack/mods/incursions-*.jar
cp "$built" "$ROOT/pack/mods/"
python3 - "$ROOT/pack" "mods/$(basename "$built")" <<'PY'
import hashlib, re, sys
from pathlib import Path
pack, rel = Path(sys.argv[1]), sys.argv[2]
index = pack / "index.toml"
text = index.read_text()
head, *blocks = text.split("[[files]]")
entries = []
for b in blocks:
    m = re.search(r'file = "([^"]+)"', b)
    if m and re.fullmatch(r"mods/incursions-[^/]*\.jar", m.group(1)):
        continue
    entries.append((m.group(1) if m else "", "[[files]]" + b.rstrip("\n") + "\n"))
sha = hashlib.sha256((pack / rel).read_bytes()).hexdigest()
entries.append((rel, f'[[files]]\nfile = "{rel}"\nhash = "{sha}"\n'))
entries.sort(key=lambda e: e[0])
index.write_text(head.rstrip("\n") + "\n\n" + "\n".join(e[1] for e in entries))
idx_sha = hashlib.sha256(index.read_bytes()).hexdigest()
pt = pack / "pack.toml"
pt.write_text(re.sub(r'(\[index\][^\[]*?hash = ")[0-9a-f]+(")', lambda m: m.group(1) + idx_sha + m.group(2), pt.read_text(), count=1))
print(f"{rel} sha256 {sha}; index sha256 {idx_sha}")
PY
