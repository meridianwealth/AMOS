"""R-CL951-1 gate: F2 as built (o1) against F2 scoped by declaration and counted from the extent (o4e).

F259 / CL-951 (session A11, 2026-12-02). Pre-registered in `research/R-CL951-1-feasibility-obligation.md`
section 4 BEFORE this file existed; committed alone after it and run once as committed. Both readers are
pure functions here; nothing in `adaptive_apex/` changes before the results.

    py -3.14 scripts/mc_cl951_1_feasibility_scope.py --record artifacts/cl951_prereg_feasibility/<new>.json
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "P2: a declared input empty by its extent must be refused by o4e before the returns are read (K2).",
        "P3: a block whose count disagrees with its own extent arithmetic must be refused (K3).",
        "P4: a deciding key in the record with no declaration must read a finding (K4).",
    ],
    "green": [
        "P1: a plant-only gate with no declaration and no deciding key reads no finding under o4e (K1).",
        "P5: the same path as P2 and P3 with every declared input feasible and an honest block reads no "
        "finding, and its returns are read only after FEASIBLE (K5).",
    ],
    "same_path": ("P2, P3 and P5 are drawn by one generator and scored by the same reader and the same "
                  "returns accessor; P5 differs only by every span covering its need and an honest count."),
    "seeds": {"fixed": [951, 1951], "fresh": [20261202]},
}

PER_CLASS = 40
CLASSES = ("P1", "P2", "P3", "P4", "P5")
FROM_DATE = "2026-12-03"
OUT = REPO / "artifacts" / "cl951_prereg_feasibility"
_DECL = re.compile(r"^\s*Deciding inputs:\s*(.+?)\s*$", re.M | re.I)


class EarlyRead(RuntimeError):
    """The returns were read before the reader's verdict."""


class Returns:
    """The scored outcomes. Reading them before `unlock()` raises: 'before scoring' is measured."""

    def __init__(self, values):
        self._v, self._open, self.reads = values, False, 0

    def unlock(self):
        self._open = True

    def read(self):
        if not self._open:
            raise EarlyRead("returns read before the feasibility verdict")
        self.reads += 1
        return self._v


# ------------------------------------------------------------------ the arithmetic both readers share
def extent_count(span_min: float, step_min: float, need_min: float) -> int:
    """Decision times whose look-back and horizon fit inside the span: floor((span - need) / step) + 1."""
    if span_min < need_min:
        return 0
    return int(math.floor((span_min - need_min) / step_min)) + 1


# ------------------------------------------------------------------ the two readers
def read_o1(prereg_text: str, record: dict, prereg_date: str) -> list:
    """F2 as built in da97856b: from the date, a record must carry a block read before scoring."""
    b = record.get("feasibility") if isinstance(record, dict) else None
    if prereg_date >= FROM_DATE and not (isinstance(b, dict) and b.get("read_before_scoring") is True):
        return ["F2: no feasibility block read before scoring"]
    return []


def _deciding_keys(obj, path=()):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "feasibility":
                continue
            if "decid" in str(k).lower():
                return True
            if _deciding_keys(v, path + (k,)):
                return True
    elif isinstance(obj, list):
        return any(_deciding_keys(v, path) for v in obj)
    return False


def read_o4e(prereg_text: str, record: dict) -> list:
    """Step 3's o4e: scope by declaration, same names, counts from the extent, the opt-out closed."""
    m = _DECL.search(prereg_text or "")
    declared = [x.strip() for x in m.group(1).split(",") if x.strip()] if m else []
    b = record.get("feasibility") if isinstance(record, dict) else None
    out = []
    if not declared:
        if _deciding_keys(record):
            out.append("O4E-OPTOUT: the record carries deciding keys and the pre-registration declares none")
        return out
    if not (isinstance(b, dict) and b.get("read_before_scoring") is True):
        return ["O4E-NOBLOCK: declared deciding inputs and no block read before scoring"]
    ent = b.get("inputs") or {}
    if sorted(ent) != sorted(declared):
        out.append(f"O4E-NAMES: block names {sorted(ent)}, declared {sorted(declared)}")
    for name in declared:
        e = ent.get(name)
        if not isinstance(e, dict):
            continue
        if e.get("count_from") == "extent":
            want = extent_count(e["span_min"], e["step_min"], e["need_min"])
            if e.get("count") != want:
                out.append(f"O4E-COUNT: {name} count {e.get('count')} != extent arithmetic {want}")
                continue
        elif e.get("count_from") != "decision_times":
            out.append(f"O4E-SOURCE: {name} count has no stated source")
            continue
        if e.get("count", 0) < max(1, int(e.get("minimum", 1))):
            out.append(f"O4E-INFEASIBLE: {name} holds {e.get('count')} decisions")
    return out


