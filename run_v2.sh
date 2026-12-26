#!/usr/bin/env bash
# Long run v2 (see LONG_RUN_V2_PLAN.md): runs the planned model runs one after
# another, skips any already finished, enforces the GPU-hour ceiling, then
# stops the pod.
#
#   bash run_v2.sh reuse   9 runs; the v1 cloud runs count as arm A, replicate 0
#   bash run_v2.sh full   12 runs; use if the model build or card type differs
#
# Safe to run again after a restart: finished runs are skipped and an unfinished
# one continues where it stopped.
set -u
cd "$(dirname "$0")"

MODE="${1:-}"
EXPECTED_BUILD="68ceab7e468a"
MAX_HOURS=50
SEEDS="20260927 20261215 20261216"
GENERATIONS="${V2_GENERATIONS:-400}"          # the plan fixes 400; override only for testing
OLLAMA_URL="${V2_OLLAMA_URL:-http://127.0.0.1:11434}"
STOP_POD="${V2_STOP_POD:-yes}"

case "$MODE" in
  reuse|full) ;;
  *) echo "Usage: bash run_v2.sh reuse|full"; exit 2 ;;
esac

# Only one copy may run at a time. A second copy exits here instead of writing
# into the same ledgers (amendment 1; see LONG_RUN_V2_PLAN.md).
mkdir -p runs
exec 9> runs/.run_v2.lock
if ! flock -n 9; then
  echo "Another copy of run_v2.sh is already running. Not starting a second one."
  exit 3
fi

if ! ollama list >/dev/null 2>&1; then
  echo "Starting Ollama..."
  OLLAMA_MODELS="${OLLAMA_MODELS:-/workspace/ollama_models}" nohup ollama serve > /workspace/ollama.log 2>&1 &
  sleep 5
fi

BUILD="$(ollama list 2>/dev/null | awk '$1=="gemma3:4b" {print $2}')"
if [ -z "$BUILD" ]; then
  echo "gemma3:4b is not available. Run: ollama pull gemma3:4b"
  exit 2
fi
if [ "$MODE" = "reuse" ] && [ "$BUILD" != "$EXPECTED_BUILD" ]; then
  echo "Model build is $BUILD, not $EXPECTED_BUILD, so the v1 runs cannot be reused."
  echo "Use: bash run_v2.sh full"
  exit 2
fi
echo "Model build $BUILD. Mode: $MODE."

hours_used() {
  python3 - <<'PY'
import glob, json
total = 0.0
for path in glob.glob("runs/v2-*.jsonl"):
    for line in open(path, encoding="utf-8"):
        payload = json.loads(line)["payload"]
        total += payload.get("generation_elapsed_s", 0.0)
print(int(total // 3600))
PY
}

run() {  # arm replicate seed
  local arm="$1" rep="$2" seed="$3"
  local out="runs/v2-$arm-r$rep-seed$seed.jsonl"
  if [ -f "$out" ] && grep -q '"long_run_final"' "$out"; then
    echo "Already finished: $out"
    return 0
  fi
  local used
  used="$(hours_used)"
  if [ "$used" -ge "$MAX_HOURS" ]; then
    echo "GPU-hour ceiling reached ($used of $MAX_HOURS). Not starting $out."
    return 1
  fi
  local flag=""
  if [ "$arm" = "B" ]; then flag="--feedback"; fi
  echo "=== $out (GPU hours so far: $used) ==="
  python3 -m evolutionary_lab.long_run run --arm ollama --model gemma3:4b \
    --generations "$GENERATIONS" --seed "$seed" --replicate "$rep" $flag \
    --ollama-url "$OLLAMA_URL" --output "$out"
}

complete=yes
# Round 1: feedback replicate 0 on every seed (and arm A replicate 0 when running in full).
for seed in $SEEDS; do
  run B 0 "$seed" || { complete=no; break; }
  if [ "$MODE" = "full" ]; then run A 0 "$seed" || { complete=no; break; }; fi
done
# Round 2: replicate 1 of both arms on every seed.
if [ "$complete" = "yes" ]; then
  for seed in $SEEDS; do
    run B 1 "$seed" || { complete=no; break; }
    run A 1 "$seed" || { complete=no; break; }
  done
fi

echo "All planned runs finished: $complete."
if [ "$STOP_POD" = "yes" ] && [ -n "${RUNPOD_POD_ID:-}" ]; then
  echo "Stopping the pod."
  runpodctl stop pod "$RUNPOD_POD_ID"
fi
