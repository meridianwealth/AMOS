#!/usr/bin/env python3
"""liveness_map.py — page-by-page: what is LIVE from the backend, what is
still the fixture ([SIM]), and what is live-but-partial.

GENERATED, never hand-audited: joins three sources that already exist —
  1. design/apex_design.yaml     — which page consumes which L key
  2. state/L.json                — which keys the backend ACTUALLY emitted,
                                   and how stale the emit is
  3. contract/WORKSHEET.md       — each key's wiring status + CR pointers
A key counts as PARTIAL when it is live but its value still says
"not reporting" or "store absent" somewhere inside — live plumbing,
honest absence. Run it any time; it reads the estate as it is now.

Usage:  python scripts/liveness_map.py [--json]
"""

from __future__ import annotations

import json
import os
import re
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESIGN = os.path.join(ROOT, "design", "apex_design.yaml")
STATE = os.path.join(ROOT, "state", "L.json")
WORKSHEET = os.path.join(ROOT, "contract", "WORKSHEET.md")

#: consumed_by tokens -> the page name a human sees in the nav.
PAGE_NAMES = {
    "home": "Overview (Home)", "trade": "Trade terminal",
    "money": "Money", "analytics": "Analytics", "crew": "Crew",
    "parts": "Parts (Ch02 registry)", "strat": "Strategies",
    "strat(shim)": "Strategies", "look": "Look (markets/fabric)",
    "rules": "Rules", "work": "Work (Ch06a)", "data": "Data (Ch07)",
    "sharia": "Sharia (Ch08)", "settings": "Settings",
    "calendar": "Calendar", "feed": "Feed (inbox)", "edge": "Edge",
    "gaps": "Gaps", "all": "EVERY page (header/meta)",
}


def design_pages():
    """key -> [pages], from the design YAML's ledger section (parsed, not
    regexed — a regex here silently dropped 'alive' and invented 'topics')."""
    import yaml
    design = yaml.safe_load(open(DESIGN, encoding="utf-8"))
    out = {}
    for key, spec in (design.get("ledger") or {}).items():
        tokens = str(spec.get("consumed_by") or "").split("+")
        out[key] = [t for t in tokens if t]
    return out


def worksheet_status():
    """key -> (status, note) from the worksheet's table rows."""
    out = {}
    for line in open(WORKSHEET, encoding="utf-8"):
        m = re.match(r"\| (\w+) \|[^|]*\|[^|]*\|[^|]*\| *"
                     r"(exists|derivable|missing|wrong-shape) *\|([^|]*)\|",
                     line)
        if m:
            out[m.group(1)] = (m.group(2), m.group(3).strip()[:60])
    return out


def main() -> int:
    pages = design_pages()
    status = worksheet_status()
    live, emit_age = {}, None
    if os.path.exists(STATE):
        live = json.load(open(STATE, encoding="utf-8"))
        emit_age = time.time() - os.path.getmtime(STATE)

    rows = []
    for key, page_tokens in sorted(pages.items()):
        if key in live:
            blob = json.dumps(live[key])
            partial = ("not reporting" in blob or "store absent" in blob
                       or "none on record" in blob)
            state = "LIVE·partial" if partial else "LIVE"
        else:
            state = "fixture [SIM]"
        st, note = status.get(key, ("?", ""))
        rows.append((key, page_tokens, state, st, note))

    by_page = {}
    for key, tokens, state, st, note in rows:
        for t in tokens:
            by_page.setdefault(PAGE_NAMES.get(t, t), []).append(
                (key, state, st, note))

    if "--emit-map" in sys.argv:
        # state/page_keys.json: page-token -> [keys], for the bridge's
        # liveness overlay (the bridge is stdlib-only and cannot parse
        # YAML itself; this file is generated data, regenerate on any
        # design change).
        out = {}
        for key, tokens in pages.items():
            for t in tokens:
                out.setdefault(t, []).append(key)
        dest = os.path.join(ROOT, "state", "page_keys.json")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(out, fh, indent=1, sort_keys=True)
        print(f"wrote {dest} ({len(out)} page tokens)")
        return 0

    if "--json" in sys.argv:
        print(json.dumps({p: [{"key": k, "state": s, "worksheet": w,
                               "note": n} for k, s, w, n in ks]
                          for p, ks in sorted(by_page.items())}, indent=1))
        return 0

    stale_note = ""
    if emit_age is not None and emit_age > 2 * 3600:
        stale_note = (f"  !! EMIT IS {emit_age/3600:.1f}h OLD — 'LIVE' "
                      "below means live-wired, not freshly emitted")
    print(f"PAGE LIVENESS — emit age "
          f"{'n/a (no state/L.json)' if emit_age is None else f'{emit_age/60:.0f} min'}"
          + stale_note)
    n_live = sum(1 for r in rows if r[2].startswith("LIVE"))
    print(f"{n_live} of {len(rows)} keys live-wired; "
          f"{len(rows) - n_live} fixture-fed [SIM]\n")
    for page in sorted(by_page):
        ks = by_page[page]
        lv = sum(1 for _, s, _, _ in ks if s.startswith("LIVE"))
        print(f"== {page} — {lv}/{len(ks)} live ==")
        for k, s, w, note in sorted(ks, key=lambda x: (x[1], x[0])):
            extra = f"  ({note})" if note and s != "LIVE" else ""
            print(f"  {k:<12} {s:<14} worksheet:{w}{extra}")
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
