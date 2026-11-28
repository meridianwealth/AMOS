# R-CL456-CL491 — the kappa drift watch, and a refusal that reaches no person

*Session adaptive-apex-oneclick-prod-49, 2026-11-03. Cluster F10-LOOP-COST-INPUT
(F10#5), handed by Hussain in session ("Take cluster F10-LOOP-COST-INPUT") and
recorded on the board by amos-assistant. The two open rows were CL-456 and
CL-491. Two faults were found in the build and logged through the door:
CL-503 (the hold route's cost record) and CL-504 (the five registrations, a
ruling).*

## 1. Route (R4, in order)

**CL-456, the claim.** Vault `05-build/open-items.md` CL-456: *"Nothing reads
the declared `WALK_CHARGE` figures against the kappa store they were read
from"*. The file is `adaptive_apex/execution/kappa_estimate.py` (`WALK_CHARGE`,
`WALK_CHARGE_RUN_ON`, `pair_floors`), with `scripts/mc_cl216_cost_notional_basis.py`
(`KAPPA_AS_OF`).
1. Our own data: `data/health/kraken_kappa_samples.jsonl`, 51,543 rows on
   2026-11-03, newest `run_on` 2026-11-03. Read as of the pin (2026-10-29), it
   reproduces the declared figures exactly (BTC n 302 / lower95 1.02483, ETH
   283 / 0.69554, SOL 152 / 0.0). Read as of 2026-11-03 it reads BTC 463 /
   0.99764, ETH 355 / 0.72222, SOL 209 / 0.0.
2. The docstring: `WALK_CHARGE_RUN_ON`'s own comment says *"A charge never
   follows the live store ... the decision is re-run deliberately and
   re-declared here by a dated commit"*. The pin is correct by ruling.
3. Provenance and scope: the declared figures are scoped to their run day, and
   correctly so.
4. Consumer: `walk_decision` (creation's charge) and `walk_charge_line` (the
   nightly). Neither reads the store, by design.
5. The store that records what happened: nothing records the distance.
6. The ledger: addendum 988 RULED option (B) and named the watch: *"a reading
   that records and never blocks"*. Addendum 953 rules the re-run's order:
   register a world first, then re-run.
**Answered at step 6: the defect claim SURVIVES.** No reader of the distance
exists anywhere (clause (b)).

**CL-491, the claim.** CL-491: *"Five creation-loop passes have been refused at
T2 since September for want of a cost schedule, and nothing has told anyone"*.
The file is `adaptive_apex/alerts/queue.py`, with its quote: *"on the FIRST
run (empty outbox) every P1 that already exists is recorded as `baseline` and
NOT sent"*.
1. Our own data: `data/alerts/outbox.jsonl`, 800 rows. Nine `baseline` rows,
   all dated 2026-10-03. Seven are still candidates on 2026-11-03 and none has
   a `sent` row: an OPEN money-path order `WO-2026-09-16-BT-G04`, the
   fix-class-I task `input:WO-2026-09-09-0003`, and the five T2 refusals.
2. The docstring says *"the digest carries counts"*. The digest carries
   `open conditions: 0 P0, 44 P1`, a bare total that names nothing.
3. Provenance and scope: *"Chosen a priori"*. Never ruled.
4. Consumer: `queue.plan` reads `st.baseline and st.sends == 0`, which returns
   `hold` for as long as the condition stands.
5. The store: no send row for any of the seven, so the store confirms the
   silence.
6. The ledger: addendum 550 states this as an honest limit: *"(c) The baseline
   rule means the nine conditions above will NEVER be sent as alerts; they are
   in the digest's counts and the run room."*
**Clause (c) answers it.** A declared limit explains why no measurement exists
(here, why there was no send). It never says the outcome is acceptable. The
claim SURVIVES, and it is wider than the row: seven conditions, not five.

## 2. Check what exists

`tools/capability_inventory.py --check` for "walk drift" and "kappa drift"
found nothing; for "registration need", "baseline", "never sent" and "digest"
it found the alerts modules and `quote_windows.py`. Nothing reads the drift.
The registration-needs reader exists (`cell_cost.open_registration_needs`) and
is read only by `rules.cost_registration_needs`, which pages creation-pass
needs only. Nothing duplicated: the watch reads `pair_floors`, the gate's
`KAPPAS` (by `ast`, never copied) and the gate's bracket rule; the release
reuses the queue's own quiet hours, ack and mute.

## 3. Sources, graded

