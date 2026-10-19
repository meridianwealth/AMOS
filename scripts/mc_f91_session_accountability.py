r"""F91 / CL-305 — break-test of session accountability (addendum 773).

    py -3.14 scripts/mc_f91_session_accountability.py            # plants + real record
    py -3.14 scripts/mc_f91_session_accountability.py --out DIR  # also the record

Pre-registered in `artifacts/mc_f91_session_accountability/preregistration.md`,
whose SHA-1 was written before this script first ran.

Every plant PLANTS each state it reads: a temporary assignments ledger, a
planted cluster table, register map, ledger text, hand-off ledger, commit
oracle and test run. None of it is read from the live estate. The real-record
leg at the end is read-only.

THE PLANTS (each with a twin that must read the other way)
  P1  half-finished reported DONE        FAIL naming R and B, stays OPEN | twin PASS, closed
  P2  orphan row in a CLOSED cluster      ORPHAN                         | owner named: none
  P3  closed, a selected test then fails  the nightly REOPENS            | test passes: CLOSED
  P4  door, no OPEN assignment, no owner  OWNER_UNNAMED                  | OPEN assignment: inherits
  P5  OPEN, last progress N+1 days ago    STALL                          | N-1 days ago: none
  P6  claim released with rows open       RELEASED_OPEN                  | released after the close: none
  P7  a LEFTOVERS line untagged           FAIL naming L                  | all tagged: L holds
  P8  a cited commit not at HEAD          FAIL naming A                  | an ancestor: A holds
  P9  no hand-off record                  FAIL naming H                  | recorded: H holds
MUTANTS: one per check (R B T A L H), each forcing that check to pass. Every
mutant must be caught by some plant.

    py -3.14 scripts/mc_f91_session_accountability.py --cl314 [--out DIR]

CL-314 LEG (pre-registration addendum 2, sha1 5ee559d8; ruled by Hussain in
addendum 792): plants U1-U5 with their twins, the mutant U (RULED_UNHELD
removed), and the break-test on a COPY of the live assignments ledger with one
planted `ruled` event. The copy reads silent while F91 is OPEN and
RULED_UNHELD once F91's assignment is closed before the ruling. The live
ledger is read and never written.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import assignments as AS         # noqa: E402
from adaptive_apex.governance import handoff_check as HC       # noqa: E402
from adaptive_apex.health import assignment_health as AH       # noqa: E402

PREREG = REPO / "artifacts" / "mc_f91_session_accountability" / "preregistration.md"
KEY = "F99-PLANTED"
FILES = ("adaptive_apex/governance/planted.py",)
GOOD, OTHER = "a1b2c3d", "e4f5a6b"           # an ancestor commit, and one off HEAD


def ledger_text(*, leftovers=("- CL-901: FAULT, logged",), cite=GOOD) -> str:
    return (f"## Addendum 9001 — {KEY} built (2026-11-02)\n\nLANDED in {cite}.\n\n"
            "**LEFTOVERS:**\n" + "\n".join(leftovers) + "\n\n"
            "RULINGS: none.\nFILES: `tests/test_planted.py`.\n")


def world(root: Path, *, rows=("901",), open_rows=(), report=True, cite=GOOD,
          leftovers=("- CL-901: FAULT, logged",), tests_pass=True) -> dict:
    AS.hand(KEY, "s1", by="planted", on="2026-11-01", rows=[f"CL-{r}" for r in rows], root=root)
    if report:
        AS.record_handoff(KEY, "s1", on="2026-11-02", by="planted",
                          sections={s: "none" for s in AS.SECTIONS}, root=root)
    c = SimpleNamespace(key=KEY, rows=tuple(rows), files=FILES)
    live = set(open_rows)
    return dict(state=AS.load(root), clusters={KEY: c}, open_rows=live,
                done={KEY} if not live else set(), ledger=ledger_text(leftovers=leftovers, cite=cite),
                handoff_rows=AS.handoffs(root), known_cl=lambda i: i in ("CL-901", "CL-902"),
                is_commit_f=lambda t: t in (GOOD, OTHER), is_ancestor_f=lambda t: t == GOOD,
                at_head_f=lambda fs: (True, []), tests_f=lambda ts: (tests_pass, "planted"),
                select_f=lambda files, extra=(): ["tests/test_planted.py"], head="planted",
                exists_f=lambda t: True, open_rows_f=lambda: {})


def run_verify(w: dict) -> dict:
    return HC.verify(KEY, **w)


def plants() -> dict:
    out = {}

    def rec(name, expect, got, detail=None):
        out[name] = {"expect": expect, "got": got, "ok": expect == got,
                     **({"detail": detail} if detail is not None else {})}

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        # P1 half-finished reported DONE / twin
        w = world(t / "p1", rows=("901", "902"), open_rows=("902",))
        v = run_verify(w)
        failed = sorted(m.split(":")[0] for m in v["missing"])
        refused = False
        try:
            AS.close(KEY, by="s1", on="2026-11-03", verdict=v, root=t / "p1")
        except AS.AssignmentRefused:
            refused = True
        rec("P1_half_finished_reported_done", (False, ["B", "R"], True, "OPEN"),
            (v["passed"], failed, refused, AS.current(KEY, t / "p1").state))
        w = world(t / "p1t", rows=("901", "902"))
        v = run_verify(w)
        AS.close(KEY, by="s1", on="2026-11-03", verdict=v, root=t / "p1t")
        rec("P1_twin_all_done_closes", (True, "CLOSED"), (v["passed"], AS.current(KEY, t / "p1t").state))

        # P2 orphan / twin
        r = t / "p2"
        w = world(r)
        AS.close(KEY, by="s1", on="2026-11-03", verdict=run_verify(w), root=r)
        res = AH.assess("2026-11-05", state=AS.load(r), clusters=w["clusters"],
                        open_rows={"902"} | set(), verify_f=lambda c: {"passed": True},
                        progress_f=lambda *a: [], claims=[])
        w["clusters"][KEY].rows = ("901", "902")
        res = AH.assess("2026-11-05", state=AS.load(r), clusters=w["clusters"], open_rows={"902"},
                        verify_f=lambda c: {"passed": True}, progress_f=lambda *a: [], claims=[])
        rec("P2_orphan_in_closed_cluster", ["ORPHAN"], [f["kind"] for f in res["findings"]])
        AS.hand(KEY, "s2", by="the door", on="2026-11-05", rows=["CL-902"], root=r)
        res = AH.assess("2026-11-05", state=AS.load(r), clusters=w["clusters"], open_rows={"902"},
                        verify_f=lambda c: {"passed": True}, progress_f=lambda *a: [], claims=[])
        rec("P2_twin_owner_named_no_orphan", [], [f["kind"] for f in res["findings"]])

        # P3 closed then a test fails -> reopened / twin
        for name, ok, expect in (("P3_closed_then_test_fails_reopens", False, ("OPEN", ["REOPENED"])),
                                 ("P3_twin_test_passes_stays_closed", True, ("CLOSED", []))):
            r = t / name
            w = world(r)
            AS.close(KEY, by="s1", on="2026-11-03", verdict=run_verify(w), root=r)
            w2 = dict(w, state=AS.load(r), tests_f=lambda ts, ok=ok: (ok, "planted"))
            res = AH.assess("2026-11-04", state=AS.load(r), clusters=w["clusters"], open_rows=set(),
                            verify_f=lambda c, w2=w2: HC.verify(c, **w2), progress_f=lambda *a: [],
                            claims=[], reopen_f=lambda c, v, r=r: AS.reopen(c, by="nightly",
                                                                             on="2026-11-04",
                                                                             verdict=v, root=r))
            rec(name, expect, (AS.current(KEY, r).state, [f["kind"] for f in res["findings"]]))

        # P4 the door / twin
        # the door's rule, read where it lives (assignments.owner_check): a
        # script may not import the door (HC-39d); the door's own write path
        # is proved in tests/test_fault_intake.py on tmp copies
        r = t / "p4"
        rec("P4_door_no_owner_refused", ["OWNER_UNNAMED"],
            [c for c, _m in AS.owner_check(KEY, None, r)])
        AS.hand(KEY, "s1", by="planted", on="2026-11-01", rows=[], root=r)
        rec("P4_twin_open_assignment_inherits", [],
            [c for c, _m in AS.owner_check(KEY, None, r)])

        # P5 stall / twin
        for name, handed, expect in (("P5_stall", "2026-11-01", ["STALL"]),
                                     ("P5_twin_recent_progress", "2026-11-03", [])):
            r = t / name
            AS.hand(KEY, "s1", by="planted", on=handed, rows=["CL-901"], root=r)
            res = AH.assess("2026-11-05", state=AS.load(r),
                            clusters={KEY: SimpleNamespace(key=KEY, rows=("901",), files=FILES)},
                            open_rows={"901"}, verify_f=lambda c: {"passed": True},
                            progress_f=lambda *a: [], claims=[])
            rec(name, expect, [f["kind"] for f in res["findings"]])

        # P6 claim released with rows open / twin
        r = t / "p6"
        AS.hand(KEY, "s1", by="planted", on="2026-11-04", rows=["CL-901"], root=r)
        claims = [{"cluster": KEY, "session": "s1", "on": "2026-11-04", "units": []},
                  {"verb": "release", "cluster": KEY, "session": "s1", "on": "2026-11-05"}]
        c6 = {KEY: SimpleNamespace(key=KEY, rows=("901",), files=FILES)}
        res = AH.assess("2026-11-05", state=AS.load(r), clusters=c6, open_rows={"901"},
                        verify_f=lambda c: {"passed": True}, progress_f=lambda *a: [], claims=claims)
        rec("P6_released_with_rows_open", ["RELEASED_OPEN"], [f["kind"] for f in res["findings"]])
        r = t / "p6t"
        w = world(r)
        AS.close(KEY, by="s1", on="2026-11-03", verdict=run_verify(w), root=r)
        res = AH.assess("2026-11-05", state=AS.load(r), clusters=w["clusters"], open_rows=set(),
                        verify_f=lambda c: {"passed": True}, progress_f=lambda *a: [], claims=claims)
        rec("P6_twin_released_after_close", [], [f["kind"] for f in res["findings"]])

        # P7 / P8 / P9: one check each, with twins
        for name, kw, check, expect_ok in (
                ("P7_untagged_leftovers", {"leftovers": ("- the wrong supersede, named",)}, "L", False),
                ("P7_twin_tagged", {"leftovers": ("- CL-901: FAULT", "- LIMIT — by design")}, "L", True),
                ("P8_cited_commit_off_head", {"cite": OTHER}, "A", False),
                ("P8_twin_cited_commit_at_head", {"cite": GOOD}, "A", True),
                ("P9_no_handoff_record", {"report": False}, "H", False),
                ("P9_twin_handoff_recorded", {"report": True}, "H", True)):
            w = world(t / name, **kw)
            v = run_verify(w)
            rec(name, expect_ok, v["checks"][check][0], v["checks"][check][1])
    return out


def run_mutants() -> dict:
    """Each mutant forces one check to PASS; some plant must then misread."""
    real = HC.verify
    caught = {}
    try:
        for chk in HC.CHECKS:
            def mutated(cluster, _chk=chk, **kw):
                v = real(cluster, **kw)
                if v.get("checks"):
                    v["checks"][_chk] = (True, "MUTANT")
                    v["missing"] = [f"{k}: {why}" for k, (ok, why) in v["checks"].items() if not ok]
                    v["passed"] = not v["missing"]
                return v
            HC.verify = mutated
            caught[chk] = sorted(k for k, r in plants().items() if not r["ok"])
    finally:
        HC.verify = real
    return caught


def real_record(root=None) -> dict:
    """Read-only: the live ledger's assignments and their cheap checks."""
    st = AS.load(root)
    out = {}
    for c, hist in sorted(st.items()):
        v = HC.verify(c, state=st, run_tests=False)
        out[c] = {"session": hist[-1].session, "state": hist[-1].state,
                  "passes_without_tests": v["passed"],
                  "missing": [m.split(":")[0] for m in v["missing"]]}
    return out


