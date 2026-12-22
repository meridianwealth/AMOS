r"""The PRODUCER of the point-in-time breadth cache: the S&P 500 roster and change
log, and every member's daily adjusted close, departed members included.

F14 / CL-858 and CL-811 (2026-11-20). THE GAP, NAMED BEFORE BUILDING (R3)
==========================================================================
**What is missing:** a producer. `scripts/rebuild_breadth_pit.py --fetch` wrote
the cache once, by hand, on 2026-08-24, and nothing has written it since.

**What the system does in its absence** (measured 2026-11-20,
`research/R-CL858-breadth-pit-refresh.md` section 5): the price half ends
2026-08-21, so `research/pit_companion.compute` reads DEFERRED on every live
replay window and the ruled survivorship comparison (F199 / CL-58 option (b))
has never produced a figure on a live row; the roster half is the page as it
stood on 2026-08-24, so `runtime/cross_asset_panel.refresh` computes breadth
after that day over a roster that no longer changes.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
* **It writes under the aux data folder, never over the frozen original.** The
  original under the artifacts folder is append-only (CLAUDE.md S6) and stays
  byte for byte as the record of what the August runs read. The live copy is
  seeded from it once and extended from there, as `aux_feeds` does for its
  four series.
* **An incremental ask never mixes two adjustment bases.** The closes are
  ADJUSTED, so a split or a dividend restates a name's whole history. Each
  ask re-reads the last `OVERLAP_DAYS` already held; only if every re-read
  close equals the held one are the new bars appended. If any differs, or
  none could be compared, the name's whole history is fetched again, the
  replaced file is KEPT, and the restatement is a row of the vintage record.
  Appending a post-split bar to a pre-split history would read as a real
  halving of the price.
* **F47 / CL-1508 (2026-12-22): a late event before the overlap is seen too.**
  The vendor re-bases only the history BEFORE an event, so one it adds or
  corrects late, dated before the overlap, leaves the overlap unchanged. Each
  ask therefore also re-reads the HEAD (the first `OVERLAP_DAYS` held), which
  lies before every event in the held span; a differing or uncompared head is
  a restatement like any other (`head_reading`). Measured on the live store
  2026-12-22: 33 of 807 names (25 alive) differed at the head only
  (`research/R-CL1508-late-event-head.md`). Not reached, stated: a departed
  name is never asked again, and an event inside the vendor's 4-decimal
  rounding at the head.
* **Readers see a pass only when it is complete.** One marker row is written
  LAST per pass with the day the pass reached (`through`); the reader's
  "how far does the cache reach" is that row, never the newest bar of
  whichever name happened to be written first.
* **A name that stopped reporting is not asked again** (delisted, acquired:
  dead for the right reason), and a name the vendor has never served is asked
  again only when the roster itself was re-read.
* **A re-read roster is checked before it replaces the held one.** A page
  that no longer parses, reaches less far back, or ends earlier than the one
  held is refused and recorded; the held one stands. Every accepted page is
  also kept under its own date.
* **Never a forming bar:** a pass asks through the day BEFORE the caller's
  UTC day.

THE POLICY, EACH NUMBER WITH ITS BASIS (R1)
============================================
``OVERLAP_DAYS = 7`` — chosen a priori: a week of calendar days holds at
least one trading day already held, across a weekend and a holiday, so there
is always a close to compare.
``ROSTER_MAX_AGE_DAYS = 7`` — chosen a priori: the change log is dated by
effective day, so a weekly re-read bounds roster drift at a week where it was
88 days on 2026-11-20. PROVISIONAL (R-CL858-1): this is the creation loop's
sweep start asking Wikipedia for two pages a week.
``PRICE_START`` and ``WINDOW_START`` are `scripts/rebuild_breadth_pit.py`'s
own, read from its record, not re-chosen. The alive window is
`aux_feeds.ALIVE_WITHIN_DAYS`.

DETERMINISM: no clock is read. `now` is the caller's orchestration moment.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Dict, List, Optional, Tuple

DIR_REL = os.path.join("data", "aux", "breadth_pit")
FROZEN_REL = os.path.join("artifacts", "breadth_pit_cache")
WIKI = "_wikitext"
REPLACED = "_replaced"
#: Not a `.json`: every `*.json` in this folder is a name's price file to its readers.
SEEDED = "_seeded.marker"
REFRESHES = "refreshes.csv"
VINTAGES = "vintages.jsonl"
REFRESH_COLS = ["through", "asked", "extended", "restated", "new", "failed",
                "dead", "roster"]

OVERLAP_DAYS = 7
ROSTER_MAX_AGE_DAYS = 7
PRICE_START = date(2010, 1, 1)
WINDOW_START = "2011-01-01"

PAGES = ("List_of_S&P_500_companies", "Historical_components_of_the_S&P_500")


def _page_file(page: str) -> str:
    """`scripts/rebuild_breadth_pit.py`'s own file name for a page."""
    return page.replace("/", "_").replace("&", "and") + ".wikitext"


