# Controlled repair runner (offline v1)

This implements the offline portion of [the comparison protocol](PROTOCOL.md).
There is no paid transport, model selection or automatic launch. Scripted receipts
are explicitly labelled simulated; no LLM repair result is produced.

`runner.py` verifies frozen acceptance inputs and pristine workspace hashes before
running. Roles share token/call/tool/time/dollar counters. Reservations precede
receipts, invalid receipts leave unresolved funds, and no automatic retry exists.
Every action and result is written to an fsynced hash chain. Changed source files
are saved separately with hashes for evaluation. Existing outputs are never reused.

Tools: bounded source reads, whole-file Python source writes, three fixed public
unittest modules, addressed team messages and final submission. Writes are limited
to collective_lab and evolutionary_lab. Tests, historical evidence, credentials,
evaluator files, other condition workspaces, traversal and symlinks are excluded.
Role order is deterministic; reviewers cannot write or submit. The future provider
adapter must maintain contexts and deliver messages; this offline replay records
messages but does not simulate model understanding or tokenization.

Tests run in disposable copies inside Bubblewrap with separate network/PID/user
namespaces, no host home or evaluator mounts, and an empty environment. Only /usr,
basic runtime devices, private /tmp and the disposable /work are mounted. No shell
command is accepted from records. Commands have a wall timeout, CPU/address-space/
file-size/open-file limits, and a per-user process limit allowing 64 slots above
observed existing host threads. That last limit is not a dedicated cgroup quota;
host process activity can affect it. Per-file limits do not impose a total disk
quota. A paid deployment still needs an aggregate storage quota and campaign
supervisor. Isolation failures stop execution; there is no host-execution fallback.

Run on a Linux host supporting Bubblewrap user/network namespaces:

```sh
python3 -B maintenance_tasks/20261209/runner/validate.py --manifest /tmp/evolab-maintenance-workspaces-20261209/workspaces.json --output /tmp/evolab-repair-runner-validation
```

Use a fresh output path. This checks accounting/path/role/source boundaries and real
isolation, then replays both conditions through all three public regression modules.
The supplied scripts make no edits. All ten workspaces are rechecked afterwards.
A restricted outer environment may prohibit namespace creation; run the same
validation on the intended execution host, without disabling isolation.

For a single offline replay, use `runner.py --manifest ... --task M04 --condition
solo --script maintenance_tasks/20261209/runner/solo_smoke.json --output /tmp/new-run`.
Scripts and manifests are trusted operator inputs; their numbers are not provider
billing evidence. The CLI is not a paid-agent API. Future paid operation requires
conservative independently computed reservations, exact provider reconciliation,
aggregate campaign limits, final evaluator integration and explicit launch approval.
