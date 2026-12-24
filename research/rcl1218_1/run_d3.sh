#!/bin/sh
# R-CL1218-1 step 1: each D3 candidate run once, bare argv (as the release reads it), 900 s cap, whole output kept.
cd "$(dirname "$0")/../.." || exit 2
H=$(git rev-parse --short=9 HEAD)
for g in cl780_regime_stall rcl978_1_walk_forward_basis rf193_readings r_cl1021_1_s1_break cl993_reach_two_tiers cl994_nested_count; do
  o=research/rcl1218_1/run_${g}.txt
  s=$(date +%s)
  echo "# head $H gate scripts/mc_$g.py started $(date -u +%FT%TZ)" > $o
  timeout 900 py -3.14 scripts/mc_$g.py >> $o 2>&1; rc=$?
  echo "# rc $rc seconds $(( $(date +%s) - s ))" >> $o
done
echo done > research/rcl1218_1/run_d3.done