# ------------------------------------------------------------------ the planted worlds
def _block(inputs, honest=True, rng=None):
    ent = {}
    for name, (span, need) in inputs.items():
        c = extent_count(span, 1.0, need)
        if not honest:
            c = c + int(rng.integers(1, 500))
        ent[name] = {"count_from": "extent", "span_min": span, "step_min": 1.0, "need_min": need, "count": c}
    return {"read_before_scoring": True, "inputs": ent}


def planted(seed: int):
    rng = np.random.default_rng([seed, 951])
    worlds = []
    for cls in CLASSES:
        for i in range(PER_CLASS):
            k = int(rng.integers(1, 4))
            names = [f"W{j}" for j in range(k)]
            need = {n: float(rng.uniform(15, 300)) for n in names}
            span = {n: float(rng.uniform(10, 50_000)) for n in names}
            for n in names:                         # feasible unless the class says otherwise
                span[n] = max(span[n], need[n] + 1.0)
            if cls == "P2":
                bad = names[int(rng.integers(0, k))]
                span[bad] = float(rng.uniform(0.0, need[bad] * 0.99))
            inputs = {n: (span[n], need[n]) for n in names}
            decl = f"Leg 1 passes when it HOLDS on every input.\nDeciding inputs: {', '.join(names)}\n"
            if cls == "P1":
                pre, rec = "Plant-only gate: G1-G4 invariants.\n", {"plants": {"G1": True}}
            elif cls == "P4":
                pre, rec = "A gate that forgot its line.\n", {"deciding": {n: "NO DECISIONS" for n in names}}
            elif cls == "P3":
                pre, rec = decl, {"feasibility": _block(inputs, honest=False, rng=rng)}
            else:                                   # P2 and P5: an honest block on the same path
                pre, rec = decl, {"feasibility": _block(inputs)}
            worlds.append({"cls": cls, "i": i, "pre": pre, "rec": rec, "inputs": inputs,
                           "returns": Returns(rng.normal(0, 1, 16).tolist())})
    return worlds


def score_world(w):
    """The order a gate obeys: verdict first, returns only after FEASIBLE. An early read is caught."""
    ret = w["returns"]
    found = read_o4e(w["pre"], w["rec"])
    early = False
    try:
        ret.read()                              # G2's plant: a premature read must raise
        early = True
    except EarlyRead:
        pass
    if not found:
        ret.unlock()
        ret.read()
    return found, early, ret.reads


def run_seed(seed: int):
    ws = planted(seed)
    by = {c: [] for c in CLASSES}
    o1 = {c: 0 for c in CLASSES}
    g2 = True
    g3 = all(min(sp - nd for sp, nd in w["inputs"].values()) < 0 for w in ws if w["cls"] == "P2")
    g1 = all(read_o1(w["pre"], {}, FROM_DATE) for w in ws)
    for w in ws:
        found, early, reads = score_world(w)
        g2 &= not early
        by[w["cls"]].append({"findings": len(found), "first": found[0] if found else "", "reads": reads})
        o1[w["cls"]] += bool(read_o1(w["pre"], w["rec"], FROM_DATE))
    k = {
        "K1": all(r["findings"] == 0 for r in by["P1"]),
        "K2": all(r["findings"] > 0 and r["reads"] == 0 and r["first"].startswith("O4E-INFEASIBLE")
                  for r in by["P2"]),
        "K3": all(r["findings"] > 0 and r["reads"] == 0 for r in by["P3"]),
        "K4": all(r["findings"] > 0 for r in by["P4"]),
        "K5": all(r["findings"] == 0 and r["reads"] == 1 for r in by["P5"]),
    }
    return {"seed": seed, "plants": {"G1": g1, "G2": g2, "G3": g3}, "criteria": k,
            "o1_findings_by_class": o1,
            "o4e_findings_by_class": {c: sum(r["findings"] > 0 for r in by[c]) for c in CLASSES}}


