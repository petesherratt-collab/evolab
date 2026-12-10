# Paid maintenance repair comparison — 10 December 2026

The authorized ten-attempt campaign completed with **73 model calls costing
$0.2857655**, below the $3 ceiling. All 73 unique provider receipts reconcile to
the recorded usage/cost, and there are no unresolved charges. The 550-record
journal's hash chain verifies. Production code and historical results are unchanged.

**Official result: solo 1/5 accepted; team 0/5 accepted.** Nine attempts stopped
without submission at the token-reservation limit. They did not fail acceptance
tests; no acceptance evaluation was run on those attempts during the campaign.

A separately labelled post-campaign diagnostic found that the team's unfinished
M05 patch also passes the frozen acceptance checks and all 38 regression tests.
It is not promoted into the official score. Both conditions produced a passing M05
patch; only the solo condition reached the required submission step before cutoff.
This substantially limits interpretation of the headline result.

## Outcomes and costs

| Task | Solo official outcome | Team official outcome |
|---|---|---|
| M01 receipt identity | Token reservation stop; no edits | Token reservation stop; no edits |
| M02 interrupted report | Token reservation stop; no edits | Token reservation stop; no edits |
| M03 ledger append | Token reservation stop; partial edit | Token reservation stop; no edits |
| M04 missing ledger | Token reservation stop; no edits | Token reservation stop; no edits |
| M05 frozen metrics | Submitted and accepted | Token reservation stop; edited but not submitted |

| Condition | Model calls | Billed tokens | Recorded cost | Official accepted |
|---|---:|---:|---:|---:|
| Solo | 24 | 89,329 | $0.1075918 | 1/5 |
| Team | 49 | 132,298 | $0.1781737 | 0/5 |
| Total | 73 | 221,627 | $0.2857655 | 1/10 |

Under the frozen submission rule, cost per accepted repair is $0.1075918 for the
solo arm, including all its failed attempts. It is undefined for the team arm,
which has no officially accepted submission. Neither number estimates performance
on a broad workload. These are five related public development tasks, without
repeated independent samples or a statistical significance claim.

## Concrete repair

The accepted solo M05 patch replaces the shallow mapping proxy with a frozen
mapping backed by the canonical JSON snapshot. Each value lookup returns a fresh
JSON value, preventing persistent nested mutation while retaining ordinary list/
dict behavior and stable payloads/IDs. It passed all three M05 acceptance methods
and all 38 public regression tests. The team independently used a similar
snapshot-backed defensive-copy mapping, wrapped in a mapping proxy.

Both are preserved as candidate artifacts, not applied to production. Repeated
JSON parsing on each lookup is a performance tradeoff to review before adoption.
Passing these checks is not a full-repository regression guarantee.

- [Accepted solo source](MAINTENANCE_REPAIR_CAMPAIGN_20261210/M05_solo/changed_sources/evolutionary_lab/outcomes.py)
- [Solo acceptance and regression result](MAINTENANCE_REPAIR_CAMPAIGN_20261210/M05_solo/outcome.json)
- [Unsubmitted team source](MAINTENANCE_REPAIR_CAMPAIGN_20261210/M05_team/changed_sources/evolutionary_lab/outcomes.py)
- [Separate diagnostic scores](MAINTENANCE_REPAIR_CAMPAIGN_20261210_POSTHOC.json)

The unsubmitted M03 solo edit only introduced a separator flag without implementing
the append behavior. Its separate diagnostic failed the acceptance checks. Neither
diagnostic made a model call, edited a patch, fed feedback to a repair agent, or
changed the preregistered outcome.

## What constrained the experiment

All nine resource stops are attributable to the next conservative token reservation,
not actual dollar exhaustion, the call count, or the tool count. Actual token usage
at these stops ranged from 13,082 to 36,161, below the 60,000 allowance. The runner
reserved approximately one token per serialized request byte, plus framing and
maximum output, while retaining file contents in role histories. That upper bound
became too large to fit the remaining token allowance after a few broad reads.

For example, M01 solo had used 16,765 billed tokens, but its next request reserved
59,441 more. The sum, 76,206, exceeded the 60,000 ceiling and execution stopped,
after spending only $0.0253759. M05 team stopped with 36,161 billed tokens because
its next reservation was 25,040: 61,201 combined. The next dollar reservation still
fit its $0.30 allowance. The audit reconstructs these figures from the recorded
messages, raw responses and tool results using the frozen quote function.

The constrained file tools also caused unnecessary exploration: M04 attempts tried
nonexistent file paths, and there was no directory listing or search tool. Two team
responses contained multiple JSON objects and were charged but rejected as actions.
These are observed interface costs, not evidence that collaboration is intrinsically
worse. The offline smoke tests checked accounting and stop behavior, but did not
establish that realistic read/edit/test trajectories fit the allowance. That was a
gap in the experimental preparation.

## Next step

Revise and test the runner offline before spending again: provide bounded file
listing/search and smaller targeted reads; bound or compact each role's context;
make reservations both defensible and useful under the shared token allowance;
exercise complete realistic repair trajectories in offline calibration. Explicitly
retain or revise the submission rule before collecting new results. Do not quietly
rescore the team submission, increase limits mid-run, or spend the unused $2.7142345.
A further paid comparison requires its own frozen revised plan.

## Evidence and integrity

- [Approved launch plan](MAINTENANCE_REPAIR_CAMPAIGN_20261210_PLAN.json)
- [Campaign results](MAINTENANCE_REPAIR_CAMPAIGN_20261210/result.json)
- [Full request/response and action journal](MAINTENANCE_REPAIR_CAMPAIGN_20261210/events.jsonl)
- [Read-only reconciliation and resource diagnosis](MAINTENANCE_REPAIR_CAMPAIGN_20261210_AUDIT.json)
- [Audit implementation](../maintenance_tasks/20261210/analyze_campaign.py)
- [Artifact hashes](MAINTENANCE_REPAIR_CAMPAIGN_20261210_FREEZE.json)

All ten final snapshots match their original baseline plus exactly the recorded
source edits. Task briefs/contracts and all other files remain unchanged. The old
signed pilot still verifies all 136 source files. The successful patch has not been
merged into the production implementation or main branch. Raw artifacts were
checked for credential patterns; no credentials or private account metadata are
included. No further paid campaign was launched.
