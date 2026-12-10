"""Which return sources the estate can reach, and which it actually hunts (CL-32, CL-33).

**THE GAP, NAMED BEFORE THE BUILD (R3).** CL-32: *"No theme taxonomy exists —
the estate cannot say which return sources it captures"*. CL-33: *"Theme
reachability is not derived from the mandate — admitting a new instrument type
surfaces no new creation target"*. The vocabulary itself was ruled (addendum
533 R1, RATIFIED 2026-10-03) and F04 carried it as `shape_family_map.THEMES`
with every family's theme, so the cap could count against it. What still did
not exist: any record of what each theme REQUIRES, any reading of what the
estate is PERMITTED today, and so no derivation of reachable(theme) =
requirements within permissions(now). In its absence a new permission lit
nothing up — R-CL-21's conditional admission of futures changed nothing in the
loop and no theme appeared as reachable-unbuilt — and a theme that was
reachable and empty (skewness) looked the same as one out of mandate.

WHAT THIS DOES THAT NEITHER ROW'S CHECK REQUIRES
================================================
* **Routes, not one requirement per theme.** A theme is reachable when ANY of
  its routes is: carry has a rates/FX route (interest — riba, closed under
  every permission) and a commodity-basis route (needs a futures curve and a
  futures instrument). Collapsing them would either light carry up on a
  futures admission (wrong: the interest route is the premium the estate
  measured, addendum 665) or never light it (wrong: the basis route is a
  different mechanism).
* **A Sharia exclusion is a separate dimension no permission can unlock.**
  CL-33's own words: *"Rates carry must stay out on the Sharia line regardless
  of contract type — the requirements need both dimensions"*.
* **Long-only is recorded as a DEGRADATION, not a gate.** The research (note
  `research/R-F13-breadth-and-theme.md` §2) found the long leg carries ~half of
  momentum and ~all of size (Israel-Moskowitz 2013) and almost none of the MAX
  premium (Bali-Cakici-Whitelaw 2011). A binary "long-only feasible" would read
  skewness as fully reachable. `long_leg` carries the share with its source, or
  UNMEASURED, and gates nothing.
* **Four states, because reachable is not live.** OUT_OF_MANDATE (the ruled
  vocabulary excludes it), UNREACHABLE (in the vocabulary, no route within
  today's permissions), REACHABLE_NO_FAMILY, LIVE (a family the theme plan
  runs carries it) — and LIVE_PARKED where every such family is parked on its
  data, so a parked family never reads as breadth.
* **An out-of-mandate theme whose route the permissions now meet says so**:
  `vocabulary_act_owed`. The map never moves a theme into the vocabulary; that
  is a ruling (addendum 533 R1: "a closed vocabulary, versioned like the shape
  map").
* *Dated addition, 2026-11-13 (F76 / CL-247, session A6; ruled in ledger
  addendum 1005):* **an exclusion RULED on a stated premise is not asked
  again while that premise holds.** `VOCABULARY_DECISIONS` carries each such
  ruling, its premise and what reopens it; `vocabulary_act_owed` stays down
  only while the premise is MEASURED to hold (`accounting_delisted`, read
  from the fundamentals files), and comes back, naming the ruling, when it
  fails or cannot be read. Addendum 1005 corrected R1's premise for the nine
  accounting and size themes from "fundamentals the estate does not buy" to
  the held panel being survivorship-biased and narrow.

WHAT IT READS — every permission from its owner, never restated
================================================================
* instrument types: `data/compliance/authority_signoff.json`'s
  `classes_covered` (a class is permitted only once signed, R-CL-21) AND
  `ShariaComplianceGate.PROHIBITED_INSTRUMENT_TYPES` (a type the pre-trade gate
  refuses is not permitted whatever is signed). Both must agree.
* side and leverage: the constitutional floor CA-001 (no leverage) and CA-002
  (no shorting), `compliance/admission.py`'s docstring. Fixed here by citation,
  because no code object carries them; a change is a constitutional act.
* data: what the estate HOLDS, measured from `data/cache/` — price, volume (an
  OHLCV header with a volume column), point-in-time accounting history (a
  fundamentals file whose quarterly statements carry `filing_date`), the
  options-derived index (READ as information only, ruled 2026-10-12 under
  addendum 665), and the width of the equity cross-section.
* which families run: `shape_family_map.FAMILY_THEME` and
  `theme_variants.ThemePlan.allowed`, over the hunted families the caller
  passes (the loop's `EFFECTS`), so the map never keeps its own list.

DETERMINISM: file reads and pure lookups. No clock, no randomness.
"""

