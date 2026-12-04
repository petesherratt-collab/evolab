# Prospective acquisition repair comparison

Prepared 4 December 2026. Development diagnosis only. **Prepared, not launched;
no execution release or new spending authorization is created by this document.**
The existing confirmatory evaluation remains unseeded. Historical sources,
prompts, releases and results remain unchanged.

## Question and scope

Does explicitly explaining the physical candidate-set mapping reduce the saved
acquisition interpretation errors? Does removing prior acquisition history help
or harm final interpretation when acquired observations are held fixed?

Use all 24 acquisition episodes from the 12 coordination-trap tasks in the
completed 36-task exploratory study: both solo and collective episodes, including
the 16 originally correct reports. These are known development examples selected
after inspecting results. They cannot establish improvement on unseen tasks.
No acquisition decisions are rerun, no new evidence is purchased, and no new task
seeds are generated. This tests final reporting, not acquisition policy repair.

## Four variants per episode

| Variant | Prior acquisition history | Final instruction |
|---|---|---|
| A | Original | Original |
| B | Removed | Original |
| C | Original | Explicit calibration/set verification |
| D | Removed | Explicit calibration/set verification |

The exact candidate instruction is `CALIBRATION_CHECK` in
`collective_lab/acquisition_trace_audit_v16.py`. The pure `final_variant` function
constructs all four requests from the fixture's **public_request** only. It never
receives `audit_only_labels`. The candidate instruction explains the mapping
convention generically; it does not provide a task's regime, oracle probabilities,
true fault, or decoded candidate sets. The output schema stays unchanged.

Each episode retains its exact acquired packet, public task, system instruction,
perspective charter, response schema, requested seed and completion-token ceiling
(1,800). Every variant receives one fresh final call. Removing history shortens
the input and adding instructions lengthens it: this holds the completion ceiling
fixed, **not** input length, actual reasoning effort or realized cost. The history
factor removes the whole acquisition log, including operational context; it does
not isolate erroneous prose alone. A later targeted history-edit comparison would
be needed for that narrower claim.

Run A contemporaneously with B/C/D; historical A reports are development labels,
not a substitute for a new control. Keep the requested model and provider from
the original release (`openai/gpt-6.1-sol`, OpenAI), with no fallback. Record the
returned identities and request settings; historical backend identity cannot be
guaranteed. Do not pool results from changed models or provider routes.

## Order, budget and failure policy

There are exactly 96 planned calls. Before execution, a separate bounded release
must bind the fixture digest, source hashes, exact four-variant requests, order,
model/provider, pricing limits, ceiling and append-only ledger destination.
Freeze the order before the first call: process tasks in a seeded permutation;
for each task alternate the two original episode types and balance variant order
with a four-row Latin square. Use scheduler seed `2026120401` only for ordering,
not for generating tasks; retain each fixture's existing request seed for all
four variants. Archive the resulting full schedule in the release so the
alternation and Latin-square offsets are explicit and reviewable.

The previous 24 final calls cost $0.2014115. Four copies at that observed average
would cost about **$0.81**; prompt and output changes can alter this. Recommend a
**$2 hard campaign ceiling**, subject to a fresh price/availability check before
release. This is an estimate from saved receipts, not a current price quotation.
No key-level cap change is needed. Reserve the priced upper bound before every
request, settle receipts, and stop if another request cannot fit. Never spend
beyond the ceiling or silently raise it.

Record exact outgoing requests and responses in the new ledger. Do not log
credentials. No automatic retries, replacement cases or repeated sampling until a
desired result appears. Malformed, unsupported-citation and truncated responses
remain outcomes. Transport or accounting uncertainty stops the run for explicit
reconciliation; an incomplete run is reported as incomplete, not as the planned
comparison. Do not resume an ambiguous request automatically.

## Analysis fixed before any new response

Primary diagnostic loss for a valid report is squared Euclidean distance between
its probability vector and the **original acquired-evidence oracle posterior**.
This measures interpretation, avoiding lucky agreement with the hidden fault.
Score invalid final reports at the bounded worst-case value 2 and report their
count separately. Invalidity includes parse failure, unsupported evidence,
truncation, nonfinite/out-of-range probabilities or probabilities failing the
existing report contract. Keep every planned completed outcome in the table.

Write a complete 24-by-4 table of losses and validity before subgroup summaries.
Average the two episode losses within each task for each variant, producing 12
task-level blocks. Then report these prespecified descriptive contrasts, with
positive numbers meaning improvement:

- Calibration instruction: `((A - C) + (B - D)) / 2`.
- Removing history: `((A - B) + (C - D)) / 2`.
- Interaction: `(A - C) - (B - D)`.

Report the mean, each task's contrasts, oracle-match counts (loss at most 1e-12),
invalid counts, token totals and settled costs. Also show all four variants for
the eight historical errors and all 16 originally correct controls, explicitly
labeling these post-hoc development subsets. The two episodes of a task are not
independent samples. Do not attach confirmatory p-values, reuse the earlier
36-task precision interval for this different estimand, or select a winning
variant solely from the eight failures.

For a conservative development recommendation, a candidate variant should reduce
mean oracle loss against fresh A, introduce no new invalid responses, and preserve
oracle agreement on every control that both historically and in fresh A was
correct. Publish tradeoffs if this rule is not met. Even meeting it only supports
a further frozen, fresh-task evaluation; it does not authorize promotion, create
evaluation seeds, or prove a general collective advantage.

## Offline readiness

- All 72 original acquisition episodes were replayed against their saved events.
- Fixtures contain all 24 eligible trap episodes, with public requests separated
  from audit labels.
- Tests check all eight historical error mappings, the correct counterparts,
  calibration dependencies, purchase visibility, unchanged evidence/settings
  across variants, and the absence of any response-generating replay fallback.
- A paid launcher and signed execution release are intentionally not part of this
  offline preparation. They are the next operational work if this comparison is
  commissioned.
