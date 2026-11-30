"""F243 / CL-910 act (c): planted exercises for protocol items P1.1 and P1.2.

THE GAP, NAMED BEFORE THE BUILD (R3). `config/protocol_reference.yaml` names
no exercise for P1.1 ("Establish an Ex Ante Economic Foundation") or P1.2
("Beware an Ex Post Economic Foundation"), so the protocol lens
(`health/protocol_lens.py`) could only read them UNEXERCISED: nothing planted a
truth against either. R-CL99-4 was RULED by Hussain, "recommendation taken"
(ledger note 10592b6b under addendum 1424), as act 4c of
`research/R-CL910-section18-registration.md`: *"P1.1's exercise must plant both
of its clauses: dated before the first backtest, by the clock; and read at
judgement. P1.2's must plant a family ruled after its first trial and see it
marked."* This module is those two exercises. Each writes one receipt the
lens reads by question id.

HC.plants.ex_ante (P1.1). Two clauses, each a detector run first on a RED
plant and its GREEN twin, then on the estate:

  clock     `registered_before(row, scored)`: is a registration row dated
            before the batch was scored, by the run's own stamp
            (`research/loop_record.py`: `t`, `run_id`, `seq`)? Within one run
            the seq orders; across runs the `t`; a row with no stamp is
            UNDATED and never read as before. Plants: rows built by the
            shipped `registration_record.build` with a stamp before, after and
            absent. On the estate it reads the live store's newest row (by
            `research/registration_record.rows`, read-only) and asks whether
            it carries a clock at all; a version-1 row cannot.
  judgement `judge_reads_registration(src)`: does the judge READ the row it
            wrote? Read from `judge_survivor`'s own source by AST: a
            `_registration_record(...)` call whose value is discarded, or
            bound and never loaded again, is written and not read. Plants: a
            source that discards the row (RED) and one that passes it into the
            verdict (GREEN twin). On the estate it reads
            `scripts/loop_background.py` and `research/judge.py`.

GREEN only when every plant is classified right AND the estate passes both
clauses. On the 2026-11-30 tree the judgement clause FAILS: `judge_survivor`
calls `_registration_record(...)` as a bare statement (its own docstring: "No
verdict reads it"), so the receipt is AMBER and P1.1 reads FAILING in the
lens: the item exists and does not do what the protocol asks. That is the
finding the exercise exists to make, not a fault in it.

WHAT IT DOES THAT THE CHECK DOES NOT REQUIRE (R3). The lens only needs an
outcome. This module also names, in the receipt, which clause failed and on
which row or source, and runs its detectors on their plants first every night,
so a detector that has gone blind reads as the harness failing, never as the
estate passing.

WHAT IT DOES NOT DO. The judgement clause is a data-flow reading of source,
not a run of the judge: it can prove the judge does NOT read the record (it
discards it), and a GREEN on it says only that the row reaches the verdict
call. When the judge is built to read the record, this plant must be extended
to a behavioural one (two candidates, record differing, verdict differing)
before P1.1 is called PRESENT on it; until then a GREEN judgement clause is
capped at AMBER with that reason. Nothing here gates anything.

DETERMINISM (S8). No clock is read: the plants' stamps are literals in
`loop_record`'s shape and the run day is the caller's.
"""
from __future__ import annotations

import ast
import os
from typing import Iterable, List, Optional, Tuple

from .ledger import CheckReceipt

COMPONENT = (30, "Judge gates 1–5")
QID_EX_ANTE = "HC.plants.ex_ante"

LOOP_SRC = os.path.join("scripts", "loop_background.py")
JUDGE_SRC = os.path.join("adaptive_apex", "research", "judge.py")
JUDGE_FN = "judge_survivor"
WRITER_FN = "_registration_record"
REG_STORE = os.path.join("data", "trials", "registration_record.jsonl")

BEFORE, AFTER, UNDATED = "BEFORE", "AFTER", "UNDATED"

