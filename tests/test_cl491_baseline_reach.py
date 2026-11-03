"""CL-491 (F10 LOOP-COST-INPUT): a refusal that reaches no person.

The notifier's first run (2026-10-03) recorded nine standing P1 conditions as
`baseline`, and the queue held a baseline for as long as it stood: addendum
550's own honest limit (c), "will NEVER be sent". On 2026-11-03 seven still
stood: an OPEN money-path work order, a fix-class-I task, and the T2 refusals
of five creation passes judged before the F10 fold, which wrote no
registration need. The registration-needs list naming all five, with the act,
was read only by an alert rule that pages creation-pass needs.

Built: the shelf is time-limited (24 h, the stale-alarm threshold), releases
are placed oldest first inside a flood budget (fewer than 10 sends in 10
minutes, IEC 62682 / EEMUA 191), quiet hours and any ack or mute are honoured,
and the digest names every condition still shelved and every registration
need. Research note `research/R-CL456-CL491-drift-and-reach.md`.

Every store is synthetic (tmp_path), so the file is hermetic.
"""
import json
import os

from adaptive_apex.alerts import outbox as ob
from adaptive_apex.alerts import queue, rules
from adaptive_apex.alerts.rules import Candidate

DAY = "2026-11-03"
NOW = 1_793_700_000.0          # a fixed epoch; nothing here reads the clock
H = 3600.0


def _cand(tier, key, title="T"):
    return Candidate(tier, key, key, title, ("line",), "src", 50)


def _shelve(root, keys, at):
    for k in keys:
        ob.append(root, {"kind": "baseline", "at": at, "day": "2026-10-03",
                         "key": k, "tier": "P1", "reason": "pre-dated the notifier"})


def _plan(root, cands, *, now=NOW, hour=12):
    return queue.plan(cands, ob.fold(ob.read(root)), now=now, hour=hour, day=DAY,
                      first_run=False)


# ─────────────────────────────────────────────── the shelf is time-limited

def test_twin_a_baseline_inside_its_shelf_is_held(tmp_path):
    root = str(tmp_path)
    _shelve(root, ["t2:S-1:REFUSED"], NOW - 23 * H)
    d = _plan(root, [_cand("P1", "t2:S-1:REFUSED")])[0]
    assert d.kind == "hold" and d.reason == "baseline"


def test_plant_a_baseline_standing_past_24h_is_released_as_a_first_send(tmp_path):
    """THE REACH PLANT. Before CL-491 this read `hold` for ever."""
    root = str(tmp_path)
    _shelve(root, ["t2:S-1:REFUSED"], NOW - 31 * 24 * H)
    d = _plan(root, [_cand("P1", "t2:S-1:REFUSED")])[0]
    assert d.kind == "send" and d.count == 1 and not d.silent
    assert "standing since the notifier's first run" in d.candidate.lines[-1]
    assert "CL-491" in d.reason


def test_a_released_baseline_then_follows_the_ordinary_p1_rules(tmp_path):
    root = str(tmp_path)
    _shelve(root, ["WO-1"], NOW - 31 * 24 * H)
    ob.append(root, {"kind": "sent", "at": NOW, "day": DAY, "key": "WO-1", "tier": "P1"})
    c = [_cand("P1", "WO-1")]
    assert _plan(root, c, now=NOW + 600)[0].kind == "hold"
    assert _plan(root, c, now=NOW + 24 * H + 1)[0].kind == "repeat"


def test_plant_a_release_inside_quiet_hours_is_deferred(tmp_path):
    root = str(tmp_path)
    _shelve(root, ["WO-1"], NOW - 48 * H)
    d = _plan(root, [_cand("P1", "WO-1")], hour=2)[0]
    assert d.kind == "defer"


def test_an_acknowledged_or_muted_baseline_is_not_released(tmp_path):
    root = str(tmp_path)
    _shelve(root, ["A", "M"], NOW - 48 * H)
    ob.append(root, {"kind": "ack", "at": NOW - 10, "day": DAY, "key": "A", "tier": "P1"})
    ob.append(root, {"kind": "mute", "at": NOW - 10, "day": DAY, "key": "M", "tier": "P1",
                     "muted_until": queue.mute_until(NOW - 10, "7d")})
    kinds = {d.key: d.kind for d in _plan(root, [_cand("P1", "A"), _cand("P1", "M")])}
    assert kinds == {"A": "skip_acked", "M": "skip_muted"}


def test_plant_a_baseline_that_cleared_is_never_released(tmp_path):
    root = str(tmp_path)
    _shelve(root, ["gone"], NOW - 48 * H)
    decs = _plan(root, [_cand("P1", "other")])
    assert all(d.key != "gone" for d in decs)


# ─────────────────────────────────────────────── the flood budget

