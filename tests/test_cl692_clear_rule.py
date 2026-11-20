"""F172 / CL-692 — one cluster per context window (`adaptive_apex/governance/clear_rule.py`, `tools/fold_claim.py`,
`tools/clear_rule.py`, `alerts/rules.py` `clear_rule`; pre-registration C1-C7 in
`research/R-CLEAR-PER-CLUSTER.md` section 12). Every test runs in a temporary root: no live store is read or written."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import clear_rule as CR  # noqa: E402
from adaptive_apex.governance import close_queue as CQ  # noqa: E402
from adaptive_apex.governance import fold_claims as FCL  # noqa: E402

BUILD = ["adaptive_apex/governance/x.py"]
DOOR = ["adaptive_apex/health/benchmark.py::module::FAULT_CLASS", "tools/fold_clusters.py::module::CLUSTERS",
        "research/R-X.md"]
FOLD = ["adaptive_apex/governance/id_registry.py::module::CL_DISPOSITION",
        "tests/test_one_register.py::module::FOLDED_CL_IDS"]


def _row(cluster, units, ctx="ctx-1", verb="claim"):
    return {"verb": verb, "session": "A1", "cluster": cluster, "units": units, "context": ctx}


def _decide(rows, cluster, units, ctx="ctx-1", **kw):
    args = dict(session="A1", context=ctx, cluster=cluster, units=units, claim_rows=rows, role="engineering",
                red_returned=False, state=CR.ON)
    args.update(kw)
    return CR.decide(**args)


# ------------------------------------------------------------------ C1 one build per context
def _assert_second_build_refused(decide_fn):
    assert decide_fn([_row("F1-A", BUILD)], "F2-B", BUILD).kind == CR.REFUSE


def test_c1_plant_the_route_before_cl692_grants_a_second_build_in_one_context():
    with pytest.raises(AssertionError):
        _assert_second_build_refused(lambda rows, cluster, units: CR.Verdict(CR.GRANT, "no rule"))


def test_c1_twin_a_second_build_in_one_context_is_refused_and_names_the_act():
    _assert_second_build_refused(_decide)
    v = _decide([_row("F1-A", BUILD)], "F2-B", BUILD)
    assert v.built == ("F1-A",) and "F1-A" in v.why and "amos-assistant" in v.why and "Hussain clears" in v.why


def test_c1_a_compaction_keeps_the_id_so_it_is_still_refused():
    rows = [_row("F1-A", BUILD, ctx="same-id")]          # compaction does not change the session id (measured)
    assert _decide(rows, "F2-B", BUILD, ctx="same-id").kind == CR.REFUSE


@pytest.mark.parametrize("ctx, cluster", [("new-id", "F2-B"), ("ctx-1", "F1-A")])
def test_c1_a_new_context_or_the_same_cluster_is_granted(ctx, cluster):
    assert _decide([_row("F1-A", BUILD)], cluster, BUILD, ctx=ctx).kind == CR.GRANT


def test_c1_rows_without_a_context_and_waits_are_not_counted():
    rows = [dict(_row("F1-A", BUILD), context=None), _row("F3-C", BUILD, verb="wait")]
    assert _decide(rows, "F2-B", BUILD).kind == CR.GRANT


# ------------------------------------------------------------------ C2 the three record-only cases (section 9)
def test_c2_a_door_only_claim_under_a_second_cluster_is_granted():
    assert _decide([_row("F1-A", BUILD)], "F9-DOOR", DOOR).kind == CR.GRANT


def test_c2_a_fold_only_claim_then_a_build_is_granted():
    rows = [_row("F10-OLD", FOLD)]                        # the fold of a cluster built in an earlier context
    assert _decide(rows, "F144-NEW", BUILD).kind == CR.GRANT


def test_c2_a_build_after_a_build_is_refused():
    assert _decide([_row("F1-A", BUILD), _row("F9-DOOR", DOOR)], "F2-B", BUILD).kind == CR.REFUSE


@pytest.mark.parametrize("unit, record", [
    ("adaptive_apex/health/benchmark.py::module::FAULT_CLASS", True),
    ("adaptive_apex/health/benchmark.py", False),             # the whole file is code
    ("MILESTONE_LEDGER.md", True), ("research/R-CLEAR-PER-CLUSTER.md", True),
    ("tools/fold_clusters.py::module::CLUSTERS", True), ("tools/fold_claim.py", False),
])
def test_c2_the_record_set(unit, record):
    assert CR.is_record_unit(unit) is record


# ------------------------------------------------------------------ C3 exemptions
@pytest.mark.parametrize("kw", [dict(red_returned=True), dict(ctx=None), dict(role="assistant")])
def test_c3_each_exemption_is_granted(kw):
    ctx = kw.pop("ctx", "ctx-1")
    assert _decide([_row("F1-A", BUILD, ctx=ctx or "x")], "F2-B", BUILD, ctx=ctx, **kw).kind == CR.GRANT


# ------------------------------------------------------------------ C5 the switch
LEDGER = """## Addendum 900 — a ruling
RULINGS: CL-692 RULED by Hussain, "switch it off": CLEAR-SWITCH-OFF.
"""


def _ruled_ledger():
    from adaptive_apex.governance import adopt_authority as AA
    blocks = AA.ruled_index(LEDGER)
    return LEDGER if blocks[2] else None


def test_c5_no_flip_reads_on_and_off_records_not_refuses(tmp_path):
    sw = CR.switch_state(tmp_path / "s.jsonl", None)
    assert sw.state == CR.ON
    v = _decide([_row("F1-A", BUILD)], "F2-B", BUILD, state=CR.OFF)
    assert v.kind == CR.RECORD


def test_c5_plant_a_hand_written_flip_is_obeyed_by_a_reader_that_trusts_the_row(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_text(json.dumps({"event": "flip", "to": "OFF", "by": "my-own-name"}) + "\n", encoding="utf-8")
    trusting = [json.loads(x)["to"] for x in p.read_text(encoding="utf-8").splitlines()][-1]
    with pytest.raises(AssertionError):
        assert trusting == CR.ON


def test_c5_twin_a_hand_written_or_torn_flip_is_ignored_and_named(tmp_path):
    p = tmp_path / "s.jsonl"
    p.write_text(json.dumps({"event": "flip", "to": "OFF", "by": "my-own-name"}) + "\n{torn\n", encoding="utf-8")
    sw = CR.switch_state(p, LEDGER)
    assert sw.state == CR.ON and len(sw.invalid) == 2


def test_c5_the_flip_verb_refuses_an_engineering_session_and_an_unbound_ruling(tmp_path):
    p = tmp_path / "s.jsonl"
    with pytest.raises(PermissionError, match="amos-assistant"):
        CR.flip(p, to=CR.OFF, token="ADD-900", ran_by="A10", ledger_text=LEDGER, t="2026-11-13T00:00:00Z")
    with pytest.raises(PermissionError, match="CLEAR-SWITCH-ON"):
        CR.flip(p, to=CR.ON, token="ADD-900", ran_by="amos-assistant", ledger_text=LEDGER, t="t")
    assert not p.exists()


def test_c5_a_bound_ruling_flips_and_the_reader_rechecks_it(tmp_path, monkeypatch):
    from adaptive_apex.governance import adopt_authority as AA
    ok = AA.Authority("ADD-900", AA.AUTHORISED, "ADDENDUM", 900, "switch it off", "", "release id CLEAR-SWITCH-OFF")
    monkeypatch.setattr(CR, "flip_authority", lambda token, state, text: ok if state == CR.OFF else
                        AA.Authority(token, AA.UNBOUND, reason="not bound"))
    p = tmp_path / "s.jsonl"
    CR.flip(p, to=CR.OFF, token="ADD-900", ran_by=None, ledger_text=LEDGER, t="2026-11-13T00:00:00Z")
    assert CR.switch_state(p, LEDGER).state == CR.OFF
    monkeypatch.setattr(CR, "flip_authority", lambda token, state, text: AA.Authority(token, AA.UNRESOLVED,
                                                                                       reason="ruling gone"))
    assert CR.switch_state(p, LEDGER).state == CR.ON                 # re-read on every read, never trusted


# ------------------------------------------------------------------ C1 + C4 through the tool
def _tool(monkeypatch, tmp_path):
    from tools import fold_claim as TOOL
    from adaptive_apex.governance import sanction_ladder as LAD
    from adaptive_apex.governance import session_binding as SB
    monkeypatch.setattr(SB, "route_refusal", lambda *a, **k: None)
    monkeypatch.setattr(LAD, "live_standing", lambda *a, **k: None)
    # F247 / CL-921: a key the table does not carry is refused, so the world's clusters are KNOWN, and no
    # ruling holds them (the sitting read empty); this test is the one-build-per-context rule, not the check
    from tools import fold_clusters as FC

    class _Known:
        def __init__(self, key):
            self.key, self.alone, self.rows = key, False, ()
    monkeypatch.setattr(TOOL, "_cluster", lambda key: _Known(key))
    monkeypatch.setattr(FC, "ruling_queue_ids", lambda: set())
    monkeypatch.setattr(FC, "ruling_blocked", lambda q, live=None: {})
    from adaptive_apex.alerts import rulings as RL
    monkeypatch.setattr(RL, "deferred_ids", lambda *a, **k: set())
    monkeypatch.setattr(TOOL.SC, "rev", lambda *a, **k: "f" * 40)
    repo = tmp_path / "repo"
    (repo / "adaptive_apex" / "governance").mkdir(parents=True)
    (repo / "adaptive_apex" / "governance" / "x.py").write_text("X = 1\n", encoding="utf-8")
    ledger = tmp_path / "data" / "governance" / "fold_claims" / "claims.jsonl"
    ledger.parent.mkdir(parents=True)
    return TOOL, str(repo), str(ledger)


def test_c4_the_tool_writes_the_context_refuses_the_second_build_and_records_it_first(tmp_path, monkeypatch, capsys):
    TOOL, repo, ledger = _tool(monkeypatch, tmp_path)
    clear = {"context": "ctx-1", "role": "engineering", "red": False, "ledger_text": None}
    args = ["--session", "A1", "--file", "adaptive_apex/governance/x.py"]
    assert TOOL.main(["claim", "F1-A"] + args, repo=repo, ledger=ledger, clear=clear) == 0
    assert FCL.load(ledger)[-1]["context"] == "ctx-1"
    TOOL.main(["release", "F1-A", "--session", "A1"], repo=repo, ledger=ledger, clear=clear)
    assert TOOL.main(["claim", "F2-B"] + args, repo=repo, ledger=ledger, clear=clear) == 4
    out = capsys.readouterr().out
    assert "REFUSED (one cluster per context window" in out and "F1-A" in out
    rows = CR.refusals(CR._read(tmp_path / "data" / "governance" / "clear_rule" / "refusals.jsonl")[0])
    assert [r["cluster"] for r in rows.values()] == ["F2-B"]
    assert not any(r.get("cluster") == "F2-B" for r in FCL.load(ledger))   # nothing claimed


def test_c4_a_caller_passing_its_own_ledger_without_clear_is_not_ruled(tmp_path, monkeypatch):
    TOOL, repo, ledger = _tool(monkeypatch, tmp_path)
    args = ["--session", "A1", "--file", "adaptive_apex/governance/x.py"]
    assert TOOL.main(["claim", "F1-A"] + args, repo=repo, ledger=ledger) == 0
    TOOL.main(["release", "F1-A", "--session", "A1"], repo=repo, ledger=ledger)
    assert TOOL.main(["claim", "F2-B"] + args, repo=repo, ledger=ledger) == 0
    assert "context" not in FCL.load(ledger)[-1]


def test_c4_ack_and_the_start_hook_line(tmp_path):
    p = tmp_path / "r.jsonl"
    r = CR.write_refusal(p, kind=CR.REFUSE, session="A1", context="c", cluster="F2-B", built=["F1-A"],
                         t="2026-11-13T10:00:00Z")
    assert [x["id"] for x in CR.unacked_for(CR._read(p)[0], "A1")] == [r["id"]]
    CR.ack(p, r["id"], by="amos-assistant", t="2026-11-13T10:05:00Z")
    assert CR.unacked_for(CR._read(p)[0], "A1") == []
    with pytest.raises(KeyError):
        CR.ack(p, "CR-nope", by="x", t="t")


# ------------------------------------------------------------------ C4 + C6 the alerts
def _epoch(iso):
    import datetime as dt
    return dt.datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).timestamp()


def test_c4_an_unrelayed_refusal_pages_after_the_hour_and_an_acked_one_does_not(tmp_path):
    from adaptive_apex.alerts import rules as R
    from adaptive_apex.alerts import wording as W
    p = tmp_path / CR.REFUSALS_REL
    r = CR.write_refusal(p, kind=CR.REFUSE, session="A1", context="c", cluster="F2-B", built=["F1-A"],
                         t="2026-11-13T10:00:00Z")
    early, _ = R.clear_rule(str(tmp_path), now=_epoch("2026-11-13T10:30:00Z"), registry=[])
    late, _ = R.clear_rule(str(tmp_path), now=_epoch("2026-11-13T11:01:00Z"), registry=[])
    assert not [c for c in early if c.key.startswith("clear_refused:")]
    page = [c for c in late if c.key == f"clear_refused:{r['id']}"]
    assert page and page[0].tier == R.P1 and W.plain(page[0])[0].startswith("A session was stopped")
    CR.ack(p, r["id"], by="amos-assistant", t="2026-11-13T11:02:00Z")
    after, _ = R.clear_rule(str(tmp_path), now=_epoch("2026-11-13T11:03:00Z"), registry=[])
    assert not [c for c in after if c.key.startswith("clear_refused:")]


def _submitted(root, jid, session, ctx, t):
    CQ.write(Path(root) / CQ.RECORD_REL, {"event": "submitted", "id": jid, "cluster": "F1-A", "session": session,
                                          "at_head": "abc", "t": t, "context": ctx})


def test_c6_a_submit_tells_hussain_after_the_settle_and_stops_once_cleared(tmp_path):
    from adaptive_apex.alerts import rules as R
    from adaptive_apex.alerts import wording as W
    _submitted(tmp_path, "F1-J1", "A1", "ctx-1", "2026-11-13T10:00:00Z")
    t0, t1 = _epoch("2026-11-13T10:01:00Z"), _epoch("2026-11-13T10:03:00Z")
    assert not [c for c in R.clear_rule(str(tmp_path), now=t0, registry=[("A1", "ctx-1")])[0]
                if c.key.startswith("clear_submit:")]
    c = [c for c in R.clear_rule(str(tmp_path), now=t1, registry=[("A1", "ctx-1")])[0]
         if c.key == "clear_submit:F1-J1"]
    assert c and c[0].tier == R.P1 and "/clear" in W.plain(c[0])[2]
    for reg in ([("A1", "ctx-2")], []):                        # cleared (a new id), or the session is gone
        assert not [x for x in R.clear_rule(str(tmp_path), now=t1, registry=reg)[0]
                    if x.key.startswith("clear_submit:")]


def test_c6_every_clear_alert_is_worded():
    from adaptive_apex.alerts import wording as W
    for prefix in ("clear_submit:", "clear_refused:", "clear_switch:", "clear_recorded:"):
        assert prefix in W.WORDED


def test_c6_the_context_row_beside_a_submit_is_read_and_the_queue_ignores_it(tmp_path):
    """The tool writes the context as its own row, so the queue module is untouched: `fold` ignores it."""
    from adaptive_apex.alerts import rules as R
    p = Path(tmp_path) / CQ.RECORD_REL
    CQ.write(p, {"event": "submitted", "id": "F1-J2", "cluster": "F1-A", "session": "A1", "at_head": "abc",
                 "t": "2026-11-13T10:00:00Z"})
    CQ.write(p, {"event": "context", "id": "F1-J2", "context": "ctx-9", "t": "2026-11-13T10:00:01Z"})
    assert CQ.fold(CQ.read(p))["F1-J2"].state == CQ.QUEUED
    got = R.clear_rule(str(tmp_path), now=_epoch("2026-11-13T10:03:00Z"), registry=[("A1", "ctx-9")])[0]
    assert [c.key for c in got if c.key.startswith("clear_submit:")] == ["clear_submit:F1-J2"]


def test_c6_the_submit_tool_writes_the_context_row_after_the_queue_row():
    src = (REPO / "tools" / "close_queue.py").read_text(encoding="utf-8")
    i_sub, i_ctx = src.index("row = CQ.submit("), src.index('{"event": "context", "id": row["id"]')
    assert i_sub < i_ctx and "context=_submit_context" not in src


def test_cl544_plant_a_row_appended_onto_a_nul_run_is_read_not_dropped(tmp_path):
    """CL-544 / CL-672 plant: a hard stop leaves a NUL run, and the restarted
    loop appends its next refusal straight onto it. `_read` must keep that row
    (through `jsonl_rows.lines`); a bare `try` drops the whole line with it."""
    p = tmp_path / "refusals.jsonl"
    good = {"event": "refused", "id": "r1", "session": "A1"}
    after = {"event": "refused", "id": "r2", "session": "A2"}
    # the hard stop cut a write mid-row and zero-filled; the restart appended onto the run
    p.write_bytes((json.dumps(good) + "\n").encode() + b'{"event": "ref' + b"\x00" * 64
                  + (json.dumps(after) + "\n").encode())
    rows, torn = CR._read(p)
    assert [r["id"] for r in rows] == ["r1", "r2"]
    assert torn == []


def test_cl544_twin_garbage_with_no_nul_is_still_named_torn(tmp_path):
    """The twin: a whole line of garbage, no NUL, is not crash residue and is
    still named by its line number, as before."""
    p = tmp_path / "refusals.jsonl"
    p.write_text(json.dumps({"event": "refused", "id": "r1"}) + "\n{torn\n", encoding="utf-8")
    rows, torn = CR._read(p)
    assert [r["id"] for r in rows] == ["r1"] and torn == [2]
