"""A prediction per cell — build order line 8 (item 5), built 2026-09-18.

Creation-spec anchors this module carries: node `judge` (gates g1/g2/g3/g4,
the KC4 SPA verdict beside them), node `forward_results` sub-node
`walk_forward_learning` ("compare ... vs predicted"), ruling R-CL-13
(predicted vs realised, the shortfall as evidence). Architecture: ARCH-06
§25, the v1.6 testing amendment — "Before any test or replay run, a
prediction is registered ... A run for which no prediction was registered
before it started, or whose prediction was too vague to be wrong, or
whose prediction was written after the result was known, is NOT
ADMISSIBLE as evidence."

THE GAP, NAMED (R3). The creation loop runs ~800 cells per sweep pass and
judges each against eight doors and the SPA; nothing ever said, before a
cell ran, what it was expected to do. Addendum 288: "the prediction ledger
has zero persisted rows"; addendum 1686 (M9): the last campaign was
INADMISSIBLE — NO_PREDICTION and PREDICTION_TOO_VAGUE. What the system did
in the gap's absence: every cell outcome was a surprise nobody had staked a
claim on, so the campaign could show results but never CALIBRATION, and a
change to the loop (a new gate, a budget rule, a wider universe) could not
be told from noise by what it did to predicted-versus-actual.

WHAT THIS MECHANISM DOES THAT NO CHECK REQUIRES. It writes the expectation
to the record BEFORE the cell's first computation (a `registered` row with
a sequence number), and the outcome AFTER (a `resolved` row that cites the
registration); the predictor is fitted from a SNAPSHOT of the record taken
at sweep start (row counts persisted on every registration), so a cell's
own outcome cannot inform its own prediction; every row carries the pool
baseline beside the model, so calibration SKILL is computable from the
record alone; and an open registration with no resolution is VISIBLE (the
H60 two-row honesty pattern, `health/temporal.py`), never forgotten.

THE PREDICTION — three heads, each a probability vector over a CLOSED
vocabulary plus the point (argmax), each specific enough to be wrong:
  stage  where the cell stops: infeasible < hunt_config < toll <
         screen_absent < pilot_refused < pilot_killed < judged (ordinal,
         the pipeline's own order — later is further).
  g1     the gate-1 state IF judged: PASSED / FAILED / CANNOT_EVALUATE
         (`robustness_gate.DoorState`, the closed set).
  kc4    the SPA band IF judged: PASS (p <= the RULED alpha, R-KILL-4,
         `hansen_spa.KC4_SIGNIFICANCE_LEVEL`) / NEAR / FAR, split at
         KC4_NEAR_UPPER — chosen a priori, UNRULED, gates nothing.

THE PREDICTOR — hierarchical base rates, DERIVED FROM DATA (the loop's own
record: bg_progress for the stage head; bg_failures + bg_passes for the
g1 and kc4 heads). For a key (effect|family, class, interval):
  p = w_key * p_key + (1 - w_key) * (w_fam * p_fam + (1 - w_fam) * p_pool)
with w = n / (n + K), K = `attention_index.SHRINKAGE_K` (8.0, a priori,
the allocator's own constant — one shrinkage form in the estate), and the
pool itself under a Dirichlet(1) add-one prior (the odds store's
"Beta(1,1) uniform prior", `prospecting/presence.py`), so no class ever
carries probability zero and the log score is finite. Basis string on
every prediction. Pool-constant is the baseline every row carries.

SCORING. Multiclass Brier (sum over classes of (p_c - 1[actual=c])^2; 0
best, 2 worst) and the log score, per head, model AND pool; skill =
1 - Brier_model / Brier_pool over a set of rows. §25's after-action
classes on the point prediction: AS_EXPECTED / BETTER_THAN_EXPECTED /
WORSE_THAN_EXPECTED by the head's ordinal; INCONCLUSIVE where the head
could not be evaluated (a cell that never reached the judge has no g1);
INVALID_EVIDENCE where the outcome could not be read.

§25 ADMISSIBILITY, STATED HONESTLY. The three conditions in §25's text
are met on OUR route by construction: registered before the run (the
`registered` row is on disk, sequenced, before the cell computes), specific
enough to be wrong (closed vocabularies, point + probabilities, a basis),
never after (the snapshot rule). THEIR route — "what the market is
expected to do in response" — is declared NOT MEASURABLE for a backtest
cell: nothing fills, nothing impacts. That is recorded on every row as a
declaration, not predicted. The byte-pinned `scenarios/prediction_scoring`
scores replay campaigns and would grade this PREDICTION_TOO_VAGUE for the
missing counterparty expectation; it is CONSULTED for nothing here and
never re-implemented — its unit is a replay, not a cell (the same reason
`testing/g3_resolution.py` passes the ledger's scorer as None).

LIFECYCLE. `runtime.prediction_ledger.PredictionLedger` is the lifecycle
(register -> resolve once, never before the horizon, never twice) — the
same ledger the g3 seam rebuilds each cycle; it is in-memory by design,
and the durable record is this module's JSONL. The "horizon" of a cell is
its own run: registered at tick n, resolvable at n + 1.

DETERMINISM: no clock (run_on rides on the caller); no randomness.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Mapping, Optional, Sequence, Tuple

from adaptive_apex.prospecting.attention_index import SHRINKAGE_K
from adaptive_apex.research.hansen_spa import KC4_SIGNIFICANCE_LEVEL
from adaptive_apex.runtime.candidate_values import CandidateLedger
from adaptive_apex.runtime.prediction_ledger import PredictionLedger
from adaptive_apex.governance import jsonl_rows as _jsonl_rows  # CL-672
from adaptive_apex.governance.locked_append import open_append

# ------------------------------------------------------------ vocabularies

#: Where a cell stops, in the pipeline's own order (loop_background's cell
#: loop: window feasibility, the hunt-config trips cap, the toll gate, the
#: edge screen, the pilot, the judge). Ordinal: later is further.
STAGES: Tuple[str, ...] = ("infeasible", "hunt_config", "toll", "screen_absent",
                           "pilot_refused", "pilot_killed", "judged")
G1_STATES: Tuple[str, ...] = ("PASSED", "FAILED", "CANNOT_EVALUATE")
KC4_BANDS: Tuple[str, ...] = ("PASS", "NEAR", "FAR")

#: The NEAR/FAR split on the SPA consistent p-value. CHOSEN A PRIORI,
#: UNRULED: the conventional "suggestive" region above the ruled alpha;
#: measured 2026-09-18, 39% of judged rows sat below it, 14% below alpha.
#: Gates nothing; a ruling once the calibration record says where the
#: informative split lies.
KC4_NEAR_UPPER = 0.20
KC4_BAND_BASIS = (f"PASS: p <= alpha {KC4_SIGNIFICANCE_LEVEL} (RULED, R-KILL-4); "
                  f"NEAR: alpha < p <= {KC4_NEAR_UPPER} (a priori, UNRULED); "
                  f"FAR: p > {KC4_NEAR_UPPER}")

#: §25 after-action classes used here (the section lists seven; NEAR_MISS
#: and BREACH are trading classes with no cell analogue and are not used).
AS_EXPECTED = "AS_EXPECTED"
BETTER = "BETTER_THAN_EXPECTED"
WORSE = "WORSE_THAN_EXPECTED"
INCONCLUSIVE = "INCONCLUSIVE"
INVALID = "INVALID_EVIDENCE"

COUNTERPARTY_DECLARATION = (
    "none: a backtest cell has no counterparty — nothing fills, nothing "
    "impacts; §25's their-route is declared unmeasurable for creation, "
    "not predicted (the M9 campaign's PREDICTION_TOO_VAGUE, stated rather "
    "than engineered away)")

CLASS_SUFFIX = {".CC": "crypto", ".FOREX": "forex"}


def class_of(sym: str) -> str:
    """The allocator's rule (hunt_allocation.class_of), restated so this
    module does not import the runner-facing planner for one lookup."""
    for suf, cls in CLASS_SUFFIX.items():
        if sym.endswith(suf):
            return cls
    return "equity"


# ------------------------------------------------------------ the record's
# outcome strings, read back into the closed vocabulary

def parse_cell_key(cell: str) -> Optional[Tuple[str, str, str, Optional[str]]]:
    """'SYM|effect', 'SYM|effect|@4h', '...|DATE' -> (sym, effect, iv, date).
    None for instrument-level keys ('SYM', 'SYM@4h', 'SYM|*'): those are
    the data gate's marks, not a cell's."""
    if not cell or "|" not in cell:
        return None
    parts = cell.split("|")
    sym, effect = parts[0], parts[1]
    if effect == "*" or not effect or effect.startswith("@") or _is_date(effect):
        return None
    iv, date = "1d", None
    for p in parts[2:]:
        if p.startswith("@"):
            iv = p[1:]
        elif _is_date(p):
            date = p
    return sym, effect, iv, date


def _is_date(s: str) -> bool:
    return len(s) == 10 and s[4] == "-" and s[7] == "-" and s[:4].isdigit()


def stage_of_outcome(outcome: str) -> Optional[str]:
    """The stage a cell-level progress row records; None where the row is
    not a run (seeded/credited, deferred) or not a cell (a gate mark)."""
    o = str(outcome or "")
    if o.startswith("judged: "):
        return "judged"
    if o.startswith("infeasible"):
        return "infeasible"
    if o.startswith("hunt-config"):
        return "hunt_config"
    if o.startswith("toll gate"):
        return "toll"
    if o.startswith("screen: absent"):
        return "screen_absent"
    if o.startswith("pilot: refused"):
        return "pilot_refused"
    if o.startswith("pilot: killed"):
        return "pilot_killed"
    return None


def kc4_band(p: Optional[float], *, alpha: float = KC4_SIGNIFICANCE_LEVEL) -> Optional[str]:
    if p is None or isinstance(p, bool) or not isinstance(p, (int, float)):
        return None
    if p <= alpha:
        return "PASS"
    if p <= KC4_NEAR_UPPER:
        return "NEAR"
    return "FAR"


def judged_actuals(row: Mapping) -> Tuple[Optional[str], Optional[str], Optional[float]]:
    """(g1_state, kc4_band, kc4_p) from a judged row (bg_failures/bg_passes
    shape, or the row `judge_survivor` returns)."""
    g1 = row.get("g1_state")
    g1 = g1 if g1 in G1_STATES else None
    p = row.get("kc4_spa_p")
    p = float(p) if isinstance(p, (int, float)) and not isinstance(p, bool) else None
    return g1, kc4_band(p), p


# ---------------------------------------------------------------- the head

@dataclass
class Head:
    """One categorical head: counts at three levels, one shrinkage form."""
    name: str
    classes: Tuple[str, ...]
    key_counts: Dict[Tuple[str, str, str], Dict[str, int]] = field(default_factory=dict)
    fam_counts: Dict[str, Dict[str, int]] = field(default_factory=dict)
    pool_counts: Dict[str, int] = field(default_factory=dict)
    n_rows: int = 0

    def add(self, key: Tuple[str, str, str], actual: str) -> None:
        if actual not in self.classes:
            return
        self.key_counts.setdefault(key, {})[actual] = \
            self.key_counts.setdefault(key, {}).get(actual, 0) + 1
        self.fam_counts.setdefault(key[0], {})[actual] = \
            self.fam_counts.setdefault(key[0], {}).get(actual, 0) + 1
        self.pool_counts[actual] = self.pool_counts.get(actual, 0) + 1
        self.n_rows += 1

    @staticmethod
    def _dist(counts: Mapping[str, int], classes: Sequence[str],
              prior: float = 0.0) -> Dict[str, float]:
        tot = sum(counts.get(c, 0) for c in classes) + prior * len(classes)
        if tot <= 0:
            return {c: 1.0 / len(classes) for c in classes}
        return {c: (counts.get(c, 0) + prior) / tot for c in classes}

    def pool_probs(self) -> Dict[str, float]:
        """Dirichlet(1) add-one over the pool: nothing is ever zero."""
        return self._dist(self.pool_counts, self.classes, prior=1.0)

    def probs(self, key: Tuple[str, str, str], *, level: str = "hier"
              ) -> Tuple[Dict[str, float], str, Dict[str, int]]:
        """(probabilities, basis, evidence counts). `level` names the
        alternative rules the MC compares: pool / family / key / hier."""
        pool = self.pool_probs()
        kc = self.key_counts.get(key, {})
        fc = self.fam_counts.get(key[0], {})
        n_key = sum(kc.values())
        n_fam = sum(fc.values())
        n = {"key": n_key, "family": n_fam, "pool": self.n_rows}
        if level == "pool":
            return pool, "pool base rate (Dirichlet(1) add-one)", n
        if level == "family":
            w = n_fam / (n_fam + SHRINKAGE_K)
            p = {c: w * self._dist(fc, self.classes).get(c, 0.0) + (1 - w) * pool[c]
                 for c in self.classes}
            return p, f"family rate n={n_fam} shrunk w={w:.2f} toward pool (K={SHRINKAGE_K})", n
        if level == "key":
            p = self._dist(kc, self.classes, prior=1.0)
            return p, f"key rate n={n_key}, add-one, unshrunk", n
        w_f = n_fam / (n_fam + SHRINKAGE_K)
        fam = {c: w_f * self._dist(fc, self.classes).get(c, 0.0) + (1 - w_f) * pool[c]
               for c in self.classes}
        w_k = n_key / (n_key + SHRINKAGE_K)
        p = {c: w_k * self._dist(kc, self.classes).get(c, 0.0) + (1 - w_k) * fam[c]
             for c in self.classes}
        basis = (f"hierarchical: key {key[0]}|{key[1]}@{key[2]} n={n_key} "
                 f"(w={w_k:.2f}) -> family n={n_fam} (w={w_f:.2f}) -> pool "
                 f"n={self.n_rows}; K={SHRINKAGE_K} a priori (attention_index); "
                 f"pool under Dirichlet(1)")
        return p, basis, n


# ----------------------------------------------------------- the predictor

@dataclass(frozen=True)
class HeadPrediction:
    probs: Dict[str, float]
    point: str
    basis: str
    evidence: Dict[str, int]
    pool_probs: Dict[str, float]


@dataclass(frozen=True)
class CellPrediction:
    stage: HeadPrediction
    g1: HeadPrediction
    kc4: HeadPrediction

    def as_dict(self, *, with_pool: bool = True) -> dict:
        """`with_pool=False` for the record's registered rows: the pool
        vector is the SAME for every cell of a sweep and lives once on the
        sweep's `fitted` row (DEFECT 2 of the live break-test, 2026-09-18:
        1,543 bytes per row with the constants repeated per cell, at ~800
        cells a day)."""
        out = {}
        for h, hp in (("stage", self.stage), ("g1", self.g1), ("kc4", self.kc4)):
            d = {"probs": {k: round(v, 6) for k, v in hp.probs.items()},
                 "point": hp.point, "basis": hp.basis, "evidence": hp.evidence}
            if with_pool:
                d["pool_probs"] = {k: round(v, 6) for k, v in hp.pool_probs.items()}
            out[h] = d
        return out


#: Tie-break order per head: the PESSIMISTIC class wins a tie, stated.
#: DEFECT 3, found by the pins (2026-09-18): the first cut broke ties
#: toward the vocabulary's first class, which for g1 is PASSED and for kc4
#: is PASS — an OPTIMISTIC point prediction from no evidence at all. The
#: tie order is now explicit per head; the vocabularies are unchanged.
TIE_ORDER: Dict[str, Tuple[str, ...]] = {
    "stage": STAGES,                                   # the earliest stop
    "g1": ("FAILED", "CANNOT_EVALUATE", "PASSED"),
    "kc4": ("FAR", "NEAR", "PASS"),
}


def _argmax(p: Mapping[str, float], tie_order: Sequence[str]) -> str:
    """The point prediction; a tie goes to the earlier class in
    `tie_order` (the pessimistic one for every head)."""
    best, bv = tie_order[0], -1.0
    for c in tie_order:
        if p.get(c, 0.0) > bv:
            best, bv = c, p[c]
    return best


class Predictor:
    """Fitted once per sweep from a snapshot of the record; predicts per
    cell. `fitted_from` is persisted on every registration so the snapshot
    a prediction rests on is checkable after the fact."""

    def __init__(self) -> None:
        self.stage = Head("stage", STAGES)
        self.g1 = Head("g1", G1_STATES)
        self.kc4 = Head("kc4", KC4_BANDS)
        self.fitted_from: Dict[str, int] = {"progress_rows": 0, "judged_rows": 0,
                                            "progress_cells_read": 0}

    @classmethod
    def fit(cls, progress_rows: Sequence[Mapping], judged_rows: Sequence[Mapping],
            *, alpha: float = KC4_SIGNIFICANCE_LEVEL) -> "Predictor":
        self = cls()
        from adaptive_apex.research.cost_relook import is_relook_row
        for r in progress_rows:
            if is_relook_row(r):
                # F10 / CL-802 (G23 CP-RELOOK pin 6): a relook cell registers
                # no prediction and leaves the skill measure; its stage is
                # not a second observation of the same window either
                continue
            parsed = parse_cell_key(str(r.get("cell", "")))
            st = stage_of_outcome(r.get("outcome"))
            if parsed is None or st is None:
                continue
            sym, effect, iv, _ = parsed
            self.stage.add((effect, class_of(sym), iv), st)
        for r in judged_rows:
            fam = str(r.get("family") or "")
            sym = str(r.get("instrument") or "")
            iv = str(r.get("interval") or "1d")   # pre-interval rows: 1d, declared
            g1, band, _ = judged_actuals(r)
            if g1 is not None:
                self.g1.add((fam, class_of(sym), iv), g1)
            if band is not None:
                self.kc4.add((fam, class_of(sym), iv), band)
        self.fitted_from = {"progress_rows": len(progress_rows),
                            "judged_rows": len(judged_rows),
                            "progress_cells_read": self.stage.n_rows}
        return self

    def predict(self, *, effect: str, family: str, sym: str, iv: str,
                level: str = "hier") -> CellPrediction:
        cls = class_of(sym)
        out = []
        for head, key in ((self.stage, (effect, cls, iv)),
                          (self.g1, (family, cls, iv)),
                          (self.kc4, (family, cls, iv))):
            p, basis, n = head.probs(key, level=level)
            out.append(HeadPrediction(probs=p, point=_argmax(p, TIE_ORDER[head.name]),
                                      basis=basis, evidence=n,
                                      pool_probs=head.pool_probs()))
        return CellPrediction(stage=out[0], g1=out[1], kc4=out[2])


# ---------------------------------------------------------------- scoring

def brier(probs: Mapping[str, float], actual: str, classes: Sequence[str]) -> float:
    return sum((probs.get(c, 0.0) - (1.0 if c == actual else 0.0)) ** 2 for c in classes)


def log_score(probs: Mapping[str, float], actual: str) -> float:
    p = max(float(probs.get(actual, 0.0)), 1e-12)
    return -math.log(p)


def classify(point: Optional[str], actual: Optional[str], order: Sequence[str],
             *, reason_if_none: str = "") -> Tuple[str, str]:
    """§25's after-action class on the point prediction, by the head's
    ordinal. Returns (class, reason)."""
    if actual is None:
        return INCONCLUSIVE, reason_if_none or "head not evaluated"
    if point is None or point not in order or actual not in order:
        return INVALID, f"point {point!r} or actual {actual!r} outside the vocabulary"
    if actual == point:
        return AS_EXPECTED, ""
    if order is G1_STATES and "CANNOT_EVALUATE" in (point, actual):
        return INCONCLUSIVE, "CANNOT_EVALUATE is not ordered against PASSED/FAILED"
    ia, ip = order.index(actual), order.index(point)
    if order is KC4_BANDS:      # PASS is best; the vocabulary lists it first
        return (BETTER, "") if ia < ip else (WORSE, "")
    if order is G1_STATES:      # PASSED listed first
        return (BETTER, "") if ia < ip else (WORSE, "")
    return (BETTER, "") if ia > ip else (WORSE, "")


def skill(rows: Sequence[Mapping], head: str) -> Optional[float]:
    """1 - mean model Brier / mean pool Brier over resolved rows carrying
    the head's scores. None where the head never scored."""
    m, p = [], []
    for r in rows:
        s = (r.get("scores") or {}).get(head)
        if not s:
            continue
        m.append(float(s["brier"]))
        p.append(float(s["pool_brier"]))
    if not m or sum(p) == 0:
        return None
    return 1.0 - (sum(m) / len(m)) / (sum(p) / len(p))


