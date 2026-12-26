"""Separate a ledger written by two processes into its hash chains (amendment 1).

Usage: python3 incident/split_chains.py DAMAGED.jsonl OUTPUT.jsonl

Writes the complete chain whose first record after the shared start appears
earliest in the file. Records are copied byte for byte; none is changed.
Prints structure only, never outcomes.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evolutionary_lab.evidence import ZERO_HASH, verify_ledger  # noqa: E402
from evolutionary_lab.types import canonical_json  # noqa: E402


def record_ok(rec):
    body = {"sequence": rec["sequence"], "previous_hash": rec["previous_hash"], "payload": rec["payload"]}
    return hashlib.sha256(canonical_json(body).encode("utf-8")).hexdigest() == rec["record_hash"]


def main(src, dst):
    lines = [l for l in Path(src).read_text(encoding="utf-8").splitlines() if l.strip()]
    recs = [json.loads(l) for l in lines]
    if not all(record_ok(r) for r in recs):
        raise SystemExit("A record fails its own hash check. Not extracting.")
    index = {r["record_hash"]: i for i, r in enumerate(recs)}
    parents = {r["previous_hash"] for r in recs}
    leaves = [i for i, r in enumerate(recs) if r["record_hash"] not in parents]
    chains = []
    for leaf in leaves:
        chain = [leaf]
        while recs[chain[-1]]["previous_hash"] != ZERO_HASH:
            chain.append(index[recs[chain[-1]]["previous_hash"]])
        chains.append(chain[::-1])
    shared = set.intersection(*(set(c) for c in chains)) if len(chains) > 1 else set()

    def complete(chain):
        gens = [recs[i]["payload"].get("generation") for i in chain
                if recs[i]["payload"]["kind"] == "long_run_generation"]
        header = recs[chain[0]]["payload"]
        return (recs[chain[-1]]["payload"]["kind"] == "long_run_final"
                and gens == list(range(header["config"]["generations"])))

    candidates = [c for c in chains if complete(c)]
    if not candidates:
        raise SystemExit("No complete chain. Not extracting.")
    chosen = min(candidates, key=lambda c: min(i for i in c if i not in shared))
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    Path(dst).write_text("".join(lines[i] + "\n" for i in chosen), encoding="utf-8")
    check = verify_ledger(dst)
    print(f"{Path(src).name}: {len(recs)} records, {len(chains)} chains, "
          f"{len(candidates)} complete; wrote {check['records']} records, ledger valid {check['valid']}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
