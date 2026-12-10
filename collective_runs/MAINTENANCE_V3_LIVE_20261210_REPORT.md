# Revised pilot live entry point verified — 10 December 2026

The live-capable successor is implemented and an executable release is prepared.
The frozen offline v3 runner and previous results remain unchanged. **No paid run
was launched: actual spend $0 and zero real model repair attempts.**

## Preserved behavior and new controls

Accounting, provider pricing/quote logic, isolation, evidence tools, context policy
and role prompt are byte-identical to validated v3. An automated comparison also
checks that the engine changes are limited to its explicit execution-mode parameter
and transport guard. The offline-only flag is not spoofed to enable real calls.

The launch entry point checks the exact approved release digest and canonical
representation, frozen sources, expiry, settings, ceilings, order, pristine
workspaces and unused output path. It then verifies current endpoint prices,
credits and key allowance before the serial supervisor can issue requests.
Real and simulated transport modes are distinct; simulated requests are never
reported as actual paid calls. Approval is an explicit operator control, not an
independent authorization service.

The supervisor now implements the predeclared secondary diagnostic. After all
primary attempts close, unsubmitted edited artifacts are checked against saved
source hashes and baseline/task provenance, then evaluated once offline. Secondary
results remain separate, and primary outcomes are checked unchanged. Empty or
unavailable artifacts are labelled. No provider calls occur during this phase;
integrity or evaluator failure stops diagnostics and is reported.

## Validation evidence

Eight launcher checks passed, covering approval-digest rejection, canonical release
binding, output reuse, insufficient credit, mode separation, unchanged validated
components, diagnostic ordering/non-promotion, and edited-artifact integrity.

A complete ten-attempt simulation then ran through the same release approval,
preflight and supervisor entry used by the real CLI. Fake HTTP responses and a
network-denying patch prevented external calls. It used 102 simulated model
responses with known reference edits and synthetic usage, deliberately producing:

- Seven submitted passing repairs.
- One submitted unchanged-code negative control, correctly rejected.
- Two edited attempts deliberately left unsubmitted and stopped by resource limits.
  Both passed their secondary diagnostic after primary closure.

The expected synthetic primary count remained solo 4/team 3. That number is a
control outcome, **not model-performance evidence**. Both secondary successes were
kept out of that count. The journal verifies that no provider request followed
primary closure. Reuse of the consumed release was rejected. All ten real launch
workspaces remain pristine; all fixture edits occurred in separate disposable copies.

The seven positive submissions, negative submission and two secondary evaluations
all passed their 38 public regression tests: 380 final regression-test executions.
Acceptance correctly rejected the unchanged defective submission. These repeated
checks are not independent experimental samples or a full-repository-suite claim.

An initial fixture-helper import issue was corrected before validation started.
The final complete simulation and its hash chain reconcile. Historical v3, pilot-plan
and paid-result artifact freezes still verify unchanged.

## Executable release

The [release](MAINTENANCE_V3_LIVE_20261210_RELEASE.json) retains the reviewed plan:
ten attempts on M01–M05, GPT-6.1 Sol through the pinned OpenAI endpoint, one shared
$0.30 allowance per attempt and **$3.00 maximum for the campaign**. Token, call,
action, time, context and storage limits are unchanged. No automatic retry/resume,
budget expansion or promotion is enabled. Provider charges remain external; the
local bound assumes advertised prices and token maximums are honored, and stops
on an overrun or unknown charge rather than concealing it.

Release SHA-256:

`5be6b597d35d2d1869547aa0ccb3753e77bea73dc0e81f9607fe643844207012`

Preparation is not authorization to spend. The next operational step, after user
authorization for this exact release, is:

```sh
python3 -B maintenance_tasks/20261210/runner_v3_live/campaign.py execute-paid --plan collective_runs/MAINTENANCE_V3_LIVE_20261210_RELEASE.json --approved-plan-sha256 5be6b597d35d2d1869547aa0ccb3753e77bea73dc0e81f9607fe643844207012 --env-file /home/peter/evolutionary-strategy-lab/.env
```

The key is read locally and is not written into the journal. The fixed output path
is `/tmp/evolab-maintenance-v3-paid-20261210`; it is currently unused. The release
expires seven days after preparation, and prices/credit/source checks run again
at launch. No remaining implementation gate is claimed for this prepared release;
its real-model feasibility still has to be measured by the authorized pilot.

## Artifacts

- [Implementation and reproduction](../maintenance_tasks/20261210/runner_v3_live/README.md)
- [Revised protocol](../maintenance_tasks/20261210/v3_pilot/PROTOCOL.md)
- [Executable release](MAINTENANCE_V3_LIVE_20261210_RELEASE.json)
- [Validation summary and source bindings](MAINTENANCE_V3_LIVE_VALIDATION_20261210/validation.json)
- [Launcher unit checks](MAINTENANCE_V3_LIVE_VALIDATION_20261210/unit_tests.txt)
- [Full simulated campaign result](MAINTENANCE_V3_LIVE_VALIDATION_20261210/campaign/result.json)
- [Simulated journal](MAINTENANCE_V3_LIVE_VALIDATION_20261210/campaign/events.jsonl)
- [Artifact freeze](MAINTENANCE_V3_LIVE_20261210_FREEZE.json)
