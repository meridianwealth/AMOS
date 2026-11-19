"""Is the traded universe the set the order paths can actually send?

F207 / CL-806, carrying register row G40 `CP-UNIVERSE-TWO-SOURCES`. Research,
route, differential and measurements: `research/R-CL806-traded-universe-one-source.md`.

THE GAP THIS CLOSES. `config/system.yaml`'s `compliance.traded_universe` names
the instruments ARCH-06 §43's G1 asks about ("each instrument in the traded
universe carries a Sharia SCREENING record"). It is typed by hand. The
instruments an order can actually REACH a venue on are named somewhere else:
each venue adapter's own order edge. Nothing compared the two, so they drifted
silently — measured 2026-11-19: XRP-USD is declared traded and the Kraken
adapter refuses it; BTC-GBP is routable (and has filled) and G1 never asks
about it. The only existing check (`EligibilityRegistry.g1_ready`) runs ONE
way, declared -> record, and says nothing about what is routable.

WHAT THIS DOES. It reads each source from its OWNER, never from a copy here:

    declared   `adaptive_apex.config.get_traded_universe` over the config
    edges      the Kraken order edge, `LiveKrakenAdapter._ALLOWED_SYMBOLS`;
               the IBKR order edge, `ibkr.symbol_to_conid`'s keys (the map
               `LiveIBKRAdapter.submit_order` resolves a symbol through)
    records    `eligibility_registry.build_default_registry()`'s keys

and names every disagreement, typed. A disagreement is never resolved here —
which list is right is the universe, and the universe is Hussain's (the
delegation interval). Each disagreement the estate KNOWS about is carried in
`KNOWN` with its basis; `check()` fails on any disagreement not carried there
AND on any carried one that is no longer true, so the list cannot go stale in
either direction. That two-way failure is what "reconciled by a CHECK that
fails when they disagree — never by one silently deferring to the other"
(G40's done-when) requires.

THE FIVE KINDS:

    ROUTABLE_UNDECLARED   an order edge accepts it; the traded universe does
                          not name it, so G1 never asks about it
    DECLARED_UNROUTABLE   the traded universe names it; no order edge accepts
                          it, so "traded" is a declaration nothing can act on
    ROUTABLE_UNRECORDED   an order edge accepts it and the eligibility
                          registry has no record for (instrument, venue)
    DECLARED_UNRECORDED   g1_ready's own blocker, read here so one table holds
                          every direction
    EDGE_UNBOUNDED        the edge accepts instruments outside its own list,
                          so no list can bound what reaches the venue

Instrument identity is the estate's dash form (`BTC-USD`). The cache-only
`.CC` suffix is stripped, the one alias `alerts/rules._traded_symbol_key`
already owns; nothing else is normalised.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, FrozenSet, Iterable, List, Mapping, Optional, Tuple

ROUTABLE_UNDECLARED = "ROUTABLE_UNDECLARED"
DECLARED_UNROUTABLE = "DECLARED_UNROUTABLE"
ROUTABLE_UNRECORDED = "ROUTABLE_UNRECORDED"
DECLARED_UNRECORDED = "DECLARED_UNRECORDED"
EDGE_UNBOUNDED = "EDGE_UNBOUNDED"
KINDS = (ROUTABLE_UNDECLARED, DECLARED_UNROUTABLE, ROUTABLE_UNRECORDED,
         DECLARED_UNRECORDED, EDGE_UNBOUNDED)

#: A finding's identity: (kind, instrument or "*", venue or "*").
Key = Tuple[str, str, str]

#: The disagreements the estate carries KNOWINGLY, each with its basis, as
#: measured 2026-11-19 at 56a44724 (research note section 8). An entry is
#: struck from here the day it stops being true — `check()` refuses a stale
#: one — and a new disagreement is refused until it is carried here with a
#: basis or the lists are made to agree. Adding an entry is a universe
#: question and carries its ruling or its provisional id.
KNOWN: Dict[Key, str] = {
    (ROUTABLE_UNDECLARED, "BTC-GBP", "kraken"):
        "PROBE route, outside the ladder: added to the Kraken edge 2026-09-03 "
        "for the operator-approved GBP10 round-trip probe "
        "(execution/live_kraken_adapter.py, _ALLOWED_SYMBOLS comment)",
    (ROUTABLE_UNRECORDED, "BTC-GBP", "kraken"):
        "PROBE route, as above; no eligibility record exists for the GBP pair",
    (ROUTABLE_UNDECLARED, "ISUS", "ibkr"):
        "PROBE conid, written from the live session at probe time; 'the probe "
        "is an experiment outside the ladder (addendum 19), not the live bot' "
        "(config/system.yaml, ibkr block)",
    (ROUTABLE_UNDECLARED, "SGLN", "ibkr"):
        "PROBE conid, as ISUS above",
    (ROUTABLE_UNRECORDED, "SGLN", "ibkr"):
        "PROBE conid, as ISUS above; no eligibility record",
    (ROUTABLE_UNDECLARED, "CHFZAR", "ibkr"):
        "PROBE conid, verified 2026-09-27 on the gateway, as ISUS above",
    (ROUTABLE_UNRECORDED, "CHFZAR", "ibkr"):
        "PROBE conid, as ISUS above; no eligibility record",
    (DECLARED_UNROUTABLE, "XRP-USD", "*"):
        "PROVISIONAL R-CL806-1: declared 2026-08-20 under ratification to "
        "scope G1 and unblock Milestone 8's register-gated scenarios; the "
        "Kraken edge was never extended to it. Default kept: declared ahead "
        "of routing (G1 asks MORE, the conservative direction); routing it is "
        "a venue-order act and dropping it is a universe act, both Hussain's",
    (EDGE_UNBOUNDED, "*", "ibkr"):
        "PROVISIONAL R-CL806-2: LiveIBKRAdapter.submit_order takes "
        "order_request['conid'] before the symbol map; no caller passes one "
        "today (measured grep, research note section 8). Bounding it is a "
        "venue-order change, not this build's",
}


def _key(symbol: str) -> str:
    value = str(symbol).strip().upper()
    return value[:-3] if value.endswith(".CC") else value


@dataclass(frozen=True)
class Edge:
    """One venue's order edge: what it will send, and whether that list
    bounds it."""
    venue: str
    symbols: FrozenSet[str]
    bounded: bool
    source: str


@dataclass(frozen=True)
class Finding:
    kind: str
    instrument: str
    venue: str
    why: str

    @property
    def key(self) -> Key:
        return (self.kind, self.instrument, self.venue)


@dataclass(frozen=True)
class Reconciliation:
    declared: FrozenSet[str]
    edges: Tuple[Edge, ...]
    records: FrozenSet[Tuple[str, str]]
    findings: Tuple[Finding, ...]
    unknown: Tuple[Finding, ...] = field(default=())
    stale_known: Tuple[Key, ...] = field(default=())

    @property
    def ok(self) -> bool:
        return not self.unknown and not self.stale_known

    def lines(self) -> List[str]:
        out = [f"declared traded_universe: {sorted(self.declared)}"]
        for e in self.edges:
            out.append(f"edge {e.venue}: {sorted(e.symbols)}"
                       f"{'' if e.bounded else ' (UNBOUNDED)'} <- {e.source}")
        out.append(f"eligibility records: {sorted(self.records)}")
        for f in self.findings:
            tag = "NEW  " if f in self.unknown else "known"
            out.append(f"{tag} {f.kind:20s} {f.instrument:8s} {f.venue:7s} {f.why}")
        for k in self.stale_known:
            out.append(f"STALE {k}: carried in KNOWN, no longer true — strike it")
        out.append("OK" if self.ok else "DISAGREES")
        return out


def order_edges(cfg: Mapping) -> Tuple[Edge, ...]:
    """Each venue's order edge, read from the code or config that owns it."""
    from adaptive_apex.execution.live_kraken_adapter import LiveKrakenAdapter
    kraken = Edge(
        "kraken", frozenset(_key(s) for s in LiveKrakenAdapter._ALLOWED_SYMBOLS),
        True, "execution/live_kraken_adapter.py LiveKrakenAdapter._ALLOWED_SYMBOLS")
    conids = (cfg.get("ibkr") or {}).get("symbol_to_conid") or {}
    # Not bounded: LiveIBKRAdapter.submit_order reads order_request["conid"]
    # BEFORE the symbol map, so a caller holding a conid passes no list.
    ibkr = Edge("ibkr", frozenset(_key(s) for s in conids), False,
                "config/system.yaml ibkr.symbol_to_conid (keys)")
    return (kraken, ibkr)


