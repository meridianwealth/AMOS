# R-C1 — the ops executor (MX-04): stage → sign → queued → executing → executed → verified

Filed 2026-09-19, charter UI track, fourth session. Method as ruled (Hussain,
2026-09-18, reaffirmed 2026-09-19): graded research → break-test (lie / die /
drift) → Monte Carlo where a distribution exists → cross-check the scenarios →
implement modular → a prediction written before every harness run → a plant
for every property → then break-test the ruling itself. Rulings are resolved
here where the record settles them and MARKED self-resolved; what is
genuinely Hussain's is surfaced with the default built.

Source grades: **[A]** a ruled record (the embedded `#apex-spec`, charter
laws, a signed CR, ARCH-06, a ledger addendum); **[S1]** read or run in-repo
this session; **[D]** derived from data named in the line.

Inventory first (standing rule): `tools/capability_inventory.py --check
executor|transport|"kill switch"|"order router"|command|runbook|all-flat|
broker` — no executor exists; `daemon_manager.py` is the ONE lifecycle for
standing loops (R-DAEMON); `reporting/receipts.py` is the estate's receipt
authority; `runtime/reconciler.py` is built with no CLI and venue legs
unexercised. Nothing here is built twice.

---

## The gap, named (R3)

**Missing.** The run room stages an envelope and, on the second click, says
*"MX-04 executor unbuilt … nothing EXECUTES it"* and resets to idle
[S1: `ui/apex_v107.html:3788`]. No envelope reaches the inputs ledger; no
process reads the ledger for `object:"command"`; no run store exists; no
`runs` key is emitted; the run history says *"No runs on record … until an
executor exists (MX-04)"* [S1: `ui:3785`]. E1's sound intent — *a command
reaches VERIFIED and files a receipt* — is registered BLOCKED on exactly
this [A: addendum 313/314].

**What the system does today in its absence.** The six operational runs
(daily screen, data pull, backtest sweep, grading, reconcile, export) are
done by hand in PowerShell — the charter's own words: *"replaces manual
PowerShell runs"* [A: `#apex-spec` MX-04]. No envelope, no signature, no
nonce, no expiry, no run record, no receipt.

**What the mechanism does that no check requires** (the R3 test):
- an envelope past its validity fails closed whether or not anyone is
  watching; a nonce seen before is refused; a `[SIM]` envelope never runs;
- VERIFIED is minted only when the runner's own artefact is witnessed
  (exists, written after the run started) AND a receipt is on the MX-07
  chain — a run with exit 0 and no artefact stays EXECUTED, labelled
  unverified, forever;
- an executor that dies mid-run leaves a run in EXECUTING with a stale
  heartbeat; on restart the run is closed FAILED with *"executor restarted
  mid-run — outcome unknown"*, never left looking alive;
- the run store is append-only EVENT rows (one per state), so the whole walk
  is on the record, not the latest word;
- the executor emits `L` after every state change, so the page sees the
  state within its 2-second poll instead of at the next hourly tester pass.

---

## What governs [A]

- `#apex-spec.command_schema` (the design oracle): fields `id CMD-xxx, intent,
  authority (signature ref), context (CTX packet id), risk none|low|material,
  reversibility full|partial|none, validity (ISO expiry — expired commands
  fail closed), nonce (idempotency key), state`; lifecycle `requested,
  authorised, queued, executing, executed, verified, failed, expired`; rule
  *"states are server-owned; the UI renders them, never asserts them"*.
- `#apex-spec.hard_gates[0]`: *"UI is never authority: every consequential
  command server-validated; a button click alone must be refusable."*
  `[1]`: *"no state-changing run without Hussain's signature."*
  `acceptance.operational_truth`: *"displayed state = verified state;
  VERIFIED only from venue confirmation."*
- `#apex-spec.event_bus`: commands travel via `POST /input`; topics
  `run.started / run.finished / run.failed`; page contract `ops: [run.*,
  receipt.filed]`.
