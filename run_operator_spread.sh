#!/usr/bin/env bash
# Operator spread (see OPERATOR_SPREAD_PLAN.md). CPU only: no model, no GPU.
# Safe to run again: finished runs are skipped, unfinished ones continue.
set -u
cd "$(dirname "$0")"
export OUT=runs/operator_spread
export GENERATIONS="${SPREAD_GENERATIONS:-400}"   # the plan fixes 400; override only for testing
mkdir -p "$OUT/logs"
exec 9> "$OUT/.lock"
if ! flock -n 9; then echo "Already running. Not starting a second copy."; exit 3; fi

one() {
  local name="ops-r$2-seed$1"
  if [ -f "$OUT/$name.jsonl" ] && tail -n 1 "$OUT/$name.jsonl" | grep -q '"long_run_final"'; then return 0; fi
  if python3 -m evolutionary_lab.long_run run --arm random --generations "$GENERATIONS" \
      --seed "$1" --replicate "$2" --output "$OUT/$name.jsonl" > "$OUT/logs/$name.log" 2>&1; then
    echo "$(date +%H:%M:%S) finished $name"
  else
    echo "$(date +%H:%M:%S) FAILED $name (see $OUT/logs/$name.log)"; return 1
  fi
}
export -f one

for r in $(seq 0 20); do for s in 20260927 20261215 20261216; do echo "$s $r"; done; done \
  | xargs -P 2 -L 1 bash -c 'one "$1" "$2"' _
status=$?
done_count=$(for f in "$OUT"/ops-*.jsonl; do tail -n 1 "$f"; done | grep -c '"long_run_final"')
echo "Finished runs: $done_count of 63"
if [ "$status" -ne 0 ] || [ "$done_count" -ne 63 ]; then echo "Not complete. Run this script again."; exit 1; fi
python3 operator_spread/score.py | tee "$OUT/score.txt"
