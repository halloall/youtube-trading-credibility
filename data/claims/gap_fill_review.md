# Gap-fill review: stored-text fills

Every field below has `field_sources[field].source == "stored_text"` in its claim file.
Each entry shows the filled value, the exact stored sentence, and the stored source file and physical line.
For video sources, `source_line` is the JSONL record line; for blog sources it is the JSON field line.
Paths are relative to the repository root.

Total: **96 fills** in **96 claims** (59 from the prior pass, 37 from this pass).

| Field | Fills | Claims |
| --- | ---: | ---: |
| timeframe | 65 | 65 |
| assets | 28 | 28 |
| stop_rule | 1 | 1 |
| target_rule | 1 | 1 |
| exit_rule | 1 | 1 |

## Fills by field

### timeframe (65)

#### `06510f62dace7168` — 已泰 — `timeframe`

- Value: `1h`
- Claim file: `data/claims/yitalks/06510f62dace7168.json`
- Source: `data/blog/yitalks/5490dc95135ed716.json:15` (field `text`)
- Pass: prior

Quote:

> Consider an hourly chart setup on the Invesco QQQ Trust:

#### `6348d586741aaddc` — 已泰 — `timeframe`

- Value: `daily`
- Claim file: `data/claims/yitalks/6348d586741aaddc.json`
- Source: `data/blog/yitalks/ba751ca48cd7e386.json:15` (field `text`)
- Pass: prior

Quote:

> DXY (Dollar Index) is declining: Below its 21 EMA on the daily chart.

#### `9d3c02db643496d5` — 已泰 — `timeframe`

- Value: `5m`
- Claim file: `data/claims/yitalks/9d3c02db643496d5.json`
- Source: `data/blog/yitalks/0e4ac1a9e53e22b5.json:15` (field `text`)
- Pass: prior

Quote:

> Trend Day Rules (SPY moving with conviction): Enter in the trend direction on a pullback to the 9 or 21 EMA on the 5-minute chart.

#### `b2466d5a1edb780b` — 已泰 — `timeframe`

- Value: `15m`
- Claim file: `data/claims/yitalks/b2466d5a1edb780b.json`
- Source: `data/blog/yitalks/ab7e09a75ce0fa08.json:15` (field `text`)
- Pass: prior

Quote:

> EUR/USD on the 15-minute chart

#### `dd5f6b18330ed501` — 已泰 — `timeframe`

- Value: `15m`
- Claim file: `data/claims/yitalks/dd5f6b18330ed501.json`
- Source: `data/blog/yitalks/ab7e09a75ce0fa08.json:15` (field `text`)
- Pass: prior

Quote:

> EUR/USD on the 15-minute chart

#### `efd22f7a0fe6a899` — 已泰 — `timeframe`

- Value: `1h`
- Claim file: `data/claims/yitalks/efd22f7a0fe6a899.json`
- Source: `data/blog/yitalks/96ecc623459aaab6.json:15` (field `text`)
- Pass: prior

Quote:

> Asset: EUR/USD, 1-hour chart

#### `04e3f7d15194d032` — Laofeng Trading — `timeframe`

- Value: `1m`
- Claim file: `data/claims/laofeng-trading/04e3f7d15194d032.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:2` (field `text`)
- Pass: this pass

Quote:

> This short-term one-minute liquidity hasn't been taken, and now it's an upward CSD, let's see if the price will...I want to go long at this position, ah.

#### `0a2d39fba06e94cd` — Laofeng Trading — `timeframe`

- Value: `15m`
- Claim file: `data/claims/laofeng-trading/0a2d39fba06e94cd.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:5` (field `text`)
- Pass: prior

Quote:

> Uh, price today in the pre-market, uh NQ , NQ took out liquidity in the pre-market, looking at the 15-minute chart now.

#### `0f11cfb225e36bc4` — Laofeng Trading — `timeframe`

- Value: `15m`
- Claim file: `data/claims/laofeng-trading/0f11cfb225e36bc4.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:5` (field `text`)
- Pass: prior

Quote:

> Uh, price today in the pre-market, uh NQ , NQ took out liquidity in the pre-market, looking at the 15-minute chart now.

