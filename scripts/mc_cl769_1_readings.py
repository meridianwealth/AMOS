"""Gate for R-CL769-1 (F197 / CL-769, session A6): ask_readiness's three strict readings, kept strict.
Pre-registered in `research/R-CL769-ask-readiness.md` section "R-CL769-1, Step 4 - pre-registration" (commit
b018709c) BEFORE this file existed.

Leg P: a healthy synthetic note history H and four red plants (PA stepless, PB results cite the gate, PC the gate's
commit carries the module under test, PC2 the gate's commit carries the note with its pre-registration amended),
each through the SHIPPED `ask_readiness.judge`; a relaxation is a filter on the verdict's findings
(`research/measure_cl769_1.py`'s RELAX), so the strict reader is never edited.
Leg C: step 1's census re-run at the pinned commit a9841c39, the ledger and notes read through git, never the disk.

Prints to stdout only; writes nothing.

    py -3.14 scripts/mc_cl769_1_readings.py
"""
from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import ask_readiness as AR  # noqa: E402

R24 = {
    "red": ["PA: a stepless note reads READY once UNREADABLE is dropped (A2)",
            "PB: results citing the gate's commit read READY once C1 is dropped (B2)",
            "PC: a gate committed with the module under test reads READY once 'also carries' is dropped (C3)",
            "PC2: a gate committed with an amended pre-registration reads READY once 'also carries' is dropped (C2)"],
    "green": ["P0: the healthy twin H reads READY under the strict reader",
              "C1-C3: step 1's census reproduces at a9841c39"],
    "same_path": "ask_readiness.judge",
    "seeds": {"fixed": [769], "fresh": "none: nothing is sampled (declared, unused)"},
}
PIN = "a9841c39"
NOTE = "research/R-PLANT-cl769.md"
GATE = "scripts/mc_plant.py"
DATE = "2026-11-01T00:00:00+00:00"
SHA = {k: c * 40 for k, c in zip(("s1", "s2", "s3", "p", "g", "r"), "123456")}   # synthetic 40-hex ids

_spec = importlib.util.spec_from_file_location("measure_cl769_1", REPO / "research" / "measure_cl769_1.py")
M = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(M)
RELAX = M.RELAX


def relaxed_ready(findings, key):
    return not [f for f in findings if not RELAX[key](f)]


def _texts(prereg_body="The gate will be `scripts/mc_plant.py`, committed alone.", cite="p"):
    t1 = "# R-PLANT\n\n## Step 1 — each option broken alone\n\nOption A breaks on the store.\n"
    t2 = t1 + ('\n## Step 2 — graded sources\n\n| A | Source, https://example.org/a |\n\n'
               '*"a verbatim sentence copied from the full text of the source"*\n')
    t3 = t2 + "\n## Step 3 — refine, and the recommendation\n\nRecommendation: A.\n"
    t4 = t3 + f"\n## Step 4 — pre-registration\n\n{prereg_body}\n"
    t6 = t4 + (f"\n## Step 4 — results, against the pre-registration at {SHA[cite][:8]}\n\n"
               f"GREEN, as pre-registered at {SHA[cite][:8]}.\n")
    return t1, t2, t3, t4, t6


def history(cite="p", gate_carries=(), note_in_gate=None):
    t1, t2, t3, t4, t6 = _texts(cite=cite)
    seq = [("s1", t1, (NOTE,)), ("s2", t2, (NOTE,)), ("s3", t3, (NOTE,)), ("p", t4, (NOTE,))]
    if note_in_gate is not None:                   # PC2: the gate's commit also changes the note
        seq.append(("g", note_in_gate, (GATE, NOTE)))
        t6 = note_in_gate + t6[len(t4):]
    seq.append(("r", t6, (NOTE,)))
    commits = [AR.Commit(sha=SHA[k], message=f"plant {k}", text=t, changed=ch, date=DATE) for k, t, ch in seq]
    order = [SHA[k] for k in ("s1", "s2", "s3", "p", "g", "r")]

    def before(a, b):
        return a != b and a in order and b in order and order.index(a) < order.index(b)

    g_changed = (GATE,) + tuple(gate_carries) + ((NOTE,) if note_in_gate is not None else ())

    def gates(path):
        return AR.GateCommit(path=path, commits=((SHA["g"], g_changed),) if path == GATE else ())
    return commits, gates, before


def verdict(commits, gates, before):
    return AR.judge(NOTE, commits, gates, before)


