# Bounded-context repair runner v3 — offline revision

This separate version addresses the reservation cutoffs observed in the 10 December
paid pilot. Historical v2 sources, scores, traces and candidate repairs stay frozen.
There is no paid launch command in v3, and its attempt engine requires an explicit
offline transport. The OpenRouter wire format is preserved for offline testing;
no credentials or provider calls are needed for this work.

## Changed evidence and context behavior

- `list` returns paginated allowed source paths, avoiding guessed file names.
- `search` performs bounded literal matching with file/line/byte offsets. It skips
  files larger than 200000 bytes and reports their count; it never executes regex.
- `read` defaults to 1600 bytes, allows at most 1800, and reports continuation byte
  offsets without splitting UTF-8 characters. Tool results fit bounded JSON sizes.
- `note` replaces a role-private working note, capped at 1200 JSON-encoded bytes.
  It consumes an ordinary call/action. Other roles never receive the note implicitly.
- Messages are limited to 800 JSON-encoded bytes and inboxes to 2000. A full inbox
  returns an explicit action error rather than silently losing a message.
- Each role retains pinned instructions/task/contract, its note, new messages and
  at most two recent action/result turns. Older complete turns are deterministically
  removed with an explicit omission count. Latest evidence is required; inability
  to fit it produces a named stop. Large prior actions are excerpted with a hash.
- Selection is measured on the exact serialized request, capped at 16000 bytes,
  and must fit the remaining token and dollar allowances. Under budget pressure,
  it may drop an older turn but never its latest result, note or pinned contract.
- Full model responses, edits, messages and public-test output remain in the audit
  journal; only bounded results and recent context are sent back to a model.

The price/token quote is deliberately unchanged: serialized request bytes plus
4096 framing tokens, plus up to 4096 output tokens. No undocumented tokenizer
assumption, reduced safety multiplier or larger allowance was introduced. The
request byte ceiling bounds a single reservation to at most 24192 tokens. Actual
remaining allowances can still stop an attempt; this revision cannot guarantee
that every model trajectory fits. Context removal also creates a memory tradeoff:
models must keep useful findings in their notes or reread them.

## Preserved controls and outcomes

The ceilings remain $0.30, 60000 billed tokens, 40 calls, 60 actions and 900 seconds
per shared attempt, with a $3 campaign cap. Same model, reasoning/output settings,
role permissions, source boundaries, namespaces, storage limits and acceptance
checks. Explicit submission remains necessary. No post-hoc score from v2 is
promoted, and its unused budget is not reused automatically.

## Offline validation

```sh
python3 -B maintenance_tasks/20261209/acceptance/setup_workspaces.py --destination /tmp/evolab-v3-fresh
python3 -B maintenance_tasks/20261210/runner_v3/validate.py --manifest /tmp/evolab-v3-fresh/workspaces.json --output /tmp/evolab-v3-calibration
```

Use fresh output paths. The validation first checks pagination, UTF-8, bounds,
role privacy, eviction, budget enforcement and source restrictions. It then drives
complete list/search/read/note/edit/test/submit workflows on M01 and M04 using
known evaluator reference corrections in extra disposable copies. Both solo and
team paths receive real tool results and run the frozen final evaluator. Pristine
participant copies are not edited by calibration.

Billing is explicitly synthetic: prompt usage is ceil(serialized request bytes/4)
plus 256, with additional M04 stress scenarios using bytes/2 plus 256; output usage
is ceil(scripted action bytes/3) plus 32. Simulated cost uses the existing standard
input/output rates. These are declared workload scenarios, not exact tokenizer
measurements, live-model results, or proof that an LLM will discover the edits.
The conservative pre-call reservation itself still uses the unchanged byte bound.
An unchanged-code negative control must remain rejected. The old smoke tests that
only submitted original code did not test this full workflow; these fixtures do.

Before another paid comparison: review the calibration and memory tradeoffs,
freeze a revised prompt/protocol and explicit launch authorization, and use fresh
contexts/snapshots. V3 changes the treatment and tools, so results must be labelled
as a new development experiment, not silently pooled with the old pilot.
