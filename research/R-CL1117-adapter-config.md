# R-CL1117 — every real-order sender builds its adapter from the system config (F268 / CL-1117)

Session A3, worktree wt-A3, 2026-12-22. Hand: F268-LIVE-ORDER-PATH-RESIDUE (batch
B-2026-12-18, Hussain "approved"). `Needs a ruling: no`, owner eng, with a dated RULING on
sequence: ledger addendum 1653, Ruling 1, Hussain *"yes"*: the fix is HELD until CL-1187 and
CL-1168 are fixed. They landed at 6c25a946 (addendum 1827), so the hold is met. Researched at
HEAD after the 2026-12-22 sync.

## 1. Route (R4)

**The claim, with its file and quote.** `scripts/t2_live_run.py` (`_resolve_queued`,
`_live_order_held`, `_settle_queued`) and `scripts/loop_bars.py` (`_live_sender`,
`_live_reconciler`) each call `build_live_adapter(venue, {})`.
`adaptive_apex/execution/live_factory.py` refuses an empty config: Kraken *"Kraken live adapter
requires api_key and api_secret"*, IBKR *"IBKR live adapter requires gateway_url"*. **The step
that answered: step 4 (who consumes the value).** The three other builders of a live adapter,
`adaptive_apex/run_live_bot.py`, `adaptive_apex/run_live_loop.py` and
`scripts/run_execution_probe.py`, pass `load_config()[venue]` (the probe's comment: *"Built
through the same factory and the same config the live bot uses"*). The five sender sites are the
only ones passing `{}`. Clause (a): two owners of the same act disagree, and that is the finding.

## 2. Differential

* **G1 — the config itself lacks the venues.** `config/system.yaml` carries `kraken`
  (`api_base_url`, `api_key_env_var`, `api_secret_env_var`) and `ibkr` (`gateway_url`,
  `account_id`, `symbol_to_conid`, ...); key names read 2026-12-22, values not printed (S11).
  Rejected.
* **G2 — the senders never read the config.** Explains all five sites. **Chosen.**
* **G3 — the factory should default to the config.** Would change every caller of
  `build_live_adapter`, including tests that build adapters from a given dict; a new named
  builder keeps the factory's contract and gives the senders one owner. Rejected as the route.

## 3. Gap (R3)

**Missing:** a builder that takes the venue's section of the system config when the sender
gives none. **Today:** no T2 order, unknown-order lookup or settlement, and no bar-loop `--live`
send or reconcile, can build an adapter; each fails as an ordinary REFUSED
(`"kraken transport: ValueError ..."`).

**What the mechanism does that the check does not require:** the config path is anchored to the
code's own tree (`live_factory.CONFIG_PATH`), so a release builds from its own copy of the config
whatever its working directory; a missing or unreadable section refuses with its own class
(`AdapterUnconfigured`, which names CL-1117 and the venue, never a value), so the failure no
longer reads like a venue's refusal; and a non-empty config given by a caller is used as given.

## 4. Classification

This lets the senders REACH a venue: it is the change addendum 1653 held for exactly that
reason, and its stated condition (CL-1187 and CL-1168 fixed) is met at 6c25a946. Nothing else
gates a send less than before: every preflight, the kill switch, the money-path root, the
account lock, the CL-536 hold and the pilot book still run first, and `--live` stays the
operator's act (the registered loops run in shadow). No new number, no money figure, no universe
or compliance rule, nothing under §51/§46.3. Credentials stay in environment variables named by
the config; nothing here reads or prints one. **Not parked**: the ruling on record is a
sequencing ruling and it is followed.

## 5. Pre-mortem

* A release whose config copy lacks a venue: refused by name (`AdapterUnconfigured`).
* The adapter now builds and the first `--live` T2 order reaches the venue with a vendor
  instrument name: CL-1166 and CL-1330 (T2 sends `BTC-USD.CC`, which the Kraken adapter
  refuses) are still OPEN in this cluster, so T2 orders are refused at the adapter's
  `get_latest_market_event` until they land. Refused, not mis-sent.
* An env var named by the config absent on the host: the factory's own refusal, unchanged.

## 6. Research, graded

| Grade | Source | What it carries here |
|---|---|---|
| B | The Twelve-Factor App, III "Config" (Wiggins 2011; Heroku, which sells the hosting platform it describes) | one config source per deploy, credentials in the environment, never in code |
| C | ARGUES THE OTHER WAY: per-call explicit config (dependency injection, a practice rather than a measured source; the factory's current contract) | a caller should pass what it uses; kept, because an explicit non-empty config is honoured as given |

No figure rests on a source; this is a wiring repair to the estate's existing owner.

## 7. Reconciliation

Code: three builders read the config and five do not. Vault: CL-1117's row and addendum 1653's
sequencing. Research: one config source per deploy. All three agree; the five sites are the
defect.

## 8. Own measurement

Derived from data, 2026-12-22: `config/system.yaml` in this tree has `kraken` and `ibkr`
sections (key names above). No live order exists (evidence@5494ba5a3edb records the journal
ABSENT).

## 9. Simulation leg

**Simulation leg (planted run):** tests/test_cl1117_adapter_config.py. The adapters are built
from a tmp config and never connected. Plants: a Kraken section builds `LiveKrakenAdapter`; an
IBKR section builds `LiveIBKRAdapter`; a missing section refuses by name with no value in the
message; each sender file imports only the configured builder (AST). Twins: an explicit config
is used as given; the repo config names both venues. On HEAD: 6 RED, 1 GREEN
(`research/data/R-CL1117/`). No figure moves, so no `scripts/mc_` gate is owed.

## 10. Break-test (drill step 14)

No fitted figure, holdout, label or trial; no cost difference. **A settled ruling it
re-opens:** none; addendum 1653's sequencing is met, not set aside. **An existing module it
duplicates:** none; it routes to `config_loader.load_config` and `build_live_adapter`, the two
owners the live bot uses.

**Agreement:** code (three builders), vault (the row and the ruling) and research agree; only
the five sender sites disagreed.

## Dated note, 2026-12-22: sources NOT USED under Hussain's full-text rule (addendum 1833)

Hussain's standing rule of 2026-12-22 (addendum 1833) is that a source counts only on its full text. Section 6's rows were not read in full in this session: The Twelve-Factor App, III "Config" (https://12factor.net/config), and the dependency-injection practice row. Both are **NOT USED**, and the citation has been sent to amos-assistant.

The build stands on the estate's own code: three existing builders (`run_live_bot`, `run_live_loop`, `scripts/run_execution_probe.py`) already pass `load_config()[venue]`, and addendum 1653's sequencing ruling is followed. No claim rests on the struck rows.
