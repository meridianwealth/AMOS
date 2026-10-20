"""F93 / CL-330: what a currency conversion costs each T2 strategy, by route.

Read-only research script for research/R-F93-fx-conversion-uncharged.md. It
writes nothing. Run from the repo root:  py -3.14 research/f93_fx_conversion/simulate.py

For each strategy in data/tester/t2_status.json, in each seeded world: the
deployed size is drawn uniformly over the strategy's own budget range
[floor, ceiling] (the ceiling alone where floor > ceiling; GBP 1,000, the
pre-framework fallback, where T2 holds no budget), and GBPUSD is drawn from
the last 252 cached daily closes. The conversion is priced three ways:
  EXPLICIT   one IBKR FX order each way, max(USD 2.00, 0.20 bps) each, via the
             registry's own fx builder on the minimum form (no figure re-typed);
  AUTO_BACK  AutoFX on the buy (0.03%, "typical", no minimum) + explicit back;
  AUTO_HOLD  AutoFX on the buy, proceeds held in that currency;
  EXPL_HOLD  one explicit FX order on the buy, proceeds held (the fair
             comparison for AUTO_HOLD: both hold, they differ only in route).
GBP-listed names pay nothing on any route.
"""
import json
import random
import statistics
import sys
from datetime import date

sys.path.insert(0, ".")
from adaptive_apex.research import cell_cost as cl  # noqa: E402

DAY = date(2026, 10, 20)
WORLDS = 4000
SEED = 20261020
AUTO_BPS = 3.0  # IBKR commissions-spot-currencies.php: "add or subtract ... 0.03%"


def ccy(inst):
    if inst == "ISUS" or inst.endswith(".LSE"):
        return "GBP"
    if inst.endswith(".US"):
        return "USD"
    return {"SW": "CHF", "KO": "KRW"}.get(inst.rsplit(".", 1)[-1], inst[3:6] + " (quote)")


def main():
    t = json.load(open("data/tester/t2_status.json", encoding="utf-8"))["status"]
    m = json.load(open("data/tester/strategy_metrics.json", encoding="utf-8"))["metrics"]
    reg = {}
    for line in open("data/tester/registry.jsonl", encoding="utf-8"):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get("strategy_id") in t:
            reg[r["strategy_id"]] = r.get("instrument")
    # GBPUSD.FOREX closes are USD per GBP
    gbpusd = [x for x in cl._read_window(cl._cache_file("GBPUSD.FOREX", "daily"), DAY, "value")[-252:] if x > 0]
    rng = random.Random(SEED)
    print(f"{WORLDS} worlds a strategy, seed {SEED}; GBPUSD from {len(gbpusd)} closes "
          f"({min(gbpusd):.4f}..{max(gbpusd):.4f})")
    print("id | inst | ccy | T2 state | size range GBP | trades/yr | median RT bps "
          "EXPLICIT/AUTO_BACK/AUTO_HOLD/EXPL_HOLD | median drag %/yr same | "
          "share of worlds AUTO_HOLD beats EXPL_HOLD")
    for sid in sorted(t):
        inst = reg.get(sid, "?"); c = ccy(inst)
        b = t[sid].get("budget") or {}
        lo, hi = b.get("floor_gbp"), b.get("ceiling_gbp")
        if hi is None:
            lo = hi = 1000.0; rng_note = "none (1,000 assumed)"
        else:
            lo = min(lo or hi, hi); rng_note = f"{lo:,.0f}-{hi:,.0f}"
        mm = m.get(sid, {}); tpy = (mm.get("trades") or 0) / ((mm.get("n_bars") or 1) / 252.0)
        ex, ab, ah, eh, wins = [], [], [], [], 0
        for _ in range(WORLDS):
            g = rng.uniform(lo, hi); usd = g * rng.choice(gbpusd)
            if c == "GBP":
                e = a = h = x = 0.0
            else:
                one = cl._fx_conversion_round_trip_bps(DAY, round(usd, 0)) / 2.0
                e, a, h, x = 2 * one, AUTO_BPS + one, AUTO_BPS, one
            ex.append(e); ab.append(a); ah.append(h); eh.append(x); wins += h < x
        med = [statistics.median(v) for v in (ex, ab, ah, eh)]
        print(f"{sid} | {inst} | {c} | {t[sid].get('state')} | {rng_note} | {tpy:.2f} | "
              f"{med[0]:.1f}/{med[1]:.1f}/{med[2]:.1f}/{med[3]:.1f} | "
              f"{tpy*med[0]/100:.2f}/{tpy*med[1]/100:.2f}/{tpy*med[2]/100:.2f}/{tpy*med[3]/100:.2f} | "
              f"{(wins / WORLDS if c != 'GBP' else 0):.2f}")


if __name__ == "__main__":
    main()
