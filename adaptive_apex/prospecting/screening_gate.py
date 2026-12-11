"""The screen-on-touch compliance gate — IN the loop, not before it.

**THE GAP, NAMED BEFORE THE BUILD (R3).** The rule is "do not trade
instruments deemed FAIL by the Sharia screen", not "trade only what was
pre-screened". The compliance package can SCREEN (crypto §8 pathway, the
equity v1 table) but nothing routes a touched instrument through the ruled
lookup order — fail shelves first, then the pass bucket, then screen-now —
with both verdicts cached so nothing is re-fetched in either direction.
What the system does in its absence: every caller re-derives eligibility
per touch, and an unscreened instrument is silently excluded, which is the
posture P-R6 explicitly forbids.

THE RULED LOOKUP ORDER (P-R6, verbatim in effect)
==================================================
1. FAIL bucket first: `rejected_permanent`, or `rejected_ratio` not yet
   rectified -> do not proceed; the allocator moves on. A FAIL is a ROUTING
   EVENT, never an error — nothing here raises on one.
2. PASS bucket: verdict inside its validity window -> proceed, no re-screen.
3. Neither -> screen NOW via the asset class's screener; the verdict is
   written to the correct shelf with date and basis, forever.

FOUR BUCKETS, ONE EXTRA STATE, AND Q5'S FAIL-CLOSED POSTURE
============================================================
`pending_screen` is not a FAIL shelf and not a PASS: it holds instruments the
current machinery cannot rule on — equities outside the certified v1 table
(no ratio data source: EODHD fundamentals 403, per `equity_screen.py`'s own
header), §8 Group B research-only crypto, assets §8 does not cover. Sentinel
statistics on them are allowed (zero KC4); the targeting table refuses them
at its own constructor (addendum 163 Q5). When the ratio adapter lands,
pending rows are screened on next touch — the bucket empties by machinery,
not by edit.

DETERMINISM: no clock. `on` (the touch date) is threaded through every call;
validity windows compare supplied dates as ISO strings.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Optional

from adaptive_apex.compliance import crypto_screening
from adaptive_apex.compliance.equity_screen import RATIO_GAP, TABLE
from adaptive_apex.governance.locked_append import open_append

STORE_VERSION = 1

APPROVED = "approved"
PENDING = "pending_screen"
REJECTED_PERMANENT = "rejected_permanent"
REJECTED_RATIO = "rejected_ratio"
BUCKETS = (APPROVED, PENDING, REJECTED_PERMANENT, REJECTED_RATIO)


class ScreeningGateMisuse(Exception):
    """The gate was asked to record something the rulings forbid."""


@dataclass(frozen=True)
class ScreenVerdict:
    instrument: str
    venue: str
    bucket: str
    #: R1 — the ground of the verdict, never blank.
    basis: str
    screened_on: str
    #: PASS verdicts only: last date (inclusive) the verdict answers for.
    #: None on a pass means the caller must supply one — an open-ended pass
    #: is refused; fail shelves carry None by design (permanent, or
    #: quarterly-event re-screen handled by touch).
    valid_until: Optional[str] = None

    def __post_init__(self):
        if self.bucket not in BUCKETS:
            raise ScreeningGateMisuse(
                f"{self.instrument}: bucket {self.bucket!r} is not one of {BUCKETS}"
            )
        for name in ("instrument", "venue", "basis", "screened_on"):
            if not (getattr(self, name) or "").strip():
                raise ScreeningGateMisuse(
                    f"{self.instrument or '<blank>'}: {name} is required non-blank (R1)"
                )
        if self.bucket == APPROVED and not (self.valid_until or "").strip():
            raise ScreeningGateMisuse(
                f"{self.instrument}: an APPROVED verdict without valid_until is "
                "an open-ended pass — P-R6 requires the validity window"
            )


class ScreeningBuckets:
    """The cached verdicts, keyed (instrument, venue). Persistence follows
    the screening_store posture: versioned, count-checked, revalidated."""

    def __init__(self):
        self._verdicts: dict = {}

    def get(self, instrument: str, venue: str) -> Optional[ScreenVerdict]:
        return self._verdicts.get((instrument, venue))

    def put(self, v: ScreenVerdict) -> None:
        key = (v.instrument, v.venue)
        prior = self._verdicts.get(key)
        if prior is not None and prior.bucket == REJECTED_PERMANENT:
            raise ScreeningGateMisuse(
                f"{v.instrument}@{v.venue}: rejected_permanent is never "
                "revisited — an activity rejection does not rectify"
            )
        self._verdicts[key] = v

    def all_verdicts(self) -> tuple:
        return tuple(v for _, v in sorted(self._verdicts.items()))

    def save(self, path) -> int:
        rows = [{
            "instrument": v.instrument, "venue": v.venue, "bucket": v.bucket,
            "basis": v.basis, "screened_on": v.screened_on,
            "valid_until": v.valid_until,
        } for v in self.all_verdicts()]
        payload = {"store_version": STORE_VERSION,
                   "verdict_count": len(rows), "verdicts": rows}
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
        _dr.write_text(p, json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return len(rows)

    @classmethod
    def load(cls, path) -> "ScreeningBuckets":
        p = Path(path)
        if not p.exists():
            raise ScreeningGateMisuse(
                f"{p}: no bucket store at this path — a missing cache is not "
                "an empty cache"
            )
        payload = json.loads(p.read_text(encoding="utf-8"))
        if payload.get("store_version") != STORE_VERSION:
            raise ScreeningGateMisuse(
                f"{p}: store_version {payload.get('store_version')!r}, this "
                f"reader handles {STORE_VERSION}"
            )
        rows = payload.get("verdicts")
        if not isinstance(rows, list) or payload.get("verdict_count") != len(rows):
            raise ScreeningGateMisuse(f"{p}: verdict census disagrees with rows")
        out = cls()
        for d in rows:
            out.put(ScreenVerdict(**d))
        return out


#: A screener: (instrument, venue, on) -> ScreenVerdict. Two exist today.
Screener = Callable[[str, str, str], ScreenVerdict]


class ScreenOnTouchGate:
    def __init__(self, buckets: ScreeningBuckets,
                 screeners: Mapping[str, Screener]):
        self.buckets = buckets
        self.screeners = dict(screeners)

    def route(self, instrument: str, venue: str, asset_class: str,
              on: str) -> ScreenVerdict:
        """The ruled lookup order. Returns the governing verdict; the caller
        reads `.bucket` — APPROVED proceeds, anything else routes on. Never
        raises on a FAIL: a FAIL is information, not an error."""
        cached = self.buckets.get(instrument, venue)
        # 1 — fail shelves first. Permanent never re-screens; ratio re-screens
        # on touch only when its quarterly/event window has lapsed, which v1
        # models as valid_until on the fail row (None = still standing).
        if cached is not None and cached.bucket == REJECTED_PERMANENT:
            return cached
        if cached is not None and cached.bucket == REJECTED_RATIO:
            if cached.valid_until is None or on <= cached.valid_until:
                return cached
        # 2 — pass bucket, inside its validity window.
        if cached is not None and cached.bucket == APPROVED and on <= cached.valid_until:
            return cached
        # 2b — a pending verdict is a cached "cannot rule yet": anti-refetch
        # holds inside its window too; with no window it re-screens on touch,
        # which is how the bucket empties when the ratio adapter lands.
        if (cached is not None and cached.bucket == PENDING
                and cached.valid_until is not None and on <= cached.valid_until):
            return cached
        # 3 — neither: screen NOW.
        screener = self.screeners.get(asset_class)
        if screener is None:
            verdict = ScreenVerdict(
                instrument=instrument, venue=venue, bucket=PENDING,
                basis=(f"no screener registered for asset class "
                       f"{asset_class!r} — fail-closed, awaiting machinery"),
                screened_on=on)
        else:
            verdict = screener(instrument, venue, on)
        self.buckets.put(verdict)
        return verdict


#: F156 / CL-652 — the forex and commodity instruments addenda 136-137 NAMED,
#: spelled as the hand file spells them. The dated ledger entries are the
#: owner (the §8 amendment: the ledger, never a note, records a ratification)
#: and this is a frozen copy of a past act, held against them by
#: tests/test_cl652_screen_basis.py: the ten forex pairs are the register's
#: ten `kind: ratification` rows (addendum 137, "All ten pairs ratified
#: PASS"); the metals are the four spot series addendum 136 names by metal
#: and the trade instruments addendum 137 names by ticker. SGLN is named
#: there too and is absent here only because the universe carries no LSE
#: route for it. PSLV, SPPP and GLTR are named at 137 although their
#: hand-file notes say they entered the FILE by delegated admission 229
#: (addendum 230): both are true, of the verdict and of the membership.
#: An instrument outside this set is never called ratified by name.
RATIFIED_136_137 = frozenset({
    "EURUSD.FOREX", "GBPUSD.FOREX", "USDJPY.FOREX", "USDCHF.FOREX",
    "AUDUSD.FOREX", "NZDUSD.FOREX", "USDCAD.FOREX", "EURGBP.FOREX",
    "USDSGD.FOREX", "USDZAR.FOREX",
    "XAUUSD.FOREX", "XAGUSD.FOREX", "XPTUSD.FOREX", "XPDUSD.FOREX",
    "GLD.US", "SLV.US", "PPLT.US", "PALL.US", "PHYS.US", "PSLV.US",
    "SPPP.US", "CEF.US", "GLTR.US",
})

_RATIFIED_BASIS = "hand-ruled screening (addenda 136-137, ratified)"
_DELEGATED_BASIS = ("delegated admission (addendum 229) under the class rule "
                    "of addendum 137, not among the instruments addenda "
                    "136-137 ratified by name")
_DISCOVERED_BASIS = ("catalogue discovery (addendum 231) under delegated "
                     "admission (addendum 229) and the class rule of "
                     "addendum 137, not ratified by name")


def hand_ruled_screener(hand_entries: Mapping[str, str],
                        pass_valid_until: str, *,
                        discovered: Optional[Mapping[str, str]] = None,
                        ) -> Screener:
    """The commodity and forex route (addendum 228), each approval naming
    the ruling that covers THAT instrument (F156 / CL-652).

    ``hand_entries`` maps symbol -> its universe-file screening note. A note
    beginning "PASS" approves; anything else, including a symbol absent
    from the map, stays PENDING, fail-closed. The screen decides, and the
    BASIS says which record decided it:

    * a symbol in ``RATIFIED_136_137``: the ratified hand ruling, verbatim
      as before;
    * a symbol in ``discovered`` (symbol -> the discovered entry's own
      note): catalogue discovery (addendum 231) under delegated admission
      (addendum 229), with that entry's note;
    * any other PASS: delegated admission (addendum 229). This is the only
      thing a caller passing notes alone can be told truthfully, so an
      un-updated caller can never stamp a ratification again.

    Before this fold every PASS read "ratified at addenda 136-137", which
    named 23 of the instruments it approved."""
    disc = dict(discovered or {})

    def screen(instrument: str, venue: str, on: str) -> ScreenVerdict:
        note = str(hand_entries.get(instrument, ""))
        if note.startswith("PASS"):
            if instrument in RATIFIED_136_137:
                basis = f"{_RATIFIED_BASIS}: {note}"
            elif instrument in disc:
                own = str(disc[instrument] or "").strip()
                basis = f"{_DISCOVERED_BASIS}: {note}" + (
                    f"; {own}" if own else "")
            else:
                basis = f"{_DELEGATED_BASIS}: {note}"
            return ScreenVerdict(
                instrument=instrument, venue=venue, bucket=APPROVED,
                basis=basis, screened_on=on, valid_until=pass_valid_until)
        return ScreenVerdict(
            instrument=instrument, venue=venue, bucket=PENDING,
            basis=(f"no ratified hand ruling for {instrument!r} — "
                   "fail-closed; commodity/forex admissions are ruling "
                   "acts, never defaults"),
            screened_on=on)
    return screen


#: The universe-file classes whose PASS notes this route reads.
UNIVERSE_NOTE_CLASSES = ("commodities", "forex")


def _entries(universe: Optional[Mapping], classes) -> dict:
    out = {}
    for cls in classes:
        for s in (universe or {}).get(cls) or ():
            if isinstance(s, dict) and s.get("symbol"):
                out[str(s["symbol"])] = s
    return out


def universe_screener(hand: Mapping, discovered: Optional[Mapping],
                      pass_valid_until: str) -> Screener:
    """The prospecting tick's commodity and forex screener, built from the
    TWO universe files rather than their merge (F156 / CL-652): the hand
    file senior on any collision (the addendum-210 precedent the merge
    already follows), and every symbol only the discovered file carries
    approved under discovery's own basis and its entry's own note."""
    hand_e = _entries(hand, UNIVERSE_NOTE_CLASSES)
    disc_e = {k: v for k, v in
              _entries(discovered, UNIVERSE_NOTE_CLASSES).items()
              if k not in hand_e}
    notes = {k: str(v.get("screening", ""))
             for k, v in {**disc_e, **hand_e}.items()}
    return hand_ruled_screener(
        notes, pass_valid_until,
        discovered={k: str(v.get("note", "")) for k, v in disc_e.items()})


def rebase_misattributed(buckets: ScreeningBuckets, screener: Screener, *,
                         on: str) -> list:
    """Correct the STANDING approvals that claim a ratification no ruling
    gave (F156 / CL-652), moving nothing a decision reads.

    An APPROVED verdict passes the gate untouched until its window closes
    (step 2 of the lookup order), so a fixed screener alone would leave
    every misattributed row stating "ratified" until the quarter ends. Each
    APPROVED row whose basis carries the ratified prefix while its
    instrument is outside ``RATIFIED_136_137`` is rewritten with the basis
    ``screener`` gives it today; bucket, ``screened_on`` and
    ``valid_until`` are kept, so no window opens or extends, and the prior
    text is kept inside the new basis. An instrument the screener no longer
    approves (in neither universe file today) KEEPS its approval to its own
    expiry, since withdrawal is a different act (`catalogue_discovery.
    withdraw_refused`); its basis says the note's source was not re-read.
    Returns the instruments corrected; a second call corrects nothing."""
    moved = []
    for v in buckets.all_verdicts():
        if (v.bucket != APPROVED or v.instrument in RATIFIED_136_137
                or not v.basis.startswith(_RATIFIED_BASIS)):
            continue
        now = screener(v.instrument, v.venue, on)
        if now.bucket == APPROVED:
            head = now.basis
        else:
            head = (f"approved {v.screened_on} on a PASS note in the "
                    "universe files; not among the instruments addenda "
                    "136-137 ratified by name, and in neither universe "
                    "file today, so the note's source was not re-read")
        buckets.put(ScreenVerdict(
            instrument=v.instrument, venue=v.venue, bucket=v.bucket,
            basis=(f"{head} [basis corrected {on}, F156 / CL-652; prior "
                   f"basis read: {v.basis}]"),
            screened_on=v.screened_on, valid_until=v.valid_until))
        moved.append(v.instrument)
    return sorted(set(moved))


def lapsed_approvals(buckets: ScreeningBuckets, on: str) -> list:
    """F325 / CL-1405, refinement R1: the APPROVED verdicts whose window
    closed before `on` (the window's end is inclusive). A pending row is
    never listed, so a lapsed PASS that re-screens to pending with no
    window is swept once, not on every tick after."""
    return [v for v in buckets.all_verdicts()
            if v.bucket == APPROVED and v.valid_until is not None
            and v.valid_until < on]


def _snapshot_nodes(path) -> list:
    """The nodes of ONE dated universe snapshot: a whole JSON document the
    fabric writes whole (`departures.write_snapshot`), not a line of a row
    store, so `store_read_census`'s per-line rule does not apply. An
    unreadable or malformed snapshot yields no nodes (the next older one
    decides, else venue and spelling)."""
    try:
        nodes = json.loads(Path(path).read_text(encoding="utf-8"))["nodes"]
    except (OSError, ValueError, KeyError, TypeError):
        return []
    return nodes if isinstance(nodes, list) else []


def lapsed_asset_class(instruments, *, snapshot_dir, hand: Mapping) -> dict:
    """F325 / CL-1405, refinement R2: the asset class `route` needs for an
    instrument the tick's snapshot may not carry. The newest dated universe
    snapshot (`universe_u-<date>.json` under `snapshot_dir`) that names it
    decides; where none does, venue and spelling do, on the gate's own
    screener keys: kraken is crypto, `*.FOREX` is forex, a hand-file
    commodity is commodity, anything else equity. No new classifier.
    `instruments` is (instrument, venue) pairs; an unreadable snapshot is
    skipped, and the files are read newest first only until all are found."""
    wanted = {i: venue for i, venue in instruments}
    out: dict = {}
    root = Path(snapshot_dir)
    files = sorted(root.glob("universe_u-*.json"), reverse=True) \
        if root.is_dir() else []
    for p in files:
        if len(out) == len(wanted):
            break
        for n in _snapshot_nodes(p):
            i = n.get("instrument") if isinstance(n, dict) else None
            if i in wanted and i not in out and n.get("asset_class"):
                out[i] = str(n["asset_class"])
    commodities = {str(s.get("symbol")) for s in (hand.get("commodities") or [])
                   if isinstance(s, dict)}
    for i, venue in wanted.items():
        if i in out:
            continue
        if venue == "kraken":
            out[i] = "crypto"
        elif i.endswith(".FOREX"):
            out[i] = "forex"
        elif i in commodities:
            out[i] = "commodity"
        else:
            out[i] = "equity"
    return out


def sweep_lapsed(gate: "ScreenOnTouchGate", on: str, *, snapshot_dir,
                 hand: Mapping) -> list:
    """F325 / CL-1405 (R-CL1405-1, RULED yes by Hussain, ledger addendum
    1701): every Sharia PASS past its window is re-screened at the first
    fabric tick after it, whether or not the fabric still watches the
    instrument (refinements R1-R3 of research/R-CL1405-lapsed-approvals.md,
    reproduced from its gate scripts/mc_cl1405_lapsed_approvals.py).

    Without this, step 2 of the lookup order re-screens a lapsed PASS only
    when something ROUTES it, and only snapshot nodes are routed: an
    approval whose instrument left, or never entered, the snapshot kept its
    PASS forever (74 FOREX mirror spellings on 2026-12-11), so the quarterly
    re-screen (Q16) never ran on it. R3: one shelf, one gate. Each lapsed
    verdict goes through the tick's own `gate.route` on the same buckets,
    so the caller saves the buckets once and the bridge reads the result.
    A re-screen that still finds a PASS note re-approves with the tick's
    window; one that finds none lands where the screener puts it (pending,
    fail-closed). Returns the instruments re-screened, sorted."""
    lap = lapsed_approvals(gate.buckets, on)
    if not lap:
        return []
    cls = lapsed_asset_class([(v.instrument, v.venue) for v in lap],
                             snapshot_dir=snapshot_dir, hand=hand)
    for v in lap:
        gate.route(v.instrument, v.venue, cls[v.instrument], on)
    return sorted(v.instrument for v in lap)


def discovered_aware(base: Screener, notes: Mapping[str, str],
                     pass_valid_until: str) -> Screener:
    """Wrap a class screener so catalogue-DISCOVERED entries (addendum
    231) resolve their ruled notes when the base screener does not know
    the symbol: base verdict wins unless it is PENDING and a PASS note
    exists — then the note's basis approves. FAILs are never overridden;
    unknown symbols without notes stay PENDING, fail-closed."""
    def screen(instrument: str, venue: str, on: str) -> ScreenVerdict:
        v = base(instrument, venue, on)
        note = str(notes.get(instrument, ""))
        if v.bucket == PENDING and note.startswith("PASS"):
            return ScreenVerdict(
                instrument=instrument, venue=venue, bucket=APPROVED,
                basis=f"catalogue discovery (addendum 231): {note}",
                screened_on=on, valid_until=pass_valid_until)
        return v
    return screen


# --- The two v1 screeners -------------------------------------------------

#: Business-activity FAILs in the v1 table are activity-based (riba, alcohol,
#: tobacco, gambling, weapons, entertainment production) -> permanent shelf.
#: No ratio screen runs in-house today (EODHD 403), so `rejected_ratio`
#: starts EMPTY — stated, not hidden.
_EQUITY_VERDICTS = {t[0]: (t[3], t[4]) for t in TABLE}


def equity_screener_v1(pass_valid_until: str) -> Screener:
    """Certified-index route: PASS defers to a real Sharia board's ratio
    screens and carries the membership-verification window the caller
    supplies (quarterly rebalance). Everything outside the table is PENDING —
    Q5's fail-closed posture, with the ratio gap named on every such row."""
    def screen(instrument: str, venue: str, on: str) -> ScreenVerdict:
        hit = _EQUITY_VERDICTS.get(instrument)
        if hit is None:
            return ScreenVerdict(
                instrument=instrument, venue=venue, bucket=PENDING,
                basis=f"outside the certified v1 table; {RATIO_GAP}",
                screened_on=on)
        verdict, note = hit
        if verdict == "PASS":
            return ScreenVerdict(
                instrument=instrument, venue=venue, bucket=APPROVED,
                basis=f"equity_screen v1: {note}", screened_on=on,
                valid_until=pass_valid_until)
        if verdict == "FAIL":
            return ScreenVerdict(
                instrument=instrument, venue=venue,
                bucket=REJECTED_PERMANENT,
                basis=f"equity_screen v1 activity screen: {note}",
                screened_on=on)
        return ScreenVerdict(
            instrument=instrument, venue=venue, bucket=PENDING,
            basis=f"equity_screen v1 LOOK: {note}; {RATIO_GAP}",
            screened_on=on)
    return screen


def futures_screener_v1(pass_valid_until: str, *,
                        terms_lookup: Mapping[str, Mapping],
                        review_queue_path=None,
                        dossier_dir=None) -> Screener:
    """The futures arm (operator-directed 2026-09-04): a contract's
    compliance lives in its TERMS, so the gate screens them on touch —
    R-CL-21's three conditions become the screen itself:
    (1) settlement deliverable or council-listed compliant;
    (2) underlying halal (the underlying's OWN screen verdict);
    (3) tradeable fully funded (no forced margin/borrowed exposure).
    Terms-PASS auto-admits for research/paper (review row queued, per the
    2026-09-04 amendment) AND writes the contract's dossier draft — the
    three conditions answered, the CONFIRMATION field blank: R-CL-21's
    per-contract confirmation stays at the money gate, where every
    signature now lives. Terms-FAIL shelves permanently; missing terms
    stay pending — never guessed."""
    def screen(instrument: str, venue: str, on: str) -> ScreenVerdict:
        terms = terms_lookup.get(instrument)
        if not terms:
            return ScreenVerdict(
                instrument=instrument, venue=venue, bucket=PENDING,
                basis=f"{instrument}: no contract terms on record — a "
                      "future without examinable terms cannot be "
                      "screened (R-CL-21's whole point)",
                screened_on=on)
        settlement = str(terms.get("settlement", "")).lower()
        underlying_ok = bool(terms.get("underlying_screen_pass"))
        fully_funded = bool(terms.get("fully_funded_tradeable"))
        conditions = {
            "deliverable_or_council_listed": settlement in
                ("deliverable", "council_listed"),
            "underlying_halal": underlying_ok,
            "fully_funded_tradeable": fully_funded,
        }
        if all(conditions.values()):
            if dossier_dir is not None:
                import json as _json
                from pathlib import Path as _Path
                d = _Path(dossier_dir)
                d.mkdir(parents=True, exist_ok=True)
                from adaptive_apex.runtime import durable_replace as _dr  # F98 / CL-336: kill-safe
                _dr.write_text(d / f"futures_{instrument.replace('/', '-')}.json", _json.dumps({
                     "contract": instrument, "venue": venue,
                     "terms": dict(terms), "conditions": conditions,
                     "screened_on": on,
                     "operator_confirmation": None,
                     "note": ("R-CL-21: real money requires the "
                              "operator's per-contract confirmation "
                              "written into operator_confirmation — the "
                              "screen drafted this dossier; only the "
                              "signature is his"),
                 }, indent=2), encoding="utf-8")
            if review_queue_path is not None:
                import json as _json
                from pathlib import Path as _Path
                p = _Path(review_queue_path)
                p.parent.mkdir(parents=True, exist_ok=True)
                with open_append(p, "a", encoding="utf-8") as fh:
                    fh.write(_json.dumps({
                        "asset": instrument, "class": "futures",
                        "admitted_on": on,
                        "action": "research/paper admitted; R-CL-21 "
                                  "confirmation still required for money",
                    }) + "\n")
            return ScreenVerdict(
                instrument=instrument, venue=venue, bucket=APPROVED,
                basis=("futures terms screen: all three R-CL-21 "
                       "conditions structurally met; auto-admitted for "
                       "research/paper per the 2026-09-04 amendment; "
                       "dossier drafted, money awaits the per-contract "
                       "confirmation"),
                screened_on=on, valid_until=pass_valid_until)
        failing = [k for k, v in conditions.items() if not v]
        if not conditions["underlying_halal"] or \
                settlement == "cash_settled":
            return ScreenVerdict(
                instrument=instrument, venue=venue,
                bucket=REJECTED_PERMANENT,
                basis=f"futures terms screen: {', '.join(failing)} — "
                      "structural, not rectifiable",
                screened_on=on)
        return ScreenVerdict(
            instrument=instrument, venue=venue, bucket=PENDING,
            basis=f"futures terms screen: {', '.join(failing)} — "
                  "pending until the terms change or are completed",
            screened_on=on)
    return screen


def crypto_screener_v1(pass_valid_until: str,
                       review_queue_path=None) -> Screener:
    """§8's pathway, amended 2026-09-04 (operator-ratified): Group A is
    spot-route (approved); Group B is research-only (pending — a STANDING
    ruling this amendment does not touch); and an asset §8 does not name
    now goes to the SCREENING BOARD (the token-function category screen,
    grade-B practitioner framework): board PASS auto-admits with the
    operator's ATTENTION (a review-queue row, veto via the manual lane)
    but WITHOUT his prior approval; board FAIL shelves permanently
    (activity-based); unknowns stay pending. NEEDS_LOOKTHROUGH admitted
    pending lookthrough since the 2026-09-08 operator ruling (addendum
    216); the stables carve-out was overruled the same day (addendum
    217) — nothing is left out of the universe on strategy grounds. The
    operator's APPROVAL remains required only where it always was: real
    money (the authority sign-off, untouched), Group B promotions, and
    changes to the board's ruled category rules themselves."""
    def screen(instrument: str, venue: str, on: str) -> ScreenVerdict:
        # F156 / CL-804 (register row G35, CP-GATE-NORMALISE): the ONE declared
        # normaliser, never a strip of this gate's own. Until 2026-11-20 this
        # line cut the spelling at its first dash and dot, so ANY quote and
        # ANY vendor suffix was dropped before the §8 lookup and `ETH-EUR`,
        # `BTC-USDT` and `ETH.US` were approved as the spot asset. The
        # normaliser removes only the declared quote and suffix
        # (`SECTION8_QUOTE_CURRENCIES`, `SECTION8_VENDOR_SUFFIXES`); any other
        # spelling reaches the lookups whole, is named by neither, and stays
        # pending under its own spelling. Admitting another quote is a change
        # to those declared sets, which is a ruling and not this gate's act.
        # Measured before the swap on the live stores: 1,112 crypto spellings,
        # no asset and no bucket moved (research/R-CL804-gate-normalise.md).
        asset = crypto_screening.normalise(instrument)
        try:
            group = crypto_screening.group_of(asset)
        except crypto_screening.AssetNotCoveredBySection8:
            from adaptive_apex.compliance.crypto_category_screen import (
                classify)
            hit = classify(asset)
            if hit is None:
                return ScreenVerdict(
                    instrument=instrument, venue=venue, bucket=PENDING,
                    basis=f"{asset}: named by neither §8 nor the "
                          "screening board's table — pending until the "
                          "board classifies it",
                    screened_on=on)
            verdict, category, rule, rank = hit
            if verdict == "PASS":
                if review_queue_path is not None:
                    import json as _json
                    from pathlib import Path as _Path
                    p = _Path(review_queue_path)
                    p.parent.mkdir(parents=True, exist_ok=True)
                    with open_append(p, "a", encoding="utf-8") as fh:
                        fh.write(_json.dumps({
                            "asset": asset, "instrument": instrument,
                            "category": category, "rule": rule,
                            "admitted_on": on,
                            "action": "OPERATOR REVIEW — veto via manual "
                                      "lane park; admission stands unless "
                                      "vetoed (2026-09-04 amendment)",
                        }) + "\n")
                return ScreenVerdict(
                    instrument=instrument, venue=venue, bucket=APPROVED,
                    basis=(f"screening board: {category} — {rule} "
                           "(grade-B framework); auto-admitted per the "
                           "2026-09-04 governance amendment; operator "
                           "review queued, not awaited"),
                    screened_on=on, valid_until=pass_valid_until)
            if verdict == "FAIL":
                return ScreenVerdict(
                    instrument=instrument, venue=venue,
                    bucket=REJECTED_PERMANENT,
                    basis=f"screening board: {category} — {rule}",
                    screened_on=on)
            # 2026-09-08 operator ruling (addendum 216): only FAIL is
            # barred — NEEDS_LOOKTHROUGH admits pending lookthrough.
            # Addendum 217 (same day): the STABLE carve-out was
            # overruled — nothing is left out of the universe on
            # strategy grounds; stables admit like every lookthrough
            # and the gate's own arithmetic prices their cells.
            if review_queue_path is not None:
                import json as _json
                from pathlib import Path as _Path
                p = _Path(review_queue_path)
                p.parent.mkdir(parents=True, exist_ok=True)
                with open_append(p, "a", encoding="utf-8") as fh:
                    fh.write(_json.dumps({
                        "asset": asset, "instrument": instrument,
                        "category": category, "rule": rule,
                        "admitted_on": on,
                        "action": "LOOKTHROUGH OWED — admitted by "
                                  "operator ruling 2026-09-08; the open "
                                  "board question stands and must be "
                                  "resolved per protocol",
                    }) + "\n")
            return ScreenVerdict(
                instrument=instrument, venue=venue, bucket=APPROVED,
                basis=(f"screening board: {category} NEEDS_LOOKTHROUGH — "
                       f"{rule}; OPERATOR RULING 2026-09-08 (addendum "
                       "216): admitted pending lookthrough — "
                       "LOOKTHROUGH REVIEW OWED, standing amber until "
                       "the open question is resolved per protocol"),
                screened_on=on, valid_until=pass_valid_until)
        if group == "A":
            return ScreenVerdict(
                instrument=instrument, venue=venue, bucket=APPROVED,
                basis=f"§8 Group A spot-route ({asset})", screened_on=on,
                valid_until=pass_valid_until)
        return ScreenVerdict(
            instrument=instrument, venue=venue, bucket=PENDING,
            basis=f"§8 Group {group}: research-only — statistics allowed, "
                  "table hand-over refused", screened_on=on)
    return screen