def _name_file(ticker: str) -> str:
    return ticker.replace(".", "_") + ".json"


def live_dir(root: str) -> str:
    return os.path.join(root, DIR_REL)


def _refresh_rows(folder: str) -> Dict[str, Dict[str, str]]:
    from adaptive_apex.data_vendors import aux_feeds as AF
    return AF._read_wide(os.path.join(folder, REFRESHES))[1]


def through(folder: str) -> Optional[str]:
    """The day the newest COMPLETE pass reached, or None where the folder has
    no pass on record (the frozen original)."""
    rows = _refresh_rows(folder)
    if not rows:
        return None
    return rows[max(rows)].get("through") or None


def resolve(root: str) -> str:
    """The folder a reader should open: the live copy once one pass has
    completed, else the frozen original. Never raises."""
    live = live_dir(root)
    try:
        if through(live):
            return live
    except Exception:                                   # noqa: BLE001
        pass
    return os.path.join(root, FROZEN_REL)


def stamp(folder: str) -> Tuple[str, int]:
    """What changes when a pass completes: the folder and its marker's size."""
    p = os.path.join(folder, REFRESHES)
    return folder, (os.path.getsize(p) if os.path.exists(p) else -1)


# -- the store -----------------------------------------------------------------
def _write(path: str, text: str) -> None:
    from adaptive_apex.data_vendors import aux_feeds as AF
    AF._durable_write(path, text)


def _record(root: str, row: dict) -> None:
    from adaptive_apex.data_vendors import aux_feeds as AF
    AF._append(root, os.path.join(DIR_REL, VINTAGES), row)


