"""Numeric primitives with no domain, no state and no dependencies.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `compliance/shortlist.py` had become
the estate's shared correlation library by accident of history. Measured
2026-08-27, it is imported by:

  * `research/cross_asset_validation` (KC5's electorate)
  * `research/deflated_sharpe`
  * `research/tail_correlation`
  * `runtime/parameter_store`
  * `runtime/universe_state`

**Five modules across three packages depend on a COMPLIANCE module for
arithmetic.** Nothing there is wrong — the functions are correct and well
tested — but the direction is: research and runtime reach sideways into
compliance for date alignment and a Pearson coefficient, neither of which has
anything to do with compliance.

**WHAT THIS PACKAGE IS FOR, AND WHAT IT IS NOT.** It holds primitives that
would be identical in any estate: alignment, a correlation coefficient. It
holds NOTHING that carries a section number, a ruling or a threshold.
`mean_pairwise_correlation` stays in `shortlist` because an architecture
section is what selects the mean-of-pairwise reading over the alternatives;
`CLUSTER_LINKAGE` and `MIN_OVERLAP` stay because they are a-priori choices
this estate made and another estate would make differently.

**This docstring cites no section and no ruling, deliberately.** A reader of
this package should not need the architecture in order to understand it, and
`test_stats_is_a_leaf` enforces that alongside the import rule — it caught
this file's own first draft, which cited three sections while explaining why
sections do not belong here.

**The test of whether something belongs here:** could it move to a different
trading system unchanged, and would that system's architecture have no opinion
about it? Alignment yes. A 0.70 linkage no.

**NOTHING IN THIS PACKAGE MAY IMPORT FROM `adaptive_apex`.** That is the whole
guarantee — a leaf with no edges out cannot participate in an import cycle,
and a cycle is what turns a layering problem into a debugging one. Pinned by
`tests/test_stats_is_a_leaf.py`.
"""
