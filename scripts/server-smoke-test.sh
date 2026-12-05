#!/usr/bin/env bash
# Boots a headless NeoForge dedicated server with the pack in ./pack and fails
# if it crashes, a mod fails to load, or it doesn't reach "Done" in time.
#
# Usage: server-smoke-test.sh [workdir]
# Needs: Java 21 on PATH, curl, python3.
#
# Later: when the incursion mod ships GameTests, set RUN_GAMETESTS=1 to boot
# NeoForge's GameTest server instead (it runs every registered test and exits
# non-zero on failure). See the "gametest" block below.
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
java -jar packwiz-installer-bootstrap.jar -g -s server "http://127.0.0.1:$PORT/pack.toml" 2>&1 | tee packwiz.log
ls mods/*.jar >/dev/null 2>&1 || { echo "::error::packwiz-installer installed no mods"; exit 1; }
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

if [[ "${RUN_GAMETESTS:-0}" == "1" ]]; then
  # gametest: NeoForge's GameTest server runs all registered tests, then exits.
  # Wire this up once the incursion mod registers tests.
  echo "::error::RUN_GAMETESTS not wired up yet"; exit 1
fi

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
# Non-fatal: list logged errors so they show up in the job log.
echo "--- $(grep -c '/ERROR\]' server.log || true) ERROR lines in server.log (non-fatal) ---"
grep '/ERROR\]' server.log | cut -c1-300 | sort | uniq -c | sort -rn | head -40 || true
if [[ $problems -ne 0 ]]; then
  echo "--- last 150 lines of server.log ---"; tail -150 server.log
  exit 1
fi
echo "Server booted cleanly."
