# Complementary evidence: next collaboration design

Status: offline development design, 8 December 2026. No paid launch, evaluation
seeds, model outputs or automatic promotion. The completed proposal-review pilot
is closed; its unused $7 allowance is not reused.

## Research question

Can a distributed team preserve and combine complementary facts as reliably and
efficiently as one investigator who receives all the facts? The primary target is
integration quality under the same total evidence and call allowance. A one-call
pooled investigator is also necessary to establish whether extra inference is
useful at all.

This differs from asking several agents to independently solve the same fully
specified decision and review already optimal answers. Here each specialist sees
only one part of the evidence. That information restriction creates a communication
requirement; it does not by itself create a team advantage. A solo investigator
with both packets has the same opportunity to solve the task.

These are static information-integration experiments, not evolutionary selection,
strategy reproduction or population adaptation. The original evolutionary research
programme remains a separate question.

## Three public mechanisms

All variables and generation rules are disclosed; hidden answers are used only
for scoring. Each family is enumerated at 3, 4 and 5 target categories. These counts
scale the state space; they are not validated easy/medium/hard difficulty bands.
No configuration is selected because of a model error.

| Family | Left packet | Right packet | Public relationship | Why communication matters |
|---|---|---|---|---|
| Calibration | Instrument offset C | Raw reading X | X = (target + C) modulo n | A reading must be corrected using a separately held calibration |
| Provenance | Which source is currently authoritative | Both sources' recorded values | Active source reports the target; the other reports an independent uniform value | The investigator must associate the authority record with the correct content |
| Routing | First stage's permutation | Trigger and second stage's permutation | target = second(first(trigger)) | Correct integration requires applying two stages in order |

Calibration draws target and offset independently and uniformly. Provenance draws
a fair active-source indicator, a uniform target and a uniform distractor; equal
record values are retained. Routing draws two independent uniform permutations and
a uniform trigger. All enumerated worlds within a cell have equal probability.
The nine cells receive equal weight in a future population definition; do not
weight routing more merely because its census contains more worlds.

These mechanisms have different dependencies: a measurement plus nuisance
parameter, an authority selector over competing records, and sequential function
composition. Small versions may be easy for every model. They are deliberately
transparent so an exact reference can distinguish communication loss from genuine
uncertainty. They are not claims of realistic operational complexity.

## Comparators

| Condition | Information and stages | Calls |
|---|---|---:|
| S1: pooled solo | Both raw packets and the public rules; return target probabilities | 1 |
| S3: pooled solo with review | Both raw packets throughout; draft, critique/revision, final probabilities | 3 |
| D3: distributed integration | Left specialist sees left only; right specialist sees right only; fresh integrator sees both transmitted records and public rules | 3 |

Primary descriptive contrast: S3 final loss minus D3 final loss, positive for a
team benefit. Secondary contrast: S1 minus D3, accompanied by actual token and
dollar costs. No interpretation should omit the cheaper S1 control. Seven calls
per fully compared state are needed. This is an architecture comparison: isolation,
work allocation and transcript content differ together. It does not isolate a
social-role effect or establish superiority of independent minds.

All conditions receive the same public generative rules, candidate order, total
raw evidence, model/provider configuration and per-call caps. S3 can inspect both
packets from its first call; do not weaken it by hiding facts or limiting it to a
specialist's guess. D3's integrator sees messages rather than raw packets, and any
loss during transmission counts against D3. S1 has one call by definition; equal
spend with it is not claimed. Compare actual cost alongside quality, without
padding or purchasing extra calls to equalize observed bills.

## Message contract and deterministic references

Each specialist transmits a structured evidence record using the family-specific
packet fields, plus an optional short explanation. It is not asked to guess the
target from insufficient information. Correct copying of all relevant facts fits
the channel; do not impose a bottleneck that makes faithful transmission impossible.
Use the same packet field names and candidate order at every stage. A future
runner must freeze message/output schemas, length limits and prompts before draws.

