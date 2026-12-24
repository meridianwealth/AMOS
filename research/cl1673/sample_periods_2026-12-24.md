# CL-1673 — the published effects' sample periods, as read (session A12, 2026-12-24)

These are the inputs for `uu_finder.PUBLISHED_EFFECTS`' sample ends, which the McLean-Pontiff plateaus need
(F01 / CL-1673). They were read by a research leg on 2026-12-24, with the DOIs checked against Crossref the
same day.

## Read in full: Bianchi, Babiak & Dickerson (2022)

* **The paper:** *Trading volume and liquidity provision in cryptocurrency markets*, Journal of Banking &
  Finance 142, 106547. The volume and article number are from https://eprints.lancs.ac.uk/id/eprint/172093.
* **Version read:** Sveriges Riksbank Working Paper No. 413, May 2022,
  https://www.riksbank.se/globalassets/media/rapporter/working-papers/2022/no.-413-trading-volume-and-liquidity-provision-in-cryptocurreny-markets.pdf.
  Whether the journal version's sample matches was NOT checked.
* **Sample:** section 2.1, *"The data are sampled daily from March 1, 2017 to March 1, 2022, where a day is
  defined with a start time of 00:00:00 UTC."*
  * The data are daily, from CryptoCompare across more than 80 exchanges.
  * It has per-exchange sub-samples only, all ending March 1, 2022.
* **SAMPLE END: 2022-03-01.**

## NOT USED (no full text obtained; on Hussain's reading list via amos-assistant, 2026-12-24)

| Paper | DOI | Why not read |
|---|---|---|
| Lo & MacKinlay (1990), RFS 3(2) | doi:10.1093/rfs/3.2.175 | NBER w2977 returned 403; the MIT copies 404 |
| Hou (2007), RFS | doi:10.1093/revfin/hhm003 | no open copy. The eScholarship PDF found for this title is Hong, Torous & Valkanov (2002), a different paper |
| Llorente, Michaely, Saar & Wang (2002), RFS 15(4) | doi:10.1093/rfs/15.4.1005 | NYU archive 503; NBER w8312 403 |

* **Side note:** Crossref's issued date for Llorente et al. is 2002-07, and `PUBLISHED_EFFECTS` has
  `published_on` 2002-11-30, probably the cover-month convention (ruling (5)). Not changed.

## Reach on the live stores (2026-12-24)

* Judged rows since 2026-11-01: lead_lag 13, volume_spike 54. These are the only families with a published
  effect on record. Every other family's plateaus stay a stated absence.
