#!/usr/bin/env bash
# Builds prism/AdventurePack.zip: a Prism Launcher instance that runs
# packwiz-installer before every launch, so players always get the latest pack.
# Usage: build-prism-instance.sh <owner/repo> [branch]
set -euo pipefail

REPO="$1"
BRANCH="${2:-main}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PACK_URL="https://raw.githubusercontent.com/$REPO/$BRANCH/pack/pack.toml"
BOOTSTRAP_URL="https://github.com/packwiz/packwiz-installer-bootstrap/releases/latest/download/packwiz-installer-bootstrap.jar"

NEOFORGE="$(sed -n 's/^neoforge *= *"\(.*\)"/\1/p' "$ROOT/pack/pack.toml")"
MC="$(sed -n 's/^minecraft *= *"\(.*\)"/\1/p' "$ROOT/pack/pack.toml")"
[[ -n "$NEOFORGE" && -n "$MC" ]] || { echo "pack.toml missing versions" >&2; exit 1; }

WORK="$(mktemp -d)"
INST="$WORK/AdventurePack"
mkdir -p "$INST/minecraft"

curl -fsSL -o "$INST/minecraft/packwiz-installer-bootstrap.jar" "$BOOTSTRAP_URL"

cat > "$INST/instance.cfg" <<CFG
InstanceType=OneSix
name=Adventure Pack
iconKey=default
OverrideCommands=true
PreLaunchCommand="\$INST_JAVA" -jar packwiz-installer-bootstrap.jar $PACK_URL
OverrideMemory=true
MinMemAlloc=2048
MaxMemAlloc=6144
CFG

cat > "$INST/mmc-pack.json" <<JSON
{
  "components": [
    { "uid": "net.minecraft", "version": "$MC", "important": true },
    { "uid": "net.neoforged", "version": "$NEOFORGE" }
  ],
  "formatVersion": 1
}
JSON

mkdir -p "$ROOT/prism"
rm -f "$ROOT/prism/AdventurePack.zip"
(cd "$WORK" && zip -qr "$ROOT/prism/AdventurePack.zip" AdventurePack)
rm -rf "$WORK"
echo "Built prism/AdventurePack.zip (MC $MC, NeoForge $NEOFORGE, pack $PACK_URL)"