- Charter law 1 (facts flow only through `L`), law 6 (inputs append-only,
  attribution records), law 7 (bridge and page local-only, no vendor calls
  — the OneClick runners are neither), law 11 ([SIM] on every unwitnessed
  value; VERIFIED only from the venue).
- `contract/inputs.schema.json` [S1]: `object` already admits `"command"`;
  `payload` is a string. **No contract edit is needed for the envelope to
  reach the ledger.**
- `l.schema.json` top-level `additionalProperties: true` [S1]: a new `runs`
  key passes `check_contract`; a FIXTURE key is a contract key, so the
  fixture is NOT touched until CR-031 is signed (the `inputs`/`vault`
  precedent, addendum 313).
- OneClick standing rules: determinism (clock read at the loop's edge and
  threaded), no credentials logged, `data/` append-only stores, R1
  provenance on every figure.
- `receipts.append` refuses to extend a chain that does not verify [S1:
  `reporting/receipts.py:122`] — *"receipts precede consequences"*
  [S1: `scripts/receipt_events.py`].

---

## The alternatives, graded

**Where the executor lives.**

| | For | Against | Verdict |
|---|---|---|---|
| **A. inside the bridge (`serve.py`) — spawn on POST** | one process; zero latency | the bridge is stdlib-only and *serves*; it would need OneClick's runner table (a second copy — R-002); a 6-minute run inside an HTTP handler; the bridge's `APEX_STATE_DIR` is a frozen scratch dir in every gate, so a gate's bridge would execute real runners | refused |
| **B. a OneClick standing loop under `daemon_manager` (pull: poll the ledger)** | the ONE lifecycle the estate already trusts (R-DAEMON, PID-managed, restarts on code change); the runners and their artefacts are OneClick's; the emitter already reads `<charter>/state/inputs.jsonl` [S1: `l_emitter._inputs`] | poll latency (5 s a priori — below the page's own 2 s poll × 2); a second `render_l` writer beside the tester loop (handled: an emit lock, below) | **chosen** |
| C. execute synchronously at signature (page waits) | simplest | the page would OWN the state for the run's duration — the exact lie the charter forbids; a browser tab close kills a backtest | refused |

**What "the venue" is for a run.** Law 11's *venue* is the counterparty
for a fill. A run has no counterparty; its witness is the subsystem the
command acted on — the artefact the runner writes. Resolved as: **executed**
= the child exited 0; **verified** = executed AND the declared artefact
exists with mtime ≥ the run's start AND a `kind:"run"` receipt is on the
chain. Exit 0 with no artefact is EXECUTED, labelled *unverified*, never
promoted. *Surfaced for Hussain (default built): whether artefact-witness +
chain receipt is enough to spell VERIFIED for a run, or the word should be
reserved to the trading venue and runs stop at EXECUTED + receipt.*

