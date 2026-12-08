# Collaboration design and first-action audit — 8 December 2026

The next collaboration design is specified, but the archived pilot gives no
observed first-action quality errors for a reviewer to correct. All twelve first
decisions preserve the best attainable expected evidence quality, assuming optimal
continuation. One team decision spends more evidence than necessary. No new model
calls, evaluation seeds or spending were initiated.

## What the new experiment would test

Two isolated model calls propose actions for the same public decision state.
One final reviewer sees one preselected proposal; another sees both. The same
drafts are shared across these conditions, with visibility and display order
allocated before seeing outputs. That paired comparison tests the effect of
access to the second proposal. A separate three-call solo draft/critique/final
condition provides a strong practical comparator.

Reviewers may keep, change or reject proposals; agreement and finish are valid.
No disagreement is manufactured. The full three-condition design uses seven
actual calls per state, because the two independent drafts are reused. Each
logical condition has a three-call allowance, but actual tokens and dollars can
differ. Shared costs are recorded once for campaign accounting. The one-proposal
condition's unseen draft is a deliberate experimental control, not an efficient
production policy.

See the [full design](../COLLABORATION_REVIEW_DESIGN_20261208.md) for information
boundaries, scoring, costs, dependence, failure handling requirements and the
release gate. This is a development design, not an executable paid launch plan.

## Offline audit

The audit first verifies and replays the signed previous pilot, then scores its
archived first actions against the full public probability model. It does not use
the selected hidden world's outcome to decide whether an action is good.

| Task | Family | Wallet | Best expected gap | Solo expected spend after first action | Team expected spend after first action | Solo/team quality regret |
|---|---|---:|---:|---:|---:|---:|
| 0 | Direct | 4 | 0.196875 | 3.4 | 4.0 | 0 / 0 |
| 1 | Direct | 6 | 0 | 4.4 | 4.4 | 0 / 0 |
| 2 | Complementary | 3 | 0.225000 | 3.0 | 3.0 | 0 / 0 |
| 3 | Complementary | 6 | 0 | 6.0 | 6.0 | 0 / 0 |
| 4 | Source check | 4 | 0.281250 | 4.0 | 4.0 | 0 / 0 |
| 5 | Source check | 6 | 0 | 6.0 | 6.0 | 0 / 0 |

These are expectations under optimal subsequent decisions, not actual model
trajectories or provider charges. In particular, tasks 1 and 2 happened to yield
especially informative observations in the actual pilot. Their realized results
must not be compared directly with these population expectations.

Five of six pairs chose the same first purchase. In task 0, the solo call chose
the three-unit ternary test first; the team call bundled it with the one-unit noisy
screen. Both preserve optimal expected quality. Buying adaptively costs 3.4 units
on average, versus 4 for the bundle: **0.6 excess expected evidence units**. On the
particular sampled world, the excess was one unit. This is a possible efficiency
issue for review, not a demonstrated quality failure or a dollar saving.

Only one old team episode reached a second participant, who finished after the
initial observation had resolved the regime. Archived solo/team calls were not
generated as independent proposals under the new protocol. There has been no
peer-informed revision, so no treatment effect can be estimated from this audit.

## Verification and reproducibility

Eight new automated tests passed. They check contingent cost, quality-sacrificing
purchases, valid finish, invalid/over-budget decisions, conditioning on acquired
evidence and proposal visibility without cross-condition mutation. The optimum
is also compared with the frozen public planner across all 36 development cells.
That comparison is a regression check sharing the public-model implementation,
not an independent verification of the entire model.

The combined targeted suite also passed: 24 tests covering this audit, the frozen
public-model revision and the frozen acquisition pilot.

The JSON binds the new design, audit code and tests by SHA-256, and records the
historical ledger/release hashes. Historical sources and results are unchanged.
Reproduction requires no API key:

```bash
python3 -m unittest tests.test_collaboration_decision_audit_v1
python3 -m collective_lab.collaboration_decision_audit_v1 --output /tmp/collaboration-audit-replay.json
```

The output path must not already exist. The audit replays completed records only;
it cannot launch provider calls.

## Recommendation

Do not scale the six cases unchanged as a quality-improvement experiment. Their
archived first actions already have zero quality regret under this diagnostic.
This does not establish universal model reliability: different states, model
draws and actual future decisions may fail. It does establish that the current
sample has not supplied the quality headroom needed to justify that claim.

The next offline step should define a broader, independently motivated population
of consequential evidence decisions and its exact scoring, retaining easy cases
and ties. Alternatively, a study focused on evidence efficiency must explicitly
make that its objective before new outcomes are collected. Neither path should
select cases solely because a solo model erred. A future paid headroom probe
needs a new bounded release; a later evaluation additionally needs its analysis
and precision plan before seeds are generated. No automatic promotion is enabled.

- [Machine-readable audit](COLLABORATION_DECISION_AUDIT_20261208.json)
- [Audit implementation](../collective_lab/collaboration_decision_audit_v1.py)
- [Tests](../tests/test_collaboration_decision_audit_v1.py)
- [Previous pilot report](ACQUISITION_V2_PILOT_20261207_REPORT.md)