def _read_name(folder: str, ticker: str) -> Optional[Dict[str, float]]:
    """A name's held closes; None where the file is missing, empty or a
    recorded error."""
    p = os.path.join(folder, _name_file(ticker))
    if not os.path.exists(p):
        return None
    try:
        with open(p, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or not data or "__error__" in data:
        return None
    return data


def seed(root: str) -> dict:
    """Copy the frozen original into the live folder, once. The marker is
    written last, so a killed seed is seeded again from the start."""
    live, frozen = live_dir(root), os.path.join(root, FROZEN_REL)
    marker = os.path.join(live, SEEDED)
    if os.path.exists(marker):
        return {"seeded": False}
    copied = 0
    if os.path.isdir(frozen):
        for base, _dirs, files in os.walk(frozen):
            rel = os.path.relpath(base, frozen)
            for name in sorted(files):
                with open(os.path.join(base, name), "rb") as fh:
                    body = fh.read()
                dst = os.path.join(live, name) if rel == "." else os.path.join(live, rel, name)
                _write(dst, body.decode("utf-8"))
                copied += 1
    _write(marker, json.dumps({"from": FROZEN_REL.replace(os.sep, "/"),
                               "files": copied}))
    return {"seeded": True, "files": copied}


# -- the roster ----------------------------------------------------------------
def _held_opener(folder: str) -> Callable[[str], str]:
    def opener(page: str) -> str:
        with open(os.path.join(folder, WIKI, _page_file(page)), encoding="utf-8") as fh:
            return fh.read()
    return opener


def _membership(folder: str):
    from adaptive_apex.data_vendors import index_membership as im
    return im.load(_held_opener(folder))


def _roster_read_on(folder: str) -> Optional[str]:
    """The newest day a roster page was accepted into this folder, from the
    dated copies' own names."""
    wiki = os.path.join(folder, WIKI)
    if not os.path.isdir(wiki):
        return None
    days = []
    for name in os.listdir(wiki):
        parts = name.rsplit(".", 2)
        if len(parts) == 3 and parts[2] == "wikitext":
            try:
                date.fromisoformat(parts[1])
            except ValueError:
                continue
            days.append(parts[1])
    return max(days) if days else None


def restated_past(old, new, through: str) -> dict:
    """What an accepted re-read moves in the PAST: on every month-end from the
    later of the two horizons up to `through` (the held page's read day), the
    names the held and the new roster disagree on. R-CL858-1 part (1),
    PROVISIONAL under Hussain's direction of ledger 0766b79b
    (research/R-CL858-1-roster-read.md, step 3): the reader still reads the
    newest roster, which the research measured to be the better one (60
    member-months unserved against 89); this row says what moved, so a figure
    computed on the older roster can be found. A record, never a refusal."""
    start = max(old.horizon, new.horizon)
    days, names, worst = [], set(), 0
    y, m = int(start[:4]), int(start[5:7])
    while True:
        nxt = date(y + (m == 12), m % 12 + 1, 1)
        end = (nxt - timedelta(days=1)).isoformat()
        if end > through:
            break
        diff = set(old.members_on(end)) ^ set(new.members_on(end))
        if diff:
            days.append(end)
            names |= diff
            worst = max(worst, len(diff))
        y, m = nxt.year, nxt.month
    return {"month_ends_moved": len(days), "first": days[0] if days else None,
            "last": days[-1] if days else None, "max_names_moved": worst,
            "names": sorted(names)[:60], "through": through}


def refresh_roster(root: str, today: date, fetch: Callable[[str], str]) -> dict:
    """Re-read both pages when the held copy is older than the roster's
    maximum age; accept them only if they parse and reach no less far."""
    from adaptive_apex.data_vendors import index_membership as im
    live = live_dir(root)
    read_on = _roster_read_on(live)
    if read_on is not None and (today - date.fromisoformat(read_on)).days < ROSTER_MAX_AGE_DAYS:
        return {"fetched": False, "why": f"read {read_on}"}
    texts = {page: fetch(page) for page in PAGES}

    def new_opener(page: str) -> str:
        return texts[page]
    new = im.SP500Membership(im.fetch_current(new_opener), im.fetch_changes(new_opener))
    try:
        old = _membership(live)
    except Exception:                                   # noqa: BLE001
        old = None
    if old is not None:
        old_last = max(c.effective for c in old._changes)
        new_last = max(c.effective for c in new._changes)
        if new.horizon > old.horizon or new_last < old_last:
            why = (f"the page read {today} reaches {new.horizon} to {new_last}; the held one "
                   f"reaches {old.horizon} to {old_last}. Refused, the held one stands")
            _record(root, {"kind": "roster_refused", "on": today.isoformat(), "why": why})
            return {"fetched": True, "accepted": False, "why": why}
    if old is not None:
        moved = restated_past(old, new, read_on or max(c.effective for c in old._changes))
        if moved["month_ends_moved"]:
            _record(root, dict(moved, kind="roster_restated", on=today.isoformat(),
                               held_read_on=read_on))
    for page, text in texts.items():
        base = _page_file(page)
        _write(os.path.join(live, WIKI, base[:-len(".wikitext")] + f".{today.isoformat()}.wikitext"), text)
        _write(os.path.join(live, WIKI, base), text)
        _record(root, {"kind": "roster", "on": today.isoformat(), "page": page,
                       "digest": hashlib.sha256(text.encode("utf-8")).hexdigest()[:16],
                       "bytes": len(text.encode("utf-8"))})
    return {"fetched": True, "accepted": True, "members": len(new._current),
            "changes": len(new._changes)}


# -- the prices ----------------------------------------------------------------
def _ask(adapter, ticker: str, start: date, end: date) -> Dict[str, float]:
    """One name's adjusted closes from the vendor. A share class is asked
    under the vendor's hyphen FIRST (measured 2026-10-19: BF.B and BRK.B
    answer under BF-B and BRK-B), because the adapter reads a dot as an
    exchange suffix and would ask for `BRK` on an exchange called `B`; the
    roster's own spelling is the fallback."""
    last_exc: Optional[Exception] = None
    for code in dict.fromkeys((ticker.replace(".", "-"), ticker)):
        try:
            bars = adapter.fetch_ohlcv(code, start, end, expect_delisting=True)
            return {b.date.isoformat(): float(b.adjusted_close) for b in bars}
        except Exception as exc:                        # noqa: BLE001
            last_exc = exc
    raise last_exc if last_exc is not None else RuntimeError("no spelling tried")


def vendor_symbol(ticker: str) -> str:
    """The vendor's `.US` code for a roster ticker, as the split records are
    filed (`data/cache/splits/BRK-B_US_splits.csv`): a share class's dot (the
    roster's BRK.B) or underscore (the volume store's BRK_B) is the vendor's
    hyphen. F47 / CL-1480."""
    return ticker.replace(".", "-").replace("_", "-") + ".US"


def head_reading(adapter, held: Dict[str, object], ask, code: str) -> Tuple[List[str], List[str]]:
    """F47 / CL-1508: re-read the HEAD of a held history, its first
    `OVERLAP_DAYS` (the overlap's own number, not a new one), and compare it
    with what is held. Returns (dates compared, dates that differ), in order.

    Why the head: the vendor re-bases only the history BEFORE an event (EODHD:
    "on a new event all adjusted prices BEFORE it change, those after stay the
    same"), so an event it adds or corrects late, dated before the overlap,
    leaves the overlap unchanged. The head is before every event in the held
    span, so any such re-base moves it. `ask(adapter, code, start, end)` answers
    {date: value} or [(date, *values)]; `held` is {date: value-or-tuple}.
    Raises what the vendor raised."""
    first = date.fromisoformat(min(held))
    served = ask(adapter, code, first, first + timedelta(days=OVERLAP_DAYS))
    if not isinstance(served, dict):
        served = {r[0]: tuple(r[1:]) for r in served}
    both = sorted(d for d in served if d in held)
    return both, [d for d in both if served[d] != held[d]]


def _dump(data: Dict[str, float]) -> str:
    return json.dumps({d: data[d] for d in sorted(data)})


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def refresh_name(root: str, ticker: str, end: date, adapter, *, run_on: str) -> str:
    """One name, one of: "new", "extended", "current", "restated". Raises
    what the vendor raised."""
    live = live_dir(root)
    path = os.path.join(live, _name_file(ticker))
    held = _read_name(live, ticker)
    if held is None:
        fresh = _ask(adapter, ticker, PRICE_START, end)
        if not fresh:
            _write(path, "{}")
            return "current"
        _write(path, _dump(fresh))
        return "new"
    last = max(held)
    served = _ask(adapter, ticker, date.fromisoformat(last) - timedelta(days=OVERLAP_DAYS), end)
    both = sorted(d for d in served if d in held)
    differs = [d for d in both if served[d] != held[d]]
    why = "differs" if differs else "uncompared"
    if both and not differs:
        # F47 / CL-1508: the overlap cannot see an event the vendor adds or
        # corrects LATE, dated before it (only the history BEFORE an event is
        # re-based). The head lies before every event in the held span, so it
        # is re-based by any of them: re-read it too.
        h_both, h_differs = head_reading(adapter, held, _ask, ticker)
        if h_both and not h_differs:
            added = {d: v for d, v in served.items() if d > last}
            if not added:
                return "current"
            _write(path, _dump({**held, **added}))
            return "extended"
        why = "head_differs" if h_differs else "head_uncompared"
        both, differs = h_both, h_differs
    # A re-read close differs from the held one, or nothing could be compared:
    # the history was restated (or cannot be shown not to have been). Fetch it
    # whole, and keep what it replaces.
    fresh = _ask(adapter, ticker, PRICE_START, end)
    if not fresh:
        raise RuntimeError(f"{ticker}: the vendor restated and then served no history; the held file stands")
    before = _dump(held)
    after = _dump(fresh)
    _write(os.path.join(live, REPLACED, f"{_name_file(ticker)[:-5]}.{run_on}.json"), before)
    _write(path, after)
    _record(root, {"kind": "restated", "on": run_on, "ticker": ticker, "why": why,
                   "first_differing": differs[0] if differs else None,
                   "compared": len(both), "digest_before": _digest(before),
                   "digest_after": _digest(after), "bars_before": len(held),
                   "bars_after": len(fresh)})
    return "restated"


# -- reused symbols (F14 / CL-917, R-CL917-1, RATIFIED 2026-11-20) -------------
#: A departed member's symbol can be reused by a later, unrelated listing, and
#: the vendor then serves the NEW listing under the plain code. Measured on the
#: frozen cache: 36 of the 318 tickers removed since 2011 held another listing's
#: prices (research/R-CL917-reused-symbols.md). Ruled by Hussain, "the ones
#: which are ready are ratified" (ledger 6d451fde):
#:   (1) a held series that BEGINS after its ticker's last removal is not the
#:       member's: it is moved aside and kept, and the member is a named gap;
#:   (2) the departed company's own series is asked once under the vendor's
#:       delisted code and held under the member's name only if it has a bar in
#:       the 30 calendar days up to and including the removal day.
#: The two are one mechanism: the third simulation round measured that (1)
#: without (2) gains nothing. The 30 days are `aux_feeds.ALIVE_WITHIN_DAYS`,
#: read. NOT handled, stated: a symbol reused INSIDE one file (a series that
#: starts before the removal, stops, and resumes with another company: NFX, NVLS
#: and WIN on the measured cache); a symbol reused more than twice; the delisted
#: suffix is the vendor's convention as its tutorial states it, not its API
#: reference.
REUSED = "_reused.marker"           # not `.json`: every `*.json` here is a price file
OLD_SUFFIX = "_old"


def last_removals(m) -> Dict[str, str]:
    """{ticker: its last removal day} for every ticker the change log removes
    and that is not a member again (now, or by a later addition)."""
    removed: Dict[str, List[str]] = {}
    added: Dict[str, List[str]] = {}
    for c in m._changes:
        if c.removed:
            removed.setdefault(c.removed, []).append(c.effective)
        if c.added:
            added.setdefault(c.added, []).append(c.effective)
    out = {}
    for t, days in removed.items():
        last = max(days)
        if t in m._current or any(d > last for d in added.get(t, ())):
            continue
        out[t] = last
    return out


def has_bar_by_removal(closes: Dict[str, float], removed: str) -> bool:
    """The date test: a bar in the 30 calendar days up to and including the
    removal day. Whichever listing traded under the symbol on the member's last
    day in the index is the member."""
    from adaptive_apex.data_vendors import aux_feeds as AF
    lo = (date.fromisoformat(removed) - timedelta(days=AF.ALIVE_WITHIN_DAYS)).isoformat()
    return any(lo <= d <= removed for d in closes)


def read_reused(folder: str) -> Dict[str, dict]:
    p = os.path.join(folder, REUSED)
    if not os.path.exists(p):
        return {}
    try:
        with open(p, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def reconcile_reused(root: str, names, removals: Dict[str, str], end: date, adapter, *,
                     run_on: str) -> dict:
    """Settle every reused symbol among `names`, once each. Returns the settled
    set (never asked under the plain code again) and this pass's counts."""
    live = live_dir(root)
    settled = read_reused(live)
    counts: Counter = Counter()
    changed = False
    for t in names:
        if t in settled or t not in removals:
            continue
        held = _read_name(live, t)
        if held is None or min(held) <= removals[t]:
            continue
        removed = removals[t]
        body = _dump(held)
        kept = os.path.join(live, REPLACED, f"{_name_file(t)[:-5]}.reused.{run_on}.json")
        _write(kept, body)
        row = {"removed": removed, "set_aside_on": run_on, "set_aside_first": min(held),
               "set_aside_last": max(held), "set_aside_bars": len(held),
               "set_aside_digest": _digest(body)}
        code = t.replace(".", "-") + OLD_SUFFIX
        try:
            served = _ask_code(adapter, code, PRICE_START, end)
        except Exception as exc:                        # noqa: BLE001
            served, row["asked_error"] = {}, f"{type(exc).__name__}: {str(exc)[:80]}"
        row["asked"] = code
        row["asked_bars"] = len(served)
        if served and min(served) <= removed and has_bar_by_removal(served, removed):
            _write(os.path.join(live, _name_file(t)), _dump(served))
            row["outcome"] = "restored"
            counts["restored"] += 1
        else:
            _write(os.path.join(live, _name_file(t)), "{}")
            row["outcome"] = "named_gap"
            counts["named_gap"] += 1
        settled[t] = row
        changed = True
        _record(root, dict(row, kind="reused_symbol", on=run_on, ticker=t))
    if changed:
        # Written after every name it lists, so a killed pass settles the rest
        # on the next one; a name already rewritten is caught again by its date.
        _write(os.path.join(live, REUSED), json.dumps(settled, sort_keys=True))
    return {"settled": set(settled), "counts": dict(counts)}


def _ask_code(adapter, code: str, start: date, end: date) -> Dict[str, float]:
    """One code exactly as given: the delisted code has one spelling."""
    bars = adapter.fetch_ohlcv(code, start, end, expect_delisting=True)
    return {b.date.isoformat(): float(b.adjusted_close) for b in bars}


def produce(root: str, now: datetime, *, adapter=None,
            wikitext: Optional[Callable[[str], str]] = None) -> dict:
    """One pass: seed once, re-read the roster when it is due, extend every
    name still reporting, and write the marker row last."""
    from adaptive_apex.data_vendors import aux_feeds as AF
    from adaptive_apex.data_vendors import index_membership as im
    today = now.astimezone(timezone.utc).date()
    run_on, end = today.isoformat(), today - timedelta(days=1)
    live = live_dir(root)
    out = dict(seed(root))
    try:
        roster = refresh_roster(root, today, wikitext or im._wikitext)
    except Exception as exc:                            # noqa: BLE001
        # The publisher being down or a page not parsing must not stop the
        # price pass: the held roster stands, and the failure is a row.
        roster = {"fetched": True, "accepted": False,
                  "why": f"{type(exc).__name__}: {str(exc)[:160]}"}
        _record(root, {"kind": "roster_failed", "on": run_on, "why": roster["why"]})
    out["roster"] = roster
    m = _membership(live)
    names = sorted(set(m._current) | set(m.departures_between(WINDOW_START, run_on)))
    # F355 / CL-1482: every fetch passes the per-scope gate (`aux`), whoever supplied the handle
    from adaptive_apex.data_vendors import verification_gate as _vg
    adapter = _vg.scoped(adapter, _vg.AUX) if adapter is not None else AF._eodhd()
    # CL-917, R-CL917-1 (RATIFIED): a reused symbol is settled BEFORE any name is
    # asked, so its plain code is never asked again for a departed member.
    reused = reconcile_reused(root, names, last_removals(m), end, adapter, run_on=run_on)
    out["reused"] = reused["counts"]
    held_last = {}
    for t in names:
        h = _read_name(live, t)
        if h is not None:
            held_last[t] = max(h)
    newest = max(held_last.values()) if held_last else None
    counts: Counter = Counter()
    failed: Dict[str, str] = {}
    for t in names:
        if t in reused["settled"]:
            counts["reused_settled"] += 1           # never asked under the plain code
            continue
        last = held_last.get(t)
        if last is None and not roster.get("accepted"):
            counts["unserved_not_asked"] += 1       # asked only with a new roster
            continue
        if last is not None and newest is not None and (
                date.fromisoformat(newest) - date.fromisoformat(last)).days > AF.ALIVE_WITHIN_DAYS:
            counts["dead"] += 1
            continue
        counts["asked"] += 1
        try:
            counts[refresh_name(root, t, end, adapter, run_on=run_on)] += 1
        except Exception as exc:                        # noqa: BLE001
            failed[t] = f"{type(exc).__name__}: {str(exc)[:80]}"
    lasts = Counter()
    for t in names:
        h = _read_name(live, t)
        if h is not None:
            lasts[max(h)] += 1
    # The day the pass reached: the newest last-bar day that at least half of
    # the names still reporting hold. A few names ahead or behind do not move it.
    reached = None
    if lasts:
        top = max(lasts)
        alive = sum(n for d, n in lasts.items()
                    if (date.fromisoformat(top) - date.fromisoformat(d)).days <= AF.ALIVE_WITHIN_DAYS)
        running = 0
        for d in sorted(lasts, reverse=True):
            running += lasts[d]
            if running * 2 >= alive:
                reached = d
                break
    out["verification"] = adapter.verification()
    out.update(names=len(names), asked=counts["asked"], extended=counts["extended"],
               restated=counts["restated"], new=counts["new"], current=counts["current"],
               dead=counts["dead"], unserved_not_asked=counts["unserved_not_asked"],
               failed=len(failed), failed_sample=dict(list(failed.items())[:5]),
               through=reached)
    if reached is None:
        raise RuntimeError("no name holds a bar after the pass; no marker row written")
    rows = _refresh_rows(live)
    rows[run_on] = {"through": reached, "asked": counts["asked"],
                    "extended": counts["extended"], "restated": counts["restated"],
                    "new": counts["new"], "failed": len(failed), "dead": counts["dead"],
                    "roster": "read" if roster.get("accepted") else "held"}
    AF._write_wide(os.path.join(live, REFRESHES), REFRESH_COLS, rows)
    return out
