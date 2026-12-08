# Collaboration pilot prepared — 8 December 2026

The tested source version was frozen and signed before drawing the twelve
actual development states. The prepared artifact is signed with execution disabled.
No paid model requests, executable release or evaluation seeds were created.

## Checks completed

- Blueprint and preparation signatures verified against the existing public key.
- All 129 bound source files matched their frozen hashes.
- Regenerating tasks from the recorded development seed reproduced all twelve.
- Family allocation is four direct, four complementary and four source-check;
  six states are initial and six have one previously acquired observation.
- All observed states have positive probability under the public model, and all
  remaining evidence wallets are nonnegative.
- All 84 request positions were reconstructed using explicitly labelled placeholder
  proposals. Public packets contain only the task specification, acquired
  observations and original/remaining wallet. No development master seed, selected
  hidden world or oracle scores enter the messages. Actual reviews will depend on
  future model proposals; placeholder hashes are not hashes of future responses.
- Maximum-length proposal stress checks on the selected states remained within
  17,884 serialized bytes, below the 20,000-byte request limit.
- Read-only checks of the pinned OpenRouter endpoint passed the frozen price
  ceilings. Account credit covered the $7 ceiling at check time. No exact balance,
  credential or raw account response is published. Recheck before launch.
- No campaign ledger exists, and paid execution remains disabled.

## Selected states

| Index | Family | Original wallet | Remaining | Acquired observation |
|---|---|---:|---:|---|
| 0 | direct | 6 | 6 | none |
| 1 | complementary | 6 | 6 | none |
| 2 | source_check | 4 | 4 | none |
| 3 | direct | 6 | 5 | D0 = 0 |
| 4 | complementary | 4 | 3 | P0T = 1 |
| 5 | source_check | 3 | 1 | SOURCE = 1 |
| 6 | direct | 3 | 3 | none |
| 7 | complementary | 6 | 6 | none |
| 8 | source_check | 3 | 3 | none |
| 9 | direct | 4 | 3 | D0 = 1 |
| 10 | complementary | 6 | 4 | P0T = 0 |
| 11 | source_check | 3 | 2 | CACHE = 2 |

Profiles and full specifications are in the signed preparation. The allocation
uses the previously specified independent draws with replacement; no state was
redrawn or selected based on model errors, disagreement or oracle difficulty.
These are development cases, not a fresh confirmatory evaluation.

## Release status

Preparation is complete. The next operational step is a separately signed
executable release of these exact states and controls, followed by the bounded
pilot and full response/receipt replay. Expected spend remains approximately
$0.40–$1.00, with a hard ceiling of $7 and at most 84 requests. The conservative
maximum reservation total is $6.57216. There is no automatic cap increase, paid
retry, resampling or evaluation promotion.

- [Signed blueprint](COLLABORATION_REVIEW_PILOT_20261208_BLUEPRINT.json)
- [Signed prepared states](COLLABORATION_REVIEW_PILOT_20261208_PREPARED.json)
- [Machine-readable preflight](COLLABORATION_REVIEW_PILOT_20261208_PREFLIGHT.json)
- [Pilot plan](../COLLABORATION_REVIEW_PILOT_PLAN_20261208.md)
- [Offline launcher validation](COLLABORATION_LAUNCHER_VALIDATION_20261208.md)
