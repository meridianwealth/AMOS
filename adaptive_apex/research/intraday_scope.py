"""Where the sub-day family is hunted, in what order, and on what delay — the
ruled scope read from dated data (CL-517, R-CL517-1, ledger addendum 1056).

THE GAP (R3)
============
The ruling makes the venue scope ADJUSTABLE: "where we get better and more
edge we do the first look over there". Nothing in the loop could hold a venue
scope as data (every F04 scope is code in `family_scope.decide`), order the
venue classes a family looks at, or name a class that is admitted but waiting
on a measurement. Without this module the scope would be code (a rebuild to
widen), the order would be the queue's, and a US name would be hunted against
a bound the ruling refuses to charge.

WHAT IT IS
==========
* `load` — `config/intraday_scope.yaml`, one entry per venue class with its
  state, date, basis and measurement.
* `decide(symbol)` — IN, WAITING (an admitted class whose name lacks the
  measurement it waits on, named), DECLARED (a class the ruling names but has
  not admitted) or OUT, with the reason.
* `look_order` — the admitted classes ordered by MEASURED net edge: the mean
  annualised holdout Sharpe, net of the charged cost, over the family's judged
  rows on that class (`performance.holdout.sharpe_annualised`, recorded on
  every judged row since F09). A class with no judged row is UNMEASURED and
  comes after every measured class, cheapest first by the registry's own
  all-in round trip at the creation notional (its `cost_reference` names,
  priced by `cell_cost.registry_cost`, T2's own oracle). Re-read every sweep,
  so a class whose measured edge improves moves to the front with no ruling.
* `opened(class, order, looks)` — the ORDER ACTS: a class is opened to the
  family only once every class ahead of it holds at least one look. The sweep
  looks at every admitted cell it is handed (`hunt_allocation`'s own
  docstring), so ordering a queue would change nothing; sequencing which class
  is ADMITTED is what makes the leading class the first look.

WHAT IT DOES THAT NO CHECK REQUIRES: every refusal says what it waits on; the
order prints its basis per class; widening is one dated edit.

R1 PROVENANCE: the classes, states and conditions are the ruling's words. The
net-edge statistic is the judged row's own recorded figure (no new estimator).
`MIN_LOOKS_TO_OPEN` 1 is the ruling's "first look": the class ahead has been
looked at once. The cost tie-break is CHOSEN A PRIORI: with no net result, the
cheaper venue needs the smaller gross edge to pass, the reading the ruling
accepted from the evidence (addendum 1056).

DETERMINISM: no clock; `as_of` is a parameter; ties break by class name.
"""

from __future__ import annotations

import json
import os
import statistics
from dataclasses import dataclass, field
from typing import Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672

VERSION = "intraday-scope-reader-1"
CONFIG = os.path.join("config", "intraday_scope.yaml")

IN = "IN"
WAITING = "WAITING"
DECLARED = "DECLARED"
OUT = "OUT"

ADMITTED = "admitted"
ON_MEASURED_SPREAD = "admitted_on_measured_spread"
DECLARED_SECOND = "declared_second"
STATES = (ADMITTED, ON_MEASURED_SPREAD, DECLARED_SECOND)

MIN_LOOKS_TO_OPEN = 1


class IntradayScopeMisuse(ValueError):
    """The scope file or a question to it is malformed."""


@dataclass(frozen=True)
class VenueClass:
    name: str
    match: Mapping
    state: str
    since: str
    basis: str
    measurement: str = ""
    condition: str = ""
    measured_spread_names: Tuple[str, ...] = ()
    cost_reference: Tuple[str, ...] = ()

    def matches(self, symbol: str) -> bool:
        m = self.match
        if not symbol.endswith(str(m.get("suffix", ""))):
            return False
        base = symbol.split(".")[0][:3].upper()
        if m.get("base") and base not in m["base"]:
            return False
        if m.get("exclude_base") and base in m["exclude_base"]:
            return False
        return True


