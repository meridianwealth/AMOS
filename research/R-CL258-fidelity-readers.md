# R-CL258 — who reads T2's cost-fidelity reading, and which readings may page

Fault CL-258 (cluster F68-FORWARD-COST-BASIS, register row L54
`CR-FORWARD-COST-BASIS`). Session prod-7a, 2026-10-15. Builds on
`research/R-CL225-containment-fidelity.md`, which made the reading and
deliberately gave it no reader.

## 0. Pre-registration (fixed before `scripts/mc_cl258_fidelity_readers.py` has run)

**The gap, named (R3).** `containment.fidelity_block` writes a two-sided,
two-level reading into each T2 row's `pool.own.fidelity`, and nothing reads
it. No nightly line, alert or digest shows it, and no venue fill can reach it.
Today the system's only answer to "is the registry proven too high or too low
on fills" is a session opening `data/tester/t2_status.json`.

**What is built.**
1. `containment.fidelity_digest(status)`: the ONE reader. Per row it gives the
   source, the state at both levels and n. It counts the rows without a
   reading, each with its reason. It returns the decisive readings
   (UNDERSTATED or OVERSTATED) split by source, and a one-line phrase.
2. **The nightly line** `COST FIDELITY (T2 (c) record):` and the capability
   receipt `cost.fidelity` in `run_full_assurance`. The receipt reads:
   - SKIPPED with no status, or with no row carrying a reading;
   - AMBER when a VENUE-sourced reading is decisive at either level;
   - otherwise GREEN, with every decisive PAPER reading named in the line as
     "model vs model (G10)".
3. **The alert** `rules.cost_fidelity`: one P1 per (strategy, level) for a
   decisive VENUE reading. Paper readings are never a candidate.
4. **The venue seam.** `containment.venue_fidelity_absent(reason)`: each priced
   T2 row's cost block carries `fidelity_venue`, a reading of the canonical
   shape. Today it is UNMEASURED and its reason names the missing producer of a
   venue fill's realised cost. The producer is logged as its own fault through
   the door.

**The provisional this fold self-resolves — R-CL258-1.**
- A paper-sourced fidelity reading never pages and never ambers. It is printed
  by name nightly.
- A venue-sourced decisive reading pages at P1 and ambers `cost.fidelity`.
- The grounds are §2 and §3.

**The gate's legs.** These are fixed now; the gate is GREEN only if every leg
holds on every seed.
- **I1, no information lost by not paging paper.** On worlds where the VENUE's
  true cost is 0.5x, 1x or 3x the registry and only paper fills exist, the
  paper reading's state distribution is identical across the three venue
  truths. Paper fills are charged by the twin's model and never depend on the
  venue. Tolerance: an exact match, because the same seed gives the same fills.
- **I2, a venue decisive reading pages.** A planted venue reading that is
  UNDERSTATED, OVERSTATED or decisive at either level yields exactly one P1 per
  (strategy, level) and an AMBER receipt, on every planted world.
- **I3, quiet twins.** A venue reading of CONSISTENT, UNRESOLVED or UNMEASURED
  yields no P1 and no AMBER. Every paper reading in any state yields no P1 and
  no AMBER.
- **I4, no silence.** A row without a reading is counted with its reason, and
  never read as CONSISTENT. A status with zero readings is SKIPPED, never GREEN.
- **I5, the other alarms do not move.** `t2_verdicts`, `cost_drift` and
  `cost_registration_needs` return the same candidates with the new rule as
  without it, on every planted status.
- **Plants that must go RED** (each a deliberately broken reader):
  - a reader that pages paper;
  - a reader that reads only the all-in level and misses an uncertain-level
    venue error;
  - a reader that drops rows without a reading silently;
  - a reader that keys the alert on the state alone, so two strategies collapse
    into one P1.
- **Seeds:** fixed 2581017 and 2581018 (not dates), plus the run day as the
  fresh seed. A fresh seed equal to a fixed one is refused.

## 1. Station 1 — what the row said, and what is true (measured 2026-10-15, HEAD 65a9f23)

