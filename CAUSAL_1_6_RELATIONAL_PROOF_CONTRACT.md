# Relational proof and abstention contract v1

Status: offline development contract, 4 December 2026. No paid execution,
new evaluation seeds, automatic promotion, or historical score changes.

## Purpose and stopping point

Prevent a correct checked calculation from being turned into inconsistent final
fields. This is a new verifier-assisted method, not a repair to historical model
answers. Finish this bounded reporting contract before returning to the research
question. Do not expand it to more task classes or launch another model study as
part of this step.

The verifier itself solves the supported public-rule problem. A deterministic-only
baseline is therefore mandatory: a model certificate cannot improve the verified
answer on the same supported packet; it can only match it, abstain, or fail.
An eventual benefit of a model must come from a separately measured capability,
such as evidence selection, or a task outside this narrow solver's scope.

## Inputs and coverage

Inputs are the trusted frozen v1.6 public task and the actually acquired evidence
packet. No hidden fault, oracle posterior, private world, acquisition history,
other model's answer, or audit label enters either method. The harness must verify
generator/source provenance and packet identity; the text parser is not a general
validator of arbitrary or adversarial probability-model descriptions. No tools or
instructions embedded in evidence are executed.

Supported: easy/moderate relational tasks, five distinct equal-prior candidates,
independent fair reference phases, and the disclosed symmetric shared regime
reliability. Every complete acquired core pair 1–3 must be used. Its reference
phase XOR trace phase selects a disclosed candidate set. All selected sets must
intersect at exactly one regime. Apply the shared reliability once, preserving
uncertainty about the latent fault. A partial packet is acceptable if its complete
pairs already resolve that regime; missing references are never assumed zero.

Excluded: additive and coordination-trap tasks, hard relational branches,
changed probability models, arbitrary external task text, ambiguous/unresolved
signatures, malformed mappings and unknown evidence. Pair 4, correlated duplicates
and ancillary clues do not extend this solver's scope. The frozen generator's
dependencies justify their treatment; a changed generator needs a new contract.
An empty intersection is also unresolved, not an invitation to pick a candidate.

## Exact response contract

One UTF-8 JSON object, at most 16,384 bytes. No Markdown fences, trailing prose,
duplicate keys, NaN/Infinity constants, or extra fields. A proof has this form:

```json
{
  "contract": "relational-proof-v1",
  "action": "prove",
  "certificate": {
    "pairs": [
      {
        "pair": 1,
        "reference_id": "E14",
        "trace_id": "E07",
        "xor": 1,
        "compatible_candidates": ["controller_timing_fault", "none_of_the_above"]
      },
      {
        "pair": 2,
        "reference_id": "E02",
        "trace_id": "E19",
        "xor": 0,
        "compatible_candidates": ["circulation_loss", "controller_timing_fault", "sensor_bias"]
      }
    ],
    "observed_regime": "controller_timing_fault"
  }
}
```

This is the known regression example, not a new model response. Pair and set
order do not affect verification. Pair numbers and XOR bits must be integers,
not booleans. Duplicate pairs/sets, omitted complete pairs, false wiring, wrong
XORs, invented sets, and a contradictory regime are rejected. The verifier
constructs diagnosis, probabilities, citations and explanation from its checked
calculation. Independent rationale, probability or diagnosis overrides are banned.
The tied strongest alternative is selected in public candidate order; this has
no effect on the diagnosis, posterior or score.

The only alternative response is:

```json
{"contract":"relational-proof-v1","action":"abstain","reason":"unable_to_prove"}
```

Allowed reasons: `insufficient_evidence`, `unsupported_task`, `unable_to_prove`.
These are recorded model assertions, not verified descriptions of the packet.
An unnecessary abstention on a supported, solvable packet still counts.

## Terminal states and failure policy

All terminal records contain `contract`, `status`, `reason`, and `report`.
Only `accepted` contains a report; every other state has `report: null`.

