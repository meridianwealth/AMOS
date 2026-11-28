# Deviation from prereg.md (recorded 2026-10-15, after the first run crashed)

The prereg's grace rule assumed every policy has a qualifying grace in (1, 3, 7, 14, 30).
The first run showed policy W has none (the harness then passed grace None and crashed).
Not foreseen, so handled as follows and stated: the full sweep (real and stressed false-RED
per 100 periods at every grace) is recorded for every policy, "grace": null marks a policy
with no qualifying grace, and such a policy is judged on M1-M5 at the most lenient grace, 30
("judged_at"). This favours the alternative, never the ruling under test. The refutation rule
is unchanged.
