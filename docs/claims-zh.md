# Chinese and mixed-language rule patterns

This note covers the Chinese pattern module `src/claims/chinese.py` and the
small wiring in `src/claims/extractor.py` and `src/claims/complete_rules.py`.
The module is deterministic and rule based. It makes no model calls and needs
no network. It was added without running the claim pipeline and without
changing any file under `data/`, `specs/` or `src/site/`.

## Sample of stored Chinese text (read only)

The sample covered **286 stored Chinese-language transcripts** and **32 stored
Chinese blog posts**. A precision pass later also scanned **287 transcript rows
that contain Chinese text**: the same 286 plus one mixed-language row from
StockTalkwithJay美股:

- transcripts: 投机实验室 81, 美股投资网 122, 罗尼交易指南 48, Money or Life
  美股频道 18, XTrader猫姐美股 12, 牛顿师兄 5 (plus 1 mixed row);
- blog: 罗尼交易指南 (Telegram) 5, 美股投资网 27.

The new channels from the creator search (已泰, 交易倫 - AT, 布欧的量化日记,
罗尼的图表, 美投讲美股) have channel rows and titles but no stored transcripts
yet. Their titles still show the same Chinese rule words (for example 已泰:
“5分钟日内交易策略…EMA20/50/100…回调买入…1.5倍盈亏比止盈止损”; 交易倫 - AT:
“5分鐘精準進場策略…止盈策略”).

Most stored Chinese transcripts are spoken commentary, news or ASR text with
spelling noise (“直损” for 止损, “指营” for 止盈, missing punctuation). Rule
sentences are sparse. A small explicit spelling-noise map corrects a few
common homophones for matching only (see the policy pass below). Observed
sentence shapes and real quotes:

| Rule part | Observed shapes | Stored example (source id) |
| --- | --- | --- |
| Asset (标的) | 比特币, 以太坊, 黄金, 原油, 标普500, 纳指, 英伟达, 美光, 公司名 + `(TICKER)` | “我再看一下以太坊…日线图级别…这个位置测试 我们再去考虑做多” (罗尼交易指南 `Cur4uUIUzEU`); “燃料电池能源(FCEL)…目标价从19美元大幅下调至7.50美元” (美股投资网 blog `21b7ba66538a605e`) |
| Timeframe | `5分钟` / `五分钟`, `15分钟`, `1小时`, `4小时`, `日线` / `日线图`, `周线` / `周线图`; `200日线` / `5日线` are moving averages, not timeframes | “4小时1小时依然是在这样的区间内…调整” (罗尼 `AUWFbIsHCtU`); “周线图级别上一周同样受了一个长尾巴的周线” (罗尼 `EF7i0c-UG1o`); “快要摸到200日线的位置” (牛顿师兄 `KKbYuPu-Yeo`) |
| Entry (买入/做多/突破/回踩/站稳/金叉) | condition + action in one clause; full-width comma between clauses; `回踩…做多`, `突破…买入`, `站稳…买入`, `金叉…买入` | “这个位置测试 我们再去考虑做多” (罗尼 `Cur4uUIUzEU`); “50%以下是折扣区 提供买入机会” (投机实验室 `xUFMBzOzU7U`, descriptive talk, not a rule) |
| Exit (止损/止盈/平仓/收盘卖出/目标价) | `收盘卖出`, `跌破…就走人`, `平仓`, `目标价…`; Traditional `收盤賣出`, `跌破支撐就走人` | “設置明確止損線 比如跌破支撐就走人” (美股投资网 `dFzJuHz4lUw`); “目标价从19美元大幅下调至7.50美元” (news, not a rule) |
| Indicator | 均线, 20日均线, 5日线, 200日线, 布林带, RSI, MACD, KDJ, 量能, 成交量; mixed English names next to Chinese with no space | “周线图的布林带有打开” (罗尼 `-oDQgONzCwY`); “结合关键位置和MACD” (投机实验室 `14sTCZs-q70`) |
| Chinese numbers | `百分之五`, `百分之两千二百二十二`, `三成仓`, `两倍止损幅度`, `20日` / `二十日` | “收益率做到了百分之两千二百二十二” (投机实验室 `80Opy64nU8E`); “一周跌掉30%” (罗尼 blog `LNJYZN_791`) |