#### `46ba6b442cebddff` — Laofeng Trading — `timeframe`

- Value: `15m`
- Claim file: `data/claims/laofeng-trading/46ba6b442cebddff.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:5` (field `text`)
- Pass: prior

Quote:

> Uh, price today in the pre-market, uh NQ , NQ took out liquidity in the pre-market, looking at the 15-minute chart now.

#### `6040b680f22eb0b6` — Laofeng Trading — `timeframe`

- Value: `1h`
- Claim file: `data/claims/laofeng-trading/6040b680f22eb0b6.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:4` (field `text`)
- Pass: this pass

Quote:

> On the hourly chart, it has already reached the midline of the hourly FVG above.

#### `83d7c49a03a66215` — Laofeng Trading — `timeframe`

- Value: `15m`
- Claim file: `data/claims/laofeng-trading/83d7c49a03a66215.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:5` (field `text`)
- Pass: prior

Quote:

> Uh, price today in the pre-market, uh NQ , NQ took out liquidity in the pre-market, looking at the 15-minute chart now.

#### `9576eabd76acf7e2` — Laofeng Trading — `timeframe`

- Value: `15m`
- Claim file: `data/claims/laofeng-trading/9576eabd76acf7e2.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:8` (field `text`)
- Pass: this pass

Quote:

> Now, we took a short position after the price showed a CSD at this 15-minute FVG .

#### `9f713b33ebc82b5d` — Laofeng Trading — `timeframe`

- Value: `15m`
- Claim file: `data/claims/laofeng-trading/9f713b33ebc82b5d.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:5` (field `text`)
- Pass: prior

Quote:

> Uh, price today in the pre-market, uh NQ , NQ took out liquidity in the pre-market, looking at the 15-minute chart now.

#### `b5eda910edaf3475` — Laofeng Trading — `timeframe`

- Value: `15m`
- Claim file: `data/claims/laofeng-trading/b5eda910edaf3475.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:5` (field `text`)
- Pass: prior

Quote:

> Uh, price today in the pre-market, uh NQ , NQ took out liquidity in the pre-market, looking at the 15-minute chart now.

#### `e1fef7fbde5331d1` — Laofeng Trading — `timeframe`

- Value: `15m`
- Claim file: `data/claims/laofeng-trading/e1fef7fbde5331d1.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:5` (field `text`)
- Pass: prior

Quote:

> Uh, price today in the pre-market, uh NQ , NQ took out liquidity in the pre-market, looking at the 15-minute chart now.

#### `f78b7ddfdde7b7ee` — Laofeng Trading — `timeframe`

- Value: `15m`
- Claim file: `data/claims/laofeng-trading/f78b7ddfdde7b7ee.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:5` (field `text`)
- Pass: prior

Quote:

> Uh, price today in the pre-market, uh NQ , NQ took out liquidity in the pre-market, looking at the 15-minute chart now.

#### `71dfc38b4eccf408` — Financial Wisdom — `timeframe`

- Value: `15m`
- Claim file: `data/claims/financial-wisdom/71dfc38b4eccf408.json`
- Source: `data/youtube/transcripts/UC3z9dDPBBClk-9IJJlXuMQg/2026-12.jsonl:2` (field `text`)
- Pass: prior

Quote:

> He first bought it here when the commodity took support at the 150 EMA on the 15-minute chart.

#### `dd0fe6dffbd5a52e` — Financial Wisdom — `timeframe`

- Value: `daily`
- Claim file: `data/claims/financial-wisdom/dd0fe6dffbd5a52e.json`
- Source: `data/blog/financial-wisdom/96d2785c35a696d8.json:15` (field `text`)
- Pass: this pass

Quote:

> Strategy One: The 225-Day Moving Average System This couldn't be more straightforward.

#### `03ecd333ebf44e7b` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/03ecd333ebf44e7b.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:10` (field `text`)
- Pass: this pass

Quote:

> While that was not requiring all the things that I talk about, it was just simply one thing, the Daily Sibbi.

#### `11f749927b132f5f` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/11f749927b132f5f.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:76` (field `text`)
- Pass: prior

Quote:

> So, I mentioned we were bearish on NQ until we get to a certain degree of uh price movement on the daily chart.

