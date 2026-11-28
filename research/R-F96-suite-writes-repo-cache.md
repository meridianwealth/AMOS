# R-F96 — suite tests write the repo's own stores (CL-333, CL-386, CL-387, CL-389, CL-483)

Session A3, worktree wt-A3, 2026-11-12. **RESEARCH ONLY to station 3.** The
hand is held back by the tier gate (tier 3 waits on unfinished tier-1/2
clusters, `adaptive_apex/governance/dispatcher.py` `pick_next`), not by an
un-ruled premise. Nothing is built here, and nothing is claimed.

The stations are vault `05-build/fault-build-order.md`'s: 1 re-verify,
2 cluster by mechanism, 3 rank. Sections 4 and 5 list what station 4 will
need ruled and what station 5 must answer, so the build can start from them.

## 1. Station 1 — re-verify, every row, today

Code at 54627638, which is the worktree base; the 17 commits to the branch
head d5038283 touch none of the files named below (`git diff --stat`, empty).
The measurement: the 57 exempted tests in `tests/live_store_exemptions.json`
were run serially in wt-A3. That collected 91 nodes, 91 passed, in 250 s. A
`find -newer` on a stamp file listed what they wrote. wt-A3 has no link onto
the live stores (§28.F), and every path below resolves REPO- or cwd-relative,
so nothing reached the live tree. The live stores were then read, read-only.
The census code is in the appendix.

