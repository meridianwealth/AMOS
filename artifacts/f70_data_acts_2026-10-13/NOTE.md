# F70 data acts, 2026-10-13 — which file records what (addendum 695)

- `splits_act.json` — the FETCH act: 826 symbols, 0 errors. Its `record_verdicts`
  block is SUPERSEDED: it was computed by calling `series/split_adjust.adjust`
  directly, without the witness and without the never-adjust-`.US`-daily rule,
  i.e. not the rule production runs. Kept, not rewritten (artifacts are
  append-only); read the verdicts from the next file.
- `splits_report.json` — the same cache reported THROUGH THE PRODUCTION
  DECISION (`market_data.split_adjustment`): 179 series on 91 symbols adjusted,
  200 records applied (190 by the witness). These are the figures addendum 695 cites.
- `presample_act.json` — the pre-sample block act (250 instruments).
- `presample_rejudge_run.json` — the counted re-judgement (4 tier-1 cells, all FAIL).
- `refetch_act.json` — CL-213's route 5 (119 series, 0 cured).
