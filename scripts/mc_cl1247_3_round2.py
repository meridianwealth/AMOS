"""CL-1247's gate, trial 4 (F20, R-CL1247-2 round 2). Pre-registered in
research/R-CL1247-2-round2-four-steps.md, "4. Step 4 — pre-registration" (789e20a0), committed before this file.

    py -3.14 scripts/mc_cl1247_3_round2.py [--n 200] [--out PATH]

Run 3's world, imported unchanged (scripts/mc_cl1247_2_calendar.py at 75842ec4: bizday writes, the outage draw,
the skip rate, day 0 a Monday). Five arms read one timeline through the SHIPPED `AliveBaselines.observe`:
A0 plain XmR; E `alive.EscalationReplay` as shipped; EW E with the warm-up spacings judged once against the
limit of the spacings E judged after them; ES E with no hold-out for PROVISIONAL_FLOOR spacings after an
admitted change; EWS both. Bizday detection is counted inside the outage window (step 3's redesign); bizday
by look 3 is reported, deciding nothing. Seeds are fixed in the pre-registration. No clock; nothing written
but the record.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_cl1247_alive_deadline as G  # noqa: E402
import mc_cl1247_2_calendar as C  # noqa: E402
import mc_cl780_2_panel_alarm as P  # noqa: E402
from adaptive_apex.health.checkers.alive import (  # noqa: E402
    ADMIT_RUN, ESCALATE, PROVISIONAL_FLOOR, AliveBaselines, EscalationReplay, xmr_limit)

R24 = {"plants": ["P-OUTAGE"],
       "twin": "T-HEALTHY",
       "red": ["P-OUTAGE: hourly and daily detection by look 3, bizday detection inside the outage window, at k = 1, 2 >= 0.90 x the same arm's k = 0"],
       "green": ["T-HEALTHY: <= 1% false-amber looks, every cadence",
                 "C-SLOWER: ambers in days 120-150 <= max(0.05, A0's share on the same cell and seed)",
                 "PANEL: CL-780 q4 and q5 below the limit"],
       "same_path": "every arm reads the samples the shipped AliveBaselines.observe recorded on the same timeline",
       "seeds": {"fixed": [1247, 20261210, 91247], "fresh": [41221]}}

SEEDS = (1247, 20261210, 91247, 41221)
ARMS = ("A0", "E", "EW", "ES", "EWS")
DECIDING = ("EWS", "EW")
CADENCES = ("hourly", "daily", "weekly", "bizday")


class Rep:
    """Arm E with two refinements, fed one spacing at a time in the order recorded.
    warm: the spacings kept while no limit existed are judged once, against the XmR limit of the spacings
    judged after them once those number PROVISIONAL_FLOOR (held out above that limit + ESCALATE).
    settle: after ADMIT_RUN held out in a row are admitted, nothing is held out until PROVISIONAL_FLOOR
    spacings have closed since."""

    def __init__(self, warm: bool = False, settle: bool = False) -> None:
        self.keep: List[float] = []
        self.run: List[float] = []
        self.unjudged = 0
        self.change_at: Optional[int] = None
        self.warm, self.settle = warm, settle

    def _settling(self) -> bool:
        return (self.settle and self.change_at is not None
                and len(self.keep) - (self.change_at + ADMIT_RUN) < PROVISIONAL_FLOOR)

    def feed(self, x: float) -> None:
        d = self.limit()
        if d is None and not self.run:
            if self.change_at is None and len(self.keep) == self.unjudged:
                self.unjudged += 1
            self.keep.append(x)
            return
        if d is not None and x > d + ESCALATE and not self._settling():
            self.run.append(x)
            if len(self.run) >= ADMIT_RUN:
                self.change_at = len(self.keep)
                self.keep.extend(self.run)
                self.run = []
        else:
            self.run = []
            self.keep.append(x)

    def basis(self) -> List[float]:
        ks = self.keep
        if self.warm and self.unjudged and self.change_at is None:
            judged = ks[self.unjudged:]
            if len(judged) >= PROVISIONAL_FLOOR:
                lj = xmr_limit(judged)
                if lj is not None:
                    ks = [x for x in ks[:self.unjudged] if not x > lj + ESCALATE] + judged
        return ks

    def limit(self) -> Optional[float]:
        return xmr_limit(self.basis())


def replays() -> Dict[str, object]:
    return {"E": EscalationReplay(), "EW": Rep(warm=True), "ES": Rep(settle=True),
            "EWS": Rep(warm=True, settle=True)}


def timeline(rng: random.Random, cadence: str, k: int, scenario: str) -> Dict[str, list]:
    """Run 3's `timeline` (mc_cl1247_2_calendar.py), the same draws in the same order, with this trial's arms."""
    gaps = []
    for _ in range(k):
        a = rng.uniform(5, G.HISTORY_D - 25)
        gaps.append((a, a + rng.uniform(5, 21)))
    end = (C.END_SLOW + 1) if scenario == "C-SLOWER" else G.HISTORY_D + G.EVAL_D + 1
    if scenario == "P-OUTAGE":
        gaps.append((G.HISTORY_D, G.HISTORY_D + G.OUTAGE_D + 1))
        end = G.HISTORY_D + G.OUTAGE_D
    slow = G.HISTORY_D if scenario == "C-SLOWER" else None
    ws = (C.bizday_writes(rng, end, slow, gaps) if cadence == "bizday"
          else G.writes(rng, cadence, 0.0, end, slow_from=slow, gaps=gaps))
    tmp = tempfile.mkdtemp(prefix="cl1247r2_")
    b = AliveBaselines(root=os.path.join(tmp, "none"), read_only=True)
    reps = replays()
    fed = 0
    out: Dict[str, list] = {arm: [] for arm in ARMS}
    wi = -1
    for day in range(int(end)):
        if rng.random() < G.SKIP_P:
            continue
        look = day + 0.125
        while wi + 1 < len(ws) and ws[wi + 1] <= look:
            wi += 1
        if wi < 0:
            continue
        age = look - ws[wi]
        b.observe("s", age, C.EPOCH + look * C.DAY, on=f"d{day}", persist=False)
        xs = b.samples.get("s", [])
        while fed < len(xs):
            for r in reps.values():
                r.feed(xs[fed])
            fed += 1
        if look <= G.HISTORY_D:
            continue
        lims = {"A0": xmr_limit(xs)}
        lims.update({a: r.limit() for a, r in reps.items()})
        for arm in ARMS:
            lim = lims[arm]
            out[arm].append((day, lim is not None and age > lim))
    try:
        os.rmdir(tmp)
    except OSError:
        pass
    return out


def run_seed(seed: int, n: int) -> dict:
    rng = random.Random(seed)
    res: Dict[str, dict] = {}
    for cad in CADENCES:
        for k in (0, 1, 2):
            cell: Dict[str, dict] = {}
            for scen in ("P-OUTAGE", "T-HEALTHY", "C-SLOWER"):
                tally = {arm: [0, 0] for arm in ARMS}
                look3 = {arm: 0 for arm in ARMS}
                for _ in range(n):
                    o = timeline(rng, cad, k, scen)
                    for arm, flags in o.items():
                        if scen == "P-OUTAGE":
                            hit3 = int(any(f for _, f in flags[:G.DETECT_BY_LOOK]))
                            look3[arm] += hit3
                            hit = int(any(f for _, f in flags)) if cad == "bizday" else hit3
                            tally[arm][0] += hit
                            tally[arm][1] += 1
                        elif scen == "T-HEALTHY":
                            tally[arm][0] += sum(f for _, f in flags)
                            tally[arm][1] += len(flags)
                        else:
                            late = [f for d, f in flags if d >= C.WINDOW_FROM]
                            tally[arm][0] += sum(late)
                            tally[arm][1] += len(late)
                cell[scen] = {arm: (t[0] / t[1] if t[1] else None) for arm, t in tally.items()}
                if scen == "P-OUTAGE" and cad == "bizday":
                    cell["P-OUTAGE-bizday-look3"] = {arm: look3[arm] / n for arm in ARMS}
            res[f"{cad}/k{k}"] = cell
    return res


def _arm_limit(arm: str, xs) -> Optional[float]:
    if arm == "A0":
        return xmr_limit(xs)
    r = replays()[arm]
    for x in xs:
        r.feed(x)
    return r.limit()


def panel(arm: str) -> dict:
    q4 = []
    for i in range(20, len(P.PINNED)):
        lim = _arm_limit(arm, P.PINNED[:i])
        if lim is None or P.PINNED[i] > lim:
            q4.append(i)
    lim5 = _arm_limit(arm, P.PINNED)
    ok5 = lim5 is not None and 4.0 <= lim5
    return {"q4_ambers": q4, "q5_limit": lim5, "q5_green": ok5, "ok": not q4 and ok5}


def adoptable(res: dict, arm: str, pan: dict) -> dict:
    why = []
    for cad in ("hourly", "daily", "bizday"):
        base = res[f"{cad}/k0"]["P-OUTAGE"][arm] or 0.0
        for k in (1, 2):
            v = res[f"{cad}/k{k}"]["P-OUTAGE"][arm] or 0.0
            if v < C.RATIO * base:
                why.append(f"detect {cad}/k{k} {v:.3f} < {C.RATIO} x {base:.3f}")
    for key, cell in res.items():
        v = cell["T-HEALTHY"][arm]
        if v is not None and v > G.BAR_FALSE:
            why.append(f"false {key} {v:.4f}")
        v, a0 = cell["C-SLOWER"][arm], cell["C-SLOWER"]["A0"] or 0.0
        if v is not None and v > max(G.BAR_CHANGE, a0):
            why.append(f"change {key} {v:.4f} > max(0.05, A0 {a0:.4f})")
    if not pan["ok"]:
        why.append(f"panel q4 {pan['q4_ambers']} q5 limit {pan['q5_limit']}")
    return {"ok": not why, "why": why}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--out", default=None)
    ap.add_argument("--seeds", default=None, help="smoke only: comma list; the scored run uses SEEDS")
    a = ap.parse_args(argv)
    seeds = tuple(int(s) for s in a.seeds.split(",")) if a.seeds else SEEDS
    pans = {arm: panel(arm) for arm in ARMS}
    per_seed, adopt = {}, {arm: {} for arm in ARMS}
    for s in seeds:
        res = run_seed(s, a.n)
        per_seed[str(s)] = res
        for arm in ARMS:
            adopt[arm][str(s)] = adoptable(res, arm, pans[arm])
    passes = {arm: all(v["ok"] for v in adopt[arm].values()) for arm in ARMS}
    verdict = next((f"ADOPT {arm}" for arm in DECIDING if passes[arm]),
                   "NOTHING NEW BUILT: E stays PROVISIONAL for Hussain")
    try:
        gate = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD:scripts/mc_cl1247_3_round2.py"],
                              capture_output=True, text=True, check=False).stdout.strip()
    except OSError:
        gate = ""
    rec = {"gate": gate, "n": a.n, "seeds": list(seeds), "panel": pans, "per_seed": per_seed,
           "adoptable": adopt, "passes": passes, "verdict": verdict}
    for arm in ARMS:
        print(arm, "PASS" if passes[arm] else "FAIL",
              {s: v["why"][:6] for s, v in adopt[arm].items() if not v["ok"]})
    print("VERDICT:", verdict)
    if a.out:
        from adaptive_apex.governance import gate_report
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        held = gate_report.write_record(json.dumps(rec, indent=1, sort_keys=True) + "\n", a.out)
        print("record:", held)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