| Row | Outcome | Today's figure beside the old |
|---|---|---|
| CL-333 | **LIVE** | Run alone with `AMOS_SUITE_LANE=all` after the run above: FAILED, *"no cached series was available to pin the resolver"*. `data/cache` existed holding only `vintages/`, so the skipif (`CACHE.is_dir()`) let it run. Since CL-378 the test is declared in `tests/live_state_tests.json`, so a hermetic-lane run deselects it and hides the order dependence; the skip condition itself is unchanged. Its 14 exempted writers wrote 17 ledgers under `data/cache/vintages` in this run (2026-10-19: 28 files over a full suite). |
| CL-386 | **LIVE** | The run appended to `artifacts/paper_test/` (decisions 4.56 MB from these tests alone). Live `decisions.jsonl` is 4,400,889,276 bytes, last written 2026-11-12 11:27 (2026-10-23: 3,996,233,343). Its newest row is a planted `FIELD_MALFORMED` scenario event. The writer is unchanged: `_h2_drive`, `apex_harness_m11.py:1875`. No production module reads `artifacts/paper_test`; grep finds only that writer. |
| CL-387 | **LIVE**, and the line numbers have moved | The run wrote `data/loop_state/bg_data_gate.json`. The writes are now at `scripts/loop_background.py:3274` and `:4552` (the row says 2493 and 3641), both `STATE / "bg_data_gate.json"` with `STATE = REPO / "data" / "loop_state"` (line 705). Live file: 19,782,962 bytes (2026-10-23: 11 MB). |
| CL-389 | **LIVE** as an order-dependent fault; it did not fire in this order (consistent with the row's one write in six runs) | The mechanism is unchanged. `creation_gate.py:119` builds `gaps.Ledger(os.path.join(root, gaps.PARK_STORE))` and caches the context in `_CTX[key]`; the loop passes `root=REPO`; `data_gaps.py:52` `PARK_STORE` is relative. Live `bg_parked.jsonl`: 345,933,990 bytes. |
| CL-483 | **RESTATED**: the fault is larger than the row says | See below. The test half reproduces, and today's figures more than doubled: 3,508 ledgers, 265,963 rows, 16 orphan ledgers (2026-11-02: 13), and 2,205 rows observed after today (2026-11-02: 298) across 7 ledgers. There is also a **production half the row does not name**. |

**CL-483's restatement.** `market_data.vintage_path` keys the ledger on the
file's STEM in one global `VINTAGES` folder. Four production publishers
write into SUBFOLDERS of the cache, and two of them use stems identical to
the loop's own series:

- `adaptive_apex/series/presample.py` `path_for`, which writes
  `<cache>/presample/<SYM>_daily.csv`;
- `adaptive_apex/series/fx_candle.py` `path_for`, which writes
  `<cache>/fx_candles/<SYM>_daily.csv`;
- `minute_bars.py` (`<SYM>_1m`) and `split_records.py` (`<SYM>_splits`).
  These two have distinct stems; the second is also the source of the 16
  orphan names `*_US_splits` and `*_LSE_splits`.

Measured on the live ledgers, read-only, 2026-11-12:

- **fx_candles.** `CHFZAR_FOREX_daily` holds 38 EODHD rows and 246
  `eodhd-intraday-1m` rows, 245 of them future-dated (the test plants). It has
  59 vendor switches, and all 59 classify as RESPANNED. `EURUSD_FOREX_daily`
  holds 73 EODHD rows and 493 `eodhd-intraday-1m` rows, none future-dated.
  That makes them production fx-candle-store publishes interleaved with the
  daily series, with 78 vendor switches, all RESPANNED.
- **presample.** 252 of the 756 presample stems share a ledger with the
  loop's series. In 80 of those ledgers, 137 RESPANNED rows fall at a
  first-bar switch, meaning a presample block's publish was compared against
  the loop file's or the reverse (16,157 transitions read).

**Consumers that read the misclassification.**
`adaptive_apex/testing/holder_restatement.py` (`anchor_for` over
`md.read_vintages`; `reading` treats RESPANNED as restated) and
`scripts/restated_trials.py`. The holder reading is shadow and decides
nothing. **Hypothesis, not a claim:** some of CL-501's multi-vintage
judgement days, where the anchor is ambiguous, may be two files' rows on one
day. Not measured here; station 5 measures it.

## 2. Station 2 — cluster by mechanism

The rule is the owner module plus the gap; a row naming two owners is two
clusters. F96 holds **four mechanisms**:

| Mechanism | Owner | Rows | The gap (R3) |
|---|---|---|---|
| M1. The vintage ledger is keyed on the stem in one global folder, a module constant that moves separately from `CACHE` | `adaptive_apex/data_vendors/market_data.py` `vintage_path` / `VINTAGES` | CL-483 (both halves), and the writer half of CL-333 (all 14 CL-333 exemptions write vintages) | No ledger identity per published FILE. Today two files with one stem share a ledger, and a file published outside `CACHE` writes into the live one. Ten callers already patch `VINTAGES` beside `CACHE` by hand (`tests/test_cl285_presample_seam.py`, `tests/test_f29_restated_caches.py`, `adaptive_apex/runtime/kill_trial.py`, `scripts/mc_f29_restated_caches.py` and others), which is the workaround showing the seam. |
| M2. A test's skip is keyed on a directory's existence, not on the series it reads | `tests/test_f43_trusted_prefix.py` (both skipifs, lines 281 and 311) | CL-333, the victim half | The test cannot tell "no cache" from "a cache folder some other writer created". The row's own note says to key the skip on the series files the test reads. |
| M3. The M11 harness's paper recorder writes to a cwd-relative default folder | `adaptive_apex/scenarios/apex_harness_m11.py` `_h2_drive` | CL-386 | The harness has no output-root parameter. `TradeRecorder.__init__` also `mkdir`s at construction, and `PaperBot()`'s default recorder (`artifacts/paper`, cwd-relative) is the same hazard, latent; no test was seen writing it. |
| M4. The creation loop's stages are bound to REPO-rooted stores with no root parameter, and the gate context is cached per root across calls | `scripts/loop_background.py` (`STATE`, `REPO`) and `adaptive_apex/research/creation_gate.py` (`_CTX`, `gaps.PARK_STORE`) | CL-387, CL-389 | A test (or a gate) cannot drive one stage of the loop without the loop's live stores. CL-389's order dependence is the `_CTX` cache outliving its test. |

**Proposal, not acted on:** M1 and M2 stay F96 (the founding mechanism, with
CL-333 and CL-483). M3 and M4 are separate owners. Splitting them is the
board's act; at the least each needs its own `exclusive files` entry, since
F96 declares only `tests/test_f43_trusted_prefix.py` and
`adaptive_apex/series/fingerprint.py`. **That declaration names
`fingerprint.py`, which is not the owner: the defect is in
`market_data.py`.**

## 3. Station 3 — rank (a priori, stated)

- **M1 / CL-483: tier 2.** It is now on a production record, not only the
  suite's. Is it undetectable by the health estate? No `HC.` question reads
  ledger integrity: `grep -rn "vintages" adaptive_apex/health` finds only
  `benchmark.py`, a planter path. It frees no register row. The constraint
  leg is no: the holder reading decides nothing.
- **M2 / CL-333: tier 3.** Test-only; M1's fix removes its trigger in the
  suite.
- **M3 / CL-386: tier 3.** Write-only file, read by nothing. Its cost is
  disk (4.4 GB and growing) and the append-only record's meaning.
- **M4 / CL-387, CL-389: tier 3.** Both stores ARE read in production:
  `adaptive_apex/prospecting/handoff.py`,
  `adaptive_apex/reporting/failure_learning.py`, `l_emitter.py` and
  `tools/data_gaps.py`. The loop's next write supersedes the gate file; the
  park store keeps a planted row for ever. That argues tier 2 for CL-389 if
  the health estate cannot see a planted park row. **CL-215 (the VOID
  route) exists for exactly that, so it is detectable: tier 3.**

## 4. Rulings station 4 will need (none is asked now)

1. **The polluted live records.** The planted rows already in the live
   vintage ledgers (2,205 future-dated, 16 orphan ledgers, and the
   production interleave), the planted rows in `artifacts/paper_test/` (all
   of it, 4.4 GB) and any planted park rows. Each store is append-only.
   Cleaning is a rewrite, a HALT class, and Hussain's. The options at
   station 4 will be: leave and filter at read; mark VOID by appended rows
   (CL-215's route); freeze and start a new ledger at a new path. **Deleting
   is not an option engineering will recommend.**
2. **Relocating the production vintages (M1's fix).** Keying the ledger on
   the file's own folder (`path.parent / "vintages" / stem`) moves where
   presample, fx-candle, minute and split vintages land from the fix's date.
   The rows already interleaved stay where they are, so the readers need a
   rule for the old rows. That is a live-record change, raised with the fix
   at station 4. The alternative, a path-qualified stem in the one global
   folder, keeps one folder but renames ledgers. Both are station 5's
   design question.

## 5. What station 5 must answer

- M1: which key (the folder of the file versus a path-qualified stem). Then
  break-test against every reader of `read_vintages` and `vintage_record`,
  the 10 hand-patched callers, and the F29 gate
  (`scripts/mc_f29_restated_caches.py`). Measure the CL-501 hypothesis.
- M3: `output_dir` threaded through `_h2_drive` and its callers. Should the
  recorder stop `mkdir`-ing at construction? Check every `TradeRecorder`
  default.
- M4: a `root` parameter on the loop's stage functions, the shape `ScopeContext(root=...)` already uses
  (`loop_background.py:3435`), and `_CTX` keyed or cleared per root. Each
  is plant-first against its exemption: the shrink-only exemption list then
  loses its entries, which is the closing evidence.

## Appendix — the census, re-runnable (read-only, run from the live tree)

```python
import json, pathlib, collections
V = pathlib.Path('data/cache/vintages'); C = pathlib.Path('data/cache'); P = C / 'presample'
def rows(s): return [json.loads(l) for l in (V/f'{s}.jsonl').read_text(encoding='utf-8').splitlines() if l.strip()]
files = list(V.glob('*.jsonl'))
orphans = [f.stem for f in files if not any(C.glob(f.stem + '.*'))]
future = collections.Counter(f.stem for f in files for r in rows(f.stem)
                             if str(r.get('observed_at') or '')[:10] > '2026-11-12')
print(len(files), len(orphans), sum(future.values()))
for s in ('CHFZAR_FOREX_daily', 'EURUSD_FOREX_daily'):
    r = rows(s); print(s, collections.Counter((x.get('vendor'), str(x.get('observed_at'))[:10] > '2026-11-12') for x in r))
hit = 0
for f in P.glob('*_daily.csv'):
    if (V/f'{f.stem}.jsonl').exists():
        r = rows(f.stem)
        hit += sum(1 for a, b in zip(r, r[1:]) if a.get('first') != b.get('first')
                   and (b.get('change') or {}).get('kind') == 'RESPANNED')
print('presample RESPANNED at a switch', hit)
```

## 6. Dated addition, 2026-11-12, same day — the build of M1 and M2 (amos-assistant's word; F96 re-tiered to 2, split at 05bc4b29)

### Research, graded

Sources cited from the literature as known, not re-read in this session.

| Grade | Source | What it says, and how it is used here |
|---|---|---|
| A | Luo, Hariri, Eloussi, Marinov, "An empirical analysis of flaky tests", FSE 2014 | Test-order dependency is one of the leading root causes of flaky tests, and it comes from tests sharing state outside the test. CL-333 is a case of it. |
| A | Gyori, Shi, Hariri, Marinov, "Reliable testing: detecting state-polluting tests to prevent test dependency", ISSTA 2015 | A *polluter* writes shared state that a *victim* reads. The fix belongs at the polluter, because a victim-side fix leaves the shared state dirty for the next victim. Here the polluters are the 14 vintage writers; the victim is the f43 pin. |
| A | Shi, Lam, Oei, Xie, Marinov, "iFixFlakies", FSE 2019 | The polluter / victim / cleaner taxonomy. A victim's own guard is a legitimate second fix when the state it reads is legitimately absent on some trees. That is M2: the cache is gitignored and disposable. |
| B | pytest documentation, `tmp_path` and `monkeypatch` (the pytest maintainers; they sell nothing) | A test writes under its own temporary directory. That works only if every path the code writes is derived from the redirected root, which is exactly what `VINTAGES` broke: a second global that `CACHE` did not move. |
| A, argues the other way | Bell and Kaiser, "Unit test virtualization with VMVM", ICSE 2014 | Full per-test isolation costs time, and many test dependencies are benign. So the right fix is to derive the path from the file (cheap), not to isolate every test (which the suite's store guard already prices at an exemption list). |

**Decision on A:** fix the polluter at its root. A ledger's location is derived from its own file, so a redirected cache carries its ledgers with it. Fix the victim's guard too (M2), as iFixFlakies allows.

### Simulation

Seeded worlds, 200 on seeds 0–199 and 200 on fresh seeds 1000–1199. Each world publishes two files of one stem (`X_daily.csv` in the cache root, `fx_candles/X_daily.csv` in a subfolder) through the REAL `market_data._publish`, in a random interleave of 4 to 30 publishes, each a re-publish or a one-bar extension of that file's own bars. A misread is a row whose change is anything other than SAME or EXTENDED. Code in appendix B.

| Key | Seeds | Misread / compared rows | Worlds with a misread |
|---|---|---|---|
| old (one global folder, by stem) | 0–199 | 1,587 / 3,042 | 199 / 200 |
| old | 1000–1199 | 1,556 / 3,100 | 197 / 200 |
| new (beside the file) | 0–199 | 0 / 2,843 | 0 / 200 |
| new | 1000–1199 | 0 / 2,903 | 0 / 200 |

### Measured, after the build (wt-A3)

- The 14 tests exempted under CL-333, run after the fix: 14 passed, and **nothing written** under the repo's `data/` or `artifacts/`. Their 14 entries are deleted from `tests/live_store_exemptions.json` (57 → 43), and the shrink-only pin in `tests/test_suite_store_guard.py` is lowered to 43.
- `tests/test_cl483_vintage_location.py`: both plants were RED on the old `vintage_path` and the twin was GREEN; after the fix, 3 passed.
- `tests/test_f43_trusted_prefix.py`: 17 collected before (all lanes); 19 after, 17 passed and 2 skipped on a cache folder holding only `vintages/`, with the resolver pin skipped by its own reason.

### Break test (addendum 411's seven)

- **Reused holdout, hindsight labels, small N, uncounted trials, cost differences:** not applicable. No strategy, threshold or figure in a decision path moves.
- **A settled ruling it re-opens:** none found. Addendum 761 / F29 fixed the ledger's CONTENT; where it lives was never ruled. The location of the cache-root series' ledgers is unchanged (the twin pins it).
- **An existing module it duplicates:** none. It is a one-function change, and ten callers' hand-patching of `VINTAGES` becomes redundant but stays harmless: each patches it to `<their cache>/vintages`, which is now what the derivation gives.
- **Readers:** `holder_restatement` and `scripts/restated_trials.py` read the root series' ledgers, which do not move. No production code reads a subfolder store's ledger, so nothing loses history it reads.

**Agreement:**
- The literature, the own-store measurement and the simulation agree on the mechanism and the fix. A ledger shared across files by stem misreads about half of all compared rows once two files interleave: 51% in the simulation, against the 137-at-a-switch counts on the live ledgers. Deriving the location from the file removes it entirely, both in the simulation and in the plants.
- They disagree on one point, and it is the station-4 ruling. The simulation starts from empty ledgers, but the live root ledgers already hold the other file's rows. Each live root ledger whose LAST row is a store's row will read one more misread at the next real publish, then be clean. Measured on the live ledgers, read-only, the same day: 2 root ledgers end on a store's row (CHFZAR_FOREX_daily and EURUSD_FOREX_daily, both on an `eodhd-intraday-1m` row), and 0 of the 252 presample-shared ledgers end on a presample block's row. So the fix's transitional cost is at most two misreadings, one in each of those ledgers, once.

## Appendix B — the simulation (seeded; run from the worktree root)

```python
"""F96 / CL-483 simulation: seeded worlds, two files of one stem (a series
in the cache root and a store in a subfolder) published in a random
interleave through the REAL market_data._publish; count misread changes
under the old key (one global folder) and the new (beside the file).
A misread is any row whose change is not what that file's own previous
publish implies: SAME/EXTENDED are the truth here (each file only ever
re-publishes or extends its own bars)."""
import datetime as dt, pathlib, random, sys, tempfile, collections
sys.path.insert(0, '.')
from adaptive_apex.data_vendors import market_data as md
OLD = lambda p: md.VINTAGES / (pathlib.Path(p).stem + ".jsonl")
NEW = md.vintage_path
def text(first, n):
    d0 = dt.date.fromisoformat(first)
    return "date,value\n" + "".join(f"{d0+dt.timedelta(days=i)},{1+i/100:.4f}\n" for i in range(n))
def world(seed, key):
    rnd = random.Random(seed)
    with tempfile.TemporaryDirectory() as d:
        c = pathlib.Path(d); (c / "fx_candles").mkdir()
        md.CACHE, md.VINTAGES = c, c / "vintages"; md.vintage_path = key
        files = {"series": (c / "X_daily.csv", "2000-01-03", 300), "store": (c / "fx_candles" / "X_daily.csv", "2026-07-01", 5)}
        n = {k: v[2] for k, v in files.items()}
        bad = tot = 0
        for _ in range(rnd.randint(4, 30)):
            k = rnd.choice(list(files)); p, first, _ = files[k]
            n[k] += rnd.choice((0, 0, 1))
            md._publish(p, text(first, n[k]), {"symbol": "X", "vendor": k})
            row = md.read_vintages(p)[-1]
            kind = (row.get("change") or {}).get("kind")
            if row.get("previous_digest") is not None:
                tot += 1; bad += kind not in ("SAME", "EXTENDED")
        return bad, tot
for name, key in (("old", OLD), ("new", NEW)):
    for seeds in (range(0, 200), range(1000, 1200)):
        b = t = 0; worlds_bad = 0
        for s in seeds:
            x, y = world(s, key); b += x; t += y; worlds_bad += x > 0
        print(name, f"seeds {seeds.start}-{seeds.stop-1}", "misread", b, "of", t, "compared rows; worlds with a misread", worlds_bad, "of 200")
```
