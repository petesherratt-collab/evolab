# Independent proposals and consequential review — development design

Status: offline design, 8 December 2026. This is not a signed launch plan,
evaluation registration, authorization to spend, or promotion of the previous
pilot. No new evaluation seeds are generated. Historical sources remain frozen.

The previous rotating-team pilot usually ended after one participant's purchase.
The new question is whether seeing a second independently produced proposal helps
a reviewer choose better evidence. A separate comparison asks whether this
architecture is useful against a strong solo process with the same call allowance.

## Unit and information boundary

Use a fixed public decision state: task specification, acquired observations and
remaining evidence wallet. Every condition receives exactly that state. Initially
use known development profiles; any later new population needs its own definition.
Do not let conditions acquire different observations before the scored decision:
that would change the information available and obscure the review comparison.

All generative rules, prices and permitted actions are disclosed. Selected hidden
worlds, exact action values and scorer outputs never enter model requests. The
exact planner is an offline benchmark, not an adviser. One pinned model/provider
and identical generation settings are used throughout; model choice and prices
must be specified in a future launch plan. No tools or external retrieval are needed.

Each proposal/final answer contains only `action`, `items`, and a short `reason`
(at most 500 characters), using the existing buy/finish interface. A valid finish
is allowed. A buy must acquire at least one new observation within the remaining
wallet. Short explanations are observable outputs, not private reasoning traces.

## Conditions and causal contrasts

| Condition | Process | Logical call allowance |
|---|---|---:|
| N: one-proposal review | Generate independent A and B; final reviewer sees only a preselected one | 3 |
| C: two-proposal review | Generate independent A and B; final reviewer sees both | 3 |
| S: continuing solo review | Draft, private critique/revision, final decision in a continuing transcript | 3 |

A and B use the same proposal prompt in isolated contexts and cannot see each
other. There are no assigned opposing opinions. The same two draft outputs are
reused for N and C within a state. Their final reviewers start fresh, receive the
same public state and final-review instruction, and cannot see each other's output.
The instruction permits endorsing, modifying or rejecting any supplied proposal.
Agreement and immediate finish remain valid; there is no requirement to change an
answer or to use every proposal.

N's visible proposal index is allocated before any outputs exist. C's display
order is independently counterbalanced before outputs. Neither selection depends
on correctness, disagreement, length or apparent quality. Reviewers receive only
the proposal objects, without author identities, condition names or oracle marks.
The proposal count is necessarily visible. `proposal_views` implements this
visibility rule; it is a data helper, not a paid experiment runner.

The primary paired contrast is N's decision regret minus C's decision regret;
positive means access to the extra proposal helped. This measures the effect of
additional proposal content, including its extra input tokens. It does not isolate
independence from verbosity or prove a benefit from social role labels.

S provides a practical stronger comparator: its second call checks the first
draft for missed dependencies, budget mistakes and alternatives, then the third
chooses the final action. The original draft and critique/revision remain visible
to that final call. S minus C is a secondary architecture comparison; independence,
scheduling and transcript content differ, so it is not a pure communication effect.

## Resource accounting

Use equal per-stage output/reasoning caps, equal three-call logical allowances and
the same evidence wallet. Set an input context limit large enough for the complete
public state and all allowed proposals/transcripts; do not silently truncate.
Record actual input, reasoning/output tokens, provider dollars, wall time and
evidence units separately. Equal caps do not mean equal realized tokens or prices.
Do not pad prompts or buy unnecessary calls to make spending look equal.

N deliberately pays for an unseen proposal as a mechanism control. It is not an
efficient deployment policy. Generating A and B once and then N/C reviews requires
four actual calls per state; the full N/C/S comparison requires seven. Count shared
draft charges once in campaign spend. For logical per-arm cost, attribute both
drafts to each N/C arm, clearly marked as overlapping costs that must not be summed.
S has its own three charges. Parallel A/B generation may change latency; record it.

The review calls are the intervention being studied, not extra acquisition turns.
A finish proposal does not trigger purchases; the assigned review still evaluates
that proposal. A later deployment policy with optional review would be a different
experiment and should account for its stopping decisions explicitly.

## Scoring and analysis

Score the chosen next action followed by an optimal public continuation within
the original wallet. Decision regret is its expected terminal posterior gap minus
the minimum attainable expected gap from the same starting state. Lower is better.
The planner minimizes quality loss first and expected evidence spend second.
This diagnostic isolates whether the next action sacrifices attainable quality;
it does not measure the model's entire future policy or its actual inference cost.

For quality ties within 1e-10, report excess expected evidence spend relative to
the cheapest quality-optimal continuation. Keep this secondary outcome separate
from quality: extra evidence units are not provider dollars. Numerical planner
ties use 12-decimal rounding. Invalid decisions receive loss 2 and remain in the
denominator; report their rate separately, since the penalty is not physical regret.
Malformed drafts must not be dropped or replaced with invented valid proposals:
a future runner must freeze a uniform failure representation and retry policy.

Report every assigned state and condition, including identical drafts, correct
drafts, invalid responses and harms. Record whether review corrects a suboptimal
visible draft, damages an optimal one, or changes an action without changing its
value. Proposal agreement is an intermediate observation, not the success metric.
Never condition the headline effect on post-generation disagreement or errors.
Do not claim reasoning causality from similarities in explanations.

Repeated draws from the same state and shared drafts are dependent. Keep paired
N/C outcomes together; any eventual interval/resampling scheme must respect the
independent unit defined in the population plan. Six known development states do
not support a confirmatory claim. Before evaluation seeds exist, register the
population, sampling unit, primary endpoint, meaningful effect, precision/sample
size calculation, multiplicity, failure handling and fixed stopping rule. A
significance threshold is not a target to tune the generator toward.

## Offline readiness check and next gate

The accompanying action-value audit replays the signed six-case pilot and scores
its twelve archived first decisions. Those calls were generated under the old
solo/rotating-team protocol; they must not be relabeled as independent A/B drafts,
review outcomes or evidence of the proposed treatment's effect. The audit uses
public probability distributions rather than the lucky sampled outcomes alone.

If the archived actions already preserve optimal attainable quality, this sample
offers no observed first-action quality error for review to repair. That is a
reason to stop automatic scale-up, not to fabricate disagreement or claim that
all future model draws will be optimal. Cost inefficiency may still be measurable.

The next design decision is whether the research target is evidence efficiency
on these transparent tasks, or quality improvement on a broader justified task
population. A broader population must represent real decision demands with
verifiable public structure, rather than being selected because the solo model
failed. Preserve ties and easy cases in its allocation. Any paid headroom probe
must keep all prespecified cases and cannot serve as its own fresh evaluation.

A future launch additionally needs exact state allocation, complete prompts and
failure handling, fixed call/token caps, current prices, a fresh dollar ceiling,
source checks and an explicit authorization. This document and its offline audit
do not satisfy or bypass that release gate. The previous pilot's unused allowance
does not carry forward.

## Related artifacts

- [Previous pilot findings](collective_runs/ACQUISITION_V2_PILOT_20261207_REPORT.md)
- [Public acquisition model](CAUSAL_ACQUISITION_REVISION_V2.md)
- [Offline action-value audit](collective_lab/collaboration_decision_audit_v1.py)
- [Audit tests](tests/test_collaboration_decision_audit_v1.py)
- [Audit results](collective_runs/COLLABORATION_DECISION_AUDIT_20261208.json)
- [Audit interpretation](collective_runs/COLLABORATION_DECISION_AUDIT_20261208_REPORT.md)
