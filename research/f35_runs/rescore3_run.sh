#!/bin/sh
# CL-1082/1391/1422 build (session A2): clean re-score of every gate importing ruling_record or alerts.rulings.
R=research/f35_runs/rescore3; SP="$1"; mkdir -p "$R" "$SP"; : > $R/_rc.txt
one(){ b=$(basename $1 .py); case $b in
  mc_cl105_presentation_route|mc_cl231_series_scope|mc_cl242_sitting_reach) a="--run-on 2026-12-11 --out $SP/$b.json";;
  mc_cl132_sitting_route|mc_cl460_label_drift|mc_cl498_500_record_gaps) a="--run-on 2026-12-11 --artifact $SP/$b.json";;
  mc_cl196_ledger_raises|mc_cl703_deferred_to_occasion) a="--run-on 2026-12-11";;
  *) a="";; esac
  py -3.14 $1 $a > $R/$b.txt 2>&1; echo "$b rc $?" >> $R/_rc.txt; }
export -f one 2>/dev/null
for g in $(cat research/f35_runs/rescore3_gates.txt); do one $g & while [ $(jobs -r | wc -l) -ge 4 ]; do wait -n; done; done; wait
