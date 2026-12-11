"""CL-1247's gate, run 3 (F20): calendar stores. Pre-registered in
research/R-CL1247-2-calendar-stores.md ("Pre-registration"), committed before this file.

    py -3.14 scripts/mc_cl1247_2_calendar.py --seed <fresh> [--n 200] [--out PATH]

Run 1's world (scripts/mc_cl1247_alive_deadline.py at cdbfabd9: `writes`, the skip rate, the outage
draw) with day 0 anchored at 2026-01-05 00:00 UTC (a Monday) and a NEW business-day cadence. Four arms
read one timeline through the SHIPPED `AliveBaselines.observe`: A0 as built, A1 the reverted exclusion
replay, C the exclusion replay in the store's ACTIVE days (dark weekdays read from its own writes; US
market holidays when it is dark on exactly Saturday and Sunday), E the escalation exclusion (held out only
past the limit in force + 3 nightly looks). Plus the CL-780 PINNED panel, hard. No clock; seeded only;
nothing written but the record.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import random
import sys
import tempfile
from typing import Dict, FrozenSet, List, Optional, Sequence

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import mc_cl1247_alive_deadline as G  # noqa: E402
import mc_cl780_2_panel_alarm as P  # noqa: E402
from adaptive_apex.health.checkers.alive import AliveBaselines, BASELINE_FLOOR  # noqa: E402
from adaptive_apex.runtime.session_calendar import us_market_holidays  # noqa: E402

R24 = {"plants": ["P-OUTAGE"],
       "twin": "T-HEALTHY",
       "red": ["P-OUTAGE: hourly, daily and bizday, detection by look 3 at k = 1, 2 >= 0.90 x the same arm's k = 0 detection"],
       "green": ["T-HEALTHY: <= 1% false-amber looks, every cadence including bizday",
                 "C-SLOWER: ambers in days 120-150 <= max(0.05, A0's share on the same cell and seed)",
                 "PANEL: CL-780 q4 (PINNED[i] against PINNED[:i], i = 20..36) and q5 (age 4.0 against PINNED) below the limit"],
       "same_path": "every arm reads the samples the shipped AliveBaselines.observe recorded on the same timeline",
       "seeds": {"fixed": [1247, 20261210],
                 "fresh": "passed as --seed, distinct from 1247, 20261210, 58123 and 66407 (pre-registered in R-CL1247-2)"}}

FIXED_SEEDS = (1247, 20261210)
USED = (58123, 66407)
ARMS = ("A0", "A1", "C", "E")
EPOCH = 1767571200.0                    # 2026-01-05 00:00 UTC, a Monday
DAY = 86400.0
ESCALATE = 3.0                          # amos_health_checker_v10.yaml:164, three ambers to RED
RATIO, WINDOW_FROM, END_SLOW = 0.90, 120, 150
WEEKEND = frozenset({5, 6})


# ------------------------------------------------------------------ calendar (arm C)
def _holidays(years) -> set:
    out = set()
    for y in years:
        out |= us_market_holidays(y)
    return out


def dark_days(writes_s: Sequence[float]) -> FrozenSet[int]:
    if len(writes_s) < BASELINE_FLOOR:
        return frozenset()
    seen = {_dt.datetime.fromtimestamp(t, _dt.timezone.utc).weekday() for t in writes_s}
    return frozenset(set(range(7)) - seen)


def active_days(a: float, b: float, dark: FrozenSet[int], hol: set) -> float:
    """Days between epoch seconds a <= b, not counting time on a dark weekday (or holiday)."""
    if not dark:
        return (b - a) / DAY
    tot, t = 0.0, a
    while t < b:
        d = _dt.datetime.fromtimestamp(t, _dt.timezone.utc)
        nxt = min(b, _dt.datetime(d.year, d.month, d.day, tzinfo=_dt.timezone.utc).timestamp() + DAY)
        if d.weekday() not in dark and d.date() not in hol:
            tot += nxt - t
        t = nxt
    return tot / DAY


def reconstruct(last_t: float, spacings: Sequence[float]) -> List[float]:
    ts = [last_t]
    for s in reversed(spacings):
        ts.append(ts[-1] - s * DAY)
    return ts[::-1]


class EscalationReplay(G.ExclusionReplay):
    """E: a spacing is held out only when it closed more than ESCALATE days past the limit in force."""

    def feed(self, x: float) -> None:
        d = G.xmr_limit(self.keep)
        if d is not None and x > d + ESCALATE:
            self.run.append(x)
            if len(self.run) >= G.ADMIT_RUN:
                self.keep.extend(self.run)
                self.run = []
        else:
            self.excluded.extend(self.run)
            self.run = []
            self.keep.append(x)


class CalendarArm:
    """C: A1's replay over active-day spacings; rebuilt whenever the dark set changes."""

    def __init__(self) -> None:
        self.dark: FrozenSet[int] = frozenset()
        self.hol: set = set()
        self.rep = G.ExclusionReplay()
        self.fed = 0

    def _clock(self, ts):
        dark = dark_days(ts)
        hol = _holidays(range(_dt.datetime.fromtimestamp(ts[0], _dt.timezone.utc).year,
                              _dt.datetime.fromtimestamp(ts[-1], _dt.timezone.utc).year + 2)) if dark == WEEKEND else set()
        return dark, hol

    def update(self, last_t: float, spacings: Sequence[float]) -> None:
        ts = reconstruct(last_t, spacings)
        dark, hol = self._clock(ts)
        if dark != self.dark or hol != self.hol:
            self.dark, self.hol, self.rep, self.fed = dark, hol, G.ExclusionReplay(), 0
        while self.fed < len(spacings):
            i = self.fed
            self.rep.feed(active_days(ts[i], ts[i + 1], self.dark, self.hol))
            self.fed += 1

    def amber(self, last_t: float, look_t: float) -> Optional[bool]:
        lim = self.rep.limit()
        if lim is None:
            return None
        return active_days(last_t, look_t, self.dark, self.hol) > lim


