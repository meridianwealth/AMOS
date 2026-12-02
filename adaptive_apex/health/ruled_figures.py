"""I51 HC-ARCH-DRIFT, the direction that starts from the RULING (F20 / CL-92, session A8, 2026-11-20).

THE GAP, NAMED BEFORE THE BUILD (R3; research/R-CL92-reverse-drift.md, pre-registered 1d2f5434).
`cited_values` starts from a constant's own comment and asks whether the owner it cites states the value.
A constant that CONTRADICTS a ruling without citing it is seen by no lens, because no record says which
code carries a ruled figure. Measured 2026-11-20: seven in-force rulings carry a real figure, at eleven
code sites, nine of them with no citation that lens can read; matching by the ruling's own NAME finds two
of the seven, finds one wrongly (four other constants are called ALPHA) and misses four.

WHAT THIS DOES.
  * `BINDINGS`: the DECLARED link from a ruled figure to EVERY site that carries it. Each binding quotes
    the ruling's own words, so the table cannot be extended by assertion.
  * `check`: both directions. From the register: the ruling exists, is in force, and its text still states
    the figure in the quoted words. From the code: each site exists and holds the figure.
  * `unbound`: the in-force rulings whose text carries a number token and that no binding names. A count
    with the ids, reported and never graded (most are list numbering; measured 37 on 2026-11-19).
  * `receipt_from`: one receipt, `HC.arch.ruled_figures`, AMBER when any binding is not AGREE.

WHAT IT DOES NOT DO. It changes no figure and sets none: every number here is quoted from an in-force
ruling and compared for equality. It does not find bindings (recovered links are wrong about one time in
four at this size: the note's graded rows). It does not read BEHAVIOUR against a ruled section: that part
of CL-92 is a plant question and stays open, scoped in the note.

PROVISIONAL R-CL92-1 (self-resolved; health-checker upgrades need no ruling, Hussain 2026-10-05):
engineering declares the bindings, each carrying the ruling's own words; the question is born in shadow.

DETERMINISM: no clock, no randomness; `run_on` is threaded in.
"""
from __future__ import annotations

import ast
import os
import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .ledger import CheckReceipt

QUESTION = "HC.arch.ruled_figures"

AGREE = "AGREE"
DIFFERS = "DIFFERS"
SITE_MISSING = "SITE_MISSING"
QUOTE_ABSENT = "QUOTE_ABSENT"
NOT_IN_FORCE = "RULING_NOT_IN_FORCE"
RULING_MISSING = "RULING_MISSING"


@dataclass(frozen=True)
class Site:
    path: str                   #: repo-relative, forward slashes
    name: str                   #: a module-level constant (`.py`) or a scalar key (`.yaml`)


@dataclass(frozen=True)
class Binding:
    ruling_id: str
    figure: float               #: the ruled figure, in the unit the sites hold it in
    quote: str                  #: the ruling's OWN words stating the figure; must be in its register text
    sites: Tuple[Site, ...]


def _b(ruling: str, figure: float, quote: str, *sites: Tuple[str, str]) -> Binding:
    return Binding(ruling, float(figure), quote, tuple(Site(p, n) for p, n in sites))


#: Each row was read at its site on 2026-11-20 (research/R-CL92-reverse-drift.md, "Sites, measured").
#: Adding a row: quote the ruling's words exactly, name EVERY site, and run tests/test_cl92_ruled_figures.py.
BINDINGS: Tuple[Binding, ...] = (
    _b("R-EST-10", 0.80, "MIN_DIAGONAL = 0.80", ("adaptive_apex/research/regime_fit.py", "MIN_DIAGONAL")),
    _b("R-EST-11", 1.5, "MIN_SD_RATIO = 1.5", ("adaptive_apex/research/regime_fit.py", "MIN_SD_RATIO")),
    _b("R-REG-2", 80, "The effective-N floor stands at 80",
       ("adaptive_apex/scenarios/gate_review.py", "MIN_EFFECTIVE_N"),
       ("adaptive_apex/scenarios/gate_scorer.py", "MIN_EFFECTIVE_N")),
    _b("R-REG-3", 0.40, "The ICC ceiling is pinned at 0.4000",
       ("adaptive_apex/scenarios/gate_review.py", "PLANNING_ICC")),
    _b("R-COV-9", 160.0, "the round-trip cost basis is 160.0 bps", ("config/system.yaml", "round_trip_cost_bps")),
    # F25 / CL-918 (R-CL918-1, RULED, ledger note 6d451fde): R-COV-12 MENTIONS EVT-013's 0.10 and does
    # not set it; the criterion is PROPOSED. Kept bound so the site is still compared with the quote.
    _b("R-COV-12", 0.10, "total variation >= 0.10",
       ("adaptive_apex/runtime/regime_events.py", "TOTAL_VARIATION_THRESHOLD")),
    _b("R-KILL-4", 0.05, "Significance level ALPHA = 0.05",
       ("adaptive_apex/research/hansen_spa.py", "KC4_SIGNIFICANCE_LEVEL")),
    _b("R-KILL-4", 5.0, "expected block length 5.0 periods",
       ("adaptive_apex/research/hansen_spa.py", "KC4_BLOCK_LENGTH")),
    _b("R-KILL-4", 10000, "10,000 resamples", ("adaptive_apex/research/hansen_spa.py", "KC4_RESAMPLES")),
    _b("R-KILL-4", 20260821, "seed 20260821", ("adaptive_apex/research/hansen_spa.py", "KC4_SEED")),
)


