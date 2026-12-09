# Maintenance repair acceptance package

Five real defects start independently at commit
`d812414a4fcc1a8b2db3e52b050ec92641f5610c`. There are 19 named behavioral checks:
M01 receipt identity (5), M02 interrupted reporting (5), M03 ledger append (3),
M04 missing ledger (3), M05 frozen metrics (3). Subtests cover additional cases.
Normal-operation controls accompany defect reproductions.

## Reproduce offline

Run from the repository root, using fresh output locations:

```sh
python3 maintenance_tasks/20261209/acceptance/setup_workspaces.py --destination /tmp/evolab-repair-copies
python3 maintenance_tasks/20261209/acceptance/validate_package.py --workspaces /tmp/evolab-repair-copies/workspaces.json --validation-dir /tmp/evolab-repair-controls --output /tmp/evolab-repair-controls.json
python3 maintenance_tasks/20261209/acceptance/run_checks.py --workspace /tmp/evolab-repair-copies/M01_solo --task M01 --output /tmp/evolab-m01-result.json
```

The last command should fail on the original defect. Output overwrite is refused.
No API keys, provider access or paid requests are needed. The evaluator supplies
its own fake transport and does not import candidate test helpers.

`setup_workspaces.py` creates ten independent file snapshots, one solo and one team
copy per task, plus an evaluator baseline. Each has the same 481 original files,
its task brief as `TASK.md`, and the public `ACCEPTANCE_CONTRACT.md`. The latter
specifies M02's machine-readable response-validation error interface before any
attempts. Snapshots contain no Git object database or local credentials. These
large temporary copies are not committed; recreate them if `/tmp` is cleaned.

Acceptance checks, reference patches and calibration results stay outside the
participant copies. `reference_variants.py` only patches disposable copies bearing
an evaluator marker. Its good and deliberately bad repairs calibrate the checks;
they are not model results, production fixes, or a claim of exhaustive coverage.
The validation matrix expects original and bad controls to fail and good controls
to pass, for all five tasks. Full logs retain the reasons for rejection.

## Experimental limits and next gate

These are related development tasks, not five independent samples from all coding
work. Publishing the checks and reference controls also means this is not a
held-out benchmark. No collaboration advantage can be inferred from calibration.

Separate folders and blocked urllib calls are not an OS security boundary. Before
model attempts, implement a runner that restricts each participant's filesystem,
network and tool access, keeps evaluator material inaccessible, records edits and
costs, and enforces a shared resource allowance. Define solo/team protocols,
outcomes, stopping rules and a dollar ceiling before a paid launch. No paid repair
comparison is authorized or implemented by this package.

The recorded freeze is a SHA-256 manifest bound by the repository commit, not a
digital signature. Production source and historical releases remain unchanged.
