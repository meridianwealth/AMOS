"""Gate for R-CL1459-1 (F345 / CL-1459, session A13): does the provisionals list carry the settled rows'
asks once its reader sees the ledger's current wording? Pre-registered in
`research/R-CL1459-1-ask-carrier-four-steps.md`, section 4 (c37e8b2d). Read-only: it changes nothing.

    py -3.14 scripts/mc_cl1459_ask_carrier.py [--seed N]

The candidate reader lives here only (`candidate_made`): today's `made_provisional`, OR a PROVISIONAL within
80 characters of an R-id in the RULINGS paragraph. The build is the door row's, not this gate's.
"""
from __future__ import annotations

import argparse
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from adaptive_apex.health import governance_interval as G  # noqa: E402

R24 = {"plants": ["P1 none-yet PROVISIONAL R-id line", "P2 R-id PROVISIONAL for his confirm"],
       "twin": "T1 a RATIFIED line reads not made by both readers; T2 a referenced provisional (known over-count)",
       "red": ["P1 and P2 read NOT made by today's made_provisional"],
       "green": ["K1 every reachable row listed unsettled", "K2 every residue row in a named class"],
       "same_path": "governance_interval.assess, with made_provisional patched in this process only",
       "seeds": {"fixed": [1459, 14591], "fresh": "passed as --seed, never run before"}}

LIVE = Path(r"C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod")
READS = ROOT / "research" / "data" / "R-CL1459" / "slice_cl1514_reads.tsv"
_NEAR = re.compile(r"\bPROVISIONAL\b[^.;]{0,80}\bR-[A-Z0-9]+-\d+|\bR-[A-Z0-9]+-\d+\b[^.;]{0,80}\bPROVISIONAL\b")
_ADD = re.compile(r"(?:[Aa]dd(?:endum)?\.?|under)\s+(\d{3,4})")
_ACT = re.compile(r"\.env|elevated|scratch_sweep|rotat|launcher|his act|operator", re.I)
UNRECOMMENDED = {"CL-979", "CL-881", "CL-910", "CL-767"}       # step 1: no recommendation yet (the reads)

P1 = "none yet. PROVISIONAL R-CL9-1, option (a), built for Hussain's review."
P2 = "R-CL9-1 PROVISIONAL (above), for Hussain's confirm."
T1 = 'CL-9 RATIFIED by Hussain, "yes" (R-CL9-1 accepted as built).'
T2 = "none yet. R-CL1223-1's grammar (PROVISIONAL, addendum 1782) is used as it stands."

_TODAY = G.made_provisional

#: Repair, 2026-12-23 (session A13; ARCH-06 §46.3's route, a separate act from any build): the gate is a DATED
#: research gate. Its K1 expected the 2026-12-22 provisionals to read unsettled, and P1/P2 expected the shipped
#: reader to miss the ledger's wording; both describe the world before CL-1523 (A12, c3ad2bd0) and before the
#: blanket confirms of addenda 1923/1926. By default it now replays the world it was scored on, at its results
#: commit; `--rev live` gives today's reading, which is EXPECTED to differ once the fix ships
#: (research/R-CL1459-1-ask-carrier-four-steps.md, section 6).
PINNED_REV = "5ebca047"


def _git_show(rev: str, path: str) -> str:
    import subprocess
    root = Path(__file__).resolve().parents[1]
    return subprocess.run(["git", "-C", str(root), "show", f"{rev}:{path}"], capture_output=True,
                          check=True).stdout.decode("utf-8", "replace")


def _pinned_module(rev: str):
    import types
    m = types.ModuleType("adaptive_apex.health.governance_interval_pinned")
    m.__package__ = "adaptive_apex.health"
    m.__file__ = f"<{rev}:adaptive_apex/health/governance_interval.py>"
    sys.modules[m.__name__] = m
    exec(compile(_git_show(rev, "adaptive_apex/health/governance_interval.py"), m.__file__, "exec"), m.__dict__)
    return m


def candidate_made(line: str) -> bool:
    return _TODAY(line) or bool(_NEAR.search(line))


def _rulings(ledger: str) -> dict:
    out = {}
    for n, body in G._addenda(ledger):
        m = G._RULINGS_LINE.search(body)
        out[n] = " ".join(m.group(1).split()) if m else ""
    return out


