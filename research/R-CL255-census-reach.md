# R-CL255 — the in-place census's REACH (F66, last row)

*2026-10-15, session prod-8a (claim prod-f66). Fault CL-255; register row L49
`CR-ARTIFACT-RECORDS`. Built in `adaptive_apex/governance/gate_report.py`
(`record_sites`, `argv_path_lines`, `_write_calls`, `record_writers`,
`redirect_records`, the two frozen backlogs); gate
`scripts/mc_cl255_census_reach.py`; tests `tests/test_cl255_census_reach.py`;
record `artifacts/mc_cl255_census_reach_2026-10-15.json`.*

## 0. The gap, named before the build (R3)

**What is missing.** The standing rule says `artifacts/` is append-only. The
backlog that tracks who may still break it, `gate_report.in_place_writers`,
reads only `scripts/mc_*.py` sources that name the folder, and only by
`_WRITES`'s four line patterns. So three kinds of writer reach a committed
record without ever entering the backlog:

- a writer anywhere else;
- a record path handed in on the command line;
- a gate whose record is its stdout, redirected into the folder by hand.

**What the system does today in its absence.** The nightly
`HC.arch.artifact_records` sees a loss after it happens. The backlog, which
the standing rule is tracked by, never names the writer.

**What this build does that the check does not require.**

- It reaches every directory, and the replacing write forms the line
  patterns cannot see.
- It follows an argv path through assignments to the write call, and lists
  redirect-only gates.
- It resolves a path that provably goes elsewhere, so a fold script citing
  evidence while writing the vault is not a false alarm.
- It keys declarations by repo path, and refuses a stale one.

The old census and its test are unchanged (R3: nothing about the check
changes to suit the build).

## 1. Station 1 — measured on HEAD 9039b3a, then 65a9f23

| Question | Measured | How |
|---|---|---|
| What the old census reads | 176 `mc_*` files naming the folder, 325 sites; 124 counted | `in_place_writers`, `write_sites` |
| Writers outside `mc_*` naming the folder | **67 files, 172 sites**: 35 `scripts/`, 16 `tools/`, 14 `adaptive_apex/`, 2 under `artifacts/` | `write_sites` over every tracked non-test `.py` |
| Replacing forms the line patterns miss, in files naming the folder | `Path.open("w")` 25, `shutil.copy`/`move` 15, `os.replace`/`rename` 9 (append mode 18 — sanctioned, not counted) | line scan minus `write_sites` |
| An `open(` whose path has its own parentheses | the line pattern cannot match it; F70's `--out` write at ad56d74 was one, and its `json.dump` on the next line was the only matched line | read |
| Argv-path write sites, by a SITE-level taint pass | 95 sites in 90 files; **23 in files that never name the folder** | `argv_path_lines` prototype |
| Argv by a FILE-level rule (any out-like option or `sys.argv`) | 56 files, most of them `--write` and `--json` flags, `fold_pending` vault writers, evidence scripts under `artifacts/` | the first draft — refuted, see §4 |
| Redirect-only gates | the row's two (`mc_uu_regime_target`, `mc_uu_shuffle`), plus `mc_cl30_martingale_shape`; a whole-source rule also took `cross_asset_loop.py` and `fold_clusters.py` (paths they READ) | §4 |
| Argv flows the taint pass does not follow, on the real tree | a `parse_args()` result passed straight into a call: **0 files**; one returned from a function: **0 files** | AST scan over files not naming the folder |
| Real in-place writers outside `mc_*` the census now names | `scripts/derive_intraday_spread_profile.py`, `scripts/extract_arch_sections.py`, `scripts/measure_loop_main_stages.py`, `scripts/purge_baseline_nonobservations.py`, and `adaptive_apex/config.py` `write_lock` over the tracked `artifacts/config.lock.json` (no caller today: latent) | §3 sample |

## 2. Rulings — station 4

`tools/rulings_tickets.py`: no open ticket. CL-255 reads "Needs a ruling: no".
R-F66-1..4 (addendum 688) and R-F66b-1..5 (addenda 707, 715) are ratified and
none is reopened. In particular, R-F66b-3's "a `json.dump` to a standard
stream is not a site" stands. That is why the redirect gates are a list of
their own, not sites.