def eligibility_records() -> FrozenSet[Tuple[str, str]]:
    from adaptive_apex.compliance.eligibility_registry import build_default_registry
    reg = build_default_registry()
    return frozenset((_key(a), str(v)) for a, v in reg._records)


def find(declared: Iterable[str], edges: Iterable[Edge],
         records: Iterable[Tuple[str, str]]) -> Tuple[Finding, ...]:
    """Every disagreement among the three, typed and ordered. Pure."""
    dec = frozenset(_key(s) for s in declared)
    eds = tuple(edges)
    recs = frozenset((_key(a), str(v)) for a, v in records)
    out: List[Finding] = []
    routable = set()
    for e in eds:
        if not e.bounded:
            out.append(Finding(EDGE_UNBOUNDED, "*", e.venue,
                               f"{e.source} does not bound what this edge sends"))
        for s in sorted(e.symbols):
            routable.add(s)
            if s not in dec:
                out.append(Finding(ROUTABLE_UNDECLARED, s, e.venue,
                                   "routable, not in traded_universe: G1 never asks about it"))
            if (s, e.venue) not in recs:
                out.append(Finding(ROUTABLE_UNRECORDED, s, e.venue,
                                   "routable, no eligibility record for this venue"))
    for s in sorted(dec):
        if s not in routable:
            out.append(Finding(DECLARED_UNROUTABLE, s, "*",
                               "declared traded, no order edge accepts it"))
        if not any(a == s for a, _ in recs):
            out.append(Finding(DECLARED_UNRECORDED, s, "*",
                               "declared traded, no eligibility record (g1_ready blocks)"))
    order = {k: i for i, k in enumerate(KINDS)}
    return tuple(sorted(out, key=lambda f: (order[f.kind], f.instrument, f.venue)))


