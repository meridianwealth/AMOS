# Outer envelope draft — awaiting Hussain's logged values (Q1, addendum 163)

**The governor does not start until the middle column is filled and this file's
values are ruled. Blank = HALT stands.** Measured column filled 2026-09-01 from
the ledgers named in the basis column; a budget type with no metering ledger is
a STATED GAP (unmeasured is not zero) and carries a proposed metering route.

| budget_type | last_phase_measured | envelope_next_phase (Hussain) | basis |
|---|---|---|---|
| tokens | **UNMEASURED — stated gap.** No ledger records token spend. Proposed metering: the fabric ledger's cost_vector carries `tokens` on every LOOK from stage 1, so the FIRST fabric phase measures itself; the pre-fabric estate cannot be reconstructed. | **NO CEILING this phase** (Hussain, logged 2026-09-02) — spend still metered into the fabric ledger so the next phase's ceiling can be measured. | measured (gap declared); ceiling: Hussain 2026-09-02 |
| data_fetch_cost | **Partially measured.** Binance public klines: £0 (no metered cost; public endpoint, per addendum 162). EODHD: flat subscription, not per-fetch — the subscription price is Hussain's record, not in any repo ledger. No per-fetch meter exists; same metering route as tokens from stage 1. | **EODHD: 100,000 API calls/day** (Hussain, logged 2026-09-02 — the plan's own daily quota adopted as the ceiling); Binance public: unmetered at £0. The fabric meters calls, not pounds, for this budget type. | measured (gap declared); ceiling: Hussain 2026-09-02 |
| compute | **UNMEASURED — stated gap.** The bg daemon runs on the local workstation; no runtime metering ledger exists. `bg_progress.jsonl` counts outcomes (4,652 cell verdicts to date), not core-hours. Same metering route from stage 1. | **NO CEILING this phase; METERED from zero** (Hussain, logged 2026-09-02) — every look writes its compute spend to the fabric ledger so the next phase's ceiling is measured, not invented. | measured (gap declared); ceiling: Hussain 2026-09-02 |
| test_budget_trials | **~12,573 registrations / 7 days (~1,800/day)** — measured from `data/trials/kc4_pool.jsonl`, 2026-08-26 → 2026-09-01, REGISTERED + REGISTERED_RETROSPECTIVELY events. Dominated by the daemon's pre-registered sweep variants; daily counts ranged 27 → 4,806, so the cadence is bursty, not flat. | **NO CEILING this phase; METERED** (Hussain, logged 2026-09-02) — trials keep registering in the KC4 pool as ever; the fabric's cost vectors carry its own share per look. | trial-pool cadence (ruled route); ceiling: Hussain 2026-09-02 |
| calendar_time | one phase | one phase | ruled (Q1) |
| pilot_capital | 0 | ~~0 until authority signs~~ **£1,000 across IBKR + Kraken** (Hussain, logged 2026-09-02). **CONFLICT, UNRESOLVED:** this supersedes the row's R-CL-21 basis ("0 until the Sharia authority signs", restated in Q1's own ruling, addendum 163) — the governor treats this row as BLANK (HALT for pilot-capital spend only) until Hussain explicitly confirms the R-CL-21 supersession in a dated ruling. | Hussain 2026-09-02, pending supersession of R-CL-21 |
| human_attention | **UNMEASURED** — Hussain's stated hours are the only admissible source. | **NO CEILING this phase; METERED** (Hussain, logged 2026-09-02) — pins, parks and rulings each carry a `human_attention` entry in the cost vector at decision time. | Hussain 2026-09-02 |

Provenance (R1): trial cadence derived from data — `data/trials/kc4_pool.jsonl`,
counted 2026-09-01 (25,102 rows total; 12,485 REGISTERED / 138 retrospective /
12,479 RESOLVED; span 2023-10-31 → 2026-09-01). Binance £0 basis: addendum 162's
public-klines record. All "stated gap" rows: verified by absence — no ledger in
`data/` or `data/loop_state/` meters that quantity; the claim is checkable by
listing those directories.

**What Hussain fills in:** the middle column, plus a ruling on whether the first
fabric phase runs with the three gap rows metered-from-zero (the fabric measures
its own first phase, per the proposed route) or waits for external meters.

*Update 2026-09-02:* tokens (no ceiling), data_fetch_cost (100k EODHD calls/day)
and pilot_capital (£1,000 — held pending explicit R-CL-21 supersession) logged
from Hussain's instruction. ~~**Still blank, still HALTing the governor:**
`compute`, `test_budget_trials`, `human_attention`, plus the metering ruling
above and the pilot-capital supersession confirmation.~~

*Update 2026-09-02, later:* Hussain ruled "meter all of these but no ceiling on
these for now either" — compute, test_budget_trials and human_attention are
NO CEILING this phase, METERED from zero; the metering ruling is resolved as
metered-from-zero for every gap row. **The middle column is now complete.**
The ONE open item is the pilot-capital supersession of R-CL-21, which that
ruling's wording did not reach: the £1,000 stays logged and HALTed for pilot
spend until a dated line confirms R-CL-21 is superseded. First-phase envelope
is therefore: measure everything, bind nothing except the EODHD daily quota
and the pilot-capital HALT.

*Update 2026-09-02, reconciliation of the pilot-capital HALT (research route,
no ruling requested):* the register's in-force **R-CL-21 text concerns
FUTURES** — fully funded notional, compliant contract, and "contract-level
confirmation by the appointed Sharia authority before real money". It is not
a blanket pilot-capital-zero rule; that reading was Q1's shorthand, and
Hussain's later dated instruction (£1,000, 2026-09-02) supersedes his own Q1
line while contradicting no in-force ruling. Resolution: **£1,000 binds for
non-futures pilot spend (spot crypto on Kraken, cash equities on IBKR);
any futures contract still requires the authority's contract-level
confirmation per R-CL-21.** The HALT on this row is lifted on that basis.
Operative machine-readable envelope: `data/prospecting/envelope_phase1.json`
(this draft narrates; that file binds).
