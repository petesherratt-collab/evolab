# Collaboration review pilot — 8 December 2026

**The pilot completed all 84 calls for $0.359188 (about 36 cents), against the $7
ceiling. It found no observed advantage from a second independent proposal or
from additional solo revision.** On every one of twelve states, both independent
drafts, both reviewers and all three solo stages chose the same action. Every
choice preserved optimal attainable evidence quality and minimum expected evidence
cost under optimal continuation. There were no invalid responses or unresolved
charges, and no retries or replacement states.

This closes the planned development pilot. It does not establish universal model
reliability, statistical equivalence or that collaboration never helps. It does
show that this sample supplied no errors or disagreements for review to resolve.
More repetitions of these tasks are not justified as the next paid step.

## What ran

The sources and allocation rule were signed before drawing twelve development
states, followed by a separately signed executable release after the user's go.
Four states came from each public causal family; six were initial states and six
included one externally assigned observation. Wallets, profiles and observations
were drawn by the frozen rule, retaining all outcomes without resampling.

A and B proposed independently in isolated contexts. N reviewed one proposal
selected before outputs; C reviewed both, in the allocated order. S used a separate
continuing draft/revision/final transcript. All stages received the same public
state, model/provider settings and caps. No observations were acquired between
stages. The model was openai/gpt-6.1-sol on the standard OpenAI endpoint through
OpenRouter, medium reasoning and at most 1,800 completion tokens per request.

This tests one next-action decision under an optimal subsequent policy, not an
end-to-end model investigation. The quality measure is expected posterior-gap
regret relative to the public optimum; quality-tied excess evidence spend is a
separate secondary measure. Zero regret need not mean zero remaining uncertainty.

## Outcomes

| Condition/stage | Valid | Mean quality regret | Total excess evidence spend at equal quality | Provider cost |
|---|---:|---:|---:|---:|
| Independent A | 12/12 | 0 | 0 | $0.051852 |
| Independent B | 12/12 | 0 | 0 | $0.052042 |
| N: one-proposal final review | 12/12 | 0 | 0 | $0.050004 |
| C: two-proposal final review | 12/12 | 0 | 0 | $0.049326 |
| Solo initial draft | 12/12 | 0 | 0 | $0.053592 |
| Solo revision | 12/12 | 0 | 0 | $0.053824 |
| Solo final | 12/12 | 0 | 0 | $0.048548 |

The primary mean N-minus-C loss difference is **0**. The secondary mean
S-final-minus-C difference is **0**. All twelve paired differences are zero.
Both independent drafts agreed on the action in 12/12 states. Review changed
no action, corrected no error and introduced no harm. These statements concern
buy/finish and item selection, not identical wording of explanations.

| State | Family | Original / remaining wallet | Action chosen at all seven stages |
|---|---|---:|---|
| 0 | direct | 6 / 6 | buy D2 |
| 1 | complementary | 6 / 6 | buy P2R and P2T |
| 2 | source_check | 4 / 4 | buy SOURCE |
| 3 | direct | 6 / 5 | buy D2 |
| 4 | complementary | 4 / 3 | buy P1R and P1T |
| 5 | source_check | 3 / 1 | buy CACHE |
| 6 | direct | 3 / 3 | buy D2 |
| 7 | complementary | 6 / 6 | buy P2R and P2T |
| 8 | source_check | 3 / 3 | buy SOURCE |
| 9 | direct | 4 / 3 | buy D2 |
| 10 | complementary | 6 / 4 | buy P1R and P1T |
| 11 | source_check | 3 / 2 | buy SOURCE |

The broader population retained states where stopping is optimal, but this random
sample did not yield a case where the selected action was finish. No replacement
was made to force such a case. Repeated action choices across profiles are not
additional independent task families.

## Costs and accounting

Actual campaign spend was **$0.359188**, with 89,633 total provider-reported tokens,
84 unique settled receipts, zero unresolved charges and 674 hash-chained records.
No account balances or credentials are included in the published ledger.

Logical three-call costs were N $0.153898, C $0.153220 and S $0.155964. N and C
both include the same A/B generation costs, so these logical costs overlap and
must not be added to obtain campaign spend. The final-review price differences
reflect realized token use, not a proven architecture cost advantage. N includes
an intentionally unseen draft as an experimental control. Evidence units are
separate from dollars, and no real evidence purchases were executed in this test.

## Verification

The frozen replay analyzer reconstructed every request and normalized output,
verified the hash chain and reconciled reservations, wire responses and receipts.
Source signatures and hashes remained valid. The independent verifier expanded
latent-fault masses directly from public scenarios and recalculated conditional
posterior gaps and optimal continuations for all 84 decisions. It shares the
public scenario compiler but does not use the original posterior/action scorer.
It confirmed both quality regret and quality-tied excess spend for every decision.
Before use it also agreed on 192 fixture actions across 36 development cells.

The results file is bound by SHA-256 to the ledger and release; the independent
verification binds the results, ledger and verifier source. No historical source,
prepared state or signed protocol was edited. New analysis files only reproduce
and summarize saved records; they cannot initiate paid calls.

## Interpretation and next step

The proposal/review mechanism operated as intended, unlike the earlier rotating
team schedule that seldom involved a second participant. Yet the independent
proposals already agreed and were optimal in every sampled state. The stronger
solo revision process also had nothing to improve. The lack of quality headroom
therefore remains after the broader fixed-state sampling step.

Treat this as a useful negative development result and stop automatic expansion
of this transparent acquisition benchmark. Do not generate evaluation seeds,
claim significance from zero differences, or select harder cases solely because
a solo model fails. If the practical aim is choosing evidence in these finite
public models, the exact planner already supplies that solution.

A further collaboration study needs a distinct, independently motivated research
question—such as whether agents with genuinely complementary information can
combine it correctly—and fair controls for the total information and compute
available. That would be a new design, not a promoted evaluation or a rerun paid
from this campaign's unused ceiling. No further spending is initiated here.

## Artifacts

- [Signed release](COLLABORATION_REVIEW_PILOT_20261208_RELEASE.json)
- [Prepared states and source freeze](COLLABORATION_REVIEW_PILOT_20261208_PREPARED.json)
- [Complete results](COLLABORATION_REVIEW_PILOT_20261208_RESULTS.json)
- [Independent verification](COLLABORATION_REVIEW_PILOT_20261208_VERIFICATION.json)
- [Request/response ledger](collaboration-review-pilot-20261208.jsonl)
- [Descriptive analysis code](../collective_lab/collaboration_pilot_analysis_v1.py)
- [Independent verification code](../collective_lab/collaboration_verification_v1.py)
- [Frozen pilot plan](../COLLABORATION_REVIEW_PILOT_PLAN_20261208.md)
