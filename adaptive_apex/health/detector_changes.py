"""I21 HC-DETECTOR-GATE — every new question the checker asks goes through
H68's five checks, on the record.

THE GAP, NAMED BEFORE THE BUILD (R3). H68 rules that *"no detection
improvement is adopted because it explains the event that inspired it"*, and
`detector_gate.py` implements the five checks as a pure function. It had no
caller: nothing was ever put through it, and a rule fitted to last week's
fault would have been adopted for catching last week's fault. The first fix
design for this checker was exactly that, and held on 8 of 63 claims when it
was replayed (ledger addendum 496).

WHAT THIS DOES. `CHANGES` is the register of detector changes made since
2026-10-02. Each names the questions it adds and gives the five checks'
evidence. Two of the five are not typed in here but READ FROM THE BENCHMARK'S
RECORD (`artifacts/health_benchmark/history.jsonl`), for a change that claims
a fault class:

  holds_on_adjacent   the newest result on every instance planted BEFORE the
                      change was adopted — caught on at least half
  prospective_pass    the result on instances first planted AFTER it was
                      adopted, which it could not have been shaped by —
                      at least one, and caught on at least half

Half is chosen a priori: H68 does not quantify "survives", a rule is not
required to catch an instance it says it does not cover, and under half it is
losing to a coin. A change that claims no benchmark class gives those two
checks by hand, with what was planted.

`gate_all` runs every change through `detector_change_gate` itself and
`unclaimed_questions` lists any `HC.` question in the health package that no
change claims — which `tests/test_health_detector_changes.py` holds at none,
so a question cannot be wired in without an entry here.

A REFUSED CHANGE RUNS IN SHADOW. A question the gate refuses is still
asked every night — it has to be, to earn the evidence it lacks — but it may
not alarm: `refused_questions` names it and the nightly caps its receipt at
"would be AMBER". The first such is the every-store liveness pass, refused
on the prospective check (0 of 2 unseen instances: both were a store no
component is wired to, which needs six observed rewrites before it can be
judged). It is adopted the day the record shows it catching one.

WHAT IT DOES NOT DO. It gates; it does not deploy or remove. The alarm-cost
check is an argued bound until nights of live running exist to count from.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from .detector_gate import (DetectorChange, GateEvidence, GateVerdict,
                            detector_change_gate)

HISTORY = ("artifacts", "health_benchmark", "history.jsonl")
_QUESTION = re.compile(r'"(HC\.[a-z_.]+)"')


@dataclass(frozen=True)
class Registered:
    change: DetectorChange
    questions: Tuple[str, ...]
    classes: Tuple[str, ...]          #: benchmark classes it claims
    adopted_after_row: int            #: history rows that existed at adoption
    catches_original: Tuple[bool, str]
    quiet_on_non_events: Tuple[bool, str]
    alarm_cost_fits: Tuple[bool, str]
    adjacent_by_hand: Optional[Tuple[bool, str]] = None
    prospective_by_hand: Optional[Tuple[bool, str]] = None
    #: True where the question's receipt can be capped by the nightly. A
    #: refused change that cannot run in shadow fails the estate-level pin.
    can_shadow: bool = False


def _c(cid, detector, event, description) -> DetectorChange:
    return DetectorChange(cid, detector, event, description)


_SILENT = "0 alarms on the live estate of 2026-10-02 from this question"

CHANGES: Tuple[Registered, ...] = (
    Registered(
        _c("F24", "series provenance against the series",
           "CL-99: `series/provenance.py` was unreached, and the reason was a "
           "path disagreement - the module resolved `foo.csv` to "
           "`foo.csv.provenance.json` while `data_vendors/market_data.py:149` "
           "writes `foo.provenance.json`, so the verifier could see 6 of 3,373 "
           "records in `data/` and would have read ABSENT on every traded "
           "series",
           "HC.data.series_provenance: a cached series whose provenance record "
           "nothing can read, or one loaded PAST the prefix its own record "
           "trusts (R-TB-4)"),
        ("HC.data.series_provenance",), (), 38,
        (True, "on the live cache the night it was built: 143 of 1,340 series "
               "MALFORMED (the legacy minimal `_ohlcv` shape, which omits every "
               "R-TB-1 required field and sits on the files the loader prefers) "
               "and 315 loaded past `trusted_bars`, every one by exactly +1 - "
               "the newest bar, declared not closed"),
        (True, "tests/test_cache_provenance.py: a readable record at either "
               "live spelling, a count at or below the trusted prefix, a symbol "
               "compared on the cache's safe form, an identical pair written "
               "twice and a check that could not run all stay quiet; an unknown "
               "bar count reads None and never 0"),
        (True, "one receipt a night over the whole cache, measured at 0.9s; the "
               "counts are the alarm and the per-series rows are the record"),
        adjacent_by_hand=(True, "the adjacent event is the same module's OTHER "
                                "dead half: the 6 canonical-spelling sidecars "
                                "under `data/` and `data/backtests/s023/` were "
                                "readable all along and nothing read them "
                                "either, so the path was not the whole cause - "
                                "no caller was"),
        prospective_by_hand=(False, "the rule was shaped on the live cache's "
                                    "own counts; no unseen instance has been "
                                    "caught, and the bar count is an UPPER "
                                    "BOUND from `rows_in` rather than the "
                                    "loader's own parse - shadow until the "
                                    "benchmark plants one"),
        can_shadow=True),
    Registered(
        _c("I03", "stale dated input", "CL-84: three monitors read a September "
           "universe snapshot", "name a dated path literal with a newer sibling"),
        ("HC.stale_input",), (), 0,
        (True, "named the four literals in the monitors before the fix, each "
               "with 28 newer siblings (addendum 501)"),
        (True, "after the fix: no dated literal with a newer sibling in 692 "
               "files; a pin and a run-time date are planted and not named"),
        (True, _SILENT),
        adjacent_by_hand=(True, "one event of this class on record; nothing "
                                "adjacent to hold on, stated"),
        prospective_by_hand=(True, "a literal planted in a temporary repo, a "
                                   "different family from the original, is "
                                   "named with file and line")),
    Registered(
        _c("I04", "baseline integrity", "708 liveness samples that were a "
           "drill's and a test's", "foreign stage; age above the store's lifetime"),
        ("HC.baseline_integrity",), (), 0,
        (True, "named the drill stage (681) and 27 impossible ages in the "
               "truth layer's stage before the purge (addendum 501)"),
        (True, "after the purge: 42 stages, 775 samples, none named"),
        (True, _SILENT),
        adjacent_by_hand=(True, "the two polluted stages are each other's "
                                "adjacent event; both named"),
        prospective_by_hand=(True, "a foreign stage and an impossible age "
                                   "planted on a temporary root are named; an "
                                   "old age on an old store is not")),
    Registered(
        _c("I34a", "row parse", "benchmark first reading: a torn final row "
           "missed in three stores", "every non-empty line is a JSON row"),
        ("HC.row.parse",), ("K10",), 1,
        (True, "the three torn stores of the first reading are each named "
               "with the line (addendum 502)"),
        (True, "54 stores, 485,623 rows: none named"), (True, _SILENT)),
    Registered(
        _c("I34b", "row repeat", "benchmark first reading: rows written three "
           "and four times over", "a repeat in a store recorded repeat-free"),
        ("HC.row.repeat",), ("K08",), 1,
        (True, "the telemetry store's 120 repeated rows are named on both "
               "fixed seeds (addendum 502)"),
        (True, "23 repeat-free stores silent; 12 that repeat by construction "
               "are not judged"), (True, _SILENT),
        can_shadow=True),
    Registered(
        _c("I34c", "row future date", "benchmark first reading: a row dated "
           "two days ahead", "no date field later than the run day"),
        ("HC.row.future",), ("K11",), 1,
        (True, "all three future-dated rows of the first reading are named "
               "with store and field (addendum 502)"),
        (True, "349,429 dated fields read on the live estate: none ahead"),
        (True, _SILENT)),
    Registered(
        _c("I08", "liveness on spacing between writes", "a deadline that "
           "grew with the stall it judged; hour-scale limits",
           "the baseline holds spacings; the open gap is never recorded"),
        (), (), 1,
        (True, "the judge calibration ledger, 35 days unwritten, is named on "
               "the rebuilt baseline, where its old deadline had grown to 24.8"),
        (True, "simulated: 0.00 alarms per 100 healthy nights on a daily "
               "writer, 2.60 on an irregular one (scripts/mc_alive_spacing.py)"),
        (True, "about four irregular stages at 2.6 per 100 nights is under "
               "one alarm a week, inside H31's three"),
        adjacent_by_hand=(True, "the wired targeting table planted 35 days "
                                "stale is named on both fixed seeds"),
        prospective_by_hand=(True, "400 of 400 simulated stalls alarmed in "
                                   "worlds the rule was not shaped on, through "
                                   "the production code")),
    Registered(
        _c("I33", "liveness of every unwired store", "benchmark first "
           "reading: an undated store 35 days stale, missed three times",
           "each store judged on the spacing between its own rewrites"),
        ("HC.store_liveness",), ("K04",), 1,
        (True, "the planted stale table is named where a component is wired "
               "to it; an unwired store is looked at from tonight"),
        (True, "110 unwired stores looked at on the live estate, none judged "
               "yet, none named"),
        (True, _SILENT), can_shadow=True),
    Registered(
        _c("I16", "door tally and self-comparison", "CL-02 and CL-03: two "
           "creation doors that cannot fail", "never FAILED; value equals threshold"),
        ("HC.door.tally", "HC.door.equal"), ("K01",), 2,
        (True, "names both logged doors on the live record with no door "
               "named in the code"),
        (True, "the four doors that have rejected and replay are not named"),
        (True, "three AMBERs on the live estate, each a fault already in the "
               "log; none false")),
    Registered(
        _c("I17", "verdict replay", "CL-79: a door PASSED beside a value far "
           "below its threshold", "the verdict follows from one learned comparison"),
        ("HC.door.replay",), (), 2,
        (True, "names both logged doors: 323 and 312 verdicts that do not "
               "replay"),
        (True, "the two doors that pass at or below their threshold and "
               "replay on every row are not named"),
        (True, "one AMBER on the live estate, a fault already in the log"),
        adjacent_by_hand=(True, "the second logged door is the adjacent event "
                                "to the first; both named"),
        prospective_by_hand=(True, "a door planted on a temporary root with "
                                   "seven verdicts that do not replay is named "
                                   "with the count; a pass-below door is not")),
    Registered(
        _c("I05", "running code", "CL-86: the creation loop ran a rule engine "
           "its watch set did not hold", "start fingerprint equals the "
           "manager's own, recomputed"),
        ("HC.daemon_code",), (), 2,
        (True, "with the corrected walker: a loop started before a script it "
               "imports changed is named with the file (planted)"),
        (True, "six running loops on the live estate read GREEN once the "
               "manager had restarted them"),
        (True, "silent unless a restart was missed"),
        adjacent_by_hand=(True, "one event of this class on record; nothing "
                                "adjacent, stated"),
        prospective_by_hand=(True, "two closure files it had never been "
                                   "shown, drawn by seeds 201 and 202, both "
                                   "named (addendum 504); and live, unplanned: "
                                   "AMBER on six loops minutes after the "
                                   "walker changed, GREEN after the manager's "
                                   "next cycle")),
    Registered(
        _c("I20", "relations between stores", "benchmark second reading: "
           "disagreeing owners, orphan ids, units that never came out",
           "subset, agree, implies, count — learned, established after six nights"),
        ("HC.store.relations",), ("K05",), 2,
        # CLAIMED FOR THE TWO-OWNER CLASS ONLY. The same rule names an
        # orphan id (K14) and a unit that never came out (K15), but those
        # relations are between stores too new to be established, and one
        # form of K06 is outside the grammar. A claim is added when the
        # benchmark's record supports it, not before.
        (True, "the planted registry disagreement and the count off its "
               "list are each named"),
        (True, "35 relations learned on the stores of 2026-09-17, none broken "
               "on those of 2026-10-02"),
        (True, "rule of three on 35 relations over 16 nights: under 0.6% a "
               "relation-night, under 1.5 a week at the bound; 0 observed")),
    Registered(
        _c("I19", "reach from what runs", "CL-04, CL-28, CL-51, CL-52: "
           "modules and stations built, tested and called by nothing",
           "a module or function that joins what no standing loop reaches"),
        ("HC.reach",), ("K03",), 7,
        (True, "all five logged faults are in the first night's record of "
               "unreached modules and uncalled functions, found without "
               "being named"),
        (True, "the recorded backlog (259 modules, 143 functions) is not "
               "re-alarmed; a module with a caller in a standing loop is not "
               "named (planted)"),
        (True, "silent unless a module or function is added and not wired"),
        can_shadow=True),
    Registered(
        _c("I18", "slot never filled", "CL-55, CL-78: the trial registry's "
           "regime label and cluster id, on every row and filled on none",
           "a field thirty rows carry and every one leaves blank, new since "
           "the record"),
        ("HC.blank_field",), ("K16",), 12,
        (True, "both logged slots are in the first night's record of 27, "
               "found without being named"),
        (True, "the recorded backlog is not re-alarmed; a slot filled on one "
               "row in forty is not named (planted)"),
        (True, "silent unless a new field arrives blank on every row"),
        can_shadow=True),
    Registered(
        _c("I20b", "relations between stores: a flag one boundary divides",
           "CL-79 and benchmark K06: a verdict stored beside the number that "
           "decides it, the two no longer agreeing",
           "the fifth relation form; a break is a row beyond the other "
           "side's extreme"),
        (), ("K06",), 14,
        (True, "the KC4 pass flag and its p-value, and the KC1 flag and its "
               "ratio, are learned on the live creation record without being "
               "named"),
        (True, "learned on the stores of 2026-09-17, none broken on "
               "2026-10-02 once a break meant beyond the far side; the first "
               "form broke 14 times on the gap and was dropped"),
        (True, "one receipt; silent unless a flag crosses")),
    Registered(
        _c("I36", "field reach", "CL-01, CL-26, CL-48, CL-53: a value recorded "
           "and consumed by nothing", "a field a store carries that no code "
           "and no page reads, new since the record"),
        ("HC.field_reach",), ("K07",), 15,
        (True, "the tier split's three members (CL-53) are in the first "
               "night's record of 137, found without being named"),
        (True, "the recorded backlog is not re-alarmed; provenance and prose "
               "fields are not judged; a field with a reader in code or on a "
               "page is not named (planted)"),
        (True, "silent unless a new field arrives that nothing reads"),
        can_shadow=True),
    Registered(
        _c("I22", "freshness wired", "HC-DQ-3's own measurement of 2026-09-26: "
           "189 of 3,087 cached series stale by ninety days or more, measured "
           "once and never again", "the module's per-vendor answer, nightly"),
        ("HC.freshness",), (), 20,
        (True, "the live cache tonight, after the two module defects wiring "
               "found (no .US series could read stale; the fetch day counted "
               "against intraday): EODHD 122 of 1,193, binance 86 of 538, "
               "eodhd-intraday 21 of 1,356 series with a stale newest bar, "
               "the worst named"),
        (True, "a cache whose every series is fresh reads GREEN (planted); "
               "the open-dated count is printed and not judged"),
        (True, "one receipt per night; it stays AMBER while dead tickers "
               "answer, which is one persisting condition, not a storm"),
        adjacent_by_hand=(True, "the module's own measurement of 2026-09-26 "
                                "and tonight's agree on the shape: dead tickers "
                                "that still answer"),
        prospective_by_hand=(True, "a planted stale sidecar beside a fresh one "
                                   "is named as the vendor's worst")),
    Registered(
        _c("I10a", "repeat failure", "the fabric's tick failing on eleven "
           "consecutive cycles, unremarked", "three or more non-zero return "
           "codes at the end of a field"),
        ("HC.repeat_failure",), ("K12",), 3,
        (True, "the planted forty-cycle run is named with field and length"),
        (True, "8 return-code fields in 3 live stores: no open run, GREEN; "
               "the ended eleven-cycle run is not raised"),
        (True, _SILENT)),
    Registered(
        _c("I10b", "false alarm found and charged", "24 runs, zero false "
           "alarms, on every suite: record_run(false_alarm=False) was a "
           "constant, week_false_alarms reset at every load", "a DO_NOTHING "
           "act whose reason says the alarm was wrong, or an order cleared "
           "with no remediation applied (H10), charged once to the checker's "
           "drill suite; the storm week derived from the ledger"),
        ("HC.false_alarms",), (), 0,
        (True, "the planted insufficient-evidence act on an ALIVE order is "
               "charged to alive.deadlines; two charged nights quarantine"),
        (True, "declining a real fix (risk over benefit) is not charged; an "
               "order whose remediation was applied is a fix, not a false "
               "alarm; a quiet night is GREEN with the standing figures"),
        (True, "one receipt a night; a charge is one row per order, once"),
        adjacent_by_hand=(True, "the live estate on 2026-10-03, measured on a "
                                "copy before wiring: six orders cleared with no "
                                "remediation — productive.charts three, "
                                "alive.deadlines two, ARCHITECTURE one with no "
                                "suite; six in one week is over the storm "
                                "budget of three on the first night"),
        prospective_by_hand=(True, "the fault log carries no false-alarm "
                                   "fault; the planted act and the planted "
                                   "cleared order are the two cases")),
    Registered(
        _c("I26", "authority consulted before a RED acts", "estate_outcome "
           "had no caller: every RED filed at once whatever the suite's rung, "
           "and three consecutive ambers never became anything", "the "
           "effective word per receipt — a RED stands only on a RED_TRIGGER "
           "suite outside storm; three consecutive run days AMBER escalate"),
        ("HC.authority",), (), 0,
        (True, "a planted RED on an AMBER_ONLY suite files on persistence, "
               "not at once; a planted three-day AMBER is escalated and named"),
        (True, "a single-night AMBER is neither escalated nor filed; a RED on "
               "a RED_TRIGGER suite outside storm stands"),
        (True, "one receipt a night; the raw words on the ledger never change"),
        adjacent_by_hand=(True, "the live estate on 2026-10-03: every suite "
                                "AMBER_ONLY (24 runs of the 60 required), so "
                                "every RED tonight is downgraded — the ladder "
                                "operating, stated on the report"),
        prospective_by_hand=(True, "the fault log carries no authority fault; "
                                   "the planted downgrade and the planted "
                                   "escalation are the two cases")),
    Registered(
        _c("F201", "the freeze board read", "CL-114: the board was written "
           "and honoured and observed by nothing — its line reached the "
           "nightly's stdout only, before the report was built, and no "
           "question asked whether a loop was frozen", "HC.freeze: AMBER when "
           "a loop is frozen (named), when tonight's board is absent, stale or "
           "disagrees with tonight's authority pass, or when a loop recorded a "
           "refusal no freeze ordered; GREEN otherwise"),
        ("HC.freeze",), (), 0,
        (True, "a planted effective RED in a creation component reads AMBER "
               "naming CREATION LOOP spawn_and_judge (tests/test_cl114_"
               "freeze_board_read.py); on HEAD the question did not exist"),
        (True, "an empty board written tonight, and a refusal the previous "
               "board ordered, both read GREEN"),
        (True, "one receipt a night; the live estate's 43 boards since "
               "2026-10-04 are all empty, so it reads GREEN until a suite "
               "earns RED under H12"),
        adjacent_by_hand=(True, "the live stores on 2026-11-19 read GREEN: the "
                                "board of 2026-11-19 is empty and agrees with "
                                "the pass, and no refusals ledger exists"),
        prospective_by_hand=(True, "no freeze has ever been in force, so the "
                                   "planted freeze, the planted absent board, "
                                   "the planted disagreement and the planted "
                                   "unordered refusal are the cases")),
    Registered(
        _c("I09", "capped read attested", "eight monitors judged the fabric "
           "ledger's whole population over its OLDEST 20,000 of 52,663 rows "
           "and printed the cap as the ledger", "whole-population checks "
           "stream uncapped; latest-row readers read the tail; every receipt "
           "over a capped read says rows read against rows available"),
        ("HC.read_attest",), (), 0,       # K04's planter plants stale inputs, not a row past a cap
        (True, "a back-dated entry planted as row 25,001 is RED; a planted "
               "head read over the cap is AMBER and names the store"),
        (True, "a store under its cap reads GREEN with the figures; no capped "
               "read reads UNMEASURED"),
        (True, "one receipt a night; the stamp rides existing receipts"),
        adjacent_by_hand=(True, "the live estate on 2026-10-03: fabric ledger "
                                "52,663 and kc4 pool 161,168 rows over their "
                                "caps; the harness ledger at 18,643 two nights "
                                "from handing the drill reader September"),
        prospective_by_hand=(True, "the planted row past the cap (25,001 of "
                                   "a 20,000 cap) is the fresh instance; the "
                                   "benchmark has no planter for it yet")),
    Registered(
        _c("I11", "joints reconciled nightly", "harmony.reconcile and "
           "check_joint had no caller: the HARMONY lens was one simulation "
           "receipt a week", "spawns against registry, paper and intake "
           "rejections from the loops' own stores; the Make -> Prove latency "
           "against a deadline measured from its own first phase"),
        ("SYS.reconcile", "SYS.make_to_prove", "SYS.look_to_make",
         "SYS.prove_to_look", "SYS.pay_to_prove"), (), 0,
        (True, "a planted spawn neither admitted nor halted is AMBER and "
               "named; a planted slow hand-off past the measured p95 is RED"),
        (True, "the live estate reconciles: 23 spawns = 14 registered + 9 "
               "rejected at intake + 0 open; the benchmark row is set aside, "
               "not counted; the three joints with no dated pair are SKIPPED "
               "with the missing record named"),
        (True, "five receipts a night, one condition each"),
        adjacent_by_hand=(True, "the live Make -> Prove latencies, 14 admissions, "
                                "are measuring toward the floor of twenty; the "
                                "reconciliation was taken on the real stores before wiring"),
        prospective_by_hand=(True, "the fault log carries no joint fault; the "
                                   "planted open spawn and the planted slow "
                                   "hand-off are the two cases")),
    Registered(
        _c("I13", "real citations grounded", "the nightly's GROUNDED step "
           "resolved one constant citation written by hand and read all "
           "citations ground every night", "each pass's screening PASS and "
           "kc4 pass, each registered strategy's instrument, resolved against "
           "the screen store and the kc4 pool; hand-registered rows set aside "
           "by name"),
        ("Q50.G1",), (), 0,
        (True, "a planted pass on a rejected instrument is RED, halts the "
               "emitter and files the hallucination finding; a planted pass "
               "claiming an unregistered kc4 trial is RED"),
        (True, "the live estate: 23 passes ground on the screen store, 23 on "
               "the kc4 pool, 14 registry rows ground, the ISUS benchmark set "
               "aside — GREEN three times on real claims"),
        (True, "three receipts a night, one per emitter"),
        adjacent_by_hand=(True, "measured on the live stores before wiring: "
                                "citing the benchmark against the screen store "
                                "would have been a false RED (ISUS is ruled in "
                                "the ledger), which is why it is set aside"),
        prospective_by_hand=(True, "the fault log carries no citation fault; "
                                   "the two planted bad citations are the cases")),
    Registered(
        _c("I14", "real gate drilled", "the nightly drilled a toy gate of "
           "seven ifs and filed 7/7 caught as the data gate's verdict every "
           "night", "research/data_gate.evaluate drilled with the creation "
           "loop's own parameters; per defect refused, waived or passed, "
           "against the gate's declared scope"),
        ("Q17.C1.drill",), (), 0,
        (True, "the first reading: the real gate refuses 0 of 7 — the one "
               "defect in its scope, a 10% price-basis splice, passes under "
               "the 20x seam bound; six are outside its claimed scope"),
        (True, "a frame below the history floor is REFUSED by name; the "
               "clean frame's own panel waiver (ohlc_fields) is never "
               "attributed to a defect"),
        (True, "one receipt a night; RED until the gate changes or the "
               "planted set is re-ruled — the record, not a storm"),
        adjacent_by_hand=(True, "three seeds give the same seven readings; "
                                "the result is a property of the gate's "
                                "checks, not of the sample"),
        prospective_by_hand=(True, "the fault log's CL rows on the data gate "
                                   "(K01 bg_data_gate: never came out the "
                                   "other way) are the same gate; this is the "
                                   "drill's reading of why")),
    Registered(
        _c("I15", "signals, constraint, rotation, page fed from the record",
           "predictive signals fed constants; the constraint finder an empty "
           "list; the rotation receipt GREEN unconditionally; the crew page "
           "an all-history minimum for four of eight checkers with no orders",
           "each reads its real input or reports a named SKIP"),
        ("SYS.P7", "H29.rotation"), (), 0,
        (True, "the live funnel names the door killing 442 of 481 judged "
               "cells as the constraint, unit stated, days lost UNMEASURED"),
        (True, "an empty or unreadable funnel is UNMEASURED, never a zero; "
               "the rotation is a named SKIP because nothing runs on it"),
        (True, "two receipts a night; the page is a render, not a receipt"),
        adjacent_by_hand=(True, "the crew page re-rendered from tonight's "
                                "receipts alone grades eight checkers where it "
                                "graded four, and lists the hundred open orders "
                                "where it listed none"),
        prospective_by_hand=(True, "rulings R-13 and R-14 applied as written; "
                                   "no fault class — a reporting surface")),
    Registered(
        _c("I24", "work orders: freshness, cap, escalation", "head_commit was "
           "the literal 'full-assurance', so the 90 orders with a real locator "
           "were blocked for ever and the 1,256 without one read fresh; the "
           "cap held against tonight's new orders; seven H41 escalations never "
           "became orders", "freshness against the real HEAD and the files a "
           "locator names; the queue over the open set; H41 receipts kept by "
           "the inlet"),
        (), (), 0,
        (True, "a locator whose named file changed since its commit is STALE "
               "and blocked; one whose files did not move is FRESH and a "
               "blocked order re-opens; an H41 receipt on the CAPABILITY lens "
               "becomes a finding on persistence"),
        (True, "an order with no locator is never blocked by this rule; a "
               "plain CAPABILITY receipt still never files; only new or "
               "changed rows are persisted"),
        (True, "no receipt: the machine's section line reports states and "
               "counts; nothing alarms"),
        adjacent_by_hand=(True, "measured on the live store before wiring: 90 "
                                "BLOCKED_STALE_LOCATOR rows all compared a sha "
                                "to the literal; the first run with HEAD "
                                "re-judges them by their files"),
        prospective_by_hand=(True, "H28's rule applied as written; the fault "
                                   "log carries no locator fault")),
    Registered(
        _c("I23", "sealed plants weekly", "the planted-control harness ran "
           "once by hand and its pass-rate criterion missed the holdout leak "
           "at full strength", "weekly, fresh seed, detached; a three-state "
           "door tally, power against H2's 0.80, the level criterion for the "
           "leak"),
        # HC.plants.power moved to I49 on 2026-10-05: the question changed
        # (R-I49 — DRIFT against H2's bare 0.80 was mis-specified)
        ("HC.plants.doors", "HC.plants.leak",
         "HC.plants.harness"), (), 0,
        (True, "the 2026-09-30 run read through the tally: regime_lag a dead "
               "door (PASSED on all 96 honest cells, CL-03), power 0.00 on "
               "every class, the leak lifting the level on 28 of 48 pairs "
               "with a pass-rate shift of +2"),
        (True, "a door that came out both ways is not dead; a leak that lifts "
               "fewer than half the pairs reads GREEN; a tampered truth is "
               "refused"),
        (True, "three receipts a week; the harness runs detached and never "
               "holds the nightly"),
        adjacent_by_hand=(True, "the tally over the hand run of 2026-09-30 "
                                "agrees with addendum 464's reading: the leak "
                                "is in the level, not the pass rate"),
        prospective_by_hand=(True, "the planted dead door and the planted "
                                   "level lift are the two cases; the real "
                                   "harness is the fresh instance each week")),
    Registered(
        _c("I27", "freeze board written and read", "a RED stopped nothing: "
           "no loop read any health store", "one freeze per effective RED, "
           "scoped by the component's loop per freeze_policy.scope; each loop "
           "reads the board at its gate, fail-open"),
        (), (), 0,
        (True, "a planted effective RED on a creation component freezes "
               "spawn_and_judge and the gate reads frozen; a testing RED "
               "freezes promotions; a prospecting RED freezes level_moves"),
        (True, "no board, an unreadable board, a stale board or an empty "
               "board freezes nothing; a harness RED is unscoped and named"),
        (True, "no receipt; the board is a file the report prints; the loops "
               "record each refusal they make"),
        adjacent_by_hand=(True, "the live board tonight is EMPTY: every RED "
                                "is downgraded (I26), so nothing freezes — "
                                "inert until a suite earns RED under H12, as "
                                "R-7 rules"),
        prospective_by_hand=(True, "R-7 applied as written; the fault log "
                                   "carries no freeze fault")),
    Registered(
        _c("I38b", "protocol lens: the estate graded against an EXTERNAL "
           "backtest protocol on reach and exercise", "CL-57/58/59 (no "
           "point-in-time replay), CL-89 (no notifier), CL-34, 41, 44, 14, 29: "
           "design absences a human found by reading against something "
           "outside the spec, which no check had on the record",
           "one receipt per reference item — PRESENT only on a reached module "
           "AND a passed exercise; ABSENT, FAILING, UNEXERCISED, RULED-ABSENT, "
           "NOT-GRADEABLE otherwise — and a summary carrying the design-gap "
           "list; a name is never evidence (research note B1: 3 of 9 false "
           "PRESENT by name on this tree)"),
        ("HC.protocol",), ("K17",), 23,
        (True, "on the live record of 2026-10-04 P4.1 (out of sample is not "
               "out of sample — PIT replay) reads ABSENT: pit_reconstructor "
               "unreached, no replay path; six items read FAILING on their own "
               "exercises (the leaked holdout lifts the level, a dead regime "
               "door, cost drift) — the lens said it without being told"),
        (True, "the three ruled absences (regime-conditioned and re-entry "
               "routes, addendum 534; WhatsApp, addendum 550) read RULED-"
               "ABSENT and never alarm; the healthy twin — a new reference "
               "item naming a reached module with a GREEN exercise — reads "
               "PRESENT on four seeds (planted)"),
        (True, "one receipt per item and one summary; an ABSENT item is one "
               "standing condition that persists into one work order keyed on "
               "the item and is not re-filed — the lens's output IS the design "
               "gap list, by design"),
        can_shadow=True),
    Registered(
        _c("I38c", "stage plants: a planted truth per stage against the real "
           "stage function, with its honest twin", "CL-29 (no planted-leak "
           "gate for the strategy backtest), CL-58/59 at the pilot: four "
           "stages — screen, pilot, intake, allocator — had no planted truth "
           "they must refuse (research note R-I38 §3 route R1)",
           "HC.stage.<stage>: controls the stage's docstring says it refuses, "
           "one probe the external protocol says it must refuse, one honest "
           "twin it must admit; a probe ADMITTED is a design absence "
           "demonstrated, named with its protocol item"),
        ("HC.stage",), (), 24,
        (True, "on the real code of 2026-10-04 all four probes are ADMITTED: "
               "the screen cannot see a window past the span (P3.1), the pilot "
               "trusts the caller's holdout index (P3.1/P4.1 — CL-58's shape), "
               "the intake admits a family/instrument drift its own docstring "
               "calls a defect (P3.2), the allocator fills a vacant slot with a "
               "negative edge (P4.3)"),
        (True, "every control refused and every twin admitted on the same run; "
               "a malformed control (the same id twice) was found by the "
               "function's own docstring and corrected in the planter, not the "
               "stage"),
        (True, "four receipts a night; an admitted probe is one standing "
               "condition per stage until built or ruled (RULED_ADMITTED)"),
        adjacent_by_hand=(True, "the two stages that already had planted "
                                "truths — the judge (I23) and the data gate "
                                "(I14) — read their faults the same way: a "
                                "truth admitted is the gap"),
        prospective_by_hand=(True, "tests/test_stage_plants.py: a control "
                                   "admitted and a twin refused both read "
                                   "AMBER; the honest readings GREEN"),
        can_shadow=True),
    Registered(
        _c("I38d", "unverified figures: every published metric block "
           "classified by its falsifier", "research note R-I38 §3 route R2 "
           "and break test B4: every strategy page before the paper book's "
           "first trade published replay figures nothing could have proved "
           "wrong, as clean digits",
           "HC.unverified.figures: UNFALSIFIABLE (no T2 row) is AMBER by "
           "name; UNCOUNTED (T2 refused before counting), UNVERIFIED (zero "
           "informative observations) and THIN are counted and listed; the "
           "page marks the first three (reporting/falsifier_gate.py)"),
        ("HC.unverified.figures",), (), 24,
        (True, "on the live stores of 2026-10-04: UNFALSIFIABLE 0, UNCOUNTED 5 "
               "(all 'cost dial ABSENT'), UNVERIFIED 2, THIN 8, TESTED 0 of 15 "
               "— no strategy's figures have yet survived the ruled 30 forward "
               "observations"),
        (True, "GREEN on the live stores: every block has a falsifier; the "
               "five uncounted were first read UNFALSIFIABLE and routed (R4) to "
               "T2 rows that REFUSED before counting — the mechanism existed, "
               "its reading did not, so a fifth state was added rather than a "
               "false alarm raised"),
        (True, "one receipt; UNCOUNTED and UNVERIFIED are other receipts' "
               "conditions (cost.drift, the funnel) and are never alarmed here"),
        adjacent_by_hand=(True, "R-A1 (metric_gate.py) is the same rule for the "
                                "series; this extends it to the falsifier and "
                                "leaves R-A1's mark senior"),
        prospective_by_hand=(True, "tests/test_falsifier_gate.py: a block with "
                                   "no T2 row reads AMBER; its tested twin GREEN")),
    Registered(
        _c("I38e", "structure: functions longer than any ordinary function "
           "here, stages sharing one frame", "CL-19: loop_background.main was "
           "1,496 lines of eight stages sharing one set of locals, found by a "
           "human reading the file", "HC.structure: length > 200 (a priori, "
           "~1.5x the measured p99 of 127 over 5,896 functions) with locals "
           "counted; the backlog recorded on the first night, what JOINS it "
           "named"),
        ("HC.structure",), ("K18",), 24,
        (True, "the live tree of 2026-10-04 names 17 functions, the three "
               "longest pipeline.process_market_event 1060, the checker's own "
               "run_full_assurance 972 and loop_background.main 746"),
        (True, "the recorded backlog is not re-alarmed; a 250-line function "
               "split into five 48-line stations reads GREEN (planted)"),
        (True, "one receipt; silent unless a function joins the set"),
        can_shadow=True),
    Registered(
        _c("I54", "the fault-to-fix loop: the checker opens and closes rows, "
           "the agent builds, and the handoff and the fix are inspected",
           "785 work orders, 1 closed; 782 of 787 chain rows at DIAGNOSED; "
           "nothing inspected a handoff or a claimed fix (R-F2F §1)",
           "HC.fixloop.untaken (a top-of-inbox row untaken past 7 days), "
           "HC.fixloop.claimed (proved and still firing), HC.fixloop.summary "
           "(the queue, and any event written by the wrong side)"),
        ("HC.fixloop.untaken", "HC.fixloop.claimed", "HC.fixloop.summary"), (), 25,
        (True, "the live dry run of 2026-10-05: 234 OPEN orders fold to 75 "
               "firing conditions (69 engineering, 5 operator, 1 Hussain); "
               "exposure from the first filing, 156 at the top"),
        (True, "tests/test_fix_loop.py: an untaken top row past 7 days AMBER "
               "and its taken twin GREEN; a proved row still firing AMBER and "
               "its quiet twin GREEN; a skipped night is not quiet"),
        (True, "three receipts a night; the untaken alarm is bounded to the "
               "WIP cap of 8 so a backlog is one condition, not 75"),
        adjacent_by_hand=(True, "the two-log break test (addendum 582): the "
                                "causal fold held in every interleaving"),
        prospective_by_hand=(True, "a stale proof of a previous instance never "
                                   "closes a reopened row; an agent `closed` is "
                                   "ignored and named (planted)"),
        can_shadow=True),
    Registered(
        _c("I55", "the judgement audit: a wrong judgement made catchable, not "
           "only a missing artefact", "six wrong judgements this session — "
           "four caught by a known answer or falsified claim, two misreadings "
           "caught only by the owner (R-JUDGE §1)",
           "HC.fixloop.contract (a fix contract broken at closure), "
           "HC.fixloop.blind (two independent readers disagree with the "
           "diagnosis — to the sitting), HC.fixloop.drift (the observed error "
           "rate on real rows over its derived bound), HC.fixloop.drill (a "
           "recorded row missing its artefacts)"),
        ("HC.fixloop.contract", "HC.fixloop.blind", "HC.fixloop.drift", "HC.fixloop.drill"), (), 26,
        (True, "scripts/mc_judgement_audit.py V4: 77–84% of wrong judgements "
               "caught at the audit from 0%, 9–23 owner items in 4,000 rows"),
        (True, "tests/test_fix_judgement.py: a broken contract AMBER and its kept "
               "twin GREEN; a double disagreement to the sitting and an agreeing "
               "second reader admitted; drift AMBER on a rise, GREEN steady, "
               "SKIPPED below its baseline; a recorded row missing its drill "
               "AMBER and a full one GREEN"),
        (True, "four receipts a night; drift is one condition, not one per row; "
               "the blind receipt names only rows that reached the sitting"),
        adjacent_by_hand=(True, "the record's own six judgements split as the "
                                "two mechanisms predict (R-JUDGE §1)"),
        prospective_by_hand=(True, "the sealed-canary form was break-tested and "
                                   "dropped before build; the real-row drift form "
                                   "was simulated without hindsight (V4)"),
        can_shadow=True),
    Registered(
        _c("I56", "component vetting: F17's candidate-unimplemented components "
           "vetted by reach before any is called unimplemented",
           "CL-104: the nightly named 17 of 50 components 'NO implementing "
           "module' from a join it never vetted; hand-vetted, 13 were "
           "implemented and reached, 3 built and unwired, 1 absent",
           "HC.components.vetted: AMBER naming only VETTED absences and "
           "unwired builds; weak evidence reads UNVETTED, never a verdict"),
        ("HC.components.vetted",), (), 27,
        (True, "on the live tree: of the 17, the rule's negatives are all true "
               "(28 spec ensemble unwired) and no absence is hidden; on the 33 "
               "it never saw, its three negatives (5 light scan, 6 availability "
               "probe, 29 nested regime test) are all true by hand"),
        (True, "tests/test_component_vetting.py: a reached named module "
               "IMPLEMENTED and its unreached twin BUILT_UNREACHED; a generic "
               "collision, a one-word head mention and a passing comment all "
               "read UNVETTED; a checker's mention does not count"),
        (True, "one receipt; it names only vetted negatives, so a backlog of "
               "UNVETTED is listed, not alarmed"),
        adjacent_by_hand=(True, "scripts/mc_component_vetting.py: negative-grade "
                                "precision 1.0 against F17's 0.41, absences hidden "
                                "0.02 against 0.43, on estates the rule never saw"),
        prospective_by_hand=(True, "both plants RED; the first collision plant "
                                   "MISSED and found the rule's second source of "
                                   "precision (refusing 'no name' as 'absent')"),
        can_shadow=True),
    Registered(
        _c("I49", "planted power against the first door's ceiling",
           "the weekly power receipt read 'best DRIFT pass rate 0.00 against "
           "H2's 0.80' — DRIFT is buy-and-hold's class, which KC1/KC2 measure "
           "against, and H2 owes power only at MinTRL lengths",
           "HC.plants.power: TREND's pass rate against the MinTRL door's "
           "analytic ceiling at the development length (2-sigma floor); NULL "
           "against a 5% band; DRIFT and DECAY listed, not counted"),
        ("HC.plants.power",), (), 25,
        (True, "on the newest complete seed: TREND 0/24 against a ceiling of "
               "0.57 reads AMBER — power lost beyond the significance door, "
               "the CL-13/CL-65 finding I50 points at"),
        (True, "tests/test_health_plant_weekly.py: TREND at its ceiling with "
               "DRIFT failing reads GREEN (the old line read it AMBER); one "
               "cell cannot show a shortfall and reads GREEN"),
        (True, "one receipt a week, replacing the old one"),
        adjacent_by_hand=(True, "the analytic ceiling matches "
                                "scripts/mc_gate_power_ceiling.py's simulated "
                                "0.98 at Sharpe 1.0 and 0.57 at 0.5"),
        prospective_by_hand=(True, "NULL beyond its band reads AMBER with TREND "
                                   "healthy; the planted shortfall reads AMBER, "
                                   "its at-ceiling twin GREEN"),
        can_shadow=True),
    Registered(
        _c("I52", "provisional rulings in front of the sitting",
           "CL-93: R-1..R-24 self-resolved 2026-10-02/03 waited with nothing "
           "reporting it; measured 2026-10-05, the sitting's queue carried none "
           "of them (its ledger reader needs 'raised'; the build order is unread)",
           "HC.governance.interval: each provisional from its own record with "
           "its age; AMBER where one awaiting confirm is invisible to the sitting; "
           "overturn rate from the sitting's tickets, UNMEASURED at none"),
        ("HC.governance.interval",), (), 25,
        (True, "on the live records: 24 of 25 waiting provisionals invisible "
               "(R-1..R-22 less the withdrawn R-6, R-24, addendum 592); 581 the "
               "one the sitting carries; hand-checked against addendum 571's "
               "'R-1..R-24 still await confirm' and 561's R-23 ruling"),
        (True, "tests/test_governance_interval.py: a confirmed ruling, a "
               "withdrawn one, a reference and 'none self-resolved' are not "
               "waiting; a provisional the queue mentions reads GREEN"),
        (True, "one receipt a night; it names ids, it files nothing in shadow"),
        adjacent_by_hand=(True, "scripts/mc_governance_interval.py: the "
                                "governing-reference rule against the sentence "
                                "rule and the sitting's own reader on generated "
                                "records"),
        prospective_by_hand=(False, "no sitting has yet answered a provisional, "
                                    "so whether naming them gets them sat is "
                                    "unrecorded — shadow until it is"),
        can_shadow=True),
    Registered(
        _c("I51", "cited values against their owners",
           "the checker read architecture -> code only; a constant claimed "
           "'H19's threshold, reused … nothing new is chosen' for 0.10 and H19 "
           "states no 0.10; R-EST-9 names two rulings and the haircut is absent "
           "from the register — the orphan check passed both (the ids exist)",
           "HC.arch.cited_values: a constant whose own comment claims its value "
           "from a cited owner, checked against the owner's text; a titled "
           "citation whose title shares no word with the ruling it names"),
        ("HC.arch.cited_values",), (), 25,
        (True, "on the live tree: 6 UNBACKED of 86 cited constants and 1 MISNAMED "
               "of 7 titled citations, each hand-checked true against its owner "
               "(H19, H33 x2, H37, R-CL-16 x2; R-EST-9)"),
        (True, "tests/test_cited_values.py: an agreeing twin, a context citation, "
               "a declared basis, a superseded id beside the agreeing one, a "
               "far-away figure, a non-ARCH-06 section and a mid-sentence clause "
               "all stay quiet"),
        (True, "one receipt a night naming file, constant and owner"),
        adjacent_by_hand=(True, "scripts/mc_cited_values.py: precision 1.00 at "
                                "recall 1.00 against the naive form's 0.27; the "
                                "orphan check sees none"),
        prospective_by_hand=(False, "the rule was shaped on the live tree's 14 "
                                    "first flags (5 causes fixed): no unseen "
                                    "instance yet — shadow until one is caught"),
        can_shadow=True),
    Registered(
        _c("CL-92", "ruled figures against the code that carries them",
           "I51 read code -> owner only, and only where the constant's own "
           "comment cites the owner: a constant contradicting a ruling WITHOUT "
           "citing it was seen by no lens (7 ruled figures at 11 sites, 9 of "
           "them uncited; name-matching finds 2, finds 1 wrongly, misses 4)",
           "HC.arch.ruled_figures: a declared binding from each ruled figure to "
           "every site that carries it, read both ways: the ruling in force and "
           "still saying the quoted words, each site holding the figure"),
        ("HC.arch.ruled_figures",), (), 25,
        (True, "tests/test_cl92_ruled_figures.py, pre-registered 1d2f5434: 11 "
               "of 11 planted contradictions named, each by its own binding and "
               "no other; a superseded ruling, a re-ruled figure and a quote "
               "that is not the ruling's words each named"),
        (True, "the same file: the untouched copy, a same-named constant that "
               "is not the ruled one (series_clock ALPHA) and a value written "
               "another way (0.80 as 0.8) all stay quiet; an unbound ruling "
               "that changes stays quiet"),
        (True, "one receipt a night naming ruling, site, held and ruled value; "
               "GREEN on the live tree of 2026-11-20 (11 of 11 sites agree)"),
        adjacent_by_hand=(True, "the cited direction (HC.arch.cited_values) is "
                                "untouched and shares no code; a pair both "
                                "lenses see is reported by each under its own "
                                "question"),
        prospective_by_hand=(False, "every plant was written with the lens: no "
                                    "unseen instance yet — shadow until one is "
                                    "caught"),
        can_shadow=True),
    Registered(
        _c("CL-920", "ruled behaviour proven by a recorded plant",
           "a binding ruling read as enforced once its id was spelled in a test "
           "file: 75 of 109 passed so, and when every citing function was "
           "gutted in an export of 31d02c64 only 25 of 46 plantable rulings had "
           "a citing test fail by assertion (6 crashed only, 15 not at all)",
           "HC.arch.ruled_behaviour: whole-id links from each ruling to test "
           "nodes and code functions, and the recorded plants beside their "
           "untouched baseline; AMBER when a recorded proof regressed, went "
           "stale or a declared plant no longer applies"),
        ("HC.arch.ruled_behaviour",), (), 25,
        (True, "tests/test_cl920_ruled_behaviour.py, pre-registered 4b1e4cd8: "
               "seven plants each named by its own state and no other "
               "(asserted, crashed, unreached, no node, prefix-only id, a ruled "
               "signature proven by its declared plant, a proof gone stale, "
               "regressed or unapplicable)"),
        (True, "the same file: the untouched copy is green and no node fails; "
               "a proof whose bytes still match reads as recorded; a ruling no "
               "longer binding drops out; a test file changed for another "
               "ruling leaves the proof fresh"),
        (True, "one receipt a night; it alarms on states of a recorded proof "
               "only, and the unreached, crashed and unplanted are counted "
               "with their ids, never graded"),
        adjacent_by_hand=(True, "ARCH.gaps keeps its own question and now "
                                "matches a whole id (CL-925); "
                                "HC.arch.ruled_figures is untouched and shares "
                                "no code"),
        prospective_by_hand=(False, "every plant was written with the lens: no "
                                    "unseen instance yet — shadow until one is "
                                    "caught"),
        can_shadow=True),
    Registered(
        _c("L14", "question discrimination evidence",
           "CL-20: the checker never asks whether a check has ever come out the "
           "other way; door half built (HC.door.tally), its OWN questions never "
           "asked it — Q1.A1 read GREEN on a month-old snapshot for 27 days (CL-84)",
           "HC.discrimination.questions: per question, PLANTED (flipped under a "
           "benchmark plant graded CAUGHT/NOTICED/SHADOW), FIRED_LIVE, UNPROVEN "
           "(a verdict, never flipped) or NO_VERDICT; AMBER while any is UNPROVEN"),
        ("HC.discrimination.questions",), (), 25,
        (True, "on the live ledger of 2026-10-07: Q1.A1 — CL-84's question, GREEN "
               "on a stale input for 27 days — reads UNPROVEN, as do 634 others "
               "of 1,232; 16 PLANTED, 211 FIRED_LIVE, 370 NO_VERDICT"),
        (True, "tests/test_question_proof.py: a question flipped by a plant, one "
               "fired live, a shadow's capped would-read, a SKIPPED/ERROR-only one "
               "and an INDISCRIMINATE plant are each kept out of UNPROVEN"),
        (True, "one receipt a night naming questions; it files nothing in shadow"),
        adjacent_by_hand=(True, "scripts/mc_question_proof.py: synthetic ledgers "
                                "with a dead question, a planted one, a false "
                                "alarm and a broad plant, each labelled as owed"),
        prospective_by_hand=(False, "no plant has yet been AIMED at an UNPROVEN "
                                    "question (pre-registered, grade E) — shadow "
                                    "until one moves a question out of the list"),
        can_shadow=True),
    Registered(
        _c("F53", "the current milestone's done-measures, scored",
           "CL-154: nothing scored the seven Stage-1 exit measures; the newest "
           "tally was addendum 288's '0 of 7 met' of 2026-09-17, cited to chat "
           "evidence with no per-measure record, and every reader quoted it",
           "HC.milestone.stage_exit: per measure MET / NOT_MET / UNMEASURED "
           "(with the reason and the distance) from its own record as of run_on; "
           "AMBER only when the scorer is out of step with the contract"),
        ("HC.milestone.stage_exit",), (), 25,
        (True, "on the live estate of 2026-10-08: measure 4 NOT_MET on the "
               "2026-08-08 gate run; the other six UNMEASURED, each with its "
               "reason — the '0 of 7' read six absent measurements as fails"),
        (True, "tests/test_f53_milestone_score.py: below-floor, awaiting-horizon, "
               "a post-dated snapshot and a passed gate without its ground truth "
               "each stay UNMEASURED; the live contract reads no integrity finding"),
        (True, "one receipt a night; its colour is the scorer's soundness, never "
               "the distance, so a long stage cannot become a nightly alarm"),
        adjacent_by_hand=(True, "scripts/mc_f53_milestone_score.py: the real "
                                "scorer agrees with an independent oracle on 600 "
                                "planted estates over three seeds; five plants "
                                "RED on every seed"),
        prospective_by_hand=(False, "the audit caught its own author's measure-7 "
                                    "key on the first live run, but inside the "
                                    "build that wrote it — not an instance it "
                                    "could not have been shaped by; shadow until "
                                    "a contract amendment after adoption is read"),
        can_shadow=True),
    Registered(
        _c("K4-ROUTE", "commits that did not come through the safe route",
           "addendum 673's stated limit: a plain `git commit` bypasses the "
           "claims and the refuse-not-revert landing, and nothing could tell "
           "such a commit from a routed one - 8482b47 reverted d9a2c82 on "
           "2026-10-09 by exactly that route and was found by reading",
           "HC.governance.commit_route: per commit dated run_on, SAFE (carries "
           "the route trailer), BYPASS (after the route's adoption, without "
           "it), MERGE or PRE_ADOPTION; AMBER on any BYPASS that day"),
        ("HC.governance.commit_route",), (), 25,
        (True, "scripts/mc_commit_route.py: in real throwaway repos a plain "
               "git commit and a commit-tree + update-ref commit both read "
               "BYPASS, the routed commits SAFE, on every world and seed"),
        (True, "tests/test_commit_route.py: a route-only day reads GREEN, a "
               "day with no graded commit SKIPPED, commits before the first "
               "trailer are never graded, a merge is named and not graded"),
        (True, "one receipt a night naming commits; it files nothing in shadow, "
               "and the live reflog shows 11 of 23 branch updates on "
               "2026-10-09 already through the route"),
        adjacent_by_hand=(True, "scripts/mc_commit_route.py: four routes drawn "
                                "per world (route, plain, hand-built, the "
                                "ledger stager's) on two fixed seeds and a "
                                "fresh one; every non-routed commit SEEN"),
        prospective_by_hand=(False, "no bypass made AFTER adoption has yet been "
                                    "read live - shadow until the first real "
                                    "one is named on its night"),
        can_shadow=True),
    Registered(
        _c("F66", "committed records under the artifacts folder",
           "CL-205: the folder is append-only by standing rule and nothing "
           "watched it - 26 committed records were rewritten and 1 deleted in "
           "its history, 12 of them in one plain WIP commit (346b10c), each "
           "found by reading",
           "HC.arch.artifact_records: every commit that modified or deleted a "
           "committed record and the working tree against HEAD, judged by the "
           "ledger monitor's rule; AMBER on a loss after the census cut"),
        ("HC.arch.artifact_records",), (), 25,
        (True, "replayed on the live history: 46 committed changes, 27 losses, "
               "agreeing with an independent git-show re-derivation; the live "
               "working tree's 91 counterfactual losses named in 6 lines"),
        (True, "tests/test_artifact_records.py: an append, a line-ending flip, a "
               "growing JSON list, a struck markdown correction, an untracked "
               "file and a file outside the folder all stay quiet"),
        (True, "one receipt a night; a writer's folder lost at once is one line"),
        adjacent_by_hand=(True, "scripts/mc_f66_artifact_records.py: 0 missed and "
                                "0 false over 153 losses and 147 kept changes on "
                                "two fixed seeds; the naive byte form raised 139 "
                                "false alarms, working-tree-only missed 138, a "
                                "nightly snapshot missed 13; 5 of 5 plants AMBER"),
        prospective_by_hand=(False, "every loss it has read is in the census or "
                                    "the working tree it was shaped on - shadow "
                                    "until a loss after the cut is named"),
        can_shadow=True),
    Registered(
        _c("F77", "R5's yearly breadth record, taken and watched",
           "CL-248: R5 (addendum 533, ratified 2026-10-03) rules the effective "
           "rank 'measured yearly', and nothing ran the record, knew when it "
           "was due, or would say when it was a year old",
           "HC.breadth.record: the period open on run_on (anchored to the first "
           "record), the take's outcome on the night it is due, and the newest "
           "record's never-fall and commit state; RED one day past due"),
        ("HC.breadth.record",), (), 25,
        (True, "on the live estate of 2026-10-14: NOT_DUE, period 0 recorded "
               "2026-10-13, next due 2027-10-13; the first record reproduces "
               "exactly when cut before its date and not otherwise"),
        (True, "tests/test_f77_breadth_schedule.py: an estate copy, a past run "
               "day, a not-due night and a recorded period all stay quiet; a "
               "taken record reads GREEN"),
        (True, "one receipt a night; RED only when a period has stood unrecorded "
               "past the grace, which the take itself closes on its first night"),
        adjacent_by_hand=(True, "scripts/mc_f77_breadth_schedule.py: 1,740 periods "
                                "per world model on seeds 11, 7 and 20261014 - no "
                                "missed period, no double, every broken period RED "
                                "inside its bound, zero false RED measured; seven "
                                "plants RED on their invariant"),
        prospective_by_hand=(False, "no period has opened since the build: the "
                                    "first is 2027-10-13 - shadow until a real "
                                    "due night is judged"),
        can_shadow=True),
    Registered(
        _c("F91", "handed builds finished by their sessions",
           "CL-305 / addendum 773: F10 was reported DONE (addendum 753) and "
           "CL-284 then landed in it with no owner and sat overnight; eight "
           "hand-offs on 2026-10-16 were accepted on each session's word",
           "HC.governance.assignments: per assigned cluster STALL (no progress "
           "for N = 3 run days), ORPHAN (open rows in a CLOSED cluster), "
           "RELEASED_OPEN (claim released with rows open) and REOPENED (the "
           "verifier no longer passes a CLOSED one); AMBER on any"),
        ("HC.governance.assignments",), (), 25,
        (True, "scripts/mc_f91_session_accountability.py: a half-finished "
               "cluster reported DONE, an orphan row in a DONE cluster and a "
               "closed assignment whose test later fails each read RED, with "
               "their twins GREEN"),
        (True, "tests/test_f91_session_accountability.py: an assignment with "
               "fresh progress, one waiting on a ruling, and a closed one that "
               "still verifies all read no condition"),
        (True, "one receipt per condition per night, by session; the ledger "
               "held two assignments at the build"),
        adjacent_by_hand=(True, "scripts/mc_f91_session_accountability.py: one "
                                "mutant per verifier check, each caught"),
        prospective_by_hand=(False, "no hand-out made after the build has yet "
                                    "stalled or closed - shadow until the first "
                                    "real condition is read on its night"),
        can_shadow=True),
    Registered(
        _c("F86", "work-order retirement: the register's word on a live condition — a "
           "keyed CL DONE retires its order with the proof written, a DONE whose "
           "condition fired after its date is a FALSE DONE that keeps the order open, "
           "and I54's close is offered to every rowless OPEN order",
           "161 live orders, 0 keyed; 17 quiet orders with no row could never close; "
           "on 2026-10-18 a row closed ANOTHER condition's order through a re-minted "
           "id; 4 of 19 CLOSED conditions fired again with no order (addendum 766; "
           "research/R-F86-build-order-retirement.md)",
           "HC.fixloop.retirement (AMBER on a FALSE DONE: a keyed CL marked DONE "
           "whose detector fired after done_on; the class tally and the orphans "
           "closed in the detail)"),
        ("HC.fixloop.retirement",), (), 25,
        (True, "the live reading of 2026-10-19 (scripts/mc_f86_build_retirement.py): "
               "168 condition units all UNKEYED while no key is declared, 17 orphans "
               "closable, 0 false dones — the question reads GREEN on the record it "
               "was built on and can only alarm once a key is declared"),
        (True, "tests/test_f86_order_retirement.py: a keyed DONE that fired after its "
               "date AMBER and its fired-before-the-date twin GREEN; an unmeasured last "
               "day never retires; an unkeyed order follows I54 unchanged"),
        (True, "one receipt a night; AMBER names at most five rows; the rest of the "
               "classes ride in the detail, never as alarms"),
        adjacent_by_hand=(True, "the twenty pre-registered plants through the REAL "
                                "checker_step and inlet on planted estates, each with its "
                                "twin, 20 of 20 as pre-registered; three mutants caught"),
        prospective_by_hand=(True, "the split fold (row BUILT, CL OPEN) and the "
                                   "DONE-with-no-date case, planted after the design was "
                                   "fixed: neither retires (planted)"),
        can_shadow=True),
    Registered(
        _c("F101", "fixed-fee parity: the per-order fixed fee (fx USD 2.00, US equity "
           "USD 0.35, ISUS GBP 1.00 minimums) read by the evidence sizer, T2's "
           "restatement and creation must be the same component at each reader's "
           "size; paper's share is carried by T2 (ruling 737 condition 2)",
           "CL-346 (addendum 837, RULED): the evidence sizer read paper returns with "
           "no fixed fee while T2 restated every fill with the deployed size's flat; "
           "two readers of one fee disagreed and nothing asked (found by F95's "
           "reading, research/R-F95-paper-fx-notional.md)",
           "HC.cost.fixed_fee_parity (AMBER when any two readers of a row's deployed "
           "flat disagree beyond twice the restatement's rounding; a row written "
           "before F101 reads the sizer UNMEASURED, never a finding)"),
        ("HC.cost.fixed_fee_parity",), ("K05",), 25,
        (True, "scripts/mc_f101_sizer_fixed_fee.py with tests/test_f101_sizer_fixed_fee.py: "
               "a sizer that nets nothing while T2 restates a flat, a sizer netting a "
               "different flat, and a T2 restatement below its own registry flat each "
               "read FINDING on planted status rows"),
        (True, "the live reading of 2026-10-20: 7 rows carry a deployed flat (5 US "
               "equities, 2 fx crosses), creation and T2 agree on all 7, the sizer "
               "UNMEASURED on all 7 until T2 runs on F101's code - GREEN, no alarm"),
        (True, "one receipt a night; AMBER names at most eight rows; the readers' "
               "tally rides in the detail"),
        adjacent_by_hand=(True, "the K05 planter's new target (a non-fx row's T2 "
                                "restatement moved below its flat, with a twin "
                                "re-written at its own value) through the real "
                                "receipt: plant FINDING, twin GREEN"),
        prospective_by_hand=(False, "no disagreement born after the build has yet "
                                    "been read live - shadow until the first real "
                                    "one is named on its night"),
        can_shadow=True),
    Registered(
        _c("F108", "the release's interpreter and packages",
           "CL-379: requirements.txt pinned nothing and a release stamp "
           "recorded no interpreter and no package set, so a pip upgrade "
           "between two adoptions changed what the loops computed with no "
           "commit and no release (research/SPLIT-breaktest.md section 9 Q2)",
           "HC.release.environment (AMBER when the current release recorded no "
           "environment, when its interpreter or a LOCKED distribution moved "
           "since it was gated, or when requirements.lock is broken; drift "
           "outside the lock is named on a GREEN)"),
        ("HC.release.environment",), (), 25,
        (True, "scripts/mc_f108_environment_pins.py with tests/test_environment_pins.py: "
               "a planted locked upgrade, a planted interpreter change, a stamp "
               "with no environment and a broken pin each read AMBER; each twin "
               "GREEN"),
        (True, "the live reading of 2026-10-23: one AMBER and it is true - the "
               "current release r20261017-556c49d predates this fold, so it "
               "recorded no environment and carries no lock; the working tree's "
               "lock HELD on all 31 pins (tools/environment.py check)"),
        (True, "one receipt a night and one interpreter probe (0.8 s measured)"),
        adjacent_by_hand=(True, "scripts/mc_f108_environment_pins.py: drift drawn "
                                "per world on fixed seeds and a fresh one, inside "
                                "and outside the lock; only in-lock and "
                                "interpreter drift read AMBER"),
        prospective_by_hand=(False, "no real upgrade after a recorded release has "
                                    "yet been read live - shadow until the first "
                                    "is named on its night"),
        can_shadow=True),
    Registered(
        _c("F109", "who adopted the live code, on what authority",
           "CL-367: tools/release.py adopt took --by as free text, read the gate "
           "verdict from a stamp any session can edit, and --interim adopted a "
           "non-PASS release; nothing recorded an adopt outside the state file "
           "and nothing read one at night (research/SPLIT-breaktest.md section 9 Q9)",
           "HC.release.authority (AMBER when an adopt or rollback has no matching "
           "ruling naming its release, when the state, the release-acts chain, the "
           "current junction or a stamp contradict each other, or when the chain "
           "was rewritten since the last night's anchor)"),
        ("HC.release.authority",), (), 25,
        (True, "scripts/mc_f109_adopt_authority.py with tests/test_adopt_authority.py: "
               "a hand-set current, a re-pointed junction, an edited stamp, a forged "
               "history row, a rewritten chain and an unauthorised rollback each read "
               "AMBER; each twin GREEN"),
        (True, "the live reading of 2026-10-26: the one real adopt (2026-10-19, "
               "r20261017-556c49d, why 'R-CL244-10 go now') re-reads AUTHORISED "
               "through addendum 791, which names the release"),
        (True, "one receipt a night: one git show of the committed ledger and three "
               "small records (under a second measured)"),
        adjacent_by_hand=(True, "scripts/mc_f109_adopt_authority.py: tampers drawn "
                                "per world on fixed seeds and a fresh one; only "
                                "contradictions read AMBER, clean histories GREEN"),
        prospective_by_hand=(False, "no adopt or rollback after this fold has yet "
                                    "been read live - shadow until the first is "
                                    "named on its night"),
        can_shadow=True),
    Registered(
        _c("F119", "whether the live-ready line is what its records say, and whether today's HEAD could be promoted",
           "CL-426/CL-427 (ARCH-06 28.B, 28.C, 28.E v1.7, addenda 931 and 932): "
           "nothing attempted a promotion unless a session ran the tool, and one "
           "account can move the live-ready ref, delete or re-point a promotion "
           "tag, or edit the promotion chain past it, with nothing reading any of it",
           "HC.release.promotion (RED on a RED day - the newest attempt FAILED, or "
           "no attempt in two run days; AMBER when the live-ready ref, the live/ "
           "tags, the promotion chain or an adopted release's stamp contradict each "
           "other, or the chain was rewritten since the last night's anchor)"),
        ("HC.release.promotion",), (), 25,
        (True, "scripts/mc_git_promotion.py arm R with tests/test_release_promotion.py: "
               "a hand-moved ref, a deleted, re-pointed or hand-made tag, a hand-made "
               "ref, a rewritten chain and an adopted unpromoted release each read "
               "AMBER; a failed attempt and a missed day read RED; each twin GREEN"),
        (True, "the live reading of 2026-10-28: SKIPPED - no promotion was ever "
               "attempted, the chain is empty and no live-ready ref or tag exists"),
        (True, "one receipt a night: one chain read, one for-each-ref and two "
               "rev-parse calls (under a second); the attempt itself is detached "
               "and the nightly never waits on it"),
        adjacent_by_hand=(True, "scripts/mc_git_promotion.py arm R: plants and twins "
                                "drawn per world on fixed seeds and a fresh one"),
        prospective_by_hand=(False, "no promotion has yet been attempted live - "
                                    "shadow until the first nightly attempt is "
                                    "read on its night"),
        can_shadow=True),
    Registered(
        _c("F119d", "whether a rollback could be taken tonight, and whether it would restore every loop",
           "CL-1303 and CL-1302: rollback had never been drilled (the one on record, 2026-11-19, was an accident) "
           "and every adoption moves all loops at once with nothing reading two releases' loops against each "
           "other; the previous release's only loop run was 2026-11-19, none on the stores since",
           "HC.release.rollback (RED when a rollback could not be taken: no previous, the previous fails "
           "verification, its interpreter would not launch, or the swap fails rehearsed on a copy; AMBER when "
           "the previous release has no one-pass run since the current was adopted, or the pair differs on a loop)"),
        ("HC.release.rollback",), (), 25,
        (True, "the live reading of 2026-12-18: the previous r20261118-9af1181 verifies, its interpreter "
               "verifies, the swap rehearsed on a copy chained as row 15 with the live chain still 15 rows; "
               "AMBER UNDRILLED, no run of 9af1181 since 0ba5bb7 was adopted on 2026-12-08"),
        (True, "tests/test_cl1303_rollback_drill.py: a healthy pair, a loop failing under both releases and a "
               "record from before the adoption each stay quiet; each RED and AMBER plant reads as planted"),
        (True, "one receipt a night, about 7 s measured (verify 1.6 s, interpreter 5.6 s, the rehearsal on a "
               "copy of two small files); the loop runs are on request only"),
        adjacent_by_hand=(True, "tests/test_cl1303_rollback_drill.py: an absent interpreter, a refused swap "
                                "and a missing loop, none of them the event that inspired it"),
        prospective_by_hand=(False, "no rollback has been read live since the question was registered - "
                                    "shadow until the shadow exit's reader names a caught instance"),
        can_shadow=True),
    Registered(
        _c("CL-1214", "the fault-class benchmark's age, per class, read nightly",
           "CL-1214: the benchmark, the ratified substitute for an independent reader (R-F21-1), was run by no "
           "schedule and nothing read its age: its last run over every class was 2026-10-03, and the K03 "
           "regression (2026-11-30) was found only because a session ran it by hand",
           "HC.benchmark.age (AMBER while any plantable class has no judged run on the live stores within "
           "the evidence bound, PROVISIONAL R-CL1214-1; names the launch log's last line either way)"),
        ("HC.benchmark.age",), (), 28,
        (True, "the live reading of 2026-12-21: 18 of 18 classes beyond the bound (K03 20 d, the rest 78-79 d)"),
        (True, "tests/test_cl1214_benchmark_cadence.py: every class within the bound reads GREEN, and a "
               "store-less (worktree) row never counts as a run"),
        (True, "one receipt a night from one read of the history and one log; the weekly launch is the "
               "benchmark's own cost (about 74 copies a week, note section 3.3)"),
        adjacent_by_hand=(True, "tests/test_cl1214_benchmark_cadence.py: a class never planted on the live "
                                "stores, and a launch log whose last line is an import error, each named"),
        prospective_by_hand=(False, "no unseen instance yet - shadow until the shadow exit's reader names a "
                                    "caught instance"),
        can_shadow=True),
    Registered(
        _c("F119b", "whether the board's bound trees are the trees git knows",
           "CL-429 (ARCH-06 28.F(iii)-(iv) v1.7, addendum 932): the only way to "
           "remove a worktree was git's own command, which deletes the store "
           "behind a junction, and nothing read the board's trees against git's",
           "HC.governance.bound_trees (AMBER when a bound tree is gone or moved "
           "past the tool, a session tree is bound to nobody, a tree is prunable, "
           "or a tree holds a junction or link)"),
        ("HC.governance.bound_trees",), (), 25,
        (True, "scripts/mc_s28f_worktree_tool.py with tests/test_worktrees.py: a "
               "tree removed by hand, a tree moved by hand, an unbound session "
               "tree and a planted junction each read AMBER; each twin GREEN"),
        (True, "the live reading of 2026-10-28 names exactly the two throwaway "
               "worktrees that hold a data junction (C:/t/w07 and C:/t/w07L, onto "
               "an estate copy) and none of the twenty detached proof trees"),
        (True, "one receipt a night: one git worktree list and a top-level walk "
               "of each linked tree (seconds)"),
        adjacent_by_hand=(True, "scripts/mc_s28f_worktree_tool.py: plants and twins "
                                "drawn per world on fixed seeds and a fresh one"),
        prospective_by_hand=(False, "no session tree has yet been made through "
                                    "the tool - shadow until the first is read "
                                    "on its night"),
        can_shadow=True),
    Registered(
        _c("F120", "the nightly's own scheduled-task result",
           "CL-434 (RULED (A)+(C), addendum 954): the nightly ran past its task's "
           "one-hour limit and the scheduler recorded every night 0x41306, while "
           "nothing read the task's result, so a night the scheduler really cut "
           "would end mid-step with no receipt saying so",
           "HC.nightly.task_result (AMBER when the last completed run the watcher "
           "recorded ended non-zero - 0x41306 named as the cut at the limit - or "
           "when a night between it and tonight's start was never recorded; "
           "SKIPPED, UNMEASURED, with nothing recorded)"),
        ("HC.nightly.task_result",), (), 25,
        (True, "tests/test_nightly_task.py: a recorded 0x41306 reads AMBER naming "
               "the cut and the limit, any other non-zero result is named, an "
               "unrecorded night is named; the twin 0x0 reads GREEN and names "
               "nothing; six planted breakages each RED"),
        (True, "the live reading of 2026-10-28: limit PT3H (Hussain's act), last "
               "completed run 02:30:01 ended 0x41306 under the old PT1H limit - "
               "true, and the night CL-434 was logged on"),
        (True, "one receipt a night and one PowerShell probe (1.6 s measured); the "
               "watcher's record is one probe a cycle and one row a night"),
        adjacent_by_hand=(True, "tests/test_nightly_task.py: every non-zero code "
                                "planted (0x1, 0x800710E0, 0xC000013A) is named; "
                                "a running task is never recorded"),
        prospective_by_hand=(False, "no night after the PT3H limit has yet been "
                                    "recorded and read - shadow until the first "
                                    "is read on its night"),
        can_shadow=True),
    Registered(
        _c("F120b", "a run-room command's duration against its own limit",
           "CL-1476 (R-CL1476-1, PROVISIONAL, research/R-CL1476-command-headroom.md): "
           "CMD-006's emit ran 61.3 s alone and about 141 s live against a 120 s limit "
           "set when it took 3 s, and nothing compared a run's dur_s with its timeout_s, "
           "so the first warning was a timed-out export or a red on another close",
           "HC.command.headroom (RED when the worst emit under the current release, or "
           "a runner's worst run, reaches its limit, or a run timed out; AMBER past a "
           "third of the limit; SKIPPED, UNMEASURED, with nothing to grade)"),
        ("HC.command.headroom",), (), 28,
        (True, "tests/test_cl1476_command_headroom.py: 61.3 s reads AMBER naming "
               "CMD-006, N=1 and the limit; 141 s and a timed-out run read RED; a slow "
               "sample under another release is listed, not graded; twins GREEN"),
        (True, "scripts/mc_rcl1476_headroom.py M2: T3 (only at the limit) warns on "
               "no world ahead of its timeout and T1 on 0.968-0.989 of them; the "
               "run store's two timed runs (3.2 s, 2.6 s) read GREEN"),
        (True, "one receipt a night over two small stores; the watcher's sample is "
               "one L.json read a cycle and one row per new seq"),
        adjacent_by_hand=(True, "scripts/mc_rcl1476_headroom.py M2: 400 planted "
                                "duration histories per seed on three seeds"),
        prospective_by_hand=(False, "no sample had been recorded by the watcher "
                                    "when it was registered - shadow until the "
                                    "first is read on its night"),
        can_shadow=True),
    Registered(
        _c("F119c", "whether the session a routed commit declared is the session observed running it",
           "CL-643 / CL-649 (ARCH-06 28.F(iii) v1.7, addendum 932): a session's "
           "name was read from Claude Code's generated name and the routes "
           "read only the declared --session, so a fresh session could land "
           "under another's board name and two windows under one name were "
           "invisible; the route now stamps Session-Observed, which nothing "
           "read back",
           "HC.governance.session_identity (AMBER when a routed commit was "
           "landed by a session with a generated name, or declared another "
           "name than the session observed running it)"),
        ("HC.governance.session_identity",), (), 25,
        (True, "tests/test_release_promotion_identity.py: a generated-name "
               "landing and a declared-another-name landing each read AMBER; "
               "the twin, declared and observed alike, GREEN; an unobserved "
               "routed commit is counted, never a finding"),
        (True, "the live reading of 2026-11-11 over a week of history: 430 "
               "routed commits, all made before the trailer existed, all "
               "unobserved, no finding"),
        (True, "one receipt a night and one git log over seven days "
               "(under a second)"),
        adjacent_by_hand=(True, "scripts/mc_cl643_session_identity.py: the "
                                "route reading behind the trailer, on fixed "
                                "and fresh seeds"),
        prospective_by_hand=(False, "no commit has yet carried the trailer - "
                                    "shadow until the first is read on its night"),
        can_shadow=True),
    Registered(
        _c("F193", "the break-test lens's skim and misclassification rates",
           "CL-781 (I57 HC-LENS-RECORD; X24's lens ratified in addendum 602): the "
           "lens is justified only above 6% skim and below 20% misclassification, "
           "the record that measures both was read by nothing, and a section-25-"
           "inadmissible row could be written and counted",
           "HC.governance.lens_record (AMBER when a measured skim rate is below "
           "the ratified skim threshold, a measured misclassification rate is "
           "above its threshold, or the store holds a row section 25 does not "
           "admit; SKIPPED, UNMEASURED, below the floor of 30)"),
        ("HC.governance.lens_record",), (), 25,
        (True, "tests/test_cl781_lens_record.py: a skim below 6%, a "
               "misclassification above 20% and an inadmissible row each read "
               "AMBER; the twin inside both bounds GREEN; below the floor and a "
               "missing store UNMEASURED"),
        (True, "the live reading of 2026-11-19: SKIPPED, UNMEASURED - 19 of 30 "
               "prescribed items and 13 of 30 found faults over 3 tests, no row "
               "inadmissible, the store unwritten since 2026-10-06"),
        (True, "one receipt a night and one read of a 19-row file (milliseconds)"),
        adjacent_by_hand=(True, "scripts/mc_breaktest_record.py: 600 stores, "
                                "the rates as measurements against planted "
                                "estimates and rewrites"),
        prospective_by_hand=(False, "neither rate has reached its floor - "
                                    "shadow until the first is read measured "
                                    "on its night"),
        can_shadow=True),
    Registered(
        _c("F43", "R-TB-4's reach over the cells the sweep fitted",
           "CL-873: the sweep's trusted-prefix fold "
           "(data/loop_state/bg_trusted_prefix.json) was written every run and "
           "read by nothing, so LENGTH_DISAGREES on 1,120 of 2,518 cells (CL-864, "
           "the 4h/8h translation broken by CL-518) went unalarmed for 15 days",
           "HC.data.trusted_prefix_reach (AMBER on any cell whose record and "
           "series disagree - LENGTH_DISAGREES, RECORD_PREDATES_SERIES, "
           "DECLARATION_EXCEEDS_DATA, BOUNDARY_UNSTATED - healthy count 0; AMBER "
           "on the record absent or unreadable, UNMEASURED; legacy sidecar "
           "states counted, not raised)"),
        ("HC.data.trusted_prefix_reach",), (), 25,
        (True, "the live record of 2026-11-19 reads AMBER: LENGTH_DISAGREES on "
               "1,120 of 2,518 cells, the CL-864 instance"),
        (True, "tests/test_cl873_trusted_prefix_reach.py: every cell reached, "
               "some excluding a tail, reads GREEN; legacy RECORD_MALFORMED is "
               "counted and not raised"),
        (True, "one receipt a night and one read of a ~1.7 MB JSON file"),
        adjacent_by_hand=(True, "tests/test_cl873_trusted_prefix_reach.py: "
                                "each of the four disagreement states raises on "
                                "its own; every unreached state is classified"),
        prospective_by_hand=(False, "no unseen instance yet - shadow until the "
                                    "benchmark catches one"),
        can_shadow=True),
    Registered(
        _c("F195", "the paper book's fault words and its trade rate",
           "CL-761: 34 legs read STALE on 2026-10-29 and every tester reading "
           "was green; nothing judged the book's trading against any rate, so a "
           "book whose rules had stopped read QUIET, the word of its normal day",
           "HC.paper_book.faults (each strategy's latest word by cycle; STALE, "
           "BLOCKED, STUCK named; an admission graced for the stale limit) and "
           "HC.paper_book.drought (the no-trade run in leg-days against each "
           "strategy's replay rate, and the whole record against those rates)"),
        ("HC.paper_book.faults", "HC.paper_book.drought"), (), 25,
        (True, "tests/test_cl761_paper_book.py: a leg whose bars stop is named "
               "on its first STALE night, through the engine's own classifier; "
               "a book that never trades is filed on the replay arm"),
        (True, "replayed on the live record of 2026-10-06 to 2026-11-19: no "
               "AMBER night on either question, and the 51 admission leg-nights "
               "of 2026-10-29 and 10-30 graced (research/R-CL761-silent-paper-"
               "book.md, steps 1 and 3a)"),
        (True, "two receipts a night from one read of the telemetry; simulated "
               "1.5 drought onsets per 100 healthy nights against a bound of 3 "
               "(scripts/mc_cl761_paper_book.py, pre-registered)"),
        adjacent_by_hand=(True, "scripts/mc_cl761_paper_book.py: BLOCKED and "
                                "STUCK named beside STALE; a stop, a low-rate "
                                "stop and a book that never trades each filed "
                                "in 100% of 400 worlds on both fixed seeds"),
        prospective_by_hand=(False, "no unseen instance yet - shadow until the "
                                    "benchmark or the live book produces one"),
        can_shadow=True),
    Registered(
        _c("F243", "protocol P1.1 ex-ante foundation, planted",
           "CL-910: protocol item P1.1 (AHM 2019, 'Establish an Ex Ante "
           "Economic Foundation') named no exercise, so the lens could only "
           "read it UNEXERCISED; R-CL99-4 4c (RULED, ledger 10592b6b) asks "
           "for a planted exercise of both clauses",
           "HC.plants.ex_ante: is the newest registration row dated by the "
           "run's clock, and does the judge read the row it writes - each "
           "detector run on its RED plants and GREEN twin first"),
        ("HC.plants.ex_ante",), (), 0,
        (True, "on the tree of 2026-11-30: judge_survivor calls "
               "_registration_record as a bare statement (its docstring: 'No "
               "verdict reads it') and the judge module never opens the "
               "record - read AMBER, the finding R-CL99-4 named"),
        (True, "tests/test_cl910_registration_exercise.py: a stamped row "
               "before scoring reads BEFORE, the bound-and-passed twin reads "
               "as read (capped, named), an empty store is UNMEASURED, never "
               "GREEN"),
        (True, "one receipt a night, in shadow until adopted; a blind "
               "detector files ERROR, never a reading of the estate"),
        adjacent_by_hand=(True, "the four clock and four judgement plants, "
                                "including a row from another run ordered by "
                                "its clock and a row bound but never read"),
        prospective_by_hand=(False, "no unseen instance yet - shadow until a "
                                    "registration or judge change produces one"),
        can_shadow=True),
    Registered(
        _c("F243", "protocol P1.2 ex-post foundation, planted",
           "CL-910: protocol item P1.2 (AHM 2019, 'Beware an Ex Post Economic "
           "Foundation') named no exercise; R-CL99-4 4c (RULED, ledger "
           "10592b6b) asks that a family ruled after its first trial be "
           "planted and seen marked",
           "HC.plants.ex_post: does the shipped registration row mark a family "
           "ruled after its first trial (and one never ruled) as not recorded "
           "first, and does the newest live row carry its family's mark"),
        ("HC.plants.ex_post",), (), 0,
        (True, "on the live store of 2026-11-30 the newest registration row "
               "is version 1 and carries no ex-post mark (the standing loops "
               "run a release before 26f8b0b2) - read AMBER"),
        (True, "tests/test_cl910_registration_exercise.py: a version-2 row "
               "carrying its family's mark reads GREEN; a family ruled after "
               "the table reads CANNOT_BE_DATED and is counted, never AMBER"),
        (True, "one receipt a night, in shadow until adopted; misread plants "
               "file ERROR, never a reading of the estate"),
        adjacent_by_hand=(True, "the RECORDED_AFTER, never-ruled and "
                                "ruled-after-the-table plants and the "
                                "RECORDED_FIRST twin, all through the shipped "
                                "build"),
        prospective_by_hand=(False, "no unseen instance yet - shadow until a "
                                    "family is ruled after its trial on the "
                                    "live store"),
        can_shadow=True),
    Registered(
        _c("F118", "budgeted gate timed out under its budget",
           "CL-990: addendum 984's trigger ('the first TIMEOUT under a "
           "three-times budget re-opens CL-423') had no reader; 10 of 26 "
           "budgeted gates timed out under their budgets 212 times, 363.2 "
           "gate-hours, 2026-11-09 to 11-30, with CL-423 FIXED and no row",
           "HC.gates.budget_breach: per GATE_BUDGETS_S entry, BREACHED (a "
           "TIMEOUT that ran the whole budget, since the entry's recorded "
           "date) or HOLDS, OFF_RULE beside either when the budget is not "
           "ceil(3 x measured); AMBER on any BREACHED or OFF_RULE"),
        ("HC.gates.budget_breach",), (), 0,
        (True, "on the live verdict store of 2026-11-30: AMBER, 10 BREACHED "
               "(mc_f102 27, mc_f100 46, mc_f12 27, mc_f91 60, "
               "mc_hunt_by_shape 21, mc_f21 27, four with one each on "
               "11-30), 12 short timeouts set apart"),
        (True, "tests/test_cl990_gate_budgets.py: a budget-reaching TIMEOUT "
               "reads BREACHED and its finishing twin GREEN; a short "
               "TIMEOUT, one before the recorded date and one after run_on "
               "are not read"),
        (True, "one receipt a night, in shadow until adopted; an unreadable "
               "store or source files ERROR, a missing store SKIPPED"),
        adjacent_by_hand=(True, "the short-timeout, pre-date, post-run_on, "
                                "off-rule, undated-entry and undated-row "
                                "plants, all through the shipped reader"),
        prospective_by_hand=(False, "no unseen instance yet - shadow until a "
                                    "budget is re-measured and a later "
                                    "timeout breaches it"),
        can_shadow=True),
    Registered(
        _c("CL-1671", "judged-row replay record unread",
           "CL-1671: scripts/replay_nightly.py (CL-1294) writes one row per "
           "replay of a judged row and no health step read it; the replay was "
           "broken on every release from d7cd61107 for a day unseen (CL-1670)",
           "HC.replay.judged_rows: the newest release's replays classed by the "
           "ladder's cause; AMBER on CODE, NONDETERMINISTIC (all inputs "
           "recorded) or an arm of today's code erroring; pre-CL-1269 "
           "manifests (no reservation recorded) counted apart, quiet"),
        ("HC.replay.judged_rows",), (), 0,
        (True, "tests/test_cl1671_replay_reading.py: the d7cd61107 shape "
               "(today's arms raising) and a post-CL-1269 non-reproduction "
               "read AMBER"),
        (True, "the three measured replays of 2026-12-24 (one DATA, two "
               "UNATTRIBUTABLE on reservation) read GREEN on the shipped "
               "writer and reader; 93 of 93 live manifests predate CL-1269"),
        (True, "one receipt a night, in shadow until adopted; the record "
               "absent reads UNMEASURED with its input named"),
        adjacent_by_hand=(True, "CODE, DATA, INPUT, recorded-code-absent, "
                                "other unrecorded inputs and a row without "
                                "the field, through the shipped reader"),
        prospective_by_hand=(False, "no live record yet - shadow until a "
                                    "release carrying the replay job writes it"),
        can_shadow=True),
    Registered(
        _c("CL-1653", "quarterly kill drill ungraded",
           "CL-1653: MX-08's kill drill rows (data/health/adversarial_runs.jsonl) "
           "were written by the nightly's hook (CL-1301) and only printed; the "
           "drill went unrun 2026-09-16 to 2026-12-24 (due 2026-12-15) unseen",
           "HC.drill.kill_quarterly: the newest kill_drill row graded by "
           "scheduled_drills' one due rule after tonight's hook; RED on a "
           "non-PASS or a failed or unrecorded leg, AMBER when owed (overdue, "
           "none on record, store absent, date unreadable)"),
        ("HC.drill.kill_quarterly",), (), 0,
        (True, "the live store replayed as of 2026-12-15 and 2026-12-23 "
               "(rows through each day) reads AMBER, due 2026-12-15 "
               "(research/cl1653/replay_cl1301_lapse.json)"),
        (True, "the live store of 2026-12-24 (KD-2026-12-24-SHADOW, PASS) "
               "reads GREEN, next due 2027-03-24; 2026-12-14 as of then GREEN"),
        (True, "one receipt a night, in shadow until adopted; quiet between "
               "drills, ends the night a passing drill lands"),
        adjacent_by_hand=(True, "failed leg, missing leg, unreadable date, "
                                "no drill, store absent and the due-day "
                                "boundary, tests/test_cl1653_kill_drill_reading.py"),
        prospective_by_hand=(False, "the next drill is due 2027-03-24 - shadow "
                                    "until a live due day is graded"),
        can_shadow=True),
    Registered(
        _c("CL-1551", "declared landing exception never ends",
           "CL-1551 / CL-1518: R-24 (c) admits a research note missing a leg "
           "when it declares an exception (CL-863 four-step line, CL-1518 "
           "empty graded leg), and nothing aged or read the list: 24 of 56 "
           "four-step notes missing a leg were over 14 days old, 2026-12-22",
           "HC.research.declared_exceptions: every declared note still "
           "lacking a leg, aged from its first commit; AMBER on any older "
           "than DECLARED_MAX_AGE_DAYS (30, chosen a priori, PROVISIONAL)"),
        ("HC.research.declared_exceptions",), (), 0,
        (True, "on this tree 2026-12-22: AMBER, 76 declared notes lacking a "
               "leg, 7 older than 30 days (R-CL814, R-CL777-1 first)"),
        (True, "tests/test_cl1518_graded_leg.py: a 31-day declared note "
               "reads AMBER and its 29-day twin GREEN; a conforming declared "
               "note is not read"),
        (True, "one receipt a night, in shadow until adopted; unreadable "
               "notes or history ERROR"),
        adjacent_by_hand=(True, "the empty-leg and four-step kinds, the "
                                "conforming and undated notes, all through "
                                "the shipped reader"),
        prospective_by_hand=(False, "no unseen instance yet - shadow until a "
                                    "declared note crosses the line after "
                                    "this build"),
        can_shadow=True),
    Registered(
        _c("CL-989", "ruled experiment exit raised",
           "CL-989: the figure-check week ended 2026-11-20 and its keep-or-"
           "drop was never put to Hussain (17 presentations skipped as "
           "window_closed to 2026-12-02); the coordinator Stop hook's "
           "report-only week lapsed the same way (135 report rows)",
           "HC.governance.experiment_exit: each declared experiment in "
           "experiment_exits.EXPERIMENTS whose window has ended with no "
           "ledger paragraph naming its id and RULED; AMBER while any is due"),
        ("HC.governance.experiment_exit",), (), 0,
        (True, "on the live stores of 2026-12-02: both EX-FIGURE-CHECK and "
               "EX-COORD-STOP-REPORT due, ended 2026-11-20, 12 days over "
               "(scripts/mc_cl989_experiment_exit.py --module --live)"),
        (True, "tests/test_cl989_experiment_exits.py: a window not yet ended, "
               "a RULED disposition naming the id, and an empty store each "
               "read not due; a bare mention does not clear"),
        (True, "one receipt a night, in shadow until adopted; one line per "
               "due experiment, none when nothing is due"),
        adjacent_by_hand=(True, "the gate's three plants (never fires, bare "
                                "mention, double-counted spend) through the "
                                "shipped functions"),
        prospective_by_hand=(False, "no unseen instance yet - shadow until a "
                                    "newly declared experiment's exit is "
                                    "raised"),
        can_shadow=True),
    Registered(
        _c("CL-1339", "runtime reach compared with static reach",
           "CL-1339: the runtime reach watcher armed only 3 of 15 loops and "
           "static_reach_misses had no caller; the 127 MB store was read by "
           "nothing (audit R06 depth, W11.02)",
           "HC.reach.runtime: modules the static census calls UNREACHED that "
           "a standing root executed, read from each root's summary; AMBER "
           "naming each, with the roots that have and have not recorded"),
        ("HC.reach.runtime",), (), 0,
        (True, "tests/test_cl1339_runtime_reach_roots.py: a root summary "
               "naming a statically unreached module reads AMBER and names it"),
        (True, "on the live tree of 2026-12-10 the audit's own comparison "
               "found 0 of 123 static-unreached modules executed by the three "
               "armed loops; the twin (executed modules all reached) is GREEN"),
        (True, "one receipt a night, in shadow until adopted"),
        adjacent_by_hand=(True, "the plants through the shipped reader: a "
                                "miss, a twin with none, a root never armed"),
        prospective_by_hand=(False, "no unseen instance yet - shadow until a "
                                    "root records a module static reach "
                                    "called unreached"),
        can_shadow=True),
    Registered(
        _c("CL-1265", "off-machine dead-man's switch read nightly",
           "CL-1265: the one whole-machine outage on record (2026-11-05) "
           "paged no one; every route that reports a dead notifier sits on "
           "the machine (R-CL1265-1 RULED, addendum 1710)",
           "HC.deadman.ping: the switch's own state; SKIPPED UNCONFIGURED "
           "while no URL is set, AMBER on a failed last ping or no success "
           "within the 30-minute grace, GREEN on a recent success"),
        ("HC.deadman.ping",), (), 0,
        (True, "tests/test_cl1265_deadman.py: a failed ping and a success "
               "older than the grace each read AMBER"),
        (True, "the twin: a success within the grace reads GREEN; "
               "unconfigured reads SKIPPED, never AMBER"),
        (True, "one receipt a night, in shadow until adopted"),
        adjacent_by_hand=(True, "the plants through the shipped cycle and "
                                "receipt: a stale notifier withholds, a "
                                "receiver error is scrubbed and named"),
        prospective_by_hand=(False, "no unseen instance yet - the switch is "
                                    "UNCONFIGURED until Hussain sets its URL"),
        can_shadow=True),
    Registered(
        _c("CL-1141", "index accuracy against matured truth",
           "CL-1141: nothing scored the hunt arms' index, the fabric index "
           "or pass_yield against what was later realised, though component "
           "8 asks for index accuracy vs matured truth on its control chart",
           "HC.learning.index_accuracy: per-plan Spearman of the hunt arm "
           "index against the next window's realised stage depth on an XmR "
           "chart (AMBER on the newest point below its lower limit); the "
           "find level UNMEASURED below 100 events; the exploit share named"),
        ("HC.learning.index_accuracy",), (), 0,
        (True, "tests/test_cl1141_index_accuracy.py: an index whose newest "
               "plan ranks arms against their realised depth, after a history "
               "of ranking them with it, reads AMBER"),
        (True, "the twin: the same history with a newest plan in line reads "
               "SKIPPED (finds below 100), never AMBER; on the live stores of "
               "2026-12-11 the newest point -0.50 sits inside [-0.66, +0.89]"),
        (True, "one receipt a night, in shadow until adopted"),
        adjacent_by_hand=(True, "the plants through the shipped reader on a "
                                "synthetic plan and progress store"),
        prospective_by_hand=(False, "no unseen instance yet - shadow until a "
                                    "plan's point falls below its limit"),
        can_shadow=True),
    Registered(
        _c("CL-1139", "R-F08-2's re-open condition read nightly",
           "CL-1139: R-F08-2 (addendum 708) re-opens if the own-grid KC4 pass "
           "rate rises above 0.22; the reading was coded and called by nothing",
           "HC.creation.f08_2_reopen: the rate on the rows the GATE decided "
           "(R-CL1139-1), the cumulative, clustered-bound and pre-GATE-mix "
           "readings beside it; AMBER when met, GREEN when not; no policy moves"),
        ("HC.creation.f08_2_reopen",), (), 0,
        (True, "tests/test_f193_trigger_and_h71.py: a GATE-era rise the "
               "cumulative rate cannot see reads MET; a composition rise is named"),
        (True, "the twin: GATE-era rows at the pre-GATE rate read not met; "
               "RECORD-policy rows are never the GATE's"),
        (True, "one receipt a night, two store reads, in shadow until adopted"),
        adjacent_by_hand=(True, "scripts/mc_f193_trigger_and_h71.py arm T: "
                                "rise, composition and null worlds, GREEN on "
                                "seeds 7, 11 and 20261221"),
        prospective_by_hand=(False, "the live condition is met now (0.2417 on "
                                    "2026-12-21); shadow until its first night "
                                    "is read with the ask answered"),
        can_shadow=True),
    Registered(
        _c("CL-1210", "H71 decision quality apart from outcome, run",
           "CL-1210: H71 (ratified 2026-09-09) had never run; no decision, "
           "abstention or no-trade was classified and luck was never flagged",
           "H71: every creation refusal classed by its first refusing door "
           "(R-CL1210-1), every forward strategy on two axes, AMBER on a "
           "wrong-decision-good-outcome (luck, still a finding)"),
        ("H71",), (), 0,
        (True, "tests/test_f193_trigger_and_h71.py: a strategy traded with no "
               "pass of record, or a pass judged after its first forward "
               "period, and a good outcome beyond noise reads AMBER"),
        (True, "the twin: the same outcome inside its 95% interval gives no "
               "quadrant and no finding; on the live stores of 2026-12-21, GREEN"),
        (True, "one receipt a night, the telemetry read whole once"),
        adjacent_by_hand=(True, "scripts/mc_f193_trigger_and_h71.py arm H: "
                                "classes, luck and hindsight, GREEN on three seeds"),
        prospective_by_hand=(False, "no luck instance yet: 48 of 49 forward "
                                    "outcomes are inside their own interval"),
        can_shadow=True),
)


def load_history(repo_root=".") -> List[dict]:
    p = Path(repo_root).joinpath(*HISTORY)
    if not p.exists():
        return []
    # F246 / CL-1326 (2026-12-11): the alerts digest now reaches this reader from a standing loop, so it
    # reads a hard stop's NUL residue past (CL-544); a whole non-JSON line still raises, as before
    from adaptive_apex.governance import jsonl_rows as _JR
    return _JR.rows(p)


def benchmark_checks(reg: Registered, history: Sequence[dict]
                     ) -> Tuple[Tuple[bool, str], Tuple[bool, str]]:
    """(holds_on_adjacent, prospective_pass) from the benchmark's record."""
    first_row: Dict[tuple, int] = {}
    latest: Dict[tuple, str] = {}
    for i, row in enumerate(history):
        for r in row["rows"]:
            if r["klass"] in reg.classes and r["grade"] != "NOT PLANTED":
                key = (r["klass"], r["seed"])
                first_row.setdefault(key, i)
                latest[key] = r["grade"]

    def judge(keys, need_one, what):
        n = len(keys)
        # SHADOW is what a refused question would have raised: the
        # evidence it is in shadow to earn.
        caught = sum(1 for k in keys if latest[k] in ("CAUGHT", "SHADOW"))
        ok = (n > 0 or not need_one) and caught * 2 >= n
        return ok, (f"{caught} of {n} {what} of class "
                    f"{'/'.join(reg.classes)} caught, newest result")

    before = [k for k, i in first_row.items() if i < reg.adopted_after_row]
    after = [k for k, i in first_row.items() if i >= reg.adopted_after_row]
    return (judge(before, False, "instances planted before adoption"),
            judge(after, True, "instances first planted after adoption"))


