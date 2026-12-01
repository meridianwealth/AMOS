"""What T1's forward judge EXPECTS of a creation pass: EB_HC (F184 / CL-722).

**RULED.** R-L02-3, option (a), Hussain, *"a"* (ledger note under addendum
1222, 4464ddc7; recorder form 4b602d82): EB_HC is T1's expectation and
stop-out basis, built after R-L02-1's replay shadow has data, recorded, with
NO creation gate (a non-zero bar is a new number, his to rule later). The
design, the break-test of his own hypothesis and the pre-registered gate are
A7's: `research/R-L023-forward-expectation.md` and
`scripts/mc_rl023_forward_expectation.py` (run 2, seeds 101, 103, 739937,
EB_HC wins every seed). This module is that gated estimator on the shipped
path; `research/R-CL722-eb-hc-build.md` is the build's note.

**THE GAP (R3).** Nothing in the estate said what a pass should earn forward.
The forward judge read each strategy only against limits FROZEN from the
creation backtest, whose figures are every one of them selected (the pass was
chosen because they were high) and four of five in the judge's same-bar
convention, not the paper engine's. In simulation the plain mean of them
overstated forward Sharpe by about +1.25.

EB_HC, AS GATED (`mc_rl023_forward_expectation.candidates`, line for line)
=========================================================================
1. **The tests a pass carries**: dev (the selected variant's development
   Sharpe), holdout (the judge's one look), replay (the paper engine over the
   same held-out bars, CL-721), walk-forward and full history.
2. **Each converted to the engine's convention** by the gap the replay
   MEASURES on the same bars, ``gap = holdout - replay``.
3. **Averaged**, equal weights (Smith & Wallis 2009: fitted weights add
   error).
4. **Shrunk** to its posterior mean, ``m + Z * (hc - m)``, with
   ``Z = tau2 / (tau2 + v)`` (Buhlmann credibility; Efron 2011): the prior's
   ``m`` and ``tau2`` fitted by moments on EVERY judged cell, passes and
   failures, BEFORE selection, so the selection bias is corrected rather
   than inherited.

**Two figures the row does not carry, carried exactly as the gate did.**
The gate set walk-forward = dev (*"inside dev, with parameters chosen on all
of dev, so in-sample"*) and full history = the bar-weighted pool of dev and
holdout. Both are therefore computed from the row's own dev, holdout and bar
counts, so the shipped estimator IS the simulated one, not a neighbour of it
(an estimator that wins a simulation on another path has not won on this
one). Recorded per figure as ``carried_as``.

**Units.** Every Sharpe here is annualised at the row's own
``bars_per_year``. The replay's ``paper_sharpe`` is annualised by
``pit_replay._sharpe`` at a fixed sqrt(252); it is rescaled by
sqrt(bars_per_year / 252) before it is compared with anything, which is a
no-op on daily bars and the whole difference on any other interval.

WHAT IT DOES THAT NO CHECK REQUIRES
===================================
It says, per strategy, WHICH state its expectation is in, so an absence is
never read as a figure: ``no_figures`` (the row predates the performance
block, F09), ``no_replay`` (the row predates CL-721, or its replay refused),
``prior_unfitted`` (fewer judged cells carry all three figures than the
prior's floor), or ``measured``. It records the parts, the gap, Z and the
prior on every reading, so any expectation can be recomputed from its record.

DECIDES NOTHING HERE. The forward judge records the expectation and an
EB_HC stop-out reading beside the frozen one, as a shadow; the R-F50-4 basis
stays ``frozen`` until a sitting flips it (see `forward_judge.STOPOUT_BASIS`).
Pure: no clock, no randomness, no I/O except `judged_rows` and
`predictions_of_record`.

THE PREDICTION OF RECORD (CL-722 P1, RULED (a) by Hussain, ledger note
abc46336; `research/R-CL722-p1-placement.md`, four steps, results e012d43d).
The expectation is refitted every cycle, so a strategy carries one figure
per verdict day. The one a later check SCORES is its first verdict row
whose expectation is ``measured``: the forecast as it stood, with the prior
that produced it (Croushore & Stark: error scored on latest-available
information reads deceptively low). `predictions_of_record` names it.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

from adaptive_apex.governance import jsonl_rows as _jsonl_rows

#: The five tests, in the gate's order (`candidates`' ``np.vstack``).
TESTS = ("dev", "holdout", "replay", "walk_forward", "full_history")

#: The replay's own noise beyond the holdout's, as a VARIANCE in annual Sharpe
#: squared. R1 — BASIS: the gated estimator's own term
#: (`scripts/mc_rl023_forward_expectation.py`, ``+ 0.01`` in EB_HC's ``v``,
#: the generator's ``rng.normal(0, 0.1)`` replay noise), carried unchanged so
#: the shipped estimator is the one that won. Chosen a priori by A7 there;
#: not measured on our stores.
REPLAY_NOISE_VAR = 0.01

#: The fewest judged cells carrying all three figures before the prior is
#: called fitted. R1 — BASIS: chosen a priori, the estate's 30-observation
#: floor (CL-704's, kept by the CL-716 ruling) applied to cells; with fewer, a
#: moment estimate of tau2 is mostly noise. It reaches NO decision today (the
#: expectation is recorded only); flipping the stop-out basis onto EB_HC would
#: put it in a decision path, which is a ruling (FIX_DRILL step 6).
PRIOR_MIN_CELLS = 30

#: The replay's annualisation (`pit_replay._sharpe`: ``* math.sqrt(252)``).
REPLAY_ANNUALISATION = 252

#: Replay states whose ``paper_sharpe`` is a reading of the window
#: (`pit_replay.replay_judged`); "refused" and "error" carry none.
_READ_STATES = ("replayed", "already_replayed")

NO_FIGURES = "no_figures"
NO_REPLAY = "no_replay"
PRIOR_UNFITTED = "prior_unfitted"
MEASURED = "measured"

VERSION = "forward_expectation v1 (F184 CL-722, EB_HC as gated, 2026-11-16)"

#: F184 / CL-978 (R-CL978-1 option (a), BUILT PROVISIONAL under ledger 0766b79b,
#: session A6, 2026-12-01). Since CL-697 the walk-forward refits per fold, so
#: its test bars are out-of-sample to the selection that traded them and "wf =
#: dev" (the gate's, true when R-L02-3 (a) was ruled) is no longer true of the
#: system. The rows now RECORD the walk-forward-only Sharpe
#: (`fold_refit.RefitReading.walk_forward_only`). With this switch ON, and once
#: PRIOR_MIN_CELLS cells carry that figure, EB_HC's walk-forward test reads it,
#: with ``v`` UNCHANGED (round-2 gate `scripts/mc_rcl978_1_round2.py`, results
#: 29be24a8: RMSE 2.6-3.9% below the shipped estimator in MAIN on every seed;
#: the correlation-aware v gained under 5%). OFF: turning it on changes the
#: RULED estimator, which is Hussain's act (R-CL978-1 part 3), never a build's.
WALK_FORWARD_READMITTED = False

#: The version a reading carries when it read the real walk-forward, so a
#: prediction of record says which estimator made it (pre-mortem 4).
VERSION_WF = ("forward_expectation v2 (F184 CL-978, EB_HC with the walk-forward-only "
              "Sharpe, shipped v)")

_WF_WORDS_DEV = ("dev, standing in for a walk-forward reading: the gate set wf = dev (folds "
                 "inside dev, parameters chosen on all of dev), which stopped being true of "
                 "the system when CL-697 made the folds refit; the walk-forward-only Sharpe "
                 "is recorded beside it and is not read (R-CL978-1)")
_WF_WORDS_READ = "the walk-forward-only Sharpe the row records (CL-978), gap-converted"
_WF_WORDS_NOFOLD = ("dev: no fold was read on this row (oos_bars 0 or no walk-forward-only "
                    "figure recorded), so the walk-forward test stands on dev, labelled")


@dataclass(frozen=True)
class Figures:
    """One judged row's three recorded figures and its two bar counts."""
    dev: float
    holdout: float
    replay: float
    n_dev: int
    n_ho: int
    bars_per_year: float
    #: CL-978: the walk-forward-only Sharpe, ANNUALISED at bars_per_year, and
    #: its bar count; None where the row records none (before CL-978, or no
    #: fold read).
    wf: Optional[float] = None
    wf_bars: Optional[int] = None

    @property
    def gap(self) -> float:
        """The convention gap the replay MEASURES on the same bars."""
        return self.holdout - self.replay

    def parts(self, read_wf: bool = False) -> Dict[str, float]:
        """The five tests, each converted to the engine's convention. The
        walk-forward test is dev unless ``read_wf`` and the row carries one."""
        g = self.gap
        full = (self.n_dev * self.dev + self.n_ho * self.holdout) / (self.n_dev + self.n_ho)
        wf = self.wf if (read_wf and self.wf is not None) else self.dev
        return {"dev": self.dev - g, "holdout": self.holdout - g, "replay": self.replay,
                "walk_forward": wf - g, "full_history": full - g}

    def hc_at(self, read_wf: bool = False) -> float:
        """Hussain's mean of all the tests, convention-converted."""
        p = self.parts(read_wf)
        return sum(p[k] for k in TESTS) / len(TESTS)

    @property
    def hc(self) -> float:
        """Hussain's mean of all the tests, as ruled (wf = dev)."""
        return self.hc_at(False)

    @property
    def v(self) -> float:
        """The sampling variance of ``hc``, as the gate wrote it: the dev and
        holdout noise each enters H with its share of the five tests."""
        n = self.n_dev + self.n_ho
        c_dev = (2.0 + self.n_dev / n) / len(TESTS)
        c_ho = (2.0 + self.n_ho / n) / len(TESTS)
        v_dev = self.bars_per_year / self.n_dev
        v_ho = self.bars_per_year / self.n_ho
        return c_dev ** 2 * v_dev + c_ho ** 2 * v_ho + REPLAY_NOISE_VAR


