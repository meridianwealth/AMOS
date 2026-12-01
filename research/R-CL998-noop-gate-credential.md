# R-CL998 — the no-op gate's world resolved the caller's credential (F239-LOOP-NOOP-GATE-LEAK)

Session A3, worktree wt-A3, row CL-998 (K00:design, no ruling needed), 2026-12-01, base 2b448ebc.
Logged by A6 under ledger addendum 1449 (F74 / CL-958 census); handed with F239.

## Route

The claim (CL-998, vault `05-build/open-items.md` at HEAD 627abab): "`tests/test_cl894_noop_gate_data_layer.py::
test_plant_a_series_the_world_lacks_is_a_named_network_leak` fails in the promotion's SEALED hermetic lane every
night since seq 15 ("AssertionError: a vendor reach must be on the record") ... and passes in a worktree".

- R4 step 2, the failing thing's own docstring: *"A cache miss used to become a vendor fetch the write fence cannot
  see. Now it is refused at the socket and named"*. It assumes a miss REACHES the socket.
- Step 3, the provenance of the input it assumes: `adaptive_apex/data_vendors/market_data.py` `_api_key`, *"key =
  os.environ.get("EODHD_API_KEY")"* then `_SE.get("EODHD_API_KEY", path=_SE.env_file_path(REPO))`, else *"raise
  MarketDataMisuse("EODHD_API_KEY not found")"*. And `adaptive_apex/governance/sealed_suite.py` line 25: the sealed
  environment is an allow-list and *"`.env` — the export never carries one"*.

So in the export the key is absent, `get_daily` raises before any adapter is built, and no socket event exists for
the tripwire to name. Answered at step 3. It was reproduced in this tree by taking the credential away (no
`EODHD_API_KEY`, `secret_env.env_file_path` pointed at a missing folder): the same assertion, `assert []`,
1 failed and 7 passed. With the credential: 8 passed.

## Differential

(a) **The test plant leans on an ambient credential; the gate is sound.** Evidence for: the only red is this
test, and only where no key exists.

(b) **The gate's world is not closed over credentials.** The vendor path a drive takes is the caller's. Separating
evidence was measured with an audit hook during one unplanted drive in this tree:
- the drive opened `C:\dev\AdaptiveApex\Adaptive_Apex_OneClick_Prod\.env`, the live credential file;
- `hermetic["estate_reads"]` was `[]`, because `_ESTATE_ROOTS` are `data/`, `config/` and `artifacts/` only;
- `network` was `['eodhd.com']`, and the stage raised `VendorConnectionDroppedError`.

In the export the same drive raises `MarketDataMisuse` instead. So one code base, run on one world, takes two
paths, set by what the CALLER holds. And CL-894's promise in `drive` (*"A series the world lacks falls through
to the vendor, which the tripwire refuses and names"*) holds only where a key is reachable: the sealed lane is
exactly where the release gate runs.

(b) contains (a). Fixing only the test (planting a key in the test) would leave the gate's own drives reading the
live `.env` unrecorded, and naming nothing in the export. **(b) is the gap.**

## Gap

**Missing:** a credential the world holds itself.

**What the system does today in its absence:**
- In a tree, every drive that reaches a cache miss resolves the live `.env` (a secret), and the estate trace does
  not see it.
- In the sealed export, the miss raises `MarketDataMisuse` before any socket, so I5's network half names nothing.
- The CL-894 plant therefore fails every sealed night and FAILs the promotion.

**What the build does that the check does not require:**
1. It makes the vendor path identical in every environment, for every stage and not only for the plant's stand-in.
2. It re-points `secret_env.env_file_path` into the world, so any other key is absent from the world rather than
   being the caller's.
3. It names any direct open of a credential file as an estate read (RED under I5, like any untracked live read),
   which covers the next module that bypasses `secret_env`.

## Classification

Eng, no ruling:
- no money, order, universe, compliance, amendment, append-only rewrite or external send;
- no new number in a decision path: the planted value is a marker string the tripwire refuses before any request
  carrying it is sent.

It extends R-CL894-1's option P (*the world is the fixture*), which is still PROVISIONAL (ledger 110480). It stands
under every option there: under E (empty world) a cache miss is the norm, so the credential decides the path even
more often.

## Pre-mortem

Assume it failed in a month. Why?

1. **A real loop drive opens a credential file**, for example `alerts/telegram.py` reading `.env` through its own
   path. I5 would then read RED on a tree identical to HEAD. Measured below on the gate itself, fixed and fresh seed.
2. **A credential the loop reads from `os.environ` alone** (`connectors/kraken_adapter.py` `KRAKEN_API_KEY`) is
   still the caller's. Named as a LIMIT: only the file route and the data layer's key are the world's. The tripwire
   still refuses any socket that such a key would open.
3. **`secret_env.env_file_path` is called with a positional `root`.** The replacement accepts it (`root_=None`) and
   ignores it, as the world has one root.
4. **The restore fails**, so a later caller in the same process sees the world's key. The `finally` restores both;
   a test pins it (`test_cl998_the_drive_hands_the_caller_s_credential_route_back`).

## Measured

Derived from data:
- **The promotion's own record:** `promotion_acts.jsonl` seq 15-23, `record.sealed.lanes.hermetic`, *"AssertionError:
  a vendor reach must be on the record assert []"* each night. Quoted from CL-998's own Evidence cell (A6, 2026-11-30).
- **This tree:** the audit-hook measurement under Differential (b).
- **The no-credential reproduction under Route.**

An attempt to re-run the hermetic lane with `tools/sealed_suite.py` was cut by my own 900 s shell timeout before
it wrote a record (it collects the whole suite, 17,148 names). It is not cited.

## Graded sources

| Grade | Source | Bearing |
|---|---|---|
| spec | pytest docs, "About fixtures", quoted in research/R-CL894-1-world-inputs-ask.md 2.2: *"a fixture provides a defined, reliable and consistent context for the tests."* | A context that depends on the caller's secrets is not defined |
| B | (Google engineers; the book is sold by O'Reilly) *Software Engineering at Google*, ch. 13, quoted in the same note: *"A fake must have its own tests to ensure that it conforms to the API of its corresponding real implementation."* | The planted credential is resolved through the REAL `_api_key`, not a stub of it; the probe test checks that path |
| B | (cited in the gate's own comment at `_ESTATE_ROOTS`, not re-read this session) van Deursen et al., "Mystery Guest"; Winters et al.: a test *"should contain all of the information necessary to set up, execute, and tear down its environment"* | The credential is information outside the world |
| B, argues the other way (Heroku, which sells the platform) | The Twelve-Factor App, "III. Config": store config in the environment | Read as: a gate should run as production runs, on the real environment. Answered by scope: the gate compares two versions of the loop on ONE world, and a caller-dependent input is not production either, because the release has no `.env`. Not re-read this session; cited from memory, and not leaned on |

No new external source decides this. The decision rests on our own measurement and the estate's existing reading,
R-CL894-1.

## Reconciliation

- **Code:** CL-894 re-pointed the cache into the world and left the credential behind.
- **Vault:** CL-998 names the export-only red.
- **Research:** a fixture is a defined context.

They agree. Why the vault saw only a test red: the defect is invisible wherever a key exists, which is every
builder's tree (CL-575's shape, an export-only cause).

## Simulation

**Simulation leg (planted run):** tests/test_cl894_noop_gate_data_layer.py

No figure, threshold or policy moves, so there is no MC. The plants and the twin are the run, in two environments
(with and without a caller credential). The gate `scripts/mc_loop_stage_noop.py` was run on the real loop after
the build, to check that no real drive opens a credential file (pre-mortem 1). Both seeds read GREEN:

- **Fixed seed:** *"I5 HERMETIC: HOLDS — no write outside the world, no unmediated child, no untracked estate
  read, no reach for the network"*; *"BASELINE HEAD vs working tree: IDENTICAL (228 calls, 62 ledgers compared)"*.
- **Fresh seed 904952211:** I5 HOLDS in the same words; IDENTICAL on 226 calls and 58 ledgers.

Both runs exited 1 AFTER printing the verdict. That exit was `gate_report.write_report` refusing my `--record`
path outside `artifacts/` (*"a record goes under artifacts/"*). The two runs wrote no artifact, and none is cited.
Pre-mortem 1 does not occur.

**Agreement:** the code, the promotion's record and the fixture reading agree that the world must hold its own
credential. They disagree only on scope: the row names one test, and the code shows every drive. That is (b)
containing (a), not a second defect.