from __future__ import annotations

import csv
import json
import os
from dataclasses import dataclass, field
from typing import Dict, FrozenSet, Iterable, Mapping, Optional, Sequence, Tuple

from adaptive_apex.research import shape_family_map as sfm

COVERAGE_VERSION = "theme-coverage-1"

#: The smallest equity panel a cross-sectional route may rank. R1 — BASIS:
#: **chosen a priori** — the panel on which a quintile sort still holds four
#: names; below it a "ranking" is a handful of single-name bets. F04's
#: low-volatility ranking runs on 58 PASS names, above it.
CROSS_SECTION_MIN = 20

# ---- the dimensions ---------------------------------------------------------
SPOT, FUTURE, OPTION = "spot", "future", "option"
PRICE, VOLUME, ACCOUNTING_PIT, OPTIONS_INDEX, FUTURES_CURVE, INTEREST = (
    "price", "volume", "accounting_pit", "options_derived_index",
    "futures_curve", "interest_rates")

#: The constitutional floor (compliance/admission.py docstring: "CA-001 (no
#: leverage), CA-002 (no shorting ...)"). Not derived: no code object carries
#: it, and changing it is a constitutional act, not a configuration.
FLOOR_SHORT_PERMITTED = False
FLOOR_LEVERAGE_PERMITTED = False
FLOOR_BASIS = "CA-001 (no leverage), CA-002 (no shorting) — compliance/admission.py"

#: Signed class -> the instrument type it admits. A class this map does not
#: know admits nothing and is NAMED in `Permissions.unmapped_classes`.
CLASS_INSTRUMENT_TYPE = {
    "spot_equity": SPOT, "spot_crypto": SPOT, "physical_metal": SPOT,
    "spot_forex": SPOT, "screened_fund": SPOT, "sukuk_fund": SPOT,
}

#: The options-derived-signal ruling (ledger addendum 665, dated note
#: 2026-10-12, "an options-derived index may be READ as information
#: (RULED)"). Read, never traded.
OPTIONS_INDEX_RULING = "addendum 665, 2026-10-12: options-derived index readable as information"

# ---- states -----------------------------------------------------------------
OUT_OF_MANDATE = "OUT_OF_MANDATE"
UNREACHABLE = "UNREACHABLE"
REACHABLE_NO_FAMILY = "REACHABLE_NO_FAMILY"
LIVE = "LIVE"
LIVE_PARKED = "LIVE_PARKED"
#: CL-662: every family the plan runs on this theme is paused by the hunt (`rule_library.PAUSED`, read through
#: `rule_programme.hunt_holds`). Not LIVE: a paused family takes no bet.
LIVE_PAUSED = "LIVE_PAUSED"
UNMEASURED = "UNMEASURED"


class CoverageMisuse(Exception):
    """A requirement or permission the map cannot honestly read."""


@dataclass(frozen=True)
class Route:
    """One way to harvest a theme, and everything it needs."""
    name: str
    instruments: FrozenSet[str]
    data: FrozenSet[str]
    cross_section: bool = False
    needs_short: bool = False
    needs_leverage: bool = False
    #: A Sharia line no permission unlocks, with its basis; None if none.
    sharia_exclusion: Optional[str] = None
    #: Share of the premium the LONG leg carries, with its source, or
    #: UNMEASURED. Recorded; gates nothing.
    long_leg: str = UNMEASURED
    source: str = ""


@dataclass(frozen=True)
class Requirement:
    theme: str
    routes: Tuple[Route, ...]
    #: Does the premium survive replication at all? Graded, recorded.
    existence: str = ""


def _r(name, instruments, data, **kw) -> Route:
    return Route(name=name, instruments=frozenset(instruments),
                 data=frozenset(data), **kw)


