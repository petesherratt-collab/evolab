# Source-bound live entry point for the revised v3 pilot

This successor preserves frozen v3. Accounting, provider/quote, isolation, context,
evidence tools and PROMPT.txt are byte-identical. The engine differs only in an
explicit execution-mode parameter and transport guard. The new supervisor adds
release approval and the predeclared secondary diagnostic after primary closure.

Preparation does not authorize spending. `execute-paid` requires the exact SHA-256
of the prepared release, verifies its canonical representation, source list/hashes,
expiry, model/settings, budgets, task order, pristine snapshots and unused output
path, then checks prices, credits and key allowance. The paid transport must be the
OpenRouter HTTP adapter. Fake transports are labelled as simulations and cannot
enter real-paid mode. The digest is an explicit operator control, not an independent
authorization service. Never run a real launch without user authorization.

All limits remain those in the bound revised protocol: ten attempts, $0.30 each,
$3 aggregate; 60000 tokens, 40 calls, 60 actions, 900 seconds per shared attempt.
The provider bound still assumes externally advertised prices/token limits are
honored. Unknown charges stop further requests and remain unresolved. No retries,
resumes, score promotion, historical edits or automatic adoption of repairs.

After the primary phase closes, the supervisor verifies each unsubmitted edited
artifact against both saved changes and the base/task manifest, then evaluates it
once offline. Empty/no-edit or unavailable artifacts are labelled. These secondary
results have a separate field and never alter primary outcomes. No provider calls
occur in this phase. Evaluator or integrity failure stops diagnostics and is reported.

## Offline validation

```sh
python3 -B maintenance_tasks/20261210/runner_v3_live/validate.py --manifest /tmp/evolab-maintenance-v3-workspaces-20261210/workspaces.json --output /tmp/v3-live-validation
```

Use a fresh output path on a Linux host supporting the existing Bubblewrap limits.
The test uses the actual approved-release/preflight/supervisor entry with fake HTTP
responses and a network-denying patch. All ten workflows use disposable extra
copies, known reference edits and declared synthetic billing. Seven submit passing
repairs; one submits unchanged defective code; two deliberately never submit their
passing edits and must appear only as successful secondary diagnostics. The real
participant snapshots remain pristine. No real account key is read.

## Prepare and launch separately

```sh
python3 -B maintenance_tasks/20261210/runner_v3_live/campaign.py prepare --manifest /tmp/evolab-maintenance-v3-workspaces-20261210/workspaces.json --plan /tmp/v3-release.json --output /tmp/v3-paid-campaign
```

Only after approval of that exact release, use `execute-paid --plan ...
--approved-plan-sha256 ... --env-file ...` (or the existing OPENROUTER_API_KEY
variable). A fixed output path is consumed even on interrupted execution. Release
preparation is valid for seven days, with current pricing rechecked at execution
and before requests. Read-only preflight does not spend model credits.
