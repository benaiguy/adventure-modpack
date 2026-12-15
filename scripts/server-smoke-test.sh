#!/usr/bin/env bash
# Boots a headless NeoForge dedicated server with the pack in ./pack and fails
# if it crashes, a mod fails to load, or it doesn't reach "Done" in time.
#
# Usage: server-smoke-test.sh [workdir]
# Needs: Java 21 on PATH, curl, python3.
#
# INCURSIONS_JAR=path/to/incursions.jar  test this build of the Incursions mod instead of the
#   copy in the pack. Whenever the mod is installed, the script runs "/incursion selftest" after
#   boot and fails on any FAIL line. (NeoForge GameTests don't run in production servers; they run
#   in the "mod" job of the Action instead.)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="${1:-$ROOT/.server-test}"
BOOT_TIMEOUT="${BOOT_TIMEOUT:-900}"   # seconds
PORT=8765

MC="$(sed -n 's/^minecraft *= *"\(.*\)"/\1/p' "$ROOT/pack/pack.toml")"
NEOFORGE="$(sed -n 's/^neoforge *= *"\(.*\)"/\1/p' "$ROOT/pack/pack.toml")"
echo "Minecraft $MC, NeoForge $NEOFORGE"

rm -rf "$WORK"; mkdir -p "$WORK"; cd "$WORK"

# 1. NeoForge server
curl -fsSL -o installer.jar \
  "https://maven.neoforged.net/releases/net/neoforged/neoforge/$NEOFORGE/neoforge-$NEOFORGE-installer.jar"
java -jar installer.jar --installServer . > installer.log 2>&1 || { tail -50 installer.log; exit 1; }
rm -f installer.jar

# 2. Pack, served locally so we test exactly this commit
(cd "$ROOT/pack" && python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1) &
HTTP_PID=$!
trap 'kill $HTTP_PID 2>/dev/null || true' EXIT
sleep 2
curl -fsSL -o packwiz-installer-bootstrap.jar \
  https://github.com/packwiz/packwiz-installer-bootstrap/releases/latest/download/packwiz-installer-bootstrap.jar
# Fetch packwiz-installer itself from the release download URL: the bootstrap's own update check calls
# api.github.com unauthenticated, which shared CI runners often hit the rate limit on (HTTP 403).
curl -fsSL -o packwiz-installer.jar \
  https://github.com/packwiz/packwiz-installer/releases/latest/download/packwiz-installer.jar
java -jar packwiz-installer-bootstrap.jar --bootstrap-no-update -g -s server "http://127.0.0.1:$PORT/pack.toml" 2>&1 | tee packwiz.log
ls mods/*.jar >/dev/null 2>&1 || { echo "::error::packwiz-installer installed no mods"; exit 1; }
if [[ -n "${INCURSIONS_JAR:-}" ]]; then
  rm -f mods/incursions-*.jar
  cp "$INCURSIONS_JAR" mods/
  echo "Using Incursions build $(basename "$INCURSIONS_JAR")"
fi
echo "Installed $(ls mods/*.jar | wc -l) server mods"

# 3. Server config
echo "eula=true" > eula.txt
cat > server.properties <<PROPS
online-mode=false
level-seed=adventure-smoke-test
view-distance=4
simulation-distance=4
spawn-protection=0
PROPS
echo "-Xms4G -Xmx6G" > user_jvm_args.txt

# 4. Boot, wait for "Done", then stop cleanly
: > console
tail -f console | ./run.sh nogui > server.log 2>&1 &
SERVER_PID=$!
touch server.log

result="timeout"
for ((i = 0; i < BOOT_TIMEOUT; i += 5)); do
  if grep -qE '\]: Done \([0-9.]+s\)!' server.log; then result="done"; break; fi
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then result="exited"; break; fi
  sleep 5
done

selftest="skipped"
if [[ "$result" == "done" ]] && ls mods/incursions-*.jar >/dev/null 2>&1; then
  echo "incursion selftest" >> console
  selftest="timeout"
  for ((j = 0; j < 300; j++)); do
    if grep -q 'Incursions selftest finished:' server.log; then
      if grep -qE 'Incursions selftest finished: [0-9]+ passed, 0 failed' server.log; then selftest="pass"; else selftest="fail"; fi
      break
    fi
    sleep 1
  done
fi

# Story questline: every item the quests use must exist in the pack (an unknown id makes the
# console say "Unknown item"), and FTB Quests must load all of the generated chapters and quests.
quests="skipped"
quest_items=()
if [[ "$result" == "done" && -f config/ftbquests/quests/data.snbt ]]; then
  mapfile -t quest_items < <(python3 "$ROOT/tools/compile_quests.py" --items)
  for item in "${quest_items[@]}"; do
    echo "give @a[name=quest_item_check] $item" >> console
  done
  echo "incursion story flags" >> console
  sleep 5
  quests="pass"
fi

if [[ "$result" == "done" ]]; then
  echo "stop" >> console
  for ((j = 0; j < 120; j++)); do
    grep -q 'All dimensions are saved' server.log && break
    sleep 1
  done
fi
pkill -f 'tail -f console' 2>/dev/null || true
pkill -f 'neoforge' 2>/dev/null || true

echo "=== Result: $result"
problems=0
if [[ "$result" != "done" ]]; then problems=1; fi
if ls crash-reports/*.txt >/dev/null 2>&1; then
  echo "::error::Crash report written"; problems=1
  cat crash-reports/*.txt | head -120
fi
if grep -nE 'Mod loading has failed|Failed to load mod|ModLoadingException|Missing or unsupported mandatory dependencies|Encountered an unexpected exception' server.log; then
  echo "::error::Mod loading errors in server.log"; problems=1
fi

grep -E '\]: Done \(' server.log || true
echo "=== Incursions self-test: $selftest"
grep -E '\[Incursions selftest\]|Incursions selftest finished|Incursions selftest crashed|Incursions: ' server.log | cut -c1-400 || true
grep -E "Incursions entity ids" server.log | cut -c1-4000 || true
if [[ "$selftest" == "fail" || "$selftest" == "timeout" ]]; then
  echo "::error::Incursions self-test $selftest"; problems=1
fi
echo "=== Story quests: $quests (${#quest_items[@]} item ids checked)"
if [[ "$quests" == "pass" ]]; then
  expected="$(python3 "$ROOT/tools/compile_quests.py" --summary)"
  grep -E 'Loaded [0-9]+ chapter groups' server.log | cut -c1-300 || true
  if ! grep -qF "$expected" server.log; then
    echo "::error::FTB Quests did not log: $expected"; problems=1
  fi
  if grep -E "Unknown item '[^']+'" server.log; then
    echo "::error::Quests use item ids that don't exist in the pack"; problems=1
  fi
  if grep -iE 'ftbquests.*(error|exception)|failed to read data for' server.log | grep -v 'quest_item_check' | cut -c1-300; then
    echo "::error::FTB Quests logged errors while loading the quest files"; problems=1
  fi
  grep -E 'Story flags:' server.log | cut -c1-200 || { echo "::error::/incursion story is missing"; problems=1; }
fi
# Non-fatal: list logged errors so they show up in the job log.
echo "--- $(grep -c '/ERROR\]' server.log || true) ERROR lines in server.log (non-fatal) ---"
grep '/ERROR\]' server.log | cut -c1-300 | sort | uniq -c | sort -rn | head -40 || true
if [[ $problems -ne 0 ]]; then
  echo "--- last 150 lines of server.log ---"; tail -150 server.log
  exit 1
fi
echo "Server booted cleanly."
