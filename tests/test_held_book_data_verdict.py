"""CL-308 (F03): the held book reads the void list and station 1's defect
verdict. Every plant has a GREEN twin on the same path (R-24): the same
series, healthy. Hermetic: fixtures in tmp_path; the one config file read from
the repo is the ruled check registry, read-only."""
from __future__ import annotations

import datetime
import json
import math
import pathlib
import random
import shutil

import pytest

from adaptive_apex.research import gate_authority
from adaptive_apex.research import held_book as hb
from adaptive_apex.series.seam_repair import Record

REPO = pathlib.Path(__file__).resolve().parents[1]
REG = gate_authority.load(str(REPO))


def _dates(n, start=datetime.date(2001, 1, 1)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += datetime.timedelta(days=1)
    return out


def _walk(n, seed=5):
    rng, p, out = random.Random(seed), 1.0, []
    for _ in range(n):
        p *= math.exp(rng.gauss(0.0, 0.01))
        out.append(p)
    return out


def _series(px):
    return list(zip(_dates(len(px)), px))


def _quantise_prefix(px, k):
    """MXNZAR's shape: the first k bars quoted 1/1000 to four decimals."""
    return [round(v / 1000.0, 4) if i < k else v for i, v in enumerate(px)]


# ---------------------------------------------------------------- member_data

def test_a_clean_series_is_one_segment_byte_identical():
    s = _series(_walk(3000))
    md = hb.member_data("X.US", s, registry=REG)
    assert md.verdict == hb.CLEAN and len(md.segments) == 1
    assert md.segments[0] == s


def test_a_quantised_prefix_is_dropped_and_its_returns_never_reach_the_book():
    px = _walk(3000)
    s = _series(_quantise_prefix(px, 1500))
    md = hb.member_data("X.FOREX", s, registry=REG)
    assert md.verdict == hb.MASKED
    assert {d for d, _ in s[:1500]} <= set(md.drop), "a quantised bar's return kept"
    assert any("quantised" in x for x in md.dropped)
    book, _ = hb.held_book_members(
        [{"strategy_id": "A", "instrument": "X.FOREX"}],
        [{"strategy_id": "A", "family": "buy_and_hold", "params": {}}],
        {"A": (1.0, "")}, series_of=lambda i: s, cost_of=lambda i: 0.0,
        data_of=lambda i, rows: hb.member_data(i, rows, registry=REG))
    (_, rets, _), = book
    assert not any(d in rets for d, _ in s[:1501])


def test_the_twin_of_the_quantised_plant_is_clean():
    s = _series(_walk(3000))          # same walk, not quantised
    assert hb.member_data("X.FOREX", s, registry=REG).verdict == hb.CLEAN


def test_a_unit_step_down_drops_only_the_step_return():
    px = _walk(3000)
    s = _series([v / 1000.0 if i >= 2000 else v for i, v in enumerate(px)])
    md = hb.member_data("X.US", s, registry=REG)
    assert md.verdict == hb.MASKED and len(md.segments) == 1
    assert md.drop == (s[2000][0],)
    book, _ = hb.held_book_members(
        [{"strategy_id": "A", "instrument": "X.US"}],
        [{"strategy_id": "A", "family": "buy_and_hold", "params": {}}],
        {"A": (1.0, "")}, series_of=lambda i: s, cost_of=lambda i: 0.0,
        data_of=lambda i, rows: hb.member_data(i, rows, registry=REG))
    (_, rets, _), = book
    assert min(rets.values()) > -0.5, "the step down entered the returns"


def test_the_step_down_reads_as_a_return_without_the_verdict():
    """The plant's own failure, on the as-read path: the step is a -99.9% day."""
    px = _walk(3000)
    s = _series([v / 1000.0 if i >= 2000 else v for i, v in enumerate(px)])
    book, _ = hb.held_book_members(
        [{"strategy_id": "A", "instrument": "X.US"}],
        [{"strategy_id": "A", "family": "buy_and_hold", "params": {}}],
        {"A": (1.0, "")}, series_of=lambda i: s, cost_of=lambda i: 0.0)
    (_, rets, _), = book
    assert min(rets.values()) < -0.99


def test_a_frozen_window_is_recorded_and_not_split():
    px = _walk(3000)
    for j in range(1000, 1030):
        px[j] = px[1000]
    md = hb.member_data("X.US", _series(px), registry=REG)
    assert md.verdict == hb.CLEAN and len(md.segments) == 1
    assert any("frozen_feed" in x for x in md.recorded)


def test_a_series_quantised_to_its_last_bar_is_refused():
    px = _walk(1200)
    md = hb.member_data("X.FOREX", _series([round(v / 1000.0, 4) for v in px]),
                        registry=REG)
    assert md.verdict == hb.REFUSED and not md.segments


def test_a_seam_a_dated_record_explains_keeps_the_whole_history():
    px = _walk(3000)
    s = _series([v / 100.0 if i < 1500 else v for i, v in enumerate(px)])
    rec = Record("X.US", s[1500][0], s[1500][0], 100.0, "redenomination",
                 "planted", "E")
    md = hb.member_data("X.US", s, registry=REG, records=[rec])
    assert md.verdict == hb.REPAIRED and len(md.segments) == 1
    assert len(md.segments[0]) == len(s)


# ---------------------------------------------------------------- the void

def test_a_voided_member_is_excluded_with_its_ruling_and_its_twin_is_kept():
    s = _series(_walk(800))
    reg = [{"strategy_id": "V", "instrument": "X.US"},
           {"strategy_id": "K", "instrument": "X.US"}]
    frozen = [{"strategy_id": k, "family": "buy_and_hold", "params": {}}
              for k in ("V", "K")]
    book, excl = hb.held_book_members(
        reg, frozen, {"V": (2.0, ""), "K": (1.0, "")},
        series_of=lambda i: s, cost_of=lambda i: 0.0,
        voided={"V": "listed in config/void_evidence.yaml"})
    assert [m[0] for m in book] == ["K"]
    assert excl["V"].startswith("VOID by ruling")


# ---------------------------------------------------------------- end to end

def _estate(tmp_path, void_ids):
    (tmp_path / "config").mkdir()
    for f in ("data_gate_checks.yaml", "outlier_policy.yaml",
              "series_records.yaml"):
        shutil.copy(REPO / "config" / f, tmp_path / "config" / f)
    (tmp_path / "config" / "void_evidence.yaml").write_text(
        "voided:\n  - strategy_ids: [" + ", ".join(void_ids) + "]\n"
        "    ruled_on: '2026-10-09'\n    ruling: planted\n", encoding="utf-8")
    t = tmp_path / "data" / "tester"
    t.mkdir(parents=True)
    cache = tmp_path / "data" / "cache"
    cache.mkdir()
    px = _walk(2600, seed=9)
    good = _series(px)
    bad = _series(_quantise_prefix(px, 1300))
    for stem, rows in (("GOOD_US", good), ("BAD_US", bad)):
        (cache / f"{stem}_daily.csv").write_text(
            "date,value\n" + "".join(f"{d},{v}\n" for d, v in rows),
            encoding="utf-8")
    regs = [{"strategy_id": "G", "instrument": "GOOD.US"},
            {"strategy_id": "B", "instrument": "BAD.US"},
            {"strategy_id": "V", "instrument": "GOOD.US"}]
    (t / "registry.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in regs), encoding="utf-8")
    (t / "t0_frozen.jsonl").write_text("".join(
        json.dumps({"strategy_id": r["strategy_id"], "family": "buy_and_hold",
                    "params": {}}) + "\n" for r in regs), encoding="utf-8")
    (t / "telemetry.jsonl").write_text("".join(
        json.dumps({"shape": "period", "strategy_id": r["strategy_id"],
                    "period_end": "2026-10-01", "running_score": 1.0}) + "\n"
        for r in regs), encoding="utf-8")
    return bad


def test_load_held_book_applies_the_void_and_the_verdict(tmp_path):
    bad = _estate(tmp_path, ["V"])
    book, report = hb.load_held_book(tmp_path)
    ids = {m[0] for m in book}
    assert ids == {"G", "B"}, report["excluded"]
    assert report["voided"] == ["V"]
    assert report["data"]["B"]["verdict"] == hb.MASKED
    assert report["data"]["G"]["verdict"] == hb.CLEAN
    rets_b = dict(next(m for m in book if m[0] == "B")[1])
    assert not any(d in rets_b for d, _ in bad[:1301])


def test_the_as_read_policy_restores_the_old_reading_except_the_void(tmp_path, monkeypatch):
    bad = _estate(tmp_path, ["V"])
    monkeypatch.setattr(hb, "DATA_POLICY", "as_read")
    book, report = hb.load_held_book(tmp_path)
    assert {m[0] for m in book} == {"G", "B"}       # the void is a ruling
    assert report["data"] == {}
    rets_b = dict(next(m for m in book if m[0] == "B")[1])
    assert any(d in rets_b for d, _ in bad[:1300])


def test_an_unknown_policy_refuses(tmp_path, monkeypatch):
    _estate(tmp_path, ["V"])
    monkeypatch.setattr(hb, "DATA_POLICY", "cut")
    with pytest.raises(ValueError):
        hb.load_held_book(tmp_path)


def test_the_refuted_split_design_is_still_reachable_as_the_gates_plant(monkeypatch):
    """v2's design (restart the rule at a seam) is the gate's --plant-split;
    the switch must still produce it, or the plant would fire on nothing."""
    px = _walk(3000)
    s = _series([v / 1000.0 if i >= 2000 else v for i, v in enumerate(px)])
    monkeypatch.setattr(hb, "SEAM_ACTION", "split")
    md = hb.member_data("X.US", s, registry=REG)
    assert len(md.segments) == 2 and md.drop == ()
