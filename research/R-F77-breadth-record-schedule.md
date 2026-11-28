# R-F77 — R5's yearly breadth record: taken on schedule, once, point in time, and watched

*Cluster F77-BREADTH-RECORD-UNSCHEDULED, fault CL-248. Session prod-f77, 2026-10-14.
Gate `scripts/mc_f77_breadth_schedule.py`; module `adaptive_apex/health/breadth_schedule.py`;
tool `tools/breadth.py`.*

## Gap

R5 (addendum 533, ratified 2026-10-03, verbatim): *"the effective rank is measured yearly
with its sd (0.10 at 3,300 bars), may never fall"*. F13 (addendum 703) built the record and
took the first one by hand on 2026-10-13. Re-verified 2026-10-14: no file under `scripts/`,
`adaptive_apex/` or `tools/` other than the tool itself calls `measure_record` or the tool
(grep over all three, and the capability inventory for `breadth`, `yearly`, `due`,
`cadence`, `overdue`). **What the estate did in the gap's absence:** the next record would
have been taken only if a session remembered, and nothing would say a year had passed.

**What the build does that the check does not require (R3):** the record is TAKEN, not only
alarmed; it is cut at its own date so it reproduces; a hand-run record can never become the
next comparison's baseline; and a scheduled take refuses a frozen reference series.

## Differential — what else could explain "nothing runs it"

| Candidate | Read | Verdict |
|---|---|---|
| a scheduler exists under another name | inventory over `adaptive_apex/`, `scripts/`, `tools/`; grep for every caller | refuted: none |
| the weekly heavy tier runs it | `scripts/run_health_checker.py` `run_weekly_heavy` read whole | refuted: it runs harmony, the enforcement scan, H32, escalation, plants |
| the ruling never asked for a cadence | the ratification note under addendum 533 | refuted: "measured yearly" is ratified text |
| R5 as first worded (a target of eight) governs | the same note: R5 was revised before ratification | refuted: the revised R5 governs |

## Pre-mortem — how this build could be wrong a year from now