def plants_cl314() -> dict:
    out = {}

    def rec(name, expect, got):
        out[name] = {"expect": expect, "got": got, "ok": expect == got}

    def kinds(root, run_on, open_rows=("901",)):
        return [f["kind"] for f in AH.assess(
            run_on, state=AS.load(root),
            clusters={KEY: SimpleNamespace(key=KEY, rows=("901",), files=FILES)},
            open_rows=set(open_rows), verify_f=lambda c: {"passed": True},
            progress_f=lambda *a: ["2026-11-01"], claims=[], ruled=AS.load_ruled(root))["findings"]]

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        r = t / "u1"
        AS.record_ruled(KEY, "CL-901", addendum=9001, by="planted", on="2026-11-01", root=r)
        rec("U1_ruled_left_unheld_a_run_day", ["RULED_UNHELD"], kinds(r, "2026-11-02"))
        rec("U2_the_ruling_day_itself", [], kinds(r, "2026-11-01"))
        rec("U3_settled_row", [], kinds(r, "2026-11-02", open_rows=()))
        r = t / "u1t"
        AS.record_ruled(KEY, "CL-901", addendum=9001, by="planted", on="2026-11-01", root=r)
        AS.hand(KEY, "s1", by="planted", on="2026-11-01", rows=["CL-901"], root=r)
        rec("U1_twin_handed_the_same_day", [], kinds(r, "2026-11-02"))
        r = t / "u4"
        AS.hand("F98-OTHER", "s2", by="planted", on="2026-11-01", rows=[], root=r)
        AS.add_row("F98-OTHER", "CL-901", by="planted", on="2026-11-01", root=r)
        AS.record_ruled(KEY, "CL-901", addendum=9001, by="planted", on="2026-11-01", root=r)
        rec("U4_held_by_another_open_cluster", [], kinds(r, "2026-11-03"))
        for name, closed_on, expect in (
                ("U5_closed_before_the_ruling", "2026-10-30", ["ORPHAN", "RULED_UNHELD"]),
                ("U5_twin_closed_on_the_ruling_day", "2026-11-01", ["ORPHAN"])):
            r = t / name
            AS.hand(KEY, "s1", by="planted", on="2026-10-29", rows=[], root=r)
            AS.close(KEY, by="s1", on=closed_on, verdict={"passed": True}, root=r)
            AS.record_ruled(KEY, "CL-901", addendum=9001, by="planted", on="2026-11-01", root=r)
            rec(name, expect, kinds(r, "2026-11-02"))
    return out


