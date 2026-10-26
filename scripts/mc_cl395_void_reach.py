r"""F50 / CL-395: does the ruled void list reach every reader that acts on the registry?

    py -3.14 scripts/mc_cl395_void_reach.py             # plants, twins, mutant, live leg
    py -3.14 scripts/mc_cl395_void_reach.py --out DIR   # also the record

Pre-registered in `artifacts/mc_cl395_void_reach/preregistration.md`; its SHA-1
(`preregistration_sha1.txt`) was written before any code.

Each plant runs the REAL consumer on a planted root (never the live tree):
T2's `main`, the forward judge's `run_cycle`, creation feedback's
`family_fade_report`, boundary learning's `run`, and the metrics script's
`main`. Each has a TWIN — the same root with the void list emptied — that
must show the void id ACTED ON, which proves the plant reaches the path it
claims to guard. Mutant M1 makes the one reader ignore the void list; every
plant P1-P5 must then go RED. P6 is the census on a planted bypassing reader
and its mediated twin. The live leg is read-only.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

import adaptive_apex.testing.forward_registry as FR            # noqa: E402

PREREG = REPO / "artifacts" / "mc_cl395_void_reach" / "preregistration.md"
ON = "2026-10-08"
V, L1, L2 = "P-VOID", "P-LIVE-1", "P-LIVE-2"
FAMILY, INST = "stretch_reversion", "CHFZAR.FOREX"
VOID_YAML = (f"voided:\n  - strategy_ids: [{V}]\n    instrument: {INST}\n"
             "    ruled_on: \"2026-10-09\"\n    ruling: planted ruling for the CL-395 gate\n")
R24 = {
    "red": ["M1 (the one reader ignores the void list): P1-P5 each go RED",
            "P6 plant: a reader that names the registry and acts without the "
            "accessor reads FINDING"],
    "green": ["P1-P5 under the build: the void id is refused by name and acted on nowhere",
              "P6 twin: the same reader routed through forward_registry reads MEDIATED",
              "the live leg: two void ids named, S-BG-7900 out of stretch_reversion|ibkr, "
              "zero census findings"],
    "same_path": "each twin is its plant's root with config/void_evidence.yaml emptied, "
                 "through the same consumer",
    "seeds": {"fixed": [0], "fresh": "none: the matrix is exhaustive, not sampled"},
}


def _script(name: str):
    spec = importlib.util.spec_from_file_location(
        f"{name}_cl395", REPO / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _w(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


def _root(tmp: Path, voided: bool) -> Path:
    (tmp / "config").mkdir(parents=True, exist_ok=True)
    (tmp / "config" / "void_evidence.yaml").write_text(
        VOID_YAML if voided else "voided: []\n", encoding="utf-8")
    _w(tmp / "data" / "tester" / "registry.jsonl", [
        {"strategy_id": s, "family": FAMILY, "instrument": INST, "interval": "1d",
         "verified_on": "2026-10-01"} for s in (V, L1, L2)])
    return tmp


@contextlib.contextmanager
def _patched(obj, **attrs):
    old = {k: getattr(obj, k) for k in attrs}
    try:
        for k, v in attrs.items():
            setattr(obj, k, v)
        yield
    finally:
        for k, v in old.items():
            setattr(obj, k, v)


# ------------------------------------------------------------------ plants

def p1_t2(tmp: Path, voided: bool) -> dict:
    """T2 main: is the void id refused, and are its fills out of the pool?"""
    root = _root(tmp, voided)
    mod = _script("t2_live_run")
    trades = [{"strategy_id": s, "shape": "trade", "fills": [{"qty": 1}],
               "shortfall": {"explicit": 1.0, "implicit": 0.0},
               "stage": "T1", "decided_on": d}
              for s in (V, L1, L2) for d in ("2026-10-02", "2026-10-06")]
    _w(tmp / "telemetry.jsonl", trades)
    (tmp / "envelope.json").write_text(json.dumps({"pilot_notional_gbp": 25.0}),
                                       encoding="utf-8")
    out = tmp / "t2_status.json"
    attrs = {"REG": root / "data" / "tester" / "registry.jsonl",
             "VOID_ROOT": root, "TELEMETRY": tmp / "telemetry.jsonl",
             "PARITY": tmp / "parity.jsonl", "ENVELOPE": tmp / "envelope.json",
             "PASSES": tmp / "bg_passes.jsonl", "LIVE_ORDERS": tmp / "live_orders.jsonl",
             "T1_STATE": tmp / "t1_state.jsonl", "STAGE_EVENTS": tmp / "stage_events.jsonl",
             "OUT": out}
    argv = sys.argv
    sys.argv = ["t2_live_run.py", "--as-of", ON]
    try:
        with _patched(mod, **attrs), contextlib.redirect_stdout(io.StringIO()):
            mod.main()
    finally:
        sys.argv = argv
    rec = json.loads(out.read_text(encoding="utf-8"))
    st = rec["status"]
    pool = (rec.get("exchange_rates") or {}).get(f"{FAMILY}|ibkr") or {}
    return {"void_state": (st.get(V) or {}).get("state"),
            "pool_paper_n": pool.get("paper_n"),
            "live_states": sorted({(st.get(s) or {}).get("state") for s in (L1, L2)} - {None})}


def p2_judge(tmp: Path, voided: bool) -> dict:
    from adaptive_apex.testing import forward_judge as fj
    root = _root(tmp, voided)
    _w(root / "data" / "loop_state" / "bg_passes.jsonl",
       [{"strategy_id": V, "f28": {"cost_dial_bps": 10.0}}])
    _w(root / "data" / "forward" / "lessons.jsonl",
       [{"lesson_id": "L-DIAL", "cause": "cost crossed", "kind": "REAL", "strategy_id": V}])
    out = fj.run_cycle(root, on=ON)
    return {"events": sorted(e for e in out["events_written"] if V in e),
            "named": V in (out.get("void") or {})}


def p3_family_fade(tmp: Path, voided: bool) -> dict:
    from adaptive_apex.research.creation_feedback import family_fade_report
    root = _root(tmp, voided)
    periods = [{"shape": "period", "strategy_id": V, "period_end": f"2026-09-{d:02d}",
                "running_score": 5.0 - 0.5 * i}
               for i, d in enumerate(range(1, 11))]
    _w(root / "data" / "tester" / "telemetry.jsonl", periods)
    rep = family_fade_report(root)
    fam = rep.get(FAMILY) or {}
    return {"family_present": FAMILY in rep, "scored": fam.get("scored")}


def p4_boundary(tmp: Path, voided: bool) -> dict:
    from adaptive_apex.prospecting import boundary_learning as bl
    root = _root(tmp, voided)
    (root / "data" / "prospecting").mkdir(parents=True, exist_ok=True)
    _w(root / "data" / "forward" / "lessons.jsonl",
       [{"lesson_id": "L-DEC", "strategy_id": V, "response_route": bl.ROUTE_DECAY}])
    try:
        bl.run(root, on=ON, previous_on=None, ledger_path=root / "ledger.jsonl",
               table_rows=[])
    except Exception:            # the steps after the decay flags need more estate
        pass
    flags = json.loads((root / "data" / "prospecting" / "decay_flags.json")
                       .read_text(encoding="utf-8"))
    return {"flagged": INST in (flags.get("flags") or {}),
            "named": V in (flags.get("void_excluded") or {})}


class _Src:
    def as_record(self):
        return {"file": "planted"}


def p5_metrics(tmp: Path, voided: bool) -> dict:
    root = _root(tmp, voided)
    mod = _script("measure_strategy_metrics")
    out = tmp / "strategy_metrics.json"
    attrs = {"REG": root / "data" / "tester" / "registry.jsonl", "REPO": root,
             "PASSES": tmp / "bg_passes.jsonl", "OUT": out,
             "_series": lambda inst: [("2026-01-01", 1.0), ("2026-01-02", 1.1)],
             "_source": lambda inst: _Src(),
             "measure": lambda *a, **k: {"net": 1.0, "cagr": 1.0, "maxdd": 0.0,
                                         "trades": 1, "win": 100.0}}
    argv = sys.argv
    sys.argv = ["measure_strategy_metrics.py", "--measured-on", ON]
    try:
        with _patched(mod, **attrs), contextlib.redirect_stdout(io.StringIO()):
            mod.main()
    finally:
        sys.argv = argv
    rec = json.loads(out.read_text(encoding="utf-8"))
    return {"measured": V in rec["metrics"], "named": V in (rec.get("voided") or {})}


PLANTS = {"P1_t2": p1_t2, "P2_judge": p2_judge, "P3_family_fade": p3_family_fade,
          "P4_boundary": p4_boundary, "P5_metrics": p5_metrics}


def honoured(name: str, r: dict) -> bool:
    """The plant's reading under a void list naming V: V acted on nowhere."""
    return {"P1_t2": lambda: r["void_state"] == "VOID" and r["pool_paper_n"] == 4,
            "P2_judge": lambda: r["events"] == [] and r["named"],
            "P3_family_fade": lambda: not r["family_present"],
            "P4_boundary": lambda: not r["flagged"] and r["named"],
            "P5_metrics": lambda: not r["measured"] and r["named"]}[name]()


