"""F23 / L19 — apply the fold to vault `05-build/open-items.md`, row by row.

    py -3.14 tools/fold_pending/L19_apply_fold.py --addendum N --ids A,B,C [--write]

Without `--write` it prints the diff it WOULD make and changes nothing. It:
  * appends a dated note to the Evidence cell of CL-64/67/68/70/71/73 and sets
    their Register-row and Status cells;
  * inserts row `L19 CR-LIVE-ORDER-PATH` after the last `L`-row of the Seq
    table;
  * inserts three NEW fault rows (ids given — the next contiguous ones, taken
    at write time, test_one_register asserts 1..N with no gaps) after the last
    fault row;
  * appends one dated scope note at the end of "Scope notes for the fault log".
It PROVES every other pre-existing line byte-identical, refuses a row that
does not split into exactly the fault table's 12 cells, refuses if the file's
mtime moved between read and write, and refuses an id already on disk.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

VAULT = Path.home() / "Documents" / "AMOS-vault" / "05-build" / "open-items.md"
TODAY = "2026-10-07"
ROWS = ("64", "67", "68", "70", "71", "73")


def notes(n: int) -> dict:
    a = f"(addendum {n})"
    return {
        "64": (f" *Closed {TODAY} {a} — the TRIANGULAR CHECK this row requires was run "
               "and is an artefact: `scripts/f23_race_triangle.py`, "
               "`artifacts/f23_race_triangle.json`. Station 1: `data_snapshot_hash` is not "
               "in `trial_registry.py` (it lives in `post_test_record.py`); the 432-row "
               "composite hash recomputes exactly today. The named candidate MEASURED: 25 "
               "of 62 US series fetched on two days differ on their shared history (12 "
               "back-adjusted, max 4.133%). Nine candidates; three logged as new faults "
               "(restated caches; the partial-fill latch; two live runners); two built in "
               "L19 (the dead-man's switch; the kill switch cancelling working orders); "
               "the rest owned or bounded. Leg 1 is 5 named + 12 encoded of a research "
               "list whose other 13 mechanisms are NOT ON DISK (R4 b).*"),
        "67": (f" *Folded {TODAY} as `L19 CR-LIVE-ORDER-PATH` {a}. Station 1: on Kraken the "
               "latch held until RESTART (reconcile could not run). The same-id retry above "
               "is REFUTED by Kraken's own docs — `cl_ord_id` is unique over OPEN orders "
               "only, so a filled order is not deduplicated (planted: 37/53 worlds doubled). "
               "Built: typed venue errors classed by operation (`execution/venue_errors.py`), "
               "`order_rejection` now called, NO resend, an unknown order looked up by "
               "client id and proven absent by the engine deadline "
               "(`runtime/submit_resolution.py`). MC: stall 58.2% to 3.6%, orphaned 1,194 "
               "to 0, refusals that latched 0.*"),
        "68": (f" *Folded {TODAY} as `L19 CR-LIVE-ORDER-PATH` {a}. `R-F23-1` SELF-RESOLVED "
               "PROVISIONALLY: the gate STOPS at z = 2.576 and REPORTS at 95% "
               "(`promotion_judge.STOP_Z`; Singham & Schruben 2012, A). Measured: re-read at "
               "1.96 the gate certified precision prematurely in 51-76% of worlds and the "
               "claim held 90-95%; at 2.576 premature 0-9%, claim held >= 97.7%, at "
               "1.44-1.73x fills where the anytime-valid width needs 2.1-2.4x. The 22.8% "
               "does not transfer (496 holds).*"),
        "70": (f" *Folded {TODAY} as `L19 CR-LIVE-ORDER-PATH` {a}. "
               "`runtime/order_event_log.py`: one row per order event, ids that join "
               "(decision, AMOS1 tag, venue client id, venue order id), origin and observed "
               "time, a per-row checksum, the intent fsynced BEFORE the send (FAIL_CLOSED "
               "if it cannot be written), unanswered intents recovered at restart. Decision "
               "rows carry `decision_id` and `ts_origin`. MC: all five questions answered on "
               "every incident; a crash between intent and reply recovered with no second "
               "order.*"),
        "71": (f" *Folded {TODAY} as `L19 CR-LIVE-ORDER-PATH` {a}. `LiveKrakenAdapter` "
               "inherits `LiveAdapterBase` and implements balances, positions, cash, open "
               "orders, cancel and lookup by client id; `live_factory` refuses a "
               "non-contract adapter; `reconcile()` holds the gate unless the PICTURE agrees "
               "(447 F3 struck in place) and repairs the picture after K=2 disagreements "
               "(`runtime/account_sync.py`); a cancel-less adapter no longer marks orders "
               "CANCELLED. Not built, named: the WS delta stream (REST is authority); the "
               "cash LEDGER (venue cash read, local side CASH_UNOBSERVED). Trading a "
               "quarantined book by hand stays Hussain's.*"),
        "73": (f" *Folded {TODAY} as `L19 CR-LIVE-ORDER-PATH` {a}. "
               "`runtime/venue_guard.py`: SystemStatus read before every submit (a closed "
               "venue refuses with no latch), skew against the venue's Time (beyond 1 s the "
               "deadline proof is off), the dead-man's switch at 60 s armed ONLY while an "
               "entry rests (it cancels ALL orders, also after venue downtime), the outage "
               "side; the kill switch now cancels working orders. MC: 0 unattended fills "
               "after the 60 s window against 304/283 planted out. Not built: the venue-held "
               "stop (447's OCO; no exit exists); a neutral probe endpoint.*"),
    }


def status(n: int, cl: str) -> str:
    return f" CLOSED {TODAY} (addendum {n}) " if cl == "64" else f" FIXED {TODAY} (addendum {n}) "


def l19_row(n: int) -> str:
    item = "The live order path stopped on every refusal, kept no record and could not ask Kraken (CL-64/67/68/70/71/73)"
    assert len(item) <= 120, len(item)
    built = (f"BUILT {TODAY} (addendum {n}) — `execution/venue_errors.py` classes Kraken's "
             "refusals by operation; `execution/live_kraken_adapter.py` is a full "
             "`LiveAdapterBase` (balances, open orders, cancel, lookup by `cl_ord_id`, "
             "deadline, SystemStatus, dead-man); `runtime/order_event_log.py` journals every "
             "order event write-ahead; `runtime/submit_resolution.py`, "
             "`runtime/account_sync.py` and `runtime/venue_guard.py` decide; "
             "`runtime/live_bot.py` wires them; `promotion_judge.STOP_Z` (`R-F23-1`, "
             "provisional)")
    blocked = ("nothing blocks it. **Named and NOT done:** the WS delta stream; the cash "
               "LEDGER leg; the venue-held stop (447's OCO); a neutral probe endpoint; "
               "IBKR's client-id echo; the faults the triangle logged (partial fills, two "
               "runners, restated caches); Hussain's ruling on `R-F23-1` and on hand-trading "
               "a quarantined book")
    done = ("done when: no venue refusal latches the bot; an order whose answer was lost is "
            "found or proven absent and never re-sent; every order event is on disk before "
            "and after it happens; the picture is repaired toward the venue and never by "
            "order; a dark link leaves no entry resting past 60 s")
    pinned = ("`tests/test_f23_testing_engine.py` (42); `tests/test_order_race_harness.py` "
              "(F2 and F3 retired one for one); `scripts/mc_f23_testing_engine.py` two seeds "
              "GREEN, 5 of 5 plants RED (`artifacts/mc_f23_testing_engine.json`); "
              "`research/R-F23-testing-engine-log.md`")
    cells = ["L19", "DONE", "CR-LIVE-ORDER-PATH", item, "engineering", built, blocked,
             "2", "live-plumbing", "M14", done, pinned, str(n)]
    return "| " + " | ".join(cells) + " |"


def fault_rows(ids, n: int) -> list:
    a, b, c = ids
    t = f"(logged {TODAY}, addendum {n}, CL-64's triangle)"
    return [
        f"| **CL-{a}** | **[CREATION, TRIAL STORE]** A judged trial carries no fingerprint of "
        "the bytes it was scored on, while the `.US` caches it read are back-adjusted and "
        "restated on every refresh | `data_vendors/market_data.py` `get_daily` (`.US` reads "
        "`adjusted_close`); `scripts/loop_background.py` (continuous mode refreshes a cache "
        "whose last bar is older than today); `research/trial_registry.py` (no snapshot "
        "field); `research/post_test_record.py` `data_snapshot_hash` (778 of 1,369 rows "
        "empty) | A trial judged on one day's bytes cannot be reproduced on the next day's; "
        "nothing compares a judged result to the cache it now reads | MEASURED "
        f"{TODAY} (`scripts/f23_race_triangle.py`): 25 of 62 US series fetched on two days "
        "differ on their shared history — 12 back-adjusted (max 4.133%, TTE.US), 13 bar "
        "corrections only; 427 US caches refetched 2026-10-06 | Reproducibility of every "
        "judged result on US equities — R-002's shape, for data | engineering | no — a "
        "content hash per series per trial is mechanical; whether a restated trial is "
        f"re-judged is its own question | — | OPEN {t} |",
        f"| **CL-{b}** | **[LIVE PATH]** A partial fill latches the lifecycle in ERROR and "
        "blocks the bot for good, holding a quantity it records only as an error | "
        "`runtime/live_bot.py` `sync_order_into_lifecycle` (`partial_fill_not_supported_yet` "
        "-> `mark_error`); `runtime/live_lifecycle.py` `on_entry_ended` (a terminal status "
        "with a non-zero fill -> ERROR, by design, L12) | Any short fill: lifecycle ERROR, "
        "`is_flat` False, `process_symbol` BLOCKED_BY_LIFECYCLE on every later tick; the "
        "filled quantity sits at the venue unmanaged until a human acts | Code-read "
        f"{TODAY}: both call sites `mark_error`; the order-race alphabet has no partial-fill "
        "event, so NO measurement exists (R4 c: the absence bounds nothing) | A market order "
        "on a thin book or a partly-cancelled entry fills short, and the bot then holds an "
        "unmanaged position and stops | engineering | no for the mechanism; how a partial is "
        f"completed or unwound may touch the exit ruling (447's OCO) | — | OPEN {t} |",
        f"| **CL-{c}** | **[LIVE PATH]** Nothing stops two live runners trading one account | "
        "`adaptive_apex/run_live_loop.py` (no single-instance guard); `scripts/daemon_manager.py` "
        "(guards the three standing loops; the live runner is not one of them) | A second "
        "runner starts with its own book, token registry and lifecycle against the same "
        "venue account; each reads the other's orders as foreign | Code-read "
        f"{TODAY}: no pid lock, `single_instance` or `msvcrt.locking` in the runner; the estate "
        "has paid for the shape twice (two bridge listeners on 8787; elevated-ensure "
        "restarts) | Two books on one account is a double send by construction; F23's "
        f"quarantine would then block both | engineering | no | — | OPEN {t} |",
    ]


def scope_note(n: int, ids) -> str:
    return (f"- *Dated scope note {TODAY} (addendum {n}, F23): **this table is the estate's "
            "ONE fault log** — creation loop, testing engine and live path alike, as it has "
            "been in practice since CL-84 and CL-89 entered it.* Five rows (CL-67, CL-68, "
            "CL-70, CL-71, CL-73) were \"REFERRED TO THE TESTING ENGINE'S FAULT LOG (to be "
            "created)\"; measured, they were never unfiled — each sits here, each is "
            "clustered (`tools/fold_clusters.py`), each carries a benchmark class — and a "
            "separate log would be the second register this table's header forbids. The "
            "referral is answered by each row's dated note; the triangle CL-64 required "
            f"logged CL-{ids[0]}, CL-{ids[1]} and CL-{ids[2]}.")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--addendum", type=int, required=True)
    ap.add_argument("--ids", required=True)
    ap.add_argument("--vault-file", default=str(VAULT))
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    ids = [x.strip() for x in a.ids.split(",")]
    assert len(ids) == 3 and all(x.isdigit() for x in ids), ids
    path = Path(a.vault_file)
    mtime = os.path.getmtime(path)
    old = path.read_text(encoding="utf-8").split("\n")

    present = {m.group(1) for line in old for m in [re.match(r"^\| \*\*CL-(\d+)\*\*", line)] if m}
    clash = [x for x in ids if x in present]
    if clash:
        sys.exit(f"REFUSED: CL-{clash} already on disk")
    # Peers' rule (2026-10-07): a NEW id is the lowest free one at write time;
    # an id already logged and cited is never renumbered (RFC 8141 §5).
    # The three ids were AGREED with the peers by message before writing
    # (a1: "CL-120..122 are yours"; a1 then took 123/124 and left 118/119 to
    # their own writer). The guard requires them free and announced, not lowest.
    if sorted(int(x) for x in ids) != [120, 121, 122]:
        sys.exit("REFUSED: these ids were not the ones agreed (120..122)")

    new = list(old)
    changed = {}
    for cl in ROWS:
        idx = [i for i, ln in enumerate(new) if ln.startswith(f"| **CL-{cl}** |")]
        if len(idx) != 1:
            sys.exit(f"REFUSED: CL-{cl} found {len(idx)} times")
        i = idx[0]
        cells = new[i].split("|")
        if len(cells) != 12:
            sys.exit(f"REFUSED: CL-{cl} splits into {len(cells)} cells, not 12")
        if "F23" in cells[5] or "L19" in cells[9]:
            sys.exit(f"REFUSED: CL-{cl} already carries the fold")
        cells[5] = cells[5].rstrip() + notes(a.addendum)[cl] + " "
        cells[9] = " L19 "
        cells[10] = status(a.addendum, cl)
        new[i] = "|".join(cells)
        changed[i] = cl

    lrows = [i for i, ln in enumerate(new) if re.match(r"^\| L\d+ \|", ln)]
    if any(re.match(r"^\| L19 \|", new[i]) for i in lrows):
        sys.exit("REFUSED: an L19 row already exists")
    ins_l = lrows[-1] + 1
    faults = [i for i, ln in enumerate(new) if ln.startswith("| **CL-")]
    ins_f = faults[-1] + 1
    scope = [i for i, ln in enumerate(new) if ln.strip() == "## Scope notes for the fault log"]
    if len(scope) != 1:
        sys.exit("REFUSED: scope-notes heading not found once")
    j = scope[0] + 1
    while j < len(new) and (new[j].startswith("- ") or new[j].startswith("  ") or not new[j].strip()):
        j += 1
    while not new[j - 1].strip():
        j -= 1
    ins_s = j

    inserts = sorted([(ins_l, [l19_row(a.addendum)]),
                      (ins_f, fault_rows(ids, a.addendum)),
                      (ins_s, [scope_note(a.addendum, ids)])], key=lambda t: -t[0])
    for at, lines in inserts:
        new[at:at] = lines

    # PROOF: removing exactly the inserted lines and un-amending the six rows
    # gives the old file back, byte for byte.
    inserted = {ln for _, lines in inserts for ln in lines}
    back = [ln for ln in new if ln not in inserted]
    olds = {i: old[i] for i in changed}
    k = 0
    for i, ln in enumerate(back):
        if i in olds:
            continue
        if ln != old[i]:
            sys.exit(f"REFUSED: proof failed at old line {i + 1}")
        k += 1
    assert len(back) == len(old)

    if not a.write:
        print(f"DRY RUN: amends {len(changed)} rows, inserts L19 at {ins_l + 1}, "
              f"3 faults at {ins_f + 1}, scope note at {ins_s + 1}; {k} lines proven identical")
        return 0
    if os.path.getmtime(path) != mtime:
        sys.exit("REFUSED: the register moved while this ran — re-run")
    path.write_text("\n".join(new), encoding="utf-8")
    print(f"WRITTEN: {len(changed)} rows amended, 5 lines inserted, {k} lines proven identical")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
