"""Operator event watcher — one line per occurrence, on stdout, for the
three things Hussain asked to be told about (2026-09-17):

  red        a health-checker receipt lands RED
  targeting  the fabric rewrites data/prospecting/targeting_table.json
  pass       the creation loop writes a row to bg_passes.jsonl

Each mode prints its BASELINE once (so silence is legible: you know what
it started from), then one line per new occurrence, flushed immediately.
Runs until killed. Reads only; writes nothing.

    python scripts/watch_events.py red --interval 30
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
LEDGER = REPO / "data" / "health" / "harness_ledger.jsonl"
TABLE = REPO / "data" / "prospecting" / "targeting_table.json"
PASSES = REPO / "data" / "loop_state" / "bg_passes.jsonl"


def _say(msg: str) -> None:
    print(msg, flush=True)


def _rows(path: pathlib.Path) -> list:
    if not path.exists():
        return []
    out = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return out


def watch_red(interval: float) -> None:
    seen = sum(1 for r in _rows(LEDGER) if r.get("outcome") in ("RED", "ERROR"))
    _say(f"[baseline] {seen} RED/ERROR receipt(s) in the harness ledger")
    while True:
        rows = _rows(LEDGER)
        bad = [r for r in rows if r.get("outcome") in ("RED", "ERROR")]
        if len(bad) > seen:
            for r in bad[seen:]:
                _say(f"RED {r.get('run_on')} {r.get('checker')} "
                     f"[{r.get('component_label')}] {r.get('question_id')}: "
                     f"{str(r.get('detail'))[:200]}")
            seen = len(bad)
        time.sleep(interval)


def _table_state():
    if not TABLE.exists():
        return None, set(), None
    raw = TABLE.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()[:12]
    try:
        d = json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        return digest, set(), None
    rows = d.get("rows") or []
    return digest, {str(r.get("instrument")) for r in rows}, d


def watch_targeting(interval: float) -> None:
    digest, names, d = _table_state()
    _say(f"[baseline] targeting table {digest} — "
         f"{len(names)} rows, generated_on {(d or {}).get('generated_on')}")
    while True:
        new_digest, new_names, nd = _table_state()
        if new_digest and new_digest != digest:
            added = sorted(new_names - names)
            dropped = sorted(names - new_names)
            _say(f"TARGETING TABLE CHANGED {digest} -> {new_digest}: "
                 f"{len(new_names)} rows "
                 f"(generated_on {(nd or {}).get('generated_on')}); "
                 f"+{len(added)} {added[:6]}{'...' if len(added) > 6 else ''} "
                 f"-{len(dropped)} {dropped[:6]}{'...' if len(dropped) > 6 else ''}")
            digest, names = new_digest, new_names
        time.sleep(interval)


def watch_pass(interval: float) -> None:
    seen = len(_rows(PASSES))
    _say(f"[baseline] {seen} final pass(es) on record")
    while True:
        rows = _rows(PASSES)
        if len(rows) > seen:
            for r in rows[seen:]:
                _say(f"*** FINAL PASS {r.get('strategy_id')} — "
                     f"{r.get('family')} on {r.get('instrument')} "
                     f"@{r.get('interval')} (run_on {r.get('run_on')}); "
                     f"kc1 {r.get('kc1_ratio')}, kc4 p {r.get('kc4_spa_p')}, "
                     f"g2 {r.get('g2_creation_score')} ***")
            seen = len(rows)
        time.sleep(interval)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("red", "targeting", "pass"))
    ap.add_argument("--interval", type=float, default=30.0)
    a = ap.parse_args()
    {"red": watch_red, "targeting": watch_targeting,
     "pass": watch_pass}[a.mode](a.interval)
    return 0


if __name__ == "__main__":
    sys.exit(main())
