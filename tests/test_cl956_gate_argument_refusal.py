"""F118 / CL-956: a gate that refuses on its OWN ARGUMENTS reads NEEDS_ARGS at the release gate, never RED.

The defect (open-items.md CL-956): `release_gates.read_run` read an exit 2 as NEEDS_ARGS only when its tail carried
argparse's "usage:" (CL-543). Five CL-697 basket gates check `--prereg` after parsing, print a REFUSED line and
exit 2, so every promotion read them RED: 74 reds over 15 promotion runs, 2026-11-18 to 2026-12-04
(`data/governance/promotion_runs/*.log`, measured in `research/R-CL956-gate-argument-refusal.md`).

The mechanism: `signal_of` reads, statically, the branches of `main` whose condition reads only the parsed
arguments (and module constants) and that print a message and return 2; `read_run` reads an exit 2 as NEEDS_ARGS
only when a line of its tail IS one of those messages. A refusal on anything the run COMPUTED (a pre-registration
hash, a blob pin, a missing store, a construction check) stays a failing RED, as CL-997 requires.

Plants read RED on d14956c1 (no `arg_refusals` on the signal; `read_run` takes no refusals); twins hold either way.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.governance import release_gates as RG

ROOT = Path(__file__).resolve().parents[1]
BASKET = ("scripts/mc_cl697_basket_r_legs.py", "scripts/mc_cl697_basket_selection.py",
          "scripts/mc_cl697_basket_selection_b3.py", "scripts/mc_cl697_basket_size_decide.py",
          "scripts/mc_cl697_us_basket_size.py")


def _src(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _refused_out(rel: str) -> str:
    """The line the gate prints when run bare, read from its own source (the plant runs no gate)."""
    for line in _src(rel).splitlines():
        s = line.strip()
        if s.startswith('print("REFUSED: a full'):
            return s[len('print("'):-len('")')]
    raise AssertionError(f"{rel}: no --prereg refusal line")


def _read(run: dict, sig: dict) -> str:
    """`read_run` with the gate's argument refusals; before CL-956 it took none (the twins hold on HEAD too)."""
    try:
        return RG.read_run(run, sig.get("arg_refusals", ()))
    except TypeError:
        return RG.read_run(run)


GATE = '''import argparse, sys
FIXED = (1, 2)
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--prereg", default=None)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    {body}
    print("VERDICT GREEN")
    return 0
if __name__ == "__main__":
    sys.exit(main())
'''


def _gate(body: str) -> str:
    return GATE.format(body=body.replace("\n", "\n    "))


# ------------------------------------------------------------------------------------------------- plants (RED)
@pytest.mark.parametrize("rel", BASKET)
def test_plant_each_basket_gate_refusing_bare_reads_NEEDS_ARGS(rel):
    """The CL-956 five, from their real sources, with the exact line each prints when the promotion runs it bare."""
    sig = RG.signal_of(_src(rel))
    assert sig["kind"] == "RUN"
    out = _refused_out(rel)
    run = {"rc": 2, "seconds": 1.7, "tail": out}
    assert _read(run, sig) == RG.NEEDS_ARGS, (rel, sig)


def test_plant_an_fstring_refusal_on_a_seed_argument_reads_NEEDS_ARGS():
    src = _gate('if a.seed in FIXED:\n    print(f"REFUSED: the fresh seed {a.seed} equals a fixed seed {list(FIXED)}")\n'
                '    return 2')
    sig = RG.signal_of(src)
    assert _read({"rc": 2, "tail": "REFUSED: the fresh seed 1 equals a fixed seed [1, 2]"}, sig) == RG.NEEDS_ARGS


def test_plant_run_gates_end_to_end_reads_the_basket_refusal_NEEDS_ARGS_and_names_why(tmp_path):
    rel = "scripts/mc_cl697_basket_selection.py"
    (tmp_path / "scripts").mkdir()
    (tmp_path / rel).write_text(_src(rel), encoding="utf-8")
    out = _refused_out(rel)
    runner = lambda argv, cwd, timeout: {"rc": 2, "seconds": 2.0, "tail": out, "out": out}  # noqa: E731
    res = RG.run_gates(tmp_path, {"gates": {rel: "changed"}}, python="py", on="2026-12-04", runner=runner)
    r = res[rel] if rel in res else res["results"][rel]
    assert r["verdict"] == RG.NEEDS_ARGS, r
    assert "refused on its own arguments" in r.get("why", ""), r