#: Every vocabulary name, in or out. Sources are graded in the research note
#: (`research/R-F13-breadth-and-theme.md` §2); page references are to the
#: copies read there. A requirement is a CITED fact or "chosen a priori" with
#: its reason, never blank (R1).
THEME_REQUIREMENTS: Dict[str, Requirement] = {
    "momentum": Requirement("momentum", (
        _r("time-series, long/flat", [SPOT], [PRICE],
           long_leg="UNMEASURED: MOP 2012 tests long-short futures only (grade E)",
           source="Moskowitz-Ooi-Pedersen 2012 JFE"),
        _r("cross-sectional winners", [SPOT], [PRICE], cross_section=True,
           long_leg="about half (Israel-Moskowitz 2013 JFE)",
           source="Jegadeesh-Titman 1993 (cited); JKP 2023 cluster file"),
    ), existence="A — JKP 2023 replicates; survives HXZ 2020"),
    "short_term_reversal": Requirement("short_term_reversal", (
        _r("buy the short-horizon loser", [SPOT], [PRICE],
           long_leg=UNMEASURED,
           source="Jegadeesh 1990, Lehmann 1990 (cited, not quoted); JKP ret_1_0"),
    ), existence="disputed — HXZ 2020: does not survive NYSE breakpoints"),
    "seasonality": Requirement("seasonality", (
        _r("same-calendar-period return", [SPOT], [PRICE],
           long_leg=UNMEASURED,
           source="Heston-Sadka 2008 (cited, not quoted); JKP seas_* members"),
    ), existence="A — JKP 2023 theme"),
    "low_risk": Requirement("low_risk", (
        _r("long-only least-volatile ranking", [SPOT], [PRICE],
           cross_section=True,
           long_leg="the risk-adjusted part; the absolute part needs leverage "
                    "(Blitz-van Vliet 2007 p.13, grade B)",
           source="Blitz-van Vliet 2007; Baker-Bradley-Wurgler 2011"),
        _r("betting against beta", [SPOT], [PRICE], cross_section=True,
           needs_short=True, needs_leverage=True,
           long_leg="n/a — the construction is levered long-short",
           source="Frazzini-Pedersen 2014 JFE p.3"),
    ), existence="A — JKP 2023 theme"),
    "skewness": Requirement("skewness", (
        _r("avoid the lottery names", [SPOT], [PRICE], cross_section=True,
           long_leg="little: deciles 1-7 earn about the same, the premium is "
                    "the high-MAX short leg (Bali-Cakici-Whitelaw 2011 p.7); "
                    "long-only is an exclusion screen",
           source="Bali-Cakici-Whitelaw 2011 JFE"),
    ), existence="disputed — HXZ 2020: MAX does not survive"),
    "liquidity": Requirement("liquidity", (
        _r("high-volume return premium", [SPOT], [PRICE, VOLUME],
           cross_section=True,
           long_leg="one-sided profits about half the two-way figure "
                    "(Gervais-Kaniel-Mingelgrin 2001 p.15)",
           source="Gervais-Kaniel-Mingelgrin 2001; Amihud 2002"),
    ), existence="disputed — HXZ 2020: 93% of liquidity variables insignificant"),
    "regime_fragility": Requirement("regime_fragility", (
        _r("market-state timing", [SPOT], [PRICE],
           long_leg=UNMEASURED,
           source="the estate's own theme (addendum 533 R1); no source covers it"),
        _r("variance-risk-premium timing", [SPOT], [PRICE, OPTIONS_INDEX],
           long_leg=UNMEASURED,
           source="Bollerslev-Tauchen-Zhou 2009 (F04's note)"),
    ), existence="E — no replication; pre-register"),
    # ---- out of mandate by name (addendum 533 R1) -------------------------
    **{t: Requirement(t, (
        _r("accounting characteristic sort", [SPOT], [PRICE, ACCOUNTING_PIT],
           cross_section=True, long_leg=lg,
           source="JKP 2023 cluster file: the cluster is dominated by "
                  "accounting characteristics"),
    ), existence="A — JKP 2023 theme") for t, lg in (
        ("value", "about 60% (Israel-Moskowitz 2013)"),
        ("quality", UNMEASURED), ("profitability", UNMEASURED),
        ("investment", UNMEASURED), ("accruals", UNMEASURED),
        ("debt_issuance", UNMEASURED), ("profit_growth", UNMEASURED))},
    "leverage": Requirement("leverage", (
        _r("low-leverage sort", [SPOT], [PRICE, ACCOUNTING_PIT],
           cross_section=True, long_leg=UNMEASURED,
           source="JKP 2023 'Low Leverage' cluster, accounting-heavy"),
    ), existence="A — JKP 2023 theme"),
    "size": Requirement("size", (
        _r("small-capitalisation long leg", [SPOT], [PRICE, ACCOUNTING_PIT],
           cross_section=True,
           long_leg="almost all (Israel-Moskowitz 2013); the long leg is "
                    "micro-caps (addendum 533: unholdable)",
           source="JKP 2023 Size cluster (market equity needs shares outstanding)"),
    ), existence="A — JKP 2023 theme"),
    "carry": Requirement("carry", (
        _r("rates / FX carry", [SPOT], [PRICE, INTEREST],
           sharia_exclusion="riba: the premium is the interest differential "
                            "(Koijen-Moskowitz-Pedersen-Vrugt 2018 p.3); the "
                            "estate measured the spot leg at -0.59%/yr, the "
                            "interest leg 2.69%/yr (addendum 665, CL-23)",
           long_leg="n/a", source="KMPV 2018 JFE"),
        _r("commodity basis carry", [FUTURE], [PRICE, FUTURES_CURVE],
           long_leg=UNMEASURED,
           source="KMPV 2018 p.13: the slope between two futures prices"),
    ), existence="A — KMPV 2018"),
}