These engineering choices are self-resolved under addendum 477. Each was
break-tested by the gate's planted arm against named alternatives. Under
addendum 718 they stood as built, ~~IN FORCE, AWAITING PRESENTATION~~ — *RATIFIED
by Hussain 2026-10-15, verbatim "all accepted" (addendum 742), as worded below:*

1. **R-CL255-1 (scope)** — every tracked non-test `.py` is read. Out of scope:
   `tests/`, `legend/`, `legacy/`, and sources committed under `artifacts/`.
   Those are records themselves, and the standing rule forbids editing them.
2. **R-CL255-2 (unit and verbs)** — the unit stays the write SITE, keyed by
   line text. A site is any replacing write: `_WRITES`'s four patterns,
   `Path.open` in a replacing mode, the destination of `shutil.copy` /
   `copy2` / `copyfile` / `move` / `os.replace` / `os.rename`, and every
   replacing write call in the syntax tree. Append mode and exclusive create
   cannot replace a record, so neither is a site.
3. **R-CL255-3 (argv)** — in a source that never names the folder, a site
   counts when its PATH argument comes from `sys.argv` or a `parse_args()`
   result. The taint is followed through module-wide assignments, including
   an attribute target. A namespace value written as DATA is not a path.
   Paths through a function's return, or a namespace passed as a parameter,
   are not followed (0 instances on the tree, §1; pinned as limits by a
   test).
4. **R-CL255-4 (elsewhere)** — a site whose path resolves, through every
   assignment to every name in it, to literals and path operations that never
   name the folder is not a site. Anything unresolved still counts: an
   import, a parameter, an object's attribute, any other call. The census
   errs toward counting, as `write_sites` always has.
5. **R-CL255-5 (redirect)** — a gate is a redirect record when all of these
   hold, and the backlog of such gates may only shrink:
   - its MODULE DOCSTRING names a record path under the folder on a line
     with an output verb (output / writes / written / write / `>`);
   - it dumps JSON to stdout;
   - it writes no file at a site;
   - it calls nothing in `gate_report`.