def test_plant_a_large_shelf_is_released_inside_the_flood_budget_oldest_first(tmp_path):
    """THE FLOOD PLANT. 30 shelved conditions expire together: at most
    RELEASE_MAX go in this poll, the oldest first; the rest wait."""
    root = str(tmp_path)
    keys = [f"K{i:02d}" for i in range(30)]
    for i, k in enumerate(keys):
        _shelve(root, [k], NOW - 48 * H - i)          # K29 is the oldest
    decs = {d.key: d for d in _plan(root, [_cand("P1", k) for k in keys])}
    sent = sorted(k for k, d in decs.items() if d.kind == "send")
    assert len(sent) == queue.RELEASE_MAX
    assert sent == sorted(keys[-queue.RELEASE_MAX:])
    held = [d for d in decs.values() if d.kind == "hold"]
    assert len(held) == 30 - queue.RELEASE_MAX
    assert all("flood budget" in d.reason for d in held)


def test_the_budget_counts_sends_already_in_the_window(tmp_path):
    root = str(tmp_path)
    for i in range(7):
        ob.append(root, {"kind": "sent", "at": NOW - 60, "day": DAY, "key": f"X{i}", "tier": "P1"})
    _shelve(root, ["B1", "B2", "B3", "B4"], NOW - 48 * H)
    decs = _plan(root, [_cand("P1", k) for k in ("B1", "B2", "B3", "B4")])
    assert sum(1 for d in decs if d.kind == "send") == queue.RELEASE_MAX - 7


def test_the_budget_counts_sends_decided_in_the_same_plan(tmp_path):
    root = str(tmp_path)
    _shelve(root, ["B1", "B2"], NOW - 48 * H)
    fresh = [_cand("P1", f"N{i}") for i in range(queue.RELEASE_MAX)]
    decs = _plan(root, fresh + [_cand("P1", "B1"), _cand("P1", "B2")])
    kinds = {d.key: d.kind for d in decs}
    assert all(kinds[f"N{i}"] == "send" for i in range(queue.RELEASE_MAX))
    assert kinds["B1"] == kinds["B2"] == "hold"


def test_the_first_run_rule_is_unchanged(tmp_path):
    decs = queue.plan([_cand("P0", "daemon:x"), _cand("P1", "WO-1")], {}, now=NOW,
                      hour=12, day=DAY, first_run=True)
    assert {d.key: d.kind for d in decs} == {"daemon:x": "send", "WO-1": "baseline"}


def test_dispatch_records_the_release_as_an_ordinary_sent_row(tmp_path):
    root = str(tmp_path)
    _shelve(root, ["WO-1"], NOW - 48 * H)

    class Sender:
        def send(self, text, silent=False, buttons=None):
            self.text = text
            return {"ok": True, "message_id": 1}

    s = Sender()
    decs = _plan(root, [_cand("P1", "WO-1")])
    queue.dispatch(decs, root=root, sender=s, render=lambda d: " | ".join(d.candidate.lines),
                   now=NOW, day=DAY, sleep=lambda x: None)
    st = ob.fold(ob.read(root))["WO-1"]
    assert st.sends == 1 and st.open and "CL-491" in s.text


# ─────────────────────────────────────────────── the digest names both lists

def _estate(root):
    os.makedirs(os.path.join(root, "data", "tester"), exist_ok=True)
    os.makedirs(os.path.join(root, "data", "loop_state"), exist_ok=True)
    with open(os.path.join(root, "data", "tester", "t2_status.json"), "w", encoding="utf-8") as fh:
        json.dump({"as_of": DAY, "status": {
            "S-BG-1": {"state": "REFUSED",
                       "why": "cost dial ABSENT: no cost schedule for 'ZZZ1.US' on any venue"},
            "S-2": {"state": "HOLDING_AT_T1", "why": ""}}}, fh)


def test_the_digest_names_the_shelf_and_the_registration_needs(tmp_path):
    root = str(tmp_path); _estate(root)
    _shelve(root, ["t2:S-BG-1:REFUSED"], NOW - 2 * H)
    lines, _ = rules.digest(root, day=DAY, candidates=[_cand("P1", "t2:S-BG-1:REFUSED")])
    shelf = [l for l in lines if l.startswith("shelved since")]
    needs = [l for l in lines if l.startswith("cost registration needs")]
    assert shelf and "t2:S-BG-1:REFUSED" in shelf[0]
    assert needs and "ZZZ1.US (S-BG-1)" in needs[0] and "ruling" in needs[0]


def test_twin_an_empty_shelf_and_no_needs_add_no_line(tmp_path):
    root = str(tmp_path); _estate(root)
    with open(os.path.join(root, "data", "tester", "t2_status.json"), "w", encoding="utf-8") as fh:
        json.dump({"as_of": DAY, "status": {}}, fh)
    lines, _ = rules.digest(root, day=DAY, candidates=[])
    assert not [l for l in lines if l.startswith(("shelved since", "cost registration needs"))]


def test_a_shelved_key_no_longer_on_the_record_is_not_named(tmp_path):
    root = str(tmp_path); _estate(root)
    _shelve(root, ["gone"], NOW - 2 * H)
    lines, _ = rules.digest(root, day=DAY, candidates=[])
    assert not [l for l in lines if l.startswith("shelved since")]
