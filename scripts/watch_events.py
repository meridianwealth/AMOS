"""Operator event watcher — one line per occurrence, on stdout, for the
three things Hussain asked to be told about (2026-09-17):

  red        a health-checker receipt lands RED
  targeting  the fabric rewrites data/prospecting/targeting_table.json
  pass       the creation loop writes a row to bg_passes.jsonl

Each mode prints its BASELINE once (so silence is legible: you know what
it started from), then one line per new occurrence, flushed immediately.
Runs until killed.

WHY --state EXISTS (2026-09-17). A watcher that must be RE-ARMED on a
timer reprints its baseline on every arm, so the operator is told the
same unchanged number all day and a real event is buried in it. With
--state the watermark is persisted: an arm whose watermark matches the
file says NOTHING, and an arm that finds it moved says so explicitly,
which is the one case the gap between arms could have hidden. Without
--state the behaviour is exactly as before and nothing is written.

    python scripts/watch_events.py red --interval 30 --state /tmp/red.json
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


def _persist(state_path, key, value) -> None:
    """Write the watermark down.

    Called at arm time AND every time the watermark advances in the live
    loop. Writing only at arm time was a real defect, found in use on
    2026-09-18: the loop reported a targeting-table change, advanced its
    in-memory digest, left the FILE holding the startup value, and the
    next arm re-reported the same change as if it had happened while
    unwatched. A watermark that is not written when it moves is not a
    watermark.
    """
    if not state_path:
        return
    sp = pathlib.Path(state_path)
    try:
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(json.dumps({key: value}), encoding="utf-8")
    except OSError:
        pass


def _baseline(state_path, key, value, first_msg, moved_msg):
    """Print the baseline only when it is NEWS.

    Returns nothing; it decides whether to speak. No state path means
    always speak, which is the pre-existing contract.
    """
    if not state_path:
        _say(first_msg)
        return
    sp = pathlib.Path(state_path)
    prior = None
    if sp.exists():
        try:
            prior = json.loads(sp.read_text(encoding="utf-8")).get(key)
        except (json.JSONDecodeError, OSError):
            prior = None
    if prior is None:
        _say(first_msg)
    elif prior != value:
        _say(moved_msg.format(prior=prior))
    _persist(state_path, key, value)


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


def watch_red(interval: float, state: str = "") -> None:
    seen = sum(1 for r in _rows(LEDGER) if r.get("outcome") in ("RED", "ERROR"))
    _baseline(state, "red", seen,
              f"[baseline] {seen} RED/ERROR receipt(s) in the harness ledger",
              "RED COUNT MOVED WHILE UNWATCHED: {prior} -> " + str(seen)
              + " RED/ERROR receipt(s)")
    while True:
        seen = _red_tick(seen, state)
        time.sleep(interval)


def _red_tick(seen: int, state: str) -> int:
    """One poll. Emits any new RED/ERROR receipts and returns the new
    watermark, having written it down if it moved."""
    bad = [r for r in _rows(LEDGER) if r.get("outcome") in ("RED", "ERROR")]
    if len(bad) > seen:
        for r in bad[seen:]:
            _say(f"RED {r.get('run_on')} {r.get('checker')} "
                 f"[{r.get('component_label')}] {r.get('question_id')}: "
                 f"{str(r.get('detail'))[:200]}")
        seen = len(bad)
        _persist(state, "red", seen)
    return seen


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


def watch_targeting(interval: float, state: str = "") -> None:
    digest, names, d = _table_state()
    _baseline(state, "targeting", digest,
              f"[baseline] targeting table {digest} — "
              f"{len(names)} rows, generated_on "
              f"{(d or {}).get('generated_on')}",
              "TARGETING TABLE CHANGED WHILE UNWATCHED: {prior} -> "
              + str(digest) + f", now {len(names)} rows, generated_on "
              f"{(d or {}).get('generated_on')}")
    while True:
        digest, names = _targeting_tick(digest, names, state)
        time.sleep(interval)


def _targeting_tick(digest, names, state):
    """One poll. Emits a rewrite of the targeting table and returns the
    new (digest, names), having written the digest down if it moved."""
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
        _persist(state, "targeting", digest)
    return digest, names


def watch_pass(interval: float, state: str = "") -> None:
    seen = len(_rows(PASSES))
    _baseline(state, "pass", seen,
              f"[baseline] {seen} final pass(es) on record",
              "*** FINAL PASSES ARRIVED WHILE UNWATCHED: {prior} -> "
              + str(seen) + " on record ***")
    while True:
        seen = _pass_tick(seen, state)
        time.sleep(interval)


def _pass_tick(seen: int, state: str) -> int:
    """One poll. Emits any new final passes and returns the new
    watermark, having written it down if it moved."""
    rows = _rows(PASSES)
    if len(rows) > seen:
        for r in rows[seen:]:
            _say(f"*** FINAL PASS {r.get('strategy_id')} — "
                 f"{r.get('family')} on {r.get('instrument')} "
                 f"@{r.get('interval')} (run_on {r.get('run_on')}); "
                 f"kc1 {r.get('kc1_ratio')}, kc4 p {r.get('kc4_spa_p')}, "
                 f"g2 {r.get('g2_creation_score')} ***")
        seen = len(rows)
        _persist(state, "pass", seen)
    return seen


def main() -> int:
    for _stream in (sys.stdout, sys.stderr):   # UTF-8 on a pipe (CL-981); stdlib-only script
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding='utf-8', errors='backslashreplace')
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("red", "targeting", "pass"))
    ap.add_argument("--interval", type=float, default=30.0)
    ap.add_argument("--state", default="",
                    help="persist the watermark here so a RE-ARM is silent "
                         "unless it actually moved")
    a = ap.parse_args()
    {"red": watch_red, "targeting": watch_targeting,
     "pass": watch_pass}[a.mode](a.interval, a.state)
    return 0


if __name__ == "__main__":
    sys.exit(main())
