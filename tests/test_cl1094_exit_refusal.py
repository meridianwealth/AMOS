"""F118 / CL-1094 D4: a gate that refuses on its OWN ARGUMENTS by `raise SystemExit("<message>")` (or
`sys.exit("<message>")`) reads NEEDS_ARGS at the release gate, never RED.

The defect (`research/R-CL1094-never-green-gates.md` section 9, D4): CL-956 taught `signal_of` one form of argument
refusal, a branch of `main` reading only the parsed arguments that prints and `return 2`. Python's other refusal
idiom, `raise SystemExit(<str>)`, writes the message to stderr and exits 1; nothing read it, so
`scripts/mc_cl964_1_tif_fresh_window.py`, run bare by every promotion, printed
"REFUSED: --sha256 (the fetch's digest) is required to score (G6)" and read RED: 28 RED and 1 TIMEOUT in
`data/governance/gate_verdicts.jsonl`, 2026-12-02 to 2026-12-22, never a verdict.

The mechanism: `signal_of` also lists `exit_refusals`, the messages of argv-only branches whose body ends in
`raise SystemExit(<str>)` / `sys.exit(<str>)` (prints before it allowed); `read_run` reads an exit 1 as NEEDS_ARGS
only when a whole line of its tail IS one of them. The rc-2 refusals of CL-956 are not widened to rc 1, a computed
condition stays RED (CL-997), and an exit with a number or no message is never a refusal.

Plants read RED on 7ad160f4 (no `exit_refusals` on the signal); twins hold either way.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from adaptive_apex.governance import release_gates as RG

ROOT = Path(__file__).resolve().parents[1]
CL964 = "scripts/mc_cl964_1_tif_fresh_window.py"
CL964_LINE = "REFUSED: --sha256 (the fetch's digest) is required to score (G6)"   # measured: rc 1, bare run, 2026-12-22


def _src(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _read(run: dict, sig: dict) -> str:
    """`read_run` with both refusal lists; before D4 it took only `arg_refusals` (the twins hold on HEAD too)."""
    try:
        return RG.read_run(run, sig.get("arg_refusals", ()), sig.get("exit_refusals", ()))
    except TypeError:
        return RG.read_run(run, sig.get("arg_refusals", ()))


GATE = '''import argparse, sys
from pathlib import Path
FIXED = (1, 2)
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--prereg", default=None)
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args(argv)
    {body}
    if a.seed < 0:
        print("VERDICT RED")
        return 1
    print("VERDICT GREEN")
    return 0
if __name__ == "__main__":
    sys.exit(main())
'''


def _gate(body: str) -> str:
    """A gate whose main can exit RED by `return 1` (else `signal_of` reads NO_SIGNAL and lists nothing)."""
    src = GATE.format(body=body.replace("\n", "\n    "))
    assert RG.signal_of(src)["kind"] == "RUN"
    return src


# ------------------------------------------------------------------------------------------------- plants (RED)
def test_plant_cl964_1_bare_refusal_reads_NEEDS_ARGS():
    """The real gate, with the exact line and exit code it gave when run bare (2026-12-22)."""
    sig = RG.signal_of(_src(CL964))
    assert sig["kind"] == "RUN"
    assert _read({"rc": 1, "seconds": 3.1, "tail": CL964_LINE}, sig) == RG.NEEDS_ARGS, sig


def test_plant_a_literal_raise_systemexit_refusal_reads_NEEDS_ARGS():
    src = _gate('if not a.prereg:\n    raise SystemExit("REFUSED: --prereg is required")')
    sig = RG.signal_of(src)
    assert _read({"rc": 1, "tail": "Traceback-free noise\nREFUSED: --prereg is required"}, sig) == RG.NEEDS_ARGS


def test_plant_a_sys_exit_string_refusal_after_prints_reads_NEEDS_ARGS():
    src = _gate('if not a.prereg:\n    print("see the note")\n    sys.exit("REFUSED: no prereg")')
    sig = RG.signal_of(src)
    assert _read({"rc": 1, "tail": "see the note\nREFUSED: no prereg"}, sig) == RG.NEEDS_ARGS


def test_plant_an_fstring_systemexit_on_a_seed_argument_reads_NEEDS_ARGS():
    src = _gate('if a.seed in FIXED:\n    raise SystemExit(f"REFUSED: fresh seed {a.seed} is fixed")')
    sig = RG.signal_of(src)
    assert _read({"rc": 1, "tail": "REFUSED: fresh seed 1 is fixed"}, sig) == RG.NEEDS_ARGS


def test_plant_run_gates_end_to_end_reads_cl964_1_NEEDS_ARGS_and_names_why(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / CL964).write_text(_src(CL964), encoding="utf-8")
    runner = lambda argv, cwd, timeout: {"rc": 1, "seconds": 3.0, "tail": CL964_LINE, "out": CL964_LINE}  # noqa: E731
    res = RG.run_gates(tmp_path, {"gates": {CL964: "changed"}}, python="py", on="2026-12-22", runner=runner)
    r = res[CL964] if CL964 in res else res["results"][CL964]
    assert r["verdict"] == RG.NEEDS_ARGS, r
    assert "refused on its own arguments" in r.get("why", ""), r


# -------------------------------------------------------------------------------------------- twins (stay RED)
def test_twin_cl964_1_other_rc1_output_stays_RED():
    sig = RG.signal_of(_src(CL964))
    assert _read({"rc": 1, "tail": "G6 RED: the window scored is not the window fetched"}, sig) == RG.RED


def test_twin_the_exit_refusal_text_on_exit_2_stays_RED():
    """The rc-1 list is not read on any other exit code (CL-956's rule, the other way round)."""
    sig = RG.signal_of(_src(CL964))
    assert _read({"rc": 2, "tail": CL964_LINE}, sig) == RG.RED


def test_twin_the_rc2_refusal_text_on_exit_1_still_stays_RED():
    src = _gate('if not a.prereg:\n    print("REFUSED: printed")\n    return 2')
    sig = RG.signal_of(src)
    assert _read({"rc": 1, "tail": "REFUSED: printed"}, sig) == RG.RED
    assert _read({"rc": 2, "tail": "REFUSED: printed"}, sig) == RG.NEEDS_ARGS


def test_twin_the_refusal_text_inside_a_longer_line_stays_RED():
    sig = RG.signal_of(_src(CL964))
    assert _read({"rc": 1, "tail": "S1 RED: expected " + CL964_LINE}, sig) == RG.RED


def test_twin_a_computed_condition_systemexit_stays_RED():
    """`Path(...).exists()` is a value the run computed: an integrity refusal (CL-997)."""
    src = _gate('if not a.prereg and not Path("store").exists():\n    raise SystemExit("REFUSED: no store")')
    sig = RG.signal_of(src)
    assert "REFUSED: no store" not in str(sig.get("exit_refusals", ()))
    assert _read({"rc": 1, "tail": "REFUSED: no store"}, sig) == RG.RED


def test_twin_an_unconditional_or_numeric_exit_is_never_a_refusal():
    src = _gate('if not a.prereg:\n    raise SystemExit(1)\nraise SystemExit("REFUSED: always")')
    sig = RG.signal_of(src)
    assert not sig.get("exit_refusals")
    assert _read({"rc": 1, "tail": "REFUSED: always"}, sig) == RG.RED


def test_twin_read_run_without_exit_refusals_is_unchanged():
    assert RG.read_run({"rc": 1, "tail": CL964_LINE}) == RG.RED
    assert RG.read_run({"rc": 0, "tail": ""}) == RG.GREEN
    assert RG.read_run({"rc": None, "tail": ""}) == RG.TIMEOUT


def test_census_every_listed_exit_refusal_in_the_tree_is_an_argument_refusal():
    """Every gate script, read now: cl964_1 lists its refusal, and no listed message names an integrity check."""
    listed = {}
    for p in sorted((ROOT / "scripts").glob("mc_*.py")):
        sig = RG.signal_of(p.read_text(encoding="utf-8", errors="replace"))
        if sig.get("exit_refusals"):
            listed[p.name] = sig["exit_refusals"]
    assert Path(CL964).name in listed, sorted(listed)
    for name, pats in listed.items():
        for pat in pats:
            low = pat.lower()
            assert not any(w in low for w in ("sha1", "hash", "blob", "differs from", "labeller", "stores")), \
                (name, pat)
