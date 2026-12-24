# R-CL1689 — the phone bot's dropped messages leave a record, and a chat that cannot deliver free text is probed and alerted

Session A6, 2026-12-24, F78-ASK-TIER-RATCHET / CL-1689 (logged by A10 through the door, vault ac708ece,
door lines 9a1e64f9; draft `research/data/R-ASK-INBOUND/fault_draft_ask_inbound_dropped.json`, 7ddedae2).
Base c6e8e3f74.

## Route

The defect claim, with its file and quote: `adaptive_apex/alerts/telegram.py`, `handle`:
`if _chat_of(update) != str(chat_id): return None`, and `scripts/loop_alerts.py`, the poll loop:
`if reply is None: continue`. A message from any chat but the configured one is consumed (the offset
advances) and leaves no row, no count and no alert.

- Step 1 (our cached data): `data/alerts/updates_offset.json` advances while `asks.jsonl` and
  `alerts_run.log` show nothing for the dropped updates. Nothing on the record says an update was dropped.
- **Step 2 (the failing thing's own docstring) ANSWERED:** `telegram.py`'s module docstring says *"An
  update from ANY OTHER chat is ignored and counted — the bot answers one chat."* The class carries
  `ignored_chats: int = field(default=0)`. A repository-wide grep finds no line that increments it
  (only the field's declaration and `handle`'s docstring). The owner says "counted"; the code does not
  count. By clause (a) the contradiction between the docstring and the code IS the finding.
- The second half of the claim (privacy-mode group) has no owner in the code at all: nothing reads the
  chat's type or the bot's privacy setting. By clause (b) that silence is a defect surviving.

## Check what exists

`tools/capability_inventory.py --check "telegram privacy"` and `--check "inbound drop"`: no module.
Grep for `ignored_chats|foreign chat|foreign_chat` over `adaptive_apex scripts tests tools`: the unused
field, `ask_plants.plant_foreign_chat` (asserts `handle` returns None for a foreign chat, which this build
keeps) and `tests/test_alerts.py:397` (the same). The send-side dead-pipe receipt (`PIPE_DOWN_S`,
`WATCH.alerts_pipe`) watches sends only. No inbound record exists.

## Differential

1. **The drop is silent (the record gap).** Distinguishing evidence: offset advances, no row anywhere.
   Predicts: a DM to the bot is invisible. Confirmed by the code read above.
2. **The configured chat cannot deliver free text (a configuration gap the code cannot see).** Distinguishing
   evidence: A10's read-only `getChat` type `group` and `getMe` `can_read_all_group_messages` False.
   Predicts: commands and replies arrive, plain text never does, and nothing is even received to count.
3. **The ask worker fails after receipt** (rejected): `asks.jsonl` would carry `ask` rows with errors. It
   carries none for the silent period, and it carries two today at 12:57 and 12:58 local, which shows the
   worker runs when text arrives.

Gaps 1 and 2 are both real and need different mechanisms: (1) can be counted at receipt, (2) cannot be
counted at all, because Telegram never sends the withheld text, so it must be asked of the API.

## Gap

Missing: any record of an inbound update the bot drops, and any reading of whether the configured chat
can deliver free text to the bot. Today, in their absence: a DM to the bot is consumed and forgotten, a
plain message in a privacy-mode group is never delivered, the heartbeat reads `ask_rung ASK, asks_today 0`
(healthy), and nothing tells the owner that his messages are not arriving.

## Classification

Not money, not a venue order, not the universe, not compliance, no §51 or §46.3 amendment, no
append-only rewrite. **External send:** none new. The new alerts go through the existing alert pipe to
the configured chat, like every other rule. The bot is never made to reply into a foreign chat (that
would be a send to an unverified party). **New number in a decision path:** none. `PROBE_EVERY_S` (6 h)
and `FOREIGN_WINDOW_S` (24 h) set alert cadence, not a trading or governance decision, each chosen a
priori with its reasoning in `inbound.py`'s docstring (R1). A health-checker upgrade, built without a
ruling (standing word, 2026-10-05). The cures themselves (BotFather `/setprivacy`, re-adding the bot,
or `TELEGRAM_CHAT_ID` in `.env`) are the owner's acts, and the alert names them rather than doing them.

## Contract (step 11)

`fix_loop.py diagnose` and `contract` refuse: *"CL-1689 is not a live row in the queue (state absent);
only the checker opens rows"*. So the contract is written here. **Goes quiet:** no inbound update is
consumed without either a reply, an ask, or a `foreign` row in `data/alerts/inbound.jsonl`. **Becomes
readable:** `heartbeat.json` carries `free_text_reachable` within 6 h of the alerts loop running this
code. **Must not move:** the send path (`WATCH.alerts_pipe`), the read-only command set, and
`plant_foreign_chat` (the bot answers one chat). **By:** 2027-01-07.

## Pre-mortem

Assume this fix failed in a month. Why?
- (a) The probe reads `can_read_all_group_messages` from a field Telegram moves. Bot API 10.5 (changelog
  22 Nov 2026) already moved it from `User` to `BotFullInfo`, returned by `getMe`. The probe reads it from
  `getMe`'s result under its own name, so the move does not break it. A rename would make it `None`, and
  `None` is recorded as UNKNOWN with a diagnostic, never as reachable (pinned by
  `test_a_failed_probe_is_named_unknown_never_reachable`).
- (b) An admin bot receives all messages even with privacy on. Telegram: *"except bots that were added
  to a group as admins (bot admins always receive all messages)"*. Then `can_read_all_group_messages`
  False would raise a false alarm. Residual and named: the probe does not read the bot's member status.
  Reading it needs `getChatMember`. If this alarm fires falsely, that is the next build, and the alert's
  text names the condition it read.
- (c) Foreign rows flood the store from a public spammer. Each row is about 200 bytes and carries no text,
  and the alert is one per foreign chat per first day.
- (d) The alert itself cannot reach him because the configured chat is the broken one. Sends to a group
  work in privacy mode; only inbound text is withheld. This was measured: the outbox records sends today.

## Research

| Grade | Source | Finding | Scope |
|---|---|---|---|
| B | Telegram, "Bot Features — Privacy mode", https://core.telegram.org/bots/features, the section read in full 2026-12-24. The platform's own documentation; Telegram sells Premium and ads, and has no interest in our use | A privacy-mode bot receives from a group only commands meant for it, general commands if it was the last bot to speak, inline messages via it, and *"Replies to any messages implicitly or explicitly meant for this bot"*; all bots receive *"All messages from private chats"*; *"Privacy mode is enabled by default for all bots, except bots that were added to a group as admins"*; disabling it needs the bot *"re-added to the group for this change to take effect"* | governs what the API delivers, the authoritative spec for it |
| B | Telegram Bot API reference, https://core.telegram.org/bots/api, read 2026-12-24 (first 40k characters, `BotFullInfo` table and the 10.5 changelog) | `can_read_all_group_messages`: *"True, if privacy mode is disabled for the bot"*, now on `BotFullInfo` returned by `getMe`; `Chat.type` *"can be either “private”, “group”, “supergroup” or “channel”"* | the probe's two readings |
| A | M. Cvach, "Monitor alarm fatigue: an integrative review", Biomed. Instrum. Technol. 46(4), 2012. Cited by `rules.py`'s own docstring as the estate's alarm-burden basis; NOT re-read in full today, so no new finding rests on it | ARGUES THE OTHER WAY: every added alarm adds burden and fatigue erodes response | why each new candidate is keyed on its episode (one alert per condition) rather than per drop |

**Decided on:** the platform's documentation is the only authority on what it delivers (B, no conflicting
interest). It decides the mechanism's shape: count what arrives and is dropped, and probe for what never
arrives. Cvach's objection shapes the keying: one alert per episode. The other way would be per message.

