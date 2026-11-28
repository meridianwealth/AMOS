"""The signed plan (charter B-036, CR-033 proposed, 2026-09-19), pinned:
bounds owned by the reader, expiry required (law 9), revocation by a
reversal citing the id (law 6), the newest valid plan effective, refusals
in words, caps computed server-side from the emitted envelopes, the road
months from money, the emit's honest absence.
"""
from __future__ import annotations

import json
import os

from adaptive_apex.reporting import plan_projection as pp

T0 = 1_790_000_000.0
FUTURE = "2100-01-01T00:00:00Z"
PAST = "2020-01-01T00:00:00Z"


def _plan(iid, **kw):
    p = {"kind": "plan", "v": 1, "deposit_gbp_month": 1200,
         "appetite": "standard", "use_frac": 0.75, "stop_dd": 0.08,
         "slots": 3, "valid_until": FUTURE, "basis": "a priori"}
    p.update(kw)
    return {"id": iid, "requester": "hussain", "purpose": "plan",
            "object": "appetite/envelope", "payload": json.dumps(p),
            "ts": "2026-09-19T12:00:00Z", "rev": False, "sim": False}


def _revoke(iid, target):
    return {"id": iid, "requester": "hussain", "purpose": "revoke",
            "object": "appetite/envelope",
            "payload": json.dumps({"kind": "plan_revoke", "v": 1, "revokes": target}),
            "ts": "2026-09-19T13:00:00Z", "rev": True, "sim": False}


def _ledger(tmp_path, rows):
    ch = tmp_path / "charter"
    (ch / "state").mkdir(parents=True)
    with open(pp.inputs_ledger_path(str(ch)), "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")
    return str(ch)


def test_validate_bounds_and_expiry_are_the_readers():
    ok, why = pp.validate(_plan("inp-0002"))
    assert ok and why is None and ok["deposit_gbp_month"] == 1200
    for kw, frag in ((dict(deposit_gbp_month=20_000), "deposit_gbp_month"),
                     (dict(use_frac=0), "> 0"), (dict(use_frac=1.5), "use_frac"),
                     (dict(stop_dd=0.9), "stop_dd"), (dict(slots=0), "slots"),
                     (dict(slots="3"), "not a number"), (dict(appetite=""), "unnamed"),
                     (dict(valid_until="never"), "law 9"), (dict(v=2), "kind/v")):
        r, w = pp.validate(_plan("x", **kw))
        assert r is None and frag in w, (kw, w)
    bad = _plan("x")
    bad["payload"] = "Adjusted plan: £1200/mo · Standard appetite"
    r, w = pp.validate(bad)
    assert r is None and "free-text" in w
    bad["object"] = "preference"
    assert pp.validate(bad)[0] is None


def test_newest_valid_plan_is_effective_and_refusals_are_listed():
    rows = [_plan("inp-0001", deposit_gbp_month=800),
            _plan("inp-0002", deposit_gbp_month=99_999),      # refused
            _plan("inp-0003", deposit_gbp_month=1600)]
    f = pp.fold(rows, T0)
    assert f["state"] == "signed" and f["plan"]["id"] == "inp-0003"
    assert [r["id"] for r in f["refused"]] == ["inp-0002"]
    assert "outside" in f["refused"][0]["why"]


def test_revoke_defeats_the_plan_it_cites_and_falls_back_to_the_previous():
    rows = [_plan("inp-0001"), _plan("inp-0002"), _revoke("inp-0003", "inp-0002")]
    f = pp.fold(rows, T0)
    assert f["state"] == "signed" and f["plan"]["id"] == "inp-0001"
    rows.append(_revoke("inp-0004", "inp-0001"))
    f = pp.fold(rows, T0)
    assert f["state"] == "revoked" and f["plan"]["id"] == "inp-0002"


def test_expiry_uses_the_threaded_now_and_fails_closed():
    rows = [_plan("inp-0001", valid_until="2026-09-20T00:00:00Z")]
    before = pp._parse_iso("2026-09-19T00:00:00Z")
    after = pp._parse_iso("2026-09-21T00:00:00Z")
    assert pp.fold(rows, before)["state"] == "signed"
    f = pp.fold(rows, after)
    assert f["state"] == "expired" and f["plan"]["id"] == "inp-0001"
    rows.append(_plan("inp-0002"))
    assert pp.fold(rows, after)["state"] == "signed"


def test_fold_is_deterministic_and_ignores_other_objects():
    rows = [_plan("inp-0001"), {"id": "inp-0002", "object": "preference",
                                "payload": "theme=dark"}]
    assert pp.fold(rows, T0) == pp.fold(list(rows), T0)
    assert pp.fold([], T0)["state"] == "none"


def test_caps_are_server_side_and_zero_where_not_open():
    env = [{"cls": "crypto (2 at gate)", "st": "open", "ceiling": 1000},
           {"cls": "equity (1 at gate)", "st": "not-viable", "ceiling": 1000},
           {"cls": "fx (0 at gate)", "st": "gated", "ceiling": None}]
    caps = pp.caps_from(env, 0.75)
    assert [c["may_use"] for c in caps] == [750, 0, 0]
    assert pp.caps_from(env, None)[0]["may_use"] == 0


def test_project_states_absence_then_carries_the_signed_plan(tmp_path):
    ch = _ledger(tmp_path, [])
    p = pp.project(ch, now=T0)
    assert p["state"] == "none" and p["deposit_gbp_month"] is None
    assert "no plan signed" in p["note"] and p["caps"] == []
    ch2 = _ledger(tmp_path / "b", [_plan("inp-0002")])
    p = pp.project(ch2, now=T0, envelopes=[{"cls": "crypto", "st": "open", "ceiling": 400}],
                   money={"goal": 100_000, "total": 4_000})
    assert p["state"] == "signed" and p["id"] == "inp-0002"
    assert p["caps"] == [{"cls": "crypto", "st": "open", "ceiling": 400, "may_use": 300}]
    assert p["road_months_certain"] == 80
    assert "in force until" in p["note"] and "no allocator" in p["consumers"]


def test_absent_ledger_is_none_not_a_throw(tmp_path):
    p = pp.project(str(tmp_path / "nowhere"), now=T0)
    assert p["state"] == "none"


def test_the_emit_carries_plan_with_declared_sources():
    from adaptive_apex.reporting import l_emitter as e
    assert "plan" in e.SLICE and e.SECTION_SOURCES["plan"] == ["<charter>/state/inputs.jsonl"]
    obj = e.build_l(now=T0)
    assert obj is not None and "plan" in obj
    assert set(obj["plan"]) >= {"state", "caps", "road_months_certain", "note", "refused"}
    assert obj["plan"]["state"] in ("signed", "expired", "revoked", "none")