# ---- permissions ------------------------------------------------------------
@dataclass(frozen=True)
class Permissions:
    instruments: FrozenSet[str]
    data: FrozenSet[str]
    cross_section_width: int
    #: An accounting route ranks the ACCOUNTING panel, not the price panel.
    accounting_width: int = 0
    short: bool = FLOOR_SHORT_PERMITTED
    leverage: bool = FLOOR_LEVERAGE_PERMITTED
    signed_classes: Tuple[str, ...] = ()
    gate_prohibited: Tuple[str, ...] = ()
    unmapped_classes: Tuple[str, ...] = ()
    evidence: Mapping[str, str] = field(default_factory=dict)
    #: CL-247: names on the point-in-time accounting panel the vendor marks
    #: delisted; None = UNREAD (a name that does not say, or not measured).
    accounting_delisted: Optional[int] = None


# ---- ruled vocabulary decisions (CL-247) --------------------------------------
@dataclass(frozen=True)
class VocabularyDecision:
    """An exclusion RULED on a stated premise, and the reading of that premise.

    *Dated addition, 2026-11-13 (F76 / CL-247, session A6):* before this record
    the map could not tell a theme nobody had ruled on from one ruled out, so it
    asked for the vocabulary act on every run for good. A decision carries its
    ruling, its premise and the condition that reopens it; the premise is READ
    from what the estate holds, so the question comes back by itself when the
    premise fails, and stays up while the premise is unread. The vocabulary
    itself is never changed here: that stays a ruling (addendum 533 R1)."""
    themes: Tuple[str, ...]
    ruling: str
    premise: str
    reopens: str

    def premise_holds(self, perm: "Permissions") -> Optional[bool]:
        """True / False as measured; None when the premise is unread."""
        if perm.accounting_delisted is None:
            return None
        return perm.accounting_delisted == 0

    def reading(self, perm: "Permissions") -> Tuple[bool, str]:
        """(still owed, the words the map carries)."""
        held = self.premise_holds(perm)
        if held is True:
            return False, (f"ruled out ({self.ruling}): {self.premise}; "
                           f"reopens when {self.reopens}")
        if held is False:
            return True, (f"the premise of {self.ruling} no longer holds: "
                          f"{perm.accounting_delisted} delisted name(s) on the "
                          f"point-in-time panel ({self.reopens})")
        return True, (f"{self.ruling} rules it out on a premise this reading "
                      "could not confirm: the panel's delisted count is unread")


#: R1 — BASIS: **primary**, ledger addendum 1005 (Hussain, 2026-10-30, "yes",
#: option A), whose themes, premise and route back in are carried word for word.
VOCABULARY_DECISIONS: Tuple[VocabularyDecision, ...] = (
    VocabularyDecision(
        themes=("value", "quality", "profitability", "investment", "accruals",
                "debt_issuance", "leverage", "profit_growth", "size"),
        ruling="addendum 1005, CL-247, 2026-10-30",
        premise="the fundamentals panel the estate holds is survivorship-biased "
                "(current constituents only) and narrow",
        reopens="a point-in-time panel carrying delisted names is held, a "
                "purchase and a ruling of its own (option C)"),
)