## Reconciliation

- **Code (what runs):** drops silently, and reads nothing about the chat's capacity.
- **Vault / ruled intent:** the ask tier (rulings a–e, 2026-10-04) is built on free text from the
  configured chat. The adapter's docstring promises "ignored and counted".
- **Research:** a privacy-mode group never delivers plain text, and a DM is a different chat.

They disagree through **an unbuilt intent** (the "counted" in the docstring was never built) and a
**stale assumption** (that the configured chat delivers free text was true of a private chat and is not
true of a privacy-mode group; nothing re-checked it when the configured chat changed).

## Measurement

Measured on the live tree, read-only, 2026-12-24 ~13:00Z (derived from data):
- `data/alerts/asks.jsonl`: 87 rows, 19 non-plant asks. The newest are at 12:57 and 12:58 today, local
  time. `alerts_run.log` carries `"asks": 1` at 2026-12-24T12:57:21 and 12:58:44, and `"commands": 1` at
  2026-12-23T12:49:39 and 2026-12-24T12:39:14. **So free text reached the ask tier today, after A10's
  diagnosis.** Either the configuration changed or the text arrived by a route privacy mode lets through,
  such as a reply to the bot. The record cannot say which, which is this gap: the reachability of the
  chat is unrecorded. The first probe after this lands will record it.
