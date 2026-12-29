# Forward-return scoring

Forward-return scoring judges what each channel actually said, after the call.
It is separate from the rule backtests. The backtests test a full trading rule
on history. This page tests whether the direction named in a dated claim was
right at fixed horizons after the source was published.

**A forward hit rate is a separate track record. It does not move a channel's
red/black/gray band on its own.** The bands come from the rule backtests only.

## Input calls

- A call is a claim with `direction` equal to `long` or `short`, at least one
  stored daily asset (after the alias map below), and a source date.
- The call date comes from the first available date source, and every call
  records it in `date_source`:
  - `claim`: the date stated in the claim itself (`published_at`).
  - `video`: the upload date of the claim's source video id from the channel
    catalog (`data/youtube/catalog.jsonl` or `catalog.json`; the
    `published_at`/`upload_date` field). If a catalog row has no upload date,
    the real publish date from the video's public YouTube watch page
    (`publishDate`) is used, stored in `data/forward/video_dates.json` and read
    by `src/forward/scorer.py`.
  - `post`: the post date of the claim's blog or Telegram post id from the blog
    index or post files (the feed/RSS `pubDate`, sitemap `lastmod`, or article
    page metadata date).
  - `none`: no date source exists. The claim stays excluded and is not scored.
- The call date is the UTC date of that source date. The source video id or post
  id is already stored on the claim (`source_id`, or `video_id`/`post_id`).
- The catalog had some video rows with no `published_at`. Their upload dates
  were filled from the video's public YouTube watch page with
  `scripts/forward/fetch_video_dates.py` and recorded in
  `data/forward/video_dates.json`. No date is guessed from titles or
  descriptions. On 2026-12-29 all 371 no-date claims (64 video ids, plus 5 more
  video ids after the wider alias map) got a real watch-page date; `no_date` is
  0 and every dated directional claim stays in scoring.
- A call on an old video is scored from the video's date, so a 2023 claim is
  measured in 2023, not today.
- A claim with more than one stored asset becomes one call per asset, with
  `call_id = <claim_id>:<ticker>`.
- Directional claims with no stored asset, an unknown ticker, or no date source
  are not scored. The counts are recorded per horizon in `horizon_outcomes`
  (`data/forward/summary.json`) and per claim in
  `data/forward/excluded_claims.json`.

## Asset alias map

`config/asset_aliases.yaml` maps the asset text in a claim to a daily ticker.
Only tickers with `data/daily/ticker=<ticker>/part.parquet` are used. The module
is `src/forward/aliases.py`.

- Claim `assets` text is resolved first. If `assets` is empty, the claim text
  (`title`, `quoted_text`, and the rule fields) is scanned.
- Explicit alias names win over bare ticker tokens. For example `GOLD`, `XAU`,
  `gold`, `黄金` and `黃金` map to `GLD`; `CL`, `WTI`, `crude`, `原油` and `USO`
  map to `USO`; `ES` and S&P 500 names map to `SPY`; `NQ` and Nasdaq 100 names
  map to `QQQ`.
- Tickers with and without a dollar sign are accepted (`NVDA` and `$NVDA`).
  Bare tickers from claim text must be uppercase so normal words do not become
  tickers.
- Index names: S&P 500 -> `SPY`, Nasdaq 100 -> `QQQ`, Dow -> `DIA`,
  Russell 2000 -> `IWM`.
- Crypto: Bitcoin/BTC/比特币/比特幣 -> `BTC-USD`,
  Ethereum/ETH/以太坊/以太幣 -> `ETH-USD`.
- Metals and oil: gold/GLD/XAU/黄金/黃金 -> `GLD`;
  crude/WTI/USO/CL/原油 -> `USO`. These are ETF proxies, not futures prices.
- Common equity names are included in English, Simplified Chinese and
  Traditional Chinese (for example Apple/苹果/蘋果 -> `AAPL`,
  Nvidia/英伟达/輝達 -> `NVDA`).
- If claim text names more than one different ticker, or names only an
  ambiguous word (for example 美元/dollar, 美债/bonds, 大盘/index, crypto),
  the asset stays empty and the reason is recorded. No ticker is guessed.
- Daily series `DIA`, `IWM` and `ETH-USD` were added through
  `scripts/build_daily.py` (yfinance pipeline, Parquet zstd 17) so the Dow,
  Russell 2000 and Ethereum rules have a stored ticker.
- Daily series `TSM`, `TLT`, `DXY`, `DOGE-USD`, `SOL-USD` and `BNB-USD` were
  added on 2026-12-29 through the same script. `DXY` uses Yahoo symbol
  `DX-Y.NYB` (ICE US Dollar Index) stored under `ticker=DXY`; Yahoo has no
  plain `DXY` quote. Explicit aliases map `DOGE`, `SOL` and `BNB` (plus names
  in English and Chinese) to the stored `-USD` series. All 15 unknown-ticker
  claims from the previous run now get a price. One new unknown ticker
  (`EURUSD`, HangukQuant Research) was also added afterwards through
  `scripts/build_daily.py --tickers EURUSD` (Yahoo `EURUSD=X`, 5,987 rows from
  2003-12-01) and aliased as `EURUSD`/`EUR/USD`/`EUR-USD`. `unknown_ticker` is
  now 0. The HangukQuant EURUSD call is scored; two existing 投机实验室
  multi-asset claims that also name EURUSD gain one EURUSD call each (calls
  229 -> 231). HangukQuant Research has 3 calls and stays thin at every
  horizon.

