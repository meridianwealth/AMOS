"""Which judged rows still stand on the series the loop reads today — and which
do not, and where the series moved (F29 `RESTATED-CACHES`, fault CL-120).

    py -3.14 scripts/restated_trials.py [--cache DIR] [--json]
                                        [--passes PATH] [--failures PATH]

For every judged row (`data/loop_state/bg_passes.jsonl` and
`bg_failures.jsonl`) the row's `data.source` identity is read against the
cache file it names as the file is NOW, with the vintage ledger beside the
cache supplying the old vintage's year blocks
(`adaptive_apex/series/fingerprint.verdict_for_row`):

  SAME        identical bytes
  EXTENDED    the history the judge read is unchanged; the series has new bars
  RESTATED    a year the judge read differs — BACK_ADJUSTED through a year,
              or CORRECTED in named years; `change` says which
  DIFFERS     the digests differ and the old vintage's blocks are not on the
              ledger, so the change cannot be located
  UNRECORDED  the row was written before F29 (no source digest)
  ABSENT      no cache file to compare against
  UNREADABLE  the comparison itself failed; the reason is printed

WRITER GAPS (CL-484). An UNRECORDED row written on or after `F29_FROM` with
no `data` block at all is not a row from before the fingerprint: it is a
judge that writes to these stores without naming its bytes. The summary
counts them by route (`writer_gaps`), so the next such judge is named by the
record. CL-484 was the premium route's 204 hold rows of 2026-10-29.

It RECORDS. It refuses nothing and re-judges nothing: whether a RESTATED
trial is re-judged is the fault row's own *"its own question"*, Hussain's.
Read-only on every store; writes nothing anywhere. No clock enters a figure.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

from adaptive_apex.data_vendors import market_data as md  # noqa: E402
from adaptive_apex.series import fingerprint as fp  # noqa: E402

STATE = os.path.join(REPO, "data", "loop_state")

#: CL-484, R1 — derived from data: F29's build landed on 2026-10-16 (repo
#: 9465cf1, addendum 761), so the first run day every judge could have
#: written the block is the next one; measured 2026-11-03, the timing judge's
#: rows from this day on carry it 174 of 174, and the only rows without one
#: are the premium route's 204 of 2026-10-29.
F29_FROM = "2026-10-17"


def writer_gaps(rows, *, since: str = F29_FROM) -> dict:
    """{route: rows} — judged rows run on or after `since` that carry NO
    `data` key at all, by the route that wrote them (a timing-judge row
    carries none: "creation"). A row whose block says its source could not
    be read is NOT a gap: that is a record of an absence, not its omission."""
    out: Counter = Counter()
    for r in rows:
        if "data" in r or str(r.get("run_on") or "") < since:
            continue
        out[str(r.get("route") or "creation")] += 1
    return dict(out)


def _rows(path: str) -> list:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


def read_verdicts(passes: str, failures: str, cache_dir: str) -> list:
    """One verdict per judged row, in store order (passes, then failures)."""
    out = []
    texts: dict = {}
    for store, path in (("pass", passes), ("fail", failures)):
        for r in _rows(path):
            src = ((r.get("data") or {}).get("source") or {})
            file = src.get("file")
            text = None
            if file:
                p = os.path.join(cache_dir, file)
                if p not in texts:
                    try:
                        with open(p, encoding="utf-8") as fh:
                            texts[p] = fh.read()
                    except OSError:
                        texts[p] = None
                text = texts[p]
            old = md.vintage_record(os.path.join(cache_dir, file), src["digest"]) \
                if file and src.get("digest") else None
            v = fp.verdict_for_row(r, text, old_vintage=old)
            out.append({"store": store, "strategy_id": r.get("strategy_id"),
                        "instrument": r.get("instrument"), "interval": r.get("interval"),
                        "run_on": r.get("run_on"), "file": file,
                        "route": r.get("route") or "creation",
                        "has_block": "data" in r,
                        "source_digest": src.get("digest"),
                        "fetched_on": src.get("fetched_on"), **v})
    return out


def summary(verdicts: list) -> dict:
    counts = Counter(v["verdict"] for v in verdicts)
    kinds = Counter((v.get("change") or {}).get("kind") for v in verdicts
                    if v["verdict"] == "RESTATED")
    gaps = writer_gaps({"run_on": v["run_on"], "route": v.get("route"),
                        **({"data": True} if v.get("has_block") else {})}
                       for v in verdicts)
    return {"rows": len(verdicts), "verdicts": dict(counts),
            "restated_kinds": {k: n for k, n in kinds.items() if k},
            "writer_gaps": gaps,
            "writer_gaps_basis": (f"judged rows run on or after {F29_FROM} "
                                  "carrying no data block, by route (CL-484)"),
            "basis": ("derived from data: every judged row's data.source "
                      "against the cache file it names, as that file is now; "
                      "the vintage ledger supplies the old year blocks")}


def main(argv=None) -> int:
    from adaptive_apex.governance.console import utf8_stdio
    utf8_stdio()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", default=os.path.join(REPO, "data", "cache"))
    ap.add_argument("--passes", default=os.path.join(STATE, "bg_passes.jsonl"))
    ap.add_argument("--failures", default=os.path.join(STATE, "bg_failures.jsonl"))
    ap.add_argument("--json", action="store_true", help="every row's verdict as JSON lines")
    a = ap.parse_args(argv)
    verdicts = read_verdicts(a.passes, a.failures, a.cache)
    s = summary(verdicts)
    if a.json:
        for v in verdicts:
            print(json.dumps(v, ensure_ascii=False))
    print(json.dumps(s, indent=1))
    for v in verdicts:
        if v["verdict"] == "RESTATED":
            ch = v["change"] or {}
            print(f"  RESTATED {v['store']} {v['strategy_id']} {v['instrument']}@{v['interval']} "
                  f"judged {v['run_on']} on {v['fetched_on']}: {ch.get('kind')} "
                  f"years {ch.get('changed_years')}"
                  + (f" through {ch['through']}" if ch.get("through") else ""))
    for route, n in sorted(s["writer_gaps"].items()):
        print(f"  WRITER GAP {route}: {n} judged row(s) since {F29_FROM} name no bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
