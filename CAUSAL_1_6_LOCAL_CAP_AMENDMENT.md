# Local spending-cap amendment — 2 December 2026

The user explicitly requested continuing with the existing uncapped OpenRouter
key. The extra requirement for a non-resetting provider-side key allowance of
at most $5, including BYOK usage, is removed. No account setting is changed.
The previously authorized **$5 total pilot ceiling remains in force locally**.

`pilot_v16_local_cap.py` provides a separately signed operational path. Historical
sources, task seeds, fingerprints, model, provider, prompts, compute limits,
evidence budgets, condition order, scoring and evaluation locks are preserved.
The original pilot ledger must be absent or empty when amending permission;
previous charges cannot be discarded by opening a fresh ledger.

The amended client inherits the frozen request method and Wallet. Before each
paid request it verifies sources and provider prices, reserves a conservative
cost from the remaining $5, and durably records the reservation. Returned cost
replaces it. Missing costs/timeouts retain the reservation and stop execution;
provider errors, overruns and ineligible conditions are not automatically retried.
Any actual provider-side allowance remains an additional availability check,
but need not match the pilot ceiling and may be unlimited.

The local guard relies on conservative token-cost bounds and provider billing.
Without an account-level cap it cannot absolutely prevent a single unexpected
provider charge exceeding its reservation; such a charge is recorded and stops
all subsequent requests. It does not authorize spending the account balance.

This amendment is solely operational. It neither modifies the experimental
estimand nor generates evaluation seeds or permits automatic promotion.