#: Capped because a data-flow reading cannot prove the verdict USES what it is
#: handed (module docstring, WHAT IT DOES NOT DO).
JUDGEMENT_GREEN_CAP = ("the row reaches the judge's call, but no behavioural "
                       "plant shows a verdict that differs with the record; "
                       "extend this exercise before reading it as read")


def _receipt(run_on: str, qid: str, outcome: str, note: str, detail: str) -> CheckReceipt:
    return CheckReceipt(run_on=run_on, checker="CORRECT", component_no=COMPONENT[0],
                        component_label=COMPONENT[1], question_id=qid, outcome=outcome,
                        seed=None, inputs_note=note, detail=detail)


# -- clause 1: dated before the first backtest, by the clock -----------------

def registered_before(row: dict, scored: Optional[dict]) -> str:
    """BEFORE, AFTER or UNDATED: the registration row's stamp against the
    stamp the batch was scored at. A missing stamp on either side, or two
    runs at the same instant, is UNDATED: never read as before."""
    stamp = row.get("stamp") if isinstance(row, dict) else None
    if not (isinstance(stamp, dict) and stamp.get("t") and stamp.get("run_id")):
        return UNDATED
    if not (isinstance(scored, dict) and scored.get("t") and scored.get("run_id")):
        return UNDATED
    if stamp["run_id"] == scored["run_id"]:
        try:
            a, b = int(stamp["seq"]), int(scored["seq"])
        except (KeyError, TypeError, ValueError):
            return UNDATED
        return UNDATED if a == b else (BEFORE if a < b else AFTER)
    from adaptive_apex.research.loop_record import parse_t
    try:
        a, b = parse_t(str(stamp["t"])), parse_t(str(scored["t"]))
    except (TypeError, ValueError):
        return UNDATED
    return UNDATED if a == b else (BEFORE if a < b else AFTER)


def _planted_row(stamp: Optional[dict]) -> dict:
    """A registration row on the shipped path, `registration_record.build`."""
    from adaptive_apex.research import registration_record as rr
    return rr.build(trial_id="PLANT-EXANTE", registered_on="2026-01-02",
                    pool_date="2026-01-02", family="trend",
                    instrument_bar_size="PLANT 1d", planned_holdout_bars=504,
                    bars_per_year=252, pool_trials_before=0, stamp=stamp)


def clock_plants() -> List[Tuple[str, str, str]]:
    """(plant, expected, read) for the clock clause's plants."""
    run = "plant-run"
    scored = {"t": "2026-01-02T10:00:05.000Z", "run_id": run, "seq": 7}
    cases = (
        ("stamped before scoring (GREEN twin)",
         {"t": "2026-01-02T10:00:01.000Z", "run_id": run, "seq": 3}, scored, BEFORE),
        ("stamped after scoring (RED plant)",
         {"t": "2026-01-02T10:00:09.000Z", "run_id": run, "seq": 11}, scored, AFTER),
        ("no stamp (RED plant: no clock dates it)", None, scored, UNDATED),
        ("another run, earlier clock",
         {"t": "2026-01-01T23:00:00.000Z", "run_id": "plant-prior", "seq": 99},
         scored, BEFORE),
    )
    return [(name, want, registered_before(_planted_row(stamp), s))
            for name, stamp, s, want in cases]


# -- clause 2: read at judgement ----------------------------------------------

def _functions(tree: ast.AST, name: str) -> Iterable[ast.FunctionDef]:
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            yield node


def _calls_writer(node: ast.AST) -> bool:
    return (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == WRITER_FN)


