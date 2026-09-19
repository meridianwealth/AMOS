# R-RULINGS-BREAK — the nine rulings of 2026-09-18/19, break-tested after the fact

Filed 2026-09-19 on Hussain's instruction: *"make sure you break test my
rulings as well. I don't want a wrong fix to exist in the UI because my ruling
on a design/code piece was taken as gospel."* A ruling settles the question;
it does not make the fix correct. Each ruling below is tested against the
estate's own laws (charter law 1, [SIM] discipline, R1 provenance, ARCH-06
§46.3) and against evidence measured today — lie / die / drift — and the
verdict says whether the fix as BUILT was right, wrong, or right with a gap.

| Ruling | Verdict on the fix | What the break-test found |
|---|---|---|
| **E1** ratify removal + repair | right, one gap **fixed** | The repaired check is named "fixture receipts [SIM]" and read a probe row; the four FIXTURE receipt rows themselves carried no `sim` flag (measured: `sim: null`) — synthetic values unflagged, against the [SIM] law. Now `sim:true` on all four; the check's name is true of the rows it is named for. |
| **E2** "genuine invariant; make it say so" | **wrong as first built — fixed** | Taken literally, "an unchanged seq is a note" made a genuinely STUCK emitter read GREEN forever with a note — the exact case P1 exists to catch. Fixed: unchanged is benign only while the emit is fresh (younger than 2× its own cadence, the page's own STALE line); unchanged AND stale is RED. Measured both ways: fresh+unchanged GREEN with note; stale+unchanged RED. |
| **E3** route to the owning page | right | The routed tiles were claim tiles (money, pace, status); provenance popovers (`sref`) stay as explanation. Keyboard reachable. No lie introduced; the popover's one-line answer is on the destination page. |
| **E4** the emit's absences | right, one honesty gap **fixed** | "Absences the emit declares" is a LEXICAL scan of the emit's strings; a phrasing it does not know is missed. The row now says so, so a reader cannot take it as complete. `LGONE` and the vault walk halves are exact. |
| **CR-028** tester enum in the schema | right, with a consequence stated | The enum turns a NEW tester state into a `check_contract` RED (enum violation) — by design: the contract governs, a new state is a CR. The default `T1 paper` for a registry row with no T2 record is a documented reading of the registry (admission to paper), not a guess about the strategy. Three enum members (`PROMOTED`, `DEMOTED`, `HOLDING`) have no writer; an enum is the allowed set, not a claim of occurrence — noted, not a defect. |
| **CR-029** keep the overlay keyed; allow a body route | right, one **R1 violation fixed** | C-4.1's `key_basis` quoted a sentence as §43's that is NOT in §43 (it was this estate's own KC4/SPA pointer) — a fabricated basis. Now labelled INFERRED with the honest nearest text; the key stays on the section that owns the gates. The other 12 bases were re-read against their vault lines and hold. The body route: traversal refused by realpath, `.md` only, read-only, never cached in `L`; body fetched once per note per load. C-5.2's retirement follows the CR's own text. |
| **CR-030** inputs / hash / one-date asOf | right | `inputs.recent[].what` is the bounded payload of a UI-signed input; the only object kinds are preferences, rulings, orders, plans — no credential path exists into that ledger. Hash is the chain's own, never recomputed. |
| **C7** earned = the T2 gate's viable ceiling | right | The envelope emitter's viable token is `"open"` (read from `_envelopes`, not assumed) and the bind keys on it. Every class reads £0 today with the gate's basis; the use% fraction is declared a priori and labelled. B-036's structured plan schema stays open — the ruling did not touch it. |
| **C8** read-only replay per door | right, one **invention fixed** | The KC doors' thresholds had been paraphrased from their names ("KC1 risk ratio vs benchmark") — invention. They now point at their owner (`research/robustness_gate`) without restating a threshold. The ±1-step replay stays stated as not computable (verdicts, not values, in the judged rows) — C8b. |

**Two rulings needed a correction to the fix; three needed an honesty
label; four held as built.** No ruling was wrong as a decision; two were
wrong as implemented when read literally — which is the case this document
exists to catch.

Gates after the fixes: sweep 306/0 · audit GREEN · mc_adapter GREEN ·
check_contract GREEN twice with the E2 note · `check_invariants` RED on a
planted stale emit · mc_render (rerun below).