def _decision_for(theme: str) -> Optional[VocabularyDecision]:
    for d in VOCABULARY_DECISIONS:
        if theme in d.themes:
            return d
    return None


def instrument_types(signed_classes: Iterable[str],
                     gate_prohibited: Iterable[str]) -> Tuple[FrozenSet[str], Tuple[str, ...]]:
    """(types permitted, classes this map cannot place). A type is permitted
    only when a SIGNED class admits it AND the pre-trade gate does not refuse
    it — two owners, both must agree."""
    banned = {t.lower() for t in gate_prohibited}
    out, unmapped = set(), []
    for cls in signed_classes:
        t = CLASS_INSTRUMENT_TYPE.get(cls)
        if t is None:
            low = cls.lower()
            t = (FUTURE if "future" in low else OPTION if "option" in low
                 else None)
        if t is None:
            unmapped.append(cls)
            continue
        if t not in banned:
            out.add(t)
    return frozenset(out), tuple(sorted(unmapped))


def _has_volume(path: str) -> bool:
    try:
        with open(path, encoding="utf-8") as fh:
            header = next(csv.reader(fh), [])
    except OSError:
        return False
    return "volume" in [h.strip().lower() for h in header]


def _pit_accounting(path: str) -> bool:
    """A fundamentals file whose quarterly statements carry a filing date —
    the field that makes the history usable without look-ahead."""
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return False
    f = (doc.get("fundamentals") or doc).get("Financials") or {}
    q = (f.get("Balance_Sheet") or {}).get("quarterly") or {}
    return any((row or {}).get("filing_date") for row in q.values())


def held_data(root: str = ".") -> Tuple[FrozenSet[str], int, Dict[str, str], int]:
    """(data marks held, equity cross-section width, evidence per mark, width
    of the point-in-time accounting panel), measured from `data/cache/`.
    Nothing is assumed held."""
    cache = os.path.join(root, "data", "cache")
    try:
        names = os.listdir(cache)
    except OSError:
        names = []
    marks, ev = set(), {}
    prices = [n for n in names if n.endswith(("_daily.csv", "_ohlcv.csv"))]
    if prices:
        marks.add(PRICE)
        ev[PRICE] = f"{len(prices)} price files in data/cache"
    ohlcv = [n for n in names if n.endswith("_ohlcv.csv")]
    vol = [n for n in ohlcv if _has_volume(os.path.join(cache, n))]
    if vol:
        marks.add(VOLUME)
        ev[VOLUME] = f"{len(vol)} OHLCV files carry a volume column"
    fdir = os.path.join(cache, "fundamentals")
    try:
        fnames = [n for n in os.listdir(fdir) if n.endswith(".json")]
    except OSError:
        fnames = []
    pit = [n for n in fnames if _pit_accounting(os.path.join(fdir, n))]
    if pit:
        marks.add(ACCOUNTING_PIT)
        ev[ACCOUNTING_PIT] = (f"{len(pit)} fundamentals files carry quarterly "
                              "statements with filing_date (data/cache/"
                              "fundamentals; fetched for the ratio screen)")
    # The VIX the estate READS is the cross-asset panel's column, through
    # the reader F04's VRP rule uses (`family_scope.live_vix`) — never a
    # second parse, and never a guess from a file name.
    try:
        from adaptive_apex.research import family_scope as fs
        vix = fs.live_vix(root)
    except Exception:                                   # noqa: BLE001
        vix = {}
    if vix:
        marks.add(OPTIONS_INDEX)
        ev[OPTIONS_INDEX] = (f"VIX on {len(vix)} days, newest {max(vix)} "
                             f"(cross_asset_panel); {OPTIONS_INDEX_RULING}")
    width = len([n for n in ohlcv if n.endswith("_US_ohlcv.csv")])
    ev["cross_section"] = f"{width} US equity OHLCV series"
    return frozenset(marks), width, ev, len(pit)