def reconcile(cfg: Optional[Mapping] = None, *,
              declared: Optional[Iterable[str]] = None,
              edges: Optional[Iterable[Edge]] = None,
              records: Optional[Iterable[Tuple[str, str]]] = None,
              known: Optional[Mapping[Key, str]] = None) -> Reconciliation:
    """Read the three sources (each overridable, for a planted world) and
    score the disagreements against `known`."""
    if cfg is None and (declared is None or edges is None):
        from adaptive_apex.config import load_yaml
        cfg = load_yaml("config/system.yaml")
    if declared is None:
        from adaptive_apex.config import get_traded_universe
        declared = get_traded_universe(cfg)
    dec = frozenset(_key(s) for s in declared)
    eds = tuple(edges) if edges is not None else order_edges(cfg)
    recs = (frozenset((_key(a), str(v)) for a, v in records)
            if records is not None else eligibility_records())
    known = KNOWN if known is None else known
    findings = find(dec, eds, recs)
    keys = {f.key for f in findings}
    return Reconciliation(
        declared=dec, edges=eds, records=recs, findings=findings,
        unknown=tuple(f for f in findings if f.key not in known),
        stale_known=tuple(sorted(k for k in known if k not in keys)))


def check(cfg: Optional[Mapping] = None, **kw) -> Reconciliation:
    """`reconcile`, raising `UniverseDisagrees` unless every disagreement is
    carried with its basis and every carried one is still true."""
    r = reconcile(cfg, **kw)
    if not r.ok:
        raise UniverseDisagrees("\n".join(r.lines()))
    return r


class UniverseDisagrees(AssertionError):
    """The traded universe, the order edges and the eligibility records
    disagree in a way the estate has not carried with a basis."""


if __name__ == "__main__":                                   # pragma: no cover
    print("\n".join(reconcile().lines()))