# ------------------------------------------------------------------ the world
def bizday_writes(rng: random.Random, end: float, slow_from: Optional[float], gaps) -> List[float]:
    hol = _holidays((2026, 2027))
    out, nth = [], 0
    for day in range(int(end) + 1):
        date = _dt.date(2026, 1, 5) + _dt.timedelta(days=day)
        if date.weekday() >= 5 or date in hol:
            continue
        nth += 1
        if slow_from is not None and day >= slow_from and nth % 2:
            continue
        t = day + rng.uniform(14, 22) / 24
        if t < end and not any(a <= t < b for a, b in gaps):
            out.append(t)
    return out


def timeline(rng: random.Random, cadence: str, k: int, scenario: str) -> Dict[str, list]:
    gaps = []
    for _ in range(k):
        a = rng.uniform(5, G.HISTORY_D - 25)
        gaps.append((a, a + rng.uniform(5, 21)))
    end = (END_SLOW + 1) if scenario == "C-SLOWER" else G.HISTORY_D + G.EVAL_D + 1
    if scenario == "P-OUTAGE":
        gaps.append((G.HISTORY_D, G.HISTORY_D + G.OUTAGE_D + 1))
        end = G.HISTORY_D + G.OUTAGE_D
    slow = G.HISTORY_D if scenario == "C-SLOWER" else None
    ws = (bizday_writes(rng, end, slow, gaps) if cadence == "bizday"
          else G.writes(rng, cadence, 0.0, end, slow_from=slow, gaps=gaps))
    tmp = tempfile.mkdtemp(prefix="cl1247c_")
    b = AliveBaselines(root=os.path.join(tmp, "none"), read_only=True)
    a1, e, c = G.ExclusionReplay(), EscalationReplay(), CalendarArm()
    fed = 0
    out = {arm: [] for arm in ARMS}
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
        now = EPOCH + look * DAY
        b.observe("s", age, now, on=f"d{day}", persist=False)
        xs = b.samples.get("s", [])
        while fed < len(xs):
            a1.feed(xs[fed]); e.feed(xs[fed]); fed += 1
        last_t = b._last_write["s"]["t"]
        if xs:
            c.update(last_t, xs)
        if look <= G.HISTORY_D:
            continue
        for arm, lim in (("A0", G.xmr_limit(xs)), ("A1", a1.limit()), ("E", e.limit())):
            out[arm].append((day, lim is not None and age > lim))
        ca = c.amber(last_t, now) if xs else None
        out["C"].append((day, bool(ca)))
    try:
        os.rmdir(tmp)
    except OSError:
        pass
    return out


CADENCES = ("hourly", "daily", "weekly", "bizday")


def run_seed(seed: int, n: int) -> dict:
    rng = random.Random(seed)
    res: Dict[str, dict] = {}
    for cad in CADENCES:
        for k in (0, 1, 2):
            cell = {}
            for scen in ("P-OUTAGE", "T-HEALTHY", "C-SLOWER"):
                tally = {arm: [0, 0] for arm in ARMS}
                for _ in range(n):
                    o = timeline(rng, cad, k, scen)
                    for arm, flags in o.items():
                        if scen == "P-OUTAGE":
                            tally[arm][0] += int(any(f for _, f in flags[:G.DETECT_BY_LOOK])); tally[arm][1] += 1
                        elif scen == "T-HEALTHY":
                            tally[arm][0] += sum(f for _, f in flags); tally[arm][1] += len(flags)
                        else:
                            late = [f for d, f in flags if d >= WINDOW_FROM]
                            tally[arm][0] += sum(late); tally[arm][1] += len(late)
                cell[scen] = {arm: (t[0] / t[1] if t[1] else None) for arm, t in tally.items()}
            res[f"{cad}/k{k}"] = cell
    return res


