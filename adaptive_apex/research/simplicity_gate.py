"""R-CL-28's simplicity gate and R-CL-29's decomposition — a multi
admitted only where it beats both 1/N references, trials counted.

**THE GAP, NAMED BEFORE THE BUILD (R3).** R-CL-27 permits multi-instrument
spawns for cross-sectional families, and nothing makes a multi EARN its
complexity: the naive-diversification literature (DeMiguel-Garlappi-Uppal
2009, grade A) shows 1/N beating optimised portfolios out of sample, so a
multi that merely diversifies is a 1/N in costume. What the system does
in its absence: every multi admission claims selection skill it never
demonstrated.

THE GATE, PER THE RULED TEXT (creation spec amendment 2026-09-03)
==================================================================
* References on the SAME held-out window at the SAME costs:
  **BH_B** = 1/N buy-and-hold of the bucket;
  **S_B** = 1/N basket of the single versions of the SAME rule on ALL
  bucket members — failed singles included, no survivorship.
* **Test**: the Ledoit-Wolf studentized time-series bootstrap
  (`research/sharpe_difference.py`), one-sided, alpha = 0.05, Politis-
  White block length — M must beat BH_B AND S_B; else singles proceed
  and M retires "no incremental edge over 1/N".
* **Trials (KC4)**: each member cell registers one trial for M's use of
  it and one for its single; each comparison registers one — all
  BEFORE any statistic is computed (the registry's own refusal enforces
  the order), deflation downstream over the bucket cluster's effective
  count (the existing clustering, no fourth copy).
* **R-CL-29 decomposition**, recorded on the verdict: passive = BH_B;
  diversification = S_B - BH_B; selection = M - S_B (Goyal-Jegadeesh
  2018, grade A: TS-vs-CS gaps are largely net-long exposure). The
  router credits the bucket for SELECTION only.

DETERMINISM: seeded test, threaded dates; no clock.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence, Tuple

import numpy as np

from adaptive_apex.research.sharpe_difference import (
    SharpeDiffResult,
    ledoit_wolf_test,
)
from adaptive_apex.research.trial_registry import (
    Trial,
    TrialType,
    register,
    resolve,
)


class SimplicityGateMisuse(Exception):
    pass


@dataclass(frozen=True)
class SimplicityVerdict:
    strategy_id: str
    bucket_id: str
    membership_version: str
    admitted: bool
    vs_bh: SharpeDiffResult
    vs_singles: SharpeDiffResult
    #: R-CL-29, per-period means over the held-out window.
    passive: float
    diversification: float
    selection: float
    retired_reason: str
    basis: str


def run_simplicity_gate(*, strategy_id: str, bucket_id: str,
                        membership_version: str,
                        m_returns: Sequence[float],
                        single_returns_by_member: Mapping[str, Sequence[float]],
                        bh_returns_by_member: Mapping[str, Sequence[float]],
                        registry_path, on: str, seed: int,
                        alpha: float = 0.05) -> SimplicityVerdict:
    if not single_returns_by_member or not bh_returns_by_member:
        raise SimplicityGateMisuse(
            "S_B and BH_B need every bucket member — an empty reference "
            "is not a benchmark")
    if set(single_returns_by_member) != set(bh_returns_by_member):
        raise SimplicityGateMisuse(
            "S_B and BH_B member sets disagree — no survivorship means "
            "the SAME members everywhere")

    members = sorted(single_returns_by_member)
    # KC4 FIRST — every cell and both comparisons registered before any
    # statistic exists (the registry refuses a result-carrying entry).
    for inst in members:
        for side in ("multi", "single"):
            register(registry_path, Trial(
                trial_id=f"{strategy_id}-cell-{inst}-{side}", date=on,
                trial_type=TrialType.EPISODE,
                basis=(f"R-CL-28 member cell ({side}) on {bucket_id} "
                       f"v{membership_version}; deflated over the bucket "
                       "cluster's effective count downstream"),
                strategy_id=strategy_id,
                instrument_bar_size=inst))
    for cmp_id in ("vs-BH_B", "vs-S_B"):
        register(registry_path, Trial(
            trial_id=f"{strategy_id}-{cmp_id}", date=on,
            trial_type=TrialType.HELD_OUT_BATCH,
            basis=f"R-CL-28 Ledoit-Wolf comparison {cmp_id}",
            strategy_id=strategy_id))

    m = np.asarray(list(m_returns), dtype=float)
    S = np.vstack([np.asarray(list(single_returns_by_member[i]), dtype=float)
                   for i in members])
    BH = np.vstack([np.asarray(list(bh_returns_by_member[i]), dtype=float)
                    for i in members])
    if S.shape[1] != len(m) or BH.shape[1] != len(m):
        raise SimplicityGateMisuse("references and M disagree on the window")
    s_b = S.mean(axis=0)
    bh_b = BH.mean(axis=0)

    vs_bh = ledoit_wolf_test(m, bh_b, alpha=alpha, seed=seed)
    vs_s = ledoit_wolf_test(m, s_b, alpha=alpha, seed=seed + 1)
    admitted = vs_bh.better and vs_s.better
    # 2026-09-19 (build order line 15, work order WO-2026-09-05-0004 /
    # finding F-MECH-CORRECT-Q31.C1): the retirement CITES the gate's
    # ruling — the CORRECT monitor c31 reads a retirement that does not
    # name R-CL-28 as a defect, and every spawn record since 2026-09-05
    # carried the bare phrase.
    retired_reason = "" if admitted else "no incremental edge over 1/N (R-CL-28)"

    for cmp_id, r in (("vs-BH_B", vs_bh), ("vs-S_B", vs_s)):
        resolve(registry_path, f"{strategy_id}-{cmp_id}", date=on,
                result_summary=(f"LW diff {r.diff:+.4f} p={r.p_value:.4f} "
                                f"block={r.block_length:.1f} -> "
                                f"{'beats' if r.better else 'does not beat'}"))
    for inst in members:
        for side in ("multi", "single"):
            resolve(registry_path, f"{strategy_id}-cell-{inst}-{side}",
                    date=on, result_summary=(
                        "cell consumed by both R-CL-28 comparisons; "
                        f"gate {'ADMITTED' if admitted else 'RETIRED'}"))

    return SimplicityVerdict(
        strategy_id=strategy_id, bucket_id=bucket_id,
        membership_version=membership_version, admitted=admitted,
        vs_bh=vs_bh, vs_singles=vs_s,
        passive=float(bh_b.mean()),
        diversification=float(s_b.mean() - bh_b.mean()),
        selection=float(m.mean() - s_b.mean()),
        retired_reason=retired_reason,
        basis=(f"R-CL-28 on {len(members)} members (failed singles "
               f"included); admitted iff beats BH_B AND S_B at "
               f"alpha={alpha}; R-CL-29 decomposition recorded — the "
               "router credits SELECTION only"))