**How the signature travels (the E1 tension, found in research).** The
replacement sweep check ratified under E1 asserts that after three clicks
on a command and every timer fired *no command's state exceeds 1, no run is
filed, and no receipt is filed* [S1: `sweep.js:49-50`; A: addendum 314
"Ratify both"]. The charter's own note on the same page says *"your
signature files the receipt"*. Both are right: the check pins the BUTTON
(a click alone must be refusable — hard gate 0); the note describes the
SIGNATURE. Resolved without touching the check: the stage button stages
(`requested`, the page's own pre-signature state); the second click opens
the **context packet** (CTX-00N — the envelope's terms: what will run,
which script, its artefact, risk, reversibility, validity, nonce) and the
signature is a DISTINCT act on that sheet (`opSign`) that files the input.
What this does beyond the check: the owner signs with the envelope's terms
in front of them, which the one-button walk never gave. R3 is honoured in
both directions — the check is unchanged, and the mechanism is not narrowed
to it (the sheet exists for the owner, not for the harness).

**Command → runner map** (a declared table in ONE place,
`runtime/command_executor.py`; the payload never names a script — *content
is not command*, hard gate 2):

| CMD | topic | runner (argv list, no shell) | artefact witnessed | basis |
|---|---|---|---|---|
| 001 daily screen | run.screen | `scripts/run_prospecting.py --as-of <today>` | `data/prospecting/screen_buckets.json` | [S1] "one prospecting measurement-lane tick, cache-only … routes every node through the screen-on-touch gate" — read-only on capital, no network; the fabric daemon runs the same tick hourly (interplay stated in the row) |
| 002 pull market data | run.datapull | `scripts/fetch_crypto_universe.py --fetched-on <today>` | `data/markets/*_usd_eod.provenance.json` (newest) | [S1] §8 Group A daily via EODHD; vendor call happens in OneClick (law 7 binds bridge and page) |
| 003 backtest sweep | run.backtest | `scripts/run_specifications.py --recorded-on <today>` | `data/backtests/` newest `post_test.jsonl` | [S1] specs already recorded are skipped unless `--rerun` (never passed) — idempotent, no counted trial consumed twice |
| 004 grade matured verdicts | run.grade | `scripts/run_full_assurance.py --run-on <today>` | `data/health/full_assurance_report.json` | [S1] channel scoring on matured verdicts runs ONLY inside the nightly (`tester_scoring` is imported by `full_assurance.py` and nothing else); the row says so — no standalone grader exists |
| 005 reconcile | run.reconcile | **none** | — | [S1] `runtime/reconciler.py` has no CLI; venue legs unexercised, no live session (Stage 1); `_recon` emits the same words. REFUSED with that reason, filed as a `failed` run — never invented |
| 006 export the pack | run.export | `python -m adaptive_apex.reporting.l_emitter` | `<charter>/state/L.json` seq advanced by the child | [S1] "JSON now" — the pack the page reads IS the emit |

Timeouts a priori per row (600 / 900 / 3600 / 1800 / — / 120 s), UNRULED,
stated in the table; a timeout is a `failed` run with the reason.

**Refusals** (each a `failed` run row carrying `REFUSED — <reason>`, never
silence, never a throw): unknown `cmd`; payload not JSON or missing
`nonce`/`valid_until`; expired (`valid_until` < the loop's threaded `now`);
duplicate nonce (any run row already carries it); `sim:true` envelope (an
unwitnessed signature runs nothing); no runner mapped (CMD-005); runner
script absent on disk.

**Emit shape** (CR-031, PROPOSED — additive top-level key; fixture untouched
until signed):

```
runs: {store: "present" | "absent — no command has run through the executor (MX-04)",
       executor: {alive, note, last_seen, pid},
       count,
       recent: [{id, cmd, topic, input_id, nonce, state, t, detail, dur_s, rc,
                 artefact, receipt, sim}]}   // newest 8, LATEST state per run, folded from the event rows
```

**Input ids (A12, pulled forward — B-073).** The page mints `'inp-0'+rcpN`
and `rcpN` seeds from the CHAIN's count [S1: `ui:1260`, `adApply`]; the
first signed command on the live page would be `inp-09` beside the ledger's
`inp-0001`. The executor keys runs on the input id, so the id must be the
ledger's: the bridge assigns `inp-NNNN` from its own row count under a lock
on POST, returns it, and the page adopts it. CR-032 (PROPOSED) records the
semantic; the input schema is unchanged (id stays a required string on the
POST body; the bridge's is the one written).

---

## Break-test of the design (lie / die / drift), before a line is written

- **Lie** — could the page show VERIFIED that the executor did not mint?
  Only by asserting state locally. The chip is rendered from `L.runs` for
  the newest run of that command; the local `OPST` never exceeds 1; the E1
  check pins it; PR12 plants a page that advances locally and must go RED.
- **Lie** — could the executor mint VERIFIED without an effect? The
  postcondition is the artefact's mtime against the run's start; a runner
  that exits 0 and writes nothing is EXECUTED-unverified (planted in the
  tests). A run whose receipt is refused (chain TAMPERED) cannot be VERIFIED
  (planted).
- **Die** — the executor dies mid-run. Heartbeat file; on restart, every
  run left EXECUTING by another pid is closed FAILED with the reason; the
  page shows *"executor not reporting"* when the heartbeat is older than 3×
  its interval (planted in the MC).
- **Die** — the ledger tail is torn. The bridge already refuses appends on
  a torn tail; the executor's reader tolerates a torn tail, reports it in
  `executor.note`, and never treats the torn line as an envelope.
- **Drift** — a new command id added to the page but not to the map:
  REFUSED "no runner mapped", visibly. A state the page's map does not
  know: rendered as its own visible word (E5's lesson), never absorbed.
- **Drift** — a later session re-adds a local lifecycle: the E1 check
  fails at once; `--plant-runs` reproduces it for the render harness.
- **Concurrency** — two `render_l` writers (tester loop, executor): the
  seq allocator is a read-modify-write on `emit_seq.txt` with no lock
  [S1: `_next_seq`]; two writers could mint equal seqs, which the page
  reads as "unchanged". Closed by an exclusive-create emit lock with a
  bounded wait and stale-lock recovery, in `render_l` — pinned.

## Monte Carlo — a distribution exists

Not of market outcomes: of EVENT SEQUENCES. The executor is a state
machine fed by an adversarial ledger and adversarial runners. The gate
(`scripts/mc_executor.py`, seed 20260919, N = 300 seeded worlds × up to 12
envelopes each; faults: expired, duplicate nonce, sim, unknown cmd,
malformed payload, runner nonzero, runner timeout, runner exit-0-no-artefact,
chain tampered, executor death mid-run, torn ledger tail) asserts, on every
world:
1. every run's folded state is in the eight-word lifecycle;
2. VERIFIED ⇒ rc 0 ∧ artefact witnessed ∧ receipt id present;
3. no nonce is executed twice; 4. an expired or sim or unknown envelope
   never reaches EXECUTING; 5. a run left EXECUTING by a dead pid is
   FAILED after restart; 6. `fold(rows)` is deterministic and a function of
   the rows alone; 7. the executor never raises out of `poll_once`.
Plants (the run MUST go RED): `--plant-trust` (the executor skips the
nonce check) and `--plant-witness` (VERIFIED without the artefact).

**PREDICTION, written before the run:** GREEN on the shipped executor; RED
on each plant with the invariant named (3 for trust, 2 for witness).

## Scenario cross-check — what the research covered, and where each lands

| scenario | covered by |
|---|---|
| expired envelope | executor refusal + MC invariant 4 + pin |
| duplicate nonce | refusal + MC 3 + pin |
| [SIM] envelope | refusal + pin; sweep: a fixture signature carries sim:true |
| unknown / malformed / no runner / script absent | refusal + pin (CMD-005 is the live case) |
| runner nonzero / timeout | failed + pin |
| exit 0, no artefact | executed-unverified + pin + MC 2 |
| chain refuses the receipt | executed-unverified + pin |
| executor dies mid-run, restart | failed on reconcile + MC 5 + heartbeat on the page |
| torn ledger tail | reader tolerance + pin |
| two commands signed at once | serial queue: second stays QUEUED + pin |
| page offline (fetch rejects) | "offline — not queued", nothing runs — the sweep's own harness |
| local lifecycle re-added | E1 sweep check (unchanged) + PR12 plant |
| page shows a state the map lacks | visible unmapped word + sweep pin |
| two emit writers | emit lock + pin |
| page id vs ledger id | A12: bridge-assigned id + pin |

## Rulings

- **Self-resolved:** executor placement (B); the signature as a distinct
  act on the context packet; the runner map with CMD-005 refused; the
  refusal vocabulary inside the design's own lifecycle (`failed` + reason);
  A12 pulled forward (dependency, recorded).
- **Surfaced, default built:** (1) whether artefact-witness + chain receipt
  is enough to spell VERIFIED for a run (default: yes, and the row names
  what was witnessed); (2) the per-command timeouts and the 5-second poll,
  a priori; (3) CR-031 `runs` and CR-032 bridge-assigned ids — signatures.