#### `2d3c36772f3c9b67` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/2d3c36772f3c9b67.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:30` (field `text`)
- Pass: prior

Quote:

> And the yellow line is that lower volume imbalance on the daily chart I was referring to.

#### `30dc7a4ab36e523a` — The Inner Circle Trader — `timeframe`

- Value: `1m`
- Claim file: `data/claims/inner-circle-trader/30dc7a4ab36e523a.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-09.jsonl:2` (field `text`)
- Pass: this pass

Quote:

> So, we open here on the very next 1-minute candle, and we trade up and go through it, but we're trading just to consequent encroachment of last Friday's first presented reflection fair value gap.

#### `3628387608ca78d7` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/3628387608ca78d7.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `461bc0951688e43b` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/461bc0951688e43b.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:87` (field `text`)
- Pass: prior

Quote:

> Again, the left hand side is the daily chart.

#### `4da4aa02abf75d96` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/4da4aa02abf75d96.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:30` (field `text`)
- Pass: prior

Quote:

> And the yellow line is that lower volume imbalance on the daily chart I was referring to.

#### `5693a67753798720` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/5693a67753798720.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:47` (field `text`)
- Pass: prior

Quote:

> All right, so we're going to name the daily chart, the daily chart for NQ, Nasdaq Futures September delivery for 2026.

#### `5ba3484f4a5b3751` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/5ba3484f4a5b3751.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:47` (field `text`)
- Pass: prior

Quote:

> All right, so we're going to name the daily chart, the daily chart for NQ, Nasdaq Futures September delivery for 2026.

#### `64ba8b0df44f8f2a` — The Inner Circle Trader — `timeframe`

- Value: `1m`
- Claim file: `data/claims/inner-circle-trader/64ba8b0df44f8f2a.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-10.jsonl:2` (field `text`)
- Pass: this pass

Quote:

> The very first gap that formed here at 9:38 a.m., 1-minute time frame, it's a sibi.

#### `6aa7571021f851c1` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/6aa7571021f851c1.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:30` (field `text`)
- Pass: prior

Quote:

> And the yellow line is that lower volume imbalance on the daily chart I was referring to.

#### `6ad1d9a34457766d` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/6ad1d9a34457766d.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `6fc4c14c71e8c94d` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/6fc4c14c71e8c94d.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `7c3947a001838740` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/7c3947a001838740.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:73` (field `text`)
- Pass: this pass

Quote:

> Now, the BIZY on the daily chart.

#### `7ed88295b794fbc1` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/7ed88295b794fbc1.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `80fcc26803f63e2a` — The Inner Circle Trader — `timeframe`

- Value: `15m`
- Claim file: `data/claims/inner-circle-trader/80fcc26803f63e2a.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:61` (field `text`)
- Pass: this pass

Quote:

> That high here on the 15-minute time frame last I posted this is the old high.

#### `87322883d1009029` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/87322883d1009029.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-11.jsonl:1` (field `text`)
- Pass: prior

Quote:

> NQ continuous contract on a daily chart.

#### `954d68373425f844` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/954d68373425f844.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:30` (field `text`)
- Pass: prior

Quote:

> And the yellow line is that lower volume imbalance on the daily chart I was referring to.

#### `9555163eaad7c5aa` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/9555163eaad7c5aa.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:30` (field `text`)
- Pass: prior

Quote:

> And the yellow line is that lower volume imbalance on the daily chart I was referring to.

#### `9855f2f19ca4c326` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/9855f2f19ca4c326.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:76` (field `text`)
- Pass: prior

Quote:

> So, I mentioned we were bearish on NQ until we get to a certain degree of uh price movement on the daily chart.

#### `9e6c586a142b1bbb` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/9e6c586a142b1bbb.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `9f205b49296218ef` — The Inner Circle Trader — `timeframe`

- Value: `1m`
- Claim file: `data/claims/inner-circle-trader/9f205b49296218ef.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:10` (field `text`)
- Pass: this pass

Quote:

> I'm giving you this rough idea here because I want you to go into your one minute chart and flush it out.

#### `a3ebc967ff73f7ff` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/a3ebc967ff73f7ff.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `a66145924cba950f` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/a66145924cba950f.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:47` (field `text`)
- Pass: prior

