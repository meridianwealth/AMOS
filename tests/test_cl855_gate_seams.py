"""F74 / CL-855 (session A6, 2026-11-19): promotion reds with no open row, fixed at the seam.

* mc_cl472_store_name_resolution V5 (live): c8d85acb (F184 / CL-722 P1, this session's own build) wrote
  forward_expectation's verdict store as a tuple splatted into `joinpath`, which the loop-stage parser
  reads as a bare basename: `telemetry.jsonl` was ambiguous between data/forward/ and data/tester/.
  Plant: the base's tuple form reads ambiguous. Twin: the module as it stands names one store.
* mc_f101_sizer_fixed_fee S4: F178 / CL-704 (e184463c) added the g62_ fields to every sizer record.
  The test was fixed in that commit and the gate was not, so S4 read 0 of 2000 equal. The gate itself
  is re-run through release_gates; its source is pinned here to compare only the core fields.
"""
from __future__ import annotations

from pathlib import Path

from adaptive_apex.health import loop_stages as LS

REPO = Path(__file__).resolve().parents[1]
MOD = REPO / "adaptive_apex" / "research" / "forward_expectation.py"
STORES = {"telemetry.jsonl": ["data/forward/telemetry.jsonl", "data/tester/telemetry.jsonl"]}


def _named(tmp_path, src: str):
    q = tmp_path / "forward_expectation.py"
    q.write_text(src, encoding="utf-8")
    return LS.stores_named_by([str(q)], str(tmp_path), STORES)


def test_plant_the_splatted_tuple_reads_an_ambiguous_basename(tmp_path):
    base = ('from pathlib import Path\nVERDICT_STORE = ("data", "tester", "telemetry.jsonl")\n'
            'def f(repo):\n    return Path(repo).joinpath(*VERDICT_STORE)\n')
    named, ambiguous = _named(tmp_path, base)
    assert ambiguous and "data/tester/telemetry.jsonl" not in named


def test_twin_the_verdict_store_resolves_to_the_tester_store_only(tmp_path):
    named, ambiguous = _named(tmp_path, MOD.read_text(encoding="utf-8"))
    assert not [a for a in ambiguous if "telemetry.jsonl" in a]
    assert "data/tester/telemetry.jsonl" in named and "data/forward/telemetry.jsonl" not in named


def test_the_f101_gate_compares_only_the_core_fields_and_admits_no_other_new_key():
    src = (REPO / "scripts" / "mc_f101_sizer_fixed_fee.py").read_text(encoding="utf-8")
    assert 'not k.startswith(("netted_", "g62_"))' in src
    assert 'assert all(k.startswith(("netted_", "g62_")) for k in set(new) - set(was))' in src
