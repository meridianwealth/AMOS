# CL-390 — pre-registration (session adaptive-apex-oneclick-prod-07, 2026-10-26)

Written and hashed BEFORE any code in `adaptive_apex/governance/gate_report.py`
changed. Pre-fold HEAD: b1557241. The gate is `scripts/mc_cl390_census_key.py`.

## The defect (R4 form: file and quote)

`adaptive_apex/governance/gate_report.py` `stale_site_declarations`:
`p = pathlib.Path(repo, gate) if "/" in gate else pathlib.Path(repo, "scripts", gate)`
reads every slash-less `NON_RECORD_SITES` key as `scripts/<key>`, while `_declared`
(the widened census's reader) reads a root-level file's declarations under its bare
repo-relative name, and treats a bare key as `scripts/` only for a `scripts/mc_*.py`
gate. Two readers of one table, two namespaces.

## Designs compared (every one run on the same seeded worlds)

- **W0** — HEAD's code, loaded by `git show b1557241:adaptive_apex/governance/gate_report.py`.
- **DA** — the narrowest repair: the stale reader alone reads a bare non-`mc_` key at the root.
  A second copy of the rule.
- **D1** — the build: ONE resolver, `declaration_path(key)`, from which BOTH readers derive
  (`_declared(rel)` merges exactly the keys whose resolution is `rel`; the stale reader opens
  `declaration_path(key)`). A bare `mc_*` key keeps its legacy meaning (`scripts/<key>`), any
  other bare key is the repository root, `./<name>` anchors a root file whose name would
  otherwise read as legacy (git's leading-slash anchoring, spelt `./` because a leading `/` is
  a drive root on Windows). A key that names no file the census reads (absolute, `..`, a
  backslash, a `tests/`, `legend/`, `legacy/` or `artifacts/` path, a non-`.py` file) is
  reported by the stale reader, which the census never reads.

## Invariants (all must hold for D1; the verdict names how many checks ran)

- **I1 AGREE** — for every key in every world, the file the stale reader validates is the
  file whose sites `_declared` credits from that key. Metric: disagreeing keys / keys.
  D1 = 0 on every world.
- **I2 EXPRESSIBLE** — every tracked source with an undeclared record site can be quieted
  by SOME key that both quiets `record_writers` and is not stale. Metric: inexpressible
  sources / flagged sources. D1 = 0.
- **I3 LEGACY** — the pinned behaviours hold: a bare `mc_` key covers `scripts/mc_*` only; a
  repo-relative key covers its file; a missing bare `mc_` gate reads "the gate is gone".
- **I4 NO-OP ON THE LIVE TABLE** — on the real tree, `record_writers`, `in_place_writers`,
  `redirect_records` and `stale_site_declarations` return identical lists under W0 and D1.
- **I5 CL-390 PLANT** — the logged world (a root `conftest.py` site declared under
  `conftest.py`): W0 reads it stale ("the gate is gone"), D1 reads it quiet and not stale.
- **I6 TWIN** — the same site in `scripts/mc_x.py` declared bare: quiet and not stale under
  both W0 and D1 (the twin differs from the plant only in the file's folder).
- **I7 DETERMINISM** — the same seed twice gives identical results.

Expected, stated now: W0 fails I1 and I2 on every world carrying a root writer; DA passes I5
and fails I1 on a world carrying a root `mc_*` file (the bare key means two files) and on an
out-of-census key. If D1 fails any invariant the fix is redesigned or dropped, never the
invariant.

## Seeds

Fixed: 20261026 and 7. Fresh: 1026, run once and recorded. 2,000 worlds per seed.

## Amendment 1 — 2026-10-26, after a 50-world trial run and BEFORE the recorded runs

I1 as first written judged a KEY ("refused exactly when it suppresses nothing"). Running it
read 2 of 174 D1 keys as disagreeing, both in worlds where two same-named files in different
folders put two sites under one bare key: one site real, one stale. `stale_site_declarations`
refuses per SITE, so such a key both suppresses and is (correctly) refused for its other site;
the key-level oracle was false, not D1. **I1's unit is now the (key, site) pair:** the pair is
refused exactly when removing that one site from that key leaves every source's coverage
unchanged. A key whose path is gone or unreadable refuses every site it carries. Nothing else
changes; the threshold stays 0.