Quote:

> All right, so we're going to name the daily chart, the daily chart for NQ, Nasdaq Futures September delivery for 2026.

#### `ab430db5de65e5bb` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/ab430db5de65e5bb.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `b4e3c4f2d6323db8` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/b4e3c4f2d6323db8.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `b8c2a4163eae5882` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/b8c2a4163eae5882.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-11.jsonl:1` (field `text`)
- Pass: prior

Quote:

> NQ continuous contract on a daily chart.

#### `c27171f64b525f11` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/c27171f64b525f11.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:47` (field `text`)
- Pass: prior

Quote:

> All right, so we're going to name the daily chart, the daily chart for NQ, Nasdaq Futures September delivery for 2026.

#### `c4bab32ca144a005` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/c4bab32ca144a005.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:47` (field `text`)
- Pass: prior

Quote:

> All right, so we're going to name the daily chart, the daily chart for NQ, Nasdaq Futures September delivery for 2026.

#### `c7a303bee195ca5e` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/c7a303bee195ca5e.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `d040e6864ac82533` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/d040e6864ac82533.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `d434eb750d249991` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/d434eb750d249991.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `dae03ba1683863dc` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/dae03ba1683863dc.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:47` (field `text`)
- Pass: prior

Quote:

> All right, so we're going to name the daily chart, the daily chart for NQ, Nasdaq Futures September delivery for 2026.

#### `e2eab1b2504320aa` — The Inner Circle Trader — `timeframe`

- Value: `1h`
- Claim file: `data/claims/inner-circle-trader/e2eab1b2504320aa.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:8` (field `text`)
- Pass: this pass

Quote:

> So it's it's the hourly chart.

#### `e41614294a80e64f` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/e41614294a80e64f.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:42` (field `text`)
- Pass: prior

Quote:

> If you go over to the daily chart, which I have upper right hand corner, okay, I'm going to talk about this just for a moment, and then we're going to take our attention down into a maximized view of the one minute time frame.

#### `ee24c1f07c55564f` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/ee24c1f07c55564f.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:76` (field `text`)
- Pass: prior

Quote:

> So, I mentioned we were bearish on NQ until we get to a certain degree of uh price movement on the daily chart.

#### `f9a6e1152b79d25e` — The Inner Circle Trader — `timeframe`

- Value: `15m`
- Claim file: `data/claims/inner-circle-trader/f9a6e1152b79d25e.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:43` (field `text`)
- Pass: prior

Quote:

> All right, so we're looking at the 15-minute time frame for NASDAQ September delivery contract for 2026.

#### `fc140d8058c9e11c` — The Inner Circle Trader — `timeframe`

- Value: `daily`
- Claim file: `data/claims/inner-circle-trader/fc140d8058c9e11c.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:30` (field `text`)
- Pass: prior

Quote:

> And the yellow line is that lower volume imbalance on the daily chart I was referring to.

#### `2d02aa9d696528c5` — Day Trading Geek — `timeframe`

- Value: `5m`
- Claim file: `data/claims/day-trading-geek/2d02aa9d696528c5.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-12.jsonl:4` (field `text`)
- Pass: this pass

Quote:

> Now, from on gold, directly from the five minutes time frame, there's this five minutes time frame order block which the possible buy or possible sell zone for us.

#### `3b978ec779350acc` — Day Trading Geek — `timeframe`

- Value: `15m`
- Claim file: `data/claims/day-trading-geek/3b978ec779350acc.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:7` (field `text`)
- Pass: this pass

Quote:

> On a 15 minutes time frame, the POI has been mitigated already.

#### `3f7d79ef632fec7f` — Day Trading Geek — `timeframe`

- Value: `4h`
- Claim file: `data/claims/day-trading-geek/3f7d79ef632fec7f.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:1` (field `text`)
- Pass: prior

Quote:

> Now, if gold market is still bearish on a 4-hour time frame, it's the same thing.

#### `48c1cf11a14b1245` — Day Trading Geek — `timeframe`

- Value: `4h`
- Claim file: `data/claims/day-trading-geek/48c1cf11a14b1245.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:1` (field `text`)
- Pass: prior