def _listed(ledger: str, build_order: str, reader) -> dict:
    G.made_provisional = reader
    try:
        rows = G.assess("2026-12-22", build_order_text=build_order, ledger_text=ledger,
                        queue_items=[], tickets=[])["rows"]
    finally:
        G.made_provisional = _TODAY
    return {r["id"]: r for r in rows}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int)
    ap.add_argument("--rev", default=PINNED_REV,
                    help="replay the world the gate was scored on: the ledger and governance_interval as at this "
                         "commit (default, the results commit); 'live' reads today's ledger and shipped reader")
    a = ap.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    global G, _TODAY
    if a.rev != "live":
        G = _pinned_module(a.rev)
        _TODAY = G.made_provisional
        print(f"world pinned at {a.rev} (ledger and governance_interval as scored); --rev live for today's")
    ok = True
    for name, line, today, cand in (("P1", P1, False, True), ("P2", P2, False, True),
                                    ("T1", T1, False, False), ("T2", T2, False, True)):
        t, c = _TODAY(line), candidate_made(line)
        hit = (t, c) == (today, cand)
        ok &= hit
        print(f"{name}: today={t} candidate={c} {'as pre-registered' if hit else 'NOT AS PRE-REGISTERED'}"
              + (" (known over-count, reported)" if name == "T2" else ""))
    ledger = (_git_show(a.rev, "MILESTONE_LEDGER.md") if a.rev != "live"
              else (LIVE / "MILESTONE_LEDGER.md").read_bytes().decode("utf-8", "replace"))
    from adaptive_apex.alerts.rulings import DEFAULT_VAULT
    bo_p = Path(DEFAULT_VAULT) / G.BUILD_ORDER_REL
    build_order = bo_p.read_bytes().decode("utf-8", "replace") if bo_p.exists() else ""
    rl = _rulings(ledger)
    today_list = _listed(ledger, build_order, _TODAY)
    cand_list = _listed(ledger, build_order, candidate_made)
    print(f"list: today {len(today_list)} ({sum(not r['settled'] for r in today_list.values())} unsettled), "
          f"candidate {len(cand_list)} ({sum(not r['settled'] for r in cand_list.values())} unsettled)")
    rows = [l.rstrip("\n").split("\t") for l in READS.read_bytes().decode("utf-8").splitlines()]
    need = [(r, b) for r, d, b in rows if d == "NEEDS-CARRIER"]
    reach, carried_today, carried, residue, misses = [], 0, [], [], []
    for rid, basis in need:
        adds = [int(x) for x in _ADD.findall(basis)]
        made = [n for n in adds if candidate_made(rl.get(n, ""))]
        unsettled = [n for n in adds if f"ADD-{n}" in cand_list and not cand_list[f"ADD-{n}"]["settled"]]
        if any(f"ADD-{n}" in today_list and not today_list[f"ADD-{n}"]["settled"] for n in adds):
            carried_today += 1
        if made:
            reach.append(rid)
            (carried if unsettled else misses).append(rid)
        else:
            if _ACT.search(basis):
                residue.append((rid, "act"))
            elif rid in UNRECOMMENDED:
                residue.append((rid, "unrecommended"))
            elif adds and not any(_NEAR.search(rl.get(n, "")) for n in adds):
                residue.append((rid, "no R-id PROVISIONAL in its RULINGS"))
            else:
                residue.append((rid, "MISS"))
    k1 = not misses
    k2 = all(c != "MISS" for _, c in residue)
    print(f"K1 reach: {len(reach)} of {len(need)} rows cite an addendum the candidate reads made; "
          f"{len(carried)} listed unsettled; not listed: {misses or 'none'} -> {'PASS' if k1 else 'FAIL'}")
    print(f"   today's list carries {carried_today} of {len(need)}; the candidate's carries {len(carried)}")
    cls = {}
    for rid, c in residue:
        cls.setdefault(c, []).append(rid)
    print(f"K2 residue: {len(residue)}: " + "; ".join(f"{c} {len(v)} ({' '.join(v)})" for c, v in cls.items())
          + f" -> {'PASS' if k2 else 'FAIL'}")
    for seed in R24["seeds"]["fixed"] + ([a.seed] if a.seed is not None else []):
        rng = random.Random(seed)
        ids = [r for r, _ in need]
        share = sorted(sum(rng.choice(ids) in carried for _ in ids) / len(ids) for _ in range(2000))
        print(f"seed {seed}: carried share {len(carried) / len(ids):.3f}, 95% bootstrap "
              f"[{share[50]:.3f}, {share[1949]:.3f}] (decides nothing)")
    verdict = ok and k1 and k2
    print("VERDICT", "GREEN" if verdict else "RED")
    return 0 if verdict else 1


if __name__ == "__main__":
    sys.exit(main())
