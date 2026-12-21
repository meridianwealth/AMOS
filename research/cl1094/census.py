"""CL-1094 census (F118, session A4): for each of the 27 never-GREEN gates the row names, read
where it stands today. Read-only over the live stores; prints a table. Run from wt-A4:

    py -3.14 research/cl1094/census.py <live-tree-root>
"""
import json
import sys
from collections import Counter
from pathlib import Path

GATES = """mc_cl1035_parked_release mc_cl22_fold_screen mc_cl490_whole_window mc_cl880_forward_label
mc_f12_station_four_step mc_f12_station_refined mc_f12_station_rejudge mc_meta_plants_fire
mc_r_cl881_1_lens_record mc_rcl958_1_result_gate_detection mc_cl1006_calibration_bytes mc_cl780_regime_stall
mc_cl894_world_inputs mc_cl910_fresh_step4 mc_cl910_registration_options mc_cl946_slot_trial
mc_cl946_verdict_first mc_cl955_turnover_basis mc_cl964_1_tif_fresh_window mc_cl973_1_extent
mc_cl993_reach_two_tiers mc_cl994_nested_count mc_f85_four_steps mc_rcl978_1_walk_forward_basis
mc_rf193_readings mc_s13_neff mc_r_cl1021_1_s1_break""".split()
GATES = [f"scripts/{g}.py" for g in GATES]


def main(live: Path) -> None:
    sys.path.insert(0, str(Path.cwd()))
    from adaptive_apex.governance import accepted_reds as ar
    hist = {g: [] for g in GATES}
    with open(live / "data/governance/gate_verdicts.jsonl", encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("gate") in hist and r.get("side") == "head":
                hist[r["gate"]].append(r)
    last_prom = None
    with open(live / "data/governance/promotion_acts.jsonl", encoding="utf-8") as fh:
        for line in fh:
            last_prom = line
    ev = json.loads(last_prom).get("event", {})
    newf = set(ev.get("new_failures") or [])
    print(f"newest promotion: commit {str(ev.get('commit'))[:8]}; new_failures {len(newf)}")
    print("gate | on disk | accepted (ruling) | runs | verdicts | last 3 (on, verdict, s) | in newest promo fails")
    for g in GATES:
        h = hist[g]
        c = Counter(r["verdict"] for r in h)
        last = [(r.get("on"), r["verdict"], r.get("seconds")) for r in h[-3:]]
        acc = ar.ACCEPTED.get(g)
        print(f"{g} | {Path(g).exists()} | {acc.ruling if acc else '-'} | {len(h)} | {dict(c)} | {last} | "
              f"{('gate:' + g) in newf}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