def judge_reads_registration(loop_src: str, judge_src: str = "") -> Tuple[Optional[bool], str]:
    """(True | False | None, why). False when `judge_survivor` writes the
    registration row and does not read it; True when the row is bound and
    loaded again in the judge, or the judge module opens the record; None
    when the judge or its writer call cannot be found (the reading is
    UNMEASURED, never a pass)."""
    try:
        tree = ast.parse(loop_src)
    except SyntaxError as exc:
        return None, f"the loop's source does not parse: {exc}"
    fns = list(_functions(tree, JUDGE_FN))
    if not fns:
        return None, f"no {JUDGE_FN} in the loop's source"
    fn = fns[0]
    calls = [n for n in ast.walk(fn) if _calls_writer(n)]
    judge_opens = "registration_record" in judge_src
    if not calls:
        return None, f"{JUDGE_FN} never calls {WRITER_FN}: the row is not written at judgement"
    bound = set()
    for stmt in ast.walk(fn):
        if isinstance(stmt, ast.Assign) and _calls_writer(stmt.value):
            bound.update(t.id for t in stmt.targets if isinstance(t, ast.Name))
        if isinstance(stmt, ast.NamedExpr) and _calls_writer(stmt.value):
            bound.add(stmt.target.id)
    loaded = {n.id for n in ast.walk(fn)
              if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id in bound}
    if loaded:
        return True, (f"{JUDGE_FN} binds the row as {', '.join(sorted(loaded))} and reads it again")
    if judge_opens:
        return True, "the judge module opens the registration record"
    how = ("bound to " + ", ".join(sorted(bound)) + " and never read again"
           if bound else "called as a bare statement, its value discarded")
    return False, (f"{JUDGE_FN} writes the row through {WRITER_FN} ({how}) and the "
                   "judge module never opens the record: the row is written, not read")


_PLANT_DISCARDS = (
    "def judge_survivor(batch_id):\n"
    "    _registration_record(batch_id)\n"
    "    return verdict(batch_id)\n")
_PLANT_READS = (
    "def judge_survivor(batch_id):\n"
    "    reg = _registration_record(batch_id)\n"
    "    return verdict(batch_id, registration=reg)\n")
_PLANT_BOUND_UNREAD = (
    "def judge_survivor(batch_id):\n"
    "    reg = _registration_record(batch_id)\n"
    "    return verdict(batch_id)\n")


def judgement_plants() -> List[Tuple[str, Optional[bool], Optional[bool]]]:
    """(plant, expected, read) for the judgement clause's plants."""
    cases = (("discards the row (RED plant)", _PLANT_DISCARDS, False),
             ("binds and never reads it (RED plant)", _PLANT_BOUND_UNREAD, False),
             ("passes the row into the verdict (GREEN twin)", _PLANT_READS, True),
             ("no judge in the source (UNMEASURED)", "def other():\n    pass\n", None))
    return [(name, want, judge_reads_registration(src)[0]) for name, src, want in cases]


# -- the estate ---------------------------------------------------------------

def _read(path: str) -> Optional[str]:
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read()
    except OSError:
        return None


def newest_registration(repo_root: str) -> Optional[dict]:
    from adaptive_apex.research import registration_record as rr
    path = os.path.join(repo_root, REG_STORE)
    if not os.path.exists(path):
        return None
    last = None
    for row in rr.rows(path):
        last = row
    return last


