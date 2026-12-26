"""Operators plus random newcomers (see NEWCOMERS_PLAN.md).

Each proposal is a fresh random strategy with probability 0.2, otherwise the
usual mutate/crossover child. No model. Everything else is long_run.py.

Usage: python3 newcomers/run_arm.py SEED REPLICATE GENERATIONS OUTPUT
"""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evolutionary_lab.evidence import EvidenceLedger  # noqa: E402
from evolutionary_lab.generators import RandomStrategyGenerator  # noqa: E402
from evolutionary_lab.long_run import LongRun, OperatorProposer, RunConfig  # noqa: E402

SHARE = 0.2


class NewcomerProposer(OperatorProposer):
    name = f"mutate-crossover+newcomers:{SHARE}"

    def __init__(self):
        self.source = RandomStrategyGenerator()

    def propose(self, elites, rng, limit, taken, feedback=None):
        if rng.random() < SHARE:
            return self.source.generate(rng, 1)[0], None
        return super().propose(elites, rng, limit, taken, feedback)


def main():
    seed, replicate, generations, output = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
    if output.exists():
        with output.open(encoding="utf-8") as handle:
            header = json.loads(handle.readline())["payload"]
        if header["proposer"] != NewcomerProposer.name:
            raise SystemExit(f"{output} was made by {header['proposer']}. Not continuing it.")
    config = RunConfig(arm="random", seed=seed, replicate=replicate, generations=generations)
    return LongRun(config, EvidenceLedger(output), NewcomerProposer()).run()


if __name__ == "__main__":
    raise SystemExit(main())