# ------------------------------------------------------------------ the CL-780 panel, hard
def _panel_limit_and_age(arm: str, hist: Sequence[float], age: float):
    """(limit, age in the arm's clock) for a look at T0 + age after writes reconstructed from T0."""
    if arm == "C":
        c = CalendarArm()
        c.update(P.T0, hist)
        return c.rep.limit(), active_days(P.T0, P.T0 + age * DAY, c.dark, c.hol)
    if arm == "A0":
        return G.xmr_limit(hist), age
    rep = G.ExclusionReplay() if arm == "A1" else EscalationReplay()
    for x in hist:
        rep.feed(x)
    return rep.limit(), age


def panel(arm: str) -> dict:
    q4 = []
    for i in range(20, len(P.PINNED)):
        lim, a = _panel_limit_and_age(arm, P.PINNED[:i], P.PINNED[i])
        if lim is None or a > lim:
            q4.append(i)
    lim5, a5 = _panel_limit_and_age(arm, P.PINNED, 4.0)
    return {"q4_ambers": q4, "q5_limit": lim5, "q5_age": a5, "q5_green": lim5 is not None and a5 <= lim5,
            "ok": not q4 and lim5 is not None and a5 <= lim5}


def adoptable(res: dict, arm: str, pan: dict) -> dict:
    why = []
    for cad in ("hourly", "daily", "bizday"):
        base = res[f"{cad}/k0"]["P-OUTAGE"][arm] or 0.0
        for k in (1, 2):
            v = res[f"{cad}/k{k}"]["P-OUTAGE"][arm] or 0.0
            if v < RATIO * base:
                why.append(f"detect {cad}/k{k} {v:.3f} < {RATIO} x {base:.3f}")
    for key, cell in res.items():
        v = cell["T-HEALTHY"][arm]
        if v is not None and v > G.BAR_FALSE:
            why.append(f"false {key} {v:.4f}")
        v, a0 = cell["C-SLOWER"][arm], cell["C-SLOWER"]["A0"] or 0.0
        if v is not None and v > max(G.BAR_CHANGE, a0):
            why.append(f"change {key} {v:.4f} > max(0.05, A0 {a0:.4f})")
    if not pan["ok"]:
        why.append(f"panel q4 {pan['q4_ambers']} q5 age {pan['q5_age']:.3f} limit {pan['q5_limit']}")
    return {"ok": not why, "why": why}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.seed in FIXED_SEEDS + USED:
        print(f"REFUSED: the fresh seed must differ from {FIXED_SEEDS + USED}")
        return 2
    seeds = list(FIXED_SEEDS) + [a.seed]
    pan = {arm: panel(arm) for arm in ARMS}
    per = {s: run_seed(s, a.n) for s in seeds}
    verdict = {arm: all(adoptable(per[s], arm, pan[arm])["ok"] for s in seeds) for arm in ARMS}
    for arm in ARMS:
        print(f"panel {arm}: {pan[arm]}")
    for s in seeds:
        print(f"== seed {s}")
        for key, cell in per[s].items():
            print("  " + key.ljust(10) + "  ".join(
                f"{scen}: " + " ".join(f"{arm}={'-' if v is None else f'{v:.3f}'}" for arm, v in cell[scen].items())
                for scen in cell))
        for arm in ARMS:
            ad = adoptable(per[s], arm, pan[arm])
            print(f"  {arm}: {'ADOPTABLE' if ad['ok'] else 'NOT: ' + '; '.join(ad['why'][:6])}")
    pick = "C" if verdict["C"] else ("E" if verdict["E"] else None)
    print("VERDICT:", f"ADOPT {pick}" if pick else "ADOPT NEITHER (CL-1247 stays open; no fourth run)")
    if a.out:
        from adaptive_apex.governance.gate_report import write_record
        write_record(json.dumps({"gate": "mc_cl1247_2_calendar", "seeds": seeds, "n": a.n, "panel": pan,
                                 "per_seed": {str(k): v for k, v in per.items()},
                                 "adoptable": verdict, "verdict": pick}, indent=1, sort_keys=True) + "\n", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
