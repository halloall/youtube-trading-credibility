# Free price-history pass — 2026-12-31

## What changed

- Removed the data-volume caps in `src/marketdb/fetch_equity_1h.py`: `TOTAL_CAP_NEW_SYMBOLS = 40`,
  `PREVIOUS_PASS`, `PRIOR_PASS_NEW_SYMBOLS` and `MAX_NEW_SYMBOLS`. No per-symbol row cap and no
  total symbol cap remain. `--max-new N` is now only an optional batch size; the pass name is
  `equity_1h_full_universe_2026_12_31`, and the prior two passes are archived in manifest
  `equity_1h_fetch_passes`. Manifest `equity_1h_fetch.caps` records `total_symbol_cap: null`,
  `per_symbol_row_cap: null`, the optional per-run batch limit, symbols left for later runs, and
  the safety guards.
- Safety guards kept (only against runaway API use in one run): Yahoo 1h runs one symbol at a
  time, 3 retry attempts, backoff capped at 30 s, request timeouts 30–180 s; Hugging Face
  syncster downloads one 1m file per symbol only when a gap or zero-volume bar needs a fill;
  Binance pages hold 1,000 bars, 8 workers, 5 attempts, 30 s timeout, `Retry-After` capped at
  60 s; the Yahoo daily batch size is 20; the NIFTY builder uses at most 8 workers.
  `HISTORY_YEARS = 2` stays as the free Yahoo 1h source window (the source does not give more
  1h history); it is not a data-volume cap. Binance crypto history is fetched in full.
- Storage rule (`src/marketdb/releases.py`, `data/releases/index.json`, `AGENTS.md`,
  `docs/data.md`): Parquet zstd 17, one file per symbol and timeframe, existing folders and file
  names. Files up to 100 MiB (104,857,600 bytes) after compression stay in git. Files over that
  go to a GitHub Release asset, with an index entry naming the release tag, asset name, row
  count and date range. No file in this pass is above the limit, so `data/releases/index.json`
  has `files: []` and no Release was created. Largest new file: ETH-USD 1h, 2,297,377 bytes.
  Largest stored file: NQ 1m, 39,129,411 bytes (unchanged, under the limit).

## Symbols checked first

All six requested series already had daily files in `data/daily/`: `TSM`, `DXY`, `DOGE-USD`,
`SOL-USD`, `BNB-USD`, `TLT`. `TSM` and `TLT` also already had 1h files. No duplicate series was
created. Missing 1h files for `DXY`, `DOGE-USD`, `SOL-USD` and `BNB-USD` were added. To cover
the remaining daily symbols, 1h files for `ETH-USD`, `XRP` (symbol `XRP`), `VIX` and `VIX3M`
were also added. Daily data was already complete: all 539 daily files (523 universe symbols plus
16 extras) were present, 4,561,330 rows, 109,178,648 bytes; nothing was fetched again.

## What was added

All new files are 1h, Parquet zstd 17, under 100 MiB, in the normal `data/intraday/` layout.
Total added: **474 files / 1,982,414 bars / 48,378,930 bytes**.

| Group | Files | Symbols | Bars | Bytes | Range (UTC) | Source |
| --- | ---: | --- | ---: | ---: | --- | --- |
| Equity/ETF 1h | 466 | 466 new symbols (list below) | 1,600,442 | 38,935,835 | 2025-01-02 14:30Z .. 2026-12-30 20:30Z | Yahoo Finance 1h 2y; gaps/zero-volume bars filled from HF syncster 1m derived 1h, then Yahoo 5m, then Yahoo 30m; complete 1h buckets only |
| Crypto 1h | 5 | ETH-USD, DOGE-USD, SOL-USD, BNB-USD, XRP | 359,583 | 9,112,907 | 2017-08-17 04:00Z .. 2026-12-31 17:00Z | Binance public klines, full history, free, no key |
| FX/index 1h | 3 | DXY, VIX, VIX3M | 22,389 | 330,188 | 2024-12-31 17:30Z/18:00Z .. 2026-12-31 16:30Z/17:00Z | Yahoo Finance 1h 2y, free; volume 0 (index/FX) |

Crypto 1h details (rows / bytes / range / zero-volume bars): ETH-USD 82,038 / 2,297,377 /
2017-08-17 04:00Z..2026-12-31 17:00Z / 6; DOGE-USD 65,626 / 1,705,559 /
2019-07-05 12:00Z..2026-12-31 17:00Z / 2; SOL-USD 55,984 / 1,320,898 /
2020-08-11 06:00Z..2026-12-31 17:00Z / 2; BNB-USD 80,101 / 2,011,765 /
2017-11-06 03:00Z..2026-12-31 17:00Z / 4; XRP 75,834 / 1,777,308 /
2018-05-04 08:00Z..2026-12-31 17:00Z / 3. Binance missing hours inside the source range are
recorded in manifest `missing_bars` (128, 44, 20, 133, 61) and not filled or invented.
FX/index 1h details: DXY 11,856 / 202,151 / 2024-12-31 18:00Z..2026-12-31 17:00Z; VIX 7,070 /
85,499 / 2024-12-31 18:00Z..2026-12-31 17:00Z; VIX3M 3,463 / 42,538 /
2024-12-31 17:30Z..2026-12-31 16:30Z; all volume 0.

