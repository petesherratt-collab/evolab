# Offline proof contract completed — 4 December 2026

The bounded reporting step is complete. A terminal proof/abstention contract and
deterministic-only comparator are implemented and checked offline. No model call,
new evaluation seed, live integration or automatic promotion was made. Additional
provider spending: **$0**. Historical sources, reports and scores are unchanged.

## What is now specified

The model may submit one structured certificate or explicitly abstain. The
verifier checks all complete acquired core pairs and constructs every final field
from the same verified result. A rejected certificate yields no report; it is
never silently repaired with the deterministic answer. Unsupported and unresolved
packets, bad public inputs, model abstentions and rejected responses have distinct
recorded states. There are no retries or fallbacks.

The contract includes scope, exact response fields, the trust boundary, future
provider-failure handling, coverage denominators, non-answer penalties and cost
accounting. A future paid comparison still requires a separate frozen evaluation
and precision plan, fresh seeds after that freeze, and an approved dollar ceiling.

## Existing-data baseline check

The frozen release/source commitments, ledger and acquisition replay were checked
before evaluating each of the **72 acquisition episodes once**, rather than
counting their A/C/D final reports as independent evidence. These are 36 task
blocks. Only the public task and purchased packet entered the solver; the exact
private-world oracle was used separately to score its output.

| Outcome | Episodes |
|---|---:|
| Supported and accepted | 16 |
| Accepted posterior agrees with independent oracle | 16 |
| Outside the narrow supported scope | 56 |
| Model-generated certificates evaluated | 0 |

Coverage is **16/72 = 22.2%**, spanning eight task blocks. Accepted posterior loss
is zero to numerical precision. The all-assigned decision loss is **1.555556**
when every non-answer receives the contract's explicit penalty of 2. This separate
metric prevents perfect supported-case accuracy from hiding low coverage; it is
not a retrospective change to the previous LLM scores. The 56 unsupported cases
are not incorrect claimed posteriors, and are not counted as correct answers.

Local solver wall/CPU times and input/source hashes are in the machine-readable
audit. Timings are a small single-machine development measurement, excluding
source verification, replay, oracle scoring and historical acquisition. Zero new
provider cost does not make the previously acquired evidence free.

Eighteen focused checks passed: nine new contract tests and nine existing verifier
tests. They cover the independent known target, wrong-regime rejection without
fallback, explicit abstentions, malformed/duplicate JSON, response-size limits,
forbidden overrides, boolean bits, omitted/duplicate pairs, false wiring and
sets, missing references, unsupported classes/models, malformed public inputs,
input immutability, and candidate/pair/set ordering.

## Interpretation and stopping point

This deterministic baseline solves the supported reporting problem without an
LLM. A certificate-producing LLM can match that answer but cannot improve the
same verifier's calculation on the same packet. The offline constructed example
is not evidence that a model can reliably produce certificates. There is no new
generalization claim, primary-study success or collective advantage here.

Stop expanding this reporting repair. The next useful work is an **offline
acquisition research design**: define evidence-selection quality and cost, retain
strong single-agent and deterministic comparators, and decide whether a team has
a measurable opportunity to help. Recent fixed-evidence ties and universally
sufficient acquisition packets make another unchanged paid comparison unhelpful.
Evolutionary selection remains a separate research strand.

## Artifacts

- [Full contract and failure/cost accounting](../CAUSAL_1_6_RELATIONAL_PROOF_CONTRACT.md).
- [Terminal implementation and deterministic baseline](../collective_lab/relational_proof_contract_v1.py).
- [Machine-readable audit and episode outcomes](CAUSAL_V16_RELATIONAL_PROOF_CONTRACT_AUDIT_20261204.json).
- [Offline audit implementation](../collective_lab/relational_proof_contract_audit_v1.py).
- [Contract tests](../tests/test_relational_proof_contract_v1.py).

Reproduce without provider calls, using a new output path:

```sh
python3 -m collective_lab.relational_proof_contract_audit_v1 --output /tmp/relational-proof-recheck.json
python3 -m unittest tests.test_relational_proof_contract_v1 tests.test_relational_report_guard_candidate -v
```