Quote:

> Now, if gold market is still bearish on a 4-hour time frame, it's the same thing.

#### `6b3e63ebe3e15896` — Day Trading Geek — `timeframe`

- Value: `4h`
- Claim file: `data/claims/day-trading-geek/6b3e63ebe3e15896.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:1` (field `text`)
- Pass: prior

Quote:

> Now, if gold market is still bearish on a 4-hour time frame, it's the same thing.

#### `c02ca5a02531a9cf` — Day Trading Geek — `timeframe`

- Value: `1m`
- Claim file: `data/claims/day-trading-geek/c02ca5a02531a9cf.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:7` (field `text`)
- Pass: prior

Quote:

> I got this sell on gold on the 1 minute time frame, which I'm going to show you guys if I if I'm able to see it.

#### `ccce7e8a71e800b5` — Day Trading Geek — `timeframe`

- Value: `4h`
- Claim file: `data/claims/day-trading-geek/ccce7e8a71e800b5.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:1` (field `text`)
- Pass: prior

Quote:

> Now, if gold market is still bearish on a 4-hour time frame, it's the same thing.

#### `d23310816f9d16a0` — Day Trading Geek — `timeframe`

- Value: `15m`
- Claim file: `data/claims/day-trading-geek/d23310816f9d16a0.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-12.jsonl:3` (field `text`)
- Pass: prior

Quote:

> On a 15 minutes timeframe, on this gold chart, it's not an opposite candle right here.

### assets (28)

#### `0a40d9d2b2e36534` — 已泰 — `assets`

- Value: `EURUSD`
- Claim file: `data/claims/yitalks/0a40d9d2b2e36534.json`
- Source: `data/blog/yitalks/8a4d289732cf6c44.json:15` (field `text`)
- Pass: prior

Quote:

> Pair: EUR/USD

#### `0b72dbb3fe2cf962` — 已泰 — `assets`

- Value: `EURUSD`
- Claim file: `data/claims/yitalks/0b72dbb3fe2cf962.json`
- Source: `data/blog/yitalks/8a4d289732cf6c44.json:15` (field `text`)
- Pass: prior

Quote:

> Pair: EUR/USD (works on other majors too, but learn it on EUR/USD first)

#### `38ed21c7199c673e` — 已泰 — `assets`

- Value: `EURUSD`
- Claim file: `data/claims/yitalks/38ed21c7199c673e.json`
- Source: `data/blog/yitalks/8a4d289732cf6c44.json:15` (field `text`)
- Pass: prior

Quote:

> Pair: EUR/USD

#### `656a5c6645cfa930` — 已泰 — `assets`

- Value: `EURUSD`
- Claim file: `data/claims/yitalks/656a5c6645cfa930.json`
- Source: `data/blog/yitalks/8a4d289732cf6c44.json:15` (field `text`)
- Pass: prior

Quote:

> Pair: EUR/USD (works on other majors too, but learn it on EUR/USD first)

#### `87532b9cd144c993` — 已泰 — `assets`

- Value: `EURUSD`
- Claim file: `data/claims/yitalks/87532b9cd144c993.json`
- Source: `data/blog/yitalks/8a4d289732cf6c44.json:15` (field `text`)
- Pass: prior

Quote:

> Pair: EUR/USD

#### `c8a17f1e9f8b0554` — 已泰 — `assets`

- Value: `EURUSD`
- Claim file: `data/claims/yitalks/c8a17f1e9f8b0554.json`
- Source: `data/blog/yitalks/8a4d289732cf6c44.json:15` (field `text`)
- Pass: prior

Quote:

> Pair: EUR/USD (works on other majors too, but learn it on EUR/USD first)

#### `2cbef4b7de99db8e` — Laofeng Trading — `assets`

- Value: `MNQ`
- Claim file: `data/claims/laofeng-trading/2cbef4b7de99db8e.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:6` (field `title`)
- Pass: this pass

Quote:

> 12月21日 MNQ 实盘复盘｜从盘前计划到首单止盈

#### `4925265ac5591302` — Laofeng Trading — `assets`