- **"Read by nothing": TRUE, measured.** A grep of `adaptive_apex/`, `scripts/`
  and `tools/` for the key finds only its writer in `containment.py`, CL-225's
  gate and tests, and two comments. The live status as of 2026-10-15 carries
  `pool.own.fidelity` on 7 of 15 rows, all paper and all UNMEASURED at both
  levels. The other 8 carry none: 5 REFUSED with "cost dial ABSENT", and 3
  HOLDING because the cost at the deployed size is UNMEASURED.
- **"No venue fill ever reaches it": TRUE, and the cause is deeper than the
  row says.** `exchange_rate_wire.live_shortfalls` reads a top-level
  `strategy_id` and `shortfall_bps` per row of `data/tester/live_orders.jsonl`.
  The only writer, `scripts/t2_live_run.py` `_live_order`, writes `as_of`,
  `order` and `result`, so it writes neither. `t2_live_gate.shortfall_vs_twin`
  (T-R2) has no caller. And its `implicit` part is live minus the TWIN's
  pessimistic fill, which is not a cost against a reference price. So no venue
  fill can reach T-R8 or this reading, even after R-CL-21 opens. That is a
  separate fault: it has no producer and no defined unit. It is logged through
  the door and is not built here (§5).
- **The precedent the readers follow, derived from the code.**
  - `cost_drift` is the nightly's measured-against-registry line: SKIPPED when
    nothing is measured, AMBER on DRIFT or ABSENT, and every row naming the
    registry act.
  - `rules.cost_drift` pages P1 on the same conditions.
  - `rules.t2_verdicts` pages any non-holding state, so a refusal by (c) on
    paper already pages through its STATE. A second page on the fidelity of the
    same paper fills would be one fact raising two alarms, which is the R-002
    shape `protocol_lens.py` refuses by name.

## 2. Graded sources