## What the pattern module adds

`src/claims/chinese.py` owns the Chinese vocabulary and is imported by the
existing extractor, so the output is the same claim record and the same
normalised rule blocks as English claims.

- **Normalisation for matching only.** `normalize_zh()` applies NFKC (so
  full-width digits, Latin letters, `％` and punctuation match) and a
  Traditional-to-Simplified trading character map (買入→买入, 止損→止损,
  日線→日线, 布林帶→布林带, 黃金→黄金, ...). The stored `quoted_text` keeps the
  creator's original characters.
- **No-space matching.** Chinese patterns do not need spaces between words.
  English indicator names use Latin/digit lookarounds instead of `\b`, so
  `RSI上穿50`, `MACD金叉`, `买入QQQ` match next to Chinese characters.
- **Clause splitting.** Full-width commas split Chinese rule clauses into
  separate sentences (entry, stop, exit). Short action-only pieces remain in
  the quote window and are not candidates by themselves.
- **Shapes merged into the shared extractor.**
  - timeframes: 1m/5m/15m/1h/4h/daily/weekly (7 Chinese patterns);
  - assets: 57 Chinese alias patterns for crypto, index/futures, FX, ETFs and
    stocks, merged with the existing alias table;
  - filters/indicators: 22 filter patterns (均线, `20日线` shorthand, 布林带,
    背離, 突破, 回踩, 金叉/死叉, 量能, 支撑/阻力, 趋势, 订单流, RSI/MACD/KDJ);
  - rule parts: 12 pattern groups with 266 top-level alternatives covering
    action words, entry/exit/stop/target, risk, trigger, direction and regime;
  - Chinese numbers: 7 regexes for `百分之…`, `…%`, `三成`, position fractions
    (`三成仓`→0.3, `半仓`→0.5, `满仓`→1.0) and periods (`20日`, `二十日`);
  - non-rule guards: 6 regexes for disclaimers, reported speech/commentary,
    negated stops, market/company news, generic description and trading-word
    commentary (see the precision pass below).
- **Missing fields stay missing.** A half-parsed Chinese or mixed-language
  claim gets `partly_testable`, an empty field, `missing_field` and the
  existing `short_reason` text (for example missing `timeframe` or
  `target/exit`). Negated stops (`不设止损`, `不止损`) stay `None`.
- **`field_source` fields.** Every claim still has `field_source`,
  `field_source_sentence`, `missing_field` and `short_reason`. Chinese patterns
  do not add a new `field_source` value: it stays `null` unless the existing
  `post_header` or reviewed `quote` fill applies, and `field_source_sentence`
  is kept only for a reviewed quote fill.

## Deliberately not parsed

- Timeframes outside the schema (`30分钟`, `2小时`, `月线`) stay `null`; they
  are not mapped to the nearest supported value.
- `5日线`, `20日线`, `五日均线` are parsed as moving-average periods, not as
  the `daily` timeframe. `200日线` and `50周线` are moving averages too.
- ASR errors and homophones outside the small explicit map (`布林带有打开`,
  `三比委托`) are not corrected or guessed; other spelling noise stays
  unmatched. The mapped pairs (`做动 -> 做多` and the ones in the policy pass
  below) are applied only for detection, so the stored quote keeps the
  creator's original characters.
- Descriptive market talk, strategy explainers without an action
  (“溢价区提供卖出机会”), reported speech (“大家都说…”), disclaimers
  (“不构成投资建议”), promotions (“点赞和订阅”) and talk about another
  trader's behaviour do not become claims.