@dataclass(frozen=True)
class Finding:
    ruling_id: str
    figure: float
    state: str
    site: Optional[Site]        #: None for a finding about the ruling itself
    detail: str

    @property
    def where(self) -> str:
        return f"{self.site.path} {self.site.name}" if self.site else "the register"


# ------------------------------------------------------------------ reading a site

def _number(node: ast.AST) -> Optional[float]:
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        v = _number(node.operand)
        return None if v is None else (-v if isinstance(node.op, ast.USub) else v)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
            and not isinstance(node.value, bool):
        return float(node.value)
    return None


def py_constants(src: str) -> Dict[str, List[float]]:
    """Every module-level NAME = number of a source, by name; a name bound twice carries both values."""
    out: Dict[str, List[float]] = {}
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return out
    for node in tree.body:
        if isinstance(node, ast.Assign):
            targets, value = node.targets, node.value
        elif isinstance(node, ast.AnnAssign) and node.value is not None:
            targets, value = [node.target], node.value
        else:
            continue
        v = _number(value)
        if v is None:
            continue
        for t in targets:
            if isinstance(t, ast.Name):
                out.setdefault(t.id, []).append(v)
    return out


_YAML_SCALAR = re.compile(r"^\s*([A-Za-z_][\w.-]*)\s*:\s*([-+]?\d[\d_]*(?:\.\d+)?(?:[eE][-+]?\d+)?)\s*(?:#.*)?$")


def yaml_scalars(src: str) -> Dict[str, List[float]]:
    """Every `key: number` line of a YAML text, by key, at any depth; a key written twice carries both."""
    out: Dict[str, List[float]] = {}
    for line in src.splitlines():
        m = _YAML_SCALAR.match(line)
        if m:
            out.setdefault(m.group(1), []).append(float(m.group(2).replace("_", "")))
    return out


def site_values(repo: str, site: Site) -> Optional[List[float]]:
    """The value(s) a site holds, [] when the file has no such name, None when the file is not there."""
    p = os.path.join(repo, *site.path.split("/"))
    try:
        with open(p, encoding="utf-8") as fh:
            src = fh.read()
    except OSError:
        return None
    table = yaml_scalars(src) if site.path.endswith((".yaml", ".yml")) else py_constants(src)
    return table.get(site.name, [])


# ------------------------------------------------------------------ the check

def _in_force(ruling) -> bool:
    status = getattr(ruling, "status", None)
    return str(getattr(status, "name", status)) == "IN_FORCE"


def _flat(text: str) -> str:
    return " ".join(str(text).split())


