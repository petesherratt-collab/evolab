# Evidence-selection headroom — 5 December 2026

Both methods already collected enough evidence in every latest-study task.
There is a small observed purchase-cost difference, but no established team
advantage and little basis for paying to repeat the same full-budget comparison.
Additional paid requests: **0**. Additional provider spending: **$0**.

This offline audit checks the completed fresh-repair study only: **36 task blocks,
72 acquisition episodes**, not its 216 final reports. Signed source commitments,
ledger, request accounting and acquisition replay verified. All historical files
and scores remain unchanged. No evaluation seeds were generated.

## What the policies actually bought

| Measure | Single investigator | Rotating team |
|---|---:|---:|
| Information-sufficient episodes | 36/36 | 36/36 |
| Mean synthetic evidence spend | 14.444444 | 14.055556 |
| Cheaper than public complete route | 11/36 | 11/36 |
| Same cost as public complete route | 22/36 | 23/36 |
| Dearer than public complete route | 3/36 | 2/36 |
| Episodes buying after a sufficient purchase prefix | 1 | 0 |
| Acquisition decision calls | 105 | 99 |
| Acquisition tokens | 235,173 | 216,042 |
| Historical acquisition provider cost | $0.8209725 | $0.7379865 |

Paired by task: **29 cost ties, four team-cheaper, three single-cheaper**. The
mean single-minus-team saving is **0.388889 evidence units**. These are descriptive
known-data results; no significance, equivalence or generalization claim follows.
Provider costs exclude final reporting, which is unnecessary for an acquisition-
only comparison. The historical cost figures are not a quote for future calls.

The only purchase after an already sufficient recorded prefix was single task 24,
costing two units. That diagnosis is hindsight: the audit uses the oracle after
acquisition. It does not show that the model knew enough to stop, nor split a
single atomic bundle into an imagined sequence of contingent purchases. Most
remaining potential savings therefore require a better choice or sequencing of
bundles, not merely deleting late purchases.

## Deterministic comparator

The existing public-route helper was used as a deterministic acquisition policy.
It first buys the branch router where needed, then the publicly identified active
core diagnostics. It receives only public catalogue data and observations already
paid for; the environment reveals requested observations after purchase. The
oracle is used separately afterward to check sufficiency.

The route was affordable and sufficient in all 36 tasks. It cost **16 units on
average**, with one or two purchase batches. This is a feasible complete-route
policy, not a minimum-cost lower bound. Both model policies sometimes legitimately
spent less by resolving the signature from a subset. A future efficiency study
must include a stronger adaptive public-rule comparator; beating this simple
route alone would be weak evidence.

No LLM was rerun at a smaller wallet. The old trajectories do not establish how
its choices would change under tighter budgets. No certificate-based report
generator or additional task-class reporting verifier was introduced.

## Design decision

The [proposed acquisition design](../CAUSAL_ACQUISITION_SELECTION_DESIGN_20261205.md)
separates evidence selection from final-answer quality and uses an independent
posterior-gap score. It proposes an offline screen at 50%, 75% and 100% of the
structural complete-route cost, with complementary bundles kept affordable where
the population supports them. Cells with floor/ceiling problems must be reported
and resolved before an evaluation is frozen.

The next gate is to build and audit adaptive deterministic and random-bundle
controls on existing development layouts, then inspect information/cost curves.
Only if this creates a meaningful neutral comparison should a separately bounded
paid pilot be prepared. Sample size, precision and new spending authorization are
still required before any evaluation; no automatic promotion is available.

## Reproduction

Four focused tests passed: router-before-branch information access, atomic budget
denial without revealing outcomes, catalogue-order invariance and full-posterior
gap scoring. The audit also independently checks every public complete route
against the full-catalogue posterior and reconstructs every recorded purchase.

- [Audit data, source hashes, trajectories and paired costs](CAUSAL_V16_ACQUISITION_HEADROOM_20261205.json).
- [Offline audit code](../collective_lab/acquisition_headroom_v16.py).
- [Tests](../tests/test_acquisition_headroom_v16.py).

```sh
python3 -m unittest tests.test_acquisition_headroom_v16 -v
python3 -m collective_lab.acquisition_headroom_v16 --output /tmp/acquisition-headroom-new.json
```

Use a new output path; the audit refuses to overwrite an existing result.