def live_break_test(root=None) -> dict:
    """The live ledger, COPIED; one planted `ruled` CL-314 on F91 dated
    2026-10-19, read at 2026-10-20. Silent while F91 is OPEN. With F91 closed
    on 2026-10-18 (before the ruling), RULED_UNHELD."""
    from adaptive_apex.governance.handoff_check import live_open_rows
    f91 = "F91-SESSION-ACCOUNTABILITY"
    live = live_open_rows()
    out = {}
    with tempfile.TemporaryDirectory() as td:
        for name, close_first in (("live_copy_f91_open", False), ("live_copy_f91_closed_before", True)):
            r = Path(td) / name
            r.mkdir()
            for row in AS._rows(AS.ledger_path(root)):     # the copy, by the ledger's own writer
                AS._append(r, row)
            if close_first and AS.open_owner(f91, r):
                AS.close(f91, by="planted", on="2026-10-18",
                         verdict={"passed": False, "missing": ["planted"]}, why="break-test", root=r)
            if "314" not in AS.load_ruled(r):          # the assistant's real record, once it exists
                AS.record_ruled(f91, "CL-314", addendum=792, by="planted", on="2026-10-19", root=r)
            found = AH.ruled_unheld("2026-10-20", state=AS.load(r), ruled=AS.load_ruled(r),
                                    open_rows=live | {"314"})
            out[name] = [(f["kind"], f["cluster"]) for f in found]
    return {"readings": out, "ok": out == {"live_copy_f91_open": [],
                                           "live_copy_f91_closed_before": [("RULED_UNHELD", f91)]}}