def _num(x) -> Optional[float]:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    x = float(x)
    return x if math.isfinite(x) else None


def figures(row: Mapping) -> tuple:
    """``(Figures or None, state, reason)`` for one judged row."""
    perf = row.get("performance") or {}
    d, h = perf.get("development") or {}, perf.get("holdout") or {}
    dev, ho = _num(d.get("sharpe_annualised")), _num(h.get("sharpe_annualised"))
    n_dev, n_ho = d.get("n"), h.get("n")
    bpy = _num(d.get("bars_per_year")) or _num(h.get("bars_per_year"))
    if (dev is None or ho is None or not isinstance(n_dev, int) or not isinstance(n_ho, int)
            or n_dev < 2 or n_ho < 2 or not bpy):
        return None, NO_FIGURES, ("the row carries no development and holdout Sharpe with "
                                  "their bar counts (the performance block, F09 / CL-49)")
    rp = row.get("paper_replay") or {}
    raw = _num(rp.get("paper_sharpe"))
    if rp.get("state") not in _READ_STATES or raw is None:
        why = rp.get("state") or "absent"
        return None, NO_REPLAY, (f"no paper-engine replay of the holdout on the row "
                                 f"(paper_replay {why}; CL-721 wired 2026-11-16)")
    replay = raw * math.sqrt(bpy / REPLAY_ANNUALISATION)
    wfo = (row.get("sample_reading") or {}).get("walk_forward_only") or {}
    wf_pb, wf_bars = _num(wfo.get("sharpe_per_bar")), wfo.get("bars")
    if not isinstance(wf_bars, int) or isinstance(wf_bars, bool) or wf_bars < 2:
        wf_pb = None
    wf = None if wf_pb is None else wf_pb * math.sqrt(bpy)
    return (Figures(dev, ho, replay, n_dev, n_ho, bpy, wf,
                    wf_bars if isinstance(wf_bars, int) and not isinstance(wf_bars, bool) else None),
            MEASURED, "")