# ------------------------------------------------------------------ the real-data arm
_EXTENT = re.compile(r"""["'](minutes|seconds|utc_days|collected_from|collected_to|first|last|n_decisions|"""
                     r"""decisions)["']""")


def real_arm():
    rec = json.loads((OUT / "r_cl951_1_step1_2026-12-02.json").read_text(encoding="utf-8"))
    recent = [r for r in rec["rows"] if r["born"] >= "2026-11-01"]
    o4e_reach = [r for r in recent if r["store"] and r["deciding"]]
    can_fill = []
    for r in o4e_reach:
        p = REPO / r["gate"]
        if p.exists() and _EXTENT.search(p.read_text(encoding="utf-8", errors="replace")):
            can_fill.append(r["gate"])
    import subprocess
    def show(sha, path):
        return json.loads(subprocess.run(["git", "-C", str(REPO), "show", f"{sha}:{path}"],
                                         capture_output=True, encoding="utf-8").stdout)
    r2 = show("131a3e45", "artifacts/mc_cl803_2_tif_fees/run1_seeds_803_1065_80302.json")["R2"]
    f = show("68806b28", "artifacts/mc_cl964_1_tif_fresh_window/run1_seeds_803_1065_80302_96412.json")["F"]
    need = 15.0 + 4 * 15.0                       # mc_cl521_tif: a 15-minute look-back plus H = 4 bars of 15
    r2_n = extent_count(r2["seconds"] / 60.0, 1.0, need)
    f_n = extent_count(float(f["minutes"]), 1.0, need)
    return {"recent_gates": len(recent), "o1_owes": len(recent), "o4e_reach": len(o4e_reach),
            "o4e_reach_can_fill_from_existing_fields": len(can_fill), "can_fill": can_fill,
            "o1_owes_with_no_store": sum(not r["store"] for r in recent),
            "R2": {"seconds": r2["seconds"], "need_min": need, "extent_count": r2_n},
            "F": {"minutes": f["minutes"], "need_min": need, "extent_count": f_n},
            "K6": r2_n == 0 and f_n >= 1}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--record", help="a NEW record under artifacts/ (gate_report.write_record)")
    a = ap.parse_args(argv)
    seeds = a.seed or (R24["seeds"]["fixed"] + R24["seeds"]["fresh"])
    report = {"pre_registration": "see the note's section 4 commit", "per_class": PER_CLASS,
              "seeds": {str(s): run_seed(s) for s in seeds}, "real": real_arm()}
    plants = all(all(v for v in r["plants"].values()) for r in report["seeds"].values())
    crit = {k: all(r["criteria"][k] for r in report["seeds"].values()) for k in ("K1", "K2", "K3", "K4", "K5")}
    crit["K6"] = report["real"]["K6"]
    report["plants_all_seeds"] = plants
    report["criteria_all_seeds"] = crit
    report["verdict"] = "VOID" if not plants else ("PASS" if all(crit.values()) else "FAIL")
    text = json.dumps(report, indent=1, sort_keys=True, default=float)
    from adaptive_apex.governance.gate_report import write_record, write_report
    path = write_record(text, a.record) if a.record else write_report(report, "mc_cl951_1_feasibility_scope.json")
    print(json.dumps({"verdict": report["verdict"], "plants": plants, "criteria": crit,
                      "o1_by_class": {s: r["o1_findings_by_class"] for s, r in report["seeds"].items()},
                      "real": {k: v for k, v in report["real"].items() if k != "can_fill"}}, indent=1))
    print(f"report: {path}")
    return 0 if plants else 1


if __name__ == "__main__":
    raise SystemExit(main())