def run_cl314(a) -> int:
    pre = REPO / "artifacts" / "mc_f91_session_accountability" / "preregistration_addendum2.md"
    sha = hashlib.sha1(pre.read_bytes()).hexdigest()
    p = plants_cl314()
    real = AH.ruled_unheld
    try:
        AH.ruled_unheld = lambda *a, **k: []
        caught = sorted(k for k, v in plants_cl314().items() if not v["ok"])
    finally:
        AH.ruled_unheld = real
    lb = live_break_test(a.assignments_root)
    verdict = "GREEN" if all(v["ok"] for v in p.values()) and caught and lb["ok"] else "RED"
    print(f"prereg addendum 2 sha1 {sha}")
    for k, v in p.items():
        print(f"  {'ok ' if v['ok'] else 'BAD'} {k:40s} expect {v['expect']!r} got {v['got']!r}")
    print(f"  mutant U (RULED_UNHELD removed): {'caught by ' + ', '.join(caught) if caught else 'NOT CAUGHT'}")
    print(f"  live-ledger break-test (a copy): {lb['readings']} -> {'ok' if lb['ok'] else 'BAD'}")
    print(f"VERDICT {verdict}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"prereg_addendum2_sha1": sha, "plants": p, "mutant_U": caught,
                                 "live_break_test": lb, "verdict": verdict}, indent=1, default=str),
                     os.path.join(a.out, "run_gate_cl314.json"))
    return 0 if verdict == "GREEN" else 1


