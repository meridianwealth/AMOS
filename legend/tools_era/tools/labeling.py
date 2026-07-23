import random

def clamp(x,a,b): return max(a,min(b,x))

def stress_multiplier(cfg:dict, day:int, proof_fail:bool=False)->float:
    s=cfg["synthetic_execution_model"]["stress"]
    weeks = day//7
    m = s["stress_start_multiplier"] + weeks*s["stress_increment_per_week"]
    if proof_fail:
        m += s["stress_increment_on_fail"]
    return clamp(m, 1.0, s["max_stress_multiplier"])

def synthetic_fill_and_cost_labels(cfg:dict, asset_class:str, order_type:str, day:int,
                                  notional:float, mid_price:float, limit_price,
                                  bars_to_expiry:int=2, proof_fail:bool=False)->dict:
    typ = cfg["synthetic_execution_model"]["typical"][asset_class]
    m = stress_multiplier(cfg, day, proof_fail=proof_fail)

    spread_bps = typ["spread_bps"] * m
    fee_bps = typ["fee_bps"] * m
    base_slip_bps = typ["slippage_bps"] * m

    eqs = clamp(100 - (spread_bps*2.2 + base_slip_bps*3.2), 0, 100)

    fill_prob = typ["fill_prob"]
    partial_prob = typ["partial_prob"]

    if order_type == "market":
        slip_bps = base_slip_bps + cfg["synthetic_execution_model"]["market_order"]["extra_slip_bps"]*m
        would_fill = 1
    else:
        if limit_price is None:
            limit_price = mid_price
        dist_bps = abs((limit_price - mid_price) / mid_price) * 10000
        fp = fill_prob - 0.025*clamp(dist_bps/5, 0, 6)
        fp += 0.01*clamp(bars_to_expiry,1,5)
        fp = clamp(fp, 0.03, 0.99)
        would_fill = 1 if random.random() < fp else 0
        slip_bps = base_slip_bps + cfg["synthetic_execution_model"]["limit_order"]["queue_penalty_bps"]*m

    if would_fill and random.random() < partial_prob:
        fill_ratio = clamp(random.uniform(0.25, 0.85), 0.0, 1.0)
    elif would_fill:
        fill_ratio = 1.0
    else:
        fill_ratio = 0.0

    total_cost_bps = 0.5*spread_bps + fee_bps + slip_bps

    gross_edge_bps = random.gauss(9, 28)

    net_edge_bps = (gross_edge_bps - total_cost_bps) * fill_ratio
    net_pct = net_edge_bps / 10000.0
    net_gbp = notional * net_pct

    risk_pct = 0.0045
    net_r = net_pct / risk_pct if risk_pct > 0 else 0.0

    return {
      "stress_multiplier": m,
      "eqs_proxy": eqs,
      "would_fill": int(would_fill),
      "fill_ratio": float(fill_ratio),
      "fees_bps": float(fee_bps),
      "spread_bps": float(spread_bps),
      "slippage_bps": float(slip_bps),
      "total_cost_bps": float(total_cost_bps),
      "gross_edge_bps": float(gross_edge_bps),
      "net_after_costs_bps": float(net_edge_bps),
      "net_after_costs_pct": float(net_pct),
      "net_after_costs_gbp": float(net_gbp),
      "net_after_costs_r": float(net_r)
    }
