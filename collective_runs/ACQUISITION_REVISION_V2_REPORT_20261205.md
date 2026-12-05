# Revised acquisition experiment: offline findings

**The revision now contains consequential evidence-selection choices in all three
families.** It passes the specified mechanical development screen. This is not a
model-performance result, an evaluation release, or permission for paid calls.

Provider calls: **0**. Provider spend: **$0**. Evaluation seeds: **none**.
All earlier experiment sources and results remain unchanged.

## What changed

The new [development specification](../CAUSAL_ACQUISITION_REVISION_V2.md) introduces
differences in information value and price, with every rule disclosed publicly:

- Direct measurements offer a noisy cheap screen, exact tests with different
  resolutions, and a full regime panel.
- Complementary measurements require a reference and trace together. Pairs have
  different resolutions and costs, and each member alone has zero marginal
  information. Ternary and five-way modular pairs extend the previous binary XOR.
- Source-check tasks offer a cheap possibly stale cache, a freshness check, and
  a physical route with calibration. Freshness probabilities and checking costs
  vary across profiles, changing which expenditure is worthwhile.

The four fixed development profiles per family were specified before the policy
comparison. Wallets are 3, 4 and 6 units. Candidate labels rotate; no realized
hidden world was sampled or selected to make a policy fail. The twelve profiles
are illustrative sensitivity cases, not a frozen population of evaluation tasks.

An exact planner derives its distribution from the **same fully public model**
available to other policies. It does not receive a hidden answer. It establishes
the expected-quality ceiling for this finite problem. The inexpensive comparison
rules are cheapest package, random feasible package, and immediate expected gain
per cost with complementary bundles included. An LLM cannot beat the exact
planner's expected quality under the same model and information contract.

## Results

There are **36 development cells** (12 profiles × 3 wallets), **144 policy/cell
calculations**, and 1,640 enumerated regime/nuisance scenarios across the profiles.
The latent-fault distribution is integrated analytically conditional on each
regime. Random action choices are integrated exactly rather than simulated.
Neither scenarios nor repeated wallets are independent experimental samples.

| Family | Cells with different heuristic quality | Gain-per-cost cells above the exact optimum |
|---|---:|---:|
| Direct | 8/12 | 0/12 |
| Complementary | 12/12 | 4/12 |
| Source check | 12/12 | 4/12 |

The direct full-budget cells remain quality ties: all four policies acquire enough
information. The gain-per-cost rule attains optimal quality in every direct cell.
Accept that result; no further complexity is added to force an LLM advantage.

The complementary family exposes a genuine lookahead issue. In profile 0 with
six units, the immediate gain-per-cost rule spends on partial pairs and ends with
gap **0.196875**. Planning for the complete six-unit pair instead obtains gap
**0**. The heuristic already considers whole pairs, so this is not an artificial
failure from evaluating each uninformative member alone.

For source checks, profile 0 with four units favors the partially informative
physical reading: optimal gap **0.281250**, versus **0.337500** for gain-per-cost.
With greater freshness probability the cheap cache/check path becomes more
competitive. At six units the calibrated physical route always resolves the
regime, whereas spending on a tempting cache path can leave too little for it.
The minimum-gap plan need not minimize spending if quality is allowed to worsen.

Lower and middle wallets sometimes produce the same attainable quality. These
plateaus and the four full-budget quality ties are retained, not replaced with
hand-picked settings. The result supports a usable development benchmark; it
does not establish that every cell is equally informative for a future study.

## Full quality and cost table

Each policy cell is **expected gap / expected evidence spend**. Lower gap is
better; zero preserves all relevant information. Evidence units are not provider
dollars. Full information still leaves latent-fault uncertainty: the leading
fault has probability 0.8, not 1. Local planner timing, purchase counts and
sufficient-packet probabilities are in the JSON artifact. Timing is descriptive,
includes differing cache reuse, and is not a controlled speed comparison.

