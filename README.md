# youtube-trading-credibility

Separate credible YouTube stock and trading creators from unreliable ones using market data.

## What this project does

1. **Market database**: daily OHLCV for US stocks plus 5-minute bars for S&P 500, Nasdaq 100 and Bitcoin. Stored as Parquet with zstd compression (level 17).
2. **Creator tracking**: collect videos and transcripts via TubeAlfred, then classify each video as a short-term strategy, a stock pick, fundamentals commentary, or other.
3. **Backtests**: test short-term strategies on SPY, QQQ and BTC data with fees and slippage.
4. **Pick scorecard**: measure every stock pick at 1 week, 1 month, 1 quarter and 1 year against the S&P 500 and sector peers.
5. **Red list and black list**: red for good backtests, good pick records, or factual data-based commentary. Black for poor records or repeated misleading claims. Every label shows its evidence.
6. **Daily brief**: translate and summarise new videos from red-list creators who do not speak English, Simplified Chinese or Traditional Chinese.

Full plan: [PLAN.md](PLAN.md). Current state: [MEMORY.md](MEMORY.md).

## Repo layout (planned)

```
data/          Parquet datasets (small samples tracked in git; full data on HuggingFace or local)
scripts/       Download and update scripts
src/           Library code (storage, classification, backtests, scoring)
docs/          Data schema and notes
```

## Status

Phase 1: data pipeline. See MEMORY.md for what is done.

Not financial advice. All labels are based on public data and stay factual.
