# Maintenance repair development comparison — protocol v1

Status: offline runner development; paid execution disabled. This document does
not authorize spending. Five paired tasks use the frozen acceptance package at
commit 4b8cc57. No new evaluation seeds or automatic promotion are involved.

## Conditions and common allowance

Each task has one solo attempt and one three-role team attempt, starting from the
same original snapshot and public contract. Use fresh contexts per attempt and
the same explicitly pinned model/provider/settings for all roles. Model selection
and current provider pricing remain a launch prerequisite.

Per condition per task: at most 60,000 total billed input/output tokens, 40 model
calls, 60 tool actions, 15 minutes wall time, and a proposed $0.30 dollar ceiling.
The ten-attempt campaign therefore has a proposed $3.00 absolute ceiling, not a
forecast or a request to spend. Do not silently increase ceilings if a task cannot
finish. Reasoning tokens must be included in output usage; cached input counts
against the common token allowance. Routing, review and message delivery must be
included in the requesting role's input usage and dollar charge. No separate team
member wallets. Do not pre-divide the allowance into small per-agent quotas.

Solo: one persistent solver context may inspect, edit, test and revise. Team:
implementer, reviewer and integrator have separate persistent contexts, scheduled
round-robin, sharing one workspace and explicit addressed messages. All can inspect
and test; implementer/integrator can edit, reviewer cannot. Only solo/integrator can
submit a final repair. Role instructions and the public task/contract must be
identical in substance; no evaluator advice or reference solutions. Teams run
serially so concurrent edits cannot produce a spurious advantage or lost changes.
The offline runner records addressed messages; a future model adapter must deliver
them and account for their prompt tokens. It must not silently share private role
histories. Both conditions receive existing public tests, not acceptance outcomes
while repairing. One final acceptance evaluation, no evaluator-guided retries.

Pair order: M01 solo/team, M02 team/solo, M03 solo/team, M04 team/solo, M05 solo/team.
No retries, selection of best attempts or cross-task memories. Record all failures,
unknown charges and exhausted allowances. Interrupted attempts are not resumed
without a separately documented decision. The initial workload remains related
and public; it is not a held-out sample or a statistical significance study.

## Evidence and outcomes

Primary descriptive outcome: number of tasks passing every frozen acceptance
check and all three public regression modules, out of five per condition. Report
the five paired outcomes, including both-fail and both-pass cases. Rejected scope
changes, incomplete submissions and infrastructure failures must be separately
labelled; none count as success. Preserve the raw final source changes and logs.
Report total paid cost (including unsuccessful attempts), tokens, calls, tool
counts, elapsed time and unknown reservations. Report cost per accepted repair
only if there is at least one, without omitting failed-attempt costs. No p-value,
confidence threshold or general collaboration claim from these five related tasks.

A dry replay is an infrastructure test, not an LLM result. Reference variants
remain evaluator controls only. Do not apply them to the participant workspaces.

## Launch gate

Before a paid launch: implement and validate a provider adapter with explicit
model/provider selection, verified price ceilings, conservative pre-call token and
dollar reservation, durable raw responses, unique receipt identities, exact usage
reconciliation and fail-closed unknown charges. Wire role contexts/message delivery,
freeze prompts and adapter sources, and verify the aggregate campaign ceiling.
Bind pristine snapshots and acceptance hashes; run isolation and accounting tests
on the execution host; obtain authorization for that concrete priced launch.
The current CLI deliberately accepts only offline scripted records, never keys.