def ex_ante_receipt(run_on: str, repo_root: str = ".", shadow: bool = False) -> CheckReceipt:
    """P1.1's exercise. `shadow`: the detector gate has not adopted the
    question (`detector_changes.refused_questions`), so an AMBER is filed as
    SKIPPED with what it would have read."""
    misses = [f"clock: {n} read {got}, planted {want}"
              for n, want, got in clock_plants() if got != want]
    misses += [f"judgement: {n} read {got}, planted {want}"
               for n, want, got in judgement_plants() if got != want]
    note = f"plants: 4 clock, 4 judgement; estate {REG_STORE}, {LOOP_SRC}, {JUDGE_SRC}"
    if misses:
        return _receipt(run_on, QID_EX_ANTE, "ERROR", note,
                        "THE EXERCISE'S OWN DETECTOR MISREAD ITS PLANTS — read nothing "
                        "about the estate from it: " + "; ".join(misses))
    lines, fail, unmeasured = [], [], []
    row = newest_registration(repo_root)
    if row is None:
        unmeasured.append("clock: no registration row on the store")
    else:
        stamp = row.get("stamp")
        if isinstance(stamp, dict) and stamp.get("t"):
            lines.append(f"clock: the newest row ({row.get('trial_id')}, version "
                         f"{row.get('version')}) carries the run's stamp {stamp.get('t')} "
                         f"seq {stamp.get('seq')}")
        else:
            fail.append(f"clock: the newest row ({row.get('trial_id')}, version "
                        f"{row.get('version')}) carries no stamp: "
                        f"{row.get('stamp_basis') or 'a version-1 row has no stamp field'}")
    loop_src = _read(os.path.join(repo_root, LOOP_SRC))
    judge_src = _read(os.path.join(repo_root, JUDGE_SRC)) or ""
    if loop_src is None:
        unmeasured.append(f"judgement: {LOOP_SRC} unreadable")
    else:
        reads, why = judge_reads_registration(loop_src, judge_src)
        if reads is None:
            unmeasured.append(f"judgement: {why}")
        elif reads:
            fail.append(f"judgement: {why}; capped: {JUDGEMENT_GREEN_CAP}")
        else:
            fail.append(f"judgement: {why}")
    tail = "plants read right (4 clock, 4 judgement)"
    if fail:
        outcome = "AMBER"
        detail = ("P1.1 NOT MET ON THE ESTATE — " + "; ".join(fail + unmeasured)
                  + (" || " + "; ".join(lines) if lines else "") + " || " + tail)
    elif unmeasured:
        outcome, detail = "SKIPPED", "UNMEASURED — " + "; ".join(unmeasured) + " || " + tail
    else:
        outcome, detail = "GREEN", "; ".join(lines) + " || " + tail
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", (
            "SHADOW — not adopted by the detector gate, so not raised; it would "
            "read AMBER: " + detail)
    return _receipt(run_on, QID_EX_ANTE, outcome, note, detail)


# -- P1.2: a family ruled after its first trial is marked ----------------------
#
# HC.plants.ex_post (added in act (c)'s second commit, same ruling). The mark is
# `family_mechanism.ex_post_mark`, carried on every version-2 row by the shipped
# `registration_record.build`. The past was marked ONCE from the record (R-CL99-2
# 2e, `DATING_TABLE`), so the plants are the table's own families, run through
# the shipped build: a family the table measured as ruled AFTER its first trial
# (the RED plant the ruling names), a family never ruled and one ruled after the
# table was measured (both must read CANNOT_BE_DATED, never recorded first), and
# a family ruled first (the GREEN twin). On the estate: the newest live row must
# carry the mark its family reads today. A family ruled after the table reads
# CANNOT_BE_DATED until the table is re-measured: the ruled reading (not ex ante,
# refuses nothing), counted in the receipt, never an AMBER.

QID_EX_POST = "HC.plants.ex_post"
PLANT_UNRULED = "plant_family_never_ruled"


def _mark_of(family: str) -> dict:
    from adaptive_apex.research import registration_record as rr
    row = rr.build(trial_id="PLANT-EXPOST", registered_on="2026-01-02",
                   pool_date="2026-01-02", family=family,
                   instrument_bar_size="PLANT 1d", planned_holdout_bars=504,
                   bars_per_year=252, pool_trials_before=0)
    return row.get("ex_post_mark") or {}


def ex_post_plants() -> List[Tuple[str, str, str, bool, bool]]:
    """(plant, expected mark, read mark, expected first, read first)."""
    from adaptive_apex.research import family_mechanism as fm
    table = fm.DATING_TABLE
    after = sorted(k for k, (m, _w) in table.items() if m == fm.RECORDED_AFTER)
    first = sorted(k for k, (m, _w) in table.items() if m == fm.RECORDED_FIRST)
    late = sorted(k for k in fm.RULED_ON if k not in table)
    cases = []
    if after:
        cases.append((f"ruled after its first trial: {after[0]} (RED plant)",
                      after[0], fm.RECORDED_AFTER, False))
    cases.append((f"never ruled: {PLANT_UNRULED} (RED plant)",
                  PLANT_UNRULED, fm.CANNOT_BE_DATED, False))
    if late:
        cases.append((f"ruled after the table was measured: {late[0]} (RED plant)",
                      late[0], fm.CANNOT_BE_DATED, False))
    if first:
        cases.append((f"ruled first: {first[0]} (GREEN twin)",
                      first[0], fm.RECORDED_FIRST, True))
    out = []
    for name, fam, want, want_first in cases:
        m = _mark_of(fam)
        out.append((name, want, str(m.get("mark")), want_first,
                    m.get("read_as_recorded_first") is True))
    return out