- Value: `MNQ`
- Claim file: `data/claims/laofeng-trading/4925265ac5591302.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:6` (field `title`)
- Pass: this pass

Quote:

> 12月21日 MNQ 实盘复盘｜从盘前计划到首单止盈

#### `6c8f576d1bce10ea` — Laofeng Trading — `assets`

- Value: `MNQ`
- Claim file: `data/claims/laofeng-trading/6c8f576d1bce10ea.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:6` (field `title`)
- Pass: this pass

Quote:

> 12月21日 MNQ 实盘复盘｜从盘前计划到首单止盈

#### `8ce77dee9ee9027e` — Laofeng Trading — `assets`

- Value: `MNQ`
- Claim file: `data/claims/laofeng-trading/8ce77dee9ee9027e.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:6` (field `title`)
- Pass: this pass

Quote:

> 12月21日 MNQ 实盘复盘｜从盘前计划到首单止盈

#### `9570b903aac1675d` — Laofeng Trading — `assets`

- Value: `MNQ`
- Claim file: `data/claims/laofeng-trading/9570b903aac1675d.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:6` (field `title`)
- Pass: this pass

Quote:

> 12月21日 MNQ 实盘复盘｜从盘前计划到首单止盈

#### `c87ad8ef487d9291` — Laofeng Trading — `assets`

- Value: `MNQ`
- Claim file: `data/claims/laofeng-trading/c87ad8ef487d9291.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:6` (field `title`)
- Pass: this pass

Quote:

> 12月21日 MNQ 实盘复盘｜从盘前计划到首单止盈

#### `e22ae718f8c72ebd` — Laofeng Trading — `assets`

- Value: `MNQ`
- Claim file: `data/claims/laofeng-trading/e22ae718f8c72ebd.json`
- Source: `data/youtube/transcripts/UC6WClMPoj6kuZCG556SWnBg/2026-12.jsonl:6` (field `title`)
- Pass: this pass

Quote:

> 12月21日 MNQ 实盘复盘｜从盘前计划到首单止盈

#### `b1f55c61ac82ef8f` — Financial Wisdom — `assets`

- Value: `SOXX`
- Claim file: `data/claims/financial-wisdom/b1f55c61ac82ef8f.json`
- Source: `data/youtube/transcripts/UC3z9dDPBBClk-9IJJlXuMQg/2026-12.jsonl:2` (field `text`)
- Pass: this pass

Quote:

> SOXX on 28th of October 2026 ran into an unfilled gap with the confluence of resistance at the 21 EMA and AVWAP anchored at this swing high.

#### `2176a72d3efdafe2` — Day Trading Geek — `assets`

- Value: `GOLD`
- Claim file: `data/claims/day-trading-geek/2176a72d3efdafe2.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:8` (field `text`)
- Pass: this pass

Quote:

> So this is the only possible on support level that price can buy from, which is around $3,500 per ounce on gold.

#### `302366e4e54a6f16` — Day Trading Geek — `assets`

- Value: `BTC`
- Claim file: `data/claims/day-trading-geek/302366e4e54a6f16.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:5` (field `text`)
- Pass: this pass

Quote:

> So so I'm watching for on BTC.

#### `317bb389d06e681b` — Day Trading Geek — `assets`

- Value: `GOLD`
- Claim file: `data/claims/day-trading-geek/317bb389d06e681b.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-12.jsonl:3` (field `text`)
- Pass: this pass

Quote:

> Now, directly on gold, we're having a sell key level around here on the monthly view.

#### `4e854621649cfa8e` — Day Trading Geek — `assets`

- Value: `GOLD`
- Claim file: `data/claims/day-trading-geek/4e854621649cfa8e.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:7` (field `text`)
- Pass: this pass

Quote:

> I got this sell on gold.

#### `5ad6f1fd1e3e5e3e` — Day Trading Geek — `assets`

- Value: `GOLD`
- Claim file: `data/claims/day-trading-geek/5ad6f1fd1e3e5e3e.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:5` (field `text`)
- Pass: this pass

Quote:

> The sell same sell key level we are having on gold.

#### `731e7219e3586631` — Day Trading Geek — `assets`

- Value: `GOLD`
- Claim file: `data/claims/day-trading-geek/731e7219e3586631.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:5` (field `text`)
- Pass: this pass

