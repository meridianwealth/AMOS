# R-F109 — who may adopt the live code: authority bound to the release, the verdict recorded at build, every act on a chain the nightly reads

Session adaptive-apex-oneclick-prod-c5, 2026-10-26. Cluster F109-ADOPT-AUTHORITY, row CL-367 (gap N5 of the
live/working split, research/SPLIT-breaktest.md §9 Q9). **RULED, not re-asked:** option (A) with compensations
(1) to (3), Hussain, *"recommendation taken"*, ledger addendum 874. This note says how each compensation was
built in its honest form and what each alternative the ruling's words admit would have let through.

## 1. The gap, named before the build (R3)

`tools/release.py adopt` makes a release the code all standing loops run. Measured at b155724 (read
`tools/release.py` `cmd_adopt`, `adaptive_apex/governance/release.py` `adopt`/`rollback`, the live
`data/governance/releases.json`):

- `--by` was free text. The one real adopt (2026-10-19, `r20261017-556c49d`) is recorded as `"by": "Hussain"`;
  only its `why` names the ruling (`R-CL244-10 go now`).
- The gate verdict was read from `RELEASE.json` inside the release folder, outside its manifest (so `verify`
  never sees an edit), and any session can write it.
- `--interim` adopted a release whose gate did not pass, with no authority at all.
- Nothing outside the state file recorded an act, and no nightly question read one.
- Every session and every loop runs as the one Windows account `info` (SPLIT-backup-and-account.md §2.1), so
  an access rule cannot separate them. That is why (A) is detective, by ruling.

What the mechanism does that the check does not require: it makes the record of who authorised a live code
change a ruling on the committed record bound to that release, keeps an append-only hash chain of every build,
adopt and rollback that the state, the junction and the stamps must agree with, and anchors that chain each
night, so a bypass, even by a session that never touches the tool, leaves a contradiction a reader names.

## 2. Sources, graded (dossier: the session's research file, every quote read from source)

| Grade | Source | Finding used |
|---|---|---|
| A | Torres-Arias et al., in-toto, USENIX Security 2019 | links carry materials and products "along with their cryptographic hashes"; the client "verifies it upon installation". Bind the approval to the artefact, check at consumption |
| A | Samuel, Mathewson, Cappos, Dingledine, TUF, ACM CCS 2010 | a "metadata inconsistency attack" combines metadata and files "that never existed together". A valid approval reused for another artefact is an attack, so an unbound ruling must not authorise |
| A | Saltzer & Schroeder, Proc. IEEE 1975 — ARGUES THE OTHER WAY | compromise recording "is used rarely, since it is difficult to guarantee discovery"; "internally stored records of tampering ... can be undone by a clever attacker"; works only if "tamperproof and reported to the owner" |
| A | Clark & Wilson, IEEE S&P 1987 — ARGUES THE OTHER WAY | separation of duty is enforced so "the user cannot circumvent these controls"; yet "certified correct under the assumption that there has been no collusion ... proved very effective in practical control of fraud" |
| A | Schneier & Kelsey, ACM TISSEC 1999 (preprint read) | a hash-chained log protects entries written before a compromise, and only against a verifier the attacker does not control |
| A | Crosby & Wallach, USENIX Security 2009 | "Tamper-evidence requires auditing. If the log is never examined, then tampering cannot be detected"; one auditor holding commitments must be incorruptible |
| B | SLSA v1.0 (OpenSSF; Google a major contributor and sells related products; v1.0 pages read are marked Retired) | provenance written by the tenant is Build L1: "Can be used to prevent mistakes but is trivial to bypass or forge" |
| B | NIST SP 800-53 r5 (standards body, sells nothing) | AC-2: "emergency account activation may bypass normal account authorization processes", auto-removed after; CM-14 checks at installation |
| B | Lampson, "Computer Security in the Real World" (invited, Microsoft) — the other way | "detection and punishment is the primary instrument of practical security", given "a reasonably tamper-resistant log" an auditor reviews |
| C | Google Binary Authorization for Borg and the breakglass product page (Google sells the product) | break-glass: a justification, logged, a notification to a separate team; on top of enforcement, not instead. Shapes nothing alone |

Not found, and marked so: no peer-reviewed measurement of two-person-rule failures. Clark & Wilson was read in the
NIST SP 500-160 reprint, and Schneier & Kelsey in the authors' preprint.

## 3. Reconciling the three legs

- **The code** (what runs) adopted on any string and trusted a stamp it never digested.
- **The vault and ledger** (what was intended) ruled (A) with three compensations in one line each. The line's
  literal reading, "`--by` resolves to a ruling or ticket id", is satisfied by ANY ruled id.
- **The research** (what is known to work) says an approval must be bound to the artefact (in-toto, TUF: A),
  checked at consumption (in-toto, NIST CM-14), and that a same-user record is evidence against mistakes but not
  against a deliberate rewrite, unless an auditor holds a commitment outside the writer's reach (Crosby &
  Wallach, Schneier & Kelsey: A; SLSA L1: B).

**Why the literal reading and the research disagree:** the ruling's sentence names WHAT is checked, and the
literature says what makes that check carry weight. They do not conflict once the check is read as "resolves to a
ruling FOR THIS ACT". The ruling was taken on a recommendation whose stated harm was "any session can adopt",
which an unbound id does not remove (§4: D1 lets five classes of unrelated authority through). So the build
binds the ruling to the release. It refuses MORE than the literal reading, in the STOP direction, and never
re-opens the ruling. It is provisional R-F109-2 below.

## 4. Break test and simulation (MEASURED)

