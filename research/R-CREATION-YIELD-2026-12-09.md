# R-CREATION-YIELD-2026-12-09 — why the estate finds no profitable strategy, by loop

Session live-review, 2026-12-09, at repo c14bfb3e (read-only measurements on the live stores). Asked by Hussain:
"why aren't we able to come up with profitable strategies so far? which loop is failing? is fabric passing down
the same instruments or is it shifting the scope properly?" Research only; nothing built. Every figure names its
store and is reproduced by the snippets in section 7.

## 1. Answer

No single loop is broken. **Creation correctly rejects a hypothesis space with little after-cost edge, and the
fabric cannot widen that space**: its universe has been frozen since 2026-09-22, its discovery catalogues are never
refreshed (logged as a held draft, section 6), half the universe is a class that has never produced a find, and its
learning either sits in SHADOW or (since 2026-12-08) cannot refresh at all (CL-1155).

## 2. Creation: a working filter with almost nothing to pass

`data/loop_state/bg_progress.jsonl`, all rows to 2026-12-09:
- judged 7,346 cells: FAILED 7,304, PASSED 18, PASSED FINAL PASS 23, CANNOT_EVALUATE 1 (0.56% pass); one pass since ISO week 47.
- most of the budget never reaches a judgement: data gate about 155k rows (short history, stale series 41.6k, splice
  seam 11.1k, screening FAIL 9.6k, identity mismatch 3.4k, frozen feed 2.4k), "no data" 52.7k, vendor-blocked 7.8k.
- at the toll gate (cost) the share of cells whose GROSS development-span return per round trip is negative, before
  any cost: crypto 61-67% (15m, 1h, 4h, 8h), equity 37-77% and forex 44-69% across the sub-day arms. The rules mostly
  carry no edge to the cost.
- `data/loop_state/bg_passes.jsonl`: 57 rows, last written 2026-10-29.

## 3. Where the finds are

`data/loop_state/bg_hunt_allocation.jsonl`, last plan (2026-12-09, tick 430):
- 23 finds ever: equity@1d 16 (9 instruments), forex@1d 7 (3 instruments). Every other arm 0: crypto at 15m, 1h,
  4h, 8h and 1d (102,235 looks), and every sub-day equity and forex arm.
- the find count has stood at 23 since the plan of 2026-10-05 (194,954 cumulative looks then).
- pooled yield 0.000147 finds per cell.

## 4. Fabric: focus right, scope frozen, learning inert

- Focus is `["equity@1d", "forex@1d"]` (arms above the pool average, MVT P-R3): the right arms.
- Those arms are capacity-bound by the 21-bar re-ask floor (R-CL475-1); the 10% shadow slice plus the water-filling
  overflow spent 364 cells today (floor 117, overflow 247) on the 13 arms with zero finds.
- Universe (`data/prospecting/universe_u-<date>.json`): 129 instruments 2026-09-01, 631 on 09-08, 765 on 09-15,
  1,205 on 09-22, then 0 added in eleven weeks; 18 removed 2026-11-24; 1,187 now (crypto 556, equity 534, forex 76,
  commodity 21). New instruments reaching creation per ISO week (bg_progress): 1,035, 52, 51, 28, 39, 39, 14, 0, 0.
- Discovery sources (`prospecting/catalogue_discovery.py`): equities only from the SPUS holdings snapshot
  (`data/cache/catalogue_spus.json`, 219 holdings, fetched 2026-09-18), forex only within already-ruled currencies
  (`data/cache/catalogue_forex.json`, 2026-09-09), commodities from a hand watchlist, crypto from Kraken's listing.
  `scripts/fetch_catalogues.py` has no scheduled caller (only docstring mentions in two modules).
- Coverage: crypto cells are re-asked 4-8 times each over all 16 families on about 256 instruments per arm.
- Learning: every quota row carries the 0.5 documented-effect prior; `family_prior` is SHADOW with 0 passes since
  registration; the router cannot mature a leg (CL-1134, audit V-210).
