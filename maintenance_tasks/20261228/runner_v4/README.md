# Maintenance runner v4

Solo runner built to [the accepted design](../v4_design/DESIGN.md). It keeps what the model
has looked up in view, and holds back tokens based on measured use. V3 is unchanged.
**Building it and passing its gates does not authorize a paid run.**

| File | Purpose |
|---|---|
| `context.py` | Evidence store, plan, allowance line and request-size limit |
| `engine.py` | One solo attempt |
| `provider.py`, `accounting.py` | Price guard, dollar bound, token estimate, separate stop messages |
| `campaign.py` | Release approval, the two attempts and the accepted stopping rule |
| `evidence.py`, `isolation.py`, `provider_snapshot.json` | Byte-identical to v3 |
| `forgetful.py`, `cell.py`, `rehearse.py`, `test_v4.py`, `gates.py` | Offline checks only |

## Where this differs from the design text

1. **After an edit,** the design said to discard stored text for the file. V4 instead updates it
   to the current source at its new positions, so the model need not reread the file. Gate 2
   checks that stored text always equals the file on disk.
2. **An automatic list of edits and tests** (last eight) was added, so the model does not lose
   track of what it has already done.
3. **Several actions in one reply** are accepted only if the whole reply is valid JSON objects.
   That recovers four of v3's six rejected replies. The other two contain stray text and are
   still rejected.

## Offline gates

```sh
python3 -B maintenance_tasks/20261228/runner_v4/gates.py --manifest /tmp/evolab-maintenance-v3-workspaces-20261210/workspaces.json --output NEW_FOLDER
```

The simulated model is given the informative lookups made by the real v3 solo attempts, plus the
reference fixes. It acts only on what its current prompt shows. It therefore tests whether the
runner keeps evidence in view, **not** whether a real model will choose to edit or can repair.

The first complete run of `gates.py` on finished code is the official one. If a gate fails,
one round of fixes is allowed; if one still fails, the accepted rule says stop.

## Release

`campaign.py prepare` needs a passing gate record for exactly the current sources. Paid mode also
needs the exact release digest, fresh price, credit and key checks, and an unused output folder.
Never launch without the user's approval of that digest.