@dataclass(frozen=True)
class Scope:
    version: str
    family: str
    ruling: str
    classes: Tuple[VenueClass, ...]

    def class_of(self, symbol: str) -> Optional[VenueClass]:
        for c in self.classes:
            if c.matches(symbol):
                return c
        return None

    def decide(self, symbol: str) -> Tuple[str, str, Optional[str]]:
        """(IN / WAITING / DECLARED / OUT, the reason, the class name)."""
        c = self.class_of(symbol)
        if c is None:
            return OUT, (f"{symbol}: no venue class of the sub-day scope "
                         f"({self.ruling}) holds it"), None
        if c.state == ADMITTED:
            return IN, f"{c.name}: admitted {c.since} ({c.basis})", c.name
        if c.state == ON_MEASURED_SPREAD:
            if symbol in c.measured_spread_names:
                return IN, (f"{c.name}: admitted {c.since}; {symbol} carries a "
                            "measured quote spread"), c.name
            return WAITING, (f"WAITING ON A MEASURED SPREAD: {symbol} ({c.name}, "
                             f"{c.basis})"), c.name
        return DECLARED, (f"{c.name}: declared, not admitted ({c.condition})"
                          ), c.name

    def admitted_classes(self) -> List[VenueClass]:
        return [c for c in self.classes if c.state in (ADMITTED, ON_MEASURED_SPREAD)]


def _parse(doc: Mapping) -> Scope:
    if not isinstance(doc, Mapping):
        raise IntradayScopeMisuse("the scope file is not a mapping")
    classes = []
    for e in doc.get("classes") or ():
        state = e.get("state")
        if state not in STATES:
            raise IntradayScopeMisuse(f"class {e.get('class')!r}: state {state!r}")
        for k in ("class", "match", "since", "basis"):
            if not e.get(k):
                raise IntradayScopeMisuse(f"class {e.get('class')!r} has no {k!r}: "
                                          "every entry is dated and based")
        classes.append(VenueClass(
            name=str(e["class"]), match=dict(e["match"]), state=state,
            since=str(e["since"]), basis=" ".join(str(e["basis"]).split()),
            measurement=" ".join(str(e.get("measurement") or "").split()),
            condition=" ".join(str(e.get("condition") or "").split()),
            measured_spread_names=tuple(e.get("measured_spread_names") or ()),
            cost_reference=tuple(e.get("cost_reference") or ())))
    names = [c.name for c in classes]
    if len(set(names)) != len(names):
        raise IntradayScopeMisuse(f"a class is listed twice: {names}")
    return Scope(version=str(doc.get("version") or ""),
                 family=str(doc.get("family") or ""),
                 ruling=str(doc.get("ruling") or ""), classes=tuple(classes))


def load(root: str = ".") -> Scope:
    import yaml
    with open(os.path.join(root, CONFIG), encoding="utf-8") as fh:
        return _parse(yaml.safe_load(fh))


# ---------------------------------------------------------------- the order
@dataclass(frozen=True)
class OrderRow:
    name: str
    rank: int
    measured: bool
    net_sharpe: Optional[float]
    judged: int
    cost_bps: Optional[float]
    basis: str

    def as_record(self) -> dict:
        return {"class": self.name, "rank": self.rank, "measured": self.measured,
                "net_sharpe_annualised_mean": self.net_sharpe,
                "judged_rows": self.judged, "cost_round_trip_bps": self.cost_bps,
                "basis": self.basis}


def judged_rows(paths: Iterable[str], family: str) -> List[dict]:
    """The family's judged rows from the loop's pass and failure ledgers,
    read through the shared reader; a line naming another family is skipped
    before it is parsed."""
    from adaptive_apex.runtime.durable_replace import read_shared_text
    out, key = [], f'"family": "{family}"'
    for p in paths:
        if not os.path.exists(p):
            continue
        for line in _jsonl_rows.lines(read_shared_text(p).splitlines()):
            if key not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("family") == family:
                out.append(row)
    return out