| Status | Meaning | Handling |
|---|---|---|
| accepted | Deterministic solution or verified certificate | Retain generated report and score it independently |
| unsupported | Class, band or public model outside scope | Stop before requesting a certificate |
| unresolved | Complete acquired core pairs do not uniquely resolve a regime | Stop; no fabricated answer |
| invalid_input | Malformed public task, evidence or mapping | Record input/harness fault and investigate |
| abstained | Valid explicit model abstention | Preserve reason and any incurred cost |
| rejected | Malformed or contradictory model response | Preserve raw response and reason; no corrected report |

Unexpected implementation exceptions must surface as harness failures, not be
silently converted into model abstentions. A future launcher must record API
errors, timeouts, truncation, missing responses, and budget-blocked calls as
separate operational outcomes with no accepted report. Truncated responses are
not passed to the checker even if their text happens to parse. This module does
not implement a provider adapter or authorize a request.

**Retries: zero. Fallbacks: zero.** No automatic regeneration, extra evidence,
switch to D, or substitution of the deterministic answer after rejecting a
certificate. A later retry policy would be a different method, frozen before
evaluation with an attempt limit and dollar ceiling. It must retain all attempts,
include all costs, and report first-attempt and final outcomes separately.

## Comparator and measurement contract

Compare three clearly attributed final-stage methods on identical packets:
the chosen frozen LLM reporting method, the certificate plus verifier method,
and the deterministic-only solver. Acquisition is held fixed for that comparison.
The deterministic arm constructs its own certificate internally; those certificates
are never counted as model successes. The implementation shares the verifier's
public calculation intentionally; independent oracle scoring tests its correctness.

Record task/episode/method identity, public-input hash, eligibility state, raw
response where applicable, terminal state/reason, generated report, source hashes,
attempt/request IDs, tokens, provider receipts, and local compute/latency. Keep
private scoring labels in the evaluator only. Count all assigned episodes, not
just accepted reports. Report:

1. Scope coverage and acceptance coverage, with denominators and status counts.
2. Posterior squared-error loss among accepted reports (undefined if none).
3. A separate conservative all-assigned decision loss: posterior squared error
   for an accepted report, **2** for any non-answer, including unsupported,
   abstained, rejected, operational failure, or budget block. This is an explicit
   non-answer penalty, not a claim that an abstention issued a probability vector.
4. Correct accepted answers divided by all assigned episodes, plus false
   acceptance and subgroup counts. A support-restricted table is secondary and
   its eligibility rule must be set before outcomes; never hide non-answers.
5. Final-stage and end-to-end resource use separately. The solver makes zero
   inference calls but still consumes local compute and inherits acquisition
   costs. Shared historical acquisition is not billed again by this offline audit.

For any future paid experiment reserve the worst-case request charge before each
call against a separately approved campaign ceiling. Malformed/rejected/abstained
answers and retries, if newly allowed, still cost money. Unsettled charges retain
their reservation and stop new calls until reconciled. Record actual spend once
per shared acquisition; show its attributed cost for each hypothetical end-to-end
method without claiming the same purchase was made multiple times.

Episodes from the same task are correlated. Any future inference plan must use
task blocks, prespecify the primary contrast and precision rule, and be frozen
before fresh evaluation seeds. This contract is not such an evaluation plan.

## Offline acceptance and conclusion

Use existing development data only. Verify frozen source commitments and ledger,
replay acquisition, and count each acquired packet once per episode, not once per
historical A/C/D final. Compare accepted deterministic reports with the independent
exact acquired-evidence posterior in the audit layer. Exercise rejection,
abstention, unsupported/unresolved inputs, ordering and size/JSON boundaries.
This checks implementation on known data; it cannot establish fresh generalization
or collective advantage. Preserve all historical reports and scores.

Implementation: [terminal contract and deterministic baseline](collective_lab/relational_proof_contract_v1.py).
Reproduction: `python3 -m collective_lab.relational_proof_contract_audit_v1 --output /tmp/relational-proof-new.json`.
Checks: `python3 -m unittest tests.test_relational_proof_contract_v1 tests.test_relational_report_guard_candidate -v`.

Stop this reporting subproject once those checks pass. The next research-design
step is an offline decision about measurable evidence-selection quality/cost,
including a deterministic acquisition comparator where available. The existing
fixed-evidence ceiling gives no basis for paying for another unchanged team
comparison. Evolutionary selection remains a separate programme.