def gate(reg: Registered, history: Sequence[dict]) -> GateVerdict:
    if reg.classes:
        adjacent, prospective = benchmark_checks(reg, history)
    else:
        adjacent, prospective = reg.adjacent_by_hand, reg.prospective_by_hand
    return detector_change_gate(reg.change, GateEvidence(
        catches_original=reg.catches_original, holds_on_adjacent=adjacent,
        quiet_on_non_events=reg.quiet_on_non_events,
        prospective_pass=prospective, alarm_cost_fits=reg.alarm_cost_fits))


#: The shadow exit's answer store, under the root the gate is run from (the live tree for the nightly).
SHADOW_EXIT_ANSWERS = "data/health/shadow_exit_answers.jsonl"


def by_exit(reg: Registered, caught: Dict[str, dict]) -> Registered:
    """F246 / CL-920 R-CL920-1 E-B (RULED, addendum 1591) and CL-1054: a hand-typed False prospective check
    is PASSED by a reader's "caught" on a raised shadow-exit line of one of the change's questions
    (`health/shadow_exit`, whose door writes "caught" only on a key raised after registration: the unseen
    instance H68 asks for). Any other change is returned unchanged; nothing here sets a flag False."""
    if reg.classes or not reg.prospective_by_hand or reg.prospective_by_hand[0] is not False:
        return reg
    hit = [caught[q] for q in reg.questions if q in caught]
    if not hit:
        return reg
    from dataclasses import replace
    a = hit[0]
    return replace(reg, prospective_by_hand=(True, (
        f"caught on an unseen instance, read by {a.get('by')} on {a.get('on')}: {a.get('question')} "
        f"{a.get('key')} (raised {a.get('raised_on')}; shadow exit, {SHADOW_EXIT_ANSWERS}): {a.get('why')}")))


