# Long run v2: results

**Status:** complete. All 9 planned v2 runs finished on 2026-12-25, before the
Amendment 2 deadline, so the fallback was not used. The three v1 cloud runs
count as arm A, replicate 0, as planned. Plan: `LONG_RUN_V2_PLAN.md`.

## Verdict

| Frozen rule | Required | Observed | Met? |
|---|---|---|---|
| Feedback fixes rule-following | lower invalid rate on every seed, and pooled rate down by at least half | lower on 2 of 3 seeds; pooled 75.3% → 40.5%, down 46.2% | **No** |
| Feedback helps the search | better mean training fitness on at least 2 of 3 seeds, and mean test return no worse | training better on 2 of 3; test worse on 2 of 3, and −0.0087 against −0.0083 overall | **No** |
| Kill result | pooled rate down by less than a quarter | down 46.2% | **Not triggered** |

The test clause did not say whether it applied per seed or overall. It fails
either way: only seed 20261215 meets both parts.

**The outcome table has a gap.** It has no row for a fall between a quarter
and a half. The plan's statement that no outcome was unreadable was wrong.
The result is labelled **partial effect, no pre-agreed next step**.

## By seed

A is no feedback, B is feedback. Fitness and returns are means of two runs.

| Seed | Invalid A | Invalid B | Training A | Training B | Test A | Test B |
|---|---|---|---|---|---|---|
| 20260927 | 89.2% | 18.6% | 0.0168 | 0.0448 | −0.0145 | −0.0226 |
| 20261215 | 73.8% | 40.7% | −0.0279 | −0.0156 | +0.0048 | +0.0185 |
| 20261216 | 42.1% | 53.0% | 0.0200 | −0.0020 | −0.0152 | −0.0220 |

## By run

Trades are validation / test. Unfilled is out of 7,980 places.

| Arm | Rep | Seed | Invalid | Unfilled | Distinct strategies | Training | Test | Trades |
|---|---|---|---|---|---|---|---|---|
| A | 0 | 20260927 | 78.4% | 1,858 | 4,811 | 0.0039 | −0.0052 | 0 / 1 |
| A | 1 | 20260927 | 97.1% | 6,845 | 1,003 | 0.0296 | −0.0237 | 5 / 3 |
| B | 0 | 20260927 | 20.1% | 0 | 6,753 | 0.0445 | −0.0222 | 3 / 3 |
| B | 1 | 20260927 | 17.1% | 0 | 7,444 | 0.0450 | −0.0230 | 5 / 3 |
| A | 0 | 20261215 | 88.0% | 3,676 | 3,287 | −0.0215 | +0.0099 | 0 / 1 |
| A | 1 | 20261215 | 25.8% | 75 | 6,908 | −0.0343 | −0.0002 | 1 / 2 |
| B | 0 | 20261215 | 48.2% | 9 | 7,520 | −0.0007 | +0.0371 | 2 / 2 |
| B | 1 | 20261215 | 30.6% | 0 | 6,798 | −0.0305 | −0.0002 | 1 / 2 |
| A | 0 | 20261216 | 36.9% | 257 | 5,510 | 0.0168 | 0.0000 | 0 / 0 |
| A | 1 | 20261216 | 46.7% | 666 | 5,467 | 0.0232 | −0.0304 | 1 / 2 |
| B | 0 | 20261216 | 55.6% | 109 | 7,160 | 0.0038 | −0.0440 | 1 / 4 |
| B | 1 | 20261216 | 50.1% | 67 | 6,806 | −0.0078 | 0.0000 | 0 / 0 |

## Other findings (observed)

1. **Less waste.** Pooled unfilled places fell from 13,377 to 185, and model
   calls from 139,802 to 80,331.
2. **Feedback changed some errors and not others.** As a share of all
   attempts:

   | Rejection | A | B |
   |---|---|---|
   | `MAX_POSITION_OUT_OF_RANGE` | 32.1% | 4.6% |
   | `SLOW_WINDOW_TOO_LONG_FOR_MARKET` | 6.8% | 0.3% |
   | `FAST_WINDOW_TOO_SMALL` | 10.3% | 7.7% |
   | `SLOW_WINDOW_MUST_EXCEED_FAST_WINDOW` | 26.0% | 27.6% |

   Window order is 68% of the rejections left in arm B.
3. **Runs vary widely.** Without feedback, the two runs on seed 20261215 had
   invalid rates of 88.0% and 25.8%.
4. **More valid proposals did not always mean better fitness.** On seed
   20261216, B tried more distinct strategies than A and ended lower. On seed
   20260927, the A run with 97.1% invalid beat the one with 78.4%.
5. **Against the single operator run per seed**, 4 of 6 B runs and 2 of 6 A
   runs had higher training fitness. **Superseded 2026-12-26:** on seed
   20260927 that operator run was the worst of 21. Against the median of 21
   operator runs, the count is 2 of 6 for each arm. See
   `OPERATOR_SPREAD_RESULTS.md`.

## Interpretation

*Interpretation:* the model uses feedback about a limit on one number, but not
about a relation between two numbers. Asking for `fast_window` and a positive
gap would make the window-order error impossible. That is a candidate for v3,
not something v2 tested.

## Deviations

- **Amendment 1.** Two copies of the script ran at once and interleaved 7
  ledgers. One complete hash chain was extracted from each by a rule written
  before outcomes were examined. No record was changed. In
  `v2-A-r1-seed20261215` the chain used is the second copy's, because the
  first stopped at generation 171.
- GPU hours are not reported, as Amendment 1 requires.
- The last two runs were made on 2026-12-25 by the locked script. Each ledger
  holds a single chain.

## Limits

Two runs per arm and seed: directional readings, not statistical tests. One
4B model build, one five-field grammar, three synthetic markets.

## Evidence

All 12 ledgers pass `verify_ledger`, hold 400 generations in order and one
final record, and record model build `68ceab7e468a`. The 9 v2 ledgers record
the frozen `long_run.py` (`1257778d…`); the v1 code did not record a
fingerprint. Files: `runs/v2-*.jsonl`, `runs/cloud-4b-seed*.jsonl`, and the
damaged originals in `runs/incident/`.