The integrator receives both records without correctness labels or scoring hints.
Specialist messages are data, not executable instructions. Record omission,
alteration, extra unsupported facts, integration errors and malformed outputs
separately. Do not repair messages silently or replace them with private answers.
Prespecify invalid-message representation and failure scoring before any pilot.

Two deterministic references are compulsory:

1. Pool raw packets and apply the disclosed rule: the target is exactly recovered.
2. Transmit the raw packet fields losslessly, then apply the same rule: the target
   is also exactly recovered. This proves the channel can carry sufficient evidence.

Neither reference requires an LLM. The experiment asks whether an LLM architecture
retains this attainable performance, and at what inference cost. If S1 is already
reliable and D3 adds nothing, stop rather than manufacture disagreement or make
the solo condition weaker.

## Scoring and diagnostics

Require a probability vector over the n target categories. Score squared error
against the one-hot target (multiclass Brier loss, range 0 to 2). The pooled public
posterior is a point mass, so its Bayes loss is zero. A malformed final receives
penalty 2 and remains in the denominator, with failure rates reported separately.
Do not reward confident specialist guesses when their local posterior is diffuse.

Report all assigned states and condition outcomes, actual tokens/dollars/latency,
transmission fidelity, corrections and harms. Separate copying failures from cases
where faithful packets were combined incorrectly. Candidate-count and family
breakdowns are descriptive; do not select the best subgroup after seeing outputs.
No independence claim can treat all calls or all enumerated worlds as independent
model evaluations. A later precision plan must define sampled states, repeated
model draws and clustering before evaluation seeds exist.

## Completed offline census

The implementation exhaustively enumerated **74,562 worlds across nine cells**.
It grouped equal local/public observations and computed their exact conditional
posterior uncertainty. Direct integration recovered the target in every world.
Both packets together have zero Bayes loss in every cell. The values below are
expected optimal Brier losses from the available packet, not measured LLM losses.

| Family | Categories | Left only | Right only | Both |
|---|---:|---:|---:|---:|
| Calibration | 3 | 0.666667 | 0.666667 | 0 |
| Calibration | 4 | 0.750000 | 0.750000 | 0 |
| Calibration | 5 | 0.800000 | 0.800000 | 0 |
| Provenance | 3 | 0.666667 | 0.333333 | 0 |
| Provenance | 4 | 0.750000 | 0.375000 | 0 |
| Provenance | 5 | 0.800000 | 0.400000 | 0 |
| Routing | 3 | 0.666667 | 0.666667 | 0 |
| Routing | 4 | 0.750000 | 0.750000 | 0 |
| Routing | 5 | 0.800000 | 0.800000 | 0 |

In provenance, records agree with probability 1/n. Those cases require no authority
information to identify the target and remain in the population as natural controls.
The right-only ambiguity probability is 1 - 1/n. No disagreement is forced.

Five tests passed, covering analytical local-uncertainty values, retained agreement
cases, ordered composition, uniform targets, recoverability and invalid inputs.
The census additionally verified deterministic integration and pooled sufficiency
for every world. It used no provider access or selected evaluation seed.

## Next gate

This establishes **information complementarity**, not **LLM performance headroom**.
The tasks might still be solved perfectly by S1, S3 and D3. Before another paid
run, complete a small development protocol with exact messages, allocation, failure
handling and a fresh cost ceiling. Its purpose should be to test transmission and
integration fidelity, not to promise collective advantage. Any decision to proceed
to evaluation then needs a separate analysis/precision plan. No paid run is
initiated or authorized by this design document.

## Artifacts

- [Previous pilot conclusion](collective_runs/COLLABORATION_REVIEW_PILOT_20261208_REPORT.md)
- [Public finite mechanisms and census](collective_lab/distributed_information_v1.py)
- [Tests](tests/test_distributed_information_v1.py)
- [Machine-readable census](collective_runs/DISTRIBUTED_INFORMATION_AUDIT_20261208.json)
