# R-F192 — a raw control byte in a text record, and the one rewrite that removes it (CL-736, CL-866, CL-867)

Session A15, worktree wt-A15, 2026-11-19. Cluster F192-LEDGER-NUL-BYTE, handed
from batch B-7 (Hussain, "yes"). CL-736 RULED by Hussain, *"yes"* (ledger note
under addendum 1255, "CL-736 RULED"): the one raw 0x00 byte of addendum 1241 is
rewritten to its four-character escape, every other byte kept; the build owes
(1) a commit-route guard refusing a control byte in a text record, (2) one
narrow stager allowance for that rewrite, (3) the rewrite applied through it,
(4) the same two bytes in the vault's CL-736 register row.

## 1. Route (R4)

**The claim, with its file and quote.** `MILESTONE_LEDGER.md` line 102760
(addendum 1241, commit 3077a2e2) holds the byte 0x00 where the text meant
`strip("\x00")`; the ruling note under addendum 1255 quotes the stager's refusal
of the remedy, `adaptive_apex/governance/ledger_stage.py` `prove_stageable`:
*"HEAD line(s) are not in the working tree and no struck correction keeps their
words"*.

**Step that answered: 1, our own measurement** (section 4). Step 2, the failing
thing's own docstring, gives the cause of the refusal: `classify_text_change`
(`adaptive_apex/health/checkers/architecture.py`) keeps a vanished line only
*"when its words survive in order in a new line carrying a strike or a
dated-correction mark"*, and a struck copy still carries the byte. Step 4, the
consumers: every session's line search of the ledger (GNU grep, ripgrep, the
session Grep tool), and the nightly append-only monitor that imports the same
classifier.

## 2. Differential

Two candidate gaps, and the evidence that separates them:

- **G-a: a WRITE-path gap** — the session's write tool turned the text `\x00`
  into the byte, so the fix belongs in the writers. Evidence against it as the
  whole gap: the replay (section 5) finds the same shape in five unrelated
  commits across three writers and two years of tools (`\b` turned into 0x08
  inside raw-string regexes, `C:\amos-backup` into `C:` 0x07 `mos-backup`).
  Writers are many and outside the estate (editors, agent tools, PowerShell's
  UTF-16 output); no one writer can be fixed.
- **G-b: a LANDING gap** — the commit route, the one door every byte passes,
  reads text records CR-folded and never looks at control bytes, so any writer's
  slip lands. Evidence for it: `adaptive_apex/governance/safe_commit.py` `plan`
  read bytes only for line endings (CL-755); nothing counted a control byte.
  **G-b is the gap; G-a is why it is needed.**

A third candidate, **G-c: the readers** (make every line tool read binary as
text, `grep -a`, `rg --text`), is rejected: the readers are not ours, and the
session Grep tool takes no such flag.

## 3. Gap

**What is missing:** (i) any refusal, on the commit route, of a raw control byte
a commit ADDS to a text record; (ii) any way for the ruled byte-only rewrite to
pass the append-only proof. **What the system does in their absence:** the byte
of 3077a2e2 landed silently and has stood five days; from it on, line tools read
the ledger as binary (section 4); and the ruled remedy could not land through
the route (W4), because the stager read the rewritten line as a HEAD line lost.

**What the mechanism does that the check does not require (R3):** the ruling
asks for a guard on "a text record" and an allowance in the stager. The build
(a) guards every TEXT path of both repositories the route commits (the vault
too, through `--repo`), not the ledger alone; (b) refuses only bytes the commit
ADDS, so the 1 + 2 + 3 bytes already standing are named, never a block; (c)
puts the allowance in the ONE classifier that the stager AND the nightly
append-only monitor both import, so the night after the rewrite reads GREEN and
not a false "history lost"; (d) prints an example line and the escape to write.

## 4. Own measurement (measured on this tree, 2026-11-19, at 43800e60)

- GNU grep 3.0: `grep -n "^## Addendum 411 "` (before the byte) prints the line;
  `grep -n "^## Addendum 1326 "` (after it) prints only *"Binary file
  MILESTONE_LEDGER.md matches"*.
- ripgrep 14.1.1 searching the directory: Addendum 411 found with *"WARNING:
  stopped searching binary file after match"*; Addendum 1326 returns NOTHING.
  The session Grep tool, path = the tree, glob = the ledger: *"No matches
  found"* for an addendum that exists. Every addendum from 1241 on was invisible
  to it.
