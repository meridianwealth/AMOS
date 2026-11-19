"""F03 / CL-846: every reader of the screening register folds it ONE way.

The row (vault open-items.md, CL-846): *"The two readers of the screening
register disagree on WHICH ratification wins once an instrument has two:
`research/screening_stage.read_register` keeps the LATEST ...,
`compliance/instrument_screening._read` keeps the FIRST"*. A third copy,
`scripts/build_authority_dossiers.py`, kept the latest too.

RED plants (fail on the code before the build): a quarantine then its lifting,
and the reverse; a hard stop's NUL tail under the register owner's reader.
GREEN twins (pass before and after): one ratification over a screen, and a
screen row after a ratification, read the same by every reader.
"""

from __future__ import annotations

import json

import pytest

from adaptive_apex.compliance import instrument_screening as ins
from adaptive_apex.research import screening_stage as ss


def _write(path, rows, tail: bytes = b""):
    with open(path, "wb") as fh:
        for r in rows:
            fh.write((json.dumps(r) + "\n").encode("utf-8"))
        fh.write(tail)


def _screen(inst, verdict):
    return {"instrument": inst, "verdict": verdict, "basis": "screen",
            "screened_on": "2026-08-28", "equivalent": None}


def _ratify(inst, verdict, on):
    return {"instrument": inst, "verdict": verdict, "basis": f"ruling {on}",
            "screened_on": on, "equivalent": None, "kind": "ratification"}


def _every_reader(path):
    """What each reader of the register says, per instrument."""
    a = {k: v["verdict"] for k, v in ins._read(path).items()}
    b = {k: v["verdict"] for k, v in ss.read_register(str(path)).items()}
    return a, b


# ---- RED plants -----------------------------------------------------------

def test_a_lifted_quarantine_reads_pass_in_every_reader(tmp_path):
    p = tmp_path / "screening_register.jsonl"
    _write(p, [_screen("DE.US", "PASS"),
               _ratify("DE.US", "NEEDS_LOOKTHROUGH", "2026-11-19"),
               _ratify("DE.US", "PASS", "2026-12-01")])
    a, b = _every_reader(p)
    assert a["DE.US"] == b["DE.US"] == "PASS"
    assert "DE.US" in ins.passed(p)


def test_a_quarantine_after_a_pass_ruling_holds_in_every_reader(tmp_path):
    p = tmp_path / "screening_register.jsonl"
    _write(p, [_screen("HON.US", "NEEDS_LOOKTHROUGH"),
               _ratify("HON.US", "PASS", "2026-10-01"),
               _ratify("HON.US", "NEEDS_LOOKTHROUGH", "2026-11-19")])
    a, b = _every_reader(p)
    assert a["HON.US"] == b["HON.US"] == "NEEDS_LOOKTHROUGH"
    assert "HON.US" not in ins.passed(p)
    # and screen() returns the standing verdict without re-asking
    v = ins.screen(p, "HON.US", screened_on="2026-12-02")
    assert v.verdict == "NEEDS_LOOKTHROUGH"
    assert len(p.read_text(encoding="utf-8").splitlines()) == 3


def test_the_owner_reads_past_a_hard_stops_nul_tail(tmp_path):
    p = tmp_path / "screening_register.jsonl"
    _write(p, [_screen("IEF", "FAIL")], tail=b"\x00" * 64)
    a, b = _every_reader(p)
    assert a == b == {"IEF": "FAIL"}


# ---- GREEN twins ----------------------------------------------------------

def test_one_ratification_over_a_screen_reads_the_same_everywhere(tmp_path):
    p = tmp_path / "screening_register.jsonl"
    _write(p, [_screen("EURUSD.FOREX", "FAIL"),
               _ratify("EURUSD.FOREX", "PASS", "2026-08-30"),
               _screen("SPY", "FAIL")])
    a, b = _every_reader(p)
    assert a == b == {"EURUSD.FOREX": "PASS", "SPY": "FAIL"}


def test_a_screen_after_a_ratification_never_overrides_it(tmp_path):
    p = tmp_path / "screening_register.jsonl"
    _write(p, [_ratify("SGLN", "PASS", "2026-08-30"),
               _screen("SGLN", "FAIL"),
               _screen("SGLN", "NEEDS_LOOKTHROUGH")])
    a, b = _every_reader(p)
    assert a == b == {"SGLN": "PASS"}


# ---- the mechanism, beyond the check (R3) ----------------------------------

def test_an_unparsable_row_raises_rather_than_dropping_a_verdict(tmp_path):
    """A dropped FAIL row would let the instrument fall through to its universe
    string: the shared reader refuses instead of skipping."""
    p = tmp_path / "screening_register.jsonl"
    p.write_bytes(b'{"instrument": "TLT", "verdict": "FAIL"\n'
                  + (json.dumps(_screen("IEF", "FAIL")) + "\n").encode())
    with pytest.raises(ValueError):
        ss.read_register(str(p))
    with pytest.raises(ValueError):
        ins._read(p)


def test_the_dossier_script_holds_no_fold_of_its_own():
    import pathlib
    src = (pathlib.Path(__file__).resolve().parents[1] / "scripts"
           / "build_authority_dossiers.py").read_text(encoding="utf-8")
    assert "standing(REG)" in src
    assert 'r.get("kind") == "ratification"' not in src
