# Forward-return scoring

Forward-return scoring judges what each channel actually said, after the call.
It is separate from the rule backtests. The backtests test a full trading rule
on history. This page tests whether the direction named in a dated claim was
right at fixed horizons after the source was published.

## Input calls

- A call is a claim with `direction` equal to `long` or `short`, at least one
  stored daily asset, and a source date.
- The call date comes from the first available date source, and every call
  records it in `date_source`:
  - `claim`: the date stated in the claim itself (`published_at`).
  - `video`: the upload date of the claim's source video id from the channel
    catalog (`data/youtube/catalog.jsonl` or `catalog.json`; the
    `published_at`/`upload_date` field).
  - `post`: the post date of the claim's blog or Telegram post id from the blog
    index or post files.
  - `none`: no date source exists. The claim stays excluded and is not scored.
- The call date is the UTC date of that source date. The source video id or post
  id is already stored on the claim (`source_id`, or `video_id`/`post_id`).
- The catalog had some video rows with no `published_at`. Their upload dates
  were filled from the video's public YouTube watch page and recorded in
  `data/forward/video_dates.json`. No date is guessed from titles or
  descriptions.
- A call on an old video is scored from the video's date, so a 2023 claim is
  measured in 2023, not today.
- Assets are mapped to stored daily tickers. `BTC` maps to `BTC-USD`. Only
  tickers with `data/daily/ticker=<ticker>/part.parquet` are used.
- A claim with more than one stored asset becomes one call per asset, with
  `call_id = <claim_id>:<ticker>`.
- Directional claims with a stored asset but no date source (`none`) are not
  scored. The counts by channel and the `date_source_split` are recorded in
  `data/forward/summary.json` and `summary.md`. The `none` count in
  `date_source_split` is the number of excluded claims with a stored asset but
  no date source; `claim`/`video`/`post` count calls.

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

## Returns and benchmark

- `raw_return = exit_close / entry_open - 1`.
- Benchmark: **SPY** for stocks and ETFs, **BTC-USD** for crypto. A BTC-USD
  call therefore uses BTC-USD as both asset and benchmark, so its excess return
  is 0 by definition.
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
  - sample size `n` (the number of scored calls at that horizon),
  - hit rate (share of scored calls with `right = true`),
  - average excess return,
  - median excess return,
  - open call count,
  - a t-like confidence note.
- The t-like statistic is `average excess return / (sample stdev / sqrt(n))`,
  using the scored calls only. It is a rough signal, not a formal test or proof.
- **Fewer than 30 scored calls at a horizon is too small to mean anything.**
  The summary and the site say so plainly and show the sample size next to each
  number. There is no separate minimum for a channel total; every horizon is
  judged on its own `n`.

## Outputs

- `data/forward/calls.json`: every eligible call with call date, `date_source`
  (`claim`, `video` or `post`), entry date and price, each horizon's numbers
  and status.
- `data/forward/summary.json`: input counts, `date_source_split`, exclusions,
  benchmarks, and per channel / per horizon aggregates.
- `data/forward/summary.md`: readable version of the summary.

Run with:

```sh
uv run python scripts/forward/score_calls.py
```

No result is investment advice.
