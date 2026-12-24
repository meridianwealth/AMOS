# R-F288: the decision configuration validated against its declared shape (F288-CONFIG-KEYS-UNCONSUMED: CL-1233, CL-1325)

Session A7, worktree wt-A7, 2026-12-24. Hand: F288-CONFIG-KEYS-UNCONSUMED, dispatched from batch
B-2026-12-24a (Hussain, 2026-12-24: *"so lets tell the dispatcher group B is done and have a batch
of 33 approved?"*). Both rows: owner eng, `Needs a ruling: no` (CL-1325: *"a ruling only if it is
made to decide a verdict or block a release, since its threshold is a governance figure"*).
Researched at 7a37fef22, built on 28a828278 after `tools/worktree.py sync`; the build landed at f322a558 before this pre-registration (the gate imports the module it gates, CL-533). `fix_loop.py take`
refuses both rows (*"not a live row in the queue"*: door rows), so this note carries the drill's
sections.

## 1. Route (R4)

**CL-1233, the claim with its file and quote.** `adaptive_apex/config.py` `get_economics_config`
returns `"enabled": bool(resolve_value(cfg, "gates.economics.enabled"))` and
`"require_long_direction": bool(...)`; `adaptive_apex/runtime/pipeline.py` builds
`EconomicsEngine(min_net_edge_bps=..., min_edge_to_cost=..., min_confidence=...,
edge_realization_haircut=..., use_realistic_edge_gate=...)` and passes neither;
`adaptive_apex/runtime/economics.py` `evaluate` opens `if alpha.direction != "long": return ...
reason="NO_LONG_DIRECTION"`. **Answered at step 4 (who consumes the value):** nobody. Step 2 (the
docstrings) is silent on both keys; clause (b), silence is the claim surviving. Re-measured on this
tree (section 4).

**CL-1325, the claim with its file and quote.** `adaptive_apex/runtime/config_resolution.py`
versions 25 keys and checks none: `resolve_value` *"Returns the file's raw value where the key is
present, the table's default where it is not. **Coercion stays in `config.py`**"*. `load_yaml` is
`yaml.safe_load` with no check. **Answered at step 4:** an undeclared key has no consumer and no
refusal; `_spec` raises `ConfigKeyUnknown` only for a key a GETTER asks for, never for a key the
FILE carries. Clause (a) does not apply (one owner); the absence is the finding.

## 2. Check what exists (S3)

`tools/capability_inventory.py --check`: 'config schema' and 'config validat' no module; 'strict
bool' no module; 'shadow' (authority, batch_close, earned_authority, environment, rollback_drill,
safe_commit: none validates configuration); 'unknown key' finds `scripts/mc_cost_schedule_config.py`
(the cost-schedule file's own gate, a different file) and `scripts/mc_f107_code_identity.py` (run
identity); 'resolve_value' and 'CONFIG_KEYS' find `config.py` and `config_resolution.py`, flagged
SELF-DECLARED PLACEHOLDER only on the word `placeholder_notional_usd` (read: not a seam). Precedent
in the same constructor: `pipeline.py` already REFUSES an empty `required_fields` (*"Refusing to run
a field check that checks nothing"*). The seam is `RuntimePipeline.__init__` right after
`load_yaml`: `LiveBot`, `PaperBot`, replay and the harnesses all build a pipeline, `LiveBot` on the
default `config/system.yaml` (`live_bot.py:150`).

## 3. Differential

* **G1: two keys were never wired (unbuilt intent).** Explains CL-1233's two keys. Predicts no
  other unread key.
* **G2: the configuration surface has no declared contract.** Nothing ties a key to a type or a
  reader, so any key can be dead, misspelt or mistyped silently; CL-1233 is one instance. Predicts
  MORE unread keys of the same class.
* **G3: the `bool()` coercion is the defect.** The row's own measurement rejects it as the harm
  (every other boolean fails toward the conservative side).

**What separates them: the count of unread leaves.** Measured 7, not 2 (section 4): the five
`gates.execution_quality` keys are unread too, and `STRATEGY_HISTORY.md` recorded them *"never
actually read by any code"* when the EQS gate left `Kernel`, and nothing stopped them staying. G1
explains 2 of 7; **G2 chosen**, with CL-1233 as its instance and G3's coercion as one of the
violations the contract refuses.

## 4. Gap (R3), and the measurement on our stores

**Missing:** a declared shape of the decision configuration: which keys may appear, of what kind,
and which code reads each. **What the system does today in its absence:** loads any file; a typo is
ignored and the default runs; `"false"` reads True; a key read by nothing (`gates.economics.enabled:
false`) changes the configuration version and nothing else.

**Measured on this tree** (`scripts/measure_f288_config_keys.py`, read-only, output
`research/data/R-F288/measured.txt`; derived from data: `config/system.yaml` and 2,207 code files
under adaptive_apex/, scripts/, tools/): 52 leaves; **7 carried by no code file**:
`gates.execution_quality.{eqs_trade_min, eqs_market_min, spread_bps_hard_block, spread_bps_soft,
spread_bps_soft2}`, `gates.economics.require_long_direction`, `ibkr.gateway_install_path`; plus
`gates.economics.enabled`, whose name matches 27 files (the kill switch, `cfg["live"]`) and none of
which reads `econ_cfg["enabled"]` (read by hand). `ibkr.gateway_install_path` is DOCUMENTARY by
design (X04 CP-INSTALL: recorded for a person). Code reads keys the file does NOT carry:
`kraken.api_key`, `kraken.api_secret`, `kraken.timeout_s`, `kraken.verify_tls`,
`<venue>.account_label`, the top-level `costs` block (`KeySpec` fallback): a schema that did not
declare them would refuse a legal config.

**What the mechanism does that the check does not require:** the check asks about two keys; the
mechanism declares all 61 leaves the file carries or the code reads, refuses typos, wrong kinds and
moved inert values for every one of them, ties each READ leaf to a reader file that a test reads
for the key's name, fails a test the day someone wires an INERT key without declaring it READ, and
prints a census of every on/off switch.

## 5. Classification

Engineering. No money, venue order, universe or compliance change; no §51/§46.3 amendment; no
append-only rewrite; no external send; **no new number**: the validator checks kinds only, and the
two INERT economics keys are pinned at the value the code already implements (True), the five
execution_quality keys at the file's own values. Wiring `enabled: false` to switch the gate off
(S10) or `require_long_direction: false` to admit a short direction (S13, Sharia screening) WOULD
be governance and compliance acts; neither is built. Refusing a malformed config at pipeline
construction decides no verdict and blocks no release (the shipped file validates clean, pinned by
a test), so CL-1325's ruling condition is not met. Stated for the assistant, not raised.

## 6. Pre-mortem

Assume it failed in a month. (1) **A new key lands in `system.yaml` without a schema row** and every
loop refuses at start. Covered: `test_the_shipped_system_yaml_validates_clean` fails at commit and
in the release gate, and a release freezes code and config from one commit, so the Tang 2015 mode
(old code reading a new config) cannot arise inside one release. (2) **A reader is renamed** and the
schema's reader claim goes stale: `test_every_read_leaf_names_a_reader_that_carries_its_name`.
(3) **Someone wires `eqs_trade_min`** and the pin silently blocks every tuning:
`test_no_code_reads_an_inert_or_documentary_leaf` fails first. (4) **The other `config/` files**
stay unvalidated: stated scope, not hidden. (5) **A name-match reader** (the test reads a quoted
name, not a data flow) could pass on a file that mentions the key without acting on it: a
necessary check, not a proof; each reader was chosen by reading the file.

## 7. Research, graded

Research leg (subagent, full texts; Fowler and RFC 9413 read through verbatim extracts only).
**Nothing clears A**: the three Xu papers are peer-reviewed from one group with overlapping
authors and unreplicated; Tang is a single-company self-report. Graded E unless said.

| Source | Grade | Finding (scope) |
|---|---|---|
| Xu et al., *Early Detection of Configuration Errors to Reduce Failure Damage*, OSDI 2016, https://files.usenix.org/s3fs-public/cdn/osdi16-xu.pdf | E | §1.3: *"many (14.0%–93.2%) … do not have any special code for checking the correctness of their settings"*; startup checking caught 75+% of latent errors, false alarms on 3 parameters (§4.6). 182 reliability parameters, six server systems |
| Xu et al., *Do Not Blame Users for Misconfigurations*, SOSP 2013, https://cseweb.ucsd.edu/~tixu/papers/sosp13.pdf | E | Silent coercion: *"Squid silently treats any boolean parameter as 'off' as long as it is not set to 'on', even if its value is 'yes'"* (§3.2); 378 silent violations and 221 silent ignorance of 743 bad reactions (Table 5); typed tables had fewer vulnerabilities (§5.2). Seven server systems, injected errors |
| Xu et al., *Hey, You Have Given Me Too Many Knobs!*, FSE 2015, https://cseweb.ucsd.edu/~tixu/papers/fse15.pdf | E | Up to 54.1% of parameters rarely set; advises *"Hide or remove"*; removal *"a probably more fundamental direction"* than detection (§7). **Argues the other way.** Scope: knobs users rarely set, not knobs code never reads |
| Tang et al., *Holistic Configuration Management at Facebook*, SOSP 2015, https://sigops.org/s/conferences/sosp/2015/current/2015-Monterey/printable/008-tang.pdf | E (Facebook sells no such tool) | 42% of high-impact config incidents *"obvious"* (typos, out-of-bound values), 36% subtle, 22% valid changes exposing code bugs (§6.4): a schema reaches the first class only. An incident where *"the old client code cannot read the new config schema"*. **Argues the other way** on strict refusal when code and config deploy apart |
| SEC Release 34-70694 (Knight Capital), 2013, https://www.sec.gov/litigation/admin/2013/34-70694.pdf | C | ¶13: the new code *"repurposed a flag that was formerly used to activate the Power Peg code"*. One incident; no schema check discussed |
| RFC 9413, Thomson & Schinazi, 2023 | C | §4.2: *"Tolerating unexpected input instead conceals problems"*. Protocols between parties |
| Fowler, *TolerantReader* (Thoughtworks sells consulting) | C | *"be as tolerant as possible when reading data from a service"*. **Argues the other way.** Service payloads between teams, not one owner's local file |

**Graded leg: none read in full**

The two sources that could carry an A (peer-reviewed, and the study the Xu papers extend) went
unread; asked for through amos-assistant per the 2026-12-22 rule, and no claim below rests on them:

| Grade | Source | Status |
|---|---|---|
| A | Yin, Ma, Xu, Rouf, Han, Pasupathy, *An Empirical Study on Configuration Errors in Commercial and Open Source Systems*, SOSP 2011, pp. 159-172 | NOT USED: full text not read (candidate A, unconfirmed) |
| A | Xu & Zhou, *Systems Approaches to Tackling Configuration Errors: A Survey*, ACM Computing Surveys 47(4), 2015 | NOT USED: full text not read (candidate A, unconfirmed) |

HADOOP-2081 (a second-hand pointer from OSDI 2016 ref [13]): NOT USED.

**Decided on:** nothing is A, so nothing is decided on the literature alone. **B/E shapes:** check at
startup (OSDI 2016), refuse silent coercion (SOSP 2013), and expect a schema to reach only the
obvious class (Tang). **The counter-arguments, each answered by scope:** FSE 2015 (remove, do not
detect) is half-taken: the INERT pin makes each dead key visible and refuses its use, and removal is
left as the named route; Tang's code/config skew does not arise within one frozen release;
Fowler/RFC 9413 concern parties that deploy apart, not this file.

## 8. Reconciliation

Code (what runs): 7 unread leaves, `bool()` coercion, no file check. Vault (what was ruled): the
register asks *"Either wire them with strict types or remove them from the table and the file"*;
X04 records `gateway_install_path` for people. Research: startup checks and strict types (E).
**Where they disagree, and why:** `STRATEGY_HISTORY.md` recorded the execution_quality block unread
and the file kept it (an unbuilt intent: the record named the defect, nothing acted). The register
offers wire-or-remove; wiring the two economics keys to their FALSE meanings is a governance and
compliance act, so the reconciled build is wire-with-strict-types at the implemented value, with
removal left open. No assumption the literature overturns.

## 9. Pre-registration (committed with its gate, before the gate is run)

**Simulation leg:** scripts/mc_f288_config_schema.py

Gate `scripts/mc_f288_config_schema.py`; its `R24` literal governs. Seeds 288 and the run day; 400
mutations per class; about 40 pipeline constructions per seed. G1 refusal rate == 1.0 in each RED
class (TYPO, WRONG_TYPE, INERT, ADDED), a violation naming the mutated path with the expected kind;
G2 false-refusal == 0.0 in each HEALTHY class (H_VALUE, H_DELETE, H_SAME); G3 the pipeline raises
`ConfigInvalid` exactly when `validate` is non-empty. Plants: `--plant-coercing` must breach G1
(WRONG_TYPE), `--plant-tolerant` must breach G1 (TYPO, ADDED). Disclosed: a mechanics smoke ran
before this commit on seed 1 at 10 per class (every class 1.0, G3 true); neither pre-registered
seed was run.

**Agreement:** before the run, the legs AGREE the contract is absent (code: no check; vault: the row
names it; research: startup validation is the measured practice, at E) and DISAGREE on remedy
(FSE 2015: remove; Tang: validate but beware skew); the build takes validation with an INERT pin
and leaves removal as the named route.

## 10. Results (session A7, 2026-12-24): GREEN on every pre-registered criterion, both seeds; each RED plant breaches its target and nothing else

Build f322a558, pre-registration 93bc0c93, record `artifacts/R-F288/gate.json`, runs
`research/data/R-F288/gate_runs.txt`.

| Seed | TYPO | WRONG_TYPE | INERT | ADDED | H_VALUE | H_DELETE | H_SAME | G3 (pipeline n) |
|---|---|---|---|---|---|---|---|---|
| 288 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0 disagreements (280) |
| 20261224 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 | 0 disagreements (274) |

400 mutations per class per seed. Plants (both seeds identical): `--plant-coercing` WRONG_TYPE 0.0,
every other class 1.0 (G1 breached); `--plant-tolerant` TYPO 0.0 and ADDED 0.0, every other class
1.0 (G1 breached).

**Deviation from the pre-registration, disclosed:** section 9 said *"about 40 pipeline constructions
per seed"*; the gate's sampling cap is `sample * 7`, so 280 and 274 ran. The criterion (zero
disagreements) is unchanged and a larger sample can only find more; no run was repeated or
selected.

