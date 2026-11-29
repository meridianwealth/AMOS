"""CL-813 / R-F57-1 step 4 — the confirmatory replication on fresh seeds.

Pre-registered in `research/R-CL813-isus-proxy-experiments.md` section 13
(commit aba6c48f) BEFORE this wrapper was written. It imports the
amendment-1 world, instruments and arms from
`scripts/mc_cl813_split_by_purpose.py` (blob ded17b17, commit ffaa491e) and
changes ONE thing: the seeds, to 13, 17 and 19, which the note had never
run. There is no run-day seed (20261120 was used in sections 11.1 and 11.3).
It reads no store and decides nothing.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "scripts"))

import mc_cl813_split_by_purpose as base                         # noqa: E402

SEEDS = (13, 17, 19)
R24 = dict(base.R24, seeds={"fixed": list(SEEDS),
                            "fresh": "none: a replication on seeds never run"})


def main(argv=None):
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    rows = [r for s in SEEDS for r in base.instruments(s)]
    plants = [r for r in rows if r["world"] == "plant"]
    twins = [r for r in rows if r["world"] == "twin"]
    ok = all(r["alarmed"] for r in plants) and not any(r["alarmed"] for r in twins)
    verdict = (f"MC CL813 SPLIT-BY-PURPOSE REPLICATION instruments "
               f"{'GREEN' if ok else 'RED'}: {sum(r['alarmed'] for r in plants)} of "
               f"{len(plants)} plants alarmed, {sum(r['alarmed'] for r in twins)} of "
               f"{len(twins)} twins")
    rec = {"verdict": verdict, "ok": ok, "seeds": list(SEEDS), "instruments": rows}
    if ok:
        rec["arms"] = {str(s): base.run(s) for s in SEEDS}
        rec["arms_phi_sensitivity"] = {"phi": base.PHI_SENS,
                                       **{str(s): base.run(s, phi=base.PHI_SENS) for s in SEEDS}}
    text = json.dumps(rec, indent=1, default=str)
    if args.out:
        from adaptive_apex.governance import gate_report
        gate_report.write_record(text, args.out)
    print(verdict)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