def accounting_delisted(root: str = ".") -> Tuple[int, int]:
    """(names the vendor marks delisted, names that do not say) over the
    point-in-time accounting panel `held_data` counts — the premise of addendum
    1005 read from the files themselves (`General.IsDelisted`). Measured
    2026-11-13 on the live cache: 60 point-in-time files, all `False`."""
    fdir = os.path.join(root, "data", "cache", "fundamentals")
    try:
        fnames = sorted(n for n in os.listdir(fdir) if n.endswith(".json"))
    except OSError:
        return 0, 0
    gone = unread = 0
    for n in fnames:
        path = os.path.join(fdir, n)
        if not _pit_accounting(path):
            continue
        try:
            with open(path, encoding="utf-8") as fh:
                doc = json.load(fh)
        except (OSError, ValueError):
            unread += 1
            continue
        flag = ((doc.get("fundamentals") or doc).get("General") or {}).get("IsDelisted")
        if flag is True:
            gone += 1
        elif flag is not False:
            unread += 1
    return gone, unread


def permissions_from(root: str = ".") -> Permissions:
    """Today's permissions, each from its owner."""
    from adaptive_apex.compliance.sharia import ShariaComplianceGate
    try:
        with open(os.path.join(root, "data", "compliance",
                               "authority_signoff.json"), encoding="utf-8") as fh:
            signed = tuple(json.load(fh).get("classes_covered") or ())
    except (OSError, ValueError):
        signed = ()
    banned = tuple(sorted(ShariaComplianceGate.PROHIBITED_INSTRUMENT_TYPES))
    types, unmapped = instrument_types(signed, banned)
    data, width, ev, acc_width = held_data(root)
    gone, unread = accounting_delisted(root)
    return Permissions(instruments=types, data=data, cross_section_width=width,
                       accounting_width=acc_width,
                       signed_classes=signed, gate_prohibited=banned,
                       unmapped_classes=unmapped, evidence=ev,
                       accounting_delisted=None if unread else gone)


# ---- the derivation ---------------------------------------------------------
def route_blockers(route: Route, perm: Permissions) -> Tuple[str, ...]:
    """What stands between this route and today's permissions; () = reachable.
    A Sharia exclusion is always a blocker and no permission removes it."""
    out = []
    if route.sharia_exclusion:
        out.append(f"SHARIA: {route.sharia_exclusion}")
    for t in sorted(route.instruments - perm.instruments):
        out.append(f"instrument type {t!r} not permitted")
    for d in sorted(route.data - perm.data):
        out.append(f"data {d!r} not held")
    if route.cross_section:
        width = (perm.accounting_width if ACCOUNTING_PIT in route.data
                 else perm.cross_section_width)
        if width < CROSS_SECTION_MIN:
            out.append(f"cross-section {width} < {CROSS_SECTION_MIN}")
    if route.needs_short and not perm.short:
        out.append("needs a short side (CA-002)")
    if route.needs_leverage and not perm.leverage:
        out.append("needs leverage (CA-001)")
    return tuple(out)


@dataclass(frozen=True)
class ThemeCoverage:
    theme: str
    in_vocabulary: bool
    state: str
    reachable_routes: Tuple[str, ...]
    blocked_routes: Mapping[str, Tuple[str, ...]]
    families_live: Tuple[str, ...]
    families_withheld: Tuple[str, ...]
    families_parked: Tuple[str, ...]
    vocabulary_act_owed: bool
    existence: str
    long_leg: Mapping[str, str]
    #: (family, why) for each family the plan runs here that the hunt pauses on the day asked (CL-662).
    families_paused: Tuple[Tuple[str, str], ...] = ()
    #: CL-247: the ruled decision's reading for this theme, "" when none rules it.
    vocabulary_decision: str = ""
    #: CL-1345: (family, the data day it last progressed, "" for never) for each parked family, when the caller
    #: passed `parked` as `history_parked`'s mapping; () when it passed bare names.
    families_parked_since: Tuple[Tuple[str, str], ...] = ()

    def as_dict(self) -> dict:
        return {"theme": self.theme, "in_vocabulary": self.in_vocabulary,
                "state": self.state,
                "reachable_routes": list(self.reachable_routes),
                "blocked_routes": {k: list(v) for k, v in self.blocked_routes.items()},
                "families_live": list(self.families_live),
                "families_withheld": list(self.families_withheld),
                "families_parked": list(self.families_parked),
                "vocabulary_act_owed": self.vocabulary_act_owed,
                "existence": self.existence, "long_leg": dict(self.long_leg),
                "families_paused": [{"family": f, "why": w} for f, w in self.families_paused],
                "vocabulary_decision": self.vocabulary_decision,
                "families_parked_since": [{"family": f, "last_progress": d or None}
                                          for f, d in self.families_parked_since]}