- Presence refresh: failing on every cycle since 2026-12-08 ~16:45Z (CL-1155), the third occurrence of the CL-459 /
  CL-839 mechanism (weeks 41-46 earlier).

## 5. Testing agrees

The paper book's NET is about -80 bps per leg over 47 legs (audit, session 3) and CL-1076 records a held-out median
Sharpe of 0.07 over 130 point-in-time windows.

## 6. What this note raises (routes, not builds)

1. CL-1155 logged (F10): the presence refresh stops on every new creation outcome kind.
2. Draft held for an owner (F14 has no open assignment): the universe is frozen because the catalogue snapshots are
   never refreshed (K04). Needs a ruling: no for refreshing ruled sources; a ruling only if the sources are widened.
3. Asks for Hussain, through amos-assistant (engineering raises, does not pick):
   (a) should the water-filling overflow from capacity-bound focus arms keep going to arms with 0 finds in 100k+
       looks (crypto at every bar size, every sub-day arm)?
   (b) should crypto, 47% of the universe (556 instruments) and 0 finds, keep its share of the hunt budget? The
       binding reason is GROSS edge, not cost: of 84,312 crypto toll-gate cells, 64.4% are negative before any
       cost, and the share clearing each rung of the Kraken cost ladder (`execution/fee_ladder.py`,
       `cost_registry.py:647`) is 0.3% at 160 bps, 1.8% at 120, 3.9% at 80, 5.4% at 60, 20.2% at the 10 bps floor
       and 35.6% at zero cost; 2 of 2,281 judged crypto cells passed and none became a find. *(Corrected
       2026-12-09 before landing: the first draft framed this on "Kraken's 160 bps round trip"; Hussain pointed to
       the cost ladder, and since 2026-12-01 the toll gate charges 215-223 bps a crypto round trip, so cost was
       neither the figure nor the reason.)*
