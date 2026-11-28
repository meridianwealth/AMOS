"""F116 / CL-405 — the receipt chain's next append, read without executing it,
and the alert that tells somebody when it would be refused.

The worlds are `scripts/mc_cl405_receipt_chain_watch.py`'s; these pin the
cases by name, and the one a world cannot draw cheaply (a lock held past the
writers' timeout)."""
from __future__ import annotations

import os
import threading

import pytest

from adaptive_apex.alerts import rules
from adaptive_apex.reporting import receipts as R


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A live-like chain under tmp_path with its anchor beside it (policy heal)."""
    anchor = str(tmp_path / "_anchor")
    snap = {"rows": None}
    monkeypatch.setattr(R, "HEAL_POLICY", "heal")
    monkeypatch.setattr(R, "anchor_dir", lambda p: anchor)
    monkeypatch.setattr(R, "_snapshot_rows", lambda p: snap["rows"])
    root = str(tmp_path)
    return {"root": root, "chain": R.chain_path(root), "anchor": anchor,
            "mirror": os.path.join(anchor, R.MIRROR), "snap": snap}


def _fill(w, n):
    for i in range(n):
        R.append(w["chain"], t=f"d{i}", kind="fill", event={"fill_id": f"F{i}"})


def _put(path, data):
    with open(path, "wb") as fh:
        fh.write(data)


def _get(path):
    with open(path, "rb") as fh:
        return fh.read()


def _files(base):
    out = {}
    for dp, _d, fns in os.walk(base):
        for fn in fns:
            out[os.path.join(dp, fn)] = _get(os.path.join(dp, fn))
    return out


def test_an_absent_chain_is_ready_and_nothing_is_created(world):
    r = R.append_readiness(world["chain"])
    assert r["ready"] and r["cause"] is None
    assert not os.path.exists(os.path.dirname(world["chain"]))


def test_a_valid_chain_is_ready(world):
    _fill(world, 4)
    r = R.append_readiness(world["chain"])
    assert r["ready"] and r["rows"] == 4 and r["anchor"] == R.SAME


def test_a_VALID_chain_that_DIVERGED_refuses_and_is_read_as_refusing(world):
    _fill(world, 5)
    rows = _get(world["chain"]).split(b"\n")
    _put(world["chain"], b"\n".join(rows[:2]) + b"\n")
    saved = R.HEAL_POLICY
    R.HEAL_POLICY = "off"
    try:
        R._append_locked(world["chain"], t="x", kind="run", event={"run_id": "FOREIGN"})
    finally:
        R.HEAL_POLICY = saved
    assert R.verify(world["chain"])["posture"] == R.VALID      # the posture word says healthy
    r = R.append_readiness(world["chain"])
    assert not r["ready"] and r["cause"] == R.DIVERGED
    with pytest.raises(ValueError, match="DIVERGED"):
        R.append(world["chain"], t="p", kind="probe", event={})


def test_a_TORN_chain_the_mirror_completes_is_ready_and_the_append_heals_it(world):
    _fill(world, 3)
    data = _get(world["chain"])
    _put(world["chain"], data[:-7])
    assert R.verify(world["chain"])["posture"] == R.TORN       # the posture word says broken
    r = R.append_readiness(world["chain"])
    assert r["ready"] and r["heal_pending"] and r["anchor"] == R.HEALED
    R.append(world["chain"], t="p", kind="probe", event={})
    assert R.verify(world["chain"])["posture"] == R.VALID


def test_a_TORN_chain_with_no_mirror_refuses(world):
    _fill(world, 3)
    os.remove(world["mirror"])
    _put(world["chain"], _get(world["chain"])[:-7])
    r = R.append_readiness(world["chain"])
    assert not r["ready"] and r["cause"] == R.TORN


def test_no_mirror_below_the_evidence_snapshot_refuses_as_BEHIND(world):
    _fill(world, 3)
    os.remove(world["mirror"])
    world["snap"]["rows"] = 9
    r = R.append_readiness(world["chain"])
    assert not r["ready"] and r["cause"] == R.BEHIND
    with pytest.raises(ValueError, match="evidence snapshot"):
        R.append(world["chain"], t="p", kind="probe", event={})


def test_an_undecodable_chain_refuses_as_UNDECODABLE(world):
    _fill(world, 2)
    os.remove(world["mirror"])
    data = _get(world["chain"])
    _put(world["chain"], data[:20] + b"\xff" + data[20:])
    r = R.append_readiness(world["chain"])
    assert not r["ready"] and r["cause"] == R.UNDECODABLE
    with pytest.raises(ValueError):
        R.append(world["chain"], t="p", kind="probe", event={})


def test_a_lock_held_past_the_timeout_reads_LOCKED(world):
    _fill(world, 1)
    held, release = threading.Event(), threading.Event()

    def holder():
        with R.pair_lock(world["chain"]):
            held.set()
            release.wait(10)

    t = threading.Thread(target=holder)
    t.start()
    try:
        assert held.wait(5)
        r = R.append_readiness(world["chain"], timeout=0.2)
        assert not r["ready"] and r["cause"] == R.LOCKED
    finally:
        release.set()
        t.join()
    assert R.append_readiness(world["chain"])["ready"]


def test_readiness_writes_nothing_even_where_the_append_would_heal(world):
    _fill(world, 4)
    _put(world["chain"], _get(world["chain"])[:-10])
    lock = world["chain"] + ".rwlock"
    os.remove(lock)
    before = _files(world["root"])
    R.append_readiness(world["chain"])
    assert _files(world["root"]) == before                     # no heal, no event, no lock file


def test_verify_bytes_agrees_with_verify_on_crlf_and_lf(world):
    _fill(world, 3)
    for data in (_get(world["chain"]), _get(world["chain"]).replace(b"\n", b"\r\n")):
        _put(world["chain"], data)
        assert R.verify_bytes(data) == R.verify(world["chain"])


def test_the_sync_still_refuses_and_heals_as_before(world):
    _fill(world, 4)
    _put(world["chain"], b"\n".join(_get(world["chain"]).split(b"\n")[:2]) + b"\n")
    with R.pair_lock(world["chain"]):
        assert R._sync_anchor(world["chain"], t="x") == R.HEALED
    assert _get(world["chain"]) == _get(world["mirror"])


# ------------------------------------------------------------ the alert rule
def test_the_rule_is_silent_while_ready(world):
    _fill(world, 2)
    assert rules.receipt_chain(world["root"]) == ([], [])


def test_the_rule_pages_P1_once_per_condition_and_names_the_act(world):
    _fill(world, 3)
    os.remove(world["mirror"])
    _put(world["chain"], _get(world["chain"])[:-7])
    c1, d1 = rules.receipt_chain(world["root"])
    c2, _ = rules.receipt_chain(world["root"])
    assert d1 == [] and len(c1) == 1 and c1[0].tier == rules.P1
    assert c1[0].key == c2[0].key and c1[0].key.startswith("receipt_chain:TORN:")
    assert any("cut it at the last newline" in ln for ln in c1[0].lines)
    _put(world["chain"], _get(world["chain"])[:-3])            # a different breakage
    c3, _ = rules.receipt_chain(world["root"])
    assert c3[0].key != c1[0].key


def test_an_unreadable_chain_is_a_diagnostic_never_silence(world):
    def boom(path, **kw):
        raise OSError("denied")
    c, d = rules.receipt_chain(world["root"], reader=boom)
    assert c == [] and d and "receipt chain unreadable" in d[0]


def test_every_refusal_cause_has_an_operator_act():
    for cause in (R.TAMPERED, R.TORN, R.UNDECODABLE, R.DIVERGED, R.BEHIND, R.LOCKED):
        assert cause in rules.RECEIPT_CHAIN_ACT


def test_evaluate_carries_the_rule(world, monkeypatch):
    sentinel = rules.Candidate(rules.P1, "receipt_chain:X:y", "X", "t", ("l",), "s", 50)
    monkeypatch.setattr(rules, "receipt_chain", lambda root: ([sentinel], []))
    cands, _ = rules.evaluate(world["root"], now=0.0, day="2026-10-28")
    assert sentinel in cands


def test_the_digest_says_the_chain_s_word(world):
    _fill(world, 2)
    lines, _ = rules.digest(world["root"], day="2026-10-28")
    assert any(ln.startswith("receipt chain: READY, 2 rows") for ln in lines)
