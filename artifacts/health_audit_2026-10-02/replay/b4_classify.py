"""Hand classification of EVERY B4 flag (exhaustive, not sampled).

Labels:
  CLAIMED:<id>  one of the seven faults the design claimed B4 catches
  LOGGED:<id>   a fault in the log that was NOT among the seven claimed
  NEW           a real defect not in the log (verified against code separately)
  DECLARED-GAP  the record itself says the value is unmeasured / not applicable
  DESIGN        legitimately constant: provenance text, ratified threshold,
                duplicate of a sibling field, snapshot date, selection on own verdict,
                base rate, correlation between verdicts, blank == blank
  UNDETERMINED  cannot tell from the record or a short read of the code
"""
import json, sys, io, os
from collections import Counter, defaultdict
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(os.path.join(HERE, 'b4_flags.json'), encoding='utf-8'))


def label(r):
    s, f, k = r['store'], r['field'], r['kind']
    if s == 'bg_passes.jsonl':
        # the file holds only rows whose verdict was PASS: every door is PASSED by selection
        return 'DESIGN', 'store is selected on its own verdict (passes only)'
    if s in ('bg_failures.jsonl', 'JUDGED(passes+failures)'):
        if 'drawdown_envelope' in f and k in ('EQUAL(value,threshold)', 'VERDICT-NEVER-REJECTS'):
            return 'CLAIMED:CL-02', ''
        if f == 'f28.bad_luck_dial_drawdown == g1_door_values.drawdown_envelope.threshold':
            return 'CLAIMED:CL-02', 'echo via the f28 copy'
        if f in ('g1_doors.regime_lag', 'g1_door_values.regime_lag.state',
                 'g1_door_values.regime_lag.value', 'g1_door_values.regime_lag.reason'):
            return 'CLAIMED:CL-03', ''
        if f in ('g1_door_values.kc3_fragility.value', 'g1_door_values.kc3_fragility.threshold'):
            return 'CLAIMED:CL-36', 'KC3 null value/threshold only; NOT the reason-contradicts-state part'
        if f in ('g1_door_values.parameter_plateau.value', 'g1_door_values.parameter_plateau.threshold',
                 'f28.delay_dial_bars', 'f28.parameter_dial_steps',
                 'regime_weights_forward.weights', 'regime_weights_forward.note',
                 'simplicity_gate.not_applicable'):
            return 'DECLARED-GAP', 'record states never measured / not applicable'
        if 'sample_sufficiency' in f and k == 'DOMINANT':
            return 'LOGGED:CL-15', 'MinTRL binding gate'
        if f in ('family_fade.note', 'family_fade.fell'):
            return 'UNDETERMINED', ''
        if f == 'final_pass' and s == 'bg_failures.jsonl':
            return 'DESIGN', 'store is selected on its own verdict (failures only)'
        if f == 'f25.initialised' and s == 'bg_failures.jsonl':
            return 'DESIGN', 'store is selected on its own verdict (failures only)'
        return 'DESIGN', ''
    if s == 'kc4_pool.jsonl':
        if f == 'regime_label':
            return 'CLAIMED:CL-55', ''
        if f == 'cluster_id':
            return 'NEW', 'Trial.cluster_id: zero writers in the tree'
        return 'DESIGN', ''
    if s == 'bg_progress.jsonl':
        return 'UNDETERMINED', 'retry_after is THROTTLE-only; no throttle refusal in the record'
    if s == 'bg_regime_dials.json':
        return 'CLAIMED:CL-03', ''
    if s.startswith('bg_data_gate'):
        if f in ('use', 'waivers', 'hard_fails', 'ready', 'remedy_routes'):
            return 'CLAIMED:CL-39', ''
        return 'DESIGN', ''
    if s.startswith('targeting_table'):
        if f in ('stamps.timeframe_labels.1d.label', 'stamps.timeframe_labels.1d.basis',
                 'stamps.vol_regime_label', 'stamps.liquidity_tier'):
            return 'CLAIMED:CL-24', ''
        if f == 'stamps.spread_tier':
            return 'DECLARED-GAP', ''
        if f in ('pinned', 'pin_reason', 'bucket_id', 'bucket_weight'):
            return 'UNDETERMINED', ''
        return 'DESIGN', ''
    return 'UNDETERMINED', ''


for r in d['flags']:
    r['label'], r['note'] = label(r)

views = {
    'A: seven listed stores, each mined separately (passes and failures as two stores)':
        [r for r in d['flags'] if r['store'] != 'JUDGED(passes+failures)'],
    'B: union view (passes+failures merged into one JUDGED store)':
        [r for r in d['flags'] if r['store'] not in ('bg_passes.jsonl', 'bg_failures.jsonl')],
}
for name, fl in views.items():
    fl = sorted(fl, key=lambda r: (-r['score'], -r['rows']))
    for i, r in enumerate(fl):
        r['_rank'] = i + 1
    c = Counter(r['label'].split(':')[0] for r in fl)
    ck = Counter(r['kind'] for r in fl)
    print('=' * 110)
    print(name)
    print(' flags:', len(fl), ' by kind:', dict(ck))
    print(' by label:', dict(c))
    claimed = [r for r in fl if r['label'].startswith('CLAIMED')]
    real = [r for r in fl if r['label'].split(':')[0] in ('CLAIMED', 'LOGGED', 'NEW')]
    print(f" flags on a claimed fault: {len(claimed)}  | any real fault (claimed+logged+new): {len(real)}"
          f" | not-a-fault (DESIGN+DECLARED-GAP): {c['DESIGN'] + c['DECLARED-GAP']} | undetermined: {c['UNDETERMINED']}")
    print(f" false-alarm ratio (DESIGN+DECLARED-GAP)/all = {(c['DESIGN'] + c['DECLARED-GAP']) / len(fl):.3f};"
          f" precision on real faults = {len(real) / len(fl):.3f}")
    fr = defaultdict(list)
    for r in fl:
        if r['label'].split(':')[0] in ('CLAIMED', 'LOGGED', 'NEW'):
            fr[r['label']].append(r['_rank'])
    for k, v in sorted(fr.items()):
        print(f'   {k:<16} flags={len(v)} best_rank={min(v)} ranks={v[:12]}')
    by_kind = defaultdict(Counter)
    for r in fl:
        by_kind[r['kind']][r['label'].split(':')[0]] += 1
    for k, v in by_kind.items():
        print(f'   kind {k:<24} {dict(v)}')
    if name.startswith('B'):
        print(' TOP 30 (union view):')
        for r in fl[:30]:
            print(f"  {r['_rank']:>2} {r['score']:>6} {r['kind']:<22} {r['store'][:24]:<24} {r['field'][:78]:<78} "
                  f"{r['top_n']}/{r['rows']} top={str(r['top'])[:18]:<18} [{r['label']}]")
        json.dump(fl, open(os.path.join(HERE, 'b4_classified_union.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
