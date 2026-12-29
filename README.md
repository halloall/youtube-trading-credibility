# youtube-trading-credibility

Separate credible YouTube stock and trading creators from unreliable ones using market data.

## What this project does

1. **Market database**: daily OHLCV for US stocks plus 5-minute bars for S&P 500, Nasdaq 100 and Bitcoin. Stored as Parquet with zstd compression (level 17). Also 1-minute bars where available.
2. **Creator tracking**: collect videos and transcripts via TubeAlfred, then classify each video as a short-term strategy, a stock pick, fundamentals commentary, or other.
3. **Backtests**: test short-term strategies on SPY, QQQ and BTC data with fees and slippage.
4. **Pick scorecard**: measure every stock pick at 1 week, 1 month, 1 quarter and 1 year against the S&P 500 and sector peers.
5. **Red list and black list**: red for good backtests, good pick records, or factual data-based commentary. Black for poor records or repeated misleading claims. Every label shows its evidence.
6. **Daily brief**: translate and summarise new videos from red-list creators who do not speak English, Simplified Chinese or Traditional Chinese.

Full plan: [PLAN.md](PLAN.md). Current state: [MEMORY.md](MEMORY.md). Data schema and limits: [docs/data.md](docs/data.md). Data quality report: [docs/data-quality.md](docs/data-quality.md).

## Repo layout

```
data/daily/        Full daily Parquet (gitignored, local only): data/daily/ticker=XXX/part.parquet
data/intraday/     Full intraday Parquet (gitignored, local only): data/intraday/interval=XX/symbol=XXX/part.parquet
data/sample/       Tiny tracked samples (zstd level 3): daily AAPL + MSFT for 1 year (2 parts each), 5m SPY for 2 days
data/manifest.json Tracked manifest: source, pull time, rows, date range, symbols, gaps, compression
data/universe.json Tracked constituents list (S&P 500 + Nasdaq 100 + SPY, QQQ, BTC-USD) with source and date
scripts/           Build, refresh, sample, validation and universe scripts
src/marketdb/      Library code (storage, sources, validation, manifest)
tests/             Pytest tests for storage and validation (no network)
docs/              Data schema and notes
```

## Status

Market database v1 is built. See [MEMORY.md](MEMORY.md) for row counts, date ranges and sizes.

## Full data download

The full dataset is attached to GitHub Release [`data-v1`](https://github.com/halloall/youtube-trading-credibility/releases/tag/data-v1) ("Market data v1 (2026-12-28)"). Files stay out of git. Sizes, SHA-256 sums, row counts and date ranges are in [data/releases.json](data/releases.json).

| Asset | Contents |
| --- | --- |
| `daily-part-001.tar.zst` .. `daily-part-003.tar.zst` | Daily Parquet for 521 tickers (each part works alone, 21-31 MB) |
| `intraday-5m.tar.zst` | 5m SPY, QQQ, BTC-USD |
| `intraday-1m.tar.zst` | 1m SPY, QQQ, BTC-USD |

```sh
gh release download data-v1 --repo halloall/youtube-trading-credibility
sha256sum daily-part-001.tar.zst     # compare with data/releases.json
tar --zstd -xf daily-part-001.tar.zst   # run at the repo root; paths start with data/
```

See [docs/data.md](docs/data.md#full-data-download) for details.

## How to run

Needs Python 3.12 and git.

```sh
make all        # one command: create .venv, install requirements, pull all full data, write samples + manifest, validate
make refresh    # add new bars idempotently, refresh samples, validate
make validate   # validate data/daily, data/intraday and data/sample
make deep-validate # deep quality checks: calendars, gaps, splits, overlap, outliers (offline)
make test       # run pytest (no network)
```

`make all` clones `https://github.com/halloall/download` into the folder next to this repo
(`../dl-repo`) when it is missing. Override with `--fork-dir` on `scripts/build_intraday.py`
or `scripts/refresh.py`.

Scripts can also be run directly:

```sh
.venv/bin/python scripts/build_daily.py            # S&P 500 + Nasdaq 100 + SPY, QQQ, BTC-USD full daily history
.venv/bin/python scripts/build_intraday.py         # 5m + 1m for SPY, QQQ, BTC-USD (never mixed)
.venv/bin/python scripts/refresh.py                # incremental, idempotent update
.venv/bin/python scripts/make_samples.py           # git samples with zstd level 3
.venv/bin/python scripts/validate.py --samples     # checks: schema, dups, OHLC sanity, monotonic time, tz, interval grid
.venv/bin/python scripts/deep_validate.py          # deep checks per dataset/symbol, writes data/_state/deep_validate.json
.venv/bin/python scripts/crosscheck_yahoo.py       # online: compare daily sample + 5m SPY/QQQ against fresh Yahoo
```

Data sizes (2026-12-28): daily 105 MB, intraday 31 MB, tracked sample 24 KB, manifest 17 KB.

Full data stays local and is not committed. A HuggingFace mirror can be added later.

Not financial advice. All labels are based on public data and stay factual.
