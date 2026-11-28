# R-CL390 — what a census declaration key names

*Session adaptive-apex-oneclick-prod-07, 2026-10-26. Cluster F66
`ARTIFACT-RECORDS-UNGUARDED`, row CL-390. Gate `scripts/mc_cl390_census_key.py`,
pre-registration `artifacts/mc_cl390_census_key/preregistration.md` (sha1 beside
it, one dated amendment).*

## §1 The gap (R3), and the defect claim with its file and quote (R4)

**Missing:** one reading of a `NON_RECORD_SITES` key. **What the system does
without it:** two readers of the same table give a slash-less key two meanings.

- `adaptive_apex/governance/gate_report.py` `stale_site_declarations` (HEAD
  b1557241): *"`p = pathlib.Path(repo, gate) if "/" in gate else
  pathlib.Path(repo, "scripts", gate)`"*. Every bare key is read as `scripts/<key>`.
- the same file, `_declared`: *"`d = dict(NON_RECORD_SITES.get(rel, {}))`"*, and
  the bare name is merged only *"`if rel == f"scripts/{name}" and
  name.startswith("mc_")`"*. A root file's key is its bare name.

So the only key that quiets a root-level writer reads to the stale check as
*"the gate is gone"*. That was measured by prod-18 on `conftest.py` (addendum
879), who had to move the sites into a module to get past it.

**Routing (R4), stopped at step 2.** The stale reader's own docstring says it
refuses *"a declaration that suppresses nothing"*. A root key that suppresses
something but is refused contradicts that claim. So does its converse: a bare
non-`mc_` key that suppresses nothing (`_declared` never reads it) but passes
because a `scripts/` file of that name exists. **Contradiction between two
owners (clause a): the contradiction is the finding.**

**Station 1, re-measured 2026-10-26 on the live table:** 66 keys, 23 bare, every
bare key an `mc_*` gate present under `scripts/`. No bare non-`mc_` key, no
root/`scripts/` name collision among the 14 tracked root sources, and an empty
stale list. **The defect is latent today:** no live key is misread. It bites the
first time a root writer is declared, which is the CL-390 instance.

## §2 Sources, graded

| Grade | Source | What it says (quoted from source) | What it shapes here |
|---|---|---|---|
| A | Yin, Ma, Xu, Zhou, Pasupathy & Bairavasundaram, *An Empirical Study on Configuration Errors in Commercial and Open Source Systems*, SOSP 2011 (PDF extracted with pypdf) | Finding 3.1: "38.1%-53.7% of parameter misconfigurations are caused by illegal parameters that clearly violate some format or semantic rules defined by the system, and can be potentially detected by checkers"; Finding 3.2: "46.3%-61.9% of the parameter misconfigurations have perfectly legal parameters but do not deliver the functionality intended by users"; and value inconsistency is "calling for an inconsistency checker or a better configuration design" | CL-390 is Finding 3.2's case: `conftest.py` is a legal key that delivers the wrong function. The finding argues for fixing the DESIGN (one meaning per key) over adding another checker, and for refusing a key that cannot mean a census file (Finding 3.1) |
| A | git, *gitignore(5)*, PATTERN FORMAT (the normative documentation of the reference implementation) | "If there is a separator at the beginning or middle (or both) of the pattern, then the pattern is relative to the directory level of the particular .gitignore file itself. Otherwise the pattern may also match at any level"; "one can prepend the pattern with a slash, i.e. /hello.*; the pattern now matches hello.txt, hello.c but not a/hello.java" | the precedent for a slash-less key being ambiguous, and for a root ANCHOR resolving it. Here it is spelt `./`, because `pathlib` reads a leading `/` as the drive root on Windows |
| A | OASIS, *SARIF v2.1.0* (errata 01, 2023), `artifactLocation` | a top-level relative `uri` "SHOULD contain a property named uriBaseId", which names the base the relative reference resolves against | a relative location is only meaningful with ONE named base. The resolver gives each spelling exactly one base: the repository root, or `scripts/` for the legacy bare `mc_` form |
| A | Hu, Wang, Rubin & Pradel, *An Empirical Study of Suppressed Static Analysis Warnings*, FSE 2025 (quoted from the PDF in R-F66b §3) | "50.8% of all suppressions do not affect any warning" | the reason stale declarations are refused. It extends to a key that names no file the census reads (`tests/`, absolute, `..`): such a key suppresses nothing, so it is refused, whereas HEAD passed it |
| B | Liargkovas, Panourgia & Spinellis, *Quieting the Static: A Study of Static Analysis Alert Suppressions*, arXiv 2311.07482 (2023; a preprint, not peer reviewed; the authors sell nothing) | studies "warning-suppressing configurations and source code annotations"; "A significant number of suppressions introduce technical debt"; calls for "better code annotation" | **argues the other way:** suppress AT the site, by an in-source annotation, and the key namespace disappears. Not adopted, see §3 |

## §3 Designs, and why D1

| Design | What it does | Measured (2,000 worlds a seed, seeds 20261026 / 7 / fresh 1026) |
|---|---|---|
| W0 | HEAD | RED. I1, I2 and I5 fail: 2,071 of 7,426 and 1,989 of 7,208 (key, site) pairs disagree (about 28%), 1,726 of 6,084 and 1,706 of 5,959 flagged sources are inexpressible, and the CL-390 plant reads stale |
| DA | repair the stale line alone (a bare non-`mc_` key is read at the root) | RED. I1 and I2 fail: 1,282 of 7,426 and 1,196 of 7,208 pairs disagree (about 17%), and 872 and 883 sources are inexpressible. It fixes the plant, but it is a second copy of the rule: a root `mc_*` file stays inexpressible, and an out-of-census key passes |
| **D1** | ONE resolver, `declaration_path`. `_declared` merges exactly the keys that resolve to `rel`, and the stale reader opens what the key resolves to | GREEN. 0 of 7,426 / 7,208 / 7,288 pairs disagree, and 0 of about 6,000 sources are inexpressible on each seed; I3 and I5–I7 hold. I4: on the live tree all four census readers return identical lists under W0 and D1 (220 record writers, 124 in-place, 2 redirect, 0 stale), so the build is a measured no-op today |
| in-source annotation (the B source) | delete the table and mark each site in its own file | not built. It re-opens a settled design (R-F66b, ratified 2026-10-12 under addendum 688: sites keyed by text in one table, with stale refusal). It also rewrites 66 keys' sources across other clusters' files. Hu et al. (A) measured that in-source suppressions go stale at 50.8%, and the table's stale check is what catches that here |

**What D1 does that the check does not require (R3):** it refuses keys that
name no census file, it gives a root `mc_*` file a spelling, and it makes the
two readers agree **by construction** rather than by a second copy of the
rule. The narrowest fix that turns prod-18's red green is DA, and DA was
measured RED.

## §4 Break test

The pre-registered checks, with what each found:

- **Reused holdout:** none. The worlds are generated per seed, and the fresh
  seed was run once.
- **Hindsight labels:** the oracle is behavioural. It removes one site, then
  asks whether coverage changed, and that judges every design alike.
- **Small N per cell:** 2,000 worlds a seed, 3 to 7 sources each, every
  spelling and folder drawn.
- **Uncounted trials:** every run is recorded under the gate's folder, the
  50- and 200-world trials included (§5).
- **Cost differences:** none. This is governance tooling.
- **A settled ruling re-opened:** none. CL-303's bare `mc_` reading and
  R-F66b's table both stand, pinned by their tests, which still pass.
- **A duplicate module:** none. The resolver lives in the census's own module
  and replaces the duplicated rule rather than adding one.

**A check of the gate was false, and running it found that (amendment 1).**
The first I1 judged whole keys. Two same-named files in different folders put
one real site and one stale site under one bare key, so D1 correctly refused a
key that also suppressed something, and the oracle scored that as a
disagreement: 2 of 174 in a 50-world trial. The stale reader refuses per site,
so I1's unit became the (key, site) pair. The amendment was recorded before
the recorded runs.

## §5 Records

`artifacts/mc_cl390_census_key/` holds `gate_seed20261026.json`,
`gate_seed7.json`, `gate_seed1026.json`, four plant records (W0 and DA on both
fixed seeds, each RED) and `live.json`. Trial figures before amendment 1, on 50
worlds: D1 2/174, W0 46/174, DA 25/174 disagreeing. After it, on 200 worlds:
D1 0/741, W0 208/741, DA 133/741, with inexpressible sources at 0, 165 and 91
of about 615.

**Agreement:** the three legs agree. The code shows two readers with two
namespaces. The record shows prod-18 driven to restructure `conftest.py`. The
literature (Yin et al., A) puts legal-but-wrong configuration at about half of
parameter errors, a design defect that a checker does not catch, and git and
SARIF both resolve the ambiguity with ONE named base. The measured simulation
separates the one-resolver design from the narrow patch. The B source argues
for annotations instead; that is a design the estate has ruled against, and
the A evidence on stale suppressions supports the ruling.

## §6 Limits

- Untracked files: the stale reader checks existence on disk, while the census
  reads tracked files only. A key for an untracked file passes the stale check
  and suppresses nothing until the file is committed. Left as is: CL-156's
  hermeticity rule keeps working files out of the census. `LIMIT`
- The site key is the line's text, so two identical sites share one
  declaration (R-F66b §7, unchanged). `LIMIT`