## Deduplication for scoring

- The scoring run merges repeated calls with the same idea inside one source
  video or post. The key is: channel, source type, source id, asset, direction,
  and normalised entry/exit/stop/target/risk rule text.
- The first call (by call date, then claim id) is kept. The kept call has
  `repeat_count` (how many repeats were merged) and `repeat_claim_ids`.
- The same idea in a different video or post stays a separate call: one call
  per idea per video or post.
- `summary.json` has a `dedup` section with calls before, removed, remaining,
  and per-channel removed/remaining counts.

## Entry, exit and horizons

- Entry price: the **open** of the first stored daily bar with a date strictly
  after the call date. If no bar exists after the call date, the call status is
  `no_next_bar` and no horizon is scored.
- Horizons: **5 trading days (1 week), 21 (1 month), 63 (1 quarter) and 252
  (1 year)**.
- For horizon `h`, the exit is the **close** of the `h`-th trading bar after the
  call date. The entry bar is the first bar after the call date. So the 5-day
  horizon exits at the close of the 5th bar after the call.
- If the exit bar is newer than the newest stored daily data, the horizon is
  marked `open` and is not scored. Open horizons are counted separately.
- The same entry date and exit date are used for the benchmark. If the
  benchmark has no matching bar, the horizon is not scored and is marked
  `missing_benchmark` (or `open` when the benchmark data ends before the exit
  date).
- A call date before the first stored bar enters at the first stored bar.
- Per horizon, calls still out are grouped by reason: `no_asset`,
  `no_date`, `unknown_ticker`, and `no_price_on_date` (open, no next bar,
  missing price, or missing benchmark at that horizon).

## Returns and benchmark

- `raw_return = exit_close / entry_open - 1`.
- Benchmark: **SPY** for stocks, ETFs and FX, **BTC-USD** for crypto. A
  BTC-USD call therefore uses BTC-USD as both asset and benchmark, so its
  excess return is 0 by definition.
- `benchmark_return` uses the benchmark open on the entry date and close on the
  exit date.
- `excess_return = raw_return - benchmark_return` (the difference).
- A call is **right** when its raw return is above 0 for a long, and when its
  raw return is below 0 for a short. Equivalently, `directional_return` is
  `raw_return` for a long and `-raw_return` for a short; `right` is
  `directional_return > 0`.
- **No fees or slippage are applied** to forward returns. The numbers are raw
  price moves, not a tradable net return. Costs are applied only in the
  backtests described in `docs/backtest-methods.md`.

## Aggregation and confidence

- Per channel and horizon, the summary reports:
  - sample size `n` (the number of scored deduplicated calls at that horizon),
  - hit rate (share of scored calls with `right = true`),
  - average excess return,
  - median excess return,
  - open call count,
  - a t-like confidence note.
- The t-like statistic is `average excess return / (sample stdev / sqrt(n))`,
  using the scored calls only. It is a rough signal, not a formal test or proof.
- **Fewer than 30 scored calls at a horizon is too small to mean anything.**
  The summary and the site say so plainly, show the sample size next to each
  number, and mark the row as thin. There is no separate minimum for a channel
  total; every horizon is judged on its own `n`.

## Limits

- Forward scoring only sees claims that name an asset we can map to a stored
  daily ticker and have a source date. Generic market talk, index futures
  without a proxy, and claims with no date stay out.
- Index, gold and oil calls use ETF proxies (`SPY`, `QQQ`, `DIA`, `IWM`, `GLD`,
  `USO`), not the exact futures or spot instrument. ETF hours differ from
  futures hours.
- Claim text scanning uses stored titles and quoted text. It cannot recover an
  asset that is not written there, and it leaves multi-asset or ambiguous text
  empty.
- Forward results do not apply costs, do not model position sizing, and do not
  prove skill when samples are thin. They are a separate track record from the
  rule backtests and never change a channel band on their own.

## Outputs

- `data/forward/video_dates.json`: watch-page publish dates for catalog video
  rows that had no upload date (filled by
  `scripts/forward/fetch_video_dates.py`).
- `data/forward/calls.json`: every eligible deduplicated call with call date,
  `date_source` (`claim`, `video` or `post`), entry date and price, asset source
  and detail, `repeat_count`, each horizon's numbers and status.
- `data/forward/summary.json`: input counts, `date_source_split`, excluded
  counts by reason and channel, `horizon_outcomes`, `dedup`, benchmarks, and per
  channel / per horizon aggregates.
- `data/forward/summary.md`: readable version of the summary.
- `data/forward/excluded_claims.json`: every excluded directional claim with its
  reason and detail (including ambiguous asset text).

Run with:

```sh
uv run python scripts/forward/score_calls.py
```

No result is investment advice.
