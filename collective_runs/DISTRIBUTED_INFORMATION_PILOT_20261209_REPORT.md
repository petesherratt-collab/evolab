# Distributed-information pilot — 9 December 2026

**All 63 calls completed for $0.083222, about 8.3 cents, against the $5 ceiling.**
All three conditions answered all nine cases exactly correctly. All eighteen
specialist messages preserved their evidence without alteration. There were no
invalid outputs, retries, replacement cases or unresolved charges.

The distributed team successfully combined complementary evidence, but the one-call
pooled solo condition achieved the same quality at lower cost: **$0.011818 versus
$0.031188**, making D3 approximately **2.64 times as expensive** on this sample.
Additional solo revision also added no observed quality benefit. This completes
the planned development pilot; no evaluation or additional spending is initiated.

## What was tested

The nine states covered calibration, source provenance and sequential routing,
each at three, four and five candidate categories. Sources and the allocation rule
were signed before drawing the cases, and the executable release was separately
signed after the user's launch instruction. No state was redrawn or selected for
model errors. None of the three sampled provenance cases had equal source records;
the natural agreement controls remain in the population but were not sampled here.

S1 received both raw packets and answered once. S3 received both raw packets
throughout its draft, revision and final calls. D3 used two isolated specialists,
each seeing one raw packet, followed by a fresh integrator seeing only their
transmitted records. The integrator did not receive hidden raw-packet replacements
or correctness feedback. The total available raw evidence was equal across
conditions; the distributed architecture incurred responsibility for transmission.

All calls used openai/gpt-6.1-sol through the standard OpenAI endpoint on OpenRouter,
medium reasoning, the same 1,800-completion-token limit and no external tools.
All generative rules were disclosed. These are small, transparent integration
problems, not an evolutionary population experiment or a realistic application
benchmark. The lossless deterministic reference already solves every world.

## Quality and resources

The score is multiclass Brier loss against the one-hot target. Zero means the
submitted vector assigns probability one to the correct category. Each final
was valid and had zero loss; all S3 drafts and revisions also had zero loss.

| Condition | Calls | Correct final vectors | Mean final loss | Provider spend | Total tokens | Sum of serial request time |
|---|---:|---:|---:|---:|---:|---:|
| S1: pooled solo | 9 | 9/9 | 0 | $0.011818 | 3,061 | 47.91 s |
| S3: pooled solo with review | 27 | 9/9 | 0 | $0.040216 | 12,588 | 121.36 s |
| D3: distributed integration | 27 | 9/9 | 0 | $0.031188 | 8,930 | 110.59 s |
| Campaign total | 63 | 27/27 | 0 | $0.083222 | 24,579 | 279.86 s |

No calls are shared across these conditions, so the costs sum directly. Timing
includes each client's request work and its pre-call checks; these are measured
serial executions, not a hypothetical parallel speed comparison or total wall time.
The specialists were executed sequentially as specified. Provider costs reflect
actual token usage, not a guaranteed future cost ratio.

The primary mean S3-minus-D3 loss difference is **0**. The secondary mean
S1-minus-D3 difference is **0**. Every individual paired difference is zero.
There were no corrections or harms during S3 revision, because its first answers
were already exactly correct. D3 had no transmission or integration failures.

| State | Mechanism | Categories | S1 loss | S3 final loss | D3 final loss | Faithful specialist records |
|---|---|---:|---:|---:|---:|---:|
| 0 | calibration | 3 | 0 | 0 | 0 | 2/2 |
| 1 | provenance | 3 | 0 | 0 | 0 | 2/2 |
| 2 | routing | 3 | 0 | 0 | 0 | 2/2 |
| 3 | calibration | 4 | 0 | 0 | 0 | 2/2 |
| 4 | provenance | 4 | 0 | 0 | 0 | 2/2 |
| 5 | routing | 4 | 0 | 0 | 0 | 2/2 |
| 6 | calibration | 5 | 0 | 0 | 0 | 2/2 |
| 7 | provenance | 5 | 0 | 0 | 0 | 2/2 |
| 8 | routing | 5 | 0 | 0 | 0 | 2/2 |

There are only nine sampled states, with one per family/category-count cell.
No p-value, equivalence claim or population reliability guarantee follows from
these results. The nine S1 successes are not 63 independent successes; the other
calls concern the same cases. Category count was not a validated difficulty band.

## Verification and accounting

The frozen analyzer verified the 506-record ledger chain, regenerated every public
request, replayed every normalized output, checked reservation bounds and matched
wire responses to all 63 unique settled receipts. Total confirmed cost is
$0.083222, with zero unresolved reservations. Source signatures and all bound source
hashes remained valid. No account balances or credentials are published.

A separate verifier reconstructed targets directly from public packet relations,
without calling the generator's solver, and computed Brier loss algebraically from
raw probability vectors. It confirmed all 45 probability answers, all eighteen
specialist records and the visibility boundaries at all 63 request positions.
Before application, its target reconstruction passed all 74,562 enumerated worlds
in the finite models. It shares signed task data and ledger format; it is an
independent calculation, not an independent provider run.

The verification artifact binds the release, results, ledger and verifier source
by SHA-256. The new verifier is read-only; no frozen source, sampled case, output
or historical score was changed. The full raw and normalized outputs remain in
the ledger for inspection.

## Decision

Close this minimal fidelity pilot. It established that the distributed mechanism
can transmit and combine these facts correctly. It also established that one
pooled call already sufficed on every sampled case and was cheaper. For these
cases, S1 is the practical baseline; the exact deterministic solver is available
when the public formal model itself is the application.

Do not automatically increase the number of tasks or invent disagreement to obtain
a team win. The previous proposal-review study and this complementary-information
study both reached a performance ceiling on their small transparent tasks. Further
collaboration research should begin with a concrete workload where distribution
has an independently motivated role, such as access constraints or a meaningful
amount of evidence to process, and a pooled solo control with the same information.
Define that workload and a fresh analysis/precision plan before any new evaluation.
The unused campaign ceiling authorizes no further spending.

## Artifacts

- [Signed executable release](DISTRIBUTED_INFORMATION_PILOT_20261209_RELEASE.json)
- [Signed prepared cases](DISTRIBUTED_INFORMATION_PILOT_20261209_PREPARED.json)
- [Full replay results](DISTRIBUTED_INFORMATION_PILOT_20261209_RESULTS.json)
- [Independent verification and condition totals](DISTRIBUTED_INFORMATION_PILOT_20261209_VERIFICATION.json)
- [Request/response ledger](distributed-information-pilot-20261209.jsonl)
- [Frozen launcher and replay analyzer](../collective_lab/distributed_pilot_v1.py)
- [Independent verification code](../collective_lab/distributed_pilot_verification_v1.py)
- [Frozen pilot protocol](../DISTRIBUTED_INFORMATION_PILOT_PLAN_20261208.md)
