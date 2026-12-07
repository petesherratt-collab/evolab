# Acquisition v2 bounded development pilot

Status: user requested the pilot ("Ok let's go with the pilot"). Operational scope
is six paired development tasks, twelve episodes, and a **$1 total ceiling**,
communicated before model calls. This is a new cap, not reuse of an older campaign.
The cap may stop the run before its schedule completes. No automatic cap increase,
retry, evaluation promotion or evaluation seed generation is permitted.

## Allocation and interpretation

Freeze this protocol and its source hashes before sampling the development worlds.
Fixed cells, selected to cover partial and full-reference budgets:

| Task | Family | Public profile | Evidence wallet |
|---|---|---:|---:|
| 0 | direct | 0 | 4 |
| 1 | direct | 2 | 6 |
| 2 | complementary | 0 | 3 |
| 3 | complementary | 2 | 6 |
| 4 | source_check | 0 | 4 |
| 5 | source_check | 2 | 6 |

These are known development profiles, selected after the offline feasibility
screen; there is no fresh-profile generalization claim. Sample one regime/nuisance
world per cell from its full declared distribution using committed development
seed domains and rational integer tickets. Do not filter for interesting outcomes,
alias errors or policy wins. Both model conditions receive the same selected world.
Use the fixed interleaved task order [0, 2, 4, 1, 3, 5], alternating which condition
goes first. No condition sees the other one's observations or decisions.

The single investigator has all four perspectives at every decision. The team
rotates information value, dependencies, cost/opportunity and stopping perspectives,
starting at task_index modulo four, while retaining shared purchase history.
This comparison changes framing and perspective scheduling. It does not isolate
communication as a causal treatment or represent parallel independent minds.

## Public interface and compute

Every request supplies the full public specification (including partitions,
probabilities, equations, item prices and reference route), purchased observations,
shared action history, wallet, decision allowance and common objectives. No chosen
world, seed, realized regime, private score, oracle advice or other arm's history
enters the request. Candidate labels correspond to public index order.

The model may return `buy` with unique item IDs, or `finish` with an empty item
list, plus a reason of at most 500 characters. No final diagnosis call is made.
An atomic purchase must fit the evidence wallet; previously owned items cost zero
but a repeated-only buy still consumes a decision. Invalid JSON, invalid IDs,
duplicate IDs, inconsistent action shape or an over-budget action ends the episode
as a scored failure. No hidden correction or automatic retry is allowed.

Both arms use **openai/gpt-6.1-sol**, pinned to the OpenAI endpoint on OpenRouter,
medium reasoning, no provider fallback, up to 1,800 completion tokens per request,
30,000 total tokens per episode, and **six decision requests including finish**.
If six valid buys are used, the harness closes acquisition without another call.
It may close earlier when no unowned item is affordable, using only public prices.
There is no paid final report and no minimum call/token padding.

The only model action interface is buy/finish. Neither arm gets a code executor,
web search, exact-planner tool or direct posterior tool. Both get identical public
rules. Deterministic comparators implement calculations locally; their computing
resources are distinct and are not claimed to match LLM inference expenditure.
The exact public planner remains an expected-quality benchmark, not something a
model can systematically outperform under this model.

## Score and analysis fixed before worlds

For an acquired packet E, compute q(E) from the public joint model and compare it
with q(F) for that world's complete information. Primary descriptive loss is
`sum_c (q(E)[c]-q(F)[c])²`; smaller is better. It is not the model's submitted
probability vector. Full regime knowledge still leaves the .8/.05 fault ambiguity.

Assign loss 2 to invalid/unfinished model responses, token-limit failures,
provider failures and budget-blocked or unstarted conditions. Preserve the actual
packet gap separately where available. A valid finish or decision-limit closure
receives its actual gap. Never discard failures or silently substitute a baseline.
Missing requests due to an interrupted campaign are distinguished from observed
model errors. Primary paired direction is single-minus-team loss, averaged over
six task blocks, reported alongside every pair and completion counts.

For each selected world, simulate cheapest, random-package (exact expectation over
its action choices), and bundle-aware gain-per-cost on that same world. These
policies choose from public belief states only; the environment reveals purchased
values. Separately report the exact planner's *population expected* optimum for
the cell. A fortunate realized packet can have less loss than that population
expectation; do not call that a violation of optimality or mix the estimands.

This is an operational/development pilot: no p-values, confirmatory confidence
intervals, adequacy claim for six tasks, post-hoc success threshold or promotion.
Report evidence spend, API requests, actual dollars, tokens, stops, failures,
source/ledger verification, all pairs and both kinds of deterministic comparison.
One world per public profile cannot establish expected performance of either model
policy. A later evaluation needs a separate population and precision plan.

## Dollar ceiling, source checks and interruption

Current read-only endpoint check found input $2/million tokens, output $10/million,
and cache-write ceiling $2.50/million for the short prompts used here. The launcher
rechecks the pinned endpoint and price ceilings before each request, with a zero
request-fee ceiling. Long-context price overrides are outside the prompt bound.
No web-search tool is requested. A rough planning expectation is below $1 for this
small schedule; the hard cap, rather than that estimate, governs admission.

Maximum 72 requests. Reserve each call's conservative byte-based input allowance
plus its maximum output charge durably before sending it. Require actual usage
and receipt, and settle before another request. Unresolved charges block further
calls; a dollar-cap stop preserves the ledger. A byte estimate is conservative
admission control, not a tokenizer proof or guarantee about provider misbilling.
The historical uncapped account key is permitted with this local campaign cap;
no key settings are changed. Check available credit before launch. Never publish
credentials or account-balance metadata.

Freeze and sign the blueprint, selected tasks and executable release; check their
sources and hashes before client creation and each model call. Interrupted runs
require reconciliation and review, with no automatic restart or paid retry.
An already completed ledger cannot create new calls on a repeated launch.

Analyze by replaying all saved responses through the frozen episode logic,
reconstructing requests and scores, verifying raw responses and receipts, and
checking the hash-chain ledger. Publishing the protocol, release, ledger and
results to the existing project branch is within the standing project instruction.