| grade | source | quoted | what it decides here |
|---|---|---|---|
| A | Wickens & Colcombe 2007, Human Factors 49(5), "Dual-Task Performance Consequences of Imperfect Alerting Associated With a Cockpit Display of Traffic Information" — **AGAINST suppressing** | "There is justification for increased false alarm rates, as miss-prone systems appear to be costly." Also: "decreasing compliance with the alert – the 'cry-wolf' phenomenon" as the false alarm rate rises | a reader that pages less must show it MISSES nothing it could have caught; hence leg I1 |
| A | the same paper's cited line of work (Dixon & Wickens 2006; Dixon, Wickens & McCarley 2007, Human Factors 49(4)) — CITED AND NOT QUOTED here | (read only through Wickens & Colcombe's summary) | shapes nothing beyond the cry-wolf mechanism quoted above |
| B | The Joint Commission, Sentinel Event Alert 50, 2013-04-08 (a regulator's incident database: not peer-reviewed and not selling; the A to E scale has no slot for it, so it is graded B for being measured but not refereed) — **AGAINST, from the other side** | "Of the 98 reported events, 80 resulted in death"; clinicians "may turn down the volume of the alarm, turn it off, or adjust the alarm settings outside the limits that are safe" | an alarm that cries wolf gets switched off, and switching off kills: a paper page that fires on G10's known gap for months is the alarm that teaches the operator to mute `COST FIDELITY` before a venue reading arrives |
| B | ANSI/ISA-18.2 alarm definition, as restated by vendors who sell alarm management (Emerson, exida; the standard's own text is paywalled and not read) | an alarm is an indication "that requires a response"; if the operator can only acknowledge it, "it is not an alarm" | a paper reading has no operator response: the twin's rate is G10's, and G10 is ruled with a deadline (addendum 737). A venue reading has one: a registry correction by dated commit |

## 3. Measured and simulated

**The gate.** `scripts/mc_cl258_fidelity_readers.py` is GREEN, and its record
is under `artifacts/cl258_fidelity_readers_2026-10-15/`.
- 19 of 19 twins hold and 4 of 4 plants go RED.
- Seeds: 2581017, 2581018 and the run day 20261015, at 400 planted worlds each.
- Two runs gave one digest, `bfa3a1f9848d6fc3`.

**I2 and I3.** On every world of every seed, the alert's candidate set equals
the oracle's decisive VENUE set exactly. Every candidate is P1. The receipt is
AMBER if and only if that set is non-empty. Venue-decisive worlds were 337–344
of 400 per seed, and paper-decisive worlds 343–352: both conditions were
exercised, and no paper reading ever paged.

**I4.** Rows without a reading are counted exactly on every world. A status
whose rows all lack a reading reads SKIPPED.

**I1.** On paper-only worlds, the digest line, the outcome and the alert are
identical whether the venue's true cost is 0.5x, 1x or 3x the registry. Zero
pages at 3x.
- **This is true BY CONSTRUCTION of the generator**, which is the claim's
  point: paper fills are the twin's model.
- The measurement that makes it a fact about the estate, not the simulation,
  is derived from data: in the 2026-10-15 snapshot (sha256 `29be4bb1…`, the G10
  break test's), every one of the 19 paper fills charges its explicit cost
  from the class table and nothing else. That is 5.51 bps for equity, and
  6.2 bps for fx (29.45 before the fx v2 schedules).
- `step_paper` takes no venue input at all (`adaptive_apex/testing/t1_paper.py`,
  `cost_side` its only cost argument).

**I5.** `rules.evaluate` on the real root returns the same 7 other candidates
with the rule as without it, and 0 fidelity candidates live.

**Plants** (red worlds out of opportunity worlds, over three seeds):
- P1, paging paper: 993 of 993.
- P2, all-in level only: 1,023 of 1,023.
- P3, dropping rows without a reading: 747 of 747.
- P4, keying on the state alone: 958 of 958.

**Live re-score (R3 gates the stage, measured).** The real T2 station was
re-run on today's stores (as of 2026-10-15) into the scratchpad. The live
status was byte-identical before and after (md5 `be7fc5a1…`).
- 0 of 15 states moved.
- The new readers read: 17 readings on 10 rows (7 paper, 10 venue), every one
  UNMEASURED at both levels; 5 rows without a reading, each "cost dial ABSENT";
  outcome GREEN; 0 alerts.

## 4. The reading, and its departures

The gate held on its pre-registered legs. **Two departures, both defects in
the gate found by RUNNING it, neither in a reader:**
1. **P1's opportunity worlds.** The first run counted every world with a
   decisive paper reading. On 47 of 1,040 such worlds, every paper key
   duplicated a decisive venue key (same strategy, level and state), so the
   plant's output equalled the right one and could not be seen. The
   opportunity is now "a decisive paper key not also a venue key". The plant
   is unchanged.
2. **P4's opportunity worlds.** The first run counted every world with two
   venue strategies. Where their states differ, a state-only key collapses
   nothing (4 of 576). The opportunity is now "two venue keys share a state",
   which also covers one strategy's two levels collapsing.

Neither changes a twin, a threshold or a reader. Both are recorded beside
the gate's own comments.

## 5. Known gaps (each a LEFTOVERS line in the addendum)

- No venue fill carries a realised cost. The producer, and the definition of a
  venue fill's cost against a reference price at the fill's own notional, are a
  new fault through the door. Until it lands, `fidelity_venue` is UNMEASURED by
  declaration and the P1 can never fire in production. It is built and tested
  on plants only.

**Agreement:** the legs agree on the split by source.
- The A source's demand, that a quieter alarm must miss nothing, is met by I1.
  Paging a paper reading would add alarms and no detection, because paper
  fills cannot see the venue (measured on the snapshot, and simulated).
- The B sources' demand, that an alarm must have a response and must not cry
  wolf until it is muted, is met by paging only venue readings, which own a
  response (a dated registry commit).
- Where they DISAGREE: Wickens & Colcombe favour a lower threshold even at the
  cost of false alarms. This rule's threshold for a venue reading is
  unchanged: any decisive state at either level pages. It is the SOURCE that
  is filtered, not the threshold.

**What re-opens it:**
- the first venue fill carrying a realised cost (CL-276), at which point the
  venue P1 can fire for real and its rate is measured;
- G10's build, after which a paper reading compares the twin's registry rate
  with the registry, so a decisive paper reading becomes a defect in the twin
  and not a model gap;
- a decisive paper reading that turns out to have carried venue information.
