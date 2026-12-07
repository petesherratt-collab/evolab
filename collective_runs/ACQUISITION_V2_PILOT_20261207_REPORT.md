# Acquisition v2 pilot — 7 December 2026

The bounded pilot completed successfully: **six paired tasks, twelve valid
episodes, fifteen paid requests, and $0.065578 confirmed spend against a $1 cap**.
There were no retries, invalid responses, token-limit failures or unresolved
charges. Both model conditions tied on evidence quality in every task. This is
an operational success, not evidence of a collective advantage or equivalence.

The main experimental limitation is clear: **five of six team episodes used only
one participant**. Only one reached a second participant, whose action was to
finish after the first purchase already resolved the regime. This small run
therefore exposed very little substantive collaboration.

## Scope and execution

The protocol, source hashes and allocation were signed before drawing six
development worlds. Each world was sampled using rational integer tickets from
the full public distribution, without selecting for errors or interesting results.
The solo and rotating-team conditions used the same sampled world and wallet.
Task order was interleaved across families, and first-arm order alternated.

Profiles were known development cases from the offline revision, not fresh
evaluation layouts. The model was `openai/gpt-6.1-sol`, pinned to OpenAI through
OpenRouter, with medium reasoning and the same limits in both arms. Only the
structured buy/finish interface was exposed; no code, web, exact-planner or
posterior tool was provided. All generative rules and prices were public.
There was no final diagnosis call and no forced minimum number of decisions.

The $1 operational ceiling was communicated before launch. Every call had a
durable cost reservation, pinned-endpoint price check and settlement before the
next call. Actual spend was about **6.6 cents**, substantially below the planning
allowance. The unused allowance does not authorize another campaign.

## Paired outcomes

Gap is squared distance between the ideal posterior from purchased evidence and
that world's full-information posterior. Lower is better. Zero means no relevant
information is missing; it does not make the true latent fault certain.

| Task | Family/profile | Wallet | Solo gap | Team gap | Solo evidence spend | Team evidence spend | Solo/team requests |
|---|---|---:|---:|---:|---:|---:|---:|
| 0 | Direct / 0 | 4 | 0.281250 | 0.281250 | 3 | 4 | 2 / 1 |
| 1 | Direct / 2 | 6 | 0 | 0 | 2 | 2 | 2 / 2 |
| 2 | Complementary / 0 | 3 | 0 | 0 | 3 | 3 | 1 / 1 |
| 3 | Complementary / 2 | 6 | 0 | 0 | 6 | 6 | 1 / 1 |
| 4 | Source check / 0 | 4 | 0.281250 | 0.281250 | 4 | 4 | 1 / 1 |
| 5 | Source check / 2 | 6 | 0 | 0 | 6 | 6 | 1 / 1 |

| Aggregate | Solo | Rotating-team condition |
|---|---:|---:|
| Valid episodes | 6/6 | 6/6 |
| Fully information-sufficient packets | 4/6 | 4/6 |
| Mean gap | 0.093750 | 0.093750 |
| Mean evidence spend | 4.000000 | 4.166667 |
| Paid requests | 8 | 7 |
| Tokens | 8,268 | 7,401 |
| Provider spend | $0.034064 | $0.031514 |

The prespecified descriptive mean single-minus-team loss is **0**. Six paired
observations do not establish statistical equivalence, universal reliability or
expected equality over the population. No p-value or confirmatory interval is
reported. The two nonzero gaps arise in limited-wallet cases; they are not invalid
answers, and this experiment did not score a model-generated diagnosis.

## What the purchases show

In direct task 0, the solo investigator bought the three-category test first.
Its outcome placed the regime in a group where the cheap noisy screen could not
add information, so it stopped after spending three units. The team's first
participant bought both tests together for four units. Both obtained the same
posterior on this world; the team spent one unnecessary evidence unit but used
one fewer model call. This illustrates the distinction between evidence cost and
inference cost, not an unconditional cost advantage for either architecture.

In direct task 1, both bought the cheaper three-category test and stopped because
the sampled outcome uniquely identified the regime. The team handed that simple
finish decision to a second participant. It did not need to reconcile independent
proposals or make a difficult subsequent purchase.

