# OpenRouter maintenance campaign prepared — 10 December 2026

The provider adapter, campaign-wide spending limit, role contexts and final scoring
are integrated and validated offline. A concrete ten-attempt launch plan is ready.
**No paid launch occurred: $0 spent, zero real model repair attempts.**

## Final validation

- 15 unit checks passed, including cross-task duplicate receipts, unknown charges,
  overcharges, shared limits, private role contexts, message delivery, source drift,
  provider-price/subtier changes and interrupted-attempt reporting.
- The complete ten-attempt campaign ran with 20 fake provider responses. All ten
  submissions of unchanged code were rejected for their original defects.
- A separate M04 reference correction passed final acceptance and regression checks.
  It remained an evaluator calibration control, not a participant repair.
- All 418 public regression test executions passed: 38 for each of ten unchanged
  submissions plus 38 for the positive control. This is not a full repository-suite
  claim, and repetitions are not independent experimental samples.
- Real isolation tests verified inaccessible host/evaluator paths, an empty
  credential environment, network isolation, timeout cleanup and storage exhaustion
  at the configured temporary-filesystem quota.
- All ten participant snapshots remain pristine. Production source and frozen
  historical artifacts are unchanged; the old signed pilot still verifies its
  136 source files.

The final rerun includes refinements that preserve reported-but-unsettled charges
in the summary and distinguish an interrupted attempt from one never started.
Earlier offline validation runs are superseded by the linked final evidence.

## Proposed paid comparison

| Item | Bound or setting |
|---|---|
| Workload | M01–M05, one solo and one team attempt each |
| Model | GPT-6.1 Sol, OpenRouter model `openai/gpt-6.1-sol` |
| Endpoint/version | OpenAI; metadata pinned to `openai/gpt-6.1-sol-20260929` |
| Shared allowance per attempt | $0.30; 60000 billed tokens; 40 calls; 60 actions |
| Repair time | 15 minutes per attempt; offline scoring timed separately |
| Campaign ceiling | $3.00 total, including unsuccessful attempts |
| Retry/resume | None automatic; unknown charges stop the entire campaign |
| Provider fallbacks/server tools | Disabled |
| Model output | 4096 tokens maximum per call, including reasoning; low effort |

OpenRouter's checked standard endpoint lists $2/million input and $10/million
output tokens, with cache writes up to $2.50/million input tokens. At an illustrative
45000 input/15000 output tokens per attempt, ten attempts would cost $2.40 uncached
or $2.625 if all input incurred the cache-write rate. These are scenarios, not
predictions; the bound remains $3.00. Conservative reservations may stop an attempt
earlier. [Fetched endpoint metadata](../maintenance_tasks/20261210/runner_v2/provider_snapshot.json),
[OpenRouter endpoint](https://openrouter.ai/api/v1/models/openai/gpt-6.1-sol/endpoints).

The adapter checks current prices before every call and reserves a conservative
upper amount. It records raw responses, validates unique receipt identities and
reconciles usage/cost before permitting another request. A charge above reservation
is retained and stops execution; the local ceiling assumes the external provider
honors its stated prices and maximum token settings. It cannot reverse an external
billing error. [Provider routing](https://openrouter.ai/docs/guides/routing/provider-selection),
[usage accounting](https://openrouter.ai/docs/cookbook/administration/usage-accounting).

## Launch status and evidence

The plan binds 61 source/evidence files, all ten starting snapshots, public task
contracts, role prompt, pair order, model, prices, ceilings and a single-use output
path. Its SHA-256 is:

`81088550a88f9bb0675e9e66a5822076ece787f231fc527973170a619201733c`

Preparation is not authorization to spend. The explicit paid entry point requires
the approved plan digest, then rechecks sources, snapshot integrity, current prices,
credits and key allowance. The plan expires seven days after preparation. No
credentials or private account metadata are included in these artifacts.

- [Prepared launch plan](MAINTENANCE_REPAIR_CAMPAIGN_20261210_PLAN.json)
- [Validation summary and exact source hashes](MAINTENANCE_CAMPAIGN_VALIDATION_20261210/validation.json)
- [Unit test log](MAINTENANCE_CAMPAIGN_VALIDATION_20261210/unit_tests.txt)
- [Offline campaign results](MAINTENANCE_CAMPAIGN_VALIDATION_20261210/campaign/result.json)
- [Full fake-provider event ledger](MAINTENANCE_CAMPAIGN_VALIDATION_20261210/campaign/events.jsonl)
- [Positive control](MAINTENANCE_CAMPAIGN_VALIDATION_20261210/positive_control.json)
- [Isolation and storage evidence](MAINTENANCE_CAMPAIGN_VALIDATION_20261210/isolation.json)
- [Implementation, reproduction and limitations](../maintenance_tasks/20261210/runner_v2/README.md)
- [Artifact freeze](MAINTENANCE_CAMPAIGN_FREEZE_20261210.json)

The next operational action is the separately approved bounded launch. Results
will be descriptive paired development outcomes, not proof of general collaboration
benefit. Final unit-test scoring does not replace review of submitted code before
adoption. No production fixes or main-branch merge are included in this work.
