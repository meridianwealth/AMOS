# F95 / CL-332 — pre-registration (written before the gate, 2026-10-20, HEAD c22fb98)

## The claim under test (CL-332, vault 05-build/open-items.md)

"Paper charges every fx strategy a NOTIONAL-FREE class figure (6.20 bps a side)
that omits IBKR's USD 2.00 per-order minimum, so below USD 100,000 a side paper
under-charges the published fx commission" — consequence stated as "the
permissive direction on the four fx paper strategies' forward scores; the
registry prices the minimum at the notional, paper does not, so two owners of
one cost disagree". Remedy proposed in the cluster note: "price paper's fx legs
at the traded notional through [cost_dial.resolve_cost_dial]".

## What reconciles it before any measurement (station 4)

Ruling under ledger addendum 737 (G10, Hussain, "taking your recommendation for
g10"), condition 2: "its specification is that the twin charges the registry
RATE at the fill's notional, and T2 keeps adding the flat and impact; otherwise
the same design must change T2's restate". Decision 3 under addendum 665: every
cost the forward stage judges is all-in at the deployed size. So under the
ruled design the minimum is T2's to add, not paper's.

## Measurements (all deterministic except W3's draw; nothing live is written)

* M1 per live fx cross, at USD 1,000 / 2,500 / 5,000 (creation) / 10,000 /
  the deployed size read from data/tester/t2_status.json / 100,000: paper's
  per-side charge, the registry RATE per side, the all-in per side, the flat
  per side, as of the gate's as-of with known_by = as_of.
* M2 the per-side gap between paper's class figure and the registry convention
  of ruling R2 (half spread per side): spread_bps + commission_bps against
  spread_bps / 2 + commission_bps for every open fx schedule.
* M3 paper equity of each live fx strategy under three charges — CURRENT (the
  class figure on each fill as recorded), G10 (the registry RATE per side as of
  the fill's day), CL332 (all-in per side at the deployed size) — by the exact
  multiplicative identity of step_paper (entry x 1/(1+c), exit x (1-c)), from
  the strategy's recorded paper trade rows.
* M4 the Kelly mean per step the evidence sizer reads, with and without the
  deployed size's per-side flat netted on each fill (report only).

## Invariants (GREEN conditions), fixed now

* W1 MINIMUM REACHES THE JUDGED CHARGE: for every live fx strategy with a
  deployed dial, paper's per-fill charge plus T2's per_fill_restatement_bps is
  >= the all-in per side at the deployed size, and the restatement equals the
  flat per side to 1e-6 bps.
* W2 THE CL-332 REMEDY DOUBLE-COUNTS: under CL332, paper + restatement - all-in
  per side equals the flat per side (> 0.1 bps, the materiality threshold,
  chosen a priori as 1/10 of the smallest registered fx rate per side) at every
  drawn size below the size where the minimum stops binding.
* W3 CONTAINMENT OVER 2,000 SEEDED WORLDS (deployed size log-uniform on USD
  500..50,000; cross drawn from the live crosses; R-F68-1's margin 0.5): G10
  contains in 100% of worlds; CL332 fails in every world whose flat per side
  exceeds the rate per side; CURRENT's fraction is reported (no threshold: it
  reproduces addendum 737's M1, it decides nothing here).
* W4 IDENTITY: the multiplicative replay equals step_paper run on a seeded
  synthetic series in a scratch state file, to 1e-12, for two charges.
* W5 DECISIONS ARE COST-FREE: the rule signals step_paper executes are
  identical under the two charges, so addendum 789's window rule would restart
  no window on a paper cost change.

## Plants (each must go RED; the unplanted run on the same seed is its twin)

* restate_dropped — T2's restatement returns fills unchanged: W1 RED.
* g10_fed_class_rate — the G10 design fed the class figure: W3 RED.
* identity_no_exit_charge — the replay forgets the exit charge: W4 RED.

## Decision rule, fixed now

If W1, W2 and W3 are GREEN: CL-332's remedy is DROPPED (it contradicts G10
condition 2 and double-counts the minimum T2 already adds), and CL-332 folds
onto G10 `CP-PAPER-SIG` with M1 to M4 as evidence for G10's build. If W1 is
RED at any live strategy: the defect survives for that strategy and the build
proceeds on that part only, at the deployed size, through the registry. If W4
or W5 is RED the gate is broken and nothing is concluded.

Seeds: fixed 20261020 and 7; fresh 1020, run once and recorded.