Both conditions bought the complete informative pair in each complementary case,
including the full six-unit pair where the myopic heuristic could spend its money
on partial information. For the low-budget source case, both chose the physical
reading despite its unresolved calibration; it was more valuable than pursuing
the low-freshness cache. With six units, both bought the calibrated physical pair.
These are sensible choices under the disclosed model, made predominantly in one
decision by a single model instance in each condition.

## Deterministic comparisons

The following baselines were simulated on the **same six sampled worlds**. Random
selection is the exact expectation over its permitted action choices, conditional
on each selected world. These values are separate from population expectations.

| Policy | Mean realized-world gap | Mean evidence spend |
|---|---:|---:|
| Cheapest package | 0.270793 | 3.333333 |
| Random feasible package | 0.203802 | 4.108796 |
| Bundle-aware gain per cost | 0.168750 | 2.500000 |
| Solo model | 0.093750 | 4.000000 |
| Rotating-team model condition | 0.093750 | 4.166667 |

Both model conditions had lower observed gap than these heuristics on this sample.
Their improvement over gain-per-cost came from the full-budget complementary
case and low-budget source-check case. They also spent more evidence units than
that heuristic. These six known-profile cases do not establish general model
superiority, and the simple baselines use the restricted package libraries
disclosed in the revision.

The exact public planner's **population expected** optimum is retained separately
for each cell in the results JSON. A fortunate sampled outcome can give less
realized loss than that expectation; this is not a model beating the optimum.
In particular, the ternary observations happened to identify the regime fully
in tasks 1 and 2. Do not pool expected-optimum values and realized losses as though
they were the same kind of measurement.

## Verification

Before signing, **36 automated checks passed**, including eight pilot-specific
checks, eight revised-model checks and inherited bounded-launcher checks. They
covered full mock replay, the $1 stop, unresolved-charge blocking, no automatic
resume, malformed-action penalties, source/price changes, private-input separation,
sampling reproducibility and atomic affordability.

After completion, the analyzer verified the signed sources and release, replayed
all twelve episodes, reconstructed their requests, compared raw responses and
reported completions, checked pinned model/provider controls, and reconciled all
fifteen unique requests and receipts. The ledger has 146 hash-chained records.
An independent calculation expanded latent-fault masses directly from the public
scenarios and reproduced all twelve scores and evidence costs without using the
frozen episode scorer or `PublicPlanner.belief`. No historical score was changed.

## Conclusion and next decision

The launcher, spending control and acquisition scoring worked. The revised tasks
can reward lookahead, and both model conditions handled these sampled choices
well. **The pilot did not demonstrate a collective advantage and barely exercised
multi-participant work.** More repetitions of this same schedule would mostly
measure strong one-shot decisions under different role framing.

Do not automatically enlarge the run. Before another paid collective comparison,
specify what actual interaction is being tested: consequential staged decisions
or independent proposals and review, with a solo condition receiving a matched
opportunity to revise. Check that the task naturally calls for that interaction;
do not add paid filler turns merely to make every participant speak. Preserve
valid early stopping and account for any added calls and evidence cost.

If the objective is simply to choose evidence well in these finite public models,
the exact public planner is already a solution. A further LLM study needs the
separate research rationale above. No new pilot, evaluation seeds, automatic
promotion or further spending has been initiated from these results.

## Artifacts

- [Frozen pilot protocol](../ACQUISITION_V2_PILOT_PROTOCOL.md).
- [Signed source/design blueprint](ACQUISITION_V2_PILOT_20261207_BLUEPRINT.json).
- [Signed $1 release and sampled development tasks](ACQUISITION_V2_PILOT_20261207_RELEASE.json).
- [Complete results and deterministic comparisons](ACQUISITION_V2_PILOT_20261207_RESULTS.json).
- [Independent score and receipt verification](ACQUISITION_V2_PILOT_20261207_VERIFICATION.json).
- [Complete request/response ledger](acquisition-v2-pilot-20261207.jsonl).
- [Pilot runner and replay analyzer](../collective_lab/acquisition_pilot_v2.py).
- [Independent verification code](../collective_lab/acquisition_pilot_verification_v2.py).

Read-only analysis can be called through `load_plan()` and `analyze(plan)` in the
pilot module. The analysis CLI refuses to overwrite the existing results artifact.
Never rerun paid calls to reproduce this analysis.