4. From the CR-DQN citation review of the same day (literature graded by three research legs): (i) the stepwise SPA
   of Hsu, Hsu & Kuan 2010 — `hansen_spa.py` lines 416-421 compute its first step only (a ruling on KC4's method);
   (ii) volatility-conditioned rules (Han, Yang & Zhou 2013; `research/regime_proposals.py:667` marks
   volatility-conditioned sizing ABSENT) as a pre-registered family; (iii) cross-family equal-weight averaging
   (forecast-combination literature; today's ensemble averages within a family only) as a pre-registered candidate.
   The CR-DQN paper itself (full text read) adds nothing: same-bar fills (its eq. 17 against eq. 11), a
   survivor-only universe, no buy-and-hold baseline, baselines picked on the test set, one run.

## 7. The three legs (R-24 (c))

**Leg 1, own measurement (grade D, our stores):** sections 2-5, every figure measured 2026-12-09 on the live
stores named beside it, reproduced by the snippets in section 8.

**Leg 2, graded sources** (read by three research legs on 2026-12-09 for the CR-DQN review; depth ABSTRACT unless
stated; the grade is the source's, the scope is what it does NOT cover):

| Grade | Source | Claim relevant here | Scope |
|---|---|---|---|
| A | Bajgrowicz & Scaillet 2012, J. Financial Economics 106(3), https://econpapers.repec.org/RePEc:eee:jfinec:v:106:y:2012:i:3:p:473-491 | on the DJIA 1897-2011, with false-discovery control, "the performance is completely offset by the introduction of low transaction costs"; the best rules cannot be picked ex ante | one US index; no crypto |
| A | Neely, Weller & Ulrich 2009, JFQA 44(2), https://econpapers.repec.org/RePEc:cup:jfinqa:v:44:y:2009:i:02:p:467-488_09 | FX filter and moving-average profits "had disappeared by the early 1990s" | FX only |
| A | Hsu, Hsu & Kuan 2010, J. Empirical Finance 17(3), https://econpapers.repec.org/RePEc:eee:empfin:v:17:y:2010:i:3:p:471-484 | stepwise SPA identifies WHICH rules beat a benchmark without snooping bias; technical predictability "weakens after the ETFs are introduced" | index data |
| A | Han, Yang & Zhou 2013, JFQA 48(5), https://ideas.repec.org/a/cup/jfinqa/v48y2013i05p1433-1461_00.html | a moving-average rule beats buy-and-hold most in high-volatility portfolios | US equity portfolios at a flat 25 bps |
| A | Timmermann 2006, Handbook of Economic Forecasting, https://ideas.repec.org/h/eee/ecofch/1-04.html | simple averages of forecasts often beat estimated "optimal" weights | forecasts, not costed trading rules |

**Simulation leg (planted run):** tests/test_presence_seeding.py

(8 passed 2026-12-09: `test_an_unrecognised_outcome_is_refused_never_guessed` plants an outcome kind outside the
pre-registered vocabulary and `recut_from_bg_progress` raises SeedingMisuse; `test_plant_a_holdout_discipline_row_changes_no_count`
and its twin plant CL-459's kind. That is the mechanism of CL-1155 reproduced on a planted store; no figure in this
note moves on a simulation, so the leg is a planted run, counted apart.)

**Agreement:** the three legs agree. Our stores show a hunt whose rules mostly carry no gross edge to the cost (61-77%
of toll-gate cells negative before cost), whose finds stopped on 2026-10-05, and whose universe has not grown since
2026-09-22. The graded sources show the same rule universe's after-cost edge decaying or vanishing once snooping and
costs are controlled. The planted run shows that the fabric's learning stops on any new outcome kind, which is what
the live store shows since 2026-12-08. They disagree on one point only: Han, Yang & Zhou find surviving edge
conditioned on volatility, which our hunt has never tested (`regime_proposals.py:667` marks it ABSENT), so it stays
a candidate (section 6, item 4 (ii)), not a conclusion.

## 8. Reproduce (read-only; run from the repo root with `py -3.14 -W ignore -`)

Weekly creation outcomes and new instruments:
```
import json, collections, datetime as dt, re
cat=collections.defaultdict(collections.Counter); seen=set(); new=collections.Counter()
for l in open('data/loop_state/bg_progress.jsonl',encoding='utf-8',errors='replace'):
    try: r=json.loads(l)
    except Exception: continue
    t=r.get('t') or ''
    if len(t)<10: continue
    w=dt.date.fromisoformat(t[:10]).isocalendar()[:2]
    cat[w][re.split(r'[:—(]',str(r.get('outcome','')),maxsplit=1)[0].strip()[:40]]+=1
    s=str(r.get('cell','')).split('@')[0].split('|')[0]
    if s not in seen: seen.add(s); new[w]+=1
for w in sorted(cat): print(w, sum(cat[w].values()), new[w], cat[w].most_common(4))
```
Arm finds (last hunt plan):
```
import json
p=[json.loads(l) for l in open('data/loop_state/bg_hunt_allocation.jsonl',encoding='utf-8') if '"kind": "plan"' in l][-1]
print(p['focus'], p['pool_yield_per_cell'], p['shadow']['cells'], p['shadow']['overflow_cells'])
for a,v in p['arms'].items(): print(a, v['looks'], v['finds'], v['find_instruments'])
```
Universe churn:
```
import json, glob
prev=None
for f in sorted(glob.glob('data/prospecting/universe_u-*.json')):
    s={n['instrument'] for n in json.load(open(f,encoding='utf-8'))['nodes']}
    if prev is not None and (s-prev or prev-s): print(f[-15:-5], len(s), '+', len(s-prev), '-', len(prev-s))
    prev=s
```
Presence refresh errors by week:
```
import json, collections, datetime as dt
by=collections.defaultdict(lambda:[0,0])
for l in open('data/prospecting/loop_progress.jsonl',encoding='utf-8'):
    if l.strip():
        r=json.loads(l); w=dt.date.fromisoformat(r['cycle_on']).isocalendar()[1]
        by[w][0]+=1; by[w][1]+=bool(r.get('presence_refresh_error'))
print(dict(by))
```
