"""THE LOOKAHEAD PROOF ON THE REPLAY PATH: CL-58's double-check, run where the replay runs.

F199 / CL-58 (research/R-F199-pit-replay-proofs.md Part 1, 39ff4975). The row's own words:
*"anti-lookahead is prevented by construction and PROVEN by nothing"*, and *"No gate plants a
leaked rule into a replay and requires the replay to reject it"*.

THE GAP (R3). Missing: a proof, on the replay path, that the positions a replay trades were
decidable from data up to each bar. Today the replay computes every position from the whole series
in one pass and records it. A rule that read `s[i+1]` would be replayed, recorded and summarised
exactly like an honest one.

WHAT THIS DOES THAT A CHECK DOES NOT REQUIRE
  * It proves each family once per CODE FINGERPRINT: the bytes of the rule's own module and of
    `scripts/run_specifications.py`. An edit to a rule therefore re-opens its proof.
  * It cuts the AUX inputs at the same bar as the closes. Every registered aux series has its rows
    after the cut date moved, as `rule_bench._changed_future` moves the closes. A rule that reads
    a future aux row is caught, which a price-only cut misses: CL-851's gate measured the miss at
    20 of 20 and the catch at 20 of 20 (P6, bc40ad9a). That is CL-851's O5, ruled (a).
  * It records UNSEEN as distinct from PROVEN. A window with no decision bar proved nothing.
    *"a harness that cannot see leakage cannot guard it"* (`mc_cell_prediction.py:33`).

K = 20 cuts. *Derived from data:* CL-851's gate detected every plant at 20 cuts on four seeds
(next-bar, end read, full-series normalisation, a peek after a 2-sigma move, a peeking cache, a
future aux row; d4ae7816 and bc40ad9a). **Stated limit, carried from that gate:** a leak that fires
ONCE in a window is not tested at 20 cuts.

RECORD-ONLY (CL-721 "a", ratified). The proof is written on the replay's block, and no verdict
reads it. It never raises: a failure is the proof's own state.

THE AUX SWAP. The cut replaces the process-wide aux store's dicts for the duration of one replay of
the rule, and restores them in `finally`. The VRP cache is keyed on the dict object (CL-655), so a
swapped dict is a cache miss, never a stale hit. A loop is single-threaded within its judge act.
"""
from __future__ import annotations

import hashlib
import inspect
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Mapping, Optional, Sequence

#: derived from data, CL-851's gate (module docstring)
CUTS = 20
PROVEN, MOVED, UNSEEN, FAILED = "PROVEN", "MOVED", "UNSEEN", "FAILED"

_CACHE: dict = {}


@dataclass(frozen=True)
class Proof:
    family: str
    fingerprint: str
    state: str
    checked: int
    decision_bars: int
    moved: int
    first_moved: tuple
    aux_cut: tuple
    reason: str

    def record(self) -> dict:
        d = asdict(self)
        d["first_moved"], d["aux_cut"] = list(self.first_moved), list(self.aux_cut)
        return d


def fingerprint(fn: Callable) -> str:
    """sha256 over the rule's own module file and run_specifications.py, the two files whose
    bytes decide a family's positions (Part 1 pre-mortem 3)."""
    import scripts.run_specifications as rs
    h = hashlib.sha256()
    for p in sorted({inspect.getsourcefile(fn), inspect.getsourcefile(rs)}):
        h.update(Path(p).read_bytes())
    return h.hexdigest()[:16]


def _moved_aux(aux: Mapping, cut_date: str) -> dict:
    out = {}
    for name, ser in aux.items():
        if not isinstance(ser, Mapping):
            out[name] = ser
            continue
        out[name] = {d: (v * (0.5 if k % 2 else 1.7) if (str(d) > cut_date and isinstance(v, (int, float)))
                         else v)
                     for k, (d, v) in enumerate(sorted(ser.items()))}
    return out


def prove(family: str, fn: Callable, series: Sequence, params: Mapping, *, warmup: int,
          cuts: int = CUTS) -> Proof:
    """The prefix proof with closes AND aux rows moved after each cut. Never raises."""
    from adaptive_apex.research import rule_bench as rb
    import scripts.run_specifications as rs
    try:
        fp = fingerprint(fn)
    except Exception as exc:                                   # noqa: BLE001
        return Proof(family, "", FAILED, 0, 0, 0, (), (), f"fingerprint: {type(exc).__name__}: {exc}")
    try:
        full = rb.positions(fn, series, params, warmup=warmup)
        bars = rb.decision_bars(full, warmup, len(series))
        used = bars if len(bars) <= cuts else bars[:: max(1, len(bars) // cuts)]
        store = rs.load_aux()
        names = tuple(sorted(k for k, v in store.items() if isinstance(v, Mapping)))
        orig = {k: store[k] for k in names}
        moved = []
        try:
            for cut in used:
                cut_date = str(series[cut][0])
                for k, v in _moved_aux(orig, cut_date).items():
                    store[k] = v
                got = rb.positions(fn, rb._changed_future(series, cut), params, warmup=warmup,
                                   upto=cut + 1)
                if (got[-1] if got else 0) != full[cut - warmup]:
                    moved.append(cut)
        finally:
            for k, v in orig.items():
                store[k] = v
            rs._VRP_CACHE.clear()
        if not used:
            return Proof(family, fp, UNSEEN, 0, 0, 0, (), names,
                         "no decision bar in this series: the proof saw nothing and proves nothing "
                         "(retried on the next cell)")
        if moved:
            return Proof(family, fp, MOVED, len(used), len(bars), len(moved), tuple(moved[:5]), names,
                         f"{len(moved)} of {len(used)} decisions moved when the future (closes and "
                         "aux rows) was changed: the rule reads data after its decision bar")
        return Proof(family, fp, PROVEN, len(used), len(bars), 0, (), names,
                     f"0 of {len(used)} decisions moved with closes and {len(names)} aux series "
                     "changed after each cut")
    except Exception as exc:                                   # noqa: BLE001
        return Proof(family, fp, FAILED, 0, 0, 0, (), (), f"{type(exc).__name__}: {exc}"[:300])


def proven_once(family: str, fn: Callable, series: Sequence, params: Mapping, *,
                warmup: int) -> Proof:
    """`prove`, cached per (family, params, fingerprint) for the process. An UNSEEN or FAILED
    proof is NOT cached, so the next cell tries again."""
    try:
        fp = fingerprint(fn)
    except Exception:                                          # noqa: BLE001
        fp = ""
    key = (family, tuple(sorted((str(k), str(v)) for k, v in dict(params).items())), fp)
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    p = prove(family, fn, series, params, warmup=warmup)
    if p.state in (PROVEN, MOVED):
        _CACHE[key] = p
    return p
