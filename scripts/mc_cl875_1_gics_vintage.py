"""R-CL875-1 gate: which GICS map should the Sharia screen's GICS leg carry, now the vendor serves 2023 names?

F218 / CL-875 (session A11, 2026-12-02). Pre-registered in `research/R-CL875-1-gics-2023-keys.md`
section 4 (ff318f7a) BEFORE this file existed; committed alone after it and run once as committed.
The four readers (o0 shipped, o1, o2, r) are pure functions here; nothing in `adaptive_apex/` changes
before the results. Names come from `artifacts/cl875_gics_vintage/gics_names_2026-12-02.json`.

    py -3.14 scripts/mc_cl875_1_gics_vintage.py --record artifacts/cl875_gics_vintage/<new>.json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

R24 = {
    "red": [
        "o0 (shipped): a 2023 Financial Services sub-industry the old map excluded reads clean (K1).",
        "o1: Transaction & Payment Processing Services, clean before 2023, reads excluded (K2).",
        "o2: a planted unknown sub-industry name reads clean (K3).",
    ],
    "green": [
        "r: every known row reads its parity truth, every unknown name reads excluded or None, "
        "and no cached instrument changes verdict (K1-K5).",
    ],
    "same_path": ("All four readers score the same rows, drawn from one name file and one planted-row "
                  "generator; r differs from o2 only by the known-name list."),
    "seeds": {"fixed": [875, 1875], "fresh": [20261202]},
}

NAMES = REPO / "artifacts" / "cl875_gics_vintage" / "gics_names_2026-12-02.json"
PER_CLASS = 100
FIN = "Financials"
TPPS = "40201060"
EXCLUDED_SUBS = {"Tobacco", "Brewers", "Distillers & Vintners", "Casinos & Gaming",
                 "Aerospace & Defense", "Movies & Entertainment"}
O2_KEYS = ("Commercial & Residential Mortgage Finance", "Specialized Finance",
           "Multi-Sector Holdings")
CL875_MISSES = O2_KEYS


def load_names():
    with open(NAMES, encoding="utf-8") as fh:
        d = json.load(fh)
    known = []
    for r in d["v2023"]:
        truth = (r["sector"] == FIN and r["code"] != TPPS) or r["name"] in EXCLUDED_SUBS
        known.append({"vintage": "2023", "sector": r["sector"], "industry": r["industry"],
                      "sub": r["name"], "truth": truth})
    for r in d["pre2023"]:
        truth = r["sector"] == FIN or r["name"] in EXCLUDED_SUBS
        known.append({"vintage": "pre2023", "sector": r["sector"], "industry": r["industry"],
                      "sub": r["name"], "truth": truth})
    names = {r["name"] for r in d["v2023"]} | {r["name"] for r in d["pre2023"]}
    return known, names


def reader(option, base_map, names):
    m = dict(base_map)
    if option == "o1":
        m["Financial Services"] = "conventional finance"
    if option in ("o2", "r"):
        for k in O2_KEYS:
            m[k] = "conventional finance"

    def read(sector, industry, sub):
        if not (sector or industry or sub):
            return None
        for key in (sub, industry):
            if key in m:
                return True
        if option == "r" and sub not in names:
            return None
        return False
    return read


def planted(rng, known, names):
    vocab = sorted({w for n in names for w in n.replace(",", "").split() if w.isalpha() and len(w) > 3})
    rows = []
    for cls in ("U1", "U2", "U3"):
        made = 0
        while made < PER_CLASS:
            base = known[int(rng.integers(len(known)))]
            sub = base["sub"]
            if cls == "U1":
                k = int(rng.integers(4))
                new = sub + (" Services", " & Related", " (New Name)")[k] if k < 3 else " ".join(reversed(sub.split()))
            elif cls == "U2":
                new = f"{vocab[int(rng.integers(len(vocab)))]} {vocab[int(rng.integers(len(vocab)))]}"
            else:
                new = sub.lower() if rng.integers(2) == 0 or "&" not in sub else sub.replace("&", "and")
            if new in names:
                continue
            rows.append({"class": cls, "sector": base["sector"], "industry": base["industry"],
                         "sub": new, "from": sub})
            made += 1
    return rows


def cache_rows(live_root):
    out = []
    for f in sorted(glob.glob(os.path.join(live_root, "data", "cache", "fundamentals", "*.json"))):
        with open(f, encoding="utf-8") as fh:
            d = json.load(fh)
        if "fundamentals" not in d:
            continue
        g = (d["fundamentals"] or {}).get("General") or {}
        out.append((d.get("symbol"), g.get("GicSector"), g.get("GicIndustry"), g.get("GicSubIndustry")))
    return out


def pre_build_exclusions():
    """F118 / CL-1095 (session A4, 2026-12-18): o0's map, the one the screen carried before 1c9c9874 (F218 / CL-875,
    option r RULED in addendum 1536). That build ADDED exactly the three O2 keys to GIC_EXCLUSIONS and nothing else
    (its diff), so the pre-build map is the shipped one less those keys, read, never modified. The assert fails the
    gate loudly if the shipped map ever stops carrying them, rather than letting o0 drift into r unseen."""
    from adaptive_apex.compliance.ratio_screen import GIC_EXCLUSIONS
    assert set(O2_KEYS) <= set(GIC_EXCLUSIONS), "the shipped map no longer carries the three ruled keys"
    return {k: v for k, v in GIC_EXCLUSIONS.items() if k not in O2_KEYS}


def run_seed(seed, known, names, cache, base_map, shipped):
    rng = np.random.default_rng([seed, 875])
    unknown = planted(rng, known, names)
    readers = {o: reader(o, base_map, names) for o in ("o0", "o1", "o2", "r")}
    plants = {
        # ~~o0 must equal the SHIPPED gic_exclusion on every known row~~ - struck 2026-12-18 (F118 / CL-1095,
        # session A4): 1c9c9874 shipped option r (RULED, addendum 1536), so the shipped screen IS r now. o0 is the
        # pre-build map; on every known row it must equal the shipped screen, or differ only as the ruled change
        # does: a row on one of the three ruled keys that the shipped screen excludes and o0 reads clean (the
        # CL-875 defect; a pre-2023 row the industry key already excluded reads the same under both).
        "G1_o0_reproduces_shipped": all(
            (lambda o, s, k: o == s or (k in O2_KEYS and o is False and s is True))(
                readers["o0"](r["sector"], r["industry"], r["sub"]),
                shipped({"GicSector": r["sector"], "GicIndustry": r["industry"], "GicSubIndustry": r["sub"]})["excluded"],
                r["sub"])
            for r in known),
        "G2_defect_reproduces": all(readers["o0"](FIN, "Financial Services", s) is False for s in CL875_MISSES)
            and readers["o0"](FIN, "Financial Services", "Diversified Financial Services") is True,
        "G3_cache_names_known": all(c[3] in names for c in cache),
        "G4_planted_names_unknown": all(u["sub"] not in names for u in unknown),
    }
    cells = {}
    for o, rd in readers.items():
        c = {}
        for v in ("2023", "pre2023"):
            rows = [r for r in known if r["vintage"] == v]
            got = [(r, rd(r["sector"], r["industry"], r["sub"])) for r in rows]
            k1 = [r["sub"] for r, g in got if r["truth"] and g is False]
            k2 = [r["sub"] for r, g in got if not r["truth"] and g is True]
            k4 = [r["sub"] for r, g in got if g is None]
            c[f"K1|{v}"] = {"fails": len(k1), "examples": k1[:5]}
            c[f"K2|{v}"] = {"fails": len(k2), "examples": k2[:5]}
            c[f"K4|{v}"] = {"fails": len(k4), "examples": k4[:5]}
        for cls in ("U1", "U2", "U3"):
            bad = [u["sub"] for u in unknown if u["class"] == cls and rd(u["sector"], u["industry"], u["sub"]) is False]
            c[f"K3|{cls}"] = {"fails": len(bad), "examples": bad[:5]}
        moved = [s for s, sec, ind, sub in cache if rd(sec, ind, sub) != readers["o0"](sec, ind, sub)]
        c["K5|cache"] = {"fails": len(moved), "examples": moved[:5]}
        cells[o] = {"cells": c, "holds": all(v["fails"] == 0 for v in c.values()),
                    "failing": sorted(k for k, v in c.items() if v["fails"])}
    return {"seed": seed, "plants": plants, "void": not all(plants.values()),
            "options": cells, "n_known": len(known), "n_unknown": len(unknown)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--seed", type=int, action="append")
    ap.add_argument("--record", help="a NEW record under artifacts/ (gate_report.write_record)")
    ap.add_argument("--live-root", default=str(REPO.parent / "Adaptive_Apex_OneClick_Prod"))
    a = ap.parse_args(argv)
    from adaptive_apex.compliance.ratio_screen import gic_exclusion
    pre_build_map = pre_build_exclusions()
    known, names = load_names()
    cache = cache_rows(a.live_root)
    seeds = a.seed or (R24["seeds"]["fixed"] + R24["seeds"]["fresh"])
    runs = [run_seed(s, known, names, cache, pre_build_map, gic_exclusion) for s in seeds]
    expected_fail = {"o0": {"K1|2023"}, "o1": {"K2|2023"}, "o2": set()}
    discrimination = {
        o: all(exp <= set(r["options"][o]["failing"]) and
               any(k.startswith("K3|") for k in r["options"][o]["failing"]) for r in runs)
        for o, exp in expected_fail.items()}
    verdict = ("VOID" if any(r["void"] for r in runs) else
               "PASS" if all(r["options"]["r"]["holds"] for r in runs) else "FAIL")
    report = {"gate": "mc_cl875_1_gics_vintage", "R24": R24, "names_file": str(NAMES.relative_to(REPO)),
              "cache_instruments": len(cache), "seeds": seeds, "verdict_r": verdict,
              "discrimination_as_expected": discrimination, "runs": runs}
    text = json.dumps(report, indent=1, ensure_ascii=False) + "\n"
    from adaptive_apex.governance.gate_report import write_record, write_report
    path = write_record(text, a.record) if a.record else write_report(report, "mc_cl875_1_gics_vintage.json")
    print(f"r: {verdict}; discrimination {discrimination}; record {path}")
    for r in runs:
        print(r["seed"], "void" if r["void"] else "ok",
              {o: v["failing"] for o, v in r["options"].items()})
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
