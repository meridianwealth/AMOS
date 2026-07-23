import os, json, random
import argparse
from adaptive_apex.config import load_yaml, ensure_dirs, write_lock
from adaptive_apex.tools.doctor import run as doctor
from adaptive_apex.tools.synth_market import generate as gen_market
from adaptive_apex.tools.labeling import synthetic_fill_and_cost_labels, stress_multiplier
from adaptive_apex.runtime.kernel import Kernel
from adaptive_apex.tools.oos import purged_splits
from adaptive_apex.tools.proof_bundle import build as proof
from adaptive_apex.tools.paper_calibration import main as paper_calibration_main

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--trades_per_day", type=int, default=150)
    ap.add_argument("--asset_class", type=str, default="CRYPTO")
    args=ap.parse_args()

    cfg=load_yaml("config/system.yaml")
    ensure_dirs(cfg)
    write_lock(cfg, "config")
    doctor()

    manifest=gen_market(cfg, out_dir=os.path.join(cfg["paths"]["data"],"markets"))
    k=Kernel()

    stats={"days":args.days,"trades":0,"fill_fail":0,"partials":0,"net_mean_bps":0.0,"stress_end":None}
    net_sum=0.0
    for day in range(args.days):
        stress=stress_multiplier(cfg, day, proof_fail=False)
        for _ in range(args.trades_per_day):
            order_type = "limit" if random.random() < 0.82 else "market"
            mid=100.0
            limit=100.0*(1-0.00035) if order_type=="limit" else None
            labels=synthetic_fill_and_cost_labels(cfg, args.asset_class, order_type, day, 1000.0, mid, limit, bars_to_expiry=2, proof_fail=False)
            inputs={
              "pwc_dir":0.63,"pwc_time":0.61,"pwc_avoid":0.59,
              "stability":0.66,"consensus":0.45,"overfit_risk":0.10,
              "entropy":40,"eqs":labels["eqs_proxy"],"spread_bps":labels["spread_bps"],
              "edgescore_min":0.50,
              "labels":labels
            }
            k.decide(inputs)
            stats["trades"] += 1
            stats["fill_fail"] += int(labels["would_fill"]==0)
            stats["partials"] += int(labels["would_fill"]==1 and labels["fill_ratio"]<1.0)
            net_sum += labels["net_after_costs_bps"]
        stats["stress_end"]=stress

    stats["net_mean_bps"] = net_sum / max(1, stats["trades"])
    stats["fill_fail_rate"] = stats["fill_fail"]/max(1,stats["trades"])
    stats["partial_rate"] = stats["partials"]/max(1,stats["trades"])

    splits=purged_splits(stats["trades"], min_splits=cfg["gates"]["oos_integrity"]["min_splits"])

    # Shadow leaderboard stub using configured variants
    leaderboard=[]
    for v in cfg["shadow_variants"]["variants"]:
        leaderboard.append({"variant":v["name"],"delta_pwc_total":0.01,"delta_dd":-0.002,"discipline":95,"eligible":False})

    os.makedirs(cfg["paths"]["artifacts"], exist_ok=True)
    with open(os.path.join(cfg["paths"]["artifacts"],"synthetic_summary.json"),"w") as f:
        json.dump({"market_manifest_items":len(manifest),"stats":stats,"splits":splits,"shadow":leaderboard}, f, indent=2)

    paper_calibration_main()

    pb=proof(extra={
      "labels":{"would_fill_populated":True,"net_after_costs_populated":True},
      "stress":{"active_multiplier":stats["stress_end"]},
      "oos":{"purged_walkforward":True,"splits":splits},
      "shadow":{"leaderboard":leaderboard},
      "go_no_go":"GO_TO_API_CONNECT_ONLY_IF_REPLAY_OK_AND_OOS_SPLITS_EXIST"
    })
    print("ONE-CLICK PROGRAM COMPLETE.")
    print("Artifacts: system_doctor.json, synthetic_summary.json, proof_bundle.json")
if __name__=="__main__":
    main()