def coverage(perm: Permissions, hunted_families: Sequence[str], plan=None,
             parked: Iterable[str] = (),
             paused: Optional[Mapping[str, str]] = None) -> Dict[str, ThemeCoverage]:
    """The map, per vocabulary name. `plan` is a `theme_variants.ThemePlan`
    (None = every hunted family runs); `parked` names families whose every
    cell is parked on its data; `paused` (CL-662) maps a family the hunt
    pauses on the day asked to the hunt's reason, as
    `rule_programme.hunt_holds` reads it. A paused family is listed in
    `families_paused` and is neither live nor parked; None reads as before.
    CL-1345: `parked` may be `history_parked`'s mapping (family -> the day it
    last progressed); its dates are carried in `families_parked_since`."""
    names = tuple(sfm.THEMES) + tuple(sfm.OUT_OF_MANDATE_THEMES)
    missing = [t for t in names if t not in THEME_REQUIREMENTS]
    if missing:
        raise CoverageMisuse(
            f"no requirements recorded for {missing}: every vocabulary name "
            f"({sfm.THEME_VOCABULARY_VERSION}) carries its requirements here")
    since = dict(parked) if isinstance(parked, Mapping) else {}
    parked = set(parked)
    paused = dict(paused or {})
    out: Dict[str, ThemeCoverage] = {}
    for theme in names:
        req = THEME_REQUIREMENTS[theme]
        blocked = {r.name: route_blockers(r, perm) for r in req.routes}
        reach = tuple(n for n, b in blocked.items() if not b)
        fams = [f for f in hunted_families if sfm.FAMILY_THEME.get(f) == theme]
        run = [f for f in fams if plan is None or plan.allowed(f).allowed]
        paused_here = tuple((f, str(paused[f])) for f in run if f in paused)
        run = [f for f in run if f not in paused]
        live = tuple(f for f in run if f not in parked)
        held = tuple(f for f in run if f in parked)
        withheld = tuple(f for f in fams if f not in run)
        in_vocab = theme in sfm.THEMES
        if not in_vocab:
            state = OUT_OF_MANDATE
        elif not reach:
            state = UNREACHABLE
        elif live:
            state = LIVE
        elif held:
            state = LIVE_PARKED
        elif paused_here:
            state = LIVE_PAUSED
        else:
            state = REACHABLE_NO_FAMILY
        owed, decided = (not in_vocab and bool(reach)), ""
        rule = _decision_for(theme) if not in_vocab else None
        if rule is not None:
            still, decided = rule.reading(perm)
            owed = owed and still
        out[theme] = ThemeCoverage(
            theme=theme, in_vocabulary=in_vocab, state=state,
            reachable_routes=reach,
            blocked_routes={n: b for n, b in blocked.items() if b},
            families_live=live, families_withheld=withheld,
            families_parked=held,
            vocabulary_act_owed=owed,
            existence=req.existence,
            long_leg={r.name: r.long_leg for r in req.routes},
            families_paused=paused_here,
            vocabulary_decision=decided,
            families_parked_since=tuple((f, str(since[f] or "")) for f in held if f in since))
    return out


def parked_families(root: str = ".", kind: str = "AUX_FEED") -> FrozenSet[str]:
    """Families every one of whose park rows on the NEWEST park date is a
    data park of `kind` — read from `data/loop_state/bg_parked.jsonl`, the
    creation gate's own record. A family that also ran that day is not
    parked; the store says nothing about it, so it is not listed.

    *Dated note, 2026-12-10 (F142 / CL-1345, session A3):* the coverage map no
    longer reads this. It saw one kind, and only the single newest park date
    across ALL families, so a family parking MORE_HISTORY for a month
    (low_vol_rank) or never progressing (vrp_timing) read LIVE. The map reads
    `history_parked`. Kept, unchanged, for its pinned test."""
    path = os.path.join(root, "data", "loop_state", "bg_parked.jsonl")
    rows = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except ValueError:
                        continue
    except OSError:
        return frozenset()
    rows = [r for r in rows if r.get("kind") == kind and r.get("family")]
    if not rows:
        return frozenset()
    dated = [str(r.get("run_on") or r.get("date") or "") for r in rows]
    newest = max(dated)
    return frozenset(r["family"] for r, d in zip(rows, dated) if d == newest)