def acted(name: str, r: dict) -> bool:
    """The twin's reading with the void list empty: V reaches the path."""
    return {"P1_t2": lambda: r["void_state"] not in (None, "VOID") and r["pool_paper_n"] == 6,
            "P2_judge": lambda: bool(r["events"]),
            "P3_family_fade": lambda: r["family_present"] and r["scored"] == 1,
            "P4_boundary": lambda: r["flagged"],
            "P5_metrics": lambda: r["measured"]}[name]()


def _in_tmp(fn, voided: bool) -> dict:
    with tempfile.TemporaryDirectory(prefix="cl395_") as d:
        return fn(Path(d), voided)


def run_plants() -> dict:
    out = {}
    for name, fn in PLANTS.items():
        plant, twin = _in_tmp(fn, True), _in_tmp(fn, False)
        out[name] = {"plant": plant, "twin": twin,
                     "ok": honoured(name, plant) and acted(name, twin)}
    return out


def run_mutant() -> dict:
    """M1: the one reader ignores the void list. Every plant must go RED."""
    caught = {}
    with _patched(FR, voided=lambda root=".": set()):
        for name, fn in PLANTS.items():
            caught[name] = not honoured(name, _in_tmp(fn, True))
    return caught


def p6_census() -> dict:
    from adaptive_apex.governance import registry_reader_census as C
    bypass = ('REG = "data/tester/registry.jsonl"\n'
              'def size_all():\n    return [size(r) for r in open(REG)]\n')
    mediated = ('REG = "data/tester/registry.jsonl"\n'
                'from adaptive_apex.testing.forward_registry import live_rows\n'
                'def size_all():\n    return [size(r) for r in live_rows(".")]\n')
    got = C.census([("adaptive_apex/planted/bypass.py", bypass),
                    ("adaptive_apex/planted/mediated.py", mediated)])
    return {"census": got,
            "ok": got.get("adaptive_apex/planted/bypass.py") == C.FINDING
                  and got.get("adaptive_apex/planted/mediated.py") == C.MEDIATED}