| Family | Profile | Wallet | Cheapest | Random | Gain/cost | Exact public |
|---|---:|---:|---:|---:|---:|---:|
| direct | 0 | 3 | 0.283661 / 3.000 | 0.264107 / 3.000 | 0.225000 / 3.000 | 0.225000 / 3.000 |
| direct | 0 | 4 | 0.283661 / 3.000 | 0.240268 / 3.433 | 0.196875 / 3.400 | 0.196875 / 3.400 |
| direct | 0 | 6 | 0.000000 / 6.000 | 0.000000 / 5.575 | 0.000000 / 5.000 | 0.000000 / 4.600 |
| direct | 1 | 3 | 0.328982 / 3.000 | 0.294321 / 3.000 | 0.225000 / 3.000 | 0.225000 / 3.000 |
| direct | 1 | 4 | 0.328982 / 3.000 | 0.274741 / 3.433 | 0.220500 / 3.400 | 0.220500 / 3.400 |
| direct | 1 | 6 | 0.000000 / 6.000 | 0.000000 / 5.575 | 0.000000 / 5.000 | 0.000000 / 4.600 |
| direct | 2 | 3 | 0.196875 / 3.000 | 0.243750 / 2.933 | 0.196875 / 2.400 | 0.196875 / 2.400 |
| direct | 2 | 4 | 0.196875 / 3.000 | 0.240268 / 3.433 | 0.196875 / 2.400 | 0.196875 / 2.400 |
| direct | 2 | 6 | 0.000000 / 5.400 | 0.000000 / 5.500 | 0.000000 / 4.400 | 0.000000 / 4.400 |
| direct | 3 | 3 | 0.220500 / 3.000 | 0.259500 / 2.933 | 0.220500 / 2.400 | 0.220500 / 2.400 |
| direct | 3 | 4 | 0.220500 / 3.000 | 0.274741 / 3.433 | 0.220500 / 2.400 | 0.220500 / 2.400 |
| direct | 3 | 6 | 0.000000 / 5.400 | 0.000000 / 5.500 | 0.000000 / 4.400 | 0.000000 / 4.400 |
| complementary | 0 | 3 | 0.422727 / 2.000 | 0.323864 / 2.500 | 0.225000 / 3.000 | 0.225000 / 3.000 |
| complementary | 0 | 4 | 0.422727 / 2.000 | 0.323864 / 2.500 | 0.225000 / 3.000 | 0.225000 / 3.000 |
| complementary | 0 | 6 | 0.196875 / 5.000 | 0.131250 / 5.200 | 0.196875 / 3.800 | 0.000000 / 6.000 |
| complementary | 1 | 3 | 0.445673 / 2.000 | 0.335337 / 2.500 | 0.225000 / 3.000 | 0.225000 / 3.000 |
| complementary | 1 | 4 | 0.445673 / 2.000 | 0.335337 / 2.500 | 0.225000 / 3.000 | 0.225000 / 3.000 |
| complementary | 1 | 6 | 0.220500 / 5.000 | 0.147000 / 5.200 | 0.220500 / 3.800 | 0.000000 / 6.000 |
| complementary | 2 | 3 | 0.225000 / 2.000 | 0.323864 / 2.500 | 0.225000 / 2.000 | 0.225000 / 2.000 |
| complementary | 2 | 4 | 0.225000 / 2.000 | 0.323864 / 2.500 | 0.225000 / 2.000 | 0.225000 / 2.000 |
| complementary | 2 | 6 | 0.196875 / 4.400 | 0.131250 / 5.133 | 0.196875 / 3.200 | 0.000000 / 6.000 |
| complementary | 3 | 3 | 0.225000 / 2.000 | 0.335337 / 2.500 | 0.225000 / 2.000 | 0.225000 / 2.000 |
| complementary | 3 | 4 | 0.225000 / 2.000 | 0.335337 / 2.500 | 0.225000 / 2.000 | 0.225000 / 2.000 |
| complementary | 3 | 6 | 0.220500 / 4.400 | 0.147000 / 5.133 | 0.220500 / 3.200 | 0.000000 / 6.000 |
| source_check | 0 | 3 | 0.337500 / 2.000 | 0.386719 / 2.500 | 0.337500 / 2.000 | 0.337500 / 1.250 |
| source_check | 0 | 4 | 0.337500 / 3.500 | 0.326250 / 3.800 | 0.337500 / 2.000 | 0.281250 / 4.000 |
| source_check | 0 | 6 | 0.337500 / 3.500 | 0.205664 / 5.042 | 0.000000 / 6.000 | 0.000000 / 6.000 |
| source_check | 1 | 3 | 0.225000 / 2.000 | 0.309375 / 2.500 | 0.225000 / 2.000 | 0.225000 / 1.500 |
| source_check | 1 | 4 | 0.225000 / 3.000 | 0.236250 / 3.600 | 0.225000 / 2.000 | 0.225000 / 1.500 |
| source_check | 1 | 6 | 0.225000 / 3.000 | 0.137109 / 4.833 | 0.140625 / 4.000 | 0.000000 / 6.000 |
| source_check | 2 | 3 | 0.112500 / 3.000 | 0.144141 / 3.000 | 0.112500 / 3.000 | 0.112500 / 2.750 |
| source_check | 2 | 4 | 0.112500 / 3.000 | 0.230625 / 3.400 | 0.112500 / 3.000 | 0.112500 / 2.750 |
| source_check | 2 | 6 | 0.112500 / 3.500 | 0.099632 / 4.958 | 0.112500 / 3.000 | 0.000000 / 6.000 |
| source_check | 3 | 3 | 0.225000 / 3.000 | 0.267188 / 3.000 | 0.225000 / 3.000 | 0.225000 / 2.500 |
| source_check | 3 | 4 | 0.225000 / 3.000 | 0.303750 / 3.400 | 0.225000 / 3.000 | 0.225000 / 2.500 |
| source_check | 3 | 6 | 0.225000 / 4.000 | 0.166964 / 5.097 | 0.225000 / 3.000 | 0.000000 / 6.000 |