def check(repo: str = ".", rulings: Optional[Iterable] = None,
          bindings: Sequence[Binding] = BINDINGS) -> List[Finding]:
    """One finding per (binding, site), and one more per binding whose RULING no longer backs it."""
    if rulings is None:
        from adaptive_apex.governance.ruling_register import RULINGS as rulings
    by_id = {r.ruling_id: r for r in rulings}
    out: List[Finding] = []
    for b in bindings:
        r = by_id.get(b.ruling_id)
        if r is None:
            out.append(Finding(b.ruling_id, b.figure, RULING_MISSING, None,
                               f"{b.ruling_id} is not in the register; its binding of {b.figure:g} stands on nothing"))
        elif not _in_force(r):
            out.append(Finding(b.ruling_id, b.figure, NOT_IN_FORCE, None,
                               f"{b.ruling_id} is {getattr(r.status, 'name', r.status)}"
                               + (f", superseded by {r.superseded_by}" if getattr(r, "superseded_by", None) else "")
                               + f"; the binding of {b.figure:g} names a ruling no longer in force"))
        elif _flat(b.quote) not in _flat(r.text):
            out.append(Finding(b.ruling_id, b.figure, QUOTE_ABSENT, None,
                               f"{b.ruling_id}'s register text no longer says \"{b.quote}\": the ruling moved "
                               f"or the binding was never its words"))
        for s in b.sites:
            vals = site_values(repo, s)
            if not vals:
                what = "the file is not there" if vals is None else "the file has no such name"
                out.append(Finding(b.ruling_id, b.figure, SITE_MISSING, s, f"{s.path} {s.name}: {what}"))
            elif all(v == b.figure for v in vals):
                out.append(Finding(b.ruling_id, b.figure, AGREE, s, ""))
            else:
                held = ", ".join(f"{v:g}" for v in vals)
                out.append(Finding(b.ruling_id, b.figure, DIFFERS, s,
                                   f"{s.path} {s.name} = {held}; {b.ruling_id} rules {b.figure:g} "
                                   f"(\"{b.quote}\")"))
    return out


# ------------------------------------------------------------------ coverage

_NOT_A_FIGURE = re.compile(
    r"\d{4}-\d{2}-\d{2}"                               # a date
    r"|\b[A-Z][A-Za-z]*(?:-[A-Z0-9a-z]+)*-\d+[a-z]?\b"  # an id: R-EST-3, EVT-013, CL-92
    r"|§\s?\d+(?:\.\d+)*"                              # a section
    r"|\b(?:addendum|addenda|section|step|option|item|conjunct|part|row|line|rg|kc|gate)[- ]?\d+(?:\.\d+)*",
    re.I)
_NUMBER = re.compile(r"(?<![\w.])\d[\d,_]*(?:\.\d+)?(?![\w])")


def unbound(rulings: Optional[Iterable] = None, bindings: Sequence[Binding] = BINDINGS) -> List[str]:
    """In-force rulings whose text still holds a number token after dates, ids, sections and list numbering
    are taken out, and that no binding names. A coarse reader by design: it over-counts, never under."""
    if rulings is None:
        from adaptive_apex.governance.ruling_register import RULINGS as rulings
    bound = {b.ruling_id for b in bindings}
    return sorted(r.ruling_id for r in rulings
                  if _in_force(r) and r.ruling_id not in bound
                  and _NUMBER.search(_NOT_A_FIGURE.sub(" ", _flat(r.text))))


# ------------------------------------------------------------------ the receipt

def receipt_from(run_on: str, findings: List[Finding], unbound_ids: Sequence[str],
                 shadow: bool = False) -> CheckReceipt:
    bad = [f for f in findings if f.state != AGREE]
    sites = [f for f in findings if f.site is not None]
    agree = sum(1 for f in sites if f.state == AGREE)
    tail = (f"{agree} of {len(sites)} bound sites hold their ruled figure, over "
            f"{len({(f.ruling_id, f.figure) for f in findings})} ruled figure(s) of "
            f"{len({f.ruling_id for f in findings})} ruling(s); {len(unbound_ids)} in-force ruling(s) carry a "
            f"number and have NO binding (reported, not graded)")
    if bad:
        head = (f"{len(bad)} binding(s) do not hold: "
                + "; ".join(f"[{f.state}] {f.detail}" for f in bad[:12]))
        outcome = "AMBER"
    else:
        head, outcome = "every bound site holds the figure its ruling states, in the ruling's own words", "GREEN"
    detail = f"{head} || {tail}"
    if shadow and outcome == "AMBER":
        outcome, detail = "SKIPPED", ("SHADOW — not adopted by the detector gate, so not raised; "
                                      "it would read AMBER: " + detail)
    return CheckReceipt(run_on=run_on, checker="ARCHITECTURE", component_no=48,
                        component_label="Shared truth layer", question_id=QUESTION, outcome=outcome,
                        seed=None, inputs_note="the ruling register; the declared bindings "
                        "(adaptive_apex/health/ruled_figures.py BINDINGS) and the sites they name",
                        detail=detail)


def ruled_figures_receipt(run_on: str, repo: str = ".", shadow: bool = False
                          ) -> Tuple[CheckReceipt, List[Finding]]:
    findings = check(repo)
    return receipt_from(run_on, findings, unbound(), shadow), findings
