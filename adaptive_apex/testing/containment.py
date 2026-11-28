"""The T2 gate proves CONTAINMENT, not proximity — build order line 14
(item 12), built 2026-09-19 under the 2026-09-19 ruling (never blocked
on evidence: build, wire, prove with a planted pass; the ruling on the
gate is requested when real dispersion exists — addendum 295).

THE GAP, NAMED (R3). `promotion_judge.t2_promotion_gate` condition (c)
was `abs(paper_shortfall_mean_bps) <= cost_dial_bps` — a threshold test
on a POINT ESTIMATE — and `scripts/loop_tester.py` re-asks it every
hourly cycle, taking the first yes. Measured (addendum 294, arm 7 of
scripts/mc_anytime_valid_gate.py, 20,000 paths): a strategy whose TRUE
cost sits exactly ON the dial passes 0.9441 of the time where one honest
look passes it 0.3983. Every individual check is correct; the defect is
re-asking a point estimate. It does not bite today only because no
strategy has the fills to pass anything — which is exactly when to
build the gate, not after.

THE MECHANISM. Condition (c) becomes `abs(mean) + hw <= dial` with `hw`
the anytime-valid half-width — Robbins' normal-mixture boundary (Howard,
Ramdas, McAuliffe & Sekhon 2021, the sub-Gaussian mixture boundary) with
the running sample variance plugged in:
    hw_n = sqrt( s^2 * 2(n rho + 1) / (n^2 rho) * ln( sqrt(n rho + 1) / alpha ) )
rho = 1/30 tunes the boundary tightest at T-R3's own n >= 30 floor (a
stated choice, not a fitted one); alpha = 0.05. Both halves are required
and the harness says why: containment with the FIXED-n width still leaks
0.2198 (an early lucky variance shrinks a fixed-n width fast enough);
with the uniform width it leaks 0.0130; and a strategy whose true cost is
30% of the dial still passes 1.0000 of the time, at 2.41x the fills.
Condition (d)'s 25%-of-dial line and its 95% confidence are UNTOUCHED —
this changes what is asked of the MEAN, not how precise the ruler is.

WHAT THIS DOES THAT THE CHECK DOES NOT REQUIRE
===============================================
- BOTH WIDTHS ARE ON THE RECORD, and the point test beside them: a
  reader sees whether a verdict turned on the ruler, and by how much.
- DISPERSION ZERO IS NAMED, NOT HIDDEN. Paper charges its declared cost
  by construction, so today every paper shortfall is the same number and
  s^2 = 0: containment collapses to the point test and the record SAYS
  so ("dispersion zero: containment reads the point"). That is the
  honest first state; the mechanism starts grading the day real
  dispersion arrives, and the ruling is asked for then.
- THE PROVISIONAL LABEL RIDES ON EVERY RESULT — the gate's own result
  says it is provisional under the ruling, so a pass today cannot be read
  as a pass under a ruled gate.
- ONE IMPLEMENTATION. `uniform_half_width` is the harness's `uniform_hw`
  ported verbatim; tests pin the two numerically identical so the gate
  is graded by exactly the arithmetic the break-test measured.

DETERMINISM: pure arithmetic; no clock, no randomness.

Dated note, 2026-10-13 (F68 / CL-208, R-F68-1): ONE UNIT EACH SIDE
=================================================================
`contain` is unit-agnostic arithmetic: the sample and the dial must already
be in the same unit, and nothing here can tell. The T2 gate gave it PER-FILL
(one-way) shortfalls and a ROUND-TRIP dial, so a cost up to twice the model
read CONTAINED (`scripts/mc_f68_forward_cost_basis.py` leg M: 10.35% of
worlds whose true per-fill cost is 2x the model, at the dispersions decision
3's own break-test covered). `contain_cost` is the unit-declared entry point
and the only one the gate calls: it takes the per-fill sample and the
round-trip dial BY NAME, halves the dial (the mean of the BUY and SELL legs;
a strategy's fills alternate entry and exit, so the mean over its fills
weights each leg equally to within one open fill — the per-leg asymmetry,
SEC/FINRA on sells, is under 0.1 bps on the registry's US rows), and
contains within an EXPLICIT margin:

    CONTAINED  iff  n >= floor  and  |mean_fill| + hw  <=  (1 + COST_MARGIN) x d_fill

A zero margin cannot be used: a correctly modelled cost sits ON a
zero-margin boundary and is never contained (EMA/CPMP 2005 §V.5.1; leg M,
P = 0.01). The margin is R-F68-1, self-resolved and PROVISIONAL —
research/R-F68-forward-cost-basis.md carries the rule, its departure and the
literature's objection to how it was chosen.

Dated note, 2026-10-14 (F68 / CL-225): THE LOWER SIDE, AND THE FLAT FEE
=======================================================================
THE GAP, NAMED (R3). (c) is a ceiling, so a registry that OVERSTATES cost
always passes and nothing forward says so; and because the margin multiplies
the ALL-IN figure, a flat fee lends its size to the spread: AMD at its
deployed size (flat 97% of the per-fill model) hides a 3x spread error.
`venue_fee_measure` already reads the registry's FEES and QUOTED spreads
against the venue in both directions; nothing reads it against FILLS.

THE MECHANISM. `contain_cost` keeps its verdict exactly (the spec's ceiling;
CL-65 decision 3's all-in at the deployed size) and records `fidelity`
beside it: two one-sided anytime-valid bounds on the SIGNED mean against a
ratio band model / 1.5 .. model x 1.5, at the ALL-IN level and at the
UNCERTAIN level (the contractual flat removed from both sides). It decides
nothing; it says UNDERSTATED, OVERSTATED, CONSISTENT, UNRESOLVED or
UNMEASURED, and on paper fills it says the comparison is model against model.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional, Sequence

#: Two-sided 95% — T-R3's own confidence, unchanged.
ALPHA = 0.05
Z_95 = 1.959963984540054
#: T-R3's own fill floor.
FLOOR_N = 30
#: The mixture boundary is tuned tightest at this n — the floor. A
#: stated choice (addendum 294), not fitted.
RHO_TUNE_N = 30

PROVISIONAL = ("item 12 (build order line 14) built and wired 2026-09-19 "
               "under the never-blocked ruling; the ruling that makes "
               "containment THE gate is requested when real paper dispersion "
               "exists (addendum 295) — until then this result is provisional")


#: R-F68-1 (self-resolved 2026-10-13, PROVISIONAL until Hussain's word): the
#: realised all-in per-fill cost may exceed the registry's all-in per-fill
#: model at the deployed size by at most this fraction and read contained.
#: BASIS: chosen by a rule pre-registered before the simulation ran
#: (research/R-F68-forward-cost-basis.md §0): the smallest of {0.25, 0.5,
#: 0.75, 1.0} containing a correctly modelled cost >= 95% and a 2x cost <= 5%
#: within 480 fills, over the planted worlds AND decision 3's own scenarios
#: (scripts/mc_f68_forward_cost_basis.py legs M and R, grade E/D). 1.0 is the
#: margin the unit slip had applied silently, and it fails the 2x test.
COST_MARGIN = 0.5

R_F68_1 = ("R-F68-1 (2026-10-13, self-resolved, PROVISIONAL): per-fill cost "
           "contained within (1 + %.2f) x the per-fill all-in model; "
           "research/R-F68-forward-cost-basis.md" % COST_MARGIN)


class ContainmentMisuse(Exception):
    """Asked in a way the arithmetic cannot answer honestly."""


def fixed_half_width(var: float, n: int) -> float:
    """The former ruler: 1.96 * sqrt(s^2 / n). Kept for the record beside
    the uniform width, never for the verdict."""
    return Z_95 * math.sqrt(var / n) if n > 0 else float("inf")


def uniform_half_width(var: float, n: int, *, rho: Optional[float] = None,
                       alpha: float = ALPHA) -> float:
    """Robbins normal-mixture boundary — valid at ALL n simultaneously.
    Ported verbatim from scripts/mc_anytime_valid_gate.uniform_hw."""
    if n <= 0 or var < 0:
        return float("inf")
    if rho is None:
        rho = 1.0 / RHO_TUNE_N
    inner = (2.0 * (n * rho + 1.0)) / (n * n * rho)
    return math.sqrt(var * inner * math.log(math.sqrt(n * rho + 1.0) / alpha))


@dataclass(frozen=True)
class Containment:
    n: int
    mean_bps: Optional[float]
    var_bps2: Optional[float]
    hw_uniform_bps: Optional[float]
    hw_fixed_bps: Optional[float]
    dial_bps: float
    #: THE verdict: abs(mean) + hw_uniform <= dial, at n >= floor.
    contained: bool
    #: Reported beside, never the verdict.
    contained_fixed: Optional[bool]
    point_inside: Optional[bool]
    reason: str
    provisional: str = PROVISIONAL
    #: F68: the units and margin when asked through `contain_cost`; None for a
    #: bare `contain` call, whose record is unchanged.
    units: Optional[dict] = None
    #: CL-225: the two-sided fidelity reading beside the verdict, which it
    #: never decides; None for a bare `contain` call.
    fidelity: Optional[dict] = None

    def as_record(self) -> dict:
        rec = self._base_record()
        if self.units is not None:
            rec["units"] = dict(self.units)
        if self.fidelity is not None:
            rec["fidelity"] = dict(self.fidelity)
        return rec

    def _base_record(self) -> dict:
        return {"n": self.n, "mean_bps": self.mean_bps, "var_bps2": self.var_bps2,
                "hw_uniform_bps": self.hw_uniform_bps, "hw_fixed_bps": self.hw_fixed_bps,
                "dial_bps": self.dial_bps, "contained": self.contained,
                "contained_fixed_reported": self.contained_fixed,
                "point_inside_reported": self.point_inside,
                "reason": self.reason, "provisional": self.provisional,
                "basis": ("Robbins normal-mixture boundary, rho = 1/%d, alpha = %.2f "
                          "(Howard et al. 2021; addendum 294 arm 7)" % (RHO_TUNE_N, ALPHA))}


def contain(shortfalls_bps: Sequence[float], *, cost_dial_bps: float,
            floor_n: int = FLOOR_N) -> Containment:
    """Is the strategy's mean shortfall PROVEN inside the dial: the whole
    anytime-valid interval within it, at n >= the floor. Below the floor
    nothing is proven; a zero dispersion is named."""
    if cost_dial_bps is None or cost_dial_bps <= 0:
        raise ContainmentMisuse("a non-positive cost dial cannot contain anything")
    xs = [float(x) for x in shortfalls_bps]
    n = len(xs)
    if n == 0:
        return Containment(0, None, None, None, None, float(cost_dial_bps), False,
                           None, None, "no fills: nothing to contain")
    m = sum(xs) / n
    var = (sum((x - m) ** 2 for x in xs) / (n - 1)) if n > 1 else 0.0
    hw_u = uniform_half_width(var, n)
    hw_f = fixed_half_width(var, n)
    point = abs(m) <= cost_dial_bps
    c_u = (abs(m) + hw_u) <= cost_dial_bps
    c_f = (abs(m) + hw_f) <= cost_dial_bps
    if n < floor_n:
        return Containment(n, m, var, hw_u, hw_f, float(cost_dial_bps), False, c_f, point,
                           f"n={n} below the {floor_n} floor (T-R3): nothing is proven "
                           f"inside the dial yet (point {'inside' if point else 'outside'})")
    if var == 0.0:
        reason = (f"dispersion zero: containment reads the point ({m:.2f} bps vs dial "
                  f"{cost_dial_bps:.2f}) — paper charges its declared cost by "
                  "construction; the ruler has nothing to measure until real fills")
    else:
        reason = (f"|mean| {abs(m):.2f} + hw {hw_u:.2f} = {abs(m) + hw_u:.2f} bps vs "
                  f"dial {cost_dial_bps:.2f} at n={n} "
                  f"({'contained' if c_u else 'NOT contained'}; fixed-n ruler would say "
                  f"{'contained' if c_f else 'not contained'})")
    return Containment(n, m, var, hw_u, hw_f, float(cost_dial_bps), c_u, c_f, point, reason)


#: CL-225: what a fidelity reading can say. It is RECORDED beside (c)'s
#: verdict and decides nothing (research/R-CL225-containment-fidelity.md §0).
UNDERSTATED, OVERSTATED, CONSISTENT, UNRESOLVED, UNMEASURED = (
    "UNDERSTATED", "OVERSTATED", "CONSISTENT", "UNRESOLVED", "UNMEASURED")

#: The reading's domain: Cochran's rule, n > 25 G1^2 (Cochran 1977,
#: Sampling Techniques §2.15, named by Sugden, Smith & Jones 2000), PRIMARY
#: SOURCE CITED as quoted by Kott & Levine 2024, Survey Methodology 50(2)
#: p.543; neither original was read from source. The rule is stated for the
#: POPULATION skewness; this reads the SAMPLE's, and whether that is enough
#: here was MEASURED, not assumed (scripts/mc_cl225_containment_fidelity.py
#: leg U: worst false reading 0.95% with it, 36% without). The per-tail rule
#: Kohavi et al. 2014 give for a t-interval, 355 s^2, is the argument the
#: other way; leg U measures it as a sensitivity arm.
DOMAIN_SKEW_COEF = 25.0
DOMAIN_BASIS = ("n > 25 G1^2 (Cochran's rule), G1 read from the sample; "
                "with the 30-fill floor")

#: Where the sample came from. Paper fills charge the twin's declared class
#: rate (`asset_access.SIDE_COST_BY_CLASS`, open row G10), so a reading on them
#: compares two MODELS; only a venue fill tests the registry against the venue.
SAMPLE_SOURCES = ("paper", "venue")
_SOURCE_NOTE = {
    "paper": ("paper fills charge the twin's declared class rate (open row G10): "
              "this reading compares that rate with the registry, model against "
              "model, and says nothing about the venue"),
    "venue": "venue fills: this reading tests the registry against the venue",
}


def fidelity_reading(sample_bps: Sequence[float], *, model_bps: Optional[float],
                     margin: float = COST_MARGIN, floor_n: int = FLOOR_N,
                     level: str = "all_in") -> dict:
    """CL-225: is the model proven too LOW, proven too HIGH, proven inside a
    ratio band, or none yet? Two one-sided anytime-valid bounds on the SIGNED
    mean (each at ALPHA, the shipped width), against a band symmetric on the
    ratio scale, model / (1 + margin) to model x (1 + margin) — the
    bioequivalence form (Schuirmann 1987; FDA 2001). Re-askable every cycle
    because the width is valid at every n at once (Howard et al. 2021).

    A RECORD, never a verdict: (c) is a ceiling, and a strategy cheaper than
    its model is not held back for it. What reads this is the registry's own
    correction route — a dated version, never an automatic one."""
    out = {"level": level, "margin": float(margin)}
    if model_bps is None or not math.isfinite(float(model_bps)) or float(model_bps) <= 0:
        out.update(state=UNMEASURED, reason=f"no positive {level} model to read against "
                                            f"({model_bps!r})")
        return out
    model = float(model_bps)
    xs = [float(x) for x in sample_bps]
    n = len(xs)
    down, up = model / (1.0 + margin), model * (1.0 + margin)
    out.update(n=n, model_bps=model, band_bps=[down, up])
    if n < floor_n:
        out.update(state=UNMEASURED, reason=f"n={n} below the {floor_n} floor (T-R3)")
        return out
    m = sum(xs) / n
    var = sum((x - m) ** 2 for x in xs) / (n - 1)
    hw = uniform_half_width(var, n)
    lo, hi = m - hw, m + hw
    # THE DOMAIN (CL-225, declared after leg U refuted validity there — the
    # pre-registered remedy, §0 rule 4): a mean's interval built on the
    # sample variance is only as good as the normal approximation, which
    # heavy SKEW breaks — a right-skewed cost's early mean and variance are
    # both usually low, so it reads OVERSTATED falsely. Cochran's rule,
    # n > 25 x G1^2, G1 the skewness, read here from the sample. Outside it
    # the reading claims nothing and says why.
    m2 = sum((x - m) ** 2 for x in xs) / n
    m3 = sum((x - m) ** 3 for x in xs) / n
    g1 = (m3 / m2 ** 1.5) if m2 > 0 else 0.0
    n_domain = DOMAIN_SKEW_COEF * g1 * g1
    out["domain"] = {"g1": g1, "n_needed": n_domain, "in_domain": n > n_domain,
                     "basis": DOMAIN_BASIS}
    if not n > n_domain:
        out.update(state=UNRESOLVED, mean_bps=m, hw_bps=hw, lo_bps=lo, hi_bps=hi,
                   reason=(f"outside the reading's domain: skewness {g1:.2f} needs "
                           f"n > {n_domain:.0f} for the mean's normal approximation "
                           f"(Cochran's rule), n={n}: nothing is claimed"))
        return out
    if lo > up:
        state = UNDERSTATED
    elif hi < down:
        state = OVERSTATED
    elif lo >= down and hi <= up:
        state = CONSISTENT
    else:
        state = UNRESOLVED
    out.update(state=state, mean_bps=m, hw_bps=hw, lo_bps=lo, hi_bps=hi,
               ratio_lo=lo / model, ratio_hi=hi / model,
               reason=(f"mean {m:.3f} +/- {hw:.3f} bps (anytime-valid) against the "
                       f"band {down:.3f}..{up:.3f} around the {level} model "
                       f"{model:.3f}: {state}"))
    return out


def fidelity_block(per_fill_shortfalls_bps: Sequence[float], *, d_fill: float,
                   flat_per_fill_bps: Optional[float], sample_source: Optional[str],
                   margin: float = COST_MARGIN, floor_n: int = FLOOR_N) -> dict:
    """Both levels of the reading. ALL-IN reads the sample against d_fill.
    UNCERTAIN removes the CONTRACTUAL flat per fill from both sides — the
    registry's own split (`cost_dial._rate_and_size_terms`) — so a flat fee
    can no longer lend its size to an error in the spread, slippage or impact
    model (CL-225's second half). The flat is a schedule fact at the size, not
    an estimate; a fill whose real flat differs shows in the residual, so the
    removal can only make the uncertain level stricter, never laxer."""
    src = sample_source if sample_source in SAMPLE_SOURCES else None
    xs = [float(x) for x in per_fill_shortfalls_bps]
    blk = {
        "decides": False,
        "sample_source": src or "undeclared",
        "source_note": _SOURCE_NOTE.get(src, "the caller did not say where the "
                                              "fills came from"),
        "all_in": fidelity_reading(xs, model_bps=d_fill, margin=margin,
                                   floor_n=floor_n, level="all_in"),
        "basis": ("CL-225 (2026-10-14): research/R-CL225-containment-fidelity.md; "
                  "the band reuses R-F68-1's margin, no new parameter"),
    }
    if flat_per_fill_bps is None:
        blk["uncertain"] = {"level": "uncertain", "state": UNMEASURED,
                            "reason": "no contractual flat term supplied for the size, "
                                      "so the uncertain component cannot be separated"}
    else:
        f = float(flat_per_fill_bps)
        blk["flat_per_fill_bps"] = f
        blk["uncertain"] = fidelity_reading([x - f for x in xs], model_bps=d_fill - f,
                                            margin=margin, floor_n=floor_n,
                                            level="uncertain")
    return blk


def contain_cost(per_fill_shortfalls_bps: Sequence[float], *,
                 round_trip_dial_bps: float,
                 margin: float = COST_MARGIN,
                 floor_n: int = FLOOR_N,
                 flat_round_trip_bps: Optional[float] = None,
                 sample_source: Optional[str] = None) -> Containment:
    """Condition (c) in one unit: per-fill (one-way) shortfalls against the
    per-fill model, the round-trip dial / 2, within the explicit margin
    (R-F68-1). Refuses a zero or negative margin rather than read a
    correctly modelled cost as uncontainable.

    CL-225 (2026-10-14): the record also carries `fidelity`, two-sided and at
    two levels (`fidelity_block`). The VERDICT is computed exactly as before
    and never reads it."""
    if round_trip_dial_bps is None or round_trip_dial_bps <= 0:
        raise ContainmentMisuse("a non-positive cost dial cannot contain anything")
    if margin is None or margin <= 0:
        raise ContainmentMisuse(
            "a zero margin puts a correctly modelled cost ON the boundary, where "
            "it is never contained (EMA/CPMP 2005 §V.5.1) — name a margin")
    d_fill = float(round_trip_dial_bps) / 2.0
    limit = (1.0 + float(margin)) * d_fill
    c = contain(per_fill_shortfalls_bps, cost_dial_bps=limit, floor_n=floor_n)
    units = {
        "sample": "per fill (one-way): explicit + implicit shortfall, bps",
        "round_trip_dial_bps": float(round_trip_dial_bps),
        "per_fill_dial_bps": d_fill,
        "margin": float(margin),
        "contain_limit_bps": limit,
        "ruling": R_F68_1 if margin == COST_MARGIN else
                  f"margin {margin} supplied by the caller (not R-F68-1)",
        # precision is a FEASIBILITY check on the design, never a reason to
        # widen the margin (EMA/CPMP 2005 §II.2; Lakens 2017): (d)'s ruled
        # limit, 25% of the round-trip dial, is this many per-fill dials
        "precision_limit_in_per_fill_dials": 0.5,
        "basis": ("CL-208: the sample and the dial in one unit; the margin "
                  "explicit, never a unit slip"),
    }
    reason = (f"per fill vs (1 + {margin:g}) x per-fill model "
              f"{d_fill:.2f} = {limit:.2f} bps: {c.reason}")
    if flat_round_trip_bps is not None and not (
            0.0 <= float(flat_round_trip_bps) < float(round_trip_dial_bps)):
        raise ContainmentMisuse(
            f"a flat round trip of {flat_round_trip_bps!r} bps is not a part of the "
            f"{round_trip_dial_bps!r} bps round trip it is meant to split")
    fid = fidelity_block(
        per_fill_shortfalls_bps, d_fill=d_fill,
        flat_per_fill_bps=(None if flat_round_trip_bps is None
                           else float(flat_round_trip_bps) / 2.0),
        sample_source=sample_source, margin=margin, floor_n=floor_n)
    return Containment(c.n, c.mean_bps, c.var_bps2, c.hw_uniform_bps, c.hw_fixed_bps,
                       float(round_trip_dial_bps), c.contained, c.contained_fixed,
                       c.point_inside, reason, c.provisional, units, fid)


#: CL-258 (2026-10-15, R-CL258-1 provisional): the states a reader may act on.
#: A decisive reading is one that PROVES the model wrong in a direction.
DECISIVE_STATES = (UNDERSTATED, OVERSTATED)


def venue_fidelity_absent(reason: str) -> dict:
    """CL-258: the venue reading's declared absence, in `fidelity_block`'s own
    shape, so every reader reads one shape. A row carries it until a producer
    gives each venue fill a realised cost; it is UNMEASURED at both levels and
    its reason names why, never a quiet missing key."""
    def _lvl(level: str) -> dict:
        return {"level": level, "state": UNMEASURED, "n": 0, "reason": reason}
    return {"decides": False, "sample_source": "venue",
            "source_note": _SOURCE_NOTE["venue"],
            "all_in": _lvl("all_in"), "uncertain": _lvl("uncertain"),
            "basis": "CL-258 (2026-10-15): research/R-CL258-fidelity-readers.md"}


def _blocks_of(row) -> list:
    """Every fidelity block a T2 status row carries: (c)'s record on the
    strategy's own fills, and the cost block's venue reading. The SOURCE is
    read from each block, never from where it sits."""
    out = []
    if not isinstance(row, dict):
        return out
    own = (row.get("pool") or {}).get("own") if isinstance(row.get("pool"), dict) else None
    fid = own.get("fidelity") if isinstance(own, dict) else None
    if isinstance(fid, dict):
        out.append(fid)
    cost = row.get("cost") if isinstance(row.get("cost"), dict) else {}
    ven = cost.get("fidelity_venue")
    if isinstance(ven, dict):
        out.append(ven)
    return out


def fidelity_digest(status: dict) -> dict:
    """CL-258: the ONE reader of T2's fidelity readings, over a status file's
    `status` map. Per row and block: the source and both levels' states. Rows
    with no reading are COUNTED with their reason, never read as consistent.
    Decisive readings are split by SOURCE: a venue one is a registry finding
    with a response (a dated registry commit); a paper one is the twin's
    class rate against the registry, model against model (open row G10),
    which no operator act answers today. What pages is the alert rule's
    choice (R-CL258-1); this only says what the record holds."""
    rows, without = [], []
    decisive = {"paper": [], "venue": [], "undeclared": []}
    for sid, row in sorted((status or {}).items()):
        blks = _blocks_of(row)
        if not blks:
            why = str((row or {}).get("why") or (row or {}).get("state") or "no reason recorded")
            without.append((sid, why[:120]))
            continue
        for b in blks:
            src = str(b.get("sample_source") or "undeclared")
            src = src if src in SAMPLE_SOURCES else "undeclared"
            rec = {"strategy_id": sid, "source": src}
            for level in ("all_in", "uncertain"):
                lv = b.get(level) if isinstance(b.get(level), dict) else {}
                st = str(lv.get("state") or UNMEASURED)
                rec[level] = st
                rec[f"{level}_n"] = lv.get("n")
                if st in DECISIVE_STATES:
                    decisive[src].append((sid, level, st))
            rows.append(rec)
    counts = {}
    for r in rows:
        k = (r["source"], r["all_in"], r["uncertain"])
        counts[k] = counts.get(k, 0) + 1
    parts = [f"{len(rows)} reading(s) on {len({r['strategy_id'] for r in rows})} row(s)"]
    for (src, a, u), n in sorted(counts.items()):
        parts.append(f"{src} all-in {a} / uncertain {u}: {n}")
    for src, label in (("venue", "VENUE, registry against the venue"),
                       ("paper", "paper, model vs model: the twin's class rate (G10)"),
                       ("undeclared", "undeclared source, never acted on")):
        if decisive[src]:
            parts.append(f"decisive {label}: " + ", ".join(
                f"{s} {lvl} {st}" for s, lvl, st in decisive[src]))
    if without:
        parts.append(f"{len(without)} row(s) without a reading: " + "; ".join(
            f"{s} ({w[:60]})" for s, w in without[:6]) + ("; ..." if len(without) > 6 else ""))
    return {"rows": rows, "without": without, "decisive": decisive,
            "line": "; ".join(parts)}


def fidelity_outcome(digest: dict) -> str:
    """CL-258 (R-CL258-1 provisional): the nightly receipt's grade from a
    `fidelity_digest`. SKIPPED with no reading on any row — never GREEN on an
    empty record; AMBER only on a decisive VENUE reading, because only that
    owes an act (a dated registry correction); otherwise GREEN. A decisive
    PAPER reading is named in the line and never ambers: the twin's own model
    charged those fills, so the reading cannot see the venue."""
    if not digest.get("rows"):
        return "SKIPPED"
    return "AMBER" if digest["decisive"]["venue"] else "GREEN"