## Verification and limits

Eight focused tests passed, including analytic prior/posterior examples, zero
single-member information and positive joint information, calibration decoding,
stale-cache independence, atomic affordability, no double charging, input
preservation and planning through zero-marginal intermediate observations.
The direct full-budget optimum also matches the hand-checkable expected cost
4.6 in profile 0, below the six-unit reference panel.

Across all profiles, the audit verified probability mass, uniform fault priors,
full-catalogue and reference-route resolution, and the expected-risk/squared-gap
identity. Every cell offers affordable information. No comparator beat the exact
planner; all full-budget exact plans resolve the observation regime. The model
and the evaluator share the declared generative assumptions; these checks are
mathematical validation, not external validation of a real process.

The cheapest and random controls use the public package library. The exact planner
can choose any single item, and the gain-per-cost rule considers all two-item
bundles as well. This distinction is explicit. Exact planning optimizes expected
quality, then evidence spend; its sequential purchase count is not a proof of
optimal batching or latency. With at most six items, every sequential plan fits
six purchase decisions. Future LLM request/finish accounting must be fixed
separately rather than treating these counts as paid request counts.

This revision changes both the information disclosure and the task mechanisms.
It cannot be pooled with v1.6 to claim historical improvement. No prompt,
provider integration, model comparison, precision guarantee or hypothesis-test
claim is supplied by this offline screen. Public optimality is a benchmark for
regret, not a method a team is expected to outperform.

## Next step

Stop changing the task rules for now. The revised candidate is concrete enough
to prepare a **small, separately bounded development pilot** measuring how a
continuing investigator and sequential team choose evidence, alongside these
deterministic baselines. Prepare its public tool interface, frozen model/tool
allowances, source checks, failure accounting, task/world allocation and explicit
cost ceiling before asking to execute it. Existing profile outcomes are known
development material; any pilot using them must be described accordingly.

A later evaluation still requires a new population/sampling specification and
task-blocked analysis/precision plan frozen before evaluation seeds. No automatic
promotion or spending follows from this report. If the practical goal is simply
to solve these finite tasks, the exact public planner already does that; testing
LLMs would answer a research question about their decision policies.

## Artifacts and reproduction

- [Revised experiment specification](../CAUSAL_ACQUISITION_REVISION_V2.md).
- [Public model, planners and policies](../collective_lab/acquisition_revision_v2.py).
- [Audit results, all public profiles and source hashes](ACQUISITION_REVISION_V2_AUDIT_20261205.json).
- [Offline audit code](../collective_lab/acquisition_revision_audit_v2.py).
- [Tests](../tests/test_acquisition_revision_v2.py).

```sh
python3 -m unittest tests.test_acquisition_revision_v2 -v
python3 -m collective_lab.acquisition_revision_audit_v2 --output /tmp/acquisition-v2-new.json
```

Use a new output path. Neither command makes provider calls. Exact policy results
are deterministic up to floating-point arithmetic; runtime measurements vary.
