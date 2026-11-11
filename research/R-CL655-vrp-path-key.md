# R-CL655 — the variance-risk-premium path cache is keyed on the series it was computed from

Session A9, worktree wt-A9, 2026-11-11. Cluster F158-VRP-PATH-CACHE-KEY, one row, CL-655 (logged by A3 from
the F125 / CL-486 build, ledger addendum 1146). Sections 1 to 7 were fixed and committed before the gate
`scripts/mc_cl655_vrp_path_key.py` first ran.

## 1. Route (R4), the claim with its file and quote

**The claim.** `scripts/run_specifications.py` `_vrp_path`:
`key = (s[0][0], s[-1][0], len(s), p.get("vix", "vix"))`. The cached value is the realised-variance path of
THIS instrument's prices minus the previous day's VIX. The key carries the series' span and the VIX column's
name, and nothing that depends on either one's values.

- **Step 1 (our cached data).** Measured on this tree (section 8 A). SPUS.US and HLAL.US daily, cut to their
  common window 2019-12-18 to 2026-11-10, have **1,733 bars each on identical dates**. Their keys are
  equal, so the second instrument is served the first one's path.
- **Step 2 (the docstring).** The docstring defines VRP_t from "THIS instrument" and says nothing about the
  cache, so the claim survives.
- **Step 3 (provenance and its scope).** The row is A3's, and it says "latent on today's three VRP indices".
  That is true of the FULL series, whose spans differ (1,733 / 1,842 / 3,707 daily bars). It is NOT true of
  any two of the indices cut to a common window: SPUS and HLAL trade one calendar.
- **Step 4 (who consumes it).** `r_vrp_timing`, once per bar, through `single_returns`,
  `loop_background`'s judge walk, `t0_parity`, `station_doors`, `rule_bench`, `presample_rejudge`,
  `family_convention` and `counterfactual_cost_rejudge`. Every one passes the whole list, and `s` is the
  same object for every bar of one walk.
- **Step 5 (the store of what happened).** `data/loop_state/bg_parked.jsonl` holds 7 `vrp_timing` rows,
  all parked (`VARIANT_CAP`). `bg_failures.jsonl`, `bg_passes.jsonl` and `data/trials/kc4_pool.jsonl` hold
  **0**. No `vrp_timing` cell has ever been judged, so no recorded decision stands on a wrong path. The row's
  harm is LATENT, as the row says. The exposure is the next sweep that judges two indices whose windows
  coincide.
- **Step 6 (the ledger).** Addendum 1146's LEFTOVERS: "latent in the creation loop and immune in the forward
  since this fold". The forward is immune because `register_aux` clears the cache before every replay. The
  sweep registers the VIX once per sweep and then judges every cell, so the creation loop is NOT immune.

The step that answered is step 1: the collision exists on our own stores.

## 2. Differential

1. **The key omits the series' identity.** Two different series of one span share a cached path. Step 1
   measures this directly.
2. **The key omits the VIX's identity.** The value also depends on the VIX column's CONTENT. Two things
   change that content: `register_aux`, which clears the cache, and `load_aux` renewing the store from files
   (F14 / CL-10), which does not. A renewal drops every registered series, the VIX included, and the cache
   would go on serving a path built from a VIX the store no longer holds.

Both are true and the same mechanism closes both. The VIX half is reachable only if an aux file changes
between registration and a read in one process. The creation loop writes `data/aux` at sweep start, before it
registers. A tester process can still see the loop's write land mid-replay, and `t0_parity.with_inputs`
already detects a dropped input in that one path (addendum 1146). The fault row names only (1). (2) is the
same defect: a cache whose key does not name all of its inputs.

**A third candidate, rejected: "the cache should not exist".** Measured (section 8 B): one path build takes
0.113 s on 1,733 bars, because `_aux_before` sorts the VIX's keys once per bar. Uncached, one walk calls it
on every bar, which is about 167 s per config. The cache stays.

## 3. Gap (R3)

**What is missing.** A cache entry tied to the series OBJECT and the VIX OBJECT it was computed from.
**What the system does today without it.** It can serve one index's realised variance to another whenever
their windows coincide, and a path built from a VIX the store no longer holds. Both are silent.

**What the mechanism does that the check does not require.**
- The VIX half (candidate 2), which the row does not name.
- A bound on the cache. It grew by one path per span for the life of a standing loop, and now keeps
  `VRP_CACHE_SERIES` series.
- One helper shared with `_ema`, so the CL-297 identity rule lives in one place and not two copies.

## 4. Classification

No HALT class applies:
- no money, venue order, universe or compliance;
- no §51 or §46.3 amendment;
- no append-only rewrite and no external send;
- no new number in a decision path. `VRP_CACHE_SERIES` sizes a cache. A miss recomputes the same value, so
  the number decides nothing.

No settled ruling is touched. The family's admission, its scope (CL-23) and its grid are unchanged.

## 5. Pre-mortem

Suppose the fix has failed a month from now. The likely reasons:
1. **A caller rewrites an interior bar of a cached list in place.** Identity, length and endpoints do not see
   it. This is CL-297's stated limit, inherited deliberately: no caller in the tree mutates a list in place,
   and a per-call digest costs O(n) on every bar (section 7, D2).
2. **A caller mutates the VIX dict in place.** `register_aux` stores `dict(series)`, a copy, and
   `load_aux` builds new dicts. A test fixture that edits `rs._AUX["vix"][d]` directly would not be seen.
   Stated as a limit.
