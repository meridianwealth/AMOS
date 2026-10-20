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


def hand_ruled_screener(hand_entries: Mapping[str, str],
                        pass_valid_until: str) -> Screener:
    """The ratified-hand-ruling route (commodities + forex, addendum 228).

    ``hand_entries`` maps symbol -> the hand file's screening note. The
    twenty commodity/forex instruments were screened and RATIFIED at
    addenda 136-137 (the dated ledger entries — the governing record per
    the §8 amendment); the hand file carries the note per instrument.
    A note beginning "PASS" approves with the note as basis; anything
    else — including a symbol absent from the hand file — stays PENDING,
    fail-closed. Same deference pattern as equity_screener_v1 (certified
    index board): the screen decides, and here the ruled record IS the
    screen."""
    def screen(instrument: str, venue: str, on: str) -> ScreenVerdict:
        note = str(hand_entries.get(instrument, ""))
        if note.startswith("PASS"):
            return ScreenVerdict(
                instrument=instrument, venue=venue, bucket=APPROVED,
                basis=(f"hand-ruled screening (addenda 136-137, "
                       f"ratified): {note}"),
                screened_on=on, valid_until=pass_valid_until)
        return ScreenVerdict(
            instrument=instrument, venue=venue, bucket=PENDING,
            basis=(f"no ratified hand ruling for {instrument!r} — "
                   "fail-closed; commodity/forex admissions are ruling "
                   "acts, never defaults"),
            screened_on=on)
    return screen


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
                with p.open("a", encoding="utf-8") as fh:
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
        asset = instrument.split("-")[0].split(".")[0]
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
                    with p.open("a", encoding="utf-8") as fh:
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
                with p.open("a", encoding="utf-8") as fh:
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
