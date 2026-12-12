# KeralaGazette — Agent Knowledge Base

## Project Overview

Archives Kerala Government Gazettes (Weekly Ordinary + daily
Extraordinary) from COMPOSE (https://compose.kerala.gov.in/), Government
Central Press, Thiruvananthapuram. Modeled on TNGazette
(`Projects/TNGazette/` locally; github.com/DigitalIndiaArchiver/TNGazette).
Feasibility probe: `Documents/research/2026-12-12-kerala-gazette-archiver-feasibility.md`.

## Repository structure

```
KeralaGazette/
├── kl_lib.py                  # pure parsing/merging, stdlib only
├── scripts/
│   ├── backfill_ia.py         # IA scrape API -> per-year CSVs (merge on Search PDF ID)
│   ├── assert_datasets.py     # guard: no year file shrinks, no keyless rows
│   └── build_site_stats.py    # docs/stats.json from CSVs (run before every commit)
├── data/                      # OrdinaryGazattes_<y>.csv, ExtraOrdinaryGazattes_<y>.csv
├── docs/                      # GitHub Pages site (style adapted from TNGazette)
├── tests/test_kl_lib.py
└── .github/workflows/main.yml # weekly IA refresh (Mondays 00:00 UTC)
```

## Source facts (verified 2026-12-12)

- COMPOSE Ver 2.0 (NIC Kerala). Online era from 02/10/2021; home page sets
  `JSESSIONID` (`*.node1`, clustered Tomcat). Public eGazette Search
  (`/egazettelink1`) needs a session cookie, **no login/captcha**.
- Enumeration is DWR RPC in a browser session: `gazetteUploadDAO`
  (`getgazetteyearsearch`, `getgazettenosearch`, `getgazettedeptforsearch`,
  `getpartDetails`, `getgazettesearchData`, `firstview*`) and
  `eogRequestDAO` (`getEOGyear/month/date`, `getEOGDetails`,
  `getContentIndexPart[Malayalam]`). Raw curl plaincall fails
  (`allowScriptTagRemoting is false`) — drive a real browser
  (agent-browser worked) or replicate the scriptSessionId handshake.
- Downloads (session cookie, verified): `kgSearchfiledownloadpdf?...&
  searchpdfid=<id>` returns application/pdf with just the home-page
  session. Siblings: `kgfiledownloadpdf` (weekly part), `eogfiledownload`
  (EOG). IDs are internal row IDs, **not** gazette numbers.
- Reachable from non-India egress (~1.4s) — unlike TN's site, no
  geo-fence observed. GH runner reachability untested until first CI run.
- Old host `gazette.kerala.gov.in` (pre-2021): connect timeout from here;
  Wayback captures back to 2009. Re-test from ocitwo before declaring dead.

## Internet Archive layer (the preservation backbone)

- Items: `in.gazette.keralacompose.<YYYY-MM-DD>.<ordinary|extraordinary>-<searchpdfid>`,
  collection `gazetteofindia` (+`JaiGyan`), uploader Sushant Sinha.
  25,523 items at first backfill (2023: 487, 2024: 8,721, 2025: 8,896,
  2026: 7,419). Metadata description carries Gazette Type/Number/Date/
  Department/Part Number/Subject/Office + embedded COMPOSE source URL
  (searchpdfid == identifier suffix).
- Read via `https://archive.org/services/search/v1/scrape?q=identifier:in.gazette.keralacompose*&fields=identifier,date,title,description&count=1000`
  (cursor pagination; count>=100). advancedsearch `fl[]` also works.
- Column contract lives in `kl_lib.py` (ORDINARY/EXTRAORDINARY_COLUMNS).
  `PDF Link` = IA download; `Compose URL` = original. `Vol` empty pending
  COMPOSE backfill (IA metadata does not carry it).

## Rules inherited from TNGazette (binding)

- **Never rewrite a year file naively.** Every write goes through
  `kl_lib.merge_by_key`: on-disk rows win (Wayback columns survive),
  keyless rows never collapse. Key = Search PDF ID.
- **`scripts/assert_datasets.py` after every refresh** — fails CI if a
  file shrinks vs HEAD or gains keyless rows.
- **Regenerate `docs/stats.json` before committing** so site matches data.
- IST calendar (`kl_lib.today_ist`) for year windows; host clock is UTC.
- Stdlib only in the hot path (no pandas) — CI stays trivial. Tests:
  `python3 -m pytest tests/ -q` (falls back to unittest in CI).

## Known gaps / next work

1. **2021–2022 harvest** (biggest gap): COMPOSE online from Oct 2021, IA
   starts Dec 2023. Browser-session DWR enumeration
   (`getgazettenosearch` + `getEOGDetails` per date) → session downloads
   → rows with IA fields blank, `PDF Link` = Compose URL. ~9–10k PDFs.
2. **Completeness cross-check**: diff compose issue-number ranges vs IA
   per year; download any missing (IA upload may lag or skip).
3. **Vol backfill** from COMPOSE listing pages.
4. **Pre-2021 archaeology**: old host + Wayback CDX mining (cf. TNGazette #16).
5. **Weekly pages / gist / Telegram** like TNGazette's — only after 1–2.
6. Coordinate with the IA uploader (sushant@indiankanoon.com) rather than
   duplicating his crawl; credit is already in README/docs.

## Ownership

Repo: github.com/DigitalIndiaArchiver/KeralaGazette (public). Kerala
contributors should be added as collaborators; this desk maintains the
template + pipeline. Local checkout: `Projects/KeralaGazette/`.