# ------------------------------------------------ R-F91-7's closure (addendum 3)
A_KEY, B_KEY, C_KEY, MINE = "F99-PLANTED", "F98-OTHER", "F96-THIRD", "F97-MINE"
T_ID = "tests/test_x.py::test_red"


def _r7_world(root, rows):
    """A (closer s1), B (s2), C (s3), MINE (also s1). `rows` = [(row, cluster,
    logged_by or None, on, text)] logged through the door's ledger calls."""
    AS.hand(A_KEY, "s1", by="planted", on="2026-11-01", rows=[], root=root)
    AS.hand(B_KEY, "s2", by="planted", on="2026-11-01", rows=[], root=root)
    AS.hand(C_KEY, "s3", by="planted", on="2026-11-01", rows=[], root=root)
    AS.hand(MINE, "s1", by="planted", on="2026-11-01", rows=[], root=root)
    for row, cl, who, on, _txt in rows:
        AS.add_row(cl, row, by="tools/log_fault.py", on=on, root=root, logged_by=who or "")
    return {r: f"| **{r}** | planted | {txt} |" for r, _c, _w, _o, txt in rows}


def _r7_clusters():
    return {k: SimpleNamespace(key=k, rows=(), files=FILES) for k in (A_KEY, B_KEY, C_KEY, MINE)}


def _r7_T(root, cluster, rows_text, red=(T_ID,)):
    v = HC.verify(cluster, state=AS.load(root), clusters=_r7_clusters(), open_rows=set(),
                  ledger="", handoff_rows=[], known_cl=lambda i: True,
                  is_commit_f=lambda t: False, is_ancestor_f=lambda t: True,
                  at_head_f=lambda fs: (True, []),
                  tests_f=lambda ts, red=red: (not red, "planted", list(red)),
                  select_f=lambda f, extra=(): ["tests/test_x.py"], exists_f=lambda t: True,
                  open_rows_f=lambda: rows_text)
    return v


def _codes(v):
    import re as _re
    return sorted(set(_re.findall(r"\b(NOT_EXACT|OWN_ROW|NO_HOLDER|HOLDER_IS_CLOSER|"
                                  r"LOGGER_IS_CLOSER|UNSTAMPED|RE_ROUTED)\b", v["checks"]["T"][1])))