def live_leg() -> dict:
    """Read-only over this tree."""
    from adaptive_apex.governance import registry_reader_census as C
    from adaptive_apex.testing.shortfall_pool import pool_shortfalls
    view = FR.read(REPO)
    named = sorted(r["strategy_id"] for r in view.void)
    mod = _script("t2_live_run")
    rows = view.live + view.void
    class_of = {s["strategy_id"]: mod.asset_class_of(mod.legs_of(s)[0]) for s in rows}
    fills = {s["strategy_id"]: mod._paper_fills_bps(s["strategy_id"]) for s in rows}

    def members(void_ids):
        keep = list(rows)
        mod.refuse_before_pooling(keep, {}, set(void_ids))
        pools, _, _ = pool_shortfalls(keep, fills, class_of=class_of,
                                      venue_by_class=mod.VENUE_BY_CLASS)
        for key, p in pools.items():
            if FAMILY in str(key) and "ibkr" in str(key):
                return sorted(p.members)
        return []

    before, after = members(set()), members(view.void_ids)
    census = C.run(REPO)
    found = C.findings(census)
    pred = (named == ["S-BG-7900", "S-BG-7903"] and "S-BG-7900" in before
            and "S-BG-7900" not in after and {"S-BG-7669", "S-BG-7685"} <= set(after)
            and found == [])
    return {"void_named": named, "pool_before": before, "pool_after": after,
            "census_classes": {c: sum(1 for v in census.values() if v == c)
                               for c in sorted(set(census.values()))},
            "census_findings": found, "as_predicted": pred}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    sha = hashlib.sha1(PREREG.read_bytes()).hexdigest()
    plants, mutant, p6, live = run_plants(), run_mutant(), p6_census(), live_leg()
    ran = len(plants) + 1
    verdict = ("GREEN" if all(v["ok"] for v in plants.values()) and all(mutant.values())
               and p6["ok"] and live["as_predicted"] else "RED")
    print(f"prereg sha1 {sha}")
    for k, v in plants.items():
        print(f"  {'ok ' if v['ok'] else 'BAD'} {k:16s} plant {v['plant']}  twin {v['twin']}")
    for k, v in mutant.items():
        print(f"  M1 on {k}: {'caught' if v else 'NOT CAUGHT'}")
    print(f"  {'ok ' if p6['ok'] else 'BAD'} P6_census {p6['census']}")
    print(f"  live: void {live['void_named']}; pool before {live['pool_before']} after "
          f"{live['pool_after']}; census {live['census_classes']} findings "
          f"{live['census_findings']} -> {'as predicted' if live['as_predicted'] else 'NOT as predicted'}")
    print(f"VERDICT {verdict} ({ran} plants ran, each with its twin; M1 against {len(mutant)})")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"prereg_sha1": sha, "plants": plants, "mutant_m1": mutant,
                                 "p6": p6, "live": live, "verdict": verdict,
                                 "plants_ran": ran}, indent=1, sort_keys=True, default=str),
                     os.path.join(a.out, "run_gate_cl395.json"))
    return 0 if verdict == "GREEN" else 1


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
