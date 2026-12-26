"""Score the operator-spread runs (see OPERATOR_SPREAD_PLAN.md).

Usage, from the evolab folder: python3 operator_spread/score.py
"""
import json
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from evolutionary_lab.evidence import verify_ledger  # noqa: E402

SEEDS = (20260927, 20261215, 20261216)
REPLICATES = range(21)  # 0 is the original operator run, remade here
MEASURES = (("train_fitness", "Training fitness (primary)"), ("test_return", "Test return (secondary)"))


def load(seed, replicate):
    path = ROOT / "runs" / "operator_spread" / f"ops-r{replicate}-seed{seed}.jsonl"
    if not path.exists():
        raise SystemExit(f"Missing: {path.name}. Run the script again; finished runs are skipped.")
    verify_ledger(path)
    records = [json.loads(line)["payload"] for line in path.open(encoding="utf-8") if line.strip()]
    config = records[0]["config"]
    actual = (config["arm"], config["seed"], config.get("replicate", 0), config["generations"])
    if actual != ("random", seed, replicate, 400):
        raise SystemExit(f"{path.name}: settings do not match its name: {actual}")
    if records[-1]["kind"] != "long_run_final":
        raise SystemExit(f"{path.name}: not finished.")
    final = records[-1]
    return {"train_fitness": final["train_fitness"], "test_return": final["test"]["net_return"]}


def main():
    ops = {s: [load(s, r) for r in REPLICATES] for s in SEEDS}
    models = json.loads((Path(__file__).parent / "model_runs.json").read_text(encoding="utf-8"))
    for key, title in MEASURES:
        print(f"\n== {title} ==")
        values = {s: [run[key] for run in ops[s]] for s in SEEDS}
        for s in SEEDS:
            v = values[s]
            print(f"seed {s}: operators min {min(v):+.4f}  median {median(v):+.4f}  max {max(v):+.4f}  "
                  f"original run {v[0]:+.4f}")
        sides = {}
        for m in models:
            v = values[m["seed"]]
            x = m[key]
            where = "ABOVE all" if x > max(v) else "BELOW all" if x < min(v) else "within"
            beaten = sum(x > o for o in v)
            print(f"  {m['arm']} r{m['replicate']} seed {m['seed']}: {x:+.4f}  {where}, beats {beaten} of {len(v)}")
            sides.setdefault(m["arm"], []).append((x > median(v)) - (x < median(v)))
        for arm in ("A", "B"):
            side = sides[arm]
            up, down = side.count(1), side.count(-1)
            verdict = "BETTER than operators" if up == 6 else "WORSE than operators" if down == 6 else "NOT SEPARATED"
            print(f"Arm {arm}: {up} of 6 above the operator median, {down} below -> {verdict}")


if __name__ == "__main__":
    main()