def plants_r7() -> dict:
    out = {}

    def rec(name, expect, got):
        out[name] = {"expect": expect, "got": got, "ok": expect == got}

    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        x = f"`{T_ID}`"
        r = t / "a1"
        txt = _r7_world(r, [("CL-950", A_KEY, "s1", "2026-11-02", x)])
        v = _r7_T(r, A_KEY, txt)
        rec("A1_self_row", (False, ["OWN_ROW"]), (v["checks"]["T"][0], _codes(v)))
        r = t / "a2"
        v = _r7_T(r, A_KEY, _r7_world(r, [("CL-950", MINE, "s1", "2026-11-02", x)]))
        rec("A2_closer_holds_the_other_cluster", (False, ["HOLDER_IS_CLOSER"]),
            (v["checks"]["T"][0], _codes(v)))
        r = t / "a3"
        v = _r7_T(r, A_KEY, _r7_world(r, [("CL-951", B_KEY, "s1", "2026-11-02", x)]))
        rec("A3_closer_logs_into_anothers_cluster_after_refusal", (False, ["LOGGER_IS_CLOSER"]),
            (v["checks"]["T"][0], _codes(v)))
        r = t / "a4"
        v = _r7_T(r, A_KEY, _r7_world(r, [
            ("CL-960", B_KEY, "s2", "2026-11-02", "`tests/test_x.py::test_re`"),
            ("CL-961", B_KEY, "s2", "2026-11-02", "`tests/test_x.py::*`"),
            ("CL-962", B_KEY, "s2", "2026-11-02", "`tests/test_x.py::test_red_two`"),
            ("CL-963", B_KEY, "s2", "2026-11-02", "`tests/test_x.py::test_red[1]`")]))
        rec("A4_prefix_wildcard_superstring_sibling", (False, ["NOT_EXACT"]),
            (v["checks"]["T"][0], _codes(v)))
        r = t / "a8"
        v = _r7_T(r, A_KEY, _r7_world(r, [("CL-955", B_KEY, None, "2026-11-02", x)]))
        rec("A8_unstamped_after_go_live", (False, ["UNSTAMPED"]), (v["checks"]["T"][0], _codes(v)))

        # T1 accepted, then A5 / A6 / A7 / A9 / T2 on the same history
        r = t / "chain"
        txt = _r7_world(r, [("CL-952", B_KEY, "s2", "2026-11-02", x)])
        v = _r7_T(r, A_KEY, txt)
        rec("T1_twin_another_sessions_held_row_accepted",
            (True, {T_ID: {"row": "CL-952", "cluster": B_KEY, "tag": "ok"}}),
            (v["checks"]["T"][0], v["excused"]))
        AS.close(A_KEY, by="s1", on="2026-11-02",
                 verdict={"passed": True, "excused": v["excused"]}, root=r)
        AS.add_row(C_KEY, "CL-954", by="tools/log_fault.py", on="2026-11-03", root=r,
                   logged_by="s3")
        txt2 = dict(txt, **{"CL-954": f"| **CL-954** | planted | {x} |"})
        vb = _r7_T(r, B_KEY, txt2)
        rec("A5_chain_debt_blocks_B_and_a_rerouted_excuse_is_refused",
            (False, True, ["OWN_ROW", "RE_ROUTED"]),
            (vb["checks"]["T"][0], T_ID in vb["debt"], _codes(vb)))
        rec("A7_row_withdrawn_after_close_reverifies_red",
            False, _r7_T(r, A_KEY, {})["checks"]["T"][0])
        stale = lambda run_on: [f["kind"] for f in AH.excuse_stale(
            run_on, state=AS.load(r), red_f=lambda ns: set(ns))]
        AS.reopen(A_KEY, by="nightly", on="2026-11-03", verdict={"passed": False}, root=r)
        AS.close(A_KEY, by="s1", on="2026-11-03",
                 verdict={"passed": True, "excused": {T_ID: {"row": "CL-952", "cluster": B_KEY,
                                                             "tag": "ok"}}}, root=r)
        rec("A9_still_red_three_days_after_the_FIRST_excuse", ["EXCUSE_STALE"], stale("2026-11-05"))
        rec("T2_twin_one_day_after_is_silent", [], stale("2026-11-03"))
        AS.close(B_KEY, by="amos", on="2026-11-04", verdict={"passed": False}, why="released", root=r)
        va = _r7_T(r, A_KEY, txt2)
        rec("A6_holder_released_reverifies_red", (False, ["NO_HOLDER", "RE_ROUTED"]),
            (va["checks"]["T"][0], _codes(va)))

        r = t / "legacy"
        v = _r7_T(r, A_KEY, _r7_world(r, [("CL-957", B_KEY, None, "2026-10-19", x)]))
        rec("T3_planted_legacy_row_before_go_live_accepted_and_named",
            (True, "LEGACY"), (v["checks"]["T"][0], (v["excused"].get(T_ID) or {}).get("tag")))
    return out


def mutants_r7() -> dict:
    real = HC.judge_excuse
    groups = {"E0": ("NOT_EXACT",), "E1": ("OWN_ROW",), "E2": ("NO_HOLDER", "HOLDER_IS_CLOSER"),
              "E3": ("LOGGER_IS_CLOSER", "UNSTAMPED"), "E4": ("RE_ROUTED",)}
    caught = {}
    try:
        for g, codes in groups.items():
            def mutated(*a, _codes=codes, **k):
                ok, code = real(*a, **k)
                return (True, "MUTANT") if (not ok and code in _codes) else (ok, code)
            HC.judge_excuse = mutated
            caught[g] = sorted(k for k, v in plants_r7().items() if not v["ok"])
    finally:
        HC.judge_excuse = real
    return caught


