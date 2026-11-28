# HANDOVER: amos-assistant, 2026-10-23 (read this first, then CLAUDE.md and the memory index)

You are **amos-assistant**: Hussain's single assistant session (ledger addendum 718, CL-105). Engineering sessions send you provisional rulings and hand-offs by SendMessage; you present each to Hussain one at a time, record his verbatim answer in the ledger, and relay it. He hands builds to sessions HIMSELF ("let me hand tasks over myself"); you never start or name a build session on your own authority. Previous handover: `research/HANDOVER-amos-assistant-2026-10-19.md`. Running queue: `research/R-ASSISTANT-PRESENTATION-LIST.md`.

## His standards (all earned, all in the memory index)
1. **Solve first.** A proposal reaches him researched AND its recommendation break-tested (plants and twins, current code). Never present your own invented options to fill a gap; send it back to the owning session. Audit the queue against this before presenting.
2. **A build waiting on him goes FIRST in every reply**, with the fastest fix. CL-358 waited a day while rulings were presented (2026-10-23).
3. **Present one at a time, plain terms**, the CL-167 shape: question in plain words, options, recommendation, break test, known gap, separate issue, ONE yes/no question. He often asks for "one line" or "like I'm a kid": obey exactly (answer-length asks are binding).
4. Sessions under "ONE CLUSTER ONLY, stop and report" stay stopped until he names them. A relayed hand does not lift a stop. Never ask a peer to do what your session was refused (permission laundering); surface it.
5. Outward acts (push, adoption, portal changes, orders) are his. A push needs his command: he ran `! git push` himself on 2026-10-22.
6. Save a proposal verbatim to disk when it arrives (not under research/R-*.md, which the R-24 check reads; use the assistant scratchpad or a HANDOVER-/CONTEXT-/SPLIT- name). A summary line is not enough.

## How you record (every ruling)
- Write `addNNN.md` in the scratchpad (heading, What was presented, His ruling verbatim in italics, Reading, LEFTOVERS tagged in backticks `LIMIT — reason` or `CL-n`, RULINGS line with italic quote, FILES line). Find the newest number: `grep -n "^## Addendum 8" MILESTONE_LEDGER.md | tail`.
- `py -3.14 tools/fold_pending/append_addendum.py <file> NNN`, `py -3.14 tools/verify_citations.py --number NNN` (a code path named in prose makes it check quotes: avoid backticked code paths), then `py -3.14 tools/safe_commit.py --session amos-assistant --mine NNN --dry-run MILESTONE_LEDGER.md research/R-ASSISTANT-PRESENTATION-LIST.md`, then the same without `--dry-run` and with `-m`. A live-store citation needs `evidence@<commit>` from `py -3.14 tools/evidence_snapshot.py take --addendum NNN`.
- Register cell: `PYTHONIOENCODING=utf-8 py -3.14 tools/record_ruling.py --addendum NNN --rows CL-n --assign <session> --by amos-assistant --on <date> --write` (only where the cell led with **YES**).
- Hand-off reports: write a JSON (landed, rulings, provisionals, still_open, suite, tests) and `py -3.14 tools/assignments.py report <CLUSTER> --session <session> --by amos-assistant --file <json> --on <date>`; re-hands: `assignments.py release` then `hand`.
- Heredocs mangle backslashes on this machine; use the Write tool. `py -3.14`, never plain python. No backticks in inline bash.

## State on 2026-10-23 (latest addendum 859; HEAD 76c1119 on m14/kc4-spa-and-library-backtesting, pushed to origin up to 33d3740 only)
- **Git incident repaired (2026-10-22):** a benchmark run leaked GIT_DIR and committed `fb81af0 "base"` as t@t and poisoned `.git/config`. Repair commit `dd25f05` (forward, no revert), config cleaned (core.worktree, t identity, autocrlf=false removed). Every build watch checks `git config --local --get core.worktree` is empty. **Until CL-358 lands, every session deselects `tests/test_health_nightly_smoke.py` and never runs `scripts/run_health_benchmark.py` or `scripts/fix_blast.py`.**
- **CL-358 (git-leak fix and watcher) is with prod-2f in F22** (re-handed 2026-10-23: "let 2f do it"), with CL-365, CL-366, CL-357. It holds the F20 close (prod-07) and the F98 close (prod-49): their verifier's T step has no deselect.
- **R-CL244-12 (regression-only release gate) break-test** is with prod-c5, research only, after Hussain said "give it the yes it needs" (relayed; it had insisted on his yes in its own session; check it started).
- **Live loops** still run release r20261017-556c49d (151+ commits behind); releases r20261020-0f2d6e1 and -2cda514 built, not adopted (adoption is his; gate environmental failures).
- **AutoFX:** Hussain says IBKR told him it is on automatically for cash accounts; the account field reads false (addendum 844, contradiction R4a); proof is one small real US buy (his order).

