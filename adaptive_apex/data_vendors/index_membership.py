"""S&P 500 membership as it stood on a past date — reconstructed, not assumed.

**THE GAP, NAMED BEFORE THE BUILD (R3).** `sp500_breadth_daily.csv` is built
from *"all 503 tickers in the CURRENT (2026) S&P 500 constituent list"*, applied
retroactively across 2015-2026. Its own README calls that out honestly — *"a
survivorship-bias-style approximation, not a measurement"* — and records that
point-in-time constituents were *"confirmed unavailable from both EODHD and
IBKR"*.

**Both statements are true and the conclusion drawn from them was not.** No
VENDOR sells it to us, but the membership CHANGES are published: Wikipedia's
`Historical components of the S&P 500` carries 409 dated rows of additions and
removals. Current membership plus a change log reconstructs membership at any
past date by walking the changes backwards. That route was never tried.

**What the biased series does to a result:** breadth measured over today's
survivors counts only companies that made it. Every firm that was in the index
in 2015 and fell out by 2026 — the bankruptcies, the acquisitions, the
decliners — is absent, so the advance/decline ratio is computed over a
population selected for having survived. A breadth thrust looks more reliable
than it was, which is the one direction that matters for a signal whose whole
job is confirming market strength.

**The tell is in the data.** 503 of 503 tickers succeeding with zero failures
reads as a quality signal and is the fingerprint of the defect. The daily count
rises from a 458 mean over the first 250 days to 499.6 over the last — that
drift is today's members that had not yet listed in 2015, not membership
turnover.

WHAT THIS DOES THAT NO CHECK REQUIRES
======================================
**IT REPORTS THE RECONSTRUCTION'S OWN HORIZON.** The change log starts in 2011,
so membership before then cannot be rebuilt and `members_on` refuses rather
than returning today's list with a shrug. A reconstruction that silently
degrades into the bias it exists to remove is worse than no reconstruction.

**IT KEEPS THE REMOVED, NOT JUST THE COUNT.** `departures_between` names which
tickers left and when, because a breadth builder needs to FETCH those names —
including delisted ones — and a count cannot be fetched.

**IT CARRIES THE CHANGE LOG AS DATA, NOT AS A SNAPSHOT.** Rebuilding from the
log means a later correction to Wikipedia's history propagates; caching a
derived membership table would freeze one reading of it.

DETERMINISM
===========
No clock: every query takes an explicit `as_of`. Ordering is by effective date
then ticker, so two runs over one cache agree exactly.

SOURCE
======
Wikipedia, `List of S&P 500 companies` (current roster, with each member's
date added) and `Historical components of the S&P 500` (dated additions and
removals). Free, no key. **Not an authoritative index vendor** — see
`RECONSTRUCTION_CAVEAT`.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from dataclasses import dataclass
from typing import Optional

WIKI_API = "https://en.wikipedia.org/w/api.php"
CURRENT_PAGE = "List_of_S&P_500_companies"
CHANGES_PAGE = "Historical_components_of_the_S&P_500"

#: **Carried onto every reconstruction and not optional.** Wikipedia is a
#: secondary source maintained by volunteers, not S&P's own index record. It
#: is materially better than applying today's list backwards — which is the
#: alternative actually in use — and it is not a licensed constituent feed.
RECONSTRUCTION_CAVEAT = (
    "RECONSTRUCTED from Wikipedia's current roster plus its dated change log, "
    "not sourced from an index vendor. Wikipedia's change history is "
    "community-maintained: a change it omits leaves that name wrongly in or "
    "out of the reconstruction. This is a large improvement on applying the "
    "CURRENT list retroactively (the prior method, which is survivorship "
    "bias by construction) and is NOT equivalent to S&P's own record. Any "
    "result resting on it should say so."
)


#: Changes a year must carry to count as COVERED by the log rather than
#: merely sampled by it. See `SP500Membership.horizon`.
#:
#: R1 — BASIS: derived from data, named. Measured against the live log on
#: 2026-08-24 (407 rows). Every completed year from 2011 carries 16-30
#: changes; every year before it carries 13 or fewer (2010: 11, 2009: 13,
#: 2008: 8, 2007: 11), and 1977-1993 are absent entirely. The cliff sits
#: between 13 and 16, so the threshold does.
#:
#: **A first draft used 10 and was wrong in the direction that matters.** It
#: admitted 2009 and 2010 on 13 and 11 recorded changes against a real index
#: turnover of roughly 20-25 names a year — years the log has heard of and
#: does not cover, reconstructed from half their changes and returned as
#: though whole. 15 is about two thirds of true turnover: a year below it
#: has demonstrably missed changes, whatever else is true of it.
MIN_CHANGES_PER_COVERED_YEAR = 15


class MembershipUnavailable(Exception):
    """Membership cannot be reconstructed for the date asked."""


@dataclass(frozen=True)
class IndexChange:
    """One dated membership change. Either side may be empty."""

    effective: str            # ISO date
    added: str                # ticker, or ""
    removed: str              # ticker, or ""
    reason: str = ""


def _wikitext(page: str, opener=None) -> str:
    if opener is not None:
        return opener(page)
    url = (f"{WIKI_API}?action=parse&format=json&prop=wikitext"
           f"&page={urllib.parse.quote(page, safe='')}")
    request = urllib.request.Request(
        url, headers={"User-Agent": "AdaptiveApex-research/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode())["parse"]["wikitext"]["*"]


_MONTHS = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July",
     "August", "September", "October", "November", "December"], start=1)}


def _iso(raw: str) -> Optional[str]:
    """Wikipedia dates are prose. Returns None rather than guessing."""
    raw = re.sub(r"\[\[|\]\]|<[^>]+>", "", raw).strip()
    m = re.search(r"([A-Z][a-z]+)\s+(\d{1,2}),?\s+(\d{4})", raw)
    if m and m.group(1) in _MONTHS:
        return f"{m.group(3)}-{_MONTHS[m.group(1)]:02d}-{int(m.group(2)):02d}"
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", raw)
    return m.group(0) if m else None


def _cells(row: str) -> list:
    """Split one wikitable row into cleaned cell strings."""
    out = []
    for part in re.split(r"\n\|\||\n\||\|\|", row):
        # **THE TICKER LIVES INSIDE A TEMPLATE, so unwrap before stripping.**
        # The roster writes `{{NyseSymbol|MMM}}`, and a cleaner that deletes
        # templates wholesale takes the ticker with it — which it did: the
        # first version parsed 3 tickers out of 503 and produced a
        # "reconstructed" S&P 500 with 172 members in 2015. Nothing about
        # those numbers looked like a parse failure; they looked like a
        # result.
        text = re.sub(r"\{\{\s*\w*Symbol\s*\|\s*([A-Z][A-Z.\-]{0,6})\s*\}\}",
                      r"\1", part)
        text = re.sub(r"\{\{[^}]*\}\}", " ", text)
        text = re.sub(r"<ref[^>]*>.*?</ref>|<ref[^>]*/>", " ", text,
                      flags=re.S)
        text = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", text)
        text = re.sub(r"<[^>]+>", " ", text)
        out.append(text.strip(" |\n"))
    # **INTERIOR EMPTY CELLS ARE LOAD-BEARING AND DROPPING THEM WAS A
    # SURVIVORSHIP BUG.** This returned `[c for c in out if c != ""]` until
    # 2026-08-24. The change log's columns are
    # `date | added | added-name | removed | removed-name | reason`, and a
    # REMOVAL WITH NO REPLACEMENT leaves the two added cells empty:
    #
    #     || June 30, 2026 || || || CAG || [[Conagra Brands]] || Market cap...
    #
    # Compacting that row shifts every later cell left, so `cells[1]` — the
    # ADDED column — reads CAG, and a company that LEFT the index is recorded
    # as having JOINED it. The walk backwards then discards it before that
    # date instead of restoring it, and the name disappears from every
    # historical roster. 41 of 407 rows took that path, among them Conagra,
    # Eastman, Gap, CarMax, Macy's, VF Corp, Vornado and Dentsply.
    #
    # It is the exact bias this module exists to remove, reintroduced by its
    # own parser, and it was invisible from the inside: the rosters were the
    # right SIZE and every ticker in them was real. Only a cross-reference
    # against an independently-sourced membership history exposed it.
    #
    # Leading empties are split artefacts (`|| date` yields one before the
    # first cell) and are dropped; interior ones are data and are kept.
    while out and out[0] == "":
        out.pop(0)
    while out and out[-1] == "":
        out.pop()
    return out


def fetch_changes(opener=None) -> list:
    """Every dated addition/removal, oldest first."""
    wikitext = _wikitext(CHANGES_PAGE, opener)
    table = wikitext.split("{|", 1)[-1]
    changes = []
    for row in table.split("\n|-")[1:]:
        cells = _cells(row)
        if len(cells) < 2:
            continue
        effective = _iso(cells[0])
        if effective is None:
            continue            # header or malformed row — skipped, not guessed
        def ticker(idx):
            if idx >= len(cells):
                return ""
            v = cells[idx].strip()
            return v if re.fullmatch(r"[A-Z][A-Z.\-]{0,6}", v) else ""
        changes.append(IndexChange(effective=effective, added=ticker(1),
                                   removed=ticker(3),
                                   reason=cells[5] if len(cells) > 5 else ""))
    changes.sort(key=lambda c: (c.effective, c.added, c.removed))
    return changes


def fetch_current(opener=None) -> set:
    """Today's roster."""
    wikitext = _wikitext(CURRENT_PAGE, opener)
    table = wikitext.split("{|", 1)[-1]
    members = set()
    for row in table.split("\n|-")[1:]:
        cells = _cells(row)
        if cells and re.fullmatch(r"[A-Z][A-Z.\-]{0,6}", cells[0].strip()):
            members.add(cells[0].strip())
    return members


