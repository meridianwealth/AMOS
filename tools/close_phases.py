r"""Where did the closes' hours go: tests (T), gates (G), red cause, or something no stamp names? (F237 / CL-891)

    py -3.14 tools/close_phases.py                 # every run on the close queue's record
    py -3.14 tools/close_phases.py --since 2026-11-20
    py -3.14 tools/close_phases.py --run F45-20261120T113405Z-315
    py -3.14 tools/close_phases.py --json
    py -3.14 tools/close_phases.py --probes --since 2026-12-24   # CL-1540 O4: inside each red-cause probe

Reads, and never writes, the close queue's record and each run's output file
under the live root. The reading is `adaptive_apex/governance/close_phases.py`:
a phase with both stamps has seconds; a phase the close ended inside has a
FLOOR ("at least"); a phase with no stamp is NOT READ and is never shown as 0.

A close written before CL-891 stamps `verify` and `red cause` only (and before
CL-878, nothing). Those runs are counted and listed as unsplit; they are never
added into the T and G totals.

`--probes` (F345 / CL-1540 O4, R-CL1540 RULED, ledger addendum 2047) reads
instead the one line each timed red-cause probe prints
(`close_phases.probe_line`): where a probe's time went, by phase, over all
probes and over the probes of an hour or more. A phase a probe never reached is
counted as not read, never as 0; a share is over the probes that read it.

Exit 0 always: this reports, it gates nothing.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:                                  # pragma: no cover
    sys.path.insert(0, str(REPO))

from adaptive_apex.governance import close_phases as CP        # noqa: E402
from adaptive_apex.governance import close_queue as CQ         # noqa: E402

ORDER = ("verify", "T", "T rerun at head", "G", "G head", "G base", "G attribution", "red cause")


def output_text(run: dict, runs_dir: Path) -> str:
    """A run's output. The started row names the file by its full path at the time; the file is looked for
    there and then by name under the live record's own folder (a release or a moved tree changes the prefix)."""
    name = run.get("output")
    if not name:
        return ""
    for p in (Path(name), runs_dir / Path(name).name):
        try:
            return p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    return ""


def hours(s) -> str:
    return "not read" if s is None else f"{s / 3600:.2f} h"


def run_line(run: dict, s: dict) -> str:
    bits = []
    for k in ORDER:
        if k in s["seconds"]:
            bits.append(f"{k} {hours(s['seconds'][k])}")
        elif k in s["at_least"]:
            bits.append(f"{k} AT LEAST {hours(s['at_least'][k])} (ended inside it)")
        elif k in s["open"]:
            bits.append(f"{k} started {s['open'][k]}, not finished")
    for k in sorted(set(s["seconds"]) - set(ORDER)):
        bits.append(f"{k} {hours(s['seconds'][k])}")
    if s["unread"]:
        bits.append("not read: " + ", ".join(s["unread"]))
    return (f"  {run['id']} run{run['attempt']} {run['outcome'] or 'RUNNING'} "
            f"(started {run['started']}): " + "; ".join(bits))


#: CL-1540 O4, chosen a priori: the ruling's question is where an HOUR-long probe goes (R-CL1540 step 1: median
#: 3,964 s a probe on the reds over an hour), so the long probes are reported apart at one hour. A reporting cut
#: only; nothing reads it to decide.
LONG_PROBE_S = 3600.0


def probe_block(title: str, tot: dict) -> list:
    """The lines for one set of probes: each phase's hours, its share of the probes that read it, its median."""
    out = [f"  {title} ({tot['probes']}): {hours(tot['total_seconds'])} in all; results "
           + ", ".join(f"{k} {v}" for k, v in sorted(tot["by_result"].items()))]
    bits, unread = [], []
    for k in CP.PROBE_PHASES:
        ph = tot["phases"][k]
        name = CP.PROBE_NAMES[k]
        if not ph["read"]:
            unread.append(name)
            continue
        share = f"{100 * ph['share']:.1f}%" if ph["share"] is not None else "share not read"
        bits.append(f"{name} {hours(ph['seconds'])} ({share}), median {ph['median']:.0f} s"
                    + (f", read on {ph['read']} of {tot['probes']}" if ph["read"] != tot["probes"] else ""))
    out += [f"    {b}" for b in bits]
    if unread:
        out.append("    not read on any probe: " + ", ".join(unread))
    return out