@dataclass(frozen=True)
class Prior:
    """The estate's prior on ``hc``, by moments over every judged cell."""
    n_cells: int
    m: Optional[float]
    tau2: Optional[float]
    mean_v: Optional[float]
    #: CL-978: cells carrying the walk-forward-only figure, and whether the
    #: walk-forward test READ it (switch ON and at least PRIOR_MIN_CELLS).
    wf_cells: int = 0
    wf_read: bool = False

    @property
    def fitted(self) -> bool:
        return self.n_cells >= PRIOR_MIN_CELLS and self.tau2 is not None

    def record(self) -> dict:
        return {"n_cells": self.n_cells, "m": self.m, "tau2": self.tau2,
                "mean_v": self.mean_v, "fitted": self.fitted,
                "floor": PRIOR_MIN_CELLS,
                "basis": ("moments on every judged cell carrying dev, holdout and replay, "
                          "passes and failures, earliest row per strategy (Efron 2011)"),
                "walk_forward": {"cells": self.wf_cells, "floor": PRIOR_MIN_CELLS,
                                 "switch": WALK_FORWARD_READMITTED, "read": self.wf_read}}


def cells(rows: Iterable[Mapping]) -> Dict[str, Figures]:
    """Each strategy's figures from its EARLIEST judged row that carries them
    (the verdict of record, addendum 642), passes and failures alike."""
    out: Dict[str, Figures] = {}
    for r in rows:
        sid = r.get("strategy_id")
        if not sid or sid in out:
            continue
        f, state, _ = figures(r)
        if f is not None:
            out[str(sid)] = f
    return out