| Grade | Source | What it says, and what it is used for here |
|---|---|---|
| A | Wang, Yang, Chen & Shah, "An Overview of Industrial Alarm Systems: Main Causes for Alarm Overloading, Research Status, and Open Problems", *IEEE Trans. Automation Science and Engineering* 13(2), April 2016 (read from the co-author's PDF) | p.12: stale alarms are those whose durations are *"exceptionally long (e.g., more than 24 hours)"*; p.7: alarm floods *"include a large amount of nuisance"* alarms; p.9: suppression of consequential alarms is recommended *"in particular, during alarm floods"*. Used for `BASELINE_SHELF_S` = 24 h, and as the argument AGAINST re-paging a backlog all at once |
| A | Cvach, "Monitor alarm fatigue: an integrative review", *Biomedical Instrumentation & Technology* 46(4), 2012 (CITED AND NOT QUOTED: read through a search abstract only) | desensitisation follows from high false-alarm rates and nuisance alarms. It shapes nothing here beyond the flood budget's direction |
| B | IChemE, *Alarm management: a practical guide* (2021), slide 15, tabulating IEC 62682 and EEMUA 191 KPIs (a professional body that sells training and the standards' interpretations) | peak rate *"<10 in first 10 minutes"* (both standards); *"No of unauthorised suppressions 0"*; standing/stale alarms *"<5"* (IEC) and *"<10"* (EEMUA). Used for `RELEASE_MAX` = 9 in `RELEASE_WINDOW_S` = 600 s |
| B | Ewaschuk, "My Philosophy on Alerting", the source of Google's SRE chapter (Google sells cloud and SRE services), as quoted in `research/R-ALERTS-notifications.md` §2 | sub-critical alerts go to *"ticket systems, daily reports, or email workflows — but always with accountability mechanisms to prevent alerts from being systematically ignored"*. Used for naming every shelved condition in the digest. (R-ALERTS grades the SRE book A; on this rubric it is B, since a vendor publishes it and it is not peer-reviewed. The disagreement is stated, not resolved, and nothing here rests on the A.) |
| A | Roll, *J. Finance* 39(4) 1984; Corwin & Schultz 2012; Abdi & Ranaldo 2017; Ardia, Guidotti & Kroencke 2024 (EDGE), as graded in `research/R-F12-registered-costs.md` §4a | the spread estimators behind CL-504's figures: Roll identified only where the serial covariance is negative, and the daily-bar estimators refuted on planted worlds. Reused, not re-derived |

**The source that argues the other way.** Wang 2016 and the IEC/EEMUA flood
KPI argue against what the row recommended. Read literally, the row's remedy
("read the T2-origin entries where no creation-pass entry exists") pages all
37 open needs at once, 32 of them duplicates of T2 alerts already sent and
repeated. That is a flood by the standard's own definition, and it is why the
build releases under a budget and keeps the per-instrument P1 rule as it is.

## 4. Differential (at least two candidate gaps)

**CL-491.**
- (G1) *The registration-needs rule is too narrow*, the row's own reading. The
  test that separates it: 33 of the 37 needs are hold-route instruments whose
  T2 refusals WERE sent (outbox: 35 `sent`, 35 `repeat` on `t2:*` keys). Only
  the baselined five reached nobody. Widening the rule would duplicate 32
  sends and still leave the money-path order and the input task silent.
- (G2) *The first-run shelf never expires.* Every baselined condition still
  standing is silent, whatever its kind. The seven are exactly the baselined
  set minus the two that cleared. **G2 is the gap.** G1 is its symptom on one
  source.
- (G3) *The hold route writes no registration need.* A real gap (CL-503), but
  not this one: those refusals reached Hussain.

**CL-456.**
- (G1) *No reader of the distance exists*: confirmed at R4 step 5.
- (G2) *A distance alone is not the signal.* A bare delta does not say whether
  the deliberate re-run is due. The rule's decision depends on the floor ONLY
  through which registered worlds sit at or above it (`monte_carlo`:
  `for k in KAPPAS if k >= kappa_floor`, P3 over `(1.0,) + KAPPAS`), so the
  bracket is the exact due signal. Measured: ETH moved inside its bracket and
  read P3 at both floors; BTC crossed two worlds and still read P2 (§7). The
  build answers both G1 and G2.

## 5. The gap, named (R3)

**CL-456.** Missing: any reader of how far the declared walk-charge figures
have moved from the store. Today the gate is pinned (by ruling), the
declaration is pinned (by ruling), and the drift is invisible by design until
a session reads by hand. **What the mechanism does that the check does not
require:** it says WHEN the re-run under 953 is due, exactly (a bracket
crossing). It names a pair that gains its own bound without a declared
decision, and a declared pair that loses its bound. It flags where a world
must be registered first.

**CL-491.** Missing: any route by which a first-run baseline reaches a person
while it stands. Today seven conditions stood unsent for 31 days. **What the
mechanism does that the check does not require:** it releases EVERY baselined
condition, not the five (the money-path order and the input task included).
It bounds the release by the standards' flood rate. It names every shelved
condition in the daily digest, and it puts the registration-needs list in
front of a person with the act and its ruling status.

## 6. Classification (the drill's step 6)

- The drift watch: records only. No money, order, universe or compliance act;
  no new number in a decision path; no amendment. **Not a HALT.**
- The time-limited shelf and the digest lines: delivery of conditions other
  modules already decided, to the one operator, through the ratified channel.
  They change no condition and no tier, so no decision path is touched. Two
  constants carry a primary-source provenance (§3). **Not a HALT.** They are
  self-resolved as **R-CL491-1, PROVISIONAL**, and sent to amos-assistant.
- **The five registrations ARE a HALT class:** a new number in T2's decision
  path. Parked as CL-504 (Needs a ruling YES), with figures, options and a
  recommendation. Nothing is registered.

## 7. Measured on this tree

- The rule re-run, `monte_carlo` at the pinned and the current floors (the
  real gate, 100,000 cells a world): BTC 1.0248 -> P2 (break 27 of 27, P3 9 of
  9); at 0.9976 -> P2 (break 54 of 54, P3 27 of 27). ETH 0.6955 and 0.7222 ->
  P3 (break 79 of 81, P3 36 of 36), identical. SOL 0.0 -> P1 at both. **No
  tier would change today.** BTC's re-run is due by the bracket rule (it
  crossed 1.0 and 1.0142) and reads the declared P2.
- The drift line on the live store, as of 2026-11-03: BTC RE-RUN DUE, ETH and
  SOL MOVED IN BRACKET. As of 2026-10-29: all three UNCHANGED (the twin).
- The outbox: 9 baselines on 2026-10-03; 7 still candidates on 2026-11-03,
  none ever sent. On the first poll of a release carrying this code, seven
  messages go once (inside the budget of nine), each carrying the line
  "standing since the notifier's first run (2026-10-03)".
- The registration needs on 2026-11-03: 37 instruments, 38 strategies (5
  creation, 33 hold-route; DPLM.LSE carries one of each).

## 8. The simulation leg

`scripts/mc_cl491_baseline_reach.py`, pre-registered in its own docstring
before its first run. Ten-day notifier timelines (15-minute polls, a random
start hour, a first-run backlog of 0 to 60 with half standing, fresh arrivals
at up to 20 a day, an operator who acks half of the sends), the REAL
`queue.plan` and `queue.dispatch` over an in-memory outbox. Invariants: I1
reach (36 h), I2 not before 24 h, I3 no release as the tenth send in ten
minutes, I4 nothing cleared is released, I5 no release in quiet hours, I6
every non-baseline decision equal to a plan without the baseline keys, and I0
(the shipped constants are the pre-registered ones). **GREEN on fixed seeds
20261103, 491 and 7 plus fresh seed 31103, 60 worlds each, byte-identical on
two runs; all four plants RED** (never, no-budget, ignore-quiet, no-shelf).
Record: `artifacts/mc_cl491_baseline_reach/gate_seeds_20261103_491_7_31103.json`.

**Two defects in the gate itself were found by running it.** The first plant
run read `no-budget` and `no-shelf` NOT FIRED: I2 and I3 compared against
`queue.BASELINE_SHELF_S` and `queue.RELEASE_MAX`, the very constants those
plants patch, so the invariants moved with the plant. They now read the
pre-registered values held in the gate, and I0 was added so the healthy run
proves the shipped constants equal them. The first fresh seed tried
(20261103) was also a fixed seed; the fresh run used 31103.

The drift watch moves no figure, so it has no Monte Carlo. Its exactness claim
is pinned by `tests/test_cl456_walk_drift.py`
`test_the_rule_reads_the_floor_only_through_its_bracket`, on the gate's own
`monte_carlo`.

## 9. Break test before adopting

- *Reused holdout, hindsight labels, small N per cell, uncounted trials:* none.
  Nothing judges a strategy.
- *Cost differences:* none moved. CL-504 records the size of the difference a
  registration WOULD make (two to eight times the creation charge).
- *A settled ruling re-opened:* 988's "records and never blocks" is respected
  (the watch moves no receipt outcome, pinned by test). The alert tiers of 536
  are unchanged. The baseline was a priori, not ruled.
- *An existing module duplicated:* none (§2).
- *What breaks:* a large shelf released at once (the flood). Fixed by the
  budget. A release in quiet hours: fixed by deferral. A release of an acked
  or muted key: refused. A gate whose invariants read patched constants: fixed
  (§8).

## 10. Pre-mortem

*Assume this failed in a month. Why?* (a) The notifier's outbox is reset or
moved, the next first run baselines 40 conditions, and the next day releases
them nine per ten minutes for 45 minutes. That is inside the standard and
still a lot. It is stated, not prevented. (b) The drift line reads RE-RUN DUE
for weeks and nobody acts, because it records only, by ruling. The act it
names is 953's and needs a session. (c) A peer changes `monte_carlo` to read
the floor directly. The exactness test then fails, which is the point.

## 11. Reconciliation

The code (`queue.plan`) holds a baseline for ever. The vault ruled the tiers
and quiet hours, never the baseline, and the ledger called the silence an
honest limit. The research says a suppression must be time-limited and listed.
They disagree because the a-priori choice was made before any condition had
stood for weeks, and its limit was declared rather than measured. For the
drift: the code and the vault agree that the charge is pinned; the vault
asked for the reader; the gate's own rule supplies the exact due signal.

**Agreement:** the three legs agree that a first-run suppression must expire
and that the expiry must not flood. The literature gives 24 h and fewer than
10 in 10 minutes, the simulation holds both on every world while every
standing condition is reached, and the store measures seven conditions silent
for 31 days. They DISAGREE with the row's own remedy, which the flood KPI
refutes as written. For CL-456 the code, the ruling and the measurement agree,
and the measurement adds that a crossing need not change the tier (BTC today).
