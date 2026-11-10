"""F140 / CL-604 and CL-606: the cross-day reuse switch, and the standing measurement of hidden reds."""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.governance import gate_verdicts as GV


def _split(tmp_path, on):
    rec = Path(tmp_path) / "v.jsonl"
    blobs = {("c1", "scripts/mc_a.py"): b"x=1\n"}
    read_blob = lambda c, g: blobs.get((c, g))                                 # noqa: E731
    signal = lambda t: {"date_flags": []}                                      # noqa: E731
    if not rec.exists():
        GV.write(GV.rows_for({"scripts/mc_a.py": {"verdict": "GREEN", "seconds": 1}}, commit="c1",
                             on="2026-11-01", side="head", read_blob=read_blob, signal=signal), rec)
    _todo, reused = GV.split({"gates": {"scripts/mc_a.py": ["m"]}}, commit="c1", on=on, side="head",
                             read_blob=read_blob, signal=signal, declared=(), rows=GV.read(rec))
    return reused


def test_as_ruled_no_green_crosses_a_day(tmp_path):
    """R-CL604-1, Hussain "yes" (ledger addendum 1113)."""
    assert GV.CROSS_DAY_REUSE is False
    assert "scripts/mc_a.py" not in _split(tmp_path, "2026-11-02")
    assert "scripts/mc_a.py" in _split(tmp_path, "2026-11-01")          # the same day still reads


def test_twin_the_switch_set_back_restores_cross_day_reuse(tmp_path, monkeypatch):
    monkeypatch.setattr(GV, "CROSS_DAY_REUSE", True)
    assert "scripts/mc_a.py" in _split(tmp_path, "2026-11-02")


def test_the_measurement_sees_a_cross_day_hidden_red_and_honours_the_newest_row():
    import importlib.util
    spec = importlib.util.spec_from_file_location("mc_reuse", Path(__file__).resolve().parents[1]
                                                  / "scripts" / "mc_cl604_cl606_reuse.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert m.judge({}, 5000) == []
    assert any(f.startswith("M1") for f in m.judge({}, 10))