def fit_prior(figs: Sequence[Figures], readmit: Optional[bool] = None) -> Prior:
    """``m`` = the mean of ``hc``; ``tau2`` = its variance less the mean
    sampling variance, floored at 1e-9 as the gate floored it. The gate's
    variance is the population one (numpy's default), kept.

    CL-978: ``readmit`` (default `WALK_FORWARD_READMITTED`) lets the
    walk-forward test read the recorded walk-forward-only figure once
    PRIOR_MIN_CELLS cells carry it; the prior is then fitted on that same
    ``hc``, so prior and reading never mix two definitions."""
    n = len(figs)
    wf_cells = sum(1 for f in figs if f.wf is not None)
    on = WALK_FORWARD_READMITTED if readmit is None else bool(readmit)
    read = on and wf_cells >= PRIOR_MIN_CELLS
    if n < 2:
        return Prior(n, None, None, None, wf_cells, read)
    hs = [f.hc_at(read) for f in figs]
    m = sum(hs) / n
    var = sum((x - m) ** 2 for x in hs) / n
    mean_v = sum(f.v for f in figs) / n
    return Prior(n, m, max(var - mean_v, 1e-9), mean_v, wf_cells, read)


def expectation(row: Optional[Mapping], prior: Prior) -> dict:
    """The forward expectation of one strategy, in its state. Pure."""
    if not row:
        return {"state": NO_FIGURES, "eb_hc": None, "reason": "no judged row on record",
                "version": VERSION}
    f, state, why = figures(row)
    if f is None:
        return {"state": state, "eb_hc": None, "reason": why, "version": VERSION}
    read = prior.wf_read
    hc = f.hc_at(read)
    # F184 / CL-978: ~~"dev (the gate's wf = dev)"~~, true of the gate and false
    # of the system since CL-697; the words now say what the test stands on.
    words = (_WF_WORDS_DEV if not read
             else _WF_WORDS_READ if f.wf is not None else _WF_WORDS_NOFOLD)
    rec = {"hc": round(hc, 6), "v": round(f.v, 6), "gap": round(f.gap, 6),
           "parts": {k: round(x, 6) for k, x in f.parts(read).items()},
           "carried_as": {"walk_forward": words,
                          "full_history": "the bar-weighted pool of dev and holdout"},
           "walk_forward_only": {"annualised": None if f.wf is None else round(f.wf, 6),
                                 "bars": f.wf_bars, "read": bool(read and f.wf is not None)},
           "replay_rescaled": f"x sqrt({f.bars_per_year:g}/{REPLAY_ANNUALISATION})",
           "prior": prior.record(), "version": VERSION_WF if read else VERSION}
    if not prior.fitted:
        rec.update(state=PRIOR_UNFITTED, eb_hc=None, z=None,
                   reason=(f"the prior is fitted on {prior.n_cells} judged cell(s) carrying a "
                           f"replay; it needs {PRIOR_MIN_CELLS}. The unshrunk mean is "
                           "recorded and is NOT an expectation: unshrunk, it overstated "
                           "forward Sharpe in the gate"))
        return rec
    z = prior.tau2 / (prior.tau2 + f.v)
    rec.update(state=MEASURED, z=round(z, 6),
               eb_hc=round(prior.m + z * (hc - prior.m), 6),
               reason="EB_HC: the engine-converted mean of all tests, credibility-shrunk")
    return rec


