"""Tabulate artifacts/R-CL1652-2/gate.json (session A2). Run: py -3.14 research/data/R-CL1652-2/table.py"""
import json
g = json.load(open("artifacts/R-CL1652-2/gate.json", encoding="utf-8"))
for s, cells in g["per_seed"].items():
    print(f"== seed {s}")
    for k, c in cells.items():
        st = c["P_step_by"]
        print(f"{k:24s} works {c['P_works_ever']:.4f} harms {c['P_harms_ever']:.4f} "
              f"meets1.5 {c['P_meets_ever']['1.5']:.4f} below {c['P_below_ever']:.4f} "
              f"o1W {c['P_o1_works_ever']:.4f} o1H {c['P_o1_harms_ever']:.4f} "
              f"step52/104/156 {st['52']:.3f}/{st['104']:.3f}/{st['156']:.3f} med {c['median_step_week']} "
              f"harms104 {c['P_harms_by_104']:.3f} ctrl {c['mean_control_share']} "
              f"F {c.get('F_power_156', '-')} finalc {c['final_c']}")
