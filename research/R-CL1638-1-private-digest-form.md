# R-CL1638-1 — what may a `private_id` finding carry in place of the account id? (F280 / CL-1638, session A2, 2026-12-24)

**Four-step: step 1 of 4**

**The ask.** CL-1638 was BUILT at 2a24301e (ledger addendum 1999) on Hussain's "do it" at A2's terminal
(2026-12-23 ~23:37Z): a `private_id` / `private_id_message` hit and its `Acknowledged` entry now carry NO digest
(`value_sha256` is ""). The FORM chosen, no digest rather than a keyed one, was self-resolved by A2 as
PROVISIONAL R-CL1638-1; his "do it" was the word to apply the build after the 05:30Z push, not a confirm of that
reading (amos-assistant, 2026-12-24 ~01:10Z). The build's own note (`research/R-CL1638-private-id-digest.md`)
was written as a drill note, not as four steps, so `tools/ask_readiness.py` cannot read it. This note runs the
four steps on the one question the confirm needs, in order. It does not re-open CL-1638's defect (a plain
sha256 of the id is the id): that is settled by its own route and needs no ruling. S11 throughout: the value is
never written here, nor any digest or prefix of it.

## 1. Step 1 — each option broken alone, on our stores

**Measured on this tree (wt-A2, 2026-12-24 07:24Z), read-only**, by
`research/data/R-CL1638-1/measure_options.py` (record `research/data/R-CL1638-1/options_2026-12-24.json`),
over synthetic candidates of the id's shape (a letter and eight digits, 10^8 candidates); the live value is read
only to COUNT where it occurs, through `backup.private_values` of the live tree.

| Option | What a finding carries | Search of the whole 10^8 space, this machine | Measured cost on our stores |
|---|---|---|---|
| D | plain sha256 (the form before 2a24301e) | 78.3 s on one core; 1.2 s across 64 cores | none to carry; reversible by anyone holding the tree |
| A | HMAC-SHA256 under a secret key | without the key: no search; WITH it: 228.6 s on one core | a new secret; 29 of 32 worktrees carry no `.env`; 3 entries to re-key on rotation |
| B | slow unkeyed KDF (scrypt, N=2^14, r=8, p=1) | 0.045 s per hash: ~1,246 h on one core, ~19.5 h across 64 cores | no secret; argon2 is importable here too |
| C | nothing (`""`); the location alone | nothing to search | 1 distinct armed value in the live tree; each ACK line carries exactly 1 |

**D — keep the plain sha256.** *Broken alone:* the digest IS the value. The whole space falls in 78 s on one
core of this machine, 1.2 s on all of them, so every `Acknowledged` entry and every gate record that carried it
re-published the id to anyone reading the tree. It also blocks every future mask: a cleaned tree would still
disclose the id through code. It is the defect CL-1638 names; kept only as the control.

**A — a keyed digest (HMAC-SHA256), key held where the value is held (the live tree's `.env`).** *Broken
alone:* it keeps a value-exact acknowledgement, and without the key nothing can be searched. But it creates a
second secret whose loss or rotation leaves all 3 private-kind entries unmatched, so the night's backup REFUSES
until each is re-keyed and re-ruled; and a key once read turns it back into D (228.6 s on one core). 29 of the 32
worktrees of this repository carry no `.env` (by design: a worktree carries no link onto the live stores), so
G4's private-kind matching, its tests and the gates could not compute the digest outside the live tree: the
sealed suite and every builder's tree would see a different G4 from the nightly's.

**B — a slow unkeyed KDF (scrypt; argon2 is importable).** *Broken alone:* no secret to hold or lose. But the
space is small enough that slowness is a delay, not a mask: ~19.5 h across this machine's 64 cores at these
settings, less on a GPU; and every G4 run and every test pays 0.045 s per armed value per hit. It cannot be
called "withheld": it only moves the search from a minute to a day.

**C — no digest for the private kinds; exactness from (commit, path, line, kind).** *Broken alone:* nothing is
carried, so nothing can be searched, lost or rotated. What it gives up is WHICH armed value matched a line. On
our stores that is empty: the live tree arms exactly 1 distinct value (the config key is null since O2; the
`.env` holds it), and each of the 3 private-kind ACK lines carries exactly 1 armed value, its neighbours 0. A
commit's line is immutable, so (commit, path, line, kind) names one text forever. The residue: if a second,
different private value were ever armed and later appeared on an already-acknowledged line, that line would stay
acknowledged for it; both values would be the same owner's ids on a line already published.

**Common to every option:** none changes what G4 refuses (any armed value on an added line still refuses
unless that exact location is acknowledged), and none rewrites what history already holds (S6; the remote
already holds the value, R-CL1629-1 step 1).
