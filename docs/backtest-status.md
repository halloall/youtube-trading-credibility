# Backtest status

As of 2026-12-29:

- Claims extracted: **4,681**
- Testable claims: **412**
- Clustered distinct rules: **132**
- Specs tested now: **15 run** (13 with accepted trades and **2 no signal**)
- Remaining specs: **19 blocked**

## Honest limit

The extractor reads complete, explicit rules only. Channels that talk in discretion, such as Inner Circle Trader, do not produce enough fixed entry, stop and target rules, so they score **gray**. The next bottleneck is **content coverage**, not the backtest engine.
