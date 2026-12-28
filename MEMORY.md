# MEMORY.md

Living log of project state. Newest entries at the top.

## 2026-12-28

- Repository created (public): halloall/youtube-trading-credibility.
- Added PLAN.md, README.md, AGENTS.md, MEMORY.md, docs/data.md, docs/youtube-extraction.md.
- Decisions: data in GitHub if small, GitHub Releases if >100MB, HuggingFace for large public sets; GitHub Actions for heavy jobs (<=8 parallel); backtesting.py or faster custom; uv, ta-lib, numba, numpy, multicore; GitHub Pages for red/black list at the end; independent Freebuff sessions at ultra effort for heavy coding.
- yt-dlp 2026.12.12 tested working from Buffy cloud (one subtitle language at a time; HTTP 429 on multiple).
- Seed channel registry created: data/youtube/channels.yaml, 11 channels resolved via yt-dlp search + RSS, all active in Nov-Dec 2026. Speculation Lab = @speculation (zh-Hans); @speculationlab inactive since 2022.
- Gold data for 罗尼交易指南: syncster HF set has futures/1m/GC.parquet (gold futures) and SI, ES, NQ; crypto/1m/BTCUSD.parquet.
- Next: YouTube extractor scripts + backfill; market data pipeline running; classification in ultra sessions.