# ------------------------------------------------------------- the record

def _jsonl(path) -> List[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in _jsonl_rows.lines(p.read_text(encoding="utf-8").splitlines()):
        if line.strip():
            try:
                out.append(json.loads(line))
            except ValueError:
                continue
    return out


def fit_from_repo(repo, *, progress_path=None, failures_path=None,
                  passes_path=None) -> Predictor:
    """The sweep-start snapshot: the three stores as they stand on disk.
    Raises where a store exists and reads as empty — a path defect, not
    an empty estate (silent-pass guard)."""
    repo = Path(repo)
    state = repo / "data" / "loop_state"
    pp = Path(progress_path or state / "bg_progress.jsonl")
    fp = Path(failures_path or state / "bg_failures.jsonl")
    sp = Path(passes_path or state / "bg_passes.jsonl")
    prog = _jsonl(pp)
    judged = _jsonl(fp) + _jsonl(sp)
    if pp.exists() and pp.stat().st_size > 0 and not prog:
        raise RuntimeError(f"{pp} is non-empty on disk and read as zero rows")
    return Predictor.fit(prog, judged)


class CellPredictionSeam:
    """Register before the cell, resolve after it; two rows per cell on the
    durable record; the lifecycle through the estate's PredictionLedger."""

    def __init__(self, record_path, predictor: Predictor, *,
                 run_on: str = "", tick_ordinal: Optional[int] = None) -> None:
        self.record = Path(record_path)
        self.predictor = predictor
        self.ledger = PredictionLedger(CandidateLedger(), scorer=None)
        self._open: Dict[str, dict] = {}
        self._seq = self._last_seq() + 1
        self._tick = 0
        self.run_on = run_on
        self._pool = {"stage": predictor.stage.pool_probs(),
                      "g1": predictor.g1.pool_probs(),
                      "kc4": predictor.kc4.pool_probs()}
        # The sweep's ONE `fitted` row: what every registration of this
        # sweep rests on and cites by seq — the snapshot, the pool
        # baselines, the band basis, the counterparty declaration.
        self.fit_seq = self._seq
        self._append({"kind": "fitted", "seq": self._seq, "run_on": run_on,
                      "tick_ordinal": tick_ordinal,
                      "fitted_from": dict(predictor.fitted_from),
                      "pool_probs": {h: {k: round(v, 6) for k, v in p.items()}
                                     for h, p in self._pool.items()},
                      "shrinkage_k": SHRINKAGE_K,
                      "kc4_band_basis": KC4_BAND_BASIS,
                      "counterparty": COUNTERPARTY_DECLARATION,
                      "vocabulary": {"stage": list(STAGES), "g1": list(G1_STATES),
                                     "kc4": list(KC4_BANDS)}})
        self._seq += 1

    def _last_seq(self) -> int:
        rows = _jsonl(self.record)
        return max((int(r.get("seq", 0)) for r in rows), default=0)

    def _append(self, row: Mapping) -> None:
        self.record.parent.mkdir(parents=True, exist_ok=True)
        with open_append(self.record, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def register(self, *, cell: str, effect: str, family: str, sym: str,
                 iv: str, tier: Optional[str], run_on: str) -> dict:
        """The registration. ON DISK before the cell's first computation.
        A second registration of an open cell is refused by the ledger."""
        pred = self.predictor.predict(effect=effect, family=family, sym=sym, iv=iv)
        self._tick += 1
        self.ledger.register(prediction_id=cell, instrument=sym,
                             registered_at=run_on, horizon_tick=self._tick + 1)
        row = {"kind": "registered", "seq": self._seq, "fit_seq": self.fit_seq,
               "cell": cell, "effect": effect, "family": family,
               "instrument": sym, "asset_class": class_of(sym), "interval": iv,
               "tier": tier, "run_on": run_on, "tick": self._tick,
               "prediction": pred.as_dict(with_pool=False)}
        self._seq += 1
        self._append(row)
        self._open[cell] = row
        return row

    def is_open(self, cell: str) -> bool:
        return cell in self._open

    def resolve(self, *, cell: str, outcome: str, run_on: str,
                judged_row: Optional[Mapping] = None) -> Optional[dict]:
        """The resolution. None where no registration is open for `cell`
        (an instrument-level mark, a seeded credit) — nothing is invented."""
        reg = self._open.pop(cell, None)
        if reg is None:
            return None
        self._tick += 1
        pred = reg["prediction"]
        st_actual = stage_of_outcome(outcome)
        g1_actual, band_actual, p = (judged_actuals(judged_row)
                                     if judged_row is not None else (None, None, None))
        scores: Dict[str, Optional[dict]] = {}
        classes: Dict[str, dict] = {}
        heads = (("stage", STAGES, st_actual),
                 ("g1", G1_STATES, g1_actual),
                 ("kc4", KC4_BANDS, band_actual))
        for head, order, actual in heads:
            hp = pred[head]
            if actual is None:
                scores[head] = None
                why = ("outcome string not in the stage vocabulary"
                       if head == "stage" else
                       f"cell stopped at {st_actual or 'an unreadable stage'}; "
                       f"{head} never evaluated")
                cls, reason = classify(hp["point"], None, order, reason_if_none=why)
                if head == "stage":
                    cls, reason = INVALID, why
            else:
                pool = self._pool[head]
                scores[head] = {
                    "brier": round(brier(hp["probs"], actual, order), 6),
                    "log": round(log_score(hp["probs"], actual), 6),
                    "pool_brier": round(brier(pool, actual, order), 6),
                    "pool_log": round(log_score(pool, actual), 6),
                    "p_actual": round(float(hp["probs"].get(actual, 0.0)), 6)}
                cls, reason = classify(hp["point"], actual, order)
            classes[head] = {"class": cls, "reason": reason,
                             "point": hp["point"], "actual": actual}
        scored = st_actual is not None
        self.ledger.resolve(cell, resolved_at=run_on, tick=self._tick, scored=scored)
        row = {"kind": "resolved", "seq": self._seq, "ref_seq": reg["seq"],
               "cell": cell, "run_on": run_on, "tick": self._tick,
               "outcome": str(outcome), "stage_actual": st_actual,
               "g1_actual": g1_actual, "kc4_p": p, "kc4_actual": band_actual,
               "scored": scored, "scores": scores, "classes": classes,
               "registered_before_run": True}
        self._seq += 1
        self._append(row)
        return row

    def open_cells(self) -> List[str]:
        return sorted(self._open)

    def sweep_summary(self, *, run_on: str, tick_ordinal: Optional[int] = None,
                      rows: Optional[Sequence[Mapping]] = None) -> dict:
        """One `campaign` row per sweep pass: counts, per-head skill and
        the §25 class tally over THIS pass's resolutions."""
        rows = list(rows) if rows is not None else [
            r for r in _jsonl(self.record) if r.get("kind") == "resolved"
            and r.get("run_on") == run_on]
        tally: Dict[str, Dict[str, int]] = {}
        for r in rows:
            for head, c in (r.get("classes") or {}).items():
                tally.setdefault(head, {})
                tally[head][c["class"]] = tally[head].get(c["class"], 0) + 1
        row = {"kind": "campaign", "seq": self._seq, "run_on": run_on,
               "tick_ordinal": tick_ordinal,
               "resolved": len(rows), "open": len(self._open),
               "open_cells": self.open_cells()[:20],
               "skill": {h: skill(rows, h) for h in ("stage", "g1", "kc4")},
               "classes": tally,
               "fitted_from": dict(self.predictor.fitted_from),
               "note": ("skill = 1 - Brier_model/Brier_pool over this pass; "
                        "None where a head never scored (no cell reached the "
                        "judge this pass is INCONCLUSIVE, not wrong)")}
        self._seq += 1
        self._append(row)
        return row


def record_report(record_path) -> dict:
    """Read-only: the whole record's calibration, for the nightly and the
    strat page. No verdict, no overall number — words on top."""
    rows = _jsonl(record_path)
    reg = [r for r in rows if r.get("kind") == "registered"]
    res = [r for r in rows if r.get("kind") == "resolved"]
    resolved_refs = {r.get("ref_seq") for r in res}
    open_rows = [r for r in reg if r.get("seq") not in resolved_refs]
    by_run = {}
    for r in open_rows:
        by_run[r.get("run_on")] = by_run.get(r.get("run_on"), 0) + 1
    tally: Dict[str, Dict[str, int]] = {}
    for r in res:
        for head, c in (r.get("classes") or {}).items():
            tally.setdefault(head, {})
            tally[head][c["class"]] = tally[head].get(c["class"], 0) + 1
    return {"registered": len(reg), "resolved": len(res),
            "open": len(open_rows), "open_by_run_on": by_run,
            "skill": {h: skill(res, h) for h in ("stage", "g1", "kc4")},
            "n_scored": {h: sum(1 for r in res if (r.get("scores") or {}).get(h))
                         for h in ("stage", "g1", "kc4")},
            "classes": tally,
            "campaigns": sum(1 for r in rows if r.get("kind") == "campaign"),
            "sweeps_fitted": sum(1 for r in rows if r.get("kind") == "fitted")}
