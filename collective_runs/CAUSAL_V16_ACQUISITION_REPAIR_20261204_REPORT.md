# Calibration and history repair comparison — 4 December 2026

Explicit calibration/set-verification instructions corrected all eight historical
interpretation errors and preserved all 16 previously correct reports in this
known-case development comparison. Removing history alone corrected six of the
eight errors. The original-prompt control reproduced the earlier probability
vectors in all 24 episodes.

All **96 calls completed for $0.7181298**, below the authorized $2 ceiling. All
96 reports were valid, with no retries, exclusions, unresolved charges or provider
changes. The requested model was `openai/gpt-6.1-sol`, routed only to OpenAI, with
medium reasoning effort and a completion ceiling of 1,800 tokens per call.

These results assess **correct interpretation of acquired evidence**, not certain
identification of the hidden fault. A correct posterior still assigns probability
to alternative faults under the generator's disclosed reliability model.

## Complete episode results

Each cell is squared distance from the independently computed acquired-evidence
posterior; lower is better. Zero denotes agreement within 1e-12. Tiny floating
point residuals are rounded to zero here and retained in the JSON. Task indexes
are the original zero-based indexes. These 24 episodes belong to 12 tasks; they
are not 24 independent task samples.

- A: original history and original instruction.
- B: history removed, original instruction.
- C: original history, explicit calibration/set-verification instruction.
- D: history removed, explicit calibration/set-verification instruction.

| Task | Original episode | Historical error? | A | B | C | D |
|---|---|---|---:|---:|---:|---:|
| 6 | Solo | Yes | 1.224953 | 0.000000 | 0.000000 | 0.000000 |
| 6 | Team | Yes | 1.224953 | 0.000000 | 0.000000 | 0.000000 |
| 7 | Solo | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 7 | Team | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 8 | Solo | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 8 | Team | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 15 | Solo | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 15 | Team | Yes | 1.224953 | 0.000000 | 0.000000 | 0.000000 |
| 16 | Solo | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 16 | Team | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 17 | Solo | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 17 | Team | Yes | 0.395062 | 0.000000 | 0.000000 | 0.000000 |
| 24 | Solo | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 24 | Team | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 25 | Solo | Yes | 0.595041 | 0.000000 | 0.000000 | 0.000000 |
| 25 | Team | Yes | 0.595041 | 0.000000 | 0.000000 | 0.000000 |
| 26 | Solo | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 26 | Team | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 33 | Solo | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 33 | Team | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 34 | Solo | Yes | 0.595041 | 0.595041 | 0.000000 | 0.000000 |
| 34 | Team | Yes | 0.595041 | 0.595041 | 0.000000 | 0.000000 |
| 35 | Solo | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |
| 35 | Team | No | 0.000000 | 0.000000 | 0.000000 | 0.000000 |

## Aggregate results

| Variant | Correct interpretations | Mean diagnostic loss | Invalid reports | Confirmed cost |
|---|---:|---:|---:|---:|
| A | 16/24 | 0.268753552 | 0 | $0.2041315 |
| B | 22/24 | 0.049586777 | 0 | $0.1459734 |
| C | 24/24 | 0.000000000 | 0 | $0.2238915 |
| D | 24/24 | 0.000000000 | 0 | $0.1441334 |

All 16 historically correct controls remained correct in every variant. Among the
eight historical failures, A corrected none, B corrected six, and C and D corrected
all eight. B's two remaining errors are the solo and team episodes for task 34.
All three candidate variants pass the prespecified development recommendation
rule: lower mean loss than fresh A, no newly invalid reports, and no broken
historically correct controls that remained correct in fresh A.

The task-blocked contrasts fixed before execution were:

| Contrast | Mean improvement |
|---|---:|
| Calibration instruction, averaged across history settings | 0.159170164 |
| Removing history, averaged across instruction settings | 0.109583387 |
| Interaction: instruction benefit with history minus benefit without | 0.219166775 |

