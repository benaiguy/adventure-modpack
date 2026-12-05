#!/usr/bin/env bash
# Resolves every entry in mods.txt into packwiz metadata under pack/.
# Needs: packwiz on PATH, network access to Modrinth and CurseForge.
# Writes a report to build-report.md. Exits non-zero if any mod failed.
set -uo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PACK="$ROOT/pack"
MC_VERSION="1.21.1"
REPORT="$ROOT/build-report.md"
# Entries from mods.txt that already resolved, so reruns skip them.
RESOLVED="$ROOT/resolved.txt"
touch "$RESOLVED"

mkdir -p "$PACK"
cd "$PACK"

if [[ ! -f pack.toml ]]; then
  packwiz init \
    --name "Adventure Pack" \
    --author "Ben" \
    --version "0.1.0" \
    --mc-version "$MC_VERSION" \
    --modloader neoforge \
    --neoforge-latest
fi

# Wanted slugs, in order.
mapfile -t ENTRIES < <(sed -e 's/#.*//' -e 's/[[:space:]]//g' "$ROOT/mods.txt" | grep -v '^$')

ok=(); failed=()

for entry in "${ENTRIES[@]}"; do
  source="both"; slug="$entry"
  case "$entry" in
    mr:*) source="mr"; slug="${entry#mr:}" ;;
    cf:*) source="cf"; slug="${entry#cf:}" ;;
  esac

  if grep -qxF "$entry" "$RESOLVED"; then
    ok+=("$slug (already in pack)"); continue
  fi

  added=""
  if [[ "$source" != "cf" ]]; then
    if packwiz modrinth add "$slug" -y </dev/null; then added="Modrinth"; fi
  fi
  if [[ -z "$added" && "$source" != "mr" ]]; then
    if packwiz curseforge add "$slug" -y </dev/null; then added="CurseForge"; fi
  fi

  if [[ -n "$added" ]]; then
    ok+=("$slug ($added)"); echo "$entry" >> "$RESOLVED"
  else
    failed+=("$slug")
  fi
done

packwiz refresh

{
  echo "# Build report"
  echo
  echo "Minecraft $MC_VERSION, $(grep -E '^neoforge' pack.toml || echo 'neoforge ?')"
  echo
  echo "## Added or present (${#ok[@]})"
  for m in "${ok[@]}"; do echo "- $m"; done
  echo
  echo "## Failed (${#failed[@]})"
  for m in "${failed[@]}"; do echo "- $m"; done
  echo
  echo "## Resolved files (check names match what was intended)"
  for f in mods/*.pw.toml; do
    [[ -e "$f" ]] || continue
    name="$(sed -n 's/^name *= *"\(.*\)"/\1/p' "$f")"
    file="$(sed -n 's/^filename *= *"\(.*\)"/\1/p' "$f")"
    side="$(sed -n 's/^side *= *"\(.*\)"/\1/p' "$f")"
    echo "- $(basename "$f" .pw.toml): $name, $file, side=$side"
  done
} > "$REPORT"

cat "$REPORT"
[[ ${#failed[@]} -eq 0 ]]