- git reads the ledger as text (its binary sniff reads the first 8,000 bytes
  only; the byte is at offset 9,126,431), so `git diff` and the CL-103 proof
  never noticed.
- `git merge-file` refuses a file holding a NUL (exit 255; seen in this build's
  plants as *"git merge-file failed (255)"*), so the route's merge-forward
  (`commit_guard.sync_worktree`) cannot carry a peer's lines through such a file.
- Byte census of all 8,732 tracked files: control bytes in text suffixes only in
  `MILESTONE_LEDGER.md` (0x00 x1), six `.json` UTF-16 census artifacts under
  `artifacts/breaktest_provisionals_2026-10-14/` (deliberate evidence of
  PowerShell's UTF-16 writes), and three `.py` files (0x08 x2, x4, x20). The
  vault's 139 files: `05-build/open-items.md` (0x00 x2 in the CL-736 row, 0x08
  x2 at line 988) and `05-build/retired-items.md` (0x07 x1 at line 48).

## 5. Simulation leg — `scripts/mc_f192_control_bytes.py` (R24 literal; MC GREEN)

**REPLAY** of the guard over every first-parent commit (3,526 touching a text
path): it would have refused 18 (commit, path) pairs in 9 commits. **7 of the
9 are real defects** (3077a2e2 the ledger; 8eecb964a, 25e192e45, ce6ea44c9,
6c391fb62, c8df854d9 the backspace regexes); **2 are deliberate** (dd25f057b
and d9063b760, the UTF-16 census artifacts), which `--allow-control-byte`
lands with the path named in the message. False-refusal rate: 2 of 3,526
commits (0.06%), each answerable by one flag.

**WORLDS** on 84,861 real ledger lines, 2,000 worlds per seed, fixed seeds
20261119 and 20261120: I1 (planted byte refused), I2 (healthy twin quiet), I3
(escape-only rewrite kept), I4 (escape plus any one other character still lost)
— no failure on either seed. GREEN. The worlds check the research's scenarios
(section 6): every C0 byte the classes name, at every offset, including inside
an existing backslash sequence.

## 6. Research, graded