- `updates_offset.json` 516438072 at 12:39: updates are consumed. How many were dropped is unrecoverable,
  because nothing recorded them.
- A10's read-only reads (the draft's evidence): `getChat` type `group`; `getMe`
  `can_read_all_group_messages` False.

**Simulation leg (planted run):** tests/test_cl1689_inbound_drops.py

No figure, threshold or policy in a decision path moves (the two cadence constants are a priori), so
the leg is the planted run: on HEAD c6e8e3f74, with the
new module present but unwired, 5 of 7 fail, both plants among them, for the named reasons (summary
`foreign` None, heartbeat without `foreign_updates_today`, no probe:
`research/data/R-CL1689/plants_on_head_c6e8e3f74.txt`). After: 7 of 7 pass. The scenarios the research
covers are DM (private chat), privacy-mode group, privacy-off group and supergroup, private configured
chat, a failed API read, and the ask tier at COMMANDS. Each is a test. The admin-bot case, pre-mortem
(b), is named as the one not covered.

## Break-test before adopting

- reused holdout, hindsight labels, small N per cell: not applicable (no statistic, no fit).
- uncounted trials: one shape, plus one test fix (the plant sweep inside `cycle` rewrote the planted
  COMMANDS rung; the test now passes `plants=False`, as the rule under test is not the sweep).
- cost differences: none.
- a settled ruling it re-opens: none. The bot still answers one chat (`plant_foreign_chat` still holds,
  asserted by `test_the_existing_foreign_chat_plant_still_holds_handle_answers_nothing`), and the
  read-only command set is unchanged.
- an existing module it duplicates: none. The send-side dead-pipe receipt watches sends, and this
  watches receipt.

## What the mechanism does that the check does not require

The check, the fault's own words, needs a drop to stop being silent. The mechanism goes further in three
ways. It reads the case that cannot be counted at all, text Telegram never delivers, by asking the API.
It says in the alert which of the owner's acts cures each cause. It puts both readings on the heartbeat
(`foreign_updates_today`, `free_text_reachable`), so `/status` readers and the watcher see them too. It
also makes the adapter's docstring true: `Telegram.ignored_chats` now counts.

**Agreement:** the code read, the platform's documentation and A10's API reads agree on both causes. The
live record DISAGREES with "every ask is lost": two asks arrived today. The build does not depend on
which is current, because it records reachability from now on, so the next reading settles it. Cvach
disagrees with adding alarms; the episode keying answers that.

### Break test F78-ASK-TIER-RATCHET#1
- attack the check's own claim :: a probe that FAILS must never read as reachable: `tests/test_cl1689_inbound_drops.py::test_a_failed_probe_is_named_unknown_never_reachable` (getMe 401 -> free_text_reachable None, a named diagnostic, no candidate)
- include files I did not write :: `adaptive_apex/alerts/ask_plants.py:110` (plant_foreign_chat, A-tier plant) still RED-catches with the build in: `tests/test_cl1689_inbound_drops.py::test_the_existing_foreign_chat_plant_still_holds_handle_answers_nothing`
- vary the world size :: chat types group, supergroup and private, plus a privacy-off group, in `tests/test_cl1689_inbound_drops.py::test_twin_a_group_with_privacy_off_or_a_private_chat_is_reachable_and_quiet`; the probe cadence across 1, 2 and PROBE_EVERY_S+1 cycles in `test_plant_a_privacy_mode_group_is_probed_and_alerted_as_unreachable`
- try the obvious fix and show it is wrong :: the obvious fix is to answer the foreign chat, or to treat its text as an ask. That is a send to an unverified chat, and it breaks the one-chat rule the plant at `adaptive_apex/alerts/ask_plants.py:110` enforces. It would also never see the privacy-mode case, where no update arrives at all, as `research/data/R-CL1689/plants_on_head_c6e8e3f74.txt` shows (no probe, nothing counted)
- run it where I did not write the tests :: the focused set, 984 collected, 983 passed, 1 skipped, including `tests/test_alerts.py` and every rules consumer: `research/data/R-CL1689/focused_after.txt`
- reproduce on the unchanged code first :: HEAD c6e8e3f74 with the module present but unwired, 5 of 7 RED for the named reasons: `research/data/R-CL1689/plants_on_head_c6e8e3f74.txt`
- walk it on the AST, not on a string :: NOT PERFORMED: this build classifies no code by its text. Its inputs are Telegram JSON fields read by name (`chat.type`, `can_read_all_group_messages`), not source strings