Ten equity/ETF files start later than 2025-01-02 because the stock listed later: ECHO (2026-06-24,
918 bars), FDXF (2026-06-01, 1,030), FISV (2025-11-11, 1,983), HONA (2026-06-29, 897), MRSH
(2026-01-14, 1,688), P (2026-04-17, 1,240), Q (2025-11-03, 2,025), SKYD (2026-10-06, 414), VMRK
(2026-08-18, 652), VYLR (2026-10-01, 435). The other 456 equity/ETF files cover
2025-01-02..2026-12-30.

### Equity/ETF 1h symbols dropped (18) with reasons

These daily symbols failed strict 1h validation; no file was stored for them, so the 1h grid
stays honest. No bar was interpolated.

- Split-adjusted 1h prices differ from stored daily closes by more than 5%: SNDK (700.08%,
  2026-07-10), BNY (91.80%, 2026-02-06), CMCSA (6.91%, 2025-07-03), IP (11.57%, 2026-11-27),
  SPGI (5.74%, 2026-01-30).
- Free source has no bars on 2026-06-09 / 2026-07-10 / 2026-07-13 (outside the 60-day 5m/30m
  fill window): CCEP (16 missing), FERG (15), MDT (13), NBIS (15), PDD (12), ROIV (15), SW (16),
  TT (15 + 1 zero-volume).
- Other free-source gaps/zero-volume bars: ANT (1 missing 2026-11-19 + 1 zero-volume), BF-B (32
  missing), BRK-B (32 missing + 1 zero-volume), MDLN (2 missing 2025-12-17 + 1 zero-volume),
  RJF (3 missing on 2025 half-days).
- `CL` is not a stock at 1h: the stored 1h `CL` is WTI crude oil futures. Colgate-Palmolive
  (`CL`) has daily bars but no stock 1h file was made, to avoid a symbol collision. It is the
  19th symbol in `equity_1h_coverage` missing list.

### New equity/ETF 1h symbols (466)

A, ABBV, ABNB, ABT, ACGL, ACN, ADBE, ADI, ADM, ADP, ADSK, AEE, AEP, AFL, AIG, AIZ, AJG, AKAM,
ALAB, ALB, ALGN, ALLE, AMAT, AMCR, AME, AMGN, AMP, AMT, AON, AOS, APA, APD, APH, APO, APP,
APTV, ARES, ASML, ATO, AVGO, AVY, AWK, AXON, AXP, AZO, BA, BAC, BAX, BBY, BDX, BE, BEN, BG,
BIIB, BKNG, BKR, BLK, BMY, BR, BRO, BSX, BX, BXP, C, CAH, CARR, CASY, CAT, CBRE, CCI, CCL,
CDNS, CDW, CEG, CF, CFG, CHD, CHRW, CHTR, CI, CIEN, CINF, CLX, CMG, CMI, CMS, CNC, CNP, COF,
COHR, COO, COP, COR, COST, CPAY, CPRT, CPT, CRH, CRL, CRM, CRWD, CSCO, CSGP, CSX, CTAS, CTSH,
CVNA, CVS, CVX, D, DAL, DASH, DD, DDOG, DE, DECK, DELL, DG, DGX, DHI, DHR, DIS, DLR, DLTR, DOC,
DOV, DOW, DPZ, DRI, DTE, DUK, DVA, DVN, DXCM, EBAY, ECHO, ECL, ED, EFX, EG, EIX, EL, ELV, EME,
EMR, EOG, EQIX, EQT, ERIE, ESS, ETN, EVRG, EW, EXC, EXE, EXPD, EXPE, EXR, F, FANG, FAST, FCX,
FDS, FDX, FDXF, FE, FER, FFIV, FICO, FIS, FISV, FITB, FIX, FLEX, FOX, FOXA, FRT, FSLR, FTNT,
FTV, GD, GDDY, GE, GEHC, GEN, GEV, GILD, GIS, GL, GLW, GM, GNRC, GOOG, GPC, GPN, GRMN, GWW,
HAL, HAS, HBAN, HCA, HD, HIG, HII, HLT, HON, HONA, HOOD, HPE, HPQ, HRL, HSIC, HST, HSY, HUBB,
HUM, HWM, IBM, ICE, IDXX, IFF, ILMN, INCY, INTC, INTU, INVH, IQV, IR, IRM, ISRG, IT, ITW, IVZ,
J, JBHT, JBL, JCI, JKHY, JNJ, JPM, KDP, KEY, KEYS, KHC, KIM, KKR, KLAC, KMB, KMI, KO, KR, L,
LDOS, LEN, LHX, LII, LIN, LITE, LLY, LMT, LNG, LNT, LOW, LRCX, LULU, LUV, LVS, LYB, LYV, MA,
MAA, MAS, MCD, MCHP, MCK, MCO, MDLZ, MELI, MET, MGM, MKC, MMM, MNST, MO, MPC, MPWR, MRK, MRNA,
MRSH, MS, MSCI, MSI, MSTR, MTB, MTD, NCLH, NDAQ, NDSN, NEE, NEM, NI, NKE, NOC, NOW, NRG, NSC,
NTAP, NTRS, NUE, NVR, NWS, NWSA, NXPI, O, ODFL, OKE, OKTA, OMC, ON, ORCL, ORLY, OTIS, OXY, P,
PANW, PAYX, PCAR, PCG, PEG, PEP, PFE, PFG, PG, PGR, PH, PHM, PKG, PLD, PNC, PNR, PNW, PODD,
PPG, PPL, PRU, PSA, PSX, PTC, PWR, PYPL, Q, QCOM, RCL, RDDT, REG, REGN, RF, RKT, RMD, ROK,
ROL, ROP, ROST, RSG, RTX, RVTY, SBAC, SBUX, SCHW, SHW, SJM, SKYD, SLB, SMCI, SN, SNA, SNPS,
SO, SOLV, SPG, SRE, STE, STLD, STT, STX, STZ, SWK, SWKS, SYF, SYK, SYY, T, TDG, TDY, TEL,
TER, TFC, TGT, TJX, TKO, TMO, TMUS, TPL, TPR, TQQQ, TRGP, TRI, TRMB, TROW, TRV, TSCO, TSN,
TTWO, TWLO, TXN, TXT, TYL, UAL, UBER, UDR, UHS, ULTA, UNH, UNP, UPS, URI, USB, V, VEEV, VICI,
VLO, VLTO, VMC, VMRK, VRSK, VRSN, VRT, VRTX, VST, VTR, VTRS, VYLR, VZ, WAB, WAT, WDAY, WDC,
WEC, WELL, WFC, WM, WMB, WMT, WRB, WSM, WST, WTW, WY, WYNN, XEL, XOM, XYL, YUM, ZBH, ZBRA,
ZTS.