def ex_post_receipt(run_on: str, repo_root: str = ".", shadow: bool = False) -> CheckReceipt:
    """P1.2's exercise; `shadow` as in `ex_ante_receipt`."""
    from adaptive_apex.research import family_mechanism as fm
    plants = ex_post_plants()
    note = (f"plants: {len(plants)} families through registration_record.build; "
            f"estate {REG_STORE}; dated table of {fm.DATING_TABLE_MEASURED_ON}")
    kinds = {w for _n, w, _r, _wf, _rf in plants}
    misses = [f"{n} read {r} (first={rf}), planted {w} (first={wf})"
              for n, w, r, wf, rf in plants if r != w or rf != wf]
    if fm.RECORDED_AFTER not in kinds:
        misses.append("the dated table holds no family ruled after its first "
                      "trial, so the plant the ruling names cannot be run")
    if misses:
        return _receipt(run_on, QID_EX_POST, "ERROR", note,
                        "THE EXERCISE'S OWN PLANTS MISREAD — read nothing about the "
                        "estate from it: " + "; ".join(misses))
    late = sorted(k for k in fm.RULED_ON if k not in fm.DATING_TABLE)
    counts = {}
    for _k, (m, _w) in fm.DATING_TABLE.items():
        counts[m] = counts.get(m, 0) + 1
    tail = (f"plants read right ({len(plants)}); table {counts.get(fm.RECORDED_FIRST, 0)} "
            f"first / {counts.get(fm.RECORDED_AFTER, 0)} after / "
            f"{counts.get(fm.CANNOT_BE_DATED, 0)} cannot be dated; "
            + (f"{len(late)} family(ies) ruled after the table read CANNOT_BE_DATED "
               f"until it is re-measured ({', '.join(late)})" if late
               else "every ruled family is in the table"))
    row = newest_registration(repo_root)
    if row is None:
        outcome, detail = "SKIPPED", "UNMEASURED — no registration row on the store || " + tail
    else:
        fam = str(row.get("family"))
        carried = row.get("ex_post_mark")
        today = fm.ex_post_mark(fam)
        if not isinstance(carried, dict) or not carried.get("mark"):
            outcome = "AMBER"
            detail = (f"P1.2 NOT MET ON THE ESTATE — the newest row ({row.get('trial_id')}, "
                      f"{fam}, version {row.get('version')}) carries no ex-post mark: a "
                      f"family ruled after its trial would be read as the foundation || " + tail)
        elif carried.get("mark") != today["mark"] or (
                carried.get("read_as_recorded_first") is True and today["mark"] != fm.RECORDED_FIRST):
            outcome = "AMBER"
            detail = (f"P1.2 NOT MET ON THE ESTATE — the newest row ({row.get('trial_id')}, "
                      f"{fam}) carries {carried.get('mark')} (first="
                      f"{carried.get('read_as_recorded_first')}) where its family reads "
                      f"{today['mark']} || " + tail)
        else:
            outcome = "GREEN"
            detail = (f"the newest row ({row.get('trial_id')}, {fam}) carries "
                      f"{carried.get('mark')}, its family's mark || " + tail)
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", (
            "SHADOW — not adopted by the detector gate, so not raised; it would "
            "read AMBER: " + detail)
    return _receipt(run_on, QID_EX_POST, outcome, note, detail)


def receipts(run_on: str, repo_root: str = ".", shadow: Iterable[str] = ()) -> List[CheckReceipt]:
    shadow = set(shadow)
    return [ex_ante_receipt(run_on, repo_root, shadow=QID_EX_ANTE in shadow),
            ex_post_receipt(run_on, repo_root, shadow=QID_EX_POST in shadow)]