1. The nightly takes the record inside an estate copy or on a planted past run day, so a test
   writes a "record" (the evidence snapshot's 2026-10-12 lesson). **Guarded and planted** (I7).
2. A take on the record's own day reads a bar still forming, so the record cannot be reproduced.
   **Measured, and it happened already** (Measurement below).
3. Hand records make never-fall blind. **Simulated** (I6).
4. A frozen reference series is measured as if current. **Found live** (CL-259).
5. The alarm is born in shadow and so cannot sound on the first due night. **Accepted**: the
   take is not a detector and runs in shadow; only the colour is capped (H68).

## Route (R4, in order)

1. **Our own data.** The harness ledger: the nightly wrote receipts on every day from
   2026-09-04 to 2026-10-14 but one (2026-10-03), and the weekly tier's own question
   `ARCH.gaps` appears on every Sunday from 2026-09-13 to 2026-10-11 (derived from data:
   `data/health/harness_ledger.jsonl`). One take of the record: 22 s (measured, 2026-10-14).
2. **The tool's own docstring** says `due` is computed only when someone runs it — the gap,
   stated by its owner.
3. **Provenance and scope.** R5's text; the cluster's note asks for the heavy tier.
4. **Who consumes the record.** Only the next record's never-fall reads it (`_newest_before`).
5. **The store.** `artifacts/breadth/breadth_2026-10-13.json`, one record.
6. **The ledger.** Addendum 703's LEFTOVERS: "the yearly record has no scheduler — CL-248".
7. **External research** — below.

## Research, graded

| Grade | Source | What it says (quoted from source unless marked) | How it is used |
|---|---|---|---|
| A | Chen, Toueg & Aguilera, "On the Quality of Service of Failure Detectors", DSN 2000; IEEE Trans. Computers 51(5), 2002 (read from the authors' PDF) | the common detector "starts a timer with a fixed timeout value TO" at each heartbeat; their algorithm fixes *freshness points* to the scheduled send times, and "In contrast to the common algorithm, the new algorithm guarantees an upper bound on the detection time" | DECIDES the anchored due date: a deadline chained from the last arrival has no bound, one fixed to the schedule does |
| A | Drew et al., "Insights into the Problem of Alarm Fatigue with Physiologic Monitor Devices", PLOS ONE 2014 — **argues the other way** | 88.8% of 12,671 annotated arrhythmia alarms were false positives; "Alarm fatigue occurs when clinicians are desensitized by numerous alarms, many of which are false or clinically irrelevant" | shapes the receipt: one receipt a night, RED only on a lapse, ERROR for a failed take, no nightly "due soon" |
| A | Croushore & Stark, "A real-time data set for macroeconomists", J. Econometrics 105 (2001) 111–130 — **CITED AND NOT QUOTED** (abstract and the authors' description only) | results depend on the data vintage they were computed on | corroborates, decides nothing: the point-in-time rule rests on this session's own measurement |
| B | Beyer, Jones, Petoff & Murphy (eds.), *Site Reliability Engineering*, O'Reilly 2016, ch. 24 — Google's practitioners describing Google's own system; the book sells Google's engineering practice | "In general, we favor skipping launches rather than risking double launches"; anacron "attempts to launch jobs that would have been launched when the system was down"; "The most important state we keep in Paxos is information regarding which cron jobs are launched" | shapes: write-once (never double), catch-up on the first night back, and the record itself is the launch state |
| E | the hand-record "salami" | not in the literature read | pre-registered as a simulated world (I6) rather than argued |

No C source is leaned on.

## Measurement (our own stores)

**Measured 2026-10-14, point in time.** The first record was written at 12:17 on 2026-10-13.
Re-run on 2026-10-14 with every cached bar, it does NOT reproduce on three of five series
(EURUSD effective rank 4.0588 → 4.0587, sd 0.0586 → 0.058; XAUUSD 3.8302 → 3.8282; SPY's sd
0.1014 → 0.0997): a 2026-10-13 bar entered the cache after the record was taken. Cut strictly
before 2026-10-13, the re-run reproduces it **exactly on all five**; cut at "on or before",
it does not. So a record reads bars dated strictly before its own date.

**Measured, stale inputs.** The same run's `data_through`: AMD ends 2026-09-01 and BTC
2026-09-02 — the reader prefers each series' one-off adjusted file, written 2026-09-02 and
never since, while their daily files are current. The first record measured them six weeks
stale and said nothing. Logged as **CL-259** (K04, cluster F13); the scheduled take now names
stale series and refuses to write (`STALE_DAYS` = 7, chosen a priori).

**Measured, the tool's old rule.** "Due when 365 days have passed" puts the records on
2026-10-13, 2027-10-13, then 2028-10-12 and a day earlier every leap year: small with a
nightly take, but every late take (an outage, a weekly tier) would carry forward for good.

## Simulation

`scripts/mc_f77_breadth_schedule.py`, 60 worlds × 30 years (1,740 periods per world model)
on seeds 11 and 7 (fixed) and 20261014 (the run day), driving the real `status` and `judge`;
the real nightly entry point on a temporary estate replays every night of a three-year
stressed world and agrees night by night (891–954 nights, 0 mismatches).

| World | Basis | Missed periods | Doubles | Lateness mean / p99 / max (days) | False RED per 100 periods |
|---|---|---|---|---|---|
| measured | derived from data (1 of 40 nights missed) | 0 | 0 | 0.02–0.03 / 1 / 2 | 0 |
| stressed | chosen a priori (4× misses, two 10-day outages a year, 5% failed takes) | 0 | 0 | 0.61–0.73 / 12–17 / 34–52 | 0.23–0.29 |
| broken | the take always fails | every period | 0 | — | every period RED inside its bound |
| salami | a hand record each month, a 0.30/yr decline | 0 | 0 | — | — ; FALL read on 97.5–98.3% of yearly comparisons |

**The grace, by a rule fixed before the run:** the smallest of 1, 3, 7, 14, 30 days with zero
false RED measured and at most one per 100 periods stressed. **It picked 1 on all three
seeds.** The author's a-priori 7 was refuted by its own rule and is not kept.

**Plants** — each turns its own invariant RED: chained due (I2), hand record as baseline (I6),
hand record counted as the period's (I1), a lapse never RED (I5), take in an estate copy, take
for a past day, shadow suppressing the take (I7). **Reported, not plants:** the weekly-only
take (slower — mean 3.2 days late — but takes every period) and no grace at all, which
raises the stressed false-RED rate to 0.69–1.26 per 100 periods (three to four times the
one-day grace's 0.23–0.29) and breaches the rule's bound on one seed of three (11) — a
real cost, but not a failure on every seed, so it is not a plant. The first run counted
no-grace as a plant; it read RED only through I4's mismatch, so it was dropped rather than
kept free, and its rate was measured on its own once I4 judged each switch by its own rate.

**The gate's own defects, found by running it:** I4 did not discriminate (every plant failed
it through the grace mismatch); I5 counted broken periods by their ERROR nights, and a period
whose first two nights both miss reads RED with no ERROR, so I5 failed on every seed. Both
fixed before the recorded run; neither changed the module.

## Reconciliation — code, vault, research

* **Code vs vault.** The tool computed `due` as 365 days since the newest record; R5 says
  "yearly". The vault's cluster note asks for the weekly heavy tier. **Why they differ:** the
  note was written before anyone measured the take's cost (22 s) or the weekly tier's lag.
  H11 tiers by CHECK COST, so the measured cost decides, and the note's tier is not adopted.
* **Code vs research.** Chained "365 days" is the common timer Chen–Toueg–Aguilera show has
  no bound; anchoring is their fix. The SRE chapter's anacron counts days since the last run
  (chained) — a single machine's catch-up, which this build keeps (the first night back takes
  the record) without letting a late take move the next due date.
* **Research vs research.** Drew et al. argue for fewer alarms; Chen–Toueg for a bounded
  detection time. Reconciled by measurement: the take itself closes the period on its first
  night, so a short grace costs almost no false alarms (0.23–0.29 per 100 periods stressed).

## Classification

K09 (RULED-NOT-BUILT) for the cadence, as logged. CL-259 (found here) is K04 (STALE-INPUT).

## Readings — ~~SELF-RESOLVED, PROVISIONAL until Hussain's confirm~~ (struck 2026-10-15: see the dated note after the four readings)

* **R-F77-1** "yearly" is the first record's anniversaries (a 29 February anchor falls to
  28 February), never 365 days chained from the newest.
* **R-F77-2** the record is taken on the first NIGHT a period is open, not on the weekly
  heavy tier the cluster note names.
* **R-F77-3** a record taken when none is due is allowed only when marked off-schedule, and
  is never a never-fall baseline; never-fall compares scheduled records.
* **R-F77-4** a record reads bars dated strictly before its own date, and a scheduled take
  refuses a reference series that ends more than seven days before it.

*Dated note, 2026-10-15 — what each reading's status now is.*

* **R-F77-1 — RATIFIED as worded** (ledger addendum 715, Hussain, after session prod-35's
  pre-registered break test, `artifacts/breaktest_provisionals_2026-10-14/f77/`): a rolling
  schedule drifted up to 145 days and packed 31 records into 30 years.
* **R-F77-3 — RATIFIED with the wording the break test forced** (addendum 715): an
  off-schedule record is read against the newest SCHEDULED record, **and its AMBER is an
  INTERIM reading**. Letting off-schedule records be baselines hid a staged slow decline in
  15 of 15 years. The receipt's AMBER detail now says INTERIM for an off-schedule record
  (`adaptive_apex/health/breadth_schedule.py` `judge`; test
  `test_an_off_schedule_fall_is_amber_and_says_it_is_interim`).
* **R-F77-4 — RATIFIED with the wording the break test forced** (addendum 715): the 7-day
  limit **DETECTS A FROZEN FEED; it does not bound the record's error** (the admitted error
  at 7 days' lag is at most 0.0041). It is re-read before any series from an exchange with
  multi-day closures joins the reference set (KRX Chuseok gaps run 8 to 11 days). It catches
  the AMD and BTC series frozen since 2026-09-02 (CL-259).
* **R-F77-2 — RATIFIED as worded** (addendum 722, which ratified every self-resolved provisional
  of addenda 581 to 712). It was not in addendum 715's break test, so it was break-tested
  on 2026-10-15 against a refutation rule fixed before the run
  (`artifacts/breaktest_rf77_2_2026-10-15/`): **HOLDS** on three seeds. The weekly heavy
  tier meets the gate's false-RED bar at no grace up to 30 days (one missed Sunday costs a
  week), is 9 to 10 days later at the stressed p99 and 29 days slower to read a broken take
  as RED; the nightly attempt costs the same hang time per period (within 44 s). The 1/7
  rotation is worse than both. The test is the ratified reading's evidence.