def _family_rows(path: str):
    """Each JSON row of `path` that carries a family. A line naming no family is skipped before it is parsed (the
    progress store is ~115 MB; its legacy rows carry neither a family nor a date). An absent store yields nothing."""
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                if '"family"' not in line:
                    continue
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get("family"):
                    yield r
    except OSError:
        return


def history_parked(root: str = ".", *, as_of: str) -> Dict[str, str]:
    """F142 / CL-1345: the families that have done nothing but park since they last progressed, as of data day
    `as_of`, each with that day ("" when it never progressed).

    A family is parked when its newest park row (`data/loop_state/bg_parked.jsonl`, any kind: the store holds the
    creation gate's DATA parks only, MORE_HISTORY, AUX_FEED, FIELD_VOLUME, CLEAN_SERIES) is dated after its newest
    progress row (`data/loop_state/bg_progress.jsonl`; a judged outcome is a progress row), or it has a park and no
    progress at all. A family that parks some cells and progresses others on the same day is NOT parked: that is
    most families on most days. Each family is read against its OWN newest dates, never the store's.

    Dates: a park's `run_on` (the data day); a progress row's `data_as_of`, else the day of its `t`. Rows dated
    after `as_of` are not read (point in time; the day is passed in, never the clock).

    LIMIT, stated: inside a pass, a family whose park rows for the day are written before its progress rows reads
    parked until they land. It errs toward PARKED, the side on which breadth is never overstated, and the summary
    line names the day it last progressed, so one day behind reads apart from a month behind."""
    base = os.path.join(root, "data", "loop_state")
    park: Dict[str, str] = {}
    for r in _family_rows(os.path.join(base, "bg_parked.jsonl")):
        d = str(r.get("run_on") or r.get("date") or "")[:10]
        if d and d <= as_of and d > park.get(r["family"], ""):
            park[r["family"]] = d
    if not park:
        return {}
    last: Dict[str, str] = {}
    for r in _family_rows(os.path.join(base, "bg_progress.jsonl")):
        f = r["family"]
        if f not in park:
            continue
        d = str(r.get("data_as_of") or r.get("t") or "")[:10]
        if d and d <= as_of and d > last.get(f, ""):
            last[f] = d
    return {f: last.get(f, "") for f, d in sorted(park.items()) if last.get(f, "") < d}


def summary_lines(cov: Mapping[str, ThemeCoverage]) -> Tuple[str, ...]:
    """One line per theme, the vocabulary first, for the tool and the record."""
    lines = []
    for theme, c in cov.items():
        tail = ""
        if c.families_live or c.families_parked or c.families_paused:
            tail = f" runs {list(c.families_live)}"
            if c.families_parked:
                tail += f" parked {list(c.families_parked)}"
                if c.families_parked_since:      # CL-1345: a stale park and a pass in flight read apart
                    tail += " (" + "; ".join(f"{f} last progressed {d or 'never'}"
                                             for f, d in c.families_parked_since) + ")"
            if c.families_paused:
                tail += f" paused {[f for f, _w in c.families_paused]}"
        if c.vocabulary_act_owed:
            tail += (f" — a VOCABULARY ACT IS OWED: route(s) "
                     f"{list(c.reachable_routes)} within today's permissions")
            if c.vocabulary_decision:
                tail += f" ({c.vocabulary_decision})"
        elif c.vocabulary_decision:
            tail += f" — {c.vocabulary_decision}"
        elif c.state in (UNREACHABLE, OUT_OF_MANDATE) and c.blocked_routes:
            first = next(iter(c.blocked_routes.items()))
            tail += f" — blocked: {first[0]}: {first[1][0]}"
        lines.append(f"{theme:20s} {c.state:20s}{tail}")
    return tuple(lines)
