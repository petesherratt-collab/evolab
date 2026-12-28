# Second v4 test package

Runs [the accepted plan](../v4_second_test/PLAN.md): one solo attempt each on M04, M02 and M01,
at most $0.90. **Preparing it does not authorize a paid run.**

Everything that shapes an attempt (context, engine, provider, accounting, evidence, isolation,
prompt and price snapshot) is byte-identical to `../runner_v4`, and a test enforces this.

Only these parts differ:

- `common.py`: task order and campaign ceiling.
- `campaign.py`: all three attempts run; the accepted success rule; and `submitted_but_rejected`,
  which names every task check or regression test that caught a submitted repair.
- `test_v4.py`, `rehearse.py`, `gates.py`: checks for the above.

An infrastructure fault gives `INCOMPLETE`: finished attempts stand, and the result lists which
attempts may be replaced once, with new approval.

```sh
python3 -B maintenance_tasks/20261228/runner_v4_second/gates.py --manifest /tmp/evolab-maintenance-v4-second-workspaces-20261228/workspaces.json --output NEW_FOLDER
```
