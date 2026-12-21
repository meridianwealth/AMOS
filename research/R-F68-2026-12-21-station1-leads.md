# F68-FORWARD-COST-BASIS #2: first leads, before the four steps (session A5, 2026-12-21)

Session A5, worktree wt-A5. Rows CL-1102, CL-1185, CL-1192, CL-1197, CL-1272, handed from batch
B-2026-12-18. Released back to the pool the same day so that A5 can finish F321 (one hand per
session). **This is not a four-step note.** It records leads only, so the next holder does not
redo them. Nothing here is built or decided.

**Four-step: step 1 of 4**

(Step 1 is started, not finished. The next holder of F68 carries this note on to step 4, or
replaces it with the cluster's four-step note and strikes this one.)

## Leads, row by row (read on this tree, 2026-12-21)

- **CL-1102.** Condition (d)'s limit, "25% of the dial", is RULED spec text:
  `amos_testing_loop_v3.yaml` line 201, T1_exit_up: *"95% CI half-width <= 25% of the dial with
  n >= 30 fills"*. Addendum 691 (F68 #1) left it as ruled: *"Condition (d) is the ruled text, not a
  slip"*. See also `research/R-F68-forward-cost-basis.md` line 63. `containment.contain_cost` already
  records the consistent-units reading (`precision_limit_in_per_fill_dials: 0.5`). Changing the
  limit is section 51's route, a STOP class under drill step 6. A build can at most make (d)'s own
  record name both units. The ask is the section 51 question.
- **CL-1185.** `GBP_USD_A_PRIORI = 1.0` is at `scripts/t2_live_run.py:876`, used at lines 1258, 1394
  and 1462. FX readers already exist; reuse them rather than add a new one (drill step 14, "an existing
  module it duplicates"). `adaptive_apex/runtime/sizing.py` `FxRate` (pair, rate, as_of, all required;
  F286 / CL-1231). `adaptive_apex/research/cell_cost.py:924` maps GBP to `GBPUSD.FOREX`. The cache
  is `data/cache/GBPUSD_FOREX_daily.csv`. `scripts/mc_cl65_sesoi_v2.py:126` reads the last close on
  or before the decision date.
- **CL-1192.** This is the row the ruling holds: the ADV window, and the currency basis of the
  capacity ceiling. Its sites are named in the register row.
- **CL-1197.** `t2_live_gate.shortfall_vs_twin` (lines 198-218) has mixed denominators. Its only
  caller is `scripts/mc_cl276_venue_fill_cost.py:99`.
- **CL-1272.** `forward_edge_check.edge_state` names the registry wherever `breakeven` is None.
  `edge_check_from_stores` passes None when no T2 deployment is present.