## Validation and tests

- `scripts/validate.py --samples`: samples 3 files / 620 rows / 0 problems; daily 539 files /
  4,561,330 rows / 0 problems; intraday 546 files / 10,874,465 rows / 0 problems; **OK**.
  Every stored file has UTC timestamps, no duplicate timestamps, and no gaps where the source
  has bars. Equity 1h also passes the stricter XNYS grid and 5% split check. Crypto/FX/index
  gaps inside the source range are recorded in the manifest, not filled.
- `.venv/bin/python -m pytest -q`: exit 0 (see final line of the push reply for the count).
- New code/tests: `src/marketdb/fetch_free_1h.py`, `scripts/data/build_free_1h.py`,
  `scripts/data/build_equity_1h.py`, `src/marketdb/releases.py`, `tests/test_marketdb_fetch_free_1h.py`,
  `tests/test_marketdb_storage_rules.py`; updated `fetch_equity_1h.py` (30m fill fallback),
  `summarize.py` / `deepcheck.py` symbol classes, `tests/test_marketdb_fetch_equity_1h.py`,
  `tests/test_backtest_equity.py`, `AGENTS.md`, `docs/data.md`, `TODO.md`, `MEMORY.md`.
  No backtest, spec, claim, scorecard, threshold, band, fee, cost or N changed; `strategies/`,
  `data/backtest/`, `src/claims/`, `specs/`, `docs/backtest-methods.md` and the audio files
  (`scripts/youtube/push_data_changes.py`, `scripts/transcribe_audio.py`, `docs/audio-intake.md`)
  were not touched.

## Totals and repo size

| Item | Before | After | Added |
| --- | ---: | ---: | ---: |
| Daily bars (files / rows / bytes) | 539 / 4,561,330 / 109,178,648 | 539 / 4,561,330 / 109,178,648 | 0 |
| Intraday bars (files / rows / bytes) | 72 / 8,892,051 / 141,309,810 | 546 / 10,874,465 / 189,688,740 | 474 / 1,982,414 / 48,378,930 |
| Total bars (files / rows / bytes) | 611 / 13,453,381 / 250,488,458 | 1,085 / 15,435,795 / 298,867,388 | 474 / 1,982,414 / 48,378,930 |
| Symbols with 1h bars (files) | 47 | 521 | 474 |
| Daily stock/ETF 1h coverage | 43 of 528 | 509 of 528 | 466 |
| GitHub API repo size | 784,078 KB | measured after push | — |

`data/releases/index.json` stays `files: []` (no Release). No file is over 100 MiB. Reproduce:

```sh
PYTHONPATH=src .venv/bin/python -m marketdb.fetch_equity_1h --repo-root . --max-new 70
PYTHONPATH=src .venv/bin/python scripts/data/build_free_1h.py
PYTHONPATH=src .venv/bin/python scripts/validate.py --samples
PYTHONPATH=src .venv/bin/python -m pytest -q
```
