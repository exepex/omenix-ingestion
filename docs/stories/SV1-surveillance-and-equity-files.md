# SV1: keep NSE's surveillance lists; collect the daily capital-market and delivery files again

Lane 1 (an outside service, NSE and Drive, and a new schedule). Owner's go-ahead, 4 Dec 2026, after a relevance check
of the Drive record for a swing-trading research plan: "Yes" to (a) saving the ASM/ST-ASM/ESM surveillance circulars
and (b) adding daily stock prices with delivery %. Nothing is deleted; no recorded file or row is changed.

## Why

- **Surveillance lists.** A stock under ASM, ST-ASM, LT-ASM, ESM or GSM has tighter margins, price bands or
  trade-for-trade settlement, so a research pick must be checked against the current lists. The circulars job already
  lists these circulars hourly but saved no file (`not_kept`, e.g. NSE/SURV/77776-77778 and 77784 on 4 Dec 2026),
  because only F&O-relevant files were kept. No working free source of the current lists was found outside NSE (NSE's
  website is region-blocked from cloud sessions; third-party lists lagged by weeks or covered BSE only).
- **Capital-market and delivery files.** `cm-bhavcopy` and `security-delivery` (P6) were archived from 1 Oct 2025 to
  23 Oct 2026 (262 sessions each in `research/data/manifests/`), then no workflow collected them: the repository was
  seeded on 25 Oct and no workflow calls `data-librarian` for either dataset.

## What changes

1. `fno/ingestion/circulars/relevance.py`: a new strategy `SurveillanceList`: NSE, department "Surveillance &
   Investigation", subject with "surveillance measure" or "price band". Investigation orders and other SURV circulars
   stay `not_kept`.
2. `capture.py`: a file is kept when F&O-relevant **or** `also_keep` says so; the `fno_relevant` column still says only
   what `FnoRelevance` says (a surveillance list is `no`, `saved`). A retried file now carries its row's `fno_relevant`
   instead of always `yes` (before SV1 every retried file was relevant, so no recorded row was wrong). `wiring.py`
   passes `SurveillanceList()`.
3. `.github/workflows/equity-files.yml`: the A9 librarian for `cm-bhavcopy` and `security-delivery` (the last 7 days,
   gaps refilled) and the A11 revisions sweep, at 20:56 IST with a 07:56 IST retry, one #fno-desk line on a failure. A
   dispatch input `from` refills a longer gap; the first dispatch after merge uses `2026-10-24`.

## Not done

- Surveillance circulars listed before SV1 stay `not_kept` (the job never revisits a listed link). NSE replaces each
  list with the next circular, so the next issue of each list is what matters.
- The workflow counts in `CLAUDE.md`, `README.md` and `docs/RUN_LOCATIONS.md` were already behind (24 files today);
  correcting them is left to a separate lane-2 change.

## Evidence

- `tests/ingestion/circulars/test_surveillance_files.py`: real subjects of 4 Dec 2026; a run saves the ASM, GSM and
  price-band files with `fno_relevant` `no`, the F&O SURV circular with `yes`, and lists the rest `not_kept`; a failed
  surveillance file retried an hour later is saved with `fno_relevant` still `no` (fails on the old `row(True, ...)`).
- `tests/test_equity_files_scheduled.py` pins the two crons and both datasets; `tests/test_pinned_installs.py` now
  counts 26 workflow installs.