**What the gate does not reach:** a mutation to a VALID but WRONG value of a read key (Tang's 36%
subtle class) passes by design, as H_VALUE shows: the schema checks shape, not meaning.

**Agreement:** the three legs AGREE that the shape check was absent (code, section 1), that 7 of 52
leaves decide nothing (stores, section 4) and that startup validation of kind and key is the
measured practice (research, E); the simulation agrees the built check refuses every malformed
mutation and passes every healthy one. They DISAGREE on removal versus validation (FSE 2015), which
stays the named route for the 7 INERT keys and is not taken here.

## 11. CL-1325's second half: the code-level switch census (added the same day, before the fold)

Found at the fold, not in the build: the register's schema refused CL-1325 settled with a residual
that named no logged row, and the residual I had written (code-level switches) is in the row's own
text (*"nothing records which flags and SHADOW switches are set ... found only by reading the
code"*). The door refused it as a new row (its owner busy), and it belongs to this row anyway, so it
is built here rather than left. **Drill step skipped, named:** step 5, the gap was named from the
row's first clause only.

`adaptive_apex/governance/switch_census.py`: an `ast` scan (reads source, imports nothing) of every
module-level UPPER_CASE assignment to `True`, `False` or an infinite number under adaptive_apex/,
scripts/ and tools/. Defined so a scan finds the whole class rather than a list someone keeps;
measured 2026-12-24 at 93bc0c93: **49 boolean switches and 1 infinite threshold**
(`forward_judge.CUSUM_H`), printed by `scripts/config_census.py`
(`research/data/R-F288/census_shipped.txt`). It does not see a switch held in a dataclass,
function default, attribute or dict, a lower-case name or a computed value (docstring). Tests: a
switch planted in a fixture tree is found and a lower-case, nested or non-boolean one is not; the
tree's census lists the three switches CL-1325 names. No figure or policy moves, so no gate:
**Simulation leg (planted run):** tests/test_f288_config_schema.py (counted with the build's tests).