Quote:

> But for now I would say there's a there's no clear setup on gold because what I am expecting is for the break to happen first before we start getting sells.

#### `77173593f610e38f` — Day Trading Geek — `assets`

- Value: `BTC`
- Claim file: `data/claims/day-trading-geek/77173593f610e38f.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:6` (field `text`)
- Pass: this pass

Quote:

> Then on BTC let's see what we having right here.

#### `8b6168f46162f155` — Day Trading Geek — `assets`

- Value: `GOLD`
- Claim file: `data/claims/day-trading-geek/8b6168f46162f155.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-12.jsonl:1` (field `text`)
- Pass: this pass

Quote:

> Now on gold, like I was marking now, we have our possible buy key level from a weekly right here.

#### `9d465992cb35d25d` — Day Trading Geek — `assets`

- Value: `GBPUSD`
- Claim file: `data/claims/day-trading-geek/9d465992cb35d25d.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:2` (field `text`)
- Pass: prior

Quote:

> More sell on GBP USD, but let me give you guys some Let me give you the the move how it's going to happen.

#### `a10269b7ad2c9b18` — Day Trading Geek — `assets`

- Value: `GOLD`
- Claim file: `data/claims/day-trading-geek/a10269b7ad2c9b18.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-12.jsonl:3` (field `text`)
- Pass: this pass

Quote:

> So from a no clear setup, but this is a possible move we can expect on gold.

#### `bae63eda74d880fc` — Day Trading Geek — `assets`

- Value: `GOLD`
- Claim file: `data/claims/day-trading-geek/bae63eda74d880fc.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-12.jsonl:3` (field `text`)
- Pass: this pass

Quote:

> Now, directly on gold, we're having a sell key level around here on the monthly view.

#### `c1c2cc3b3774c356` — Day Trading Geek — `assets`

- Value: `BTC`
- Claim file: `data/claims/day-trading-geek/c1c2cc3b3774c356.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:5` (field `text`)
- Pass: this pass

Quote:

> I also have 12 months time frame on BTC, the CROT setup.

#### `d28465f288db7665` — Day Trading Geek — `assets`

- Value: `BTC`
- Claim file: `data/claims/day-trading-geek/d28465f288db7665.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:6` (field `text`)
- Pass: this pass

Quote:

> Then on BTC let's see what we having right here.

#### `dbddc50f07018e3c` — Day Trading Geek — `assets`

- Value: `GOLD`
- Claim file: `data/claims/day-trading-geek/dbddc50f07018e3c.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:5` (field `text`)
- Pass: this pass

Quote:

> Had this sell on XAUUSD.

### stop_rule (1)

#### `cd8553c2c44ff521` — The Inner Circle Trader — `stop_rule`

- Value: `And we'll put the stop loss just above the volume balance I right?`
- Claim file: `data/claims/inner-circle-trader/cd8553c2c44ff521.json`
- Source: `data/youtube/transcripts/UCtjxa77NqamhVC8atV85Rog/2026-12.jsonl:77` (field `text`)
- Pass: this pass

Quote:

> And we'll put the stop loss just above the volume balance I right?

### target_rule (1)

#### `19164d5749d28421` — Day Trading Geek — `target_rule`

- Value: `So initial target can be for price taking out this high which is a daily high.`
- Claim file: `data/claims/day-trading-geek/19164d5749d28421.json`
- Source: `data/youtube/transcripts/UC0kZJEdb71gpMuJ9q04WyYg/2026-11.jsonl:7` (field `text`)
- Pass: this pass

Quote:

> So initial target can be for price taking out this high which is a daily high.

### exit_rule (1)

#### `c8ace4d648b39eb1` — Financial Wisdom — `exit_rule`

- Value: `We exit as soon as an hourly candle closes below the slow EMA.`
- Claim file: `data/claims/financial-wisdom/c8ace4d648b39eb1.json`
- Source: `data/youtube/transcripts/UC3z9dDPBBClk-9IJJlXuMQg/2026-12.jsonl:1` (field `text`)
- Pass: this pass

Quote:

> We exit as soon as an hourly candle closes below the slow EMA.
