"""F345 / CL-1619 — the weekly paired timing print in `adaptive_apex/health/plant_weekly.py`.

R-CL774-1 (a), Ra-1 (RATIFIED, ledger addendum 1542): the timing permutation is NOT the leak gate's
criterion; it is "recorded on the plant pairs weekly, beside the g2 level" — the pairs whose leaked p
is lower, the shift in sd, and the 0.05 counts each side; `HC.plants.leak`'s state is still decided by
the g2 level alone. Addendum 1559 LEFTOVERS: "LIMIT — weekly timing print unbuilt". Every RED plant here
fails on the tree before the build (the tally carries no timing, the receipt prints none); each GREEN twin
holds the state the g2 level alone decides.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from adaptive_apex.health import plant_weekly as pw

REPO = Path(__file__).resolve().parents[1]
FIXTURE = REPO / "research" / "R-CL774-gate" / "plant_timing_20261108.jsonl"


def _fixture_rows():
    return [json.loads(l) for l in FIXTURE.read_text(encoding="utf-8").splitlines() if l.strip()]


def _seal(root: Path, seed: int, rows):
    root.mkdir(parents=True, exist_ok=True)
    syms = sorted({r["symbol"] for r in rows})
    truth = {s: {"class": "NULL", "params": {}, "symbol": s} for s in syms}
    tj = json.dumps(truth, indent=2, sort_keys=True)
    (root / f"truth_{seed}.json").write_text(tj, encoding="utf-8")
    (root / f"manifest_{seed}.json").write_text(json.dumps(
        {"seed": seed, "symbols": syms, "truth_sha256": hashlib.sha256(tj.encode("utf-8")).hexdigest()}),
        encoding="utf-8")
    with open(root / f"verdicts_{seed}.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r) + "\n")


def _timing(p):
    return {"state": "MEASURED", "p_value": p, "permutations": 1000}


def _row(sym, trap, g2, p=None, cand=None, state="MEASURED"):
    r = {"symbol": sym, "family": "f", "trap": trap, "final": False, "g2": g2,
         "candidate": cand or {"N": 20 if trap == "none" else 40},
         "g1_doors": {"d1": "PASSED", "d2": "FAILED"}}
    if p is not None:
        r["timing_dev"] = dict(_timing(p), state=state)
    return r


def _leak_receipt(root: Path, seed: int):
    rs = {r.question_id: r for r in pw.receipts_from_tally("2026-12-25", pw.tally(seed, str(root)))}
    return rs["HC.plants.leak"]


# ---------------------------------------------------------------- the reading, one copy
def test_red_the_tally_carries_the_paired_timing_reading_and_reproduces_step_one(tmp_path):
    """RED on HEAD: `tally` carried no timing at all. Section 4.5's own check, through the weekly path:
    66 of 82, -0.634 sd, 31 leaked against 10 honest at 0.05."""
    rows = _fixture_rows()
    _seal(tmp_path, 20261108, rows)
    t = pw.tally(20261108, str(tmp_path))
    lt = t["leak_timing"]
    assert lt["pairs_candidate_differs"] == 82 and lt["measured_pairs"] == 82
    assert lt["dev"]["leak_p_lower"] == 66
    assert lt["dev"]["shift_in_sd"] == -0.634
    assert (lt["dev"]["below_005_honest"], lt["dev"]["below_005_leak"]) == (10, 31)
    assert lt["role"].startswith("RECORDED")


def test_red_the_script_and_the_weekly_read_share_one_function():
    """RED on HEAD: the reading lived only in `scripts/plant_strategies.py`, which the weekly read never
    calls. One copy: the script's name is the library's function."""
    import scripts.plant_strategies as ps
    assert ps.paired_timing is pw.paired_timing


def test_green_twin_the_script_name_still_reproduces_step_one():
    import scripts.plant_strategies as ps
    t = ps.paired_timing(_fixture_rows())
    assert (t["pairs_candidate_differs"], t["dev"]["leak_p_lower"], t["dev"]["shift_in_sd"]) == (82, 66, -0.634)


# ---------------------------------------------------------------- the print
def test_red_the_leak_receipt_prints_the_paired_timing_beside_the_g2_level(tmp_path):
    rows = _fixture_rows()
    _seal(tmp_path, 20261108, rows)
    d = _leak_receipt(tmp_path, 20261108).detail
    assert "paired timing" in d
    assert "leaked p lower on 66/82" in d and "-0.634 sd" in d
    assert "below 0.05: honest 10, leak 31" in d
    assert "decides nothing" in d
    # the g2 level's own text is still there, first
    assert d.index("pass-rate shift") < d.index("paired timing")


def test_green_twin_the_state_is_decided_by_the_g2_level_alone(tmp_path):
    """The same pairs with and without a timing block read the same outcome: timing moves no state."""
    lifted = [_row(s, "none", 0.1, p=0.9) for s in ("P-A", "P-B", "P-C")] + \
             [_row(s, "leak", 0.9, p=0.01) for s in ("P-A", "P-B", "P-C")]
    bare = [{k: v for k, v in r.items() if k != "timing_dev"} for r in lifted]
    _seal(tmp_path / "t", 1, lifted)
    _seal(tmp_path / "b", 1, bare)
    a, b = _leak_receipt(tmp_path / "t", 1), _leak_receipt(tmp_path / "b", 1)
    assert a.outcome == b.outcome == "AMBER"
    flat = [_row(s, "none", 0.5, p=0.9) for s in ("P-A", "P-B", "P-C")] + \
           [_row(s, "leak", 0.1, p=0.001) for s in ("P-A", "P-B", "P-C")]
    _seal(tmp_path / "f", 2, flat)
    r = _leak_receipt(tmp_path / "f", 2)
    assert r.outcome == "GREEN"            # every leaked p is lower, and the state is still the g2 level's
    assert "leaked p lower on 3/3" in r.detail


def test_red_a_seed_whose_rows_carry_no_timing_reads_unmeasured_never_a_zero(tmp_path):
    """The eight live seeds before 2026-12-13 carry no `timing_dev`: that is the ABSENCE of a reading,
    and the print must say so rather than read 0 of 0 as a measurement."""
    rows = [_row("P-A", "none", 0.1), _row("P-A", "leak", 0.9)]
    _seal(tmp_path, 3, rows)
    d = _leak_receipt(tmp_path, 3).detail
    assert "paired timing UNMEASURED" in d
    assert "leaked p lower on 0/" not in d


def test_red_pairs_whose_timing_was_not_measured_are_named(tmp_path):
    rows = [_row("P-A", "none", 0.1, p=0.5), _row("P-A", "leak", 0.9, p=0.2),
            _row("P-B", "none", 0.1, p=0.5), _row("P-B", "leak", 0.9, p=0.2, state="CANNOT_EVALUATE")]
    _seal(tmp_path, 4, rows)
    t = pw.tally(4, str(tmp_path))
    assert t["leak_timing"]["measured_pairs"] == 1 and t["leak_timing"]["pairs_candidate_differs"] == 2
    d = _leak_receipt(tmp_path, 4).detail
    assert "1 of 2 differing pairs measured" in d


def test_red_a_turned_sign_is_named_against_the_seed_it_was_measured_on(tmp_path):
    """Ra-1 rests on the sign (the leak shows MORE timing skill on the real judge). A week the sign
    turns is named in words; it still moves no state."""
    rows = []
    for s in ("P-A", "P-B", "P-C"):
        rows += [_row(s, "none", 0.5, p=0.01), _row(s, "leak", 0.5, p=0.9)]
    _seal(tmp_path, 5, rows)
    r = _leak_receipt(tmp_path, 5)
    assert "leaked p lower on 0/3" in r.detail
    assert "SIGN TURNED" in r.detail and "20261108" in r.detail
    assert r.outcome == "GREEN"


def test_green_twin_the_measured_sign_is_named_as_holding(tmp_path):
    rows = _fixture_rows()
    _seal(tmp_path, 20261108, rows)
    d = _leak_receipt(tmp_path, 20261108).detail
    assert "SIGN TURNED" not in d and "the sign R-CL774-1 rests on holds" in d


def test_green_twin_raised_rows_are_left_out_of_the_timing_pairs(tmp_path):
    rows = [_row("P-A", "none", 0.1, p=0.5), _row("P-A", "leak", 0.9, p=0.2),
            {"symbol": "P-B", "family": "f", "trap": "leak", "final": False,
             "judgement": "RAISED ValueError: x", "candidate": {"N": 1}}]
    _seal(tmp_path, 6, rows)
    assert pw.tally(6, str(tmp_path))["leak_timing"]["pairs_candidate_differs"] == 1
