# Fresh-task repair validation — ready for budget approval

Prepared 4 December 2026. **No paid calls made; additional spending $0.**

The next comparison is ready to execute after approval of its separate proposed
**$5 ceiling**. The estimated cost is **$3.31**, based on actual acquisition and
final-report costs from the completed studies. The previous $2 ceiling covered
the already completed known-case comparison; it is not reused for this run.
Current provider availability and price limits passed a read-only preflight.

## What is frozen

- 36 fresh tasks, four in every task-class/difficulty cell.
- All three classes: additive, relational and coordination trap.
- All three bands: easy, moderate and hard.
- Each trap band includes every normal/inverted calibration × current/stale cache
  combination, assigned before sampling.
- 72 acquisition episodes: one solo and one collective per task.
- 216 final reports: original instructions, clearer instructions retaining
  history, and clearer instructions without history.
- Approximately 429 calls expected; absolute maximum 648, always subject to the
  independent $5 spending guard. No padding, retries or automatic resampling.

The original acquisition decisions are run once per episode. Each of its three
final variants then receives exactly the same acquired observations. The primary
comparison retains history and changes only the final instruction. The already
successful candidate instruction is unchanged.

This tests fresh-case generalization and regressions in other task classes. It
is an exploratory screen: 36 tasks do not guarantee a precise estimate of a
small effect. The primary analysis and 95% bounded interval were fixed before
seed generation. The original collective-advantage confirmatory evaluation is
unchanged, and no result automatically promotes a method.

## Checks completed

Nine automated tests passed. They cover balanced allocation, conditional world
sampling, public decoding, a full offline 72-history/216-final replay, shared
observations and unchanged histories across variants, retained truncated finals,
missing approval, price/budget stops, source changes and ambiguous interruptions.
The local $5 guard stopped a simulated campaign before overspending and refused
automatic restart.

All 36 selected tasks passed their audits for public interpretation, disclosed
posterior probabilities and affordable evidence routes. Trap strata have equal
population mass and every selected world matches its preassigned stratum. A
second load regenerated every saved task fingerprint successfully. All 72 new
layout/world seeds are distinct and differ from the 90 historical layout/world
seed values found in project records. No case was selected or replaced based on
model performance.

The design was signed before seed generation; the seeds were signed before task
construction. The prepared task release is signed and explicitly non-executable.
No paid permission or live campaign ledger has been created. Account metadata
and credentials are excluded from published artifacts.

## Reviewable artifacts

- [Prospective design and analysis](../CAUSAL_1_6_FRESH_REPAIR_VALIDATION.md).
- [Signed pre-seed design](CAUSAL_V16_FRESH_REPAIR_20261204_DESIGN.json).
- [Signed seed commitment](CAUSAL_V16_FRESH_REPAIR_20261204_SEEDS.json).
- [Prepared tasks, checks and execution schedule](CAUSAL_V16_FRESH_REPAIR_20261204_PREPARED.json).
- [Machine-readable readiness record](CAUSAL_V16_FRESH_REPAIR_20261204_READINESS.json).
- [Launcher and analyzer](../collective_lab/fresh_repair_v16.py).
- [Offline tests](../tests/test_fresh_repair_v16.py).

Recheck task/source integrity without a provider call:

```sh
python3 -m collective_lab.fresh_repair_v16 verify
```

If the separate $5 ceiling is approved, create the signed execution permission,
run the fixed schedule under durable per-request reservations, and analyze the
complete saved ledger. An interruption or exhausted budget is reported as an
incomplete study; it does not authorize extra calls or a larger ceiling.
