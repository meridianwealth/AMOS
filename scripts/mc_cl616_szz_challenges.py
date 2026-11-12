"""Gate for F149 / CL-616: the SZZ challenge set (research/R-CL616-szz-challenges.md, pre-registered at 862f1527).

21 challenges and 8 combinations, each planted in a scratch repository with a known truth (an introducer, or NONE
where the data cannot name one). Every version of `role_cases.szz_robust` reads the whole set. Reported per
challenge: automatic attributions, correct, WRONG, held. K1 to K5 as pre-registered.

Run: py -3.14 scripts/mc_cl616_szz_challenges.py [--seed N] [--per N] [--versions 1,2]
Exit 0 when every clause holds for the newest version. Writes artifacts/cl616_szz_challenges/mc_<seed>.json.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import random
import shutil
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import role_cases as RC           # noqa: E402

_spec = importlib.util.spec_from_file_location("_mc_robust_szz", REPO / "scripts" / "mc_cl616_robust_szz.py")
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)

R24 = {
    "red": ["any automatic attribution that names a commit other than the planted truth, or names one where the "
            "truth is NONE (K1), on any challenge but C7"],
    "green": ["the planted introducer named, or HELD / BULK_BLOCKED / NO_REMOVAL where the data cannot tell"],
}

SINGLES = ("C1", "C2", "C3", "C4", "C5", "C6", "C6W", "C7", "C8", "C9", "C10", "C11", "C12", "C13", "C14",
           "C15", "C16", "C17", "C18", "C19", "C20", "C21")
COMBOS = ("C2+C11", "C3+C11+C14", "C5+C2", "C9+C11", "C10+C2", "C6+C5", "C16+C11", "C4+C5")
INDISTINGUISHABLE = ("C7",)        # pre-registered: a semantic rewrite that keeps the bug reads as C1 by text


class World(_base.World):
    def op(self, *args, ok=(0,)):
        env = dict(self.env, GIT_AUTHOR_DATE=self.iso(), GIT_COMMITTER_DATE=self.iso())
        rc, out = self._run(list(args), env=env)
        assert rc in ok, (args, out)
        return rc

    def head(self):
        return self.git(["rev-parse", "HEAD"])[1].strip()

    def tick(self):
        self.t += 3600


def body(i, lines, rng_names):
    a, b = rng_names
    return "\n".join([f"def settle_{a}_{i}(amount):", f"    {b}_adjusted_value = amount + {i}",
                      f"    rounding_reference_{b} = {b}_adjusted_value * 100",
                      f"    x = rounding_reference_{b} // 100", *lines, "    return z", ""])


def plant(w: World, kind: str, i: int, rng: random.Random):
    """One planted case (two for C21): dicts with cl, kind, fix, loci, where, logged_at, row_text, truth."""
    names = (rng.choice(["ledger", "book", "venue", "quote", "order"]), rng.choice(["net", "gross", "fee", "tax"]))
    k = rng.randint(3, 9)
    f, g, cl = f"m{i}.py", f"n{i}.py", f"CL-{9000 + i}"
    base = ["    y = x * 2", "    z = y - 1"]
    fault = [f"    y = x * {k} + {i}", f"    z = y - {k}"]
    B = lambda lines: body(i, lines, names)
    parts = set(kind.split("+"))
    row, loci, truth = "", [f], None
    w.commit(f"setup {i}", {f: B(base)})

    def fix_at(path, lines=base, extra=None):
        files = {path: B(lines)}
        files.update(extra or {})
        return w.commit(f"fix {cl}", files)

    if parts & {"C12"}:
        truth = w.commit(f"feature {i}", {f: B(fault)})
        logged = w.log_now()
        fix = w.commit(f"fix {cl}", {f: B(fault + ["    z = max(z, 0)"])})
        return [dict(cl=cl, kind=kind, fix=fix, loci=[f], where=[f], logged_at=logged, row_text="", truth=None)]
    if parts & {"C19"}:
        w.commit(f"feature {i}", {f: B(fault), f"tests/test_m{i}.py": "def test_x():\n    assert True\n"})
        logged = w.log_now()
        fix = w.commit(f"fix {cl}", {f"tests/test_m{i}.py": "def test_x():\n    assert 1\n"})
        return [dict(cl=cl, kind=kind, fix=fix, loci=[], where=[f], logged_at=logged, row_text="", truth=None)]
    if parts & {"C8"}:
        w.commit(f"part one {i}", {f: B([fault[0], base[1]])})
        w.commit(f"part two {i}", {f: B(fault)})
        logged = w.log_now()
        fix = fix_at(f)
        return [dict(cl=cl, kind=kind, fix=fix, loci=[f], where=[f], logged_at=logged, row_text="", truth=None)]
    if parts & {"C21"}:
        a = w.commit(f"feature {i}", {f: B(fault)})
        w.commit(f"setup g {i}", {g: B(base)})
        b = w.commit(f"feature g {i}", {g: B(fault)})
        logged = w.log_now()
        fix = w.commit(f"fix {cl} and {cl}b", {f: B(base), g: B(base)})
        return [dict(cl=cl, kind=kind, fix=fix, loci=[f, g], where=[f], logged_at=logged, row_text="", truth=a),
                dict(cl=cl + "1", kind=kind, fix=fix, loci=[f, g], where=[g], logged_at=logged, row_text="",
                     truth=b)]
    if parts & {"C13"}:
        w.commit(f"paths {i}", {f: B(base + [f"    p = 'data/m{i}/store.jsonl'"])})
        logged = w.log_now()
        fix = w.commit(f"fix {cl}", {f: B(base + ["    z = max(z, 0)"])})
        return [dict(cl=cl, kind=kind, fix=fix, loci=[f], where=[f], logged_at=logged, row_text="", truth=None)]
    if parts & {"C14"}:
        fault1 = [fault[0], base[1]]
        truth = w.commit(f"feature {i}", {f: B(fault1)})
        if "C3" in parts:                         # CL-245's shape: copied in, late, one line
            w.commit(f"other module {i}", {g: B(fault1)})
            logged = w.log_now()
            w.commit(f"bring the line over {i}", {f: B(fault1 + [f"    p = 'data/m{i}/store.jsonl'"]),
                                                   g: B(fault1 + [f"    p = 'data/m{i}/store.jsonl'"])})
            fix = w.commit(f"fix {cl}", {f: B(fault1)})
            return [dict(cl=cl, kind=kind, fix=fix, loci=[f], where=[f], logged_at=logged, row_text="",
                         truth=None)]
        logged = w.log_now()
        fix = fix_at(f)
        return [dict(cl=cl, kind=kind, fix=fix, loci=[f], where=[f], logged_at=logged, row_text="", truth=truth)]
    if parts & {"C17"}:
        w.op("checkout", "-q", "-b", f"b{i}")
        w.commit(f"branch change {i}", {f: B(["    y = x * 5", base[1]])})
        w.op("checkout", "-q", "main")
        w.commit(f"main change {i}", {f: B(["    y = x * 6", base[1]])})
        w.tick()
        w.op("merge", "-q", "--no-ff", f"b{i}", "-m", f"merge b{i}", ok=(0, 1))
        (w.root / f).write_text(B(fault), encoding="utf-8", newline="\n")
        w.op("add", "-A")
        w.op("commit", "-q", "-m", f"merge b{i}, resolved")
        logged = w.log_now()
        fix = fix_at(f)
        return [dict(cl=cl, kind=kind, fix=fix, loci=[f], where=[f], logged_at=logged, row_text="", truth=None)]

    # the single-introducer family, with its modifiers
    if "C16" in parts:
        w.op("checkout", "-q", "-b", f"b{i}")
        truth = w.commit(f"feature on a branch {i}", {f: B(fault)})
        w.op("checkout", "-q", "main")
        w.commit(f"unrelated {i}", {f"u{i}.txt": "u\n"})
        w.tick()
        w.op("merge", "-q", "--no-ff", f"b{i}", "-m", f"merge b{i}")
    elif "C18" in parts:
        w.op("checkout", "-q", "-b", f"b{i}")
        w.commit(f"feature on a branch {i}", {f: B(fault)})
        src = w.head()
        w.op("checkout", "-q", "main")
        w.tick()
        w.op("cherry-pick", src)
        truth = w.head()
    elif "C15" in parts:
        first = w.commit(f"feature {i}", {f: B(fault)})
        w.tick()
        w.op("revert", "--no-edit", first)
        w.tick()
        w.op("revert", "--no-edit", w.head())
        truth = w.head()
    elif "C9" in parts:
        files = {f: B(fault)}
        files.update({f"bulk/b{i}_{j}.txt": f"{i}-{j}\n" for j in range(20)})
        truth = w.commit(f"feature with its data {i}", files)
    elif "C3" in parts:
        w.commit(f"feature elsewhere {i}", {g: B(fault)})
        truth = w.commit(f"copy into {f}", {f: B(fault)})
    else:
        truth = w.commit(f"feature {i}", {f: B(fault)})
    if "C10" in parts:                            # a deferral BEFORE the row is logged
        w.commit(f"keep the scaling, pending {cl}", {f: B([f"    y = (x * {k}) + {i}", fault[1]])})
    if "C7" in parts:                             # a semantic rewrite that keeps the bug (indistinguishable)
        w.commit(f"simplify {i}", {f: B([f"    y = {i} + x * {k}", fault[1]])})
    if "C6" in parts:
        cur = [f"    total = x * {k} + {i}", f"    z = total - {k}"]
        w.commit(f"rename y to total in {f}", {f: B(cur)})
        fault = cur
    if "C6W" in parts:                            # a wrong-variable bug looks like a rename: it is the introducer
        w.commit(f"setup w {i}", {f: B(base + ["    w = x + 1"])})
        truth = w.commit(f"use w {i}", {f: B(["    y = w * 2", "    z = y - w"] + ["    w = x + 1"])})
    if "C5" in parts:
        w.commit(f"tidy {i}", {f: B([ln + "  # checked" for ln in (fault if "C6" not in parts else cur)])})
    if "C4" in parts:
        f2 = f"r{i}.py"
        w.tick()
        w.op("mv", f, f2)
        w.op("commit", "-q", "-m", f"rename {f} to {f2}")
        f = f2
        loci = [f]
    if "C2" in parts:
        cur_text = (w.root / f).read_text(encoding="utf-8")
        w.commit(f"move settle_{i} to {g}", {f: "    return y\n", g: cur_text})
        f = g
        loci = [f]
    logged = w.log_now()
    if "C11" in parts:
        cur_text = (w.root / f).read_text(encoding="utf-8").replace(f"x * {k} + {i}\n", f"x * {k} + {i} - 0\n")
        cur_text = cur_text.replace(f"x * {k} + {i}  # checked\n", f"x * {k} + {i} - 0  # checked\n")
        w.commit(f"partial fix {i}", {f: cur_text})
    if "C20" in parts:
        other = w.commit(f"unrelated {i}", {f"u{i}.txt": "u\n"})
        row = f"measured at {other[:8]}"
    fix = fix_at(f, base + ["    w = x + 1"]) if "C6W" in parts else fix_at(f)
    return [dict(cl=cl, kind=kind, fix=fix, loci=loci, where=list(loci), logged_at=logged, row_text=row,
                 truth=truth)]


def read_all(w, cases, version):
    out = {}
    for c in cases:
        r = RC.szz_robust(c["cl"], c["fix"], c["loci"], w.git, logged_at=c["logged_at"], row_text=c["row_text"],
                          where=c["where"], version=version)
        a = out.setdefault(c["kind"], {"n": 0, "auto": 0, "correct": 0, "wrong": 0, "held": 0, "truth_n": 0,
                                       "statuses": {}})
        a["n"] += 1
        a["truth_n"] += int(c["truth"] is not None)
        a["statuses"][r.status] = a["statuses"].get(r.status, 0) + 1
        if r.attributed:
            a["auto"] += 1
            if c["truth"] is not None and r.attributed == c["truth"]:
                a["correct"] += 1
            else:
                a["wrong"] += 1
        else:
            a["held"] += 1
    return out


def build(seed, per):
    rng = random.Random(seed)
    tmp = Path(tempfile.mkdtemp(prefix="szz_ch_"))
    w = World(tmp / "r")
    order = [k for k in SINGLES + COMBOS for _ in range(per)]
    rng.shuffle(order)
    cases = []
    for i, kind in enumerate(order):
        cases += plant(w, kind, i, rng)
    return tmp, w, cases


def clauses(res, prev=None):
    kinds = list(res)
    wrong = {k: v["wrong"] for k, v in res.items() if v["wrong"] and k not in INDISTINGUISHABLE}
    corr = sum(v["correct"] for k, v in res.items() if k not in INDISTINGUISHABLE)
    auto = sum(v["auto"] for k, v in res.items() if k not in INDISTINGUISHABLE)
    lo = RC.wilson_lower(corr, auto) if auto else 0.0
    out = {"K1": {"holds": not wrong, "wrong_by_kind": wrong,
                  "C7_residual": {k: res[k] for k in INDISTINGUISHABLE if k in res}},
           "K2": {"holds": lo >= 0.97, "correct": corr, "auto": auto, "lower": round(lo, 4)},
           "K3": {"holds": res["C1"]["correct"] / res["C1"]["n"] >= 0.90,
                  "C1": f"{res['C1']['correct']}/{res['C1']['n']}"}}
    if prev:
        lost = {k: (prev[k]["correct"], res[k]["correct"]) for k in kinds
                if res[k]["correct"] < prev[k]["correct"] - 1
                and not (prev[k]["wrong"] >= prev[k]["correct"] - res[k]["correct"])
                # the pre-registered exception: an abstention, on a challenge whose safe answer is to hold (every
                # challenge but C1), is not a regression
                and not (k != "C1" and res[k]["wrong"] == 0 and res[k]["held"] > prev[k]["held"])}
        out["K4"] = {"holds": not lost, "lost": lost}
        n = sum(v["n"] for v in res.values())
        w1, w0 = sum(v["wrong"] for v in res.values()), sum(v["wrong"] for v in prev.values())
        p1, p0 = w1 / n, w0 / n
        se = math.sqrt(p1 * (1 - p1) / n + p0 * (1 - p0) / n) or 1e-9
        out["K5"] = {"holds": (p0 - p1) > 4 * se, "wrong_prev": w0, "wrong_now": w1, "over_se": round((p0 - p1) / se, 2)}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7101)
    ap.add_argument("--per", type=int, default=8)
    ap.add_argument("--versions", default="1,2")
    a = ap.parse_args(argv)
    versions = [int(v) for v in a.versions.split(",")]
    tmp, w, cases = build(a.seed, a.per)
    try:
        runs = {v: read_all(w, cases, v) for v in versions}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    report = {"R24": R24, "seed": a.seed, "per": a.per, "cases": len(cases), "versions": {}}
    prev = None
    for v in versions:
        cl = clauses(runs[v], prev)
        report["versions"][v] = {"by_kind": runs[v], "clauses": cl}
        prev = runs[v]
        print(f"version {v}: " + ", ".join(f"{k} {'HOLDS' if x['holds'] else 'FAILS'}" for k, x in cl.items()))
        for k, x in cl.items():
            if not x["holds"] or k in ("K1", "K2"):
                print(f"   {k}: {json.dumps({kk: vv for kk, vv in x.items() if kk != 'holds'}, default=str)[:900]}")
    newest = report["versions"][versions[-1]]["clauses"]
    ok = all(x["holds"] for x in newest.values())
    if not os.environ.get("PYTEST_CURRENT_TEST"):
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps(report, indent=1, default=str),
                     REPO / "artifacts" / "cl616_szz_challenges" / f"mc_{a.seed}_v{'-'.join(map(str, versions))}.json")
    print("every clause HOLDS for the newest version" if ok else "a clause FAILS for the newest version")
    return 0 if ok else 1


if __name__ == "__main__":                                      # pragma: no cover
    raise SystemExit(main())