| Grade | Source | Finding | Scope |
|---|---|---|---|
| A | CPython's tokenizer (3.12+) raises SyntaxError *"source code cannot contain null bytes"* | a NUL is refused even by the interpreter; 0x08 is not, so a raw-string `\b` slip is silent | code files |
| A | GNU grep manual, "Usage / binary files": once NUL input is seen, grep treats the file as binary and *"suppresses output after null input binary data is discovered"* | the partial read measured in section 4 is documented behaviour, not a bug | every line tool session uses |
| A | git source, `xdiff-interface.c` `buffer_is_binary`: NUL within the first 8,000 bytes (FIRST_FEW_BYTES) | why git kept reading the ledger as text and the CL-103 proof never noticed | git |
| A | RFC 8259 §7: control characters U+0000-U+001F *"MUST be escaped"* in JSON strings | the escape form is the standard remedy for a control byte in a text format; already the estate's ground in `adaptive_apex/governance/jsonl_rows.py` (CL-544) | JSON stores |
| A | CommonMark spec 0.31, §2.3 "Insecure characters": U+0000 *"must be replaced with the REPLACEMENT CHARACTER"* | Markdown itself treats a NUL as content to replace, never to keep | `.md` records |
| B | ripgrep GUIDE, "Binary data" (BurntSushi; sells nothing, the author documents his own tool): directory search *"stop[s] searching a file once a NUL byte is seen"*; an explicitly named file has NULs replaced | exactly the split measured: the named-file read works, the directory read (the session Grep tool's) goes silent | session search |
| B | PEP 8 "Code lay-out": *"Python accepts the control-L (i.e. ^L) form feed character as whitespace"* — **the source that argues the other way**: a control byte CAN be meant in a text file | why the guard refuses only ADDED bytes and carries a named override, and why the census found no FF at all (so refusing a new one costs nothing measured) | `.py` |

*Limit, stated:* the quotes above are given from the documents as this session
knows them and were NOT re-fetched in this build; the two that carry the
decision (grep's and ripgrep's binary handling) are each reproduced by our own
measurement in section 4, which is what the build stands on.

Decided on A (the readers' documented behaviour and the escape remedy); B shaped
the scope (named-file vs directory search; the legitimate form feed).

## 7. Reconciliation

- **Code** (what runs): the route read bytes for EOL only; the classifier knew
  strikes and dated marks, not byte rewrites; the monitor and the stager share
  that classifier.
- **Vault / ruling** (what was intended): the CL-736 ruling asks for the escape
  rewrite and an allowance in the STAGER.
- **Research** (what is known): the escape is the standard remedy; the readers'
  partial results are documented behaviour.
- **Where two disagree, and why:** the ruling names the stager, but the stager
  does not own the rule — it imports `classify_text_change`, as does the nightly
  `AppendOnlyMonitor`. An allowance placed in the stager alone would land the
  rewrite and then read RED in the next night's append-only receipt (an unbuilt
  consequence of the ruling's wording, not a disagreement of intent). The
  allowance is placed in the shared classifier, which the ruling's own words
  ("one narrow stager allowance") cover, since the stager's proof IS that
  classifier.

## 8. Classification

Not money, not a venue order, not the universe or compliance, not a §51 or
§46.3 amendment. **The append-only rewrite is RULED** (CL-736, cited above), so
it is not parked. No NEW NUMBER enters a decision path: `TEXT_SUFFIXES` and the
control set are a guard's scope, chosen a priori (section 6) and measured
(section 5). CL-866 (code bytes) and CL-867 (vault register bytes, neither
register an S6 append-only record) need no ruling.

## 9. Pre-mortem — assume this failed in a month: why?

1. **A legitimate control byte is refused and a session strips it to land.** The
   override exists and is named in the refusal; the replay prices it at 2 of
   3,526 commits.
2. **A UTF-16 text file is committed.** Every other byte is 0x00; the guard
   refuses it as text. That is the right reading (grep cannot read it either);
   the flag names it.
3. **The allowance is widened by a later edit to excuse a word change.** I4 of
   the MC gate and `test_twin_the_escape_with_any_other_change_is_still_lost`
   fail on that edit.
4. **A writer outside the route** (the door, a daemon) writes a control byte into
   a live store. The guard sees commits only; the live stores left git
   (CL-167) — that remains `jsonl_rows`' reading (CL-544), not this guard's.

## 10. Break-test before adopting

- reused holdout: none; the replay is the whole history, the worlds are fresh
  draws per seed.
- hindsight labels: the 7-of-9 "defect" labels are each checked against the
  file's own intent (a raw string meant to hold `\b`; a quote of `\x00`).
- small N per cell: the replay's refusals are 9 commits, reported whole, not a
  rate claimed beyond them.
- uncounted trials: two seeds fixed, one fresh by flag; no other variant run.
- cost differences: none (no cost figure moves).
- a settled ruling it re-opens: none; it applies CL-736 as ruled.
- an existing module it duplicates: `jsonl_rows` (CL-544) reads NUL TAILS of
  machine stores at read time; this guards text records at commit time — two
  different moments, no shared code to reuse beyond the idea, recorded here.

**Agreement:** the three legs agree that the gap is the landing, not the
writer: the graded sources say the readers' partial results are by design, the
own measurement shows them on the ledger and in the session Grep tool, and the
replay shows the route let the same class of byte through nine times. They
disagree on one point, recorded in section 7: the ruling places the allowance in
the stager, and the code shows the stager's rule lives in the classifier the
nightly monitor shares; the build follows the code.

## 11. Built

`adaptive_apex/governance/safe_commit.py` (`TEXT_SUFFIXES`, `ControlBytes`,
`control_byte_change`, the refusal in `plan`); `tools/safe_commit.py`
(`--allow-control-byte`); `adaptive_apex/health/checkers/architecture.py`
(`CONTROL_BYTE`, `escape_controls`, `escaped_controls`, the allowance in
`classify_text_change`); `adaptive_apex/governance/ledger_stage.py` (`_tally`
counts the rewrite as a correction); `tests/test_f192_control_bytes.py`
(15 tests, 7 plants RED on the parent, each with a GREEN twin);
`scripts/mc_f192_control_bytes.py`. Applied: the ledger byte (line 102760);
the 26 backspace bytes of CL-866 rewritten to `\b`, the strategy-library test
seen to read 4 ids in the module and 42 in a planted transcription (0 and 0
before); the vault bytes of CL-736 and CL-867.