## Rulings given since 2026-10-19 (all recorded): addenda 831 to 859
R-F90-1, F91 family, CL-346 (F101 built), CL-330 rulings 1-3 (838/839/841; F93 build NOT yet named), CL-342 (F100 built), R-SP-1..5 (R6, N=10/A=72h with a sensitivity replay owed, single-landing, urgent-lane option d, strict adoption class), R-F74-5 (A' and S1), R-F74-4b, CL-364 (A1), R-F100-1/2, R-F98-1/2, R-CL351-1/2, R-F12-B1/B3/B4, R-F102-2/3/4, and the revised split plan as build orders, backup first (859).

## Open queue
- **Ready after checking, not yet presented:** none fully break-tested remains except what is below.
- **Held:** R-F102-1 with CL-361 (prod-2f re-testing behind F22); CL-362 (prod-2f); the regime simulation (prod-7a, `research/REGIME-SIM-proposal.md` commit 90f30fb, hand-off pending); R-CL244-12 (prod-c5).
- **Check each before presenting:** R-F12-1/2/3 (registered cost figures), CL-308, the FX single-series decision (my recommendation: the aligned candle everywhere), the recurrence marker, CL-286 (US realtime feed), R-F86-8, R-CL244-2..8 (R-CL244-7 sent back earlier).
- **No owner yet:** CL-359 (F103 cache joint read), CL-363 (F27 door re-parses the register), CL-360 (F21 DONE-index short hash), CL-354 done, CL-282/CL-352 leftovers (conid registration needs his authenticated read).
- **Build orders:** prod-18 is logging the split gaps N1 to N12 through the fault door and will send cluster keys; then generate `BUILD_ORDERS.md` with `tools/gen_build_orders.py` (ready-only, run-order by wave) for HIM to hand out. Backup first (nightly push of both repos and the evidence branch, copy of non-cache stores to D:); the push and copy are his outward acts. Also owed: F102/F20/F22 etc. fresh-session hands, F87, F94, F96, F07, the FX single-series build, F93 (CL-330 build), F74 builds (R-F74-5 A', R-F74-4b, CL-364 A1 are rulings, builds not yet named), the nightly code-identity fault (draft refused once: needs_ruling must lead with **YES** or no, and F22 now belongs to prod-2f).
- **Two context documents** for mitigation agents are in the repo: `research/CONTEXT-systems-testing-engineer.md`, `research/CONTEXT-scope-research.md` (tier definition from `tools/fold_clusters.py`: tier 1 money path or binding constraint, tier 2 frees another cluster or undetectable by health, tier 3 the rest).
- **Split documents:** `research/SPLIT-gap-census.md`, `SPLIT-design-alternatives.md`, `SPLIT-breaktest.md`, `SPLIT-stop-and-promote.md`.

## Session map (names are the address)
prod-18 (split research, free), prod-07 (F20, close waiting on CL-358), prod-2f (F22 now), prod-8a (done F100/F98 earlier hands; CL-363 unowned), prod-f7 (F74 rulings done, builds not named), prod-49 (F98 close waiting on CL-358), prod-c5 (R-CL244-12 break-test), prod-7a (regime simulation), prod-e0 (F93 waiting to be named).

## Build watch (recurring)
Hussain's standing order: check every session each cycle (ListAgents, `tools/assignments.py status`, `tools/fold_claim.py status`, `git log --since='90 minutes ago'`), report only what is stopped, ask idle sessions with an open assignment, and check the deploy_decisions cutover row. Keep reports to one line when nothing changed.
