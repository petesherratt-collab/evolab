# Lower spending ceiling for the prepared fresh-task study

Available credit is below the prior proposal. Replace the proposed $5 campaign
ceiling with a proposed **$4 hard maximum**, retaining some of the reported
balance. The account balance is not published in study artifacts. The cost
estimate is still $3.31; it is an estimate, not a completion guarantee. A
conservative request reservation can stop the campaign before exactly $4 has
been charged.

This is an operational budget amendment only. Preserve the 36 already committed
tasks, their seeds and world sampling, 72 acquisition episodes, 216 final reports,
all prompts, schedule, scoring, primary analysis and no-retry rules. Do not
regenerate or replace tasks. All original source files and signed artifacts stay
unchanged. The new launcher uses the same execution logic with a four-dollar
admission requirement, and the unchanged wallet enforces that limit per request.

If the ceiling is reached, stop and report an incomplete study. Do not increase
the ceiling, spend the retained balance, reduce the sample after seeing results,
or claim the planned full-sample interval for a partial run.

The signed lower-cap proposal is non-executable. The user's balance update is
recorded as available-budget information; no paid permission is created until
the four-dollar proposal is approved. No paid calls are needed to prepare or test
this amendment. Once approved, the separate permission binds the original task
release, this amendment and its additional sources.

The offline checks cover unchanged execution logic apart from the dollar bound,
the full mocked study and frozen analyzer, refusal of unapproved/higher limits,
and stopping under the actual $4 wallet with no automatic restart.

Operational entry point: `python3 -m collective_lab.fresh_repair_lower_cap_v16`.
Use `verify` without provider calls to check the signed non-executable proposal;
the later `authorize`, `run` and `analyze` actions use this entry point for the
amended ceiling. The old five-dollar launcher is not used for this campaign.