def leg_p():
    out = {}
    h = verdict(*history())
    out["P0"] = (h.ready, h.findings)
    pa_text = "# R-PLANT\n\n## Route\n\nx\n\n## Gap\n\ny\n\n## Contract\n\nz\n"
    pa = AR.judge(NOTE, [AR.Commit(sha=SHA["s1"], message="plant", text=pa_text, changed=(NOTE,), date=DATE)],
                  lambda p: AR.GateCommit(path=p))
    out["P1"] = (not pa.ready and bool(pa.findings) and relaxed_ready(pa.findings, "a_len"), pa.findings)
    pb = verdict(*history(cite="g"))
    out["P2"] = (not pb.ready and relaxed_ready(pb.findings, "b_len"), pb.findings)
    pc = verdict(*history(gate_carries=("adaptive_apex/research/plant_module.py",)))
    out["P3"] = (not pc.ready and relaxed_ready(pc.findings, "c_len"), pc.findings)
    t4 = _texts()[3]
    amended = t4.replace("committed alone.", "committed alone. Criterion amended after the gate was written.")
    pc2 = verdict(*history(note_in_gate=amended))
    out["P4"] = (not pc2.ready and relaxed_ready(pc2.findings, "c_len"), pc2.findings)
    return out


def _at(path):
    return AR._git(REPO, "show", f"{PIN}:{path}")


def census():
    tree = set(AR._git(REPO, "ls-tree", "-r", "--name-only", PIN, "--", "research").split())
    ledger = _at("MILESTONE_LEDGER.md")
    asks = []
    for line in ledger.splitlines():
        if "RULINGS" in line and "PROVISIONAL" in line:
            for n in AR.cited_notes(line):
                if n not in asks and n in tree:
                    asks.append(n)
    wide = sorted(n for n in tree if re.fullmatch(r"research/R-[^/]*\.md", n)
                  and any(AR.classify(h, lv) for lv, h in AR.headings(_at(n))))

    def run(notes):
        rows = []
        for n in notes:
            v = AR.check(REPO, n, rev=PIN)
            row = {"note": n, "ready": v.ready, "findings": list(v.findings)}
            for k, drop in RELAX.items():
                row[k + "_hit"] = any(drop(f) for f in v.findings)
                row[k] = (not v.ready) and relaxed_ready(v.findings, k)
            rows.append(row)
        return rows
    return run(asks), run(wide)


def summary(rows):
    s = {"n": len(rows), "ready": sum(r["ready"] for r in rows)}
    for k in RELAX:
        s[k + "_hit"] = sum(r[k + "_hit"] for r in rows)
        s[k + "_flips"] = sorted(r["note"][len("research/"):] for r in rows if r[k])
    return s


def code_class(rows):
    n = 0
    for r in rows:
        fs = [f for f in r["findings"] if RELAX["c_len"](f)]
        if fs and any(re.search(r"(adaptive_apex/|tests/|MILESTONE_LEDGER\.md)", f.split("also carries ", 1)[1])
                      for f in fs):
            n += 1
    return n


def main() -> int:
    print("R24", R24)
    p = leg_p()
    for k in ("P0", "P1", "P2", "P3", "P4"):
        ok, fs = p[k]
        print(f"{k} {ok}  findings: {[f[:140] for f in fs]}")
    asks, wide = census()
    sa, sw = summary(asks), summary(wide)
    print("asks", sa)
    print("wide", sw)
    cc = code_class(wide)
    print("c_len hits carrying code, tests or the ledger:", cc)
    c1 = (sa["n"] == 10 and sa["ready"] == 6 and sa["a_len_flips"] == sorted([
        "R-F46-register-shape.md", "R-F58-live-stores-build.md", "R-F200-multi-writer-append.md",
        "R-CL769-ask-readiness.md"]) and not sa["b_len_flips"] and not sa["c_len_flips"])
    c2 = (sw["n"] == 290 and sw["ready"] == 107
          and (sw["a_len_hit"], sw["b_len_hit"], sw["c_len_hit"]) == (72, 50, 21)
          and not sw["a_len_flips"] and sw["b_len_flips"] == ["R-F53-CL825-CL828-rule-a-reader-and-gate.md"]
          and not sw["c_len_flips"])
    c3 = cc == 7
    res = {k: p[k][0] for k in ("P0", "P1", "P2", "P3", "P4")}
    res.update(C1=c1, C2=c2, C3=c3)
    print("  ".join(f"{k} {v}" for k, v in res.items()))
    ok = all(res.values())
    print("GREEN: each relaxation passes its plant, the strict reader holds them, and the census reproduces"
          if ok else "RED: " + ", ".join(k for k, v in res.items() if not v))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