class SP500Membership:
    """Membership on any date the change log reaches.

    Built by walking changes BACKWARDS from the current roster: a name added
    on date D was not a member before D, and a name removed on D was.
    """

    def __init__(self, current: set, changes: list):
        if not current:
            raise MembershipUnavailable("the current roster is empty")
        if not changes:
            raise MembershipUnavailable(
                "no change log — without it every date returns today's "
                "roster, which is the survivorship bias this exists to remove")
        self._current = set(current)
        self._changes = sorted(changes, key=lambda c: c.effective)

    @property
    def horizon(self) -> str:
        """Earliest date reconstructable — **measured, not the first row.**

        The first row is dated 1976-07-01 and returning that would be the
        module's own defect wearing its fix: `members_on("1980-01-01")` would
        answer, confidently, with something close to today's roster, because
        the log records 2 changes in 1976 and nothing at all for 1977-1993.
        A reconstruction is only as deep as its log is DENSE, and depth of
        coverage is not the same quantity as age of the oldest entry.

        So density is measured. The horizon is the start of the earliest year
        from which every following year is covered — the last year in the log
        excepted, because it is partial by construction (the log ends where
        the present does) and requiring it to be dense would drag the horizon
        forward every January.

        Derived from the log itself, so a later improvement to Wikipedia's
        history moves the horizon without anyone editing a constant.
        """
        years = {}
        for change in self._changes:
            years[change.effective[:4]] = years.get(change.effective[:4], 0) + 1
        if not years:                       # unreachable: __init__ refuses
            raise MembershipUnavailable("no changes")

        ordered = sorted(years)
        partial = ordered[-1]               # the in-progress year
        earliest = partial
        for year in reversed(ordered[:-1]):
            if years[year] < MIN_CHANGES_PER_COVERED_YEAR:
                break
            earliest = year
        return f"{earliest}-01-01"

    @property
    def coverage_note(self) -> str:
        """What the horizon is, and why it is not the log's oldest row.

        Carried so a result resting on the reconstruction can state its own
        depth rather than implying the log's full range.
        """
        return (f"membership reconstructable from {self.horizon}; the log's "
                f"oldest row is {self._changes[0].effective} but the years "
                f"before the horizon are too sparsely recorded to rebuild "
                f"from ({MIN_CHANGES_PER_COVERED_YEAR}+ changes/year "
                f"required). {RECONSTRUCTION_CAVEAT}")

    def members_on(self, as_of: str) -> frozenset:
        """Roster as of `as_of`. **Refuses beyond the log's horizon.**"""
        if as_of < self.horizon:
            raise MembershipUnavailable(
                f"the change log starts {self.horizon}; membership on "
                f"{as_of} cannot be reconstructed. Returning today's roster "
                "would silently reinstate the survivorship bias this module "
                "exists to remove.")
        members = set(self._current)
        for change in reversed(self._changes):
            if change.effective <= as_of:
                break
            # Undo it: an addition after `as_of` was not yet a member; a
            # removal after `as_of` still was.
            if change.added:
                members.discard(change.added)
            if change.removed:
                members.add(change.removed)
        return frozenset(members)

    def departures_between(self, start: str, end: str) -> frozenset:
        """Tickers that LEFT the index in the window.

        These are the names a survivorship-free rebuild must fetch and the
        biased build omits entirely — including delisted ones.
        """
        return frozenset(c.removed for c in self._changes
                         if c.removed and start <= c.effective <= end)


def load(opener=None) -> SP500Membership:
    """Fetch both pages and build the reconstruction."""
    return SP500Membership(fetch_current(opener), fetch_changes(opener))
