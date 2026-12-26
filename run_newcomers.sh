#!/usr/bin/env bash
# Newcomers experiment (see NEWCOMERS_PLAN.md). CPU only: no model, no GPU.
# Safe to run again: finished runs are skipped, unfinished ones continue.
set -u
cd "$(dirname "$0")"
export OUT=runs/newcomers
export GENERATIONS="${NEWCOMERS_GENERATIONS:-400}"   # the plan fixes 400; override only for testing
if [ "$(ls runs/operator_spread/ops-r*-seed*.jsonl 2>/dev/null | wc -l)" -ne 63 ]; then
  echo "runs/operator_spread needs its 63 finished runs first."; exit 2
fi
mkdir -p "$OUT/logs"
exec 9> "$OUT/.lock"
if ! flock -n 9; then echo "Already running. Not starting a second copy."; exit 3; fi

one() {  # arm seed replicate
  local name="$1-r$3-seed$2" ok
  if [ -f "$OUT/$name.jsonl" ] && tail -n 1 "$OUT/$name.jsonl" | grep -q '"long_run_final"'; then return 0; fi
  if [ "$1" = new ]; then
    python3 newcomers/run_arm.py "$2" "$3" "$GENERATIONS" "$OUT/$name.jsonl" > "$OUT/logs/$name.log" 2>&1; ok=$?
  else
    python3 -m evolutionary_lab.long_run run --arm random --generations "$GENERATIONS" \
      --seed "$2" --replicate "$3" --output "$OUT/$name.jsonl" > "$OUT/logs/$name.log" 2>&1; ok=$?
  fi
  if [ "$ok" -eq 0 ]; then echo "$(date +%H:%M:%S) finished $name"
  else echo "$(date +%H:%M:%S) FAILED $name (see $OUT/logs/$name.log)"; return 1; fi
}
export -f one

{
  for r in $(seq 0 20); do for s in 20260927 20261215 20261216; do echo "new $s $r"; done; done
  for r in $(seq 0 6); do for s in $(seq 20270101 20270112); do echo "ops $s $r"; echo "new $s $r"; done; done
} | xargs -P 2 -L 1 bash -c 'one "$1" "$2" "$3"' _
status=$?
done_count=$(for f in "$OUT"/*-r*-seed*.jsonl; do tail -n 1 "$f"; done | grep -c '"long_run_final"')
echo "Finished runs: $done_count of 231"
if [ "$status" -ne 0 ] || [ "$done_count" -ne 231 ]; then echo "Not complete. Run this script again."; exit 1; fi
python3 newcomers/score.py | tee "$OUT/score.txt"
