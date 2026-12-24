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

## 2. Step 2 — sources, fetched and quoted from full text

**Four-step: step 2 of 4.** Fetched 2026-12-24 ~07:30Z, whole documents, text extracted locally with pypdf
(PDFs) or from the page HTML; every quote below is checked against that text by
`research/data/R-CL1638-1/quote_check.py` (record `quote_check.out`, which carries each document's sha256).

| # | Source | Grade | Full text | Bears on |
|---|---|---|---|---|
| S1 | Garfinkel, Near, Dajani, Singer, Guttman, *De-Identifying Government Datasets: Techniques and Governance*, NIST SP 800-188, September 2023, doi 10.6028/NIST.SP.800-188, https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-188.pdf (122 pp.) | B (standards agency, public-comment review, sells nothing; not a replicated study) | yes | D, A, B against C |
| S2 | EDPB, *Guidelines 01/2025 on Pseudonymisation*, adopted 16 January 2025, version for public consultation (46 pp.), https://www.edpb.europa.eu/system/files/2025-01/edpb_guidelines_202501_pseudonymisation_en.pdf | B (EU regulator's guidance, sells nothing; a consultation draft, not final) | yes | D, A, B; what a keyed form must keep secret |
| S3 | Google Ads Help, "About the customer matching process", https://support.google.com/google-ads/answer/7474263?hl=en | C (vendor; sells ad matching on hashed identifiers) | yes | **argues the other way**: plain SHA-256 as security |
| — | ENISA, *Pseudonymisation techniques and best practices*, November 2019 | **NOT USED**: the English PDF returned HTTP 404 at three addresses and then 429 (rate limited), 2026-12-24 | (B) | the build note's S1 read it only through a summarising proxy; nothing here rests on it |
| — | Demir, Kumar, Cunche, Lauradoux, "The Pitfalls of Hashing for Privacy", IEEE COMST 20(1) 2018, doi 10.1109/COMST.2017.2747598 | **NOT USED**: not fetched (bot challenge at every route, 2026-12-23) | (would be A) | nothing here rests on it |

**S1, NIST SP 800-188, §4.3.1 (techniques for direct identifiers), verbatim:** *"Masking. Replace identifiers
with a repeating character, such as XXXXXX or 999999."* and, of a keyed hash: *"The hash key should have
sufficient randomness to defeat a brute force attack aimed at recovering the hash key"* and *"Hashing without a
key generally does not confer security because an attacker can brute force all possible values to be hashed."*
**§4.3.2, verbatim:** *"errors in procedure or the release of the key used in the encryption or hashing operation
can compromise identities for the entire dataset. There is no way to verify that a key has not been released."*
and *"If a hashing key is not used or is discovered by an attacker, it is possible for an attacker to perform a
brute force search and determine the original values of identifiers that have been hashed."* and *"the use of
encryption or hashing to protect direct identifiers is not recommended"*.
Scope: government datasets released to the public; the account id is a direct identifier in exactly its sense.

**S2, EDPB Guidelines 01/2025, ¶88, verbatim:** *"the transformation needs to involve information that the
pseudonymising controller keeps secret and an unauthorised person cannot use."* and *"In order to limit the
likelihood of a successful guess or brute-force searching, the secrets should have sufficient entropy."*
**Footnote 23:** *"if you know the transformation is merely a SHA256 hash of a name, you could apply this to all
names you have elsewhere and then see which hashes match in the pseudonymised dataset."* **¶89:** *"If hash
functions are used as building blocks for the cryptographic one-way functions used in the pseudonymising
transformation, then it is advisable to use specialized hash functions designed for secure password
authentication."* **¶107:** *"it must not be possible with reasonable effort to reverse the chosen pseudonymising
transformation based on its output alone."* **¶108:** *"this confidentiality requirement holds for all types of
pseudonymisation secrets"*. Scope: pseudonymised data a controller must still LINK back to a person; it does not
weigh dropping the identifier.

**S3, Google Ads, verbatim (the other way):** *"To keep your data secure, you can hash your customer data
yourself using the SHA256 algorithm, or Google Ads will hash the data for you using the same SHA256 algorithm,
which is the industry standard for one-way hashing"*. Scope: the page's own use is MATCHING against a party that
already holds the identifiers (*"Google Ads will compare each hashed string on your customer list with the hashed
string for email address or phone number of Google accounts"*); it claims nothing against an outsider who
enumerates a small space, and the seller's interest is in customers uploading.

**What the sources say of each option.** D: S1 §4.3.1 and S2 ¶88 / fn 23 reject an unkeyed hash of a guessable
identifier outright; only S3 calls it secure, for matching. A: S1 and S2 both make a keyed form depend on a
secret of sufficient entropy kept apart, and S1 §4.3.2 says its release compromises every identity and cannot be
detected. B: S2 ¶89 advises password-hashing functions as a building block INSIDE a keyed transformation, not as
a substitute for the secret (¶88). C: S1 §4.3.1 lists masking, removing the identifier, as a technique in its own
right, and §4.3.2 recommends against encryption or hashing of direct identifiers.

**Graded leg:** S1 and S2 are B, read in full; S3 is C and is never leaned on. No A source was read in full.

## 3. Step 3 — refined, and the recommendation

**Four-step: step 3 of 4.**

**Refined against step 2.** D is out on every source but S3, whose scope (matching with a party that already
holds the value) is not ours. B is out: S2 ¶89 offers slow hashing only as a part of a KEYED transformation,
never in place of the secret (¶88), and step 1 measured it as a delay (~19.5 h across 64 cores). That leaves A
against C, and they differ on one thing: whether the estate needs to know WHICH value matched a line.

- **A** answers that, at the price S1 §4.3.2 names (a released key compromises every identity, undetectably) and
  the price step 1 measured (a second secret; 29 of 32 worktrees cannot compute the digest, so G4's private-kind
  matching would differ between the live tree and every builder's and sealed tree; 3 entries to re-key and
  re-rule on rotation, the backup refusing meanwhile). S2 ¶108 extends the confidentiality duty to the key itself.
- **C** does not answer it, and on our stores nothing asks it: one distinct value is armed, and each acknowledged
  line carries exactly one (step 1). It is S1 §4.3.1's masking applied to the finding's record: the identifier is
  removed, not transformed, so §4.3.2's recommendation against hashing direct identifiers is met by construction.

**RECOMMEND: C, as built at 2a24301e — a `private_id` / `private_id_message` finding and its `Acknowledged`
entry carry no digest (`value_sha256` is ""), and `validate_acknowledged` refuses a private-kind entry that
carries one.** Confirm R-CL1638-1 as PROVISIONALLY built.

**Why.** (a) Nothing carried means nothing to search, lose, rotate or leak (step 1; S1 §4.3.2). (b) Exactness is
kept: a commit's line is immutable, so (commit, path, line, kind) names one text, and an entry still passes only
that location (CL-727's exactness, moved from the digest to the location for these two kinds only). (c) G4 reads
the same in every tree: no key is needed to match an entry. (d) The only thing given up, which value matched, is
empty on our stores today.

**The residue, stated:** if a second, different private value were ever armed (a second account) and appeared on
an already-acknowledged line, that line would stay acknowledged for it (two values on one line yield two
identical hits, `backup.scan_patch_hits`). Both would be the owner's own ids on a line already published. The gate
counts the armed values on each acknowledged line so the record shows the residue is empty today; a second
account is a change of the armed set and would be its own row.

**Alternative: A,** if he wants value-exact acknowledgements for a future with more than one private value,
accepting a second secret held beside the first, a G4 that only the live tree can run in full, and a refusing
backup on any key loss until re-ruled.

**What this does not do:** it recalls nothing. The digest prefixes already in history (two `artifacts/` records,
three research files, one fault draft, ledger addendum 1972) stay where S6 keeps them; the remote already holds
the value itself (R-CL1629-1 step 1).

## 4. Pre-registration (committed before any gate code)

**Gate:** `scripts/mc_r_cl1638_1_form.py`, committed ALONE after this section and not edited before the
results. It imports the BUILT guard (`adaptive_apex/governance/backup.py` at the run's HEAD) and runs:

- **(a) healthy (the recommendation, C as built):** (a1) every private-kind entry of `backup.ACKNOWLEDGED`
  carries `""` and `validate_acknowledged` passes the whole list; (a2) a synthetic patch carrying a SYNTHETIC id
  of the live shape (a letter and eight digits, drawn from the seed, never the live value) yields a `private_id`
  hit whose `value_sha256` is `""`; (a3) exactness on the real history: for each private-kind entry, its commit
  is scanned alone with `backup.scan_range(repo, [commit + "^!"], private)` (private armed from the live tree,
  in memory only) and the entry acknowledges exactly the hits on its own (path, line), while three perturbations
  of it (line + 1, another path, another commit) acknowledge none of that commit's hits; (a4) the residue count:
  the number of armed values on each acknowledged line, PASS iff every count is 1.
- **(b) red plants:** (b1) the D form: the synthetic id's plain sha256 is searched over a 10^6-candidate block of
  its shape that contains it at a seeded position; PASS iff the search RECOVERS it (the gate can see
  reversibility), with the time recorded; (b2) a private-kind `Acknowledged` entry carrying a 64-hex digest;
  PASS iff `validate_acknowledged` refuses it; (b3) a shape-rule entry (`assignment`) with `""`; PASS iff
  refused (C did not loosen the other kinds).
- **(c) A's rotation cost, recorded, not scored:** the three private-kind entries re-keyed under an HMAC key k1,
  then matched under k2; the count matched is recorded (expected 0).
- **(d) leak:** PASS iff no armed live value, and no 8-or-more hex prefix of any armed value's sha256, occurs
  in the gate's output or record.

**Decision rule.** If (a), (b) and (d) all PASS, the recommendation stands as stated in step 3 and the ask is
sent. If (a1)-(a3) fail, the built code does not do what step 3 says: the ask is NOT sent, the defect is reported
and fixed first. If (a4) fails (a line carries two armed values), the residue is not empty and step 3 is restated
before any ask. If (b) fails, the gate cannot tell and the ask is held. (c) never decides.

**Record:** `artifacts/R-CL1638-1/gate_<run day>.json`. Seeds: R24 literal, fixed 1638 and the run day as
YYYYMMDD as the fresh seed (the synthetic id and its position in the search block only); both runs recorded.

## 5. Results (under the pre-registration ce1cf2f8; gate 5adfad8a committed alone)

Run 2026-12-24 ~07:55Z from the committed gate, on this tree's HEAD (the guard as built at 2a24301e), both
seeds: `artifacts/R-CL1638-1/gate_fixed1638.json` (seed 1638) and `artifacts/R-CL1638-1/gate_20261224.json`
(fresh, 20261224). **Verdict PASS on both.**

| Arm | Seed 1638 | Seed 20261224 |
|---|---|---|
| (a1) private entries carry "" and the list validates | PASS | PASS |
| (a2) synthetic private hit carries "" | PASS | PASS |
| (a3) each entry acknowledges exactly its own hits; line+1, path, commit perturbations acknowledge none | PASS (3 of 3 entries) | PASS (3 of 3) |
| (a4) armed values on each acknowledged line | 1, 1, 1 | 1, 1, 1 |
| (b1) plain sha256 recovered by search | yes, 0.228 s into its block (~51 s for 10^8 on one core) | yes, 0.205 s (~56 s) |
| (b2) digest on a private entry refused | yes | yes |
| (b3) "" on a shape-rule entry refused | yes | yes |
| (c) HMAC entries matched after a key rotation (recorded only) | 0 of 3 | 0 of 3 |
| (d) no value, digest or 8-hex prefix in the record | PASS | PASS |

**Under the decision rule:** (a), (b) and (d) PASS, so the recommendation of step 3 stands as stated: **confirm
R-CL1638-1, form C as built.** (a3) shows the location alone keeps CL-727's exactness on the real commits
(the 04a8a99a commit carries 2 hits; each entry acknowledges only its own). (a4) shows the residue is empty
today. (b1) re-measures, through the gate, the reversibility step 1 measured (~51-56 s against 78 s there:
same order, the search here stops on finding). (c) shows A's cost in its plainest form: a rotated key leaves
every private-kind entry unmatched, so the backup would refuse until each is re-keyed and re-ruled.

**Not shown by this gate:** anything about a SECOND armed value (none exists to test on); the residue is
counted, not exercised.