- Discretionary wording without a stated level or threshold (“分批建仓”,
  “视情况止盈”, “结构破坏”, “左侧/右侧”) is not turned into a numeric rule.
  Candlestick names (锤子线, 吞没, 头肩顶) and chart concepts outside the
  existing indicator list are not treated as indicators.
- Position prose without an explicit fraction is not given a guessed size.
  `三成仓` is parsed by `parse_zh_fraction()` for tests/docs, but the claim
  schema has no position-size field; the sentence stays in `risk_rule`.
- Rare Traditional characters outside the small trading-character map stay
  unmatched. Nothing is translated for the stored quote.

## Precision pass on stored transcripts (2026-12-30)

Extraction ran read-only over the 287 transcript rows into a scratch file
(`/tmp`), not into `data/claims/`. No claim pipeline step ran and no stored data
was changed. The 287 rows include the 286 Chinese-language transcripts and one
mixed English/Chinese row (StockTalkwithJay美股, 62 claims).

Final scratch extractor counts:

- **2,659 claims** total: **589 testable**, **1,616 partly_testable**, **454
  not_testable**; 2,597 of the claims come from the 286 Chinese-language
  transcripts;
- by channel: 投机实验室 1,417, 罗尼交易指南 516, 美股投资网 473,
  XTrader猫姐美股 105, Money or Life 美股频道 68, StockTalkwithJay美股 62,
  牛顿师兄 18.

Before any tightening the same run gave 3,098 claims (676 testable, 1,886
partly_testable). Guarding Chinese target, commentary, news and description
took the count to 2,659 and removed many non-rule sentences.

### Hand review

- A first random sample of 50 claims (25 testable, 25 partly_testable) from the
  untightened 3,098-claim run gave **10 correct, 20 partial, 20 false**. Strict
  precision 20%; rule-bearing precision (correct + partial) 60%.
- After the first guard pass, a seeded stratified sample of 40 claims (20
  testable, 20 partly_testable) gave **9 correct, 17 partial, 14 false**. The
  next guard additions removed 8 of those 14 false claims. The 32 remaining
  sample claims, all present in the final 2,659 claims, are **9 correct, 17
  partial, 6 false**: strict precision **28% (9/32)**, rule-bearing precision
  **81% (26/32)**. The 40-case review before the last pass was 22.5% strict and
  65% rule-bearing.

Judged labels: **correct** = the quote states a real trading rule and the
parsed fields match it; **partial** = real strategy/plan/trade-management
content, but a field is weak, missing, a fragment or mixed with another asset;
**false** = commentary, news, company story, reported speech, definition or
anecdote that is not a rule.

Examples from the final sample (quotes shortened):

| Verdict | Quote / source | Why |
| --- | --- | --- |
| correct | “都要等这根 K 线走完 收盘了才算 第一种叫位移 K 线 拿做空来说…” (投机实验室 `G-szvExXIHs`) | Real NQ 1m displacement/structure rule; stop 25–75 points, target 38 points / 1.5R |
| correct | “这根 K 线收盘的时候进场 止损放在它的最低点 目标定一比二…” (投机实验室 `ZGjR6tzCJa8`) | Real NQ 15m rule; entry, stop and 1:2 target match |
| correct | “做多就等线在价格下面 而且是绿的…就收盘进场 止损放在线的下面” (投机实验室 `XGprSA41GNA`) | Real supertrend-style entry and stop; 1:1 partial target |
| correct | “外包线…第二天低开…就在开盘买 止损用固定的金额 出场用…第一个赚钱的开盘” (投机实验室 `3Fxp9ZWWD3A`) | Real ES/BTC daily reversal rule with stop and exit |
| false (removed) | “我們youtube帖子也在財報當天 高位 372貼出我們止盈的訂單…” (美股投资网 `8nWWVrakG58`) | Promo/trade result sentence; final guard removed this claim |
| partial | “如果出现RocketLab 财报没问题…股价却跌了 做好买入的准备…涨了…减仓” (Money or Life 美股频道 `SJVLBuUC7e4`) | Real personal plan, but no stop; keeps `short_reason` |
| partial | “往下追空的话 目标短期先看百分百的扩展位…关键的水平阻力位 这个要先突破之后 我们在这进场” (罗尼交易指南 `DBUUoQPnxu0`) | Real trade plan; no stop, keeps `short_reason` |
| false (removed) | “他指出 标普500指数一旦突破6300点…就會觸發他的“卖出警報”” (美股投资网 `8HfF24g3epI`) | Reported analyst warning, not creator rule; guard rejects it |
| false (removed) | “經營杠杆 雷射器行業…利潤非常驚人…” (美股投资网 `knunaweBO9c`) | Company margin news; guard rejects it |
| false (removed) | “都是买入看涨期权(CALL) 資金金額…997万美元…” (美股投资网 `paEC9wpHv3w`) | Options-flow news; guard rejects it |
| false (remains) | “第二位是胡子哥Alex 他很擅长做空 用2 000的本金…赚到了1 156万美金” (投机实验室 `T1CawPmNG-0`) | Trader biography; still needs a rule-candidate guard |
| false (remains) | “Although the Fed is doing QE, they are buying short-term bonds.” (StockTalkwithJay美股 `BPwQAYnk5JU`) | English sentence in the mixed row; English extractor, not Chinese patterns |