def gate_all(repo_root=".", answers: Optional[Sequence[dict]] = None
             ) -> List[Tuple[Registered, GateVerdict]]:
    """`answers` defaults to the shadow exit's store under `repo_root` (none in a worktree or a release with
    no store: every hand-typed flag then reads as typed)."""
    from .shadow_exit import caught_by_question, read_answers
    history = load_history(repo_root)
    caught = caught_by_question(read_answers(repo_root) if answers is None else answers)
    return [(r, gate(r, history)) for r in (by_exit(reg, caught) for reg in CHANGES)]


def refused_questions(repo_root=".", answers: Optional[Sequence[dict]] = None) -> List[str]:
    """Questions whose change the gate refuses on the record as it stands.
    They are asked in shadow: measured, never alarmed."""
    return sorted(q for reg, v in gate_all(repo_root, answers) if not v.adopted
                  for q in reg.questions)


def unclaimed_questions(repo_root=".") -> List[str]:
    """`HC.` questions asked somewhere in the health package that no
    registered change claims."""
    claimed = {q for reg in CHANGES for q in reg.questions}
    asked = set()
    folder = Path(repo_root) / "adaptive_apex" / "health"
    for p in folder.glob("*.py"):
        if p.name == "detector_changes.py":
            continue
        asked.update(_QUESTION.findall(p.read_text(encoding="utf-8")))
    return sorted(asked - claimed)
