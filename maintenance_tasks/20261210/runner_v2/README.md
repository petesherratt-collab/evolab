# Maintenance campaign adapter and final evaluator — 10 December 2026

This version preserves the frozen 9 December runner and acceptance artifacts.
It adds one serial campaign wallet, persistent role contexts, addressed messages,
OpenRouter integration, bounded temporary storage and final acceptance/regression
scoring. Production source is never edited; repairs stay in designated snapshots.
No paid run is performed by preparing or validating this package.

## Concrete proposed launch

Five tasks, one solo and one three-role team attempt per task, fixed alternating
order from the previous protocol. Same model for every role: `openai/gpt-6.1-sol`,
OpenAI endpoint, checked against `openai/gpt-6.1-sol-20260929` endpoint metadata;
low reasoning, 4096 maximum completion tokens including reasoning. No other model,
provider fallback, server tool, web search or plugin is requested.

Each attempt shares $0.30, 60000 billed tokens, 40 calls, 60 actions and 900 seconds
of repair time. Final offline scoring is timed separately, cannot inform another
repair, and has no provider cost. Ten attempts share an additional $3.00 campaign
ceiling. A team has one wallet, not three allocations. No automatic retries,
resumes, promotion or fresh evaluation seeds. Both unsuccessful and unstarted
attempts remain visible. These are related public development tasks, not a
statistical significance experiment.

Public OpenRouter metadata was fetched on 10 December 2026. The checked standard
endpoint lists $2/million input tokens and $10/million output tokens, with cache
write pricing up to $2.50/million. The reservation uses that higher input rate for
all input tokens and counts text bytes plus 4096 framing tokens as its input upper
bound. Before each call the endpoint, required parameters, prices, context-price
thresholds and model version are rechecked. Requests also set provider price caps.
At an illustrative 45000 input and 15000 output tokens, uncached cost would be
$0.24 per attempt ($2.40 for ten); worst-case cache-write input would be $0.2625
($2.625 for ten). These are scenarios, not predictions. Conservative reservation
can stop an attempt before its allowance is fully consumed; no ceiling is raised.

Sources: [provider selection](https://openrouter.ai/docs/guides/routing/provider-selection),
[usage accounting](https://openrouter.ai/docs/cookbook/administration/usage-accounting),
[endpoint metadata](https://openrouter.ai/api/v1/models/openai/gpt-6.1-sol/endpoints).
The exact fetched response is `provider_snapshot.json`. Actual provider charges
remain external: the local bound assumes the provider honors its advertised
prices/token maximums. Any reservation overrun is preserved and stops the campaign;
it cannot retroactively undo an unexpected external charge.

## Accounting and context boundaries

One fsynced journal records every reservation, exact request, raw response,
settlement, action, message, score and stop. Global receipt identities must be
nonempty unique strings. Missing/malformed billing, BYOK billing, unexpected
routing, overruns and unknown charges retain the reservation and halt all later
attempts. Valid settlement survives invalid model output. Failed HTTP requests or
timeouts are never retried. Charges are not inferred from text length or invented
when absent. Reasoning/cache details are not added twice to total token counts.

Each role sees its own persistent conversation and explicitly delivered messages.
Shared source is available through reads; private role histories are not broadcast.
Recipient messages are part of its next billed input. The reviewer cannot edit or
submit. Source writes and exact single-match replacements target Python files in
the two production packages only. Public tests are fixed; acceptance feedback is
unavailable until after submission. Final artifacts retain changed source hashes.

## Isolation and final scoring

Candidate tests run in private Bubblewrap namespaces, with no network, credentials,
other workspaces or evaluator mounts. /usr and the original snapshot are read-only.
The working copy is copied into a 192 MiB tmpfs; /tmp has 64 MiB; root, /proc and
/dev are read-only. The trusted bootstrap can copy historical large files before
lowering the candidate's per-file limit to 2 MiB. CPU, memory, file-descriptor,
process and wall limits remain active. Process accounting is Linux per-user,
allowing 64 slots above observed host usage, not a dedicated cgroup quota.

After submission, a separate process mounts only the frozen check runner, checks
and fake transport; reference patches are never mounted. Acceptance requires the
expected check count, zero skips/failures/errors, and all 38 public regression
tests. Non-submissions, test failures and infrastructure failures are not accepted.
No ordinary Python unit-test harness guarantees resistance to deliberately
malicious code that attacks unittest from inside the same interpreter; submitted
patches still require review before adoption. Sandbox isolation protects the host,
not the mathematical integrity of in-process tests against adversarial sabotage.

## Reproduce and prepare

```sh
python3 -B maintenance_tasks/20261210/runner_v2/validate.py --manifest /tmp/evolab-maintenance-workspaces-20261209/workspaces.json --output /tmp/evolab-maintenance-v2-validation
python3 -B maintenance_tasks/20261210/runner_v2/campaign.py prepare --manifest /tmp/evolab-maintenance-workspaces-20261209/workspaces.json --plan /tmp/maintenance-plan.json --output /tmp/maintenance-paid-campaign
```

Use fresh output paths. Validation uses fake responses, unchanged tasks and one
evaluator reference correction in an extra disposable copy. It makes zero model
requests. Preparation verifies all ten pristine snapshots and binds source hashes,
contracts, order, ceilings, model, expiry and the single-use output path. Its
`execution_authorized: false` marks the document as a proposal. A paid launch is a
separate `execute-paid` command requiring the exact approved plan SHA-256 and an
existing OpenRouter key (environment or explicit env-file). This explicit launch
flag/digest is an operator control, not an independent authorization service.

The paid entry point rechecks sources, starting files, credits and key allowance.
It consumes the fixed output path even on failure, locks the serial supervisor,
and leaves unknown costs for manual reconciliation. Do not publish raw campaign
logs without checking their contents; they contain task source and model outputs.
No credentials are written to the journal. A plan expires after seven days and
must still pass current endpoint/price checks on launch and before each call.
