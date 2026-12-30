# Chinese and mixed-language rule patterns

This note covers the Chinese pattern module `src/claims/chinese.py` and the
small wiring in `src/claims/extractor.py` and `src/claims/complete_rules.py`.
The module is deterministic and rule based. It makes no model calls and needs
no network. It was added without running the claim pipeline and without
changing any file under `data/`, `specs/` or `src/site/`.

## Sample of stored Chinese text (read only)

The sample covered **286 stored Chinese transcripts** and **32 stored Chinese
blog posts**:

- transcripts: 投机实验室 81, 美股投资网 122, 罗尼交易指南 48, Money or Life
  美股频道 18, XTrader猫姐美股 12, 牛顿师兄 5;
- blog: 罗尼交易指南 (Telegram) 5, 美股投资网 27.

The new channels from the creator search (已泰, 交易倫 - AT, 布欧的量化日记,
罗尼的图表, 美投讲美股) have channel rows and titles but no stored transcripts
yet. Their titles still show the same Chinese rule words (for example 已泰:
“5分钟日内交易策略…EMA20/50/100…回调买入…1.5倍盈亏比止盈止损”; 交易倫 - AT:
“5分鐘精準進場策略…止盈策略”).

Most stored Chinese transcripts are spoken commentary, news or ASR text with
spelling noise (“直损” for 止损, “指引” for 止盈, missing punctuation). Rule
sentences are sparse. Observed sentence shapes and real quotes:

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
  - non-rule guards: 3 regexes for disclaimers, reported speech/commentary and
    negated stops.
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
- ASR errors and homophones (`直损`, `指引`, `布林带有打开`, `三比委托`) are
  not corrected or guessed.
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

## Tests

`tests/claims/test_zh_patterns.py` has 10 offline tests:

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
