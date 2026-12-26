"""Score the newcomers runs (see NEWCOMERS_PLAN.md).

Usage, from the evolab folder: python3 newcomers/score.py
"""
import json
from math import comb
from pathlib import Path
from statistics import median
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from evolutionary_lab.evidence import verify_ledger  # noqa: E402

OLD = (20260927, 20261215, 20261216)
NEW = tuple(range(20270101, 20270113))
PROPOSER = {"ops": "mutate-crossover", "new": "mutate-crossover+newcomers:0.2"}
GENERATIONS = 400


def load(folder, arm, replicate, seed):
    path = ROOT / "runs" / folder / f"{arm}-r{replicate}-seed{seed}.jsonl"
    if not path.exists():
        raise SystemExit(f"Missing: {folder}/{path.name}")
    verify_ledger(path)
    with path.open(encoding="utf-8") as handle:
        records = [json.loads(line)["payload"] for line in handle if line.strip()]
    header, final = records[0], records[-1]
    c = header["config"]
    actual = (header["proposer"], c["seed"], c.get("replicate", 0), c["generations"])
    if actual != (PROPOSER[arm], seed, replicate, GENERATIONS) or final["kind"] != "long_run_final":
        raise SystemExit(f"{path.name}: unfinished, or settings do not match: {actual}")
    return final["train_fitness"], final["test"]["net_return"]


def sign_p(wins, losses):
    n = wins + losses
    return sum(comb(n, k) for k in range(wins, n + 1)) / 2 ** n if n else 1.0


def question_one(index, title):
    print(f"\n== Q1 {title}: medians of 7 runs, 12 new seeds ==")
    better = worse = 0
    for s in NEW:
        ops = median(load("newcomers", "ops", r, s)[index] for r in range(7))
        new = median(load("newcomers", "new", r, s)[index] for r in range(7))
        better += new > ops
        worse += new < ops
        print(f"seed {s}: operators {ops:+.4f}  newcomers {new:+.4f}  "
              f"{'better' if new > ops else 'worse' if new < ops else 'tie'}")
    p_up, p_down = sign_p(better, worse), sign_p(worse, better)
    verdict = "HELPS" if p_up <= 0.05 else "HURTS" if p_down <= 0.05 else "NO CLEAR EFFECT"
    print(f"better {better}, worse {worse}, tie {12 - better - worse}; "
          f"sign test p(helps) {p_up:.3f}, p(hurts) {p_down:.3f} -> {verdict}")


def question_two():
    print("\n== Q2 the three old seeds, training fitness, 21 runs each ==")
    models = json.loads((ROOT / "operator_spread" / "model_runs.json").read_text(encoding="utf-8"))
    for s in OLD:
        ops = [load("operator_spread", "ops", r, s)[0] for r in range(21)]
        new = [load("newcomers", "new", r, s)[0] for r in range(21)]
        print(f"seed {s}: operators median {median(ops):+.4f} max {max(ops):+.4f} | "
              f"newcomers min {min(new):+.4f} median {median(new):+.4f} max {max(new):+.4f}")
        for m in models:
            if m["seed"] == s and m["arm"] in ("A", "B"):
                print(f"  model {m['arm']} r{m['replicate']} {m['train_fitness']:+.4f}: "
                      f"at or above it, {sum(x >= m['train_fitness'] for x in new)} of 21 newcomer runs")
        if s == 20261216:
            escaped = sum(x > max(ops) for x in new)
            verdict = ("MODEL NOT NEEDED TO ESCAPE" if escaped >= 11 else
                       "NEWCOMERS ESCAPE SOMETIMES" if escaped >= 3 else "NEWCOMERS DO NOT ESCAPE")
            print(f"  escaped (above all 21 operator runs): {escaped} of 21 -> {verdict}")


if __name__ == "__main__":
    question_one(0, "training fitness (primary)")
    question_one(1, "test return (secondary)")
    question_two()