def _net_sharpe(row: Mapping) -> Optional[float]:
    try:
        v = row["performance"]["holdout"]["sharpe_annualised"]
        return None if v is None else float(v)
    except (KeyError, TypeError, ValueError):
        return None


def look_order(scope: Scope, rows: Sequence[Mapping], *, as_of: str,
               cost_of: Optional[Callable[[str, str], Optional[float]]] = None,
               root: str = ".") -> List[OrderRow]:
    """The admitted classes in look order (see the module docstring)."""
    from adaptive_apex.research import cell_cost as cc

    def _cost(sym):
        if cost_of is not None:
            return cost_of(sym, as_of)
        px = None
        if sym.endswith(".US"):
            # a per-share schedule is priced at a share price: the last cached
            # daily close on or before `as_of` (as T2 prices it)
            from adaptive_apex.research import family_scope as fs
            closes = [v for d, v in fs.read_closes(os.path.join(
                root, "data", "cache", sym.replace(".", "_") + "_daily.csv")) if d <= as_of]
            px = closes[-1] if closes else None
        r = cc.registry_cost(sym, as_of=as_of, share_price_usd=px)
        return r.round_trip * 1e4 if r.priced else None

    measured, unmeasured = [], []
    for c in scope.admitted_classes():
        vals = [v for v in (_net_sharpe(r) for r in rows
                            if c.matches(str(r.get("instrument") or ""))) if v is not None]
        costs = [x for x in (_cost(s) for s in c.cost_reference) if x is not None]
        cost = round(statistics.median(costs), 4) if costs else None
        if vals:
            m = round(statistics.fmean(vals), 6)
            measured.append((-m, c.name, m, len(vals), cost))
        else:
            unmeasured.append((cost if cost is not None else float("inf"), c.name, cost))
    out, rank = [], 1
    for _neg, name, m, n, cost in sorted(measured):
        out.append(OrderRow(name, rank, True, m, n, cost,
                            f"MEASURED: mean holdout net Sharpe {m} over {n} judged row(s)"))
        rank += 1
    for _k, name, cost in sorted(unmeasured):
        out.append(OrderRow(name, rank, False, None, 0, cost,
                            "UNMEASURED: no judged row yet; after every measured "
                            f"class, by registry all-in round trip {cost} bps"))
        rank += 1
    return out


def opened(name: str, order: Sequence[OrderRow], looks: Mapping[str, int]
           ) -> Tuple[bool, str]:
    """Is class `name` open to the family? Only once every class ahead of it
    holds at least MIN_LOOKS_TO_OPEN look(s)."""
    for row in order:
        if row.name == name:
            return True, f"{name}: rank {row.rank} of {len(order)} ({row.basis})"
        if looks.get(row.name, 0) < MIN_LOOKS_TO_OPEN:
            return False, (f"WAITING ON THE LOOK ORDER: {name} opens once "
                           f"{row.name} (rank {row.rank}, {row.basis}) has a look")
    return False, f"{name}: not an admitted class"


def looks_by_class(scope: Scope, progress_path: str, family: str) -> Dict[str, int]:
    """Charged looks of `family` per venue class, from the progress ledger's
    family cells (`SYM|family|...`); a line naming another family is skipped
    before it is parsed."""
    from adaptive_apex.runtime.durable_replace import read_shared_text
    out: Dict[str, int] = {}
    if not os.path.exists(progress_path):
        return out
    key = f'"family": "{family}"'
    for line in _jsonl_rows.lines(read_shared_text(progress_path).splitlines()):
        if key not in line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            continue
        cell = str(row.get("cell") or "")
        if row.get("family") != family or "|" not in cell:
            continue
        from adaptive_apex.research.cost_relook import is_relook_row
        if is_relook_row(row):
            continue    # F10 / CL-802 (pin 8): a relook is not a new look
        c = scope.class_of(cell.split("|", 1)[0])
        if c is not None:
            out[c.name] = out.get(c.name, 0) + 1
    return out