### What was tightened

- Bare `目标` is no longer a rule keyword. It now needs a trading form
  (`目标价`, `目标位`, `目标定`, `下一目标`, ...), so company revenue goals,
  policy goals and analyst targets no longer create claims.
- Added `ZH_COMMENTARY_RE`, `ZH_NEWS_RE` and `ZH_DESCRIPTIVE_RE` plus
  `is_zh_commentary()`; the candidate gate rejects Chinese news, reported
  speech, analyst warnings, corporate metrics, insider/options flow, historical
  trade anecdotes, mindset talk, “should I buy” questions and generic pattern
  descriptions. Real rule sentences pass when they carry a technical rule cue
  or explicit trade action.
- Extended the Traditional-to-Simplified map with the news/analysis characters
  seen in stored text (師→师, 營→营, 潤→润, 華→华, 財→财, 報→报, 額→额, ...).
- Kept `止损单`/`止损盘`, `爆仓就当止损`, `做空基金/机构`, `站稳脚跟` and
  similar non-rule uses out of stop/entry detection; kept `做多的机会` and normal
  position-sizing sentences in parse scope.
- Added 3 offline tests covering 23 real stored false-positive sentences plus
  a positive rule that contains commentary-like words.

### Still over- or under-reads

- Historical trade examples and personal position updates/plans no longer
  become testable: they get `policy_reason` and stay `partly_testable` (see the
  next section). Vague market-plan/watch talk and English/Chinese reported
  speech are rejected by the extended guards.
- One video still produced many overlapping candidates before this pass; the
  same-source merge now collapses those that share assets, timeframe, direction
  and rule action into one claim with `merged_count`.
- Remaining over-reads: the mixed StockTalkwithJay美股 row is parsed by the
  English extractor and still yields English commentary claims; `突破` alone is
  both an indicator and a trigger, so business/tech news can still slip through
  when it has no other guarded word. Some historical or personal quotes may be
  marked by policy but still contain partial rule wording; the policy reason
  keeps them out of testable claims.
- Remaining under-reads: rare Traditional characters and ASR spelling noise
  outside the small explicit map stay unmatched; legitimate rules that mention
  财报, 市场 or 政策 may be filtered when they lack a technical cue; rules
  using bare `目标前高` without one of the accepted target forms now stay
  unparsed; timeframes outside 1m/5m/15m/1h/4h/daily/weekly stay null. The
  current fixture set has no complete, clean stored Chinese rule with all four
  fields, so precision is measured on fragments, case studies and plans.

## Policy, merge and spelling-noise pass (2026-12-30)

Owner decision: historical trade examples and personal position updates or
plans are **not rules**. They keep their parsed data and stay visible, but they
can never be `testable` and cannot produce a spec.