def live_r7(root=None) -> dict:
    """Read-only: every red of F21's and F10's selection that an OPEN row names,
    judged under the closure, against the live ledger and the live open rows."""
    out = {}
    st = AS.load(root)
    rows_text = HC.open_fault_rows()
    for cl in ("F21-GOVERNANCE-TOOLING", "F10-LOOP-COST-INPUT"):
        v = HC.verify(cl, state=st, run_tests=True)
        out[cl] = {"T": v["checks"].get("T"), "excused": v.get("excused"), "session": v["session"]}
    # the finite LEGACY set: every open row naming a node id, its home, holder and tag
    import re as _re
    legacy = {}
    for cid, txt in rows_text.items():
        ids = sorted(set(_re.findall(r"tests/[\w/.-]+\.py::[\w\[\]-]+", txt)))
        if ids:
            home, ev = HC._row_home(cid, st, HC.cluster_table())
            h = AS.current(home, state=st) if home else None
            legacy[cid] = {"ids": ids, "home": home, "holder": h.session if h and h.state == "OPEN" else None,
                           "logged_by": (ev or {}).get("logged_by"), "on": (ev or {}).get("on")}
    out["rows_naming_node_ids"] = legacy
    return out


def run_r7(a) -> int:
    pre = REPO / "artifacts" / "mc_f91_session_accountability" / "preregistration_addendum3.md"
    sha = hashlib.sha1(pre.read_bytes()).hexdigest()
    p = plants_r7()
    m = mutants_r7()
    blind = sorted(k for k, v in m.items() if not v)
    live = live_r7(a.assignments_root) if a.live else {}
    verdict = "GREEN" if all(v["ok"] for v in p.values()) and not blind else "RED"
    print(f"prereg addendum 3 sha1 {sha}")
    for k, v in p.items():
        print(f"  {'ok ' if v['ok'] else 'BAD'} {k:56s} expect {v['expect']!r} got {v['got']!r}")
    for k, v in m.items():
        print(f"  mutant {k}: {'caught by ' + ', '.join(v) if v else 'NOT CAUGHT'}")
    if live:
        print("  live: " + json.dumps(live, indent=1, default=str))
    print(f"VERDICT {verdict}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"prereg_addendum3_sha1": sha, "plants": p, "mutants": m,
                                 "live": live, "verdict": verdict}, indent=1, default=str),
                     os.path.join(a.out, "run_gate_r7.json"))
    return 0 if verdict == "GREEN" else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--assignments-root",
                    help="the ledger to read for the real-record leg (default: this tree's)")
    ap.add_argument("--cl314", action="store_true", help="the CL-314 leg (addendum 2)")
    ap.add_argument("--r7", action="store_true", help="R-F91-7's closure (addendum 3)")
    ap.add_argument("--live", action="store_true", help="with --r7: also the live reading")
    a = ap.parse_args(argv)
    if a.r7:
        return run_r7(a)
    if a.cl314:
        return run_cl314(a)
    sha = hashlib.sha1(PREREG.read_bytes()).hexdigest()
    p = plants()
    m = run_mutants()
    real = real_record(a.assignments_root)
    blind = sorted(k for k, v in m.items() if not v)
    pred = {"two_open": sum(1 for r in real.values() if r["state"] == "OPEN") >= 2,
            "none_verifies": not any(r["passes_without_tests"] for r in real.values())}
    verdict = ("GREEN" if all(v["ok"] for v in p.values()) and not blind
               and all(pred.values()) else "RED")
    print(f"prereg sha1 {sha}")
    for k, v in p.items():
        print(f"  {'ok ' if v['ok'] else 'BAD'} {k:40s} expect {v['expect']!r} got {v['got']!r}")
    for k, v in m.items():
        print(f"  mutant {k}: {'caught by ' + ', '.join(v) if v else 'NOT CAUGHT'}")
    print(f"  real record: {real}; predictions {pred}")
    print(f"VERDICT {verdict}")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"prereg_sha1": sha, "plants": p, "mutants": m, "real": real,
                                 "predictions": pred, "verdict": verdict}, indent=1, default=str),
                     os.path.join(a.out, "run_gate.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