# -------------------------------------------------------------------------------------------- twins (stay RED)
def test_twin_a_prereg_hash_refusal_stays_RED():
    """`sha != declared` reads a value the run computed from a file: an integrity refusal, a real red."""
    rel = "scripts/mc_cl396_g4_accounting.py"
    sig = RG.signal_of(_src(rel))
    tail = "REFUSED: preregistration sha1 abc != declared def"
    assert _read({"rc": 2, "tail": tail}, sig) == RG.RED


def test_twin_r_legs_construction_failure_on_exit_2_stays_RED():
    rel = "scripts/mc_cl697_basket_r_legs.py"
    sig = RG.signal_of(_src(rel))
    tail = "CONSTRUCTION CHECK FAILED: C-pool sign differs from net on 3 reps"
    assert _read({"rc": 2, "tail": tail}, sig) == RG.RED


def test_twin_f14_blob_pin_red_on_exit_2_stays_RED():
    rel = "scripts/mc_f14_lookahead_latency.py"
    sig = RG.signal_of(_src(rel))
    assert _read({"rc": 2, "tail": "I2 RED: blob pins differ: ['x']"}, sig) == RG.RED


def test_twin_a_condition_mixing_an_argument_with_a_computed_value_stays_RED():
    src = _gate('bad = len(sys.argv) > 99\nif not a.prereg and bad:\n    print("REFUSED: mixed")\n    return 2')
    sig = RG.signal_of(src)
    assert "REFUSED: mixed" not in str(sig.get("arg_refusals", ()))
    assert _read({"rc": 2, "tail": "REFUSED: mixed"}, sig) == RG.RED


def test_twin_a_local_rebound_after_its_argument_reading_stays_RED():
    """`planted = a.quick` then `planted = <computed>`: not fixed by argv alone, so not an argument refusal."""
    src = _gate('planted = a.quick\nplanted = len(sys.argv) > 99\nif not planted and not a.prereg:\n'
                '    print("REFUSED: rebound")\n    return 2')
    sig = RG.signal_of(src)
    assert _read({"rc": 2, "tail": "REFUSED: rebound"}, sig) == RG.RED


def test_census_every_listed_refusal_in_the_tree_is_an_argument_refusal():
    """Every gate script, read now: no message an integrity refusal prints (a pre-registration hash, a blob pin,
    a store, a labeller) is listed as an argument refusal, and the five CL-697 basket gates each list theirs."""
    listed = {}
    for p in sorted((ROOT / "scripts").glob("mc_*.py")):
        sig = RG.signal_of(p.read_text(encoding="utf-8", errors="replace"))
        if sig.get("arg_refusals"):
            listed[p.name] = sig["arg_refusals"]
    for rel in BASKET:
        assert Path(rel).name in listed, rel
    for name, pats in listed.items():
        for pat in pats:
            low = pat.lower()
            assert not any(w in low for w in ("sha1", "hash", "blob", "differs from", "labeller", "stores")), \
                (name, pat)


def test_twin_a_condition_calling_a_function_stays_RED():
    src = _gate('if not a.prereg and Path("x").exists():\n    print("REFUSED: calls")\n    return 2')
    sig = RG.signal_of(src)
    assert _read({"rc": 2, "tail": "REFUSED: calls"}, sig) == RG.RED


def test_twin_the_refusal_text_on_any_exit_but_2_stays_RED():
    rel = "scripts/mc_cl697_basket_selection.py"
    sig = RG.signal_of(_src(rel))
    out = _refused_out(rel)
    assert _read({"rc": 1, "tail": out}, sig) == RG.RED


def test_twin_the_refusal_text_inside_a_longer_line_stays_RED():
    """A whole-line match: a verdict line that QUOTES the refusal is not the refusal."""
    rel = "scripts/mc_cl697_basket_selection.py"
    sig = RG.signal_of(_src(rel))
    out = "S3 RED: plant expected " + _refused_out(rel)
    assert _read({"rc": 2, "tail": out}, sig) == RG.RED


def test_twin_read_run_without_refusals_is_unchanged_for_its_other_callers():
    """CL-543 and CL-997 as they were: usage text is NEEDS_ARGS, a REFUSED line alone is RED."""
    assert RG.read_run({"rc": 2, "tail": "usage: x [-h]\nx: error: required"}) == RG.NEEDS_ARGS
    assert RG.read_run({"rc": 2, "tail": "REFUSED: a full run names its pre-registration commit with --prereg"}) \
        == RG.RED
    assert RG.read_run({"rc": 0, "tail": ""}) == RG.GREEN
    assert RG.read_run({"rc": None, "tail": ""}) == RG.TIMEOUT
