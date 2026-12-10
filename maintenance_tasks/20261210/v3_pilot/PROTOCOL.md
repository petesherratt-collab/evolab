# Revised maintenance development pilot plan — v3

Prepared 10 December 2026. This proposes a new development run; it does not
reanalyze or replace the v2 pilot, authorize spending, or enable the offline runner.

## Question and treatments

Can solo and three-role processes produce and submit verified repairs when file
access and context growth are bounded usefully under the same shared allowance?
This is a descriptive engineering pilot on five related, public, previously seen
tasks. There is no statistical significance claim, fresh evaluation-seed generation,
held-out benchmark claim or automatic promotion to a larger evaluation.

Use M01–M05 from original commit d812414a4fcc1a8b2db3e52b050ec92641f5610c. One solo
and one team attempt per task, each in a fresh matched snapshot and fresh model
context. Order: M01 solo/team, M02 team/solo, M03 solo/team, M04 team/solo,
M05 solo/team. Do not transfer patches, private notes or histories across attempts.
Preserve the old signed sources and results; adopt no repair automatically.

All roles use the existing pinned GPT-6.1 Sol/OpenAI configuration, low reasoning
and 4096 maximum output tokens including reasoning. Price/endpoint/version guards
must be checked at launch and before calls. The metadata snapshot is not a promise
of future availability or pricing. No provider/model fallback or server tools.

Solo has one context. Team roles rotate implementer/reviewer/integrator, share
source and one wallet, and exchange only explicitly addressed messages. Reviewer
cannot edit or submit; only solo/integrator can finish. Use exactly the frozen v3
prompt and tools. Both conditions receive the same task and acceptance contract.

## Fixed resources and context policy

Per complete attempt: $0.30, 60000 billed input/output tokens, 40 model calls,
60 actions and 900 seconds of repair time. Team roles share all these allowances.
Ten attempts have a $3.00 aggregate ceiling, including failures. Routing, reviews,
messages and note actions are counted; receiving messages adds billed input.
Unused v2 funds are not carried forward as authorization. No automatic retries or
resumes; missing/invalid billing or reservation overruns halt the campaign for
reconciliation. Offline scoring has its own timeout and no provider cost.

Accounting, token/cost quotes and isolation stay unchanged. Conservative requests
reserve serialized bytes plus 4096 framing tokens and 4096 output tokens. V3 keeps
the serialized request at or below 16000 bytes, giving a maximum single-request
reservation of 24192 tokens. Actual remaining resources can still stop attempts.

New tools: source listing, literal search with byte offsets, and 1600-byte default
reads (maximum 1800). Each role retains pinned instructions/task/contract, a
1200-byte private note, newly addressed messages and at most two recent turns.
Older complete turns are removed with an omission count; latest evidence cannot
be silently discarded. Large past actions are excerpted with hashes. Messages
are capped at 800 bytes and inboxes at 2000, using JSON-encoded sizes. Full traces
remain in the audit journal. Context removal may impair memory; that tradeoff is
part of the treatment, not an invisible implementation change.

## Outcomes fixed before collection

Primary: accepted, explicitly submitted repairs per condition out of five. Success
requires every frozen task acceptance check and all 38 public regression tests.
No retries using acceptance feedback. Non-submissions, failed checks, action errors,
resource stops and infrastructure failures are reported separately, not conflated.
All failed and unfinished attempts remain in the denominator and cost totals.

Secondary diagnostic, declared in advance: after all attempts close, score each
unsubmitted final edited artifact once using the same checks. No edit/no submission
is labelled accordingly. This measures useful unfinished repairs; it does not
change the primary accepted count or feed feedback to a model. The v2 diagnostic
remains post-hoc and is not retroactively relabelled preregistered.

Report paired task outcomes, exact settled costs, unresolved amounts, billed input/
output totals, calls/actions, repair/scoring time, successful edits, submission state,
context-removal counts, largest requests, evidence tools and action-error counts.
For context/budget stops record used resources and the next requested reservation
where available. Cost per accepted repair includes every failed-attempt cost and
is undefined when the denominator is zero. No p-value or superiority claim.
Compare v2/v3 only as descriptive changed-runner experiments, not pooled replicates.

## Prelaunch gates and stop rules

1. Verify the v3 artifact freeze, task contracts and all ten pristine snapshots.
2. Require completed offline solo/team repair trajectories for all five classes;
   keep the existing two M04 high-usage stress controls and negative control.
   These use known reference fixes and synthetic usage, not LLM performance evidence.
3. Create and review a live-capable entry point. Frozen v3 currently intentionally
   rejects live transports and has no paid CLI. Do not spoof its offline flag,
   bypass its checks, or edit its frozen sources in place. Any launch adapter or
   successor version must receive its own source binding and offline verification.
4. Validate the full campaign supervisor, exact-dollar ceiling, role contexts,
   message delivery and final/secondary scoring through the live-capable path using
   a fake transport. Check current endpoint prices, key allowance and credits.
5. Freeze the concrete executable release and obtain authorization for that exact
   release at no more than $3. The prepared offline recipe is not such a release.

During an authorized run, enforce the existing source/price/accounting/isolation
stop rules. Do not expand budgets, change prompts, replace tasks or restart failed
attempts. Halt the entire campaign on unresolved charges or evaluator/isolation
integrity failure. Inspect results before proposing any additional paid work.