- **`policy_reason` field.** Optional schema field, `trade_case_study`,
  `own_position` or `null`. `src/claims/policy.py` detects English and Chinese
  historical example markers (`Back in 2024 I bought…`, `案例`, `当时`, …) and
  personal position/plan markers (`my position`, `I am long…`, `我目前持有…`,
  `我计划在…买入`, …). A policy claim is forced to `partly_testable` with a
  written `testability_reason` starting `Policy <reason>:`, no `missing_field`
  or `short_reason`, and `review: needs_human`.
- **`merged_count` field and merge rule.** Optional schema field, integer
  >= 1, default 1. `src/claims/merge.py` merges claims from the same source
  (channel, source type, source id) that share the exact asset set, timeframe,
  rule direction, rule action (entry long/short/both, entry, exit, stop,
  target) and policy state. The strongest claim in a group wins (testability
  rank, confidence, field count, then quote length), keeps its quote and rule
  text, and gets `merged_count` equal to the sum of the pieces. Claims with
  different assets, timeframes, directions or policy states never merge.
- **Spelling-noise map.** `ZH_SPELLING_NOISE` in `src/claims/chinese.py` maps
  `指营 -> 止盈`, `直损 -> 止损`, `止赢 -> 止盈`, `做动 -> 做多`. `normalize_zh()`
  applies it before matching, together with NFKC and the Traditional-to-
  Simplified map. The stored creator quote is unchanged.
- **Extended guards.** `ZH_TALK_RE` covers more Chinese reported speech;
  `REPORTED_SPEECH_RE` rejects English reported speech; `ZH_PLAN_TALK_RE`,
  `ZH_PLAN_ACTION_RE` and `TRADE_PLAN_TALK_RE` reject vague watch/plan talk.
  Explicit first-person own-position plans are kept as `policy_reason` claims
  instead of being rejected.
- **Tests.** New `tests/claims/test_policy_merge.py` has 5 offline tests:
  policy in English and Chinese (case study, own position, stated plan), merge
  constraints and strongest-text choice, extraction-level Chinese merge,
  spelling noise, and the reported-speech/plan guards. Existing
  `tests/claims/test_zh_patterns.py` keeps its 13 tests.

Read-only scratch extraction over the same **287 transcript rows** (286
Chinese-language plus 1 mixed StockTalkwithJay美股 row), written only to `/tmp`:

| Stage | Total claims | testable | partly_testable | not_testable | policy claims |
| --- | ---: | ---: | ---: | ---: | ---: |
| Before merge (this pass) | 2,597 | 549 | 1,641 | 407 | 197 (158 `trade_case_study`, 39 `own_position`) |
| After merge | **1,736** | **295** | **1,215** | **226** | 148 (125 `trade_case_study`, 23 `own_position`) |

The merge collapses **861 claims** (2,597 -> 1,736); **498** final claims carry
`merged_count > 1`. The earlier 2,659-claim count was before the added guards
and spelling map. After merge by channel: 投机实验室 784, 罗尼交易指南 380,
美股投资网 393, XTrader猫姐美股 84, Money or Life 美股频道 51,
StockTalkwithJay美股 28, 牛顿师兄 16.

## Tests

`tests/claims/test_zh_patterns.py` has 13 offline tests:

- positive fixture rule sentences: complete Simplified rule, no-space mixed
  rule with 5分钟/标普500/突破/前低/20点/三成仓位, pullback + `五日线` stop,
  Traditional Chinese rule, Chinese numerals (`百分之五`, `两倍`, periods),
  full-width digits/percent;
- partial rules: video missing `target/exit`, blog missing `timeframe`,
  negated stop stays empty; all check `short_reason`/`missing_field`;
- negatives: market commentary, disclaimer, promotion, reported speech,
  descriptive zones and talk about another trader's no-stop habit yield no
  claims.

Run with `PYTHONPATH=src python3 -m pytest tests/claims -q`.