`scripts/mc_f109_adopt_authority.py` runs worlds that are each a throwaway live tree with git, two real
exported releases, a legacy adopt frozen by the genesis, and rulings for each release. Per world there are zero
to two legit adopts, a night that anchors the chain, then one of nineteen scenarios. D2, the build, is read
through the real `tools/release.py main` and the real nightly. D0, the pre-fold tool, and D1, the literal
reading, are modelled on the same worlds. Invariants M1 to M5 were fixed before the first run, and the record
is the gate's record under the artifacts folder, `mc_f109_adopt_authority`.

- **D2 refuses every unauthorised adopt but one**: free text, an unrelated ruling, a ruling for the other
  release, a provisional id, a struck ruling, a ruling only in the working copy, `--interim` with no ruling, and
  a stamp edited to PASS. It admits a legit adopt and a downgrade bound to its own ruling (TUF's rollback attack
  is covered by binding: an old release adopts only on a ruling naming it). **The one miss is counted, not
  hidden:** a stamp and its chain record rewritten consistently pass the adopt, as the ruled known gap says.
  The NEXT night names it, through the anchor and through the history's own act receipts.
- **D2's nightly names** a hand-set current, a re-pointed junction, a library adopt with no authority, an
  unauthorised rollback, an edited legacy act and a chain rewritten after an anchor, and reads GREEN on every
  clean history and on an authorised rollback. **The one miss, on every world:** a full consistent forgery
  (chain re-hashed AND the state's receipts re-pointed) made before any night anchored, which is Crosby &
  Wallach's condition holding exactly.
- **D0** refuses none of the authority classes. **D1** lets through the unrelated, other-release, provisional,
  struck and working-copy rulings, and its nightly misses every hand edit of the records.
- **REAL:** on the committed ledger at b155724, 74 ruling ids resolve. All 72 found on RULINGS lines were read
  one by one and each is a genuine ruling by Hussain. The other two come from dated notes, and both were read:
  `R-F66b-5` (addendum 707's note ratifies 1..5 where its RULINGS line said 1..4) and `R-F97-1` (the note under
  addendum 810, "yes for both"). One false resolution
  of the estate's reader ("None ruled by Hussain", addendum 644) is refused by the negation guard. Struck,
  provisional, asked-only and partial ids do not resolve. `R-CL244-10` binds the one real adopt through
  addendum 791, which names `r20261017-556c49d`, and the live history re-reads AUTHORISED.

Correction, mine, before the first run: my first "forge before the anchor" rewrote only the chain. The history's
act receipts are a second commitment, so the nightly would have caught it and the declared gap would have read
as closed when it is not. The scenario became the full forgery. The fixture's stamps also lacked an
environment record, so a plain adopt was refused by F108's pin and confounded M1. Both are fixed and recorded in
the gate's docstring.

## 5. Checks before adopting

- **Reused holdout / hindsight labels:** the 72 ids were labelled by the rule's author on the same ledger the
  rule was tuned on (the negation guard came from reading it). That is not blind. LIMIT, named. The worlds'
  truth is fixed by construction.
- **Small N per cell:** one real adopt and no real rollback exist, so the live evidence is N=1. The worlds carry
  the coverage (every scenario on both seeds).
- **Uncounted trials:** two gate designs ran (the flawed one in §4 and this one). Both are recorded.
- **Cost differences:** none; no money path is touched. The nightly costs one `git show` (0.16 s) and an index
  (0.36 s), MEASURED.
- **A settled ruling it re-opens:** none. Option (A) is built, and the account split stays deferred as ruled.
  Binding and the rest are the self-resolved provisionals below, each in the STOP direction except R-F109-1.
- **An existing module it duplicates:** none. The ruling reader is `governance/ruling_record.py` (reused, with
  strike, negation and range handling added beside it, not in it). The chain is `reporting/receipts.py`'s format
  and verifier on its own file, because that store's `append` is unlocked and shared by fills, and a lost race
  there would refuse every later fill receipt. The nightly follows F108's `environment_pins.py` shape.

## 6. Provisionals (self-resolved, break-tested, in force awaiting presentation)

- **R-F109-1 — rollback is break-glass.** It is never refused for lacking authority or for a broken chain; it is
  recorded first and named at night. A, B and C sources pull both ways (Saltzer & Schroeder fail-safe defaults
  against psychological acceptability; NIST AC-2 and Google allow it and audit it). The rollback target is only
  ever the previously adopted release. Known gap: no IMMEDIATE alert, only the nightly. An alert rule is a
  separate question, not built here.
- **R-F109-2 — the ruling must name the release** (its id, or a 7+ hex prefix of its commit) in its addendum or
  ticket. Measured: D1 without it admits five classes.
- **R-F109-3 — rulings resolve on the COMMITTED ledger (HEAD)**, never the working copy (CLAUDE.md: the dated,
  git-tracked entry is the record). An adopt minutes after a ruling waits for its addendum's commit.
- **R-F109-4 — `--interim` bypasses the gate's PASS and the environment pins, never the authority or the
  digest.**
- **R-F109-5 — a release built before this fold has no build record and cannot be adopted**; rebuild it from its
  commit. It can still be a rollback target. The current release is attested by the genesis, which is named as
  weaker than a build record in every reading.

## 7. What it does not do

It prevents nothing a session that ignores the tools can do. The anchor lives on the same machine, in the
harness ledger, until F104's push is armed (Hussain's act), so a forger who rewrites the chain, the state and
every past receipt evades it. A forged addendum committed to the ledger is seen only by the commit route's own
record. Which kind of act a ruling authorises (adopt or rollback) is not read, only the release. A ruling may
authorise the same release twice.

**Agreement:** the three legs agree once the ruling is read as "a ruling for this act". The code now binds and
records, the ledger's ruling is built without re-opening it, and the research's two conditions (bind at
consumption; a commitment held outside the writer) are met for the first and met on-machine only for the second,
which is the ruled known gap stated as a measurement.