def probe_report(texts) -> list:
    """CL-1540 O4: the probe phases of many runs' outputs, as printed lines."""
    texts = list(texts)
    probes = [p for t in texts for p in CP.read_probes(t)]
    with_line = sum(1 for t in texts if CP.read_probes(t))
    out = [f"PROBE PHASES: {len(probes)} probe(s) in {with_line} of {len(texts)} run(s); "
           f"{len(texts) - with_line} run(s) print no probe line (no red, or written before CL-1540)"]
    if not probes:
        out.append("  no probe line on this record: where a probe's time goes is NOT READ yet")
        return out
    out += probe_block("all probes", CP.probe_total(probes))
    long = [p for p in probes if p["seconds"].get("total", 0.0) >= LONG_PROBE_S]
    if long:
        out += probe_block("probes of an hour or more", CP.probe_total(long))
    else:
        out.append("  probes of an hour or more (0): none on this record")
    return out


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", help="only runs started on or after this date (YYYY-MM-DD)")
    ap.add_argument("--run", help="only this close id")
    ap.add_argument("--root", help="the live root (default: the estate's)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--probes", action="store_true", help="CL-1540 O4: the phases inside each red-cause probe")
    a = ap.parse_args(argv)
    record = CQ.record_path(a.root)
    runs_dir = record.parent / Path(CQ.RUNS_REL).name
    rows = []
    for run in CP.runs(CQ.read(record)):
        if a.since and (run["started"] or "") < a.since:
            continue
        if a.run and run["id"] != a.run:
            continue
        text = output_text(run, runs_dir)
        rows.append((run, CP.split(text, ended=run["ended"]), bool(text)))
    if a.probes:
        texts = [output_text(run, runs_dir) for run, _s, has in rows if has]
        if a.json:
            probes = [p for t in texts for p in CP.read_probes(t)]
            print(json.dumps({"runs_read": len(texts), "probes": probes, "total": CP.probe_total(probes)},
                             indent=1, sort_keys=True))
        else:
            print("\n".join(probe_report(texts)))
        return 0
    tot = CP.total(s for _r, s, has in rows if has)
    if a.json:
        print(json.dumps({"runs": [{**r, "phases": s, "output_read": has} for r, s, has in rows], "total": tot},
                         indent=1, sort_keys=True))
        return 0
    missing = sum(not has for _r, _s, has in rows)
    print(f"CLOSE PHASES: {len(rows)} run(s) on the record; {missing} with no output file to read; "
          f"{tot['split_runs']} stamp T apart from G (CL-891); {tot['unsplit_runs']} do not")
    if tot["split_runs"]:
        sec = tot["seconds"]
        print("  over the runs that split: " + "; ".join(f"{k} {hours(sec[k])}" for k in ORDER if k in sec))
        t, g = sec.get(CP.T), sec.get(CP.G)
        if t is not None and g is not None:
            print(f"  T against G, finished phases only: T {hours(t)}, G {hours(g)} "
                  f"({'G' if g > t else 'T'} is the larger)")
        elif t is not None:
            print(f"  T {hours(t)}; no run on this record has FINISHED a G phase, so T against G is not read yet")
        for k, n in sorted(tot["killed_inside"].items()):
            print(f"  ended inside {k}: {n} run(s), at least {hours(tot['at_least'][k])} more (a floor, not added)")
    else:
        print("  no run on this record stamps T apart from G: which of them the hours went to is NOT READ")
    for run, s, has in rows:
        if has and (CP.T in s["seconds"] or CP.T in s["at_least"] or a.run or a.since):
            print(run_line(run, s))
    return 0


if __name__ == "__main__":                                     # pragma: no cover
    sys.exit(main())