6. **R-CL255-6 (backlog)** — the widened census keeps its own frozen backlog,
   `LEGACY_RECORD_WRITERS` (220 at HEAD 65a9f23 plus this act's files). It is
   shrink-only and pinned in both directions, as `LEGACY_IN_PLACE` is.

## 3. Research — graded sources, read from the source

| Grade | Source | What it says | What it decides here |
|---|---|---|---|
| A | The Open Group, *POSIX.1-2017 Shell Command Language* §2.7.2 Redirecting Output | `>` opens the named file for output, creating it or truncating an existing one | a re-run redirected into the same record replaces it; there is no Python site to see, so the gate itself must be listed (R-CL255-5) |
| A | H. G. Rice, *Classes of recursively enumerable sets and their decision problems*, Trans. AMS 74 (1953) | every non-trivial semantic property of programs is undecidable | no static census is exact; it must choose its error direction and say so — here, toward counting (R-CL255-4) |
| A | B. Livshits & M. Lam, *Finding Security Vulnerabilities in Java Applications with Static Analysis*, USENIX Security 2005 | taint flows from SOURCES to SINKS; precision depends on how far the analysis follows aliases and calls | argv is the source and the write call's path the sink; a module-wide, flow-insensitive taint over-approximates, and calls are the precision limit (R-CL255-3) |
| A | Python Software Foundation, PEP 578 *Python Runtime Audit Hooks* | audit hooks see Python-level opens and are "not a sandbox": child processes and C code are not mediated | the runtime alternative (§5) catches argv paths exactly but only in a process that arms it, and never a shell redirect |
| B (contrary) | A. Bessey et al., *A Few Billion Lines of Code Later: Using Static Analysis to Find Bugs in the Real World*, CACM 53(2), 2010 | in industrial use, a checker with too many false positives is ignored, and trust in the tool is lost | it argues AGAINST counting everything: a backlog test that new fold scripts trip every week would stand RED and stop being read (CL-262's lesson). Hence R-CL255-4, and precision is stated, never assumed |
| A | Hu, Wang, Rubin & Pradel, FSE 2025 (already cited in `stale_site_declarations`) | half of suppressions affect no warning, and a broad one can hide a later warning | declarations stay per line, keyed by text, stale ones refused, now across repo-relative keys too |

**Measured (D), on our own tree:** §1. **Precision on a seeded sample**
(seed 20261015, 25 of the 101 new members), labelled against a rule fixed
before reading:

- **The rule:** TRUE means an undeclared site can write a path under the
  folder on some invocation its source supports, by literal, constant or
  argv.
- **Before R-CL255-4:** 12 TRUE and 13 FALSE, 48%.
- **After R-CL255-4:** all 12 TRUE are still counted, and 3 of the 13 FALSE
  are quiet, the two vault-constant fold scripts and `cost_sensitivity`'s
  `data/health` path. That is 12 of 22, 55%.
- **The 10 FALSE left** all reach their path through a parameter, an
  object's attribute or a call: daemon pid files, the health root, the
  detector's own state, scratch, `fold_pending` scripts writing through a
  `path` parameter, and `gate_report` itself.
- **Not blind:** the labeller wrote the rule. A blind read would firm this
  figure up, and it is stated as a limit.

**Simulated (E-world, the gate):** `scripts/mc_cl255_census_reach.py`, seeds
20261015, 7 and 739539 (plus 4242 fresh), 40 worlds per seed:

- **The build:**
  - counts every one of 13 plant classes in every world: 120 of 120, and 160
    of 160 with the fresh seed;
  - counts none of 11 twin classes.
- **The old census (W0)** catches only its own class, `P_mc_names`. It misses
  every other plant in every world.
- **A_FILE**, the file-level argv rule, raises false alarms on the out-flag
  twin in 85 of 120 worlds.
- **The measured misses**, as expected: the build counts 0 of 120 for a path
  through a function's return and 0 of 120 for a parameter. Through an
  attribute it counts 120 of 120.
- **History:** the build counts `scripts/cost_sensitivity_weekly.py` at
  6868339 (it rewrote the committed 2026-09-19 summary) and
  `scripts/mc_f70_data_acts.py` at ad56d74. W0 counts neither.
- **Live:** the old census lies inside the new one, no declaration is stale,
  and both backlogs equal the tree.

**Agreement:** the legs agree on the mechanism. The literature says a static
census must pick an error direction (Rice) and that over-counting erodes
trust (Bessey). The plants show the build reaches every class the row names
and stays quiet on every twin. The tree shows those classes are real: 96
writers the old census never read, two of them proven by their own history.
They disagree on one point, carried as a limit: precision on real code is
55%, set by paths that come through parameters and calls, which no
intraprocedural pass resolves. The planted worlds, where every path is local,
cannot show that.

## 4. Break-test findings (each found by running, not reading)

1. **The first argv rule was file-level, and it was refuted.** Any out-like
   option or `sys.argv` in a file with a write site: 56 files, mostly `--json`
   and `--write` flags. In the gate, the out-flag twin reads A_FILE true in
   85 of 120 worlds. Replaced by the site-level taint on the path argument
   (R-CL255-3).
2. **Two legs disagreed about which line is the site.** The taint pass
   flagged the `open(` line, while the line pattern (which cannot read
   nested parentheses) flagged the `json.dump` on the next line. F70's
   historical write fell between them, and the history arm read MISSED. Now
   every replacing write call in the syntax tree is a site, with the argv
   verdict on that line, and a `json.dump` into a stream bound to an `open`
   that is not a site is quiet.
3. **The redirect rule first read the whole source.** At 3 of 5 it took two
   gates that READ the paths they name. Moved to the module docstring with an
   output verb before the gate ran, and "record" was struck as a verb ("on
   the record" is prose). A twin pins it.
4. **The first elsewhere pass resolved nothing.** It treated an imported
   `Path` or `os` as unknown, so 0 of 13 sampled false members went quiet.
   Imports of the path modules now resolve.
5. **The second elsewhere pass resolved too much.** It read a parameter named
   `path` as the `os.path` module and called it "elsewhere". Found by the
   test `test_a_path_into_the_folder_or_one_not_resolved_is_counted`. A path
   module now resolves only where the source imports it as one. One more
   live writer appeared (219 to 220), and the backlog was re-frozen.
6. **Attribute taint was lost in a rewrite.** It was restored as an
   over-reach: `cfg.p = a.out` taints `cfg`, measured 0 to 120 of 120.
7. **This act's own gate would have joined both backlogs**, CL-262's
   mechanism again. Its generator holds planted source as string literals.
   The old census's "not in" check was vacuous while the gate was untracked,
   so the rule was checked directly on the source and its 19 sites were
   declared.

## 5. Designs considered

- **W1 — reach only.** Every directory, with the old verbs. It misses
  `Path.open`, copy/replace and nested `open(`, and every argv path in a file
  that never names the folder.
- **W2 — plus verbs.** It still misses every argv plant and every redirect.
- **A_FILE — a file-level argv leg.** Refuted, §4.1.
- **A runtime record fence** (a PEP 578 hook refusing a replacing write onto
  a tracked file under the folder). It catches argv paths exactly, and
  catches nothing a shell redirect does. It acts only in a process that arms
  it, and arming it estate-wide means a start-up hook on every interpreter.
  Armed through `gate_report`'s import, it would turn the 124 tolerated
  legacy writers into failures in the same act. That is an estate-wide
  behaviour change, not a census. **Not built:** the row asks for the
  backlog to see the writers, and the nightly detector already sees the
  loss. Recorded as the stronger enforcement, owed if the backlog fails to
  shrink.
- **BUILD** — what was built: §2.

## 6. What was built

| Where | What |
|---|---|
| `gate_report.record_sites` | the widened site set: line patterns, `_RECORD_VERBS`, and the syntax tree's replacing write calls, less provably-elsewhere ones |
| `gate_report._write_calls` / `argv_path_lines` | the AST pass: per write call, `argv`, `elsewhere` or `maybe` |
| `gate_report.record_writers` / `redirect_records` | the two censuses, over the tracked tree or a given sources map |
| `gate_report.LEGACY_RECORD_WRITERS` (220), `LEGACY_REDIRECT_RECORDS` (2) | the frozen backlogs, measured on HEAD 65a9f23 plus this act's files |
| `gate_report.stale_site_declarations` | reads repo-relative keys and the widened site set |
| `gate_report.NON_RECORD_SITES` | the gate's own 19 literal sites declared |
| `tests/test_cl255_census_reach.py` (40) | each axis' plant and twin, both backlogs both ways, the declaration keys, the measured limits, the history |
| `scripts/mc_cl255_census_reach.py` | the gate, I1–I6; record GREEN |

## 7. LEFTOVERS

- 96 sources the old census never read are now in the backlog; on the sample,
  55% can write under the folder —
  `LIMIT — by design: a backlog of leads that may only shrink, the same
  contract as LEGACY_IN_PLACE; L49 names the migration`
- Precision is capped by paths through parameters, object attributes and
  calls —
  `LIMIT — measured (§3); intraprocedural by choice, a declaration silences a
  read false lead`
- A path returned from a function, or a namespace passed as a parameter, is
  not followed —
  `LIMIT — measured: 0 instances on the tree; pinned by a test so a change is
  deliberate`
- A path built to dodge the literal ("art" + "ifacts") reads elsewhere —
  `LIMIT — adversarial spelling; the nightly detector still sees the loss`
- The two redirect gates (`mc_uu_regime_target.py`, `mc_uu_shuffle.py`) keep
  their hand redirect —
  `LIMIT — another session's gates; listed and shrink-only, migration to
  --record is their owner's`
- `adaptive_apex/config.py` `write_lock` rewrites the tracked
  `artifacts/config.lock.json` and has no caller today —
  `LIMIT — in the backlog; latent, it would be read by the detector the day
  it runs`
- Write-call text inside string literals is counted (this gate declared 19) —
  `LIMIT — by design: the old census counts them too, and R3 keeps that check
  unchanged`
- The commit route does not run this census before a commit lands — `CL-275`
- The runtime record fence (§5) is not built —
  `LIMIT — an estate-wide behaviour change, owed only if the backlog does not
  shrink`
- The precision sample was labelled by the rule's author — `LIMIT — not
  blind; stated as such`
