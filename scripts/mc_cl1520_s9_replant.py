r"""R-CL1520-1 step 4: does the re-planted S9 plant (O1) read RED with LOCATED_STEP on?

Pre-registration: research/R-CL1520-s9-plant-two-defences.md section 4. This gate changes no check. It
loads scripts/mc_f70_data_acts.py as it is in this tree (the blob is recorded) and turns the step on
IN-PROCESS. The switch itself is parked at research/data/R-CL1520/switch_unlanded.patch, and this tree's
default is still off. The four arms are the same S9 worlds (`part_s9`, `judge_s9`) through the same
production functions:

    none           nothing planted                                       S9 must read GREEN
    both           O1: witness_unrescaled False AND the young-seam
                   consult off                                           S9 must read RED, by the fault
    single_cl261   today's trust_witness (witness_unrescaled False)      reported only
    single_hold    the young-seam consult off only                       reported only

and, under `both`, the whole gate (`run`), where S9 must read False and the rest is reported.

    py -3.14 scripts/mc_cl1520_s9_replant.py --seed 20270301 --out artifacts/mc_cl1520_s9/run1.json
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

R24 = {
    "red": ["both: witness_unrescaled False and split_adjust._young_seam False; S9 must read RED with "
            "s9a_young_read_already_adjusted > 0 (red by the fault, not by starvation)"],
    "green": ["none: the shipped modules with LOCATED_STEP on; S9 must read GREEN"],
    "same_path": "the F70 gate's own part_s9/judge_s9 and run, one guard pair broken per arm",
    "seeds": {"fixed": [], "fresh": "pre-registered: 20270301, 20270302"},
}

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
GATE = HERE / "scripts" / "mc_f70_data_acts.py"
ARMS = ("none", "both", "single_cl261", "single_hold")


def _blob(path: Path) -> str:
    return subprocess.run(["git", "hash-object", str(path)], capture_output=True, text=True,
                          cwd=HERE).stdout.strip()


def _arm(name: str, seed: int, whole: bool) -> dict:
    spec = importlib.util.spec_from_file_location(f"mc_f70_cl1520_{name}", GATE)
    g = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = g
    spec.loader.exec_module(g)
    from adaptive_apex.series import split_adjust as sa
    from adaptive_apex.data_vendors import market_data as md
    md.NON_US_ADJUSTED_DEFAULT = False   # the F70 gate's own main() pin (CL-984 (c1), addendum 1542)
    sa.LOCATED_STEP = True
    if name in ("both", "single_cl261"):
        sa.witness_unrescaled = lambda witness, effective_date, e: False
    if name in ("both", "single_hold"):
        sa._young_seam = lambda *a, **k: False
    j = g.judge_s9(g.part_s9(seed))
    out = {"arm": name, "S9": j["S9"], "counts": j["_counts"]}
    if whole:
        res = g.run(seed)
        out["whole_gate"] = dict(res["ok"])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--arm", default=None, help="internal: run one arm in this process")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.arm:
        print(json.dumps(_arm(a.arm, a.seed, a.arm == "both"), default=str))
        return 0
    arms = {}
    for name in ARMS:   # each arm in its own process: no monkeypatch leaks between arms
        p = subprocess.run([sys.executable, __file__, "--seed", str(a.seed), "--arm", name],
                           capture_output=True, text=True, cwd=HERE)
        if p.returncode != 0:
            print(p.stderr[-2000:])
            return 2
        arms[name] = json.loads(p.stdout.strip().splitlines()[-1])
    c1 = arms["none"]["S9"] is True
    c2 = (arms["both"]["S9"] is False
          and arms["both"]["counts"]["s9a_young_read_already_adjusted"] > 0)
    wg = arms["both"].get("whole_gate", {})
    c4 = isinstance(wg, dict) and wg.get("S9") is False
    rec = {"seed": a.seed, "gate_blob": _blob(GATE),
           "split_adjust_blob": _blob(HERE / "adaptive_apex" / "series" / "split_adjust.py"),
           "located_step": "on, in-process", "C1": c1, "C2": c2, "C4": c4,
           "outcome": "GREEN" if (c1 and c2 and c4) else "RED", "arms": arms}
    print(json.dumps({k: rec[k] for k in ("seed", "C1", "C2", "C4", "outcome")}))
    for n in ARMS:
        print(n, arms[n]["S9"], {k: arms[n]["counts"][k] for k in
                                 ("s9a_young_rows", "s9a_young_read_already_adjusted",
                                  "s9a_young_raw_jump_served", "s9a_held")})
    print("whole gate under both:", wg)
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        write_record(json.dumps(rec, indent=1, default=str), a.out)
    return 0 if rec["outcome"] == "GREEN" else 1


if __name__ == "__main__":
    sys.exit(main())