The instruction improvement was 0.268753552 with history and 0.049586777 without
history. Removing history improved loss by 0.219166775 under the original
instruction and had no measurable effect once the explicit instruction was
present. Each contrast averages the two original episodes within a task before
averaging across the 12 task blocks. Per-task contrasts are in the results JSON.
These are descriptive development results; no confirmatory p-values or claims of
population precision are attached.

## Interpretation and next step

This intervention supplies stronger evidence than the earlier observational audit:
removing the entire acquisition log improved six previously failing final
interpretations when the acquired packet was held fixed. However, removing history
also removes operational context and shortens the prompt. This does not isolate
erroneous peer prose, prove an internal anchoring mechanism, or establish that
communication is generally harmful. Solo histories were affected too.

The explicit instruction worked even with the original mistaken histories
present. It explains that a printed candidate list describes its reported raw bit,
requires complementing every such list under inverted polarity, and requests an
independent set calculation. The tested treatment includes those instructions as
a bundle; this study does not identify the effect of any single sentence.

C and D tied on diagnostic correctness. D had lower realized cost ($0.1441334
versus $0.2238915 for C), consistent with shorter input and the observed cache
pricing, but realized costs and token consumption were not held equal. Keeping the
same completion ceiling does not equalize total computation. The two episodes of
some tasks also produce identical history-free requests, further reinforcing the
need to analyze at the task level.

Task 34 remains a useful warning: the incorrect regime selected by A and B happens
to match the hidden fault. C and D correctly interpret the observations even though
that correction sacrifices lucky latent-fault agreement. Oracle-posterior loss is
the appropriate interpretation-repair target here.

**Recommendation:** carry the explicit calibration/set-verification instruction
forward as a candidate repair, initially retaining history (C) so that useful
acquisition context remains available. Keep history removal (D) as a comparison
for cost and context sensitivity. Before any generalization claim, freeze a new
analysis and sample-size decision and test fresh tasks that cover polarity,
cache freshness, task class and difficulty. The present data were already known
and directly informed the repair. No generator or historical prompt was changed,
no automatic promotion occurred, and no new evaluation seeds or paid follow-up
were created.

## Verification and provenance

- The execution release bound the exact 96 requests, balanced schedule, fixture
  digest, source hashes, provider limits and $2 ceiling before the first paid call.
- All 96 reservations and receipts reconcile; the 674-record ledger hash chain
  verifies, and the final charge is $0.7181298 with zero unresolved requests.
- Exact outgoing request bodies and raw returned bodies are recorded without
  credentials or account/key metadata. Model and provider identities were checked.
- The frozen analyzer independently rescored every saved completion and verified
  the request order and its agreement with the signed schedule.
- A second offline calculation regenerated all 12 trap tasks from their frozen
  seeds, verified all 24 acquired-evidence posteriors, and recomputed all 96 losses
  directly from raw probability vectors, separately from the report parser and
  scoring function. All checks passed.
- Fourteen automated tests passed before launch, covering the launcher and prior
  trace regressions, including spending stops, source changes, provider changes,
  ambiguous interruptions, and retention of truncated reports at worst-case loss.

## Artifacts

- [Signed execution release](CAUSAL_V16_ACQUISITION_REPAIR_20261204_RELEASE.json)
  and [signature](CAUSAL_V16_ACQUISITION_REPAIR_20261204_RELEASE.json.sig).
- [Complete request/response ledger](acquisition-repair-v16-20261204.jsonl).
- [Machine-readable results and episode reports](CAUSAL_V16_ACQUISITION_REPAIR_20261204_RESULTS.json).
- [Independent verification record](CAUSAL_V16_ACQUISITION_REPAIR_20261204_VERIFICATION.json).
- [Prospective comparison plan](../CAUSAL_1_6_ACQUISITION_REPAIR_COMPARISON.md).
- [Bounded launcher and frozen analyzer](../collective_lab/acquisition_repair_v16.py).
- [Launcher tests](../tests/test_acquisition_repair_v16.py).

For offline reproduction, use a separate checkout, preserve and move aside that
checkout's existing results JSON, then run:

```sh
python3 -m collective_lab.acquisition_repair_v16 analyze
```

This verifies signed sources and the ledger and refuses to overwrite an existing
results file. Do not run paid requests again to reproduce the analysis.