def eb_stopout(row: Optional[Mapping], exp: Mapping, *, dd_now: Optional[float]) -> dict:
    """The R-CL-16 closed-form limit with the EXPECTED mean in place of the
    backtest's: per-bar mean ``eb_hc * sd / sqrt(bars_per_year)``, the
    development window's sd and lag-1 autocorrelation as recorded, AR(1)
    innovation sd ``sd * sqrt(1 - phi^2)``, compounded by 1 - exp(-x). A
    SHADOW: recorded beside the frozen limit, read by no verdict. A
    non-positive expectation is the calculator's own refusal (no limit
    exists), recorded as such — R4 clause (c), never as safety."""
    from adaptive_apex.research.drawdown_limit import DrawdownLimitMisuse, quantile_loss_path
    if (exp or {}).get("state") != MEASURED:
        return {"status": "absent", "reason": f"expectation {(exp or {}).get('state')}"}
    d = ((row or {}).get("performance") or {}).get("development") or {}
    sd, phi, bpy = _num(d.get("sd")), _num(d.get("lag1_autocorrelation")), _num(d.get("bars_per_year"))
    if not sd or sd <= 0 or phi is None or abs(phi) >= 1 or not bpy:
        return {"status": "absent", "reason": "the development sd or autocorrelation is not recorded"}
    mean = float(exp["eb_hc"]) * sd / math.sqrt(bpy)
    try:
        loss, t_star, _ = quantile_loss_path(mean=mean, innovation_sd=sd * math.sqrt(1 - phi * phi),
                                             autocorrelation=phi)
    except DrawdownLimitMisuse as exc:
        return {"status": "refused", "reason": str(exc)[:300], "mean": mean}
    lim = 1.0 - math.exp(-loss)
    out = {"status": "measured", "limit": round(lim, 6), "bars_to_loss": t_star, "mean": mean,
           "basis": "R-CL-16 closed form at the EB_HC mean (shadow, CL-722)"}
    if isinstance(dd_now, (int, float)):
        out["room"] = round(lim - float(dd_now), 6)
    return out


#: The judged stores, passes and failures (`scripts/loop_background.py`).
JUDGED_STORES = (("data", "loop_state", "bg_passes.jsonl"),
                 ("data", "loop_state", "bg_failures.jsonl"))


def judged_rows(repo, *, need_replay: bool = True) -> List[dict]:
    """Every judged row, passes first, through the NUL-guarded line reader.
    With ``need_replay`` a line that cannot carry a replay Sharpe is skipped
    before parsing (the failures store is tens of MB; most rows predate
    CL-721)."""
    out: List[dict] = []
    for parts in JUDGED_STORES:
        p = Path(repo).joinpath(*parts)
        if not p.exists():
            continue
        for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
            if not line.strip() or (need_replay and '"paper_sharpe"' not in line):
                continue
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


#: CL-722 P1, RULED (a) (ledger note abc46336): the rule, carried on every reading.
PREDICTION_OF_RECORD = ("the strategy's first verdict row whose expectation state is 'measured' "
                        "(CL-722 P1, RULED (a), ledger note abc46336)")
NO_PREDICTION = "no_prediction"
#: The verdict ledger `forward_judge.write_verdicts` appends to.
# F74 / CL-855 (session A6, 2026-11-19): one path literal, not a tuple splatted into joinpath. The loop-stage
# parser (loop_stages.path_literals) reads literals, `/` chains and os.path.join; the tuple read as a bare
# basename, ambiguous between data/forward/ and data/tester/, and mc_cl472 V5 (live) read RED from c8d85acb.
VERDICT_STORE = "data/tester/telemetry.jsonl"


def prediction_of_record(verdict_rows: Iterable[Mapping]) -> Dict[str, dict]:
    """Per strategy, the FIRST verdict row (in append order) whose expectation
    is ``measured``, with the prior that produced it. A strategy whose rows
    never reached ``measured`` reads ``no_prediction``, named, never a figure:
    a later refit is not a forecast that was held, and an unfitted or error
    row is not one at all. Pure."""
    out: Dict[str, dict] = {}
    for r in verdict_rows:
        if r.get("shape", "verdict") != "verdict":
            continue
        sid = r.get("strategy_id")
        if not sid:
            continue
        sid = str(sid)
        if out.get(sid, {}).get("state") == MEASURED:
            continue
        exp = ((r.get("evidence") or {}).get("expectation")) or {}
        if exp.get("state") == MEASURED and _num(exp.get("eb_hc")) is not None:
            out[sid] = {"state": MEASURED, "eb_hc": float(exp["eb_hc"]), "z": exp.get("z"),
                        "hc": exp.get("hc"), "prior": exp.get("prior"),
                        "decided_on": r.get("decided_on"), "batch_id": r.get("batch_id"),
                        "version": exp.get("version"), "rule": PREDICTION_OF_RECORD}
        elif sid not in out:
            out[sid] = {"state": NO_PREDICTION, "eb_hc": None, "rule": PREDICTION_OF_RECORD,
                        "reason": "no verdict row of this strategy carries a measured expectation yet"}
    return out


def predictions_of_record(repo) -> Dict[str, dict]:
    """`prediction_of_record` over the verdict ledger; ``{}`` when it is absent."""
    from adaptive_apex.testing.telemetry_store import read_shape
    return prediction_of_record(read_shape(Path(repo) / VERDICT_STORE, "verdict"))
