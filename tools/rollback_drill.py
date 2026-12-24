r"""ROLLBACK DRILL and RELEASE PAIR (F119 / CL-1303, CL-1302). Reads; never rolls back, adopts or stops a loop.

    py -3.14 tools/rollback_drill.py read
    py -3.14 tools/rollback_drill.py run  [--with-loops] [--budget 180] [--candidate COMMIT] [--on DATE]

`read` prints tonight's reading: the static legs (the previous release verifies, its interpreter verifies, the
swap rehearsed on a COPY of the state and chain) and the pair (the newest one-pass run of the current and the
previous release since the current was adopted, loop by loop). `run --with-loops` first asks
`tools/release.py inventory` for one pass per loop of the PREVIOUS release (not adopted, so hermetic on its own
commit, CL-960) and of the CURRENT release's commit (`--hermetic`), each on its own release interpreter, then
reads. About 15 loops x the budget each, on an estate copy: run it when the machine is free.

`--candidate COMMIT` is the shadow before an adoption (CL-1302): one pass per loop of the candidate and of the
current release, compared, every loop the candidate fails that the current runs named. It decides nothing:
adoption stays `tools/release.py adopt` on its ruled authority.

A run's summary is written once under `artifacts/rollback_drill/` through `gate_report.write_record`.
`adaptive_apex/governance/rollback_drill.py` carries the rules; the nightly reads the same reading as
`HC.release.rollback` (born in shadow).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from adaptive_apex.governance import live_root as LR          # noqa: E402
from adaptive_apex.governance import release_env as RE        # noqa: E402
from adaptive_apex.governance import rollback_drill as D      # noqa: E402


def _live() -> Path:
    return LR.live_root(ROOT)


def _inventory(args, python: str) -> int:
    cmd = [sys.executable, str(ROOT / "tools" / "release.py"), "inventory", *args, "--python", python]
    print("  $ " + " ".join(cmd[1:]), flush=True)
    return subprocess.run(cmd, cwd=str(_live())).returncode


def _python_of(release_root: Path) -> str:
    ln = RE.launch_python(release_root, sys.executable)
    return ln.python or sys.executable


def _print(r: dict) -> int:
    for leg in r["legs"]:
        print(f"  leg: {leg}")
    worst = "GREEN"
    for f in r["findings"]:
        print(f"  {f.level}: {f.text}")
        if f.level == D.RED or (f.level == D.AMBER and worst != D.RED):
            worst = f.level
    print(f"ROLLBACK READING: {worst}")
    return {"GREEN": 0, D.AMBER: 1, D.RED: 2}[worst]


def cmd_read(a) -> int:
    on = a.on or dt.date.today().isoformat()
    return _print(D.reading(_live(), on=on))


def cmd_run(a) -> int:
    live = _live()
    on = a.on or dt.date.today().isoformat()
    state = LR.release_state(live)
    rd = LR.releases_dir(live)
    cur = state.get("current")
    if not cur:
        raise SystemExit("no release is current: nothing to drill")
    cst = LR.stamp(rd / cur) or {}
    budget = ["--budget", str(a.budget)]
    if a.with_loops or a.candidate:
        print(f"current {cur}: one pass per loop, HERMETIC on its commit {cst.get('commit', '')[:12]}")
        _inventory(["--hermetic", cst["commit"], *budget], _python_of(rd / cur))
    if a.candidate:
        cand = a.candidate
        print(f"candidate {cand[:12]}: one pass per loop, HERMETIC (the shadow before adoption, CL-1302)")
        _inventory(["--hermetic", cand, *budget], _python_of(rd / cur))
        crec = D.records_of(live, cst.get("commit", ""), on)
        krec = D.records_of(live, cand, on)
        if not crec or not krec:
            raise SystemExit("a run produced no record: nothing compared")
        rows = D.compare(crec[-1][1], krec[-1][1])
        worse = {n: v for n, v in rows.items() if v[0] in (D.OTHER_FAILS, D.MISSING_IN_OTHER)}
        for n, (v, eb, eo) in rows.items():
            print(f"  {n:16s} {v:16s} current {eb!s:22s} candidate {eo}")
        print(f"SHADOW: the candidate fails {len(worse)} loop(s) the current release runs"
              + (f": {sorted(worse)}" if worse else "") + f" ({D.SHADOW_SCOPE})")   # CL-1302, O3
        _record(live, on, {"kind": "shadow_pair", "current": cur, "candidate": cand,
                           "scope": D.SHADOW_SCOPE,
                           "rows": {n: list(v) for n, v in rows.items()}})
        return 1 if worse else 0
    if a.with_loops:
        prev = state.get("previous")
        if prev:
            print(f"previous {prev}: one pass per loop (not adopted, so hermetic on its own commit, CL-960)")
            _inventory([prev, *budget], _python_of(rd / prev))
    r = D.reading(live, on=on)
    rc = _print(r)
    _record(live, on, {"kind": "rollback_drill", "current": cur, "previous": state.get("previous"),
                       "legs": r["legs"], "findings": [[f.level, f.text] for f in r["findings"]]})
    return rc


def _record(live: Path, on: str, body: dict) -> None:
    from adaptive_apex.governance import gate_report
    tag = dt.datetime.now().strftime("%H%M%S")                # recorded only, never compared
    body = dict(body, on=on)
    path = live / "artifacts" / "rollback_drill" / f"{on}T{tag}.json"
    print(f"record: {gate_report.write_record(json.dumps(body, indent=1, sort_keys=True), path)}")


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio  # CL-853
    utf8_stdio()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("read"); r.add_argument("--on"); r.set_defaults(fn=cmd_read)
    u = sub.add_parser("run"); u.add_argument("--on"); u.add_argument("--with-loops", action="store_true")
    u.add_argument("--budget", type=float, default=180.0); u.add_argument("--candidate")
    u.set_defaults(fn=cmd_run)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