3. **Moving `_ema` onto the shared helper changes its behaviour.** CL-297's own tests in
   `tests/test_f67_rule_fidelity.py` and the gates that clear `rs._ema.__defaults__[0]` must still pass. The
   default stays a dict, keyed by `id(s)`.
4. **A gate that clears `rs._VRP_CACHE` breaks.** It stays a module dict with `.clear()`.

## 6. Research, graded

**Memoization is correct only when the key covers everything the value depends on (A).**
- Michie 1968, "'Memo' functions and machine learning", *Nature* 218, 19-22. A memo function returns the
  stored value for an argument it has seen, and that is sound only for a function of its arguments alone.
  `_vrp_path` is a function of the prices and the VIX, and its key carries neither. *Grade A.*
- Acar, Blelloch & Harper 2003, "Selective memoization", *POPL '03*, 14-25. The memo key must be exactly
  the data the result depends on. A key with less is unsound, and a key with more only loses reuse.
  *Grade A (peer-reviewed; the paper's dependence-tracking result is replicated in their later
  self-adjusting computation work).*
- The Python Language Reference, built-in `id()`: *"Two objects with non-overlapping lifetimes may have the
  same id() value."* A key on `id()` alone is unsound, which is why the entry holds the object (CL-297).
  *Grade A (the language's own specification).*

**Against: a cheap key that is not the content (A).**
- Feldman 1979, "Make — a program for maintaining computer programs", *Software: Practice and Experience*
  9(4). Make keys staleness on a cheap proxy (modification time), not the content, and accepts unsound cases
  in exchange for speed.
- Mokhov, Mitchell & Peyton Jones 2018, "Build systems à la carte", *PACMPL* 2 (ICFP), article 79. Their
  taxonomy names the trade: a verifying trace keyed on CONTENT hashes is sound and costs a hash per check, and
  a cheaper key is sound only where its proxy cannot coincide for different content.

Both argue that a proxy key can be right. They also say when: only where the proxy cannot coincide. A span
can coincide (section 8 A). Object identity, with the object held alive, cannot coincide for two live
objects. So the literature condemns the span key and admits the identity key, with one named limit: an
in-place mutation (section 5).

**Against: drop the cache (A).** Knuth 1974, *Structured Programming with go to Statements*, Computing
Surveys 6(4): premature optimisation breeds exactly this bug. Refuted for this code by measurement in
section 2: uncached is about 167 s per config.

No B or C source bears on this, because it is a correctness property of a key and not a market claim.

| Grade | Source | Leg | Direction |
|---|---|---|---|
| A | Michie 1968; Acar, Blelloch & Harper 2003 | literature | for: the key must cover the inputs |
| A | Python Language Reference, `id()` | literature | for: identity only with the object held |
| A | Feldman 1979; Mokhov, Mitchell & Peyton Jones 2018 | literature | against content keys, and naming when a proxy is sound |
| A | Knuth 1974 | literature | against: drop the cache, refuted by section 2's measurement |
| D | section 8 A-C | own measurement | the span collides on SPUS and HLAL |
| E | section 7 | experiment | the four designs on the planted scenarios |

## 7. Pre-registration (fixed before the first run)

**Designs**, each run through `r_vrp_timing` on the same worlds:
- **D0**, the span key at HEAD, kept as a frozen replica inside the gate.
- **D1**, identity: the entry holds the series and the VIX dict and is served only to the same two objects,
  with the series' length and endpoints unchanged. This is CL-297's rule.
- **D2**, a content key: `tuple(s)` plus the identity of the VIX dict, rebuilt on every call.
- **No cache**, the reference.

**Scenarios** (the research's cases and ours):
- S1, two instruments with one span and different prices (step 1's shape);
- S2, id reuse: a series freed and a new one of the same length allocated in turn;
- S3, the VIX replaced through `register_aux`;
- S4, the VIX replaced by a store renewal, with no `register_aux`;
- S5, a growing prefix (the forward's shape);
- S6, an append to the same list object;
- S7, an equal-content fresh list;
- S8, an interior bar of a cached list rewritten in place (the stated limit).

**Invariants**:
- **I1:** under the shipped `_vrp_path`, every position on S1 to S7 equals the no-cache reference, across
  `WORLDS` seeded worlds.
- **I2:** the D0 replica serves at least one wrong value on S1 and on S4 in at least 95% of worlds. The
  plant must be able to fire.
- **I3:** cost. The shipped design's walk is no slower than 1.10x D0's on S7's shape. D2's per-config
  overhead is reported.
- **I4:** the cache never holds more than `VRP_CACHE_SERIES` series.
- **I5:** `_ema` under the shared helper equals its no-cache reference on CL-297's id-reuse shape, and a
  same-object call is still a hit.
- **I6:** determinism. Two runs give one digest.

**Decision rule, fixed now.** Adopt the cheapest design that is exact on S1 to S7. Among exact designs,
prefer one that is also exact on S8 only if its added per-config cost is under 10% of D1's whole walk. A
design that cannot be shown exact on S1 to S7 is dropped.

**Plants**, each through the one `_vrp_path` path:
- `span_key` (D0 restored): I1 must be RED;
- `no_vix_identity` (the series held, the VIX not): I1 must be RED on S4;
- `unbounded` (the bound removed): I4 must be RED.

**Twin:** `healthy`, the shipped code, GREEN.

**Seeds:** fixed 20261111 and 655, plus the run day as the fresh seed.