The same 2026-10-14 break test found that the `REP_CUT_RHO` cluster cut makes the
representative rank step by about one bet; reproduced here on the real functions (an ADDED
family can read FALL) and logged as **CL-266** in F76 — it is R-F13-2's reading, not this
fold's, and needs a ruling.

None re-opens a settled ruling: R5's words are kept; each reading fills a silence in them.
None duplicates a module: the evidence snapshot's `weekly_due` is a different store's
chained weekly rule, where a day's drift is harmless.

**Agreement:** the three legs agree on the mechanism. The literature (A) says a deadline must
be fixed to the schedule and a launch recorded so it never doubles; the simulation shows the
anchored nightly take misses no period and never doubles in any world, while the chained rule
leaves its period and hand records blind never-fall; and our own stores show the one thing
neither leg predicted — the record's own day is not yet a settled vintage, and two of its five
series were already six weeks stale. They disagree only on the grace: the author's prior said
seven days, the pre-registered rule said one, and the rule was kept.

## Limits, stated

* The question cannot alarm until the detector gate adopts it (H68); the first real due night
  is 2027-10-13, so the prospective leg cannot exist before then.
* The record measures on what the cache holds; CL-259 must be fixed before 2027-10-13 or the
  take will refuse (by design).
* The outage model is one parametric family; the stressed world is a priori.
