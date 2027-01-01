# 美投讲美股 free written posts: claims by post (2027-01-01)

Source store: `data/blog/meitou/` (`data/blog/index.jsonl`). Extractor: existing deterministic `claims.extractor.extract_claims` (`rules-v2`) with `source_type: blog`, strict sentence window. Stored text only; no network, model, login or paid service. Each claim stores the post URL and publish date and keeps an exact stored quote window. The channel keeps `scan: false` in `config/claims_sources.yaml`; processed source keys are recorded under `preserved_sources` in `data/claims/processed.json` so a later generic extract run does not prune them.

## Summary

| Measure | Value |
| --- | ---: |
| Stored posts in `data/blog/meitou/` | 1679 |
| — `/whisper/` market articles | 466 |
| — `/tofu/` transcript pages | 1213 |
| Posts that already had claims before this pass | 0 |
| Posts already processed before this pass | 0 |
| Posts extracted in this pass | 1679 |
| Posts with at least one claim after this pass | 733 |
| Posts with zero claims | 946 |
| Claims stored for 美投讲美股 | 1796 |
| Claims created in this pass | 1796 |
| Duplicate claim signatures skipped | 428 |
| Testable | 0 |
| Partly testable | 1106 |
| — partly with a missing field named | 986 |
| — partly one-field-short (`missing_field` set) | 6 |
| Not testable | 690 |

## By post kind / shape

| Post kind | Posts | Posts with claims | Claims | Testable | Partly | Partly with missing field named | Not testable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| whisper | 466 | 78 | 92 | 0 | 52 | 51 | 40 |
| tofu | 1213 | 655 | 1704 | 0 | 1054 | 935 | 650 |

## Claim shapes

| Shape | Claims | Testable | Partly | Partly with missing field named | Not testable |
| --- | ---: | ---: | ---: | ---: | ---: |
| partly_testable — missing timeframe, entry condition, exit or stop | 766 | 0 | 766 | 766 | 0 |
| not_testable — No asset and no timeframe named; cannot map the rule to market data. | 690 | 0 | 0 | 0 | 690 |
| partly_testable — missing timeframe, entry condition | 169 | 0 | 169 | 169 | 0 |
| partly_testable — policy trade_case_study | 89 | 0 | 89 | 0 | 0 |
| partly_testable — missing timeframe, exit or stop | 40 | 0 | 40 | 40 | 0 |
| partly_testable — policy own_position | 31 | 0 | 31 | 0 | 0 |
| partly_testable — missing timeframe | 5 | 0 | 5 | 5 | 0 |
| partly_testable — missing entry condition, exit or stop | 4 | 0 | 4 | 4 | 0 |
| partly_testable — missing asset, entry condition, exit or stop | 1 | 0 | 1 | 1 | 0 |
| partly_testable — missing entry condition | 1 | 0 | 1 | 1 | 0 |

## Per-post table

| # | item_id | kind | date | title | url | chars | claims | testable | partly | not | missing fields (partly) |
| ---: | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | `ebb5b550c12657a8` | tofu | 2020-03-14 | 美股市场是怎么割韭菜的？上一次美股崩盘——区块链泡沫 | https://www.jdbinvesting.com/tofu/KxlMB-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 2 | `99fa766fa815bf41` | tofu | 2020-03-24 | 美联储史上最强救市，为何引发空前绝后的恐慌？ | https://www.jdbinvesting.com/tofu/BaKI1-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 3 | `b562fddf9d89aaf3` | tofu | 2020-05-02 | 如何正确的抄底原油？揭秘油罐产业(Oil Tanker)暴利！一代人发家致富的绝佳机会？ | https://www.jdbinvesting.com/tofu/YgYt3-TOFU | 359 | 0 | 0 | 0 | 0 | — |
| 4 | `ebfeddfe95e549d6` | tofu | 2020-07-09 | Netflix如何极致操纵财报？一招教你挤出所有财报水分！！ | https://www.jdbinvesting.com/tofu/YCRNZ-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 5 | `41451fe14d6bf7e6` | tofu | 2020-08-05 | 想要赚别人赚不到的钱？你就得了解别人不了解的好公司！\| #SCI #WM | https://www.jdbinvesting.com/tofu/9FqlC-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 6 | `2af50b9f6d4daddc` | tofu | 2020-08-08 | 为什么微软要藏钱？收购TikTok背后，有何真实的盘算？ | https://www.jdbinvesting.com/tofu/A5CLk-TOFU | 598 | 0 | 0 | 0 | 0 | — |
| 7 | `64ca3251e2846baa` | tofu | 2020-08-15 | 大公司财报，从何入手？手把手教你读财报，看透微软这家公司！ | https://www.jdbinvesting.com/tofu/gJnPj-TOFU | 601 | 0 | 0 | 0 | 0 | — |
| 8 | `2cad9a45e7089ca3` | tofu | 2020-08-20 | 既有翻倍上涨潜力，还能抵御股市大跌风险，这几家游戏公司你不该错过！\| #ATVI #EA #TTWO | https://www.jdbinvesting.com/tofu/bJ0lP-TOFU | 365 | 0 | 0 | 0 | 0 | — |
| 9 | `9b00ed1432b9d917` | tofu | 2020-08-22 | 被忽略的大牛股：一支行业小特斯拉，一支地表最强避险股！攻守兼备，躺着赚钱！\| Boston Beer SAM & Dollar General DG深度分析 \| #SAM #DG | https://www.jdbinvesting.com/tofu/WKq4r-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 10 | `d639d9837bba8a1e` | tofu | 2020-08-29 | 科技股面临崩盘？！这股市还能涨多久？还有什么机会？？ | https://www.jdbinvesting.com/tofu/Jjdl5-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 11 | `d30d858ddf1535d6` | tofu | 2020-09-15 | 亚马逊Amazon，最被误解的科技股？！暴跌后，浮现真正机会？！#AMZN | https://www.jdbinvesting.com/tofu/xKDVu-TOFU | 506 | 0 | 0 | 0 | 0 | — |
| 12 | `219a5856b3accd72` | tofu | 2020-09-18 | 美股格局巨变，市场地震成新常态？老方法行不通了，投资者要如何应对？ | https://www.jdbinvesting.com/tofu/VLMeo-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 13 | `5faff816f5f5a77f` | tofu | 2020-09-26 | 美股十月动荡继续，哪只股票能无视大选和疫情，专注复苏？\| Caterpillar CAT 深度分析 \| #CAT | https://www.jdbinvesting.com/tofu/vpVcb-TOFU | 393 | 0 | 0 | 0 | 0 | — |
| 14 | `039573daf28ca91c` | tofu | 2020-10-07 | 为何波音屡屡“重锤“砸向自己？内外交困的波音将迎来转机？最全波音基本面分析！结尾有美投君亲自做的估值 #BA | https://www.jdbinvesting.com/tofu/D0GQc-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 15 | `e20a502380cb1fb6` | tofu | 2020-10-16 | 你坚信的市场共识，正在让你亏钱！再不改变，就晚了！\|大选，刺激方案，低利率 | https://www.jdbinvesting.com/tofu/6DX0Q-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 16 | `3260a6c98458a25a` | tofu | 2020-10-31 | 2020年最关键一月来临！美股是继续下跌？还是触底反弹？了解这三点，就能安心赚钱！ | https://www.jdbinvesting.com/tofu/YiYCg-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 17 | `c9cd4bc04d348941` | tofu | 2020-11-08 | 【个股解析】大选落幕，出现绝佳投资机会！各位看官，是时候开始未来4年的投资布局了！早行动，早赚钱！\| Adobe ADBE & Home Depot HD深度分析 \| #ADBE #HD | https://www.jdbinvesting.com/tofu/0P9p0-TOFU | 396 | 0 | 0 | 0 | 0 | — |
| 18 | `60d36868fdc6037f` | tofu | 2020-11-12 | 眼馋“趴地股”暴涨？被动荡的市场收割韭菜？看清这三点，你就知道该买还是该卖了！ | https://www.jdbinvesting.com/tofu/9c5mN-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 19 | `f3d90b82ceadff9d` | tofu | 2020-11-16 | 下一个暴富的机会将是大麻股？！若机会来临，你该如何投资？ | https://www.jdbinvesting.com/tofu/H5WCa-TOFU | 392 | 0 | 0 | 0 | 0 | — |
| 20 | `01affccf0da3f55f` | tofu | 2020-11-29 | 12月美股，多方势力角力，担忧升级！夹缝中，出现难得长期投资机会，不可错过！\| 高盛GS & Mastercard MA深度分析 \| #GS #MA | https://www.jdbinvesting.com/tofu/vbm1d-TOFU | 392 | 0 | 0 | 0 | 0 | — |
| 21 | `8c6db3f3a2d85e83` | tofu | 2020-12-13 | 【2020.12.13】你的投资正面临哪些风险？怎样应对下一次回调？同时不错过当下赚钱机会？ | https://www.jdbinvesting.com/tofu/GUnOW-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 22 | `99f5270744adb8b7` | tofu | 2021-01-01 | 【个股解析】2021，最强10只股票！选股思路，2021各行业趋势，冷门机会，你要该知道的都在这了！ | https://www.jdbinvesting.com/tofu/kQt1O-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 23 | `aa16b665d6464ff2` | tofu | 2021-01-17 | 2021年，美股如何布局？——拜登篇 | https://www.jdbinvesting.com/tofu/SVUv0-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 24 | `43163022d61a5a3b` | tofu | 2021-01-23 | 2021年，如何布局？暴涨的价值股？！！绝对颠覆你的想象！ | https://www.jdbinvesting.com/tofu/U9AM8-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 25 | `ab7a0da24f6228c1` | tofu | 2021-01-28 | 2021，散户狂热情绪达到巅峰！美股险象环生，你该如何应对？ | https://www.jdbinvesting.com/tofu/PUUhf-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 26 | `3b1431ed50d9d901` | tofu | 2021-01-29 | 财报季出现绝佳机会！出财报后，我立刻加仓的两只股票 \| 微软MSFT & AMD 深度分析 \| #MSFT #AMD | https://www.jdbinvesting.com/tofu/t4NAU-TOFU | 373 | 1 | 0 | 1 | 0 | timeframe / exit or stop ×1 |
| 27 | `a046e1c238c9cc1c` | tofu | 2021-02-05 | 逆天财报后，一支买入，一支观望！\| 苹果AAPL & 谷歌GOOGL 深度分析 \| #AAPL #GOOGL #GOOG | https://www.jdbinvesting.com/tofu/aeBgs-TOFU | 529 | 0 | 0 | 0 | 0 | — |
| 28 | `2fb8baf54d27366b` | tofu | 2021-02-08 | 你真的了解台积电吗？台积电+芯片行业深度分析。最低调的暴涨股，你值得拥有！ | https://www.jdbinvesting.com/tofu/10T5G-TOFU | 512 | 0 | 0 | 0 | 0 | — |
| 29 | `d530c8ade2bf1a52` | tofu | 2021-02-08 | 你真的了解台积电吗？台积电+芯片行业深度分析。最低调的暴涨股，你值得拥有！ | https://www.jdbinvesting.com/tofu/t8VHB-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 30 | `9bdafbcb8746f081` | tofu | 2021-02-12 | 比特币暴涨背后有何隐情？上车？还是套现？美投君给你答案！【2021.02.11】 | https://www.jdbinvesting.com/tofu/RqUAI-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 31 | `0ec337bd8e898523` | tofu | 2021-02-15 | 如何找到别人看不到的投资机会？ | https://www.jdbinvesting.com/tofu/00eWS-TOFU | 2807 | 4 | 0 | 2 | 2 | policy trade_case_study ×2 |
| 32 | `c9b1b4d9bfc237ef` | tofu | 2021-02-21 | 直播对话“元宇宙第一分析师”马天诣先生 | https://www.jdbinvesting.com/tofu/CBOrH-TOFU | 1403 | 2 | 0 | 0 | 2 | — |
| 33 | `ff72e03e4b1eaafb` | tofu | 2021-02-22 | 投资ARK前，你必须知道的事！9成散户都因为不了解这点，亏了钱【2021.02.21】ARK方舟基金 | https://www.jdbinvesting.com/tofu/HSSqB-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 34 | `8e82e760f535189d` | tofu | 2021-02-22 | 投资ARK前，你必须知道的事！9成散户都因为不了解这点，亏了钱【2021.02.21】ARK方舟基金 | https://www.jdbinvesting.com/tofu/U2wV5-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 35 | `355969350cc07ffb` | tofu | 2021-02-23 | 读财报入门 | https://www.jdbinvesting.com/tofu/m4R5a-TOFU | 4296 | 2 | 0 | 0 | 2 | — |
| 36 | `d396a43b1d517889` | tofu | 2021-02-25 | 长期利率陡增，你该怎么办？美股回调还会继续吗？当前投资机会汇总，及具体操作 | https://www.jdbinvesting.com/tofu/Wvdq5-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 37 | `a2b8af487c1f2682` | tofu | 2021-03-02 | 如何快速分析公司的盈利模式 | https://www.jdbinvesting.com/tofu/VK8oM-TOFU | 3874 | 1 | 0 | 0 | 1 | — |
| 38 | `39cb28c9284abb24` | tofu | 2021-03-06 | 股市坐过山车！现在你该怎么操作？介绍一只应对动荡市场的，完美股票！【2021.03.05】\| 伯克希尔哈撒韦BRK.A BRK.B 深度分析 \| #BRK.A #BRK.B | https://www.jdbinvesting.com/tofu/Qw635-TOFU | 401 | 0 | 0 | 0 | 0 | — |
| 39 | `9fdfc7f3cedf6d2a` | tofu | 2021-03-14 | Palantir：市场上最具争议的股票！没有之一！买还是不买？ | https://www.jdbinvesting.com/tofu/76Io4-TOFU | 5656 | 1 | 0 | 0 | 1 | — |
| 40 | `175ecec029dff300` | tofu | 2021-03-18 | 为什么说银行股的上涨还远没有结束？ | https://www.jdbinvesting.com/tofu/1KZ30-TOFU | 4227 | 2 | 0 | 0 | 2 | — |
| 41 | `a566c572f0bf475d` | tofu | 2021-03-18 | 复盘2021年我最看好的10支股票【2021.03.18】 | https://www.jdbinvesting.com/tofu/vaNKw-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 42 | `1656eb7563af12ef` | tofu | 2021-03-26 | 巴菲特的投资思维 | https://www.jdbinvesting.com/tofu/Q6Vq4-TOFU | 4501 | 4 | 0 | 3 | 1 | timeframe / entry condition / exit or stop ×3 |
| 43 | `c1bf6e4568b7ea26` | tofu | 2021-03-28 | 美股发生格局性变化！4月美股，如何布局？【2021.03.27】 | https://www.jdbinvesting.com/tofu/ohBif-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 44 | `ef3d275a59c0d4d8` | tofu | 2021-04-04 | 一家高手偏爱的公司，一支值得每个投资者持有的股票！【2021-04-03】\| Costco COST深度分析 \| #COST | https://www.jdbinvesting.com/tofu/6Rjr7-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 45 | `d59846b21b19083a` | tofu | 2021-04-04 | 如何分析公司管理层？ | https://www.jdbinvesting.com/tofu/6cLG6-TOFU | 3802 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 46 | `c797b0913da47019` | tofu | 2021-04-16 | 改变格局的财报，未来的投资预期完全改变！财报后，使我坚定持有的两只股票【2021-04-15】\| 高盛 & JPM 深度分析 \| #GS #JPM | https://www.jdbinvesting.com/tofu/aRRoZ-TOFU | 388 | 0 | 0 | 0 | 0 | — |
| 47 | `086258d75f82b881` | tofu | 2021-04-18 | 经济复苏最强板块中，一只不可忽视的潜力股！又有哪些要避开的雷？\| 周期型股票 \| AirBnb ABNB深度分析 \| #ABNB | https://www.jdbinvesting.com/tofu/cz7ZZ-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 48 | `d844ef727dafb754` | tofu | 2021-04-18 | 想大笔赚钱，必须学会控制风险！如何从收益风险比的角度选择投资？ | https://www.jdbinvesting.com/tofu/dVb4i-TOFU | 4060 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 49 | `03dc0e21eb30fe82` | tofu | 2021-04-26 | 支付行业深度分析：这块蛋糕有多大？怎么分的？谁最值得投资？谁最可能是颠覆者？\| 支付行业 \| SQ深度分析 \| #SQ #MA #V #PYPL | https://www.jdbinvesting.com/tofu/xh9q7-TOFU | 387 | 0 | 0 | 0 | 0 | — |
| 50 | `276293a6c45065d3` | tofu | 2021-04-26 | 如何用利率判断市场趋势 | https://www.jdbinvesting.com/tofu/eMx1K-TOFU | 3646 | 1 | 0 | 1 | 0 | policy trade_case_study ×1 |
| 51 | `036507e32cd6c4be` | tofu | 2021-05-02 | ETF高阶玩法 | https://www.jdbinvesting.com/tofu/FMfQy-TOFU | 4857 | 4 | 0 | 0 | 4 | — |
| 52 | `344ddf120c99b6d6` | tofu | 2021-05-03 | 泰勒公式与收益率曲线 | https://www.jdbinvesting.com/tofu/4t7ot-TOFU | 4809 | 1 | 0 | 0 | 1 | — |
| 53 | `196c89cf5edeb3af` | tofu | 2021-05-07 | 美股主旋律变了！下半年3大危机已悄然浮现，你的投资必须改变！【2021-05-06】 | https://www.jdbinvesting.com/tofu/OE4lu-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 54 | `763447a54437576e` | tofu | 2021-05-09 | 经济周期科普 | https://www.jdbinvesting.com/tofu/DwAlG-TOFU | 4458 | 0 | 0 | 0 | 0 | — |
| 55 | `9023e0594d28efdb` | tofu | 2021-05-09 | 经济周期科普 | https://www.jdbinvesting.com/tofu/7F9M4-TOFU | 4513 | 0 | 0 | 0 | 0 | — |
| 56 | `527c3a5d88203f77` | tofu | 2021-05-23 | 史上最强财报季后，是利好出尽即将回调？还是新一轮牛市信号？ | https://www.jdbinvesting.com/tofu/sbiTe-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 57 | `311fdbe6c01a6d28` | tofu | 2021-05-24 | Smart Beta自上而下的投资思维 | https://www.jdbinvesting.com/tofu/5g766-TOFU | 4150 | 0 | 0 | 0 | 0 | — |
| 58 | `4a661c5506966a82` | tofu | 2021-05-30 | 六月美股，这三件足以撼动市场的大事，你必须清楚！ 【05-29-2021】 | https://www.jdbinvesting.com/tofu/JnPob-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 59 | `b780ad36d9df3026` | tofu | 2021-06-06 | 相对估值法 上 | https://www.jdbinvesting.com/tofu/ULPdx-TOFU | 4242 | 0 | 0 | 0 | 0 | — |
| 60 | `e07939fcd4e6ab01` | tofu | 2021-06-15 | 相对估值法 下 | https://www.jdbinvesting.com/tofu/KOGaN-TOFU | 4145 | 1 | 0 | 0 | 1 | — |
| 61 | `d5837d1ba9724e1b` | tofu | 2021-06-21 | 板块轮动彻底结束了？下半年这几个投资机会，你不能错过！【2021-06-20】 | https://www.jdbinvesting.com/tofu/qWTYs-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 62 | `69a0bbca73c58015` | tofu | 2021-06-26 | 15分钟，看懂油价走势，了解能源行业全部投资机会！ | https://www.jdbinvesting.com/tofu/mxct3-TOFU | 5203 | 3 | 0 | 2 | 1 | timeframe / entry condition / exit or stop ×2 |
| 63 | `1ebd2048afb96467` | tofu | 2021-06-28 | 2021下半年，有哪些可以提前布局的机会？下半年市场、个股全解读 【2021-06-27】 | https://www.jdbinvesting.com/tofu/jaR6f-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 64 | `d471fe3c4c17b35f` | tofu | 2021-07-04 | AI行业深度分析 | https://www.jdbinvesting.com/tofu/8YsPg-TOFU | 4455 | 0 | 0 | 0 | 0 | — |
| 65 | `f3794aac303c47b5` | tofu | 2021-07-05 | 一家沉睡多年的巨头，面临关键转折点！放下成见，让你看到新的投资机会！\| 百度BIDU深度分析 \| 2021-07-04 | https://www.jdbinvesting.com/tofu/pZXCn-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 66 | `caace3daaf156c85` | tofu | 2021-07-11 | AI行业个股投资机会全网罗 | https://www.jdbinvesting.com/tofu/7g9nD-TOFU | 5368 | 1 | 0 | 0 | 1 | — |
| 67 | `d761a3c8f82c81e6` | tofu | 2021-07-11 | 美投君21年精准押中英伟达：趁行业还未爆发，抓紧埋伏机会！一代人一次的商机，你该如何布局？ | https://www.jdbinvesting.com/tofu/Zz6zD-TOFU | 5433 | 0 | 0 | 0 | 0 | — |
| 68 | `d9a11e8f2c66e350` | tofu | 2021-07-19 | 如何分析现金流量表 | https://www.jdbinvesting.com/tofu/zIGBZ-TOFU | 5299 | 0 | 0 | 0 | 0 | — |
| 69 | `112285c81aaab580` | tofu | 2021-07-25 | 市场大跌将至？这几只股票，能保护你的投资！\| 美股 \| 期权 \| 2021-07-24 | https://www.jdbinvesting.com/tofu/2qiuv-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 70 | `5ce3fff3fc36b7c6` | tofu | 2021-08-01 | 如何正确使用杠杆？ | https://www.jdbinvesting.com/tofu/FbfAp-TOFU | 5325 | 8 | 0 | 4 | 4 | policy trade_case_study ×2; timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 71 | `ffd8dce779d1a0a9` | tofu | 2021-08-02 | 8月美股，开始恐高？别急，这一板块还留有机会！\| 美股 \| 医疗行业深度分析 \| 2021-08-01 | https://www.jdbinvesting.com/tofu/4qpPJ-TOFU | 388 | 0 | 0 | 0 | 0 | — |
| 72 | `51bfa5f172fc2800` | tofu | 2021-08-09 | 不止你一个在恐高！回调真的要来了？分享一个有趣的猜想，摸清市场涨跌的真正逻辑 | https://www.jdbinvesting.com/tofu/IWkDl-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 73 | `51b7b9e763a49b0a` | tofu | 2021-08-13 | 【短视频】Square SQ投资复盘 \| 投资SQ的核心逻辑；是否可以买入？ | https://www.jdbinvesting.com/tofu/mwW9d-TOFU | 353 | 0 | 0 | 0 | 0 | — |
| 74 | `2c262a042cffe172` | tofu | 2021-08-15 | reflation是什么？ | https://www.jdbinvesting.com/tofu/7Lhuy-TOFU | 4739 | 0 | 0 | 0 | 0 | — |
| 75 | `2f9c784aa82cd640` | tofu | 2021-08-15 | reflation是什么？ | https://www.jdbinvesting.com/tofu/dFu8z-TOFU | 4757 | 0 | 0 | 0 | 0 | — |
| 76 | `be67cb4a356e7603` | tofu | 2021-08-15 | 失业率最全科普！ | https://www.jdbinvesting.com/tofu/gWs4x-TOFU | 4034 | 1 | 0 | 0 | 1 | — |
| 77 | `eb0ea3774875d0e1` | tofu | 2021-08-15 | 失业率最全科普！ | https://www.jdbinvesting.com/tofu/DC0al-TOFU | 4016 | 0 | 0 | 0 | 0 | — |
| 78 | `1ab48c8ddf88dc68` | tofu | 2021-08-16 | 2021年最热IPO：HOOD vs COIN！擂台PK，投资谁？怎么投？一目了然！ | https://www.jdbinvesting.com/tofu/ppLI5-TOFU | 357 | 0 | 0 | 0 | 0 | — |
| 79 | `8e5c1d52f928b8b9` | tofu | 2021-08-20 | 【短视频】“劫富济贫”的Robinhood罗宾汉，是如何变成“以贫养富”的？ | https://www.jdbinvesting.com/tofu/MOBMx-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 80 | `f865772ff0829c0a` | tofu | 2021-08-22 | 股票回购对市场有何影响？ | https://www.jdbinvesting.com/tofu/qWkYr-TOFU | 4693 | 1 | 0 | 0 | 1 | — |
| 81 | `e584d25e688165f1` | tofu | 2021-08-23 | Delta肆虐！美联储放水即将结束！市场还能撑多久？\| 美股 \| 市场 \| 2021-08-22 | https://www.jdbinvesting.com/tofu/vMchE-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 82 | `6f084906974e4a68` | tofu | 2021-08-27 | 【短】【复盘系列】美股不确定性陡增！COST成为最强防御股？ | https://www.jdbinvesting.com/tofu/ABE3d-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 83 | `d5c6a02e3457d2a5` | tofu | 2021-09-03 | 【短】【复盘系列】股价翻倍的高盛GS，仍被低估？现在是追高是否可行？ | https://www.jdbinvesting.com/tofu/5iI09-TOFU | 349 | 0 | 0 | 0 | 0 | — |
| 84 | `1d386c4d92260be3` | tofu | 2021-09-06 | 你见过确定性的高速增长吗？这样一只百里挑一的优质股，却少有人听说！ | https://www.jdbinvesting.com/tofu/eitiD-TOFU | 348 | 0 | 0 | 0 | 0 | — |
| 85 | `1f64a599b24667c1` | tofu | 2021-09-13 | 一个看似无聊，实际高爆发的行业！你都错过了哪些赚钱机会？\| 行业深度分析 \| 2021-09-12 | https://www.jdbinvesting.com/tofu/ctLHQ-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 86 | `860a0e39ee7b5f46` | tofu | 2021-09-13 | 网络安全行业中两家优质公司 | https://www.jdbinvesting.com/tofu/2jSUz-TOFU | 6018 | 0 | 0 | 0 | 0 | — |
| 87 | `e5cba3cc52875f91` | tofu | 2021-09-20 | 美股市场分析：2大回调导火索，2个大跌救生圈。了解这4点，年内交易不用愁！ | https://www.jdbinvesting.com/tofu/qmGVZ-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 88 | `8683cddb3f643089` | tofu | 2021-09-21 | 人口趋势将如何影响美股 | https://www.jdbinvesting.com/tofu/rpucs-TOFU | 5153 | 0 | 0 | 0 | 0 | — |
| 89 | `2c4fbaed842f55a3` | tofu | 2021-09-27 | 监管风波下的中概股 | https://www.jdbinvesting.com/tofu/WEPTp-TOFU | 5231 | 1 | 0 | 0 | 1 | — |
| 90 | `cf8b7d03b97a726d` | tofu | 2021-10-04 | 市场大回调！是机遇还是陷阱？抄底有方法，你抄对了吗？\| 市场分析 \| 2021-10-03 | https://www.jdbinvesting.com/tofu/p6ZmQ-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 91 | `aef00381e7c3b087` | tofu | 2021-10-24 | Facebook的投资双刃剑！公司文化问题，以及它的长期增长潜力 | https://www.jdbinvesting.com/tofu/hET8t-TOFU | 4642 | 0 | 0 | 0 | 0 | — |
| 92 | `264642d8848999d0` | tofu | 2021-10-25 | 美元与市场的关系 | https://www.jdbinvesting.com/tofu/NGEey-TOFU | 4703 | 0 | 0 | 0 | 0 | — |
| 93 | `d560713dec4a657f` | tofu | 2021-10-31 | 如何分析公司的财务健康 | https://www.jdbinvesting.com/tofu/JXP5D-TOFU | 4902 | 0 | 0 | 0 | 0 | — |
| 94 | `13be8630d4d43167` | tofu | 2021-11-08 | 元宇宙来了！哪些是骗局？哪些是机会？未来10年的投资布局，在此一举！ | https://www.jdbinvesting.com/tofu/dRQ28-TOFU | 388 | 0 | 0 | 0 | 0 | — |
| 95 | `6bcea37fb2eceb03` | tofu | 2021-11-08 | 深度解析3家元宇宙公司 上 | https://www.jdbinvesting.com/tofu/n3DP1-TOFU | 4360 | 0 | 0 | 0 | 0 | — |
| 96 | `eafd523f60c9cf06` | tofu | 2021-11-14 | 深度解析3家元宇宙公司 下 | https://www.jdbinvesting.com/tofu/Q45tg-TOFU | 4749 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 97 | `9d411436ad6037bc` | tofu | 2021-11-15 | 21年股市竟与99年和13年如此相似？！对比历史，预示大事即将发生？ | https://www.jdbinvesting.com/tofu/a5V8P-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 98 | `bbc2ea817525d91e` | tofu | 2021-11-22 | PayPal到底有多差？竟能3个月跌40%？！跌出黄金坑？还是价值陷阱？ | https://www.jdbinvesting.com/tofu/JtP0Z-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 99 | `c3af8ecfc59eb86d` | tofu | 2021-11-28 | 奢侈品行业深度分析 | https://www.jdbinvesting.com/tofu/deKYW-TOFU | 5881 | 1 | 0 | 0 | 1 | — |
| 100 | `a5003636b91c7633` | tofu | 2021-12-05 | 如何通过大宗商品了解市场 | https://www.jdbinvesting.com/tofu/SQCax-TOFU | 5179 | 1 | 0 | 0 | 1 | — |
| 101 | `2521e3fbef34664c` | tofu | 2021-12-13 | 医美行业深度分析 | https://www.jdbinvesting.com/tofu/tSM8D-TOFU | 5710 | 0 | 0 | 0 | 0 | — |
| 102 | `6f4840947d494636` | tofu | 2021-12-20 | 美投君2021最看好的10只股票复盘+展望！投资心得^_^ + 血泪教训T T | https://www.jdbinvesting.com/tofu/vrH99-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 103 | `0896c5ab0776f34d` | tofu | 2021-12-20 | 2021年，美投君个人的一些投资心得，和失败教训 | https://www.jdbinvesting.com/tofu/cfw8i-TOFU | 4697 | 3 | 0 | 0 | 3 | — |
| 104 | `f60cf0e214d80d2a` | tofu | 2021-12-24 | 【个股解析】2022年，最强10只股票！网罗2022最强趋势，让你提前乘上风口！ | https://www.jdbinvesting.com/tofu/4KIDL-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 105 | `a4d5aec5375abcdd` | tofu | 2021-12-31 | 【个股解析】2022年，最强10支股票！网罗2022最强趋势，让你提前乘上风口！（下） | https://www.jdbinvesting.com/tofu/JmPDc-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 106 | `10bedf26c044d8fa` | tofu | 2022-01-10 | 成也“美联储”，败也“美联储”！09-13年与20-22年美联储政策对比：看懂市场未来走势！ | https://www.jdbinvesting.com/tofu/t9Y2T-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 107 | `d5662aa89bf7c5a8` | tofu | 2022-01-17 | 2022美股投资布局：通胀？加息？股市动荡？1条逻辑，3个方法，帮你稳定赚钱！ | https://www.jdbinvesting.com/tofu/E8bEZ-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 108 | `a38e3209e2c5270a` | tofu | 2022-01-23 | 【市场追踪】别再被误导了！市场下跌的真正原因在此！你该如何正确应对？ | https://www.jdbinvesting.com/tofu/WS8qF-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 109 | `490ad738901dc6f5` | tofu | 2022-01-30 | 崩盘继续？还是快速反弹？历史早已给了我们答案！73年&18年的崩盘与当今市场惊人的相似！ | https://www.jdbinvesting.com/tofu/2HiW5-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 110 | `6e086579ef66ab77` | tofu | 2022-01-31 | 缩表科普与上次缩表回顾 | https://www.jdbinvesting.com/tofu/w0GQN-TOFU | 5139 | 0 | 0 | 0 | 0 | — |
| 111 | `b629b716b21ef1eb` | tofu | 2022-02-07 | 2022将成为房地产最火爆一年？北美房地产行业最全分析！行业内有何投资机会？ | https://www.jdbinvesting.com/tofu/v9DE4-TOFU | 5242 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 112 | `db24f4a698a1bd1a` | tofu | 2022-02-13 | 盘点历史上历次大通胀！他们都是如何发展和结束的？现在的通胀最终会走向何方？ | https://www.jdbinvesting.com/tofu/WPCb4-TOFU | 407 | 0 | 0 | 0 | 0 | — |
| 113 | `72e028eddbeef258` | tofu | 2022-02-14 | GDP科普 | https://www.jdbinvesting.com/tofu/YTR0V-TOFU | 4799 | 2 | 0 | 0 | 2 | — |
| 114 | `cf6ef3754107c12b` | tofu | 2022-02-14 | GDP科普 | https://www.jdbinvesting.com/tofu/jmhKf-TOFU | 4817 | 0 | 0 | 0 | 0 | — |
| 115 | `194c3228b34fb248` | tofu | 2022-02-27 | 美股出现关键转折点！抄底机会来了？ | https://www.jdbinvesting.com/tofu/UGDkf-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 116 | `f93be5a7cf82273b` | tofu | 2022-02-28 | 银行股JPM, BAC, GS核心财报分析 | https://www.jdbinvesting.com/tofu/yQfGv-TOFU | 4886 | 0 | 0 | 0 | 0 | — |
| 117 | `c84b8844288bf054` | tofu | 2022-03-07 | 大科技？稳定涨？别再被亚马逊骗了？不了解这点，千万别投亚马逊！ | https://www.jdbinvesting.com/tofu/dwZdX-TOFU | 565 | 0 | 0 | 0 | 0 | — |
| 118 | `244a1a472736455c` | tofu | 2022-03-14 | 巴菲特选股6原则！是时候重新审视你的投资了 | https://www.jdbinvesting.com/tofu/Jusqa-TOFU | 5211 | 1 | 0 | 0 | 1 | — |
| 119 | `6a6021513160be61` | tofu | 2022-03-21 | 如何分析一支零售股 | https://www.jdbinvesting.com/tofu/7H17a-TOFU | 5163 | 1 | 0 | 0 | 1 | — |
| 120 | `65deda18a7949908` | tofu | 2022-04-03 | 美股将面临40年未预之大风险？！风险中却藏有巨大商机？ | https://www.jdbinvesting.com/tofu/Zu1av-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 121 | `04193237ae5a468f` | tofu | 2022-04-04 | 收益率曲线倒挂对市场的影响 | https://www.jdbinvesting.com/tofu/UPIZO-TOFU | 4654 | 1 | 0 | 0 | 1 | — |
| 122 | `e4ffc5aea0fb0ce8` | tofu | 2022-04-04 | 收益率曲线倒挂对市场的影响 | https://www.jdbinvesting.com/tofu/JZJ18-TOFU | 4621 | 0 | 0 | 0 | 0 | — |
| 123 | `c6a59c5f0128c47a` | tofu | 2022-04-10 | 市场混乱，一大类股票却出现清晰信号！该跑路？还是抄底？ | https://www.jdbinvesting.com/tofu/AE8NW-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 124 | `9aa8cb472462216a` | tofu | 2022-04-11 | 当前市场下，一个最佳对冲策略！ | https://www.jdbinvesting.com/tofu/DLBMF-TOFU | 4609 | 3 | 0 | 1 | 2 | policy own_position ×1 |
| 125 | `59321a7c4bb0c66e` | tofu | 2022-04-25 | Credit Spread的科普与分析 | https://www.jdbinvesting.com/tofu/yAu6f-TOFU | 5389 | 1 | 0 | 0 | 1 | — |
| 126 | `62666a41c89b632c` | tofu | 2022-04-25 | Credit Spread的科普与分析 | https://www.jdbinvesting.com/tofu/CwlSY-TOFU | 5417 | 0 | 0 | 0 | 0 | — |
| 127 | `e7ff056dd3e69450` | tofu | 2022-05-01 | 如何靠选股跑赢大盘 | https://www.jdbinvesting.com/tofu/HRy0H-TOFU | 5119 | 3 | 0 | 0 | 3 | — |
| 128 | `81d7f1e89e416ee9` | tofu | 2022-05-02 | 忍痛清仓一支股。。。内含当前市场分析 | https://www.jdbinvesting.com/tofu/ZvnDv-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 129 | `de07b446d8bffe84` | tofu | 2022-05-06 | 支付行业在经济下行时的趋势更新 | https://www.jdbinvesting.com/tofu/WHsBp-TOFU | 5445 | 0 | 0 | 0 | 0 | — |
| 130 | `ed54cc278e95cecf` | tofu | 2022-05-08 | VIX的科普与应用 | https://www.jdbinvesting.com/tofu/McvtQ-TOFU | 5180 | 2 | 0 | 0 | 2 | — |
| 131 | `fa1c7e75d83ec556` | tofu | 2022-05-09 | 美股市场惊天反转！市场怎么了？拐点将至？还是崩盘降临？ | https://www.jdbinvesting.com/tofu/MGd8A-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 132 | `4b05bcb7cb5a5187` | tofu | 2022-05-22 | 如何找到被错杀的好公司？介绍两套选股思路，定位6只优质股，8只成长股！ | https://www.jdbinvesting.com/tofu/gqJYQ-TOFU | 405 | 0 | 0 | 0 | 0 | — |
| 133 | `db9243c7faf80f18` | tofu | 2022-05-29 | 【ETF】不想再操心了？这3只ETF，让你平稳穿越牛熊！跌能拿得住，涨也不怕踏空！ | https://www.jdbinvesting.com/tofu/oZQ6t-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 134 | `9473493ae9f050ed` | tofu | 2022-05-30 | 熊市更适合选股？3家经受住了熊市考验的好公司！ | https://www.jdbinvesting.com/tofu/irslq-TOFU | 6025 | 0 | 0 | 0 | 0 | — |
| 135 | `44e47b8a8dbd3f44` | tofu | 2022-06-05 | 如何用M2预判通胀 | https://www.jdbinvesting.com/tofu/jiuW4-TOFU | 4244 | 0 | 0 | 0 | 0 | — |
| 136 | `c2519bae722d5e71` | tofu | 2022-06-05 | 如何用M2提前预判通胀走势 | https://www.jdbinvesting.com/tofu/1bQJw-TOFU | 3589 | 0 | 0 | 0 | 0 | — |
| 137 | `22b49f93f413ac06` | tofu | 2022-06-06 | 多方数据证明，经济衰退在所难免？！美股接下来怎么走？ | https://www.jdbinvesting.com/tofu/eHxgP-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 138 | `c0449f0a48ce8b2a` | tofu | 2022-06-12 | 经济下行？股市崩溃？一类股票让你安心度过难关！ | https://www.jdbinvesting.com/tofu/ND1Xe-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 139 | `0c318ccd47b0c9c1` | tofu | 2022-06-12 | 5大实用另类指标 | https://www.jdbinvesting.com/tofu/SHTrq-TOFU | 5109 | 0 | 0 | 0 | 0 | — |
| 140 | `c61dd4f6f0ff0209` | tofu | 2022-06-19 | 美联储一错再错的原因竟然是这？！这样的美联储还能信吗？！ | https://www.jdbinvesting.com/tofu/scb2t-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 141 | `18957141e5d19585` | tofu | 2022-06-19 | 消费者信心指数科普 | https://www.jdbinvesting.com/tofu/kueD0-TOFU | 4945 | 0 | 0 | 0 | 0 | — |
| 142 | `ef5bbe8ced41028d` | tofu | 2022-06-19 | 消费者信心指数科普 | https://www.jdbinvesting.com/tofu/QXjoZ-TOFU | 4975 | 0 | 0 | 0 | 0 | — |
| 143 | `a49f9b4e02362a42` | tofu | 2022-06-26 | 熊市想抄底？先看看巴菲特选股6原则！是时候重新审视你的投资了 | https://www.jdbinvesting.com/tofu/1TF45-TOFU | 404 | 0 | 0 | 0 | 0 | — |
| 144 | `119228bb6fb0f7c9` | tofu | 2022-06-26 | 分析师评级有没有用？ | https://www.jdbinvesting.com/tofu/5CtyK-TOFU | 4835 | 4 | 0 | 1 | 3 | timeframe / entry condition ×1 |
| 145 | `f875d5c0efee1f56` | tofu | 2022-07-03 | 到底该逃命，还是抄底？下半年投资，你必须知道的事！ | https://www.jdbinvesting.com/tofu/YK0a5-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 146 | `6cf817e5b2f14342` | tofu | 2022-07-10 | 一口气了解08年崩盘前，市场都发生了什么？ | https://www.jdbinvesting.com/tofu/jpuVR-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 147 | `d8404bb2c906a9c6` | tofu | 2022-07-11 | Intuit个股深度分析 | https://www.jdbinvesting.com/tofu/fo2eM-TOFU | 6830 | 1 | 0 | 0 | 1 | — |
| 148 | `518f407aba13391b` | tofu | 2022-07-17 | 1982年，市场发生了什么？竟与现在一模一样？通胀引发的衰退，投资者该如何应对？历史早已给了我们答案！ | https://www.jdbinvesting.com/tofu/GLJdF-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 149 | `ea825b1e173fd4dc` | tofu | 2022-07-18 | 医疗板块2022下半年更新 | https://www.jdbinvesting.com/tofu/YAjbG-TOFU | 4725 | 0 | 0 | 0 | 0 | — |
| 150 | `b86ddae497cdfbb8` | tofu | 2022-07-24 | 21世纪的4次大熊市，都是在何种情况下彻底反弹的？对我们今天有何借鉴？ | https://www.jdbinvesting.com/tofu/SFKAb-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 151 | `9db289de9d334351` | tofu | 2022-07-25 | Q2银行财报深度分析 | https://www.jdbinvesting.com/tofu/KT8k1-TOFU | 5987 | 0 | 0 | 0 | 0 | — |
| 152 | `54725ebbe24e6d4a` | tofu | 2022-07-28 | “美元升值”正在成为市场一大威胁！对你有何影响？ | https://www.jdbinvesting.com/tofu/yU0sx-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 153 | `21f6cc82f9773fe6` | tofu | 2022-08-01 | 前瞻指标Housing Permit | https://www.jdbinvesting.com/tofu/0C10S-TOFU | 4837 | 0 | 0 | 0 | 0 | — |
| 154 | `d22e5a2632a1eeea` | tofu | 2022-08-01 | 科普前瞻指标Housing Permit | https://www.jdbinvesting.com/tofu/zkAmQ-TOFU | 4805 | 0 | 0 | 0 | 0 | — |
| 155 | `90bc4d9899da673d` | tofu | 2022-08-07 | 别再被谷歌骗了！投资谷歌你必须要了解的事！ | https://www.jdbinvesting.com/tofu/5r2Lb-TOFU | 490 | 0 | 0 | 0 | 0 | — |
| 156 | `d4dbfdbcc9d42caf` | tofu | 2022-08-12 | 为什么说迪士尼完胜Netflix？迪士尼终于出投资机会！？现在关注还不算太晚！ | https://www.jdbinvesting.com/tofu/nMiYh-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 157 | `c0c583233f0b181b` | tofu | 2022-08-15 | 股市节节攀升，但危机已悄然浮现！这究竟是熊市反弹，还是牛市开始？ | https://www.jdbinvesting.com/tofu/cE0eM-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 158 | `8783cd1aaec19515` | tofu | 2022-08-15 | 币圈暴露有史以来最大漏洞！往后会一蹶不振？还是新的机会？美投君带你深挖币圈的"雷曼时刻" | https://www.jdbinvesting.com/tofu/MFhRB-TOFU | 5419 | 6 | 0 | 0 | 6 | — |
| 159 | `079aa5b7d0062e75` | tofu | 2022-08-22 | 不了解这点，千万别买芯片股！芯片行业一大命运轮回！30年来无一家公司幸免！ | https://www.jdbinvesting.com/tofu/urrVn-TOFU | 352 | 0 | 0 | 0 | 0 | — |
| 160 | `1a7519d4a47c4d3f` | tofu | 2022-08-22 | 零售财报显示衰退已至！ | https://www.jdbinvesting.com/tofu/1Vt22-TOFU | 5527 | 2 | 0 | 0 | 2 | — |
| 161 | `ec5f053176e56e10` | tofu | 2022-08-25 | 2022Q3财报：英伟达历史“最糟”财报，带来了怎样的机会？ | https://www.jdbinvesting.com/tofu/BaLIa-TOFU | 6029 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 162 | `fa810b3e51ea62fd` | tofu | 2022-08-28 | 【能力升级】上班族投资必看：一份投资规划，能给你带来怎样的改变？做一次改变一生！ | https://www.jdbinvesting.com/tofu/jE8LS-TOFU | 389 | 0 | 0 | 0 | 0 | — |
| 163 | `1da985c4da44358f` | tofu | 2022-08-29 | 宠物行业深度分析 | https://www.jdbinvesting.com/tofu/Nj8My-TOFU | 5359 | 0 | 0 | 0 | 0 | — |
| 164 | `dd8c8828662a5104` | tofu | 2022-09-05 | 衰退来了！美股还会跌多少？美股历史上5次最相似衰退，市场都发生了什么？对现在有何启发？ | https://www.jdbinvesting.com/tofu/fNADi-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 165 | `9f671060eeef3696` | tofu | 2022-09-06 | NFT科普与未来发展 | https://www.jdbinvesting.com/tofu/qm0t2-TOFU | 5299 | 2 | 0 | 1 | 1 | policy trade_case_study ×1 |
| 166 | `262d173dadfd63f0` | tofu | 2022-09-12 | 想投资芯片行业？不了解这些，你一定会犯错！18分钟手把手教你投资芯片行业！ | https://www.jdbinvesting.com/tofu/bSa5B-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 167 | `d37b0680027dbea0` | tofu | 2022-09-19 | 【市场追踪】别被CPI通胀数据骗了！真实情况超乎你的想象！市场会如何应对？ | https://www.jdbinvesting.com/tofu/TOYlJ-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 168 | `ec57906161533f0e` | tofu | 2022-09-20 | 4季度将成美股重要转折点？4大风险将左右你的投资！ | https://www.jdbinvesting.com/tofu/XQq8i-TOFU | 437 | 0 | 0 | 0 | 0 | — |
| 169 | `9fe53c96a1384316` | tofu | 2022-09-26 | 加息这么久了，通胀为什么一直下不来？！美联储努力时，居然有人在捣乱！ | https://www.jdbinvesting.com/tofu/Q9uaq-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 170 | `e9cb207e9b23fde5` | tofu | 2022-09-26 | 你手中的芯片股，该弃还是该留？看懂这几个数据，马上了解答案！ | https://www.jdbinvesting.com/tofu/R1NfZ-TOFU | 6361 | 0 | 0 | 0 | 0 | — |
| 171 | `29bab000e552fd9d` | tofu | 2022-10-03 | 如何看懂资金流向？ | https://www.jdbinvesting.com/tofu/gYNbF-TOFU | 6056 | 5 | 0 | 0 | 5 | — |
| 172 | `ff01054988d558c2` | tofu | 2022-10-10 | 别再担心眼前的熊市了！美股10年长牛关键因素消失！美股长期悬了？ | https://www.jdbinvesting.com/tofu/hEJJA-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 173 | `027604e3cbcb1b80` | tofu | 2022-10-10 | 如何从零开始分析一家公司？ | https://www.jdbinvesting.com/tofu/E10It-TOFU | 5156 | 1 | 0 | 0 | 1 | — |
| 174 | `7e37ddc215bcb33f` | tofu | 2022-10-17 | 美国通胀，还得看中国？！中国消化了多少通胀？现实超出你的想象！ | https://www.jdbinvesting.com/tofu/SAgkC-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 175 | `69cd000b4be4042f` | tofu | 2022-10-17 | 如何从零开始分析一个行业？ | https://www.jdbinvesting.com/tofu/zayvQ-TOFU | 4446 | 0 | 0 | 0 | 0 | — |
| 176 | `b84bef42d26564d5` | tofu | 2022-10-31 | 通胀？衰退？从大科技崩盘，看宏观经济！ | https://www.jdbinvesting.com/tofu/GgUGI-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 177 | `9456b2106cad4329` | tofu | 2022-10-31 | Q3银行财报透露关键经济预期！ | https://www.jdbinvesting.com/tofu/B5CaH-TOFU | 5112 | 0 | 0 | 0 | 0 | — |
| 178 | `330a92d04fff6d25` | tofu | 2022-11-07 | 94年股市发生了什么？为何成为史上唯一一次经济软着陆？我们真的无法复制吗？ | https://www.jdbinvesting.com/tofu/N9I04-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 179 | `d5c571ac6c45d7f7` | tofu | 2022-11-08 | 伯南克获诺贝尔经济学奖！拯救了08年金融危机的他，又做出了什么伟大的贡献？ | https://www.jdbinvesting.com/tofu/eIrNw-TOFU | 4980 | 0 | 0 | 0 | 0 | — |
| 180 | `da247905cd3b31ae` | tofu | 2022-11-13 | 股市来到最关键时刻！惊天反弹，能否延续？改变命运的机会即将到来？ | https://www.jdbinvesting.com/tofu/2B7bW-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 181 | `16258b8418355109` | tofu | 2022-11-14 | 什么价值股可以在熊市中安心渡劫？ | https://www.jdbinvesting.com/tofu/VJhjr-TOFU | 465 | 0 | 0 | 0 | 0 | — |
| 182 | `0962de59e19e5dfc` | tofu | 2022-11-17 | 2022Q4财报：科技股集体塌房！为何英伟达能够幸免？最新财报显示：英伟达已经触底！机会来了？ | https://www.jdbinvesting.com/tofu/RONT7-TOFU | 5297 | 0 | 0 | 0 | 0 | — |
| 183 | `3d72b3ab6c4b5a10` | tofu | 2022-11-21 | 为何说FTX破产仅仅是个开始？币圈更大危机已悄然降临！是否会牵连股市，成为今年最大黑天鹅？ | https://www.jdbinvesting.com/tofu/xliQ7-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 184 | `2a79185e17352d76` | tofu | 2022-11-21 | 房地产市场最深度分析！ | https://www.jdbinvesting.com/tofu/YiH2w-TOFU | 5424 | 2 | 0 | 0 | 2 | — |
| 185 | `e1fb9f6f0c338dec` | tofu | 2022-11-28 | 如何用“赌博思维”炒股 | https://www.jdbinvesting.com/tofu/en6Tr-TOFU | 3873 | 1 | 0 | 0 | 1 | — |
| 186 | `7b59dcc31ec1b293` | tofu | 2022-12-05 | 【市场追踪】桥水一篇内部研究揭露了市场真相！如此反弹，你敢继续投资吗？ | https://www.jdbinvesting.com/tofu/KqfCs-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 187 | `2c1a7ea60c71ab2a` | tofu | 2022-12-12 | 【能力升级】新手勿入！这6大投资误区，越是高手越容易犯错！巴菲特都逃不过的致命教训！ | https://www.jdbinvesting.com/tofu/8tP23-TOFU | 357 | 0 | 0 | 0 | 0 | — |
| 188 | `20970bf4f17cb8be` | tofu | 2022-12-13 | 美债才是当前最大危机？美债扩张规模已经失控！美联储都管不住了？ | https://www.jdbinvesting.com/tofu/8OrWC-TOFU | 5177 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 189 | `d2bfddc4160a2d0f` | tofu | 2022-12-18 | 2022我获得了哪些教训？是什么让我避免亏钱？ | https://www.jdbinvesting.com/tofu/W02nr-TOFU | 361 | 0 | 0 | 0 | 0 | — |
| 190 | `34d705ce9d7135ac` | tofu | 2022-12-19 | 2022年的投资感悟 | https://www.jdbinvesting.com/tofu/UgGFa-TOFU | 4277 | 1 | 0 | 0 | 1 | — |
| 191 | `4412c4d0cc77e36a` | tofu | 2022-12-26 | 2023美股最大风险，美债危机即将上演？美债规模已经失控！美联储都管不住了？ | https://www.jdbinvesting.com/tofu/llCP4-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 192 | `7bcff4e234b30694` | tofu | 2022-12-27 | 为什么一月份的市场总是涨得最多？ | https://www.jdbinvesting.com/tofu/19SGN-TOFU | 4489 | 3 | 0 | 0 | 3 | — |
| 193 | `b3a23175d7aa6ccd` | tofu | 2023-01-10 | 如何利用衰退翻身致富？2023一场被人为操纵的衰退，一次千载难逢的翻身机会！ | https://www.jdbinvesting.com/tofu/DT6Yl-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 194 | `e33558f722de17a8` | tofu | 2023-01-10 | 2023的投资布局和计划 | https://www.jdbinvesting.com/tofu/9tHRZ-TOFU | 5399 | 5 | 0 | 2 | 3 | policy own_position ×2 |
| 195 | `0d9561765575a2d6` | tofu | 2023-01-16 | 衰退的3种结局，你必须了解！2023买什么股票？如何调整？全在这儿了！ | https://www.jdbinvesting.com/tofu/oTGwj-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 196 | `a746d57885375a2b` | tofu | 2023-01-23 | 从银行财报看美国经济！软着陆即将成型？银行说一套做一套，我们应该如何解读？ | https://www.jdbinvesting.com/tofu/E9zd4-TOFU | 6182 | 1 | 0 | 0 | 1 | — |
| 197 | `f60e25760c12cdbc` | tofu | 2023-01-31 | 2023房地产REITs的投资逻辑 | https://www.jdbinvesting.com/tofu/bySJF-TOFU | 6099 | 0 | 0 | 0 | 0 | — |
| 198 | `f4e69ace3cca7f6d` | tofu | 2023-02-05 | 牛市真的要来了？现在不上车还能赶上这波吗？最诡异的反弹，需要你特殊的应对！ | https://www.jdbinvesting.com/tofu/O6Z0X-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 199 | `ce13c14d735bdeb4` | tofu | 2023-02-07 | 2023币圈的3大趋势和2大风险 | https://www.jdbinvesting.com/tofu/Z9Ced-TOFU | 5184 | 2 | 0 | 0 | 2 | — |
| 200 | `bf8df94ef84814ba` | tofu | 2023-02-13 | ChatGPT投资处处是坑！但却隐藏绝佳机会！如何正确投资？ | https://www.jdbinvesting.com/tofu/6dNc9-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 201 | `e335b826b8107de3` | tofu | 2023-02-14 | 如何分析SaaS公司 | https://www.jdbinvesting.com/tofu/Yj7E9-TOFU | 5860 | 1 | 0 | 0 | 1 | — |
| 202 | `ebbb3e9230cdbca6` | tofu | 2023-02-19 | 通胀会反复吗？一组数据揭示意外答案！一期视频，全年受用！通胀发展可能超乎你的想象！ | https://www.jdbinvesting.com/tofu/ioSIL-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 203 | `a4aa3a21a11c778a` | tofu | 2023-02-28 | 支付行业Q4最新深度分析 | https://www.jdbinvesting.com/tofu/wV3d2-TOFU | 6495 | 0 | 0 | 0 | 0 | — |
| 204 | `e0ea2e3ff6d72863` | tofu | 2023-03-07 | 芯片行业2023最新分析 | https://www.jdbinvesting.com/tofu/URMSL-TOFU | 6737 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 205 | `7206efd7876a1c44` | tofu | 2023-03-12 | 银行豪赌，创业圈团灭，美联储坐享其成！SVB关门背后的真相究竟如何？真正的风险还未降临？！ | https://www.jdbinvesting.com/tofu/F2fZI-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 206 | `3edffa75b0990245` | tofu | 2023-03-13 | 冷门公司系列：集SaaS，AI，金融于一身！能增长还巨稳的老牌巨头！动荡市场下，最受欢迎的隐藏机会 | https://www.jdbinvesting.com/tofu/R8Fvq-TOFU | 6733 | 0 | 0 | 0 | 0 | — |
| 207 | `55173b3f4f87c029` | tofu | 2023-03-15 | 银行暴雷事件竟有如此大影响？美股站上关键十字路口！向左天堂，向右地狱！ | https://www.jdbinvesting.com/tofu/HLoNf-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 208 | `35678f4a7ef78b39` | tofu | 2023-03-19 | 【市场追踪】40年一遇！一类投资终于出机会！可惜懂得人太少，你可千万别错过~ | https://www.jdbinvesting.com/tofu/Jyf4z-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 209 | `222168effaaf4efa` | tofu | 2023-03-20 | 两周时间，市场巨变！专业投资者如何看待当前市场变化？我们又该如何调整？ | https://www.jdbinvesting.com/tofu/EKOt4-TOFU | 471 | 0 | 0 | 0 | 0 | — |
| 210 | `ca52925134cd2d9c` | tofu | 2023-04-03 | 如何投资优先股 | https://www.jdbinvesting.com/tofu/8q790-TOFU | 5804 | 0 | 0 | 0 | 0 | — |
| 211 | `8b0b26bfd2166ffd` | tofu | 2023-04-10 | 美元走势正在颠覆美股交易逻辑！如何看懂美元走势？他将会产生什么影响？ | https://www.jdbinvesting.com/tofu/gzJUp-TOFU | 5465 | 0 | 0 | 0 | 0 | — |
| 212 | `a623f71a6f34e922` | tofu | 2023-04-16 | 15年来最大破产潮席卷美国！居然砸出美股最好机会？！ | https://www.jdbinvesting.com/tofu/MiZwv-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 213 | `6e0448b3f099fd04` | tofu | 2023-04-18 | 确定的爆发机会？还是骗人的镜花水月？清洁能源行业如何投资？机会到底在哪？ | https://www.jdbinvesting.com/tofu/tzD8d-TOFU | 6376 | 1 | 0 | 0 | 1 | — |
| 214 | `4661f343126fabe3` | tofu | 2023-04-22 | 美元霸权遭遇史上最大挑战！去美元化浪潮，将终结美股40年牛市逻辑？ | https://www.jdbinvesting.com/tofu/0g25q-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 215 | `12b008a178241da6` | tofu | 2023-04-24 | 银行数据显示，危机竟使美国经济逆势腾飞？是衰退前的回光返照，还是软着陆的开始？ | https://www.jdbinvesting.com/tofu/rvAIO-TOFU | 6489 | 1 | 0 | 0 | 1 | — |
| 216 | `0d00d9b76b36c3d5` | tofu | 2023-04-30 | ChatGPT的具体冲击出现了！AI革新后，谷歌首次财报暴露巨大隐患！未来恐怕悬了？ | https://www.jdbinvesting.com/tofu/vFPAv-TOFU | 511 | 0 | 0 | 0 | 0 | — |
| 217 | `0428e7ce1bd11ee0` | tofu | 2023-05-08 | 苹果估值虚高是美股最大风险？要想了解美股投资，先要看懂苹果估值！ | https://www.jdbinvesting.com/tofu/55fCo-TOFU | 6314 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 218 | `0dab192465a292b5` | tofu | 2023-05-16 | 比特币新一轮洗礼后，暴露全新价值！比特币的极限究竟有多高？ | https://www.jdbinvesting.com/tofu/Ef32I-TOFU | 5281 | 0 | 0 | 0 | 0 | — |
| 219 | `b597fc7246ead421` | tofu | 2023-05-28 | 牛市已来！能否持续？市场风险激增！却隐藏一个未被关注的机会！ | https://www.jdbinvesting.com/tofu/r4LVm-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 220 | `cdefb110d5208630` | tofu | 2023-06-01 | AI大火，大涨背后机会所剩无几？一家隐藏AI股，即将触底反弹！ | https://www.jdbinvesting.com/tofu/zql6u-TOFU | 6223 | 1 | 0 | 0 | 1 | — |
| 221 | `5c08c7a139dec36d` | tofu | 2023-06-04 | AI狂热竟与00年互联网如此相似？！现在AI暴涨是泡沫吗？未来会如何发展？#ai #chatgpt #nvidia | https://www.jdbinvesting.com/tofu/RxZ88-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 222 | `023e73f7da0ed78a` | tofu | 2023-06-05 | 半年翻两倍？！英伟达真的值这么多钱吗？一份英伟达估值给你答案！ | https://www.jdbinvesting.com/tofu/HVO6T-TOFU | 464 | 0 | 0 | 0 | 0 | — |
| 223 | `88e7d862145dce1a` | tofu | 2023-06-11 | 如何找到最具潜力AI股？别再看英伟达了！AI投资真正天花板在这儿！ | https://www.jdbinvesting.com/tofu/OuyPX-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 224 | `aa2be79a1dafe85b` | tofu | 2023-06-19 | 美股外有什么好的投资机会？ | https://www.jdbinvesting.com/tofu/QSq4q-TOFU | 404 | 0 | 0 | 0 | 0 | — |
| 225 | `6044a527ec5f881e` | tofu | 2023-06-25 | 股市太高，无法选股？两套选股模型，帮你轻松找到美股捡漏机会！ | https://www.jdbinvesting.com/tofu/IuF2j-TOFU | 400 | 0 | 0 | 0 | 0 | — |
| 226 | `36392cfba13f01bf` | tofu | 2023-06-26 | 为何说空头都是美股最聪明的人？他们如何影响市场？我们散户怎么利用信息差？ | https://www.jdbinvesting.com/tofu/nqrY8-TOFU | 6001 | 9 | 0 | 5 | 4 | policy trade_case_study ×4; timeframe / entry condition / exit or stop ×1 |
| 227 | `189cca93ee10b16b` | tofu | 2023-06-30 | 《战胜华尔街》— 彼得林奇 | https://www.jdbinvesting.com/tofu/njn1S-TOFU | 12242 | 7 | 0 | 1 | 6 | policy trade_case_study ×1 |
| 228 | `3a6cf86cccb70609` | tofu | 2023-07-02 | 下半年美股投资，抓住这一点，即可轻松赚钱！市场又将被“意外”包裹，你该如何应对？ | https://www.jdbinvesting.com/tofu/Tw35O-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 229 | `c1923fad912edcba` | tofu | 2023-07-03 | 电动车行业深度解析！三大类电动车公司，你该如何投资？ | https://www.jdbinvesting.com/tofu/8Eu8h-TOFU | 6325 | 1 | 0 | 0 | 1 | — |
| 230 | `90a970ab0fc9a801` | tofu | 2023-07-09 | 下半年这2类股票，让你安心投资！3类股票，出现抄底机会？哪些陷阱，必须避开？ | https://www.jdbinvesting.com/tofu/RVJxg-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 231 | `122110f23b07f8d5` | tofu | 2023-07-11 | Q2财报季，你该关注哪些机会？为何它如此关键？AI，云计算，芯片，银行，零售分别该如何布局？ | https://www.jdbinvesting.com/tofu/KEXQq-TOFU | 448 | 0 | 0 | 0 | 0 | — |
| 232 | `575fb40ccc158b4d` | tofu | 2023-07-18 | 未来10年，美股投资即将进入全新时代！“后现代周期”会发生哪些改变？你该如何应对？ | https://www.jdbinvesting.com/tofu/WCO3U-TOFU | 7452 | 0 | 0 | 0 | 0 | — |
| 233 | `b506f68fe379a954` | tofu | 2023-07-24 | 投资自动驾驶，你必须了解的技术真相！两大技术流派分别有何优势和弱点？ | https://www.jdbinvesting.com/tofu/4OvKm-TOFU | 6301 | 1 | 0 | 0 | 1 | — |
| 234 | `34c2cb96dbe1b0d9` | tofu | 2023-07-30 | 美国经济拐点已现？财报季分歧加剧！房地产成关键变量？我都做了哪些调整？ | https://www.jdbinvesting.com/tofu/TPewG-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 235 | `dda81bfbe6c30b21` | tofu | 2023-07-31 | 【行业追踪】美国房地产反常火爆，能否持续？为何说房地产将成为美国软着陆的关键？ | https://www.jdbinvesting.com/tofu/JT6tz-TOFU | 5698 | 0 | 0 | 0 | 0 | — |
| 236 | `1a0bd9e9ea5be21e` | tofu | 2023-08-06 | 美债连遭3记重锤！后续如何发展？TLT表现稀碎，能否补救？ | https://www.jdbinvesting.com/tofu/kVvUs-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 237 | `e225c161ecc13aa4` | tofu | 2023-08-07 | 最危险的地方，就是最赚钱的地方！一家周期股，基本面从崩盘到复苏，投资机会来了？ | https://www.jdbinvesting.com/tofu/6Mebm-TOFU | 5979 | 1 | 0 | 0 | 1 | — |
| 238 | `9c4a01d963f5863f` | tofu | 2023-08-14 | AI会把股市推到多高？AI股连续大跌是否是危机信号？为什么说AI必成泡沫？ | https://www.jdbinvesting.com/tofu/jVeS2-TOFU | 352 | 0 | 0 | 0 | 0 | — |
| 239 | `451eac9ba10f19a9` | tofu | 2023-08-14 | 【行业追踪】为何提高生产力才是AI投资关键？生成式AI能给哪些领域带来质变？ | https://www.jdbinvesting.com/tofu/9bKPw-TOFU | 6554 | 0 | 0 | 0 | 0 | — |
| 240 | `538c9889ac950535` | tofu | 2023-08-20 | 95年市场竟与现在一模一样？不降息也能高速增长？未来机会竟然在这儿？！ | https://www.jdbinvesting.com/tofu/8iZV2-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 241 | `fa8c1a28c8a9c77c` | tofu | 2023-08-22 | 特斯拉的各项业务都值多少钱？上限在哪？一份量化估值给你答案！ | https://www.jdbinvesting.com/tofu/GQoRW-TOFU | 415 | 0 | 0 | 0 | 0 | — |
| 242 | `61be054fccc1625c` | tofu | 2023-08-28 | 为何华为，AMD，博通都无法威胁英伟达？CUDA到底有多厉害？凭什么让英伟达一家独大？ | https://www.jdbinvesting.com/tofu/M51bF-TOFU | 5742 | 0 | 0 | 0 | 0 | — |
| 243 | `011150d5179db1ed` | tofu | 2023-09-05 | 美国消费真的还很强吗？消费拐点已现，历史再次重演！衰退能否避免？ | https://www.jdbinvesting.com/tofu/1RaYu-TOFU | 5811 | 1 | 0 | 0 | 1 | — |
| 244 | `e850ad36b362e7b5` | tofu | 2023-09-10 | 全网唯一讲解！两家超冷门好公司！用颠覆性的模式，赚颠覆性的钱！ | https://www.jdbinvesting.com/tofu/89c80-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 245 | `bc44e1b7a06b1162` | tofu | 2023-09-11 | 什么是边缘计算？为什么说AI都不如他上限高？天量估值市场，英伟达是怎样布局的？ | https://www.jdbinvesting.com/tofu/GT5pP-TOFU | 6109 | 0 | 0 | 0 | 0 | — |
| 246 | `c330c78cca3a78ff` | tofu | 2023-09-17 | 减肥药，未来十年的投资机会！？万亿空白市场！超30%增长！下一个改变命运的机会来了？ | https://www.jdbinvesting.com/tofu/lNyy6-TOFU | 357 | 0 | 0 | 0 | 0 | — |
| 247 | `fb628b160dbef8a8` | tofu | 2023-09-18 | 美国经济其实早已衰退？复苏已然发生？财报季过后，美国众板块给出诡异信号！ | https://www.jdbinvesting.com/tofu/ZyfOZ-TOFU | 468 | 0 | 0 | 0 | 0 | — |
| 248 | `18a52f5d42502359` | tofu | 2023-09-24 | 一信号显示，通胀将卷土重来？！历史重演，通胀是否会再次冲击股市？ | https://www.jdbinvesting.com/tofu/jjfzv-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 249 | `561633ef6dfe4fbd` | tofu | 2023-09-25 | 中国风险如何影响苹果？定性+定量分析 | https://www.jdbinvesting.com/tofu/fOWZ6-TOFU | 6103 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 250 | `207911ebbbe5d052` | tofu | 2023-10-15 | 以巴战争对股市没影响？！别急！历史告诉我们，真正的冲击还未到来！ | https://www.jdbinvesting.com/tofu/0NrIO-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 251 | `2d98dea5bf331431` | tofu | 2023-10-17 | 什么是Dojo？为何说他是特斯拉最重要的项目？是炒作？还是颠覆性的机会？ | https://www.jdbinvesting.com/tofu/1wRHR-TOFU | 484 | 0 | 0 | 0 | 0 | — |
| 252 | `d6f9d48da07184aa` | tofu | 2023-10-21 | 2023Q3财报：特斯拉23年Q3财报分析，抄底机会来了？ | https://www.jdbinvesting.com/tofu/uQaz8-TOFU | 6454 | 0 | 0 | 0 | 0 | — |
| 253 | `ae0e628d01fd70eb` | tofu | 2023-10-24 | 如何投资周期股？ | https://www.jdbinvesting.com/tofu/xcxzE-TOFU | 6688 | 4 | 0 | 1 | 3 | policy trade_case_study ×1 |
| 254 | `4cc2232bb416ffc8` | tofu | 2023-10-31 | 军工股即将迎来发展黄金期？你知道该如何投资军工股吗？ | https://www.jdbinvesting.com/tofu/so9ev-TOFU | 5771 | 0 | 0 | 0 | 0 | — |
| 255 | `bbdf4e5cb4aa6929` | tofu | 2023-11-06 | 财政政策对于股市有何影响？为什么说它是今年股市最重要的因素？ | https://www.jdbinvesting.com/tofu/iDo2L-TOFU | 460 | 0 | 0 | 0 | 0 | — |
| 256 | `172e288273cb20fd` | tofu | 2023-11-06 | 美股隐藏操盘手现身！一出手美股就大涨？牛市能被操盘出来吗？ | https://www.jdbinvesting.com/tofu/F0eyj-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 257 | `9e021aed3cdad396` | tofu | 2023-11-14 | 通胀反复成美股最大风险？数据显示，通胀即将导致衰退！ | https://www.jdbinvesting.com/tofu/HFB9h-TOFU | 470 | 0 | 0 | 0 | 0 | — |
| 258 | `34c4d763ceb32f63` | tofu | 2023-11-21 | 从IBM的没落中看苹果沉浮！股王没落是客观规律？还是人为造成？ | https://www.jdbinvesting.com/tofu/VJgNh-TOFU | 6707 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 259 | `7bd11dcf1e27acd2` | tofu | 2023-12-02 | 23年科技股表现竟与70年“漂亮50”如此相似？从历史中看懂特斯拉，英伟达等科技巨头未来走势！ | https://www.jdbinvesting.com/tofu/WPyuw-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 260 | `4488a435089b595f` | tofu | 2023-12-04 | ARM，占据所有黄金增长领域，为何备受争议？是机会？还是陷阱？ | https://www.jdbinvesting.com/tofu/3yZeh-TOFU | 6542 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 261 | `7e9bbf3aeeea8a21` | tofu | 2023-12-11 | 特斯拉能源做什么的？为何增长最快，却最被忽视？9000亿估值项目，能为特斯拉带来质变吗？ | https://www.jdbinvesting.com/tofu/m9WE7-TOFU | 6462 | 0 | 0 | 0 | 0 | — |
| 262 | `0c26b4c86f1ae40d` | tofu | 2023-12-12 | 如何做到低风险高收益 | https://www.jdbinvesting.com/tofu/W2oKi-TOFU | 3913 | 1 | 0 | 0 | 1 | — |
| 263 | `6aa70586e218f1c2` | tofu | 2023-12-12 | ETF初阶和中阶玩法 #YouTube搬运 | https://www.jdbinvesting.com/tofu/8mkOP-TOFU | 5673 | 2 | 0 | 1 | 1 | policy own_position ×1 |
| 264 | `4cfb138f7c81d97f` | tofu | 2023-12-12 | 如何正确地做资产配置 | https://www.jdbinvesting.com/tofu/eoHD4-TOFU | 8510 | 3 | 0 | 1 | 2 | policy trade_case_study ×1 |
| 265 | `1b2dd26e5b98dcdb` | tofu | 2023-12-12 | 如何正确地买货币基金 #YouTube搬运 | https://www.jdbinvesting.com/tofu/L1h25-TOFU | 5576 | 1 | 0 | 0 | 1 | — |
| 266 | `aa74b288538c05a1` | tofu | 2023-12-12 | 如何卖股票 #YouTube搬运 | https://www.jdbinvesting.com/tofu/BVkZ6-TOFU | 4829 | 11 | 0 | 3 | 8 | policy trade_case_study ×2; policy own_position ×1 |
| 267 | `6c6491da9688b004` | tofu | 2023-12-12 | 如何抄底？#YouTube搬运 | https://www.jdbinvesting.com/tofu/bBEdM-TOFU | 5157 | 5 | 0 | 0 | 5 | — |
| 268 | `7ca2cec35cee4f87` | tofu | 2023-12-12 | 如何正确避险？ #YouTube搬运 | https://www.jdbinvesting.com/tofu/BldsU-TOFU | 4751 | 2 | 0 | 0 | 2 | — |
| 269 | `e75a4f530ce4714d` | tofu | 2023-12-12 | 被套牢了该怎么办？#YouTube搬运 | https://www.jdbinvesting.com/tofu/iy1RN-TOFU | 4644 | 4 | 0 | 1 | 3 | policy own_position ×1 |
| 270 | `98e2b1189ae66ae2` | tofu | 2023-12-12 | 如何利用股息策略？ #YouTube搬运 | https://www.jdbinvesting.com/tofu/SSCUM-TOFU | 5075 | 0 | 0 | 0 | 0 | — |
| 271 | `0de84b04c402fbcb` | tofu | 2023-12-12 | 油价知识全科普 #YouTube搬运 | https://www.jdbinvesting.com/tofu/dml3Y-TOFU | 5208 | 0 | 0 | 0 | 0 | — |
| 272 | `c740a502e64ad3b3` | tofu | 2023-12-12 | DCF和相对估值法 #YouTube搬运 | https://www.jdbinvesting.com/tofu/dH3Be-TOFU | 455 | 0 | 0 | 0 | 0 | — |
| 273 | `b63543f7c72f2a52` | tofu | 2023-12-12 | 什么是熊市思维？ #YouTube搬运 | https://www.jdbinvesting.com/tofu/MUZxA-TOFU | 1336 | 0 | 0 | 0 | 0 | — |
| 274 | `889b792e891347ad` | tofu | 2023-12-12 | 收益风险比思维 #YouTube搬运 | https://www.jdbinvesting.com/tofu/yLAJS-TOFU | 5592 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 275 | `2bce65957b041343` | tofu | 2023-12-12 | 为什么我不做空？ #YouTube搬运 | https://www.jdbinvesting.com/tofu/mCZZL-TOFU | 1162 | 5 | 0 | 1 | 4 | policy own_position ×1 |
| 276 | `010b46819c48f647` | tofu | 2023-12-12 | 如何成为一个没有感情的投资高手？#YouTube搬运 | https://www.jdbinvesting.com/tofu/BRjk1-TOFU | 5512 | 1 | 0 | 0 | 1 | — |
| 277 | `9c9fca7fe7b804d8` | tofu | 2023-12-12 | 技术分析有用吗？#YouTube搬运 | https://www.jdbinvesting.com/tofu/n2Obe-TOFU | 5272 | 4 | 0 | 2 | 2 | timeframe / entry condition / exit or stop ×2 |
| 278 | `319b1591810c5689` | tofu | 2023-12-12 | 牛熊转换要买什么？Momentum Crashes理论 #YouTube搬运 | https://www.jdbinvesting.com/tofu/jve98-TOFU | 4150 | 1 | 0 | 0 | 1 | — |
| 279 | `1afb41fdbe839401` | tofu | 2023-12-12 | 股票回购对市场带来什么风险? #YouTube搬运 | https://www.jdbinvesting.com/tofu/qcudS-TOFU | 5161 | 2 | 0 | 1 | 1 | policy trade_case_study ×1 |
| 280 | `e4988485339206ce` | tofu | 2023-12-18 | 如何在债券上获得超过股票收益？如何通过债券降低整体投资风险？高手必备的债券投资策略！ | https://www.jdbinvesting.com/tofu/hZRGU-TOFU | 6984 | 0 | 0 | 0 | 0 | — |
| 281 | `a4339f550f09fb41` | tofu | 2023-12-18 | 2024年了，还不会投资债券？债券投资已然崛起！从入门到精通，教你正确投资债券！ | https://www.jdbinvesting.com/tofu/8EnvN-TOFU | 388 | 0 | 0 | 0 | 0 | — |
| 282 | `4c05a58e499db06c` | tofu | 2023-12-24 | 2024年币圈将迎来最好一年？三大趋势，彻底改变币圈投资逻辑！ | https://www.jdbinvesting.com/tofu/IExlq-TOFU | 6344 | 4 | 0 | 1 | 3 | timeframe / entry condition / exit or stop ×1 |
| 283 | `971528f28e63e101` | tofu | 2024-01-05 | 2023我是如何大幅跑赢大盘的？又有哪些失误？怎么纠错的？ 2023我的终极感悟！#YouTube搬运 | https://www.jdbinvesting.com/tofu/hrJDr-TOFU | 5641 | 9 | 0 | 4 | 5 | policy own_position ×2; timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 284 | `c81d257f4aab3844` | tofu | 2024-01-08 | 2024年美股，你该如何布局？老方法失效！这几条全新策略，你必须了解！ | https://www.jdbinvesting.com/tofu/vkmfZ-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 285 | `840a33da7ba4e2d3` | tofu | 2024-01-08 | 2024年，美股机会在哪？避开那些风险？我是如何布局的？ | https://www.jdbinvesting.com/tofu/T7nXJ-TOFU | 7019 | 3 | 0 | 0 | 3 | — |
| 286 | `3a2ae567651f617f` | tofu | 2024-01-13 | 2024年AI如何投资？4大全新趋势下，有哪些意想不到的投资机会？ | https://www.jdbinvesting.com/tofu/dknyO-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 287 | `74d31a6ea0518523` | tofu | 2024-01-14 | 2024年美国房价怎么走？房地产行业出10年一遇机会！你该如何投资？ | https://www.jdbinvesting.com/tofu/6uzqJ-TOFU | 6321 | 0 | 0 | 0 | 0 | — |
| 288 | `1d8712379f5e62b1` | tofu | 2024-01-22 | 为何2024寻找Alpha必看日本？日本有何投资机会？怎么投资？ | https://www.jdbinvesting.com/tofu/sfK8S-TOFU | 465 | 0 | 0 | 0 | 0 | — |
| 289 | `9e6fa0e88906d58d` | tofu | 2024-01-27 | 2023Q4财报：特斯拉暴跌30%的真相！ | https://www.jdbinvesting.com/tofu/wx20j-TOFU | 5997 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 290 | `6ea7191c58624fb9` | tofu | 2024-01-29 | 以太坊2024是否有投资机会？他和比特币有何不同？谁更值得投资？ | https://www.jdbinvesting.com/tofu/TrVUB-TOFU | 7348 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; entry condition / exit or stop ×1 |
| 291 | `28194382915777bf` | tofu | 2024-02-05 | 【市场追踪】真相终于揭露了！为何美国经济狂涨，通胀却在下跌？为何通胀已被控制，Fed却不肯降息？人为操纵？还是经济奇观？ | https://www.jdbinvesting.com/tofu/kBQEf-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 292 | `7a94b7ee700b7bbd` | tofu | 2024-02-06 | 三家AI概念大科技，一只我最看好，一只难以投资，一只等待机会 | https://www.jdbinvesting.com/tofu/jKXom-TOFU | 7894 | 1 | 0 | 0 | 1 | — |
| 293 | `bd2969d21c92c68f` | tofu | 2024-02-14 | 逆境反转后的META，长期投资者最好的机会？两大全新增长引擎将撑起未来5年增长！ | https://www.jdbinvesting.com/tofu/1bRZF-TOFU | 2331 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 294 | `edbc28a053707b60` | tofu | 2024-02-15 | 3家大科技，一家态度转变，一家随时入手，一家打入冷宫 | https://www.jdbinvesting.com/tofu/3qbGB-TOFU | 7804 | 1 | 0 | 0 | 1 | — |
| 295 | `16ea740b70d376b4` | tofu | 2024-02-18 | 通胀反复！股市跳水！通胀下滑竟是骗局？中国通缩成救命关键？ | https://www.jdbinvesting.com/tofu/Ecmr2-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 296 | `3e696641296af9d7` | tofu | 2024-02-20 | 为什么AI能让网络安全迎来爆发？AI趋势下，哪些网络安全公司最为受益？你该如何投资？ | https://www.jdbinvesting.com/tofu/L9a4L-TOFU | 6544 | 1 | 0 | 0 | 1 | — |
| 297 | `b8ceb658d3137bbd` | tofu | 2024-02-24 | 2024Q1财报：英伟达暴涨只是刚刚开始？如果预判暴涨行情？财报3大信号给出你答案！ | https://www.jdbinvesting.com/tofu/QO7Uc-TOFU | 6277 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 298 | `ff2448346333003d` | tofu | 2024-02-28 | AMD如何从AI中获益？英伟达全面压制下，AMD能否有破局空间？投资者最该关注什么？ | https://www.jdbinvesting.com/tofu/hGL36-TOFU | 7224 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; policy own_position ×1 |
| 299 | `c00de89e1ff23570` | tofu | 2024-03-05 | 20年前，一家公司从辉煌到崩盘，竟与英伟达如此相似？！这才是英伟达股东最该担心的事！ | https://www.jdbinvesting.com/tofu/dSHaU-TOFU | 7274 | 0 | 0 | 0 | 0 | — |
| 300 | `04fd7640cee3a923` | tofu | 2024-03-10 | 美股泡沫已不可避免？把握住这3大风险，1大机会，未来投资不用愁！ | https://www.jdbinvesting.com/tofu/BjnO4-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 301 | `e9f4279bf2ee7465` | tofu | 2024-03-11 | 美投君精准预测PLTR的AI拐点！把握这两大逻辑，彻底搞懂PLTR投资！ | https://www.jdbinvesting.com/tofu/mgMSZ-TOFU | 7658 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 302 | `fbe1061e6ac563dd` | tofu | 2024-03-17 | 【观古知今】95年的互联网与当今的AI一模一样？你该如何布局这轮革命性机会？ | https://www.jdbinvesting.com/tofu/fWjhO-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 303 | `722f22e121fee202` | tofu | 2024-03-18 | AI芯片产业链全解读！其中有什么不为人知的机会？ | https://www.jdbinvesting.com/tofu/91szh-TOFU | 7146 | 1 | 0 | 0 | 1 | — |
| 304 | `f89f667843eaf1da` | tofu | 2024-03-24 | 泡沫生成近在眼前！历史规律显示：把握这4点，乘上时代造富列车！ | https://www.jdbinvesting.com/tofu/mC78z-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 305 | `21d32532a896a8a6` | tofu | 2024-03-26 | 从微软vs网景浏览器之争中，看懂当今AI革命下大科技的发展！ | https://www.jdbinvesting.com/tofu/TSDc7-TOFU | 7371 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 306 | `716f481bc3af3d65` | tofu | 2024-03-30 | 30年前股王的陨落，与如今的英伟达竟如此相似？！历史重演！英伟达注定被颠覆？ | https://www.jdbinvesting.com/tofu/WWNGx-TOFU | 7562 | 0 | 0 | 0 | 0 | — |
| 307 | `517e1e2f8c01ed44` | tofu | 2024-04-03 | 人工智能股齐涨，SNOW却大跌！美股最贵公司终于出机会？ | https://www.jdbinvesting.com/tofu/SA8z1-TOFU | 7280 | 0 | 0 | 0 | 0 | — |
| 308 | `7869f13fed3446ed` | tofu | 2024-04-06 | 第十五课：新手应该了解的税收优惠账户 | https://www.jdbinvesting.com/tofu/lmrmA-TOFU | 3240 | 0 | 0 | 0 | 0 | — |
| 309 | `7b006df98d3b62c3` | tofu | 2024-04-06 | 第十四课：新手如何开户&选券商 | https://www.jdbinvesting.com/tofu/lZAAN-TOFU | 4222 | 1 | 0 | 0 | 1 | — |
| 310 | `ca4b07e29689a2e4` | tofu | 2024-04-06 | 第十三课：股票的分类 | https://www.jdbinvesting.com/tofu/5Aewq-TOFU | 3071 | 1 | 0 | 0 | 1 | — |
| 311 | `565e160cb4ae3793` | tofu | 2024-04-07 | 第十二课：两种选股思路 | https://www.jdbinvesting.com/tofu/RKmkq-TOFU | 1332 | 0 | 0 | 0 | 0 | — |
| 312 | `fb5b2d8da0e0819e` | tofu | 2024-04-07 | 第十一课：新手如何选择第一支股票 | https://www.jdbinvesting.com/tofu/yN9Bm-TOFU | 1366 | 1 | 0 | 0 | 1 | — |
| 313 | `bc44f9f55c5b3990` | tofu | 2024-04-07 | 决定降息最关键因素，竟然是它？该信号一出，华尔街，美联储齐齐转向！ | https://www.jdbinvesting.com/tofu/aUKWE-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 314 | `cd43e44cb562fc53` | tofu | 2024-04-07 | 第十课：如何挑选出好的ETF？ | https://www.jdbinvesting.com/tofu/gZEr6-TOFU | 1423 | 0 | 0 | 0 | 0 | — |
| 315 | `b915b3e65e25a5a0` | tofu | 2024-04-07 | 第九课：新手如何正确运用ETF？ | https://www.jdbinvesting.com/tofu/L9mk8-TOFU | 2288 | 0 | 0 | 0 | 0 | — |
| 316 | `c78cbeff7031b3bb` | tofu | 2024-04-07 | 第八课：新手如何看懂股票指标？ | https://www.jdbinvesting.com/tofu/xkLek-TOFU | 1861 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 317 | `a0805c12bc7fb3cb` | tofu | 2024-04-07 | 第七课：什么是美股三大指数？ | https://www.jdbinvesting.com/tofu/GH9Wq-TOFU | 1130 | 0 | 0 | 0 | 0 | — |
| 318 | `19b49c0758df781f` | tofu | 2024-04-07 | 第六课：买股票到底是买什么？ | https://www.jdbinvesting.com/tofu/CdTqI-TOFU | 1968 | 1 | 0 | 0 | 1 | — |
| 319 | `cc156456eca3d403` | tofu | 2024-04-08 | 第五课：投资最主要的两大风险 | https://www.jdbinvesting.com/tofu/EUYtf-TOFU | 2128 | 0 | 0 | 0 | 0 | — |
| 320 | `73481f84e790f3d2` | tofu | 2024-04-08 | 生物医药，最强人工智能受益股，美股最难投资标的，你该如何投资？ | https://www.jdbinvesting.com/tofu/ZrBfl-TOFU | 6444 | 1 | 0 | 0 | 1 | — |
| 321 | `274bb311e48fe062` | tofu | 2024-04-09 | 第四课：长期投资和短期投机 | https://www.jdbinvesting.com/tofu/sy1Nl-TOFU | 1951 | 0 | 0 | 0 | 0 | — |
| 322 | `9912ea11835b8b41` | tofu | 2024-04-10 | 第三课：为什么美股最适合新手投资？ | https://www.jdbinvesting.com/tofu/HcogO-TOFU | 1342 | 0 | 0 | 0 | 0 | — |
| 323 | `76d010fce7a7060f` | tofu | 2024-04-11 | 第二课：炒股真的赚钱吗？ | https://www.jdbinvesting.com/tofu/p1rIu-TOFU | 2008 | 2 | 0 | 0 | 2 | — |
| 324 | `3550dd8a56eabc03` | tofu | 2024-04-12 | 第一课：没做好这两点，先别开始投资！ | https://www.jdbinvesting.com/tofu/1p3ul-TOFU | 1657 | 1 | 0 | 0 | 1 | — |
| 325 | `08917d3129794369` | tofu | 2024-04-14 | 如何让你的投资永不亏损？华尔街最神秘的投资策略——All Weather Portfolio \| #raydalio | https://www.jdbinvesting.com/tofu/YtPzD-TOFU | 373 | 0 | 0 | 0 | 0 | — |
| 326 | `576e6681838acd5f` | tofu | 2024-04-16 | 美股结构性调整！长期价值投资者必须了解的6大改变！ | https://www.jdbinvesting.com/tofu/yutyd-TOFU | 6922 | 1 | 0 | 0 | 1 | — |
| 327 | `ae2f46bcd4a4423e` | tofu | 2024-04-21 | 黄金诡异上涨，预示有大事发生？背后“操盘手”终于现身！金价拐点即将来临！ | https://www.jdbinvesting.com/tofu/eFeYv-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 328 | `364050293f1553bb` | tofu | 2024-04-23 | AI爆发，芯片过时，能源接棒上涨？AI天量电力需求，带来哪些投资机会？ | https://www.jdbinvesting.com/tofu/HpuLB-TOFU | 6261 | 0 | 0 | 0 | 0 | — |
| 329 | `474ae9a8b08f07d5` | tofu | 2024-05-06 | 企业人工智能降本增效进展如何？人工智能应用拐点何时到来？对于宏观市场有何影响？ | https://www.jdbinvesting.com/tofu/inoMB-TOFU | 7814 | 0 | 0 | 0 | 0 | — |
| 330 | `33f752b800e02426` | tofu | 2024-05-13 | 2024Q1财报：特斯拉利空出尽！自动驾驶技术实现突破！卖车业务还会继续疲软？ | https://www.jdbinvesting.com/tofu/3vLwv-TOFU | 2589 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 331 | `7288070bdb59d708` | tofu | 2024-05-13 | 2024Q1财报：Meta深度财报分析！大跌20%，反而带来绝佳抄底机会？ | https://www.jdbinvesting.com/tofu/QyRnt-TOFU | 2349 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 332 | `6e40a046578f79cb` | tofu | 2024-05-13 | 3家大科技，一家重大变化，一家出机会，一家引你上钩 | https://www.jdbinvesting.com/tofu/hQIPj-TOFU | 6945 | 2 | 0 | 0 | 2 | — |
| 333 | `d2f2649d9f190b0d` | tofu | 2024-05-22 | 投资美股，你必须了解美债！TLT糟糕表现下，还是否值得投资？ | https://www.jdbinvesting.com/tofu/sTEz3-TOFU | 411 | 0 | 0 | 0 | 0 | — |
| 334 | `c9b2be6863eb6516` | tofu | 2024-05-29 | 2024Q2财报：股价飙涨30%！太高不敢买？拿手里又烫手？本期英伟达分析，让你安心投资！ | https://www.jdbinvesting.com/tofu/4Fkh4-TOFU | 6796 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 335 | `f4b4cda9e79a4042` | tofu | 2024-06-02 | 美股上涨即将彻底结束？下半年，只有了解了这一点，才能安心赚钱！ | https://www.jdbinvesting.com/tofu/dzC0J-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 336 | `e954fd6b8417ab82` | tofu | 2024-06-04 | 特斯拉自动驾驶迎来颠覆性创新！竞争格局突变，特斯拉能否维持优势？ | https://www.jdbinvesting.com/tofu/Zz3uX-TOFU | 8096 | 0 | 0 | 0 | 0 | — |
| 337 | `c1cf04a7d2921005` | tofu | 2024-06-09 | 为何AI概念股集体暴跌？大危机前兆？or绝佳机会？把握3点关键，抓住优质AI股！ | https://www.jdbinvesting.com/tofu/BpqAZ-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 338 | `4a9f02b38a15d8bc` | tofu | 2024-06-11 | 人工智能能给台积电带来哪些帮助？飙涨的台积电还能否投资？地缘政治风险如何？ | https://www.jdbinvesting.com/tofu/kFAig-TOFU | 9079 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / exit or stop ×1 |
| 339 | `26baff3baa67b133` | tofu | 2024-06-18 | 美国大选对今年投资有何影响？大选前，这3点，你必须了解！ | https://www.jdbinvesting.com/tofu/l0b3h-TOFU | 462 | 0 | 0 | 0 | 0 | — |
| 340 | `f20bd02df294ff6c` | tofu | 2024-06-23 | 不被看好的苹果AI，凭什么强势翻身？英伟达之后，最具确定性机会？ | https://www.jdbinvesting.com/tofu/8yaG6-TOFU | 347 | 0 | 0 | 0 | 0 | — |
| 341 | `abe8ef135a0026dc` | tofu | 2024-06-25 | “英伟达外最好的人工智能股”，是否名副其实？大涨后的博通，还能否投资？ | https://www.jdbinvesting.com/tofu/EOql1-TOFU | 7696 | 0 | 0 | 0 | 0 | — |
| 342 | `711f8b6e6a8749b1` | tofu | 2024-07-01 | M7大科技史无前例大背离！机构疯狂看涨另有隐情？散户该接盘吗？ | https://www.jdbinvesting.com/tofu/mxcpy-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 343 | `5b43c30746c4774e` | tofu | 2024-07-01 | “异端邪说”MMT理论，竟预言了美股大涨？经济最前沿研究，告诉你美股何去何从！ | https://www.jdbinvesting.com/tofu/S2Ncb-TOFU | 7230 | 0 | 0 | 0 | 0 | — |
| 344 | `c52945876cef15c4` | tofu | 2024-07-08 | 价值股，还有爆发性增长？一只优质股史无前例大跌！抄底机会？ | https://www.jdbinvesting.com/tofu/L07yZ-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 345 | `158677ff2b1fdf65` | tofu | 2024-07-09 | 为何减肥药能超越AI，成为美股最火概念？两家减肥药公司，你该如何投资？ | https://www.jdbinvesting.com/tofu/811zZ-TOFU | 7299 | 1 | 0 | 0 | 1 | — |
| 346 | `f05991c4de7dae88` | tofu | 2024-07-14 | 美股大回调在即？机构开始应对，散户还在狂欢！你该怎么办？ | https://www.jdbinvesting.com/tofu/2RHNt-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 347 | `27c70bfcf8f02da7` | tofu | 2024-07-16 | Adobe如何在人工智能时代成功转型？生成式人工智能对Adobe是机会？还是陷阱？ | https://www.jdbinvesting.com/tofu/qV9lP-TOFU | 8107 | 1 | 0 | 0 | 1 | — |
| 348 | `22d756a000a729a5` | tofu | 2024-07-21 | “聪明钱”逃离大科技？小盘股涅槃重生？美股出现关键转折！你该怎么办？ | https://www.jdbinvesting.com/tofu/ZS4yj-TOFU | 407 | 0 | 0 | 0 | 0 | — |
| 349 | `f3e94d4c74ef845d` | tofu | 2024-07-23 | 如何建立一套完整的投资体系？ | https://www.jdbinvesting.com/tofu/yw3Yc-TOFU | 6301 | 0 | 0 | 0 | 0 | — |
| 350 | `113957c90a16e866` | tofu | 2024-07-28 | 史上最大IT危机！是摧毁了一家明星科技股？还是带来了绝佳买入机会？ | https://www.jdbinvesting.com/tofu/sS5yk-TOFU | 7145 | 0 | 0 | 0 | 0 | — |
| 351 | `8dc9e674f156d623` | tofu | 2024-07-30 | 2024Q2财报：特斯拉财报后暴跌的真相！卖车定位是否被低估？FSD&Robotaxi能否迎来转机？（上） | https://www.jdbinvesting.com/tofu/6IEZV-TOFU | 5110 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 352 | `87f15e4e71ead946` | tofu | 2024-07-30 | 2024Q2财报：特斯拉财报后暴跌的真相！卖车定位是否被低估？FSD&Robotaxi能否迎来转机？（下） | https://www.jdbinvesting.com/tofu/wjGqt-TOFU | 3449 | 0 | 0 | 0 | 0 | — |
| 353 | `bd87c7e8cf3952cc` | tofu | 2024-08-06 | 大回调后，你最该了解的事！ | https://www.jdbinvesting.com/tofu/jeEQQ-TOFU | 503 | 0 | 0 | 0 | 0 | — |
| 354 | `eadb3b0f8205c578` | tofu | 2024-08-11 | 历史上，巴菲特抛售的惊人规律！这次他究竟看到了什么？大危机将至？ | https://www.jdbinvesting.com/tofu/nIx1c-TOFU | 6050 | 4 | 0 | 1 | 3 | timeframe / entry condition / exit or stop ×1 |
| 355 | `150236753fe32905` | tofu | 2024-08-12 | 微软最全基本面分析！ | https://www.jdbinvesting.com/tofu/keBtf-TOFU | 7742 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 356 | `148e507643ca78a3` | tofu | 2024-08-18 | 别以为降息真的要来！降息变故已全数应验！96年历史即将重演？！ | https://www.jdbinvesting.com/tofu/wCBJp-TOFU | 475 | 0 | 0 | 0 | 0 | — |
| 357 | `cdf7f059895a0234` | tofu | 2024-08-20 | 芯片行业 —— AI时代全解析 | https://www.jdbinvesting.com/tofu/NijhM-TOFU | 7653 | 2 | 0 | 0 | 2 | — |
| 358 | `4f777dd034069853` | tofu | 2024-08-25 | 巴菲特用一生钻研的技术！却很少散户了解！这是投资中最难技巧，你了解吗？ | https://www.jdbinvesting.com/tofu/2KHS8-TOFU | 6015 | 1 | 0 | 1 | 0 | policy own_position ×1 |
| 359 | `e1e07d33dd8ed827` | tofu | 2024-08-27 | 最强AI应用层投资机会？趁概念大火前，了解如何布局人形机器人！ | https://www.jdbinvesting.com/tofu/DYgRh-TOFU | 8088 | 1 | 0 | 0 | 1 | — |
| 360 | `db3d2126fa5e87c6` | tofu | 2024-09-01 | 暴力反弹能否持续？两记重磅炸弹，将彻底改变美股投资！你该如何应对？ | https://www.jdbinvesting.com/tofu/JwjH8-TOFU | 478 | 0 | 0 | 0 | 0 | — |
| 361 | `26805f124ea7c2af` | tofu | 2024-09-01 | 暴力反弹能否持续？两记重磅炸弹，将彻底改变美股投资！你该如何应对？ | https://www.jdbinvesting.com/tofu/LdyoF-TOFU | 368 | 0 | 0 | 0 | 0 | — |
| 362 | `a0637781b5b11352` | tofu | 2024-09-04 | 英伟达暴涨行情就此终结？最具转折意义的一份财报后，你该如何投资？ | https://www.jdbinvesting.com/tofu/ggKVl-TOFU | 7869 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 363 | `52dcd5d8afbb1668` | tofu | 2024-09-08 | 2024美国大选，如何重塑你的投资？全网最全解析！看懂，未来4年安心投资！ | https://www.jdbinvesting.com/tofu/klWDK-TOFU | 508 | 0 | 0 | 0 | 0 | — |
| 364 | `7d2a608a058649e2` | tofu | 2024-09-10 | 被市场忽略的两只芯片股 (上) | https://www.jdbinvesting.com/tofu/DMAMa-TOFU | 4219 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 365 | `e78ca5b4d25d1121` | tofu | 2024-09-10 | 被市场忽略的两只芯片股(下) | https://www.jdbinvesting.com/tofu/TS5ZZ-TOFU | 4206 | 0 | 0 | 0 | 0 | — |
| 366 | `b6a995c784a6a029` | tofu | 2024-09-15 | 美债困局已无可救药？！史上最大债务危机悄然降临，你准备好了吗？ | https://www.jdbinvesting.com/tofu/V1uKE-TOFU | 5849 | 0 | 0 | 0 | 0 | — |
| 367 | `80a8fdea59374e6b` | tofu | 2024-09-17 | 新手靠选股，高手靠仓位！什么才是散户最佳的仓位管理方式？ | https://www.jdbinvesting.com/tofu/ZjuJz-TOFU | 6573 | 8 | 0 | 3 | 5 | policy own_position ×2; timeframe / entry condition / exit or stop ×1 |
| 368 | `64f85458795c1740` | tofu | 2024-09-22 | 降息后，美股该如何布局？美联储埋下衰退伏笔，但一领域必出绝佳机会！ | https://www.jdbinvesting.com/tofu/KnxAK-TOFU | 376 | 0 | 0 | 0 | 0 | — |
| 369 | `fcabf19887b94bb4` | tofu | 2024-09-23 | 支付科技行业已跌无可跌！降息周期来临，没落巨头们能否翻身？ | https://www.jdbinvesting.com/tofu/yu71G-TOFU | 7699 | 2 | 0 | 0 | 2 | — |
| 370 | `1706c7960bcc5074` | tofu | 2024-09-30 | 英伟达隐藏极深的AI布局终于面世！为何说他才是英伟达真正的上限？ | https://www.jdbinvesting.com/tofu/FlXrg-TOFU | 6801 | 0 | 0 | 0 | 0 | — |
| 371 | `52587b117cff88dc` | tofu | 2024-10-07 | ASML芯片业最强价值投资？100%垄断，为何还风险不断？深跌后，ASML出机会？ | https://www.jdbinvesting.com/tofu/gBbyz-TOFU | 6625 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×4 |
| 372 | `7637f9a54bcffbfa` | tofu | 2024-10-13 | Robotaxi大会究竟改变了什么？为何投资者恐慌离场？ | https://www.jdbinvesting.com/tofu/wazhA-TOFU | 7138 | 0 | 0 | 0 | 0 | — |
| 373 | `9795af679d6b5239` | tofu | 2024-10-14 | 特斯拉大跌只是刚刚开始？！Robotaxi大会后，为何外行狂欢，内行绝望？ | https://www.jdbinvesting.com/tofu/MaCJg-TOFU | 6593 | 0 | 0 | 0 | 0 | — |
| 374 | `6dbd4d56867064f5` | tofu | 2024-10-15 | 2024Q3财报：美投君精准预测暴涨行情终结！如何做到的？基本面巨变后，你该如何投资？ | https://www.jdbinvesting.com/tofu/oEchR-TOFU | 7803 | 1 | 0 | 0 | 1 | — |
| 375 | `794f9d33a4d9a7cd` | tofu | 2024-10-16 | A股大涨才刚刚开始？从历史上经济变革规律中，找寻A股涨跌的答案！ | https://www.jdbinvesting.com/tofu/hepWP-TOFU | 494 | 0 | 0 | 0 | 0 | — |
| 376 | `135381a49d585035` | tofu | 2024-10-20 | 散户如何凭借自身优势战胜华尔街？美投君首次公开交易思路，如何在危机中看涨？ | https://www.jdbinvesting.com/tofu/zvK6i-TOFU | 492 | 0 | 0 | 0 | 0 | — |
| 377 | `ee8ffae94223a083` | tofu | 2024-10-21 | 为何银行股集体暴涨？银行股财报预示经济复苏？还是美股最后的疯狂？ | https://www.jdbinvesting.com/tofu/pDogi-TOFU | 7830 | 1 | 0 | 0 | 1 | — |
| 378 | `556c35ccda769be5` | tofu | 2024-10-29 | 2024Q3财报：美投精准预判股价拐点！财报中隐藏两大结构性改变！为何股价能就此起飞？（下） | https://www.jdbinvesting.com/tofu/rq7pC-TOFU | 4891 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 379 | `259b1933e4324b6d` | tofu | 2024-10-29 | 2024Q3财报：美投精准预判股价拐点！财报中隐藏两大结构性改变！为何股价能就此起飞？（上） | https://www.jdbinvesting.com/tofu/T8FxN-TOFU | 5187 | 3 | 0 | 2 | 1 | policy trade_case_study ×1; timeframe / entry condition / exit or stop ×1 |
| 380 | `c2d0527d5d4447b8` | tofu | 2024-11-03 | 黄金飙涨35%！背后竟是它在操盘？这3大趋势，投资者必须了解！ | https://www.jdbinvesting.com/tofu/97WTB-TOFU | 6618 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 381 | `2063c5418ee66812` | tofu | 2024-11-05 | 美投君专访清华芯片大神：英伟达真正威胁竟然是它？这 4 大颠覆性风险，你必须了解！ | https://www.jdbinvesting.com/tofu/F3ibM-TOFU | 26298 | 0 | 0 | 0 | 0 | — |
| 382 | `4d1932163f5ef4e8` | tofu | 2024-11-10 | Trump上台对美股有何影响？美股离奇暴涨，大回调将至？还能入场吗？ | https://www.jdbinvesting.com/tofu/Qinfc-TOFU | 6167 | 2 | 0 | 0 | 2 | — |
| 383 | `7b48bd6b61b105db` | tofu | 2024-11-12 | 2024Q4财报：美投君精准预测暴涨！暴涨50%！一套交易策略应对风口下的暴涨股！ | https://www.jdbinvesting.com/tofu/VfieP-TOFU | 8416 | 5 | 0 | 1 | 4 | timeframe / entry condition / exit or stop ×1 |
| 384 | `11386940b35c7109` | tofu | 2024-11-17 | 美股恐高症犯了？你没有错！美股一大风险已悄然降临！ | https://www.jdbinvesting.com/tofu/bwlvq-TOFU | 459 | 0 | 0 | 0 | 0 | — |
| 385 | `697a569de510085e` | tofu | 2024-11-19 | 2025将成币圈最强年？一大利好，将带来10倍上涨机会！ | https://www.jdbinvesting.com/tofu/KtqX3-TOFU | 7803 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 386 | `f89c5949c672f4e7` | tofu | 2024-11-24 | 不想再错失暴涨收益？一招教你玩转暴涨股！ | https://www.jdbinvesting.com/tofu/tmaWc-TOFU | 481 | 0 | 0 | 0 | 0 | — |
| 387 | `0e2fbc5fc476ff6e` | tofu | 2024-11-26 | 暴涨30%！巴菲特入股的软件公司，为何逆势反转？趁股价还没起飞抓紧了解！ | https://www.jdbinvesting.com/tofu/DYH1B-TOFU | 7916 | 1 | 0 | 0 | 1 | — |
| 388 | `2d8be0a5a7225c31` | tofu | 2024-12-01 | 错过了英伟达10倍暴涨？AI第二波大升浪来了！这次机会在哪？如何安心布局？ | https://www.jdbinvesting.com/tofu/3vAcK-TOFU | 6944 | 0 | 0 | 0 | 0 | — |
| 389 | `07c915019205f18d` | tofu | 2024-12-03 | 庞氏骗局 or 币价永动机？看懂MSTR 30倍暴涨背后，真正的潜力和风险！ | https://www.jdbinvesting.com/tofu/9Ddhw-TOFU | 7524 | 7 | 0 | 7 | 0 | timeframe / entry condition / exit or stop ×5; policy trade_case_study ×2 |
| 390 | `1ced6c6eea446ee4` | tofu | 2024-12-09 | Pay zero tax?! 亿万富翁的避税法藏不住了！普通投资者如何像富豪一样避税？ | https://www.jdbinvesting.com/tofu/Dfxhq-TOFU | 6379 | 5 | 0 | 1 | 4 | timeframe / entry condition / exit or stop ×1 |
| 391 | `f03f1b8ca209d311` | tofu | 2024-12-10 | 一份财报，揭秘了2025年AI最大风口！起风前，你该如何布局？ | https://www.jdbinvesting.com/tofu/7EmW5-TOFU | 8234 | 1 | 0 | 0 | 1 | — |
| 392 | `ab1c0f987894255a` | tofu | 2024-12-16 | 川普上一任期都发生了什么？历史竟出奇的相似？做好准备，25年一切都将重演！ | https://www.jdbinvesting.com/tofu/BS1Md-TOFU | 7762 | 2 | 0 | 0 | 2 | — |
| 393 | `d5fa48ca3c101de8` | tofu | 2024-12-17 | 高盛，美银，大摩，纷纷看空！美股暴涨背后，真正风险竟然是它？ | https://www.jdbinvesting.com/tofu/R7dsj-TOFU | 555 | 0 | 0 | 0 | 0 | — |
| 394 | `8be6b3a67cd44bff` | tofu | 2024-12-23 | 2025，赚取第一桶金的最好机会！美股爆发年，你该如何把握机会？ | https://www.jdbinvesting.com/tofu/IFTf0-TOFU | 7253 | 2 | 0 | 0 | 2 | — |
| 395 | `0c3c4f5bbe330d15` | tofu | 2024-12-24 | 2025年必投机会有哪些？哪些领域里有大雷？美投君投资布局分享 | https://www.jdbinvesting.com/tofu/keSiC-TOFU | 7936 | 0 | 0 | 0 | 0 | — |
| 396 | `9bdc68da7babedaf` | tofu | 2024-12-24 | 2025必投的股票！普通人唯一的致富机会？你该如何把握？ | https://www.jdbinvesting.com/tofu/YSRZl-TOFU | 6384 | 2 | 0 | 0 | 2 | — |
| 397 | `11bd5a15cbfbb8e4` | tofu | 2025-01-05 | 历史表明，1月一类股票必然爆发！今年会是哪些股票？ | https://www.jdbinvesting.com/tofu/z9XnP-TOFU | 5580 | 3 | 0 | 0 | 3 | — |
| 398 | `c0ad7a9fcaf84df0` | tofu | 2025-01-07 | 关于量子计算，投资者必须了解的事 | https://www.jdbinvesting.com/tofu/KuhbR-TOFU | 7310 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 399 | `5cd13c25770c6d4e` | tofu | 2025-01-13 | AI正悄然带来失业潮！历史轮回再次重演，你该如何应对？ | https://www.jdbinvesting.com/tofu/ry12Z-TOFU | 5795 | 0 | 0 | 0 | 0 | — |
| 400 | `281452bf16702946` | tofu | 2025-01-14 | 24年最令人失望股票！25年迎来翻身？AMD诡异数据背后，真正买家浮出水面！ | https://www.jdbinvesting.com/tofu/YJAaK-TOFU | 7980 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 401 | `cf8164efc3d8034d` | tofu | 2025-01-14 | 2024Q4财报：一份财报道出英伟达真正困境！股价触顶背后的真相究竟是什么？ | https://www.jdbinvesting.com/tofu/CFJhD-TOFU | 4977 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 402 | `b23b0dfed65629ff` | tofu | 2025-01-20 | 为何美股下跌将成常态？一大全新风险出现！25年投资你该作何改变？ | https://www.jdbinvesting.com/tofu/FU8Up-TOFU | 496 | 1 | 0 | 0 | 1 | — |
| 403 | `dbeae7635db7ff25` | tofu | 2025-01-21 | 为何AI风口上的芯片却跑输大盘？25年这几家芯片公司将出机会！ | https://www.jdbinvesting.com/tofu/7gtmV-TOFU | 6825 | 2 | 0 | 0 | 2 | — |
| 404 | `891cedd74db13e63` | tofu | 2025-01-27 | 定投真的适合散户吗？定投百年误区终于揭晓！如何定投才能最大化收益？ | https://www.jdbinvesting.com/tofu/Xe87A-TOFU | 5833 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 405 | `58ba60e063735aa1` | tofu | 2025-01-29 | Applovin 24年最强AI股！25年竟还能翻倍增长？牛股 or 高估？ | https://www.jdbinvesting.com/tofu/eEMOj-TOFU | 8542 | 1 | 0 | 0 | 1 | — |
| 406 | `63063d415eb140be` | tofu | 2025-02-02 | DeepSeek对英伟达有何影响？答案没人敢说！投资逻辑自此发生改变！你该如何应对？ | https://www.jdbinvesting.com/tofu/yj0b9-TOFU | 6035 | 0 | 0 | 0 | 0 | — |
| 407 | `b69c22f34659a031` | tofu | 2025-02-02 | 英伟达最重要的技术大会，对投资者有何意义？这3点你必须了解！ | https://www.jdbinvesting.com/tofu/gEWyB-TOFU | 5012 | 0 | 0 | 0 | 0 | — |
| 408 | `2817d53bc40f36ec` | tofu | 2025-02-03 | 英伟达投资逻辑大变！DeepSeek的真正影响竟然在这儿？ | https://www.jdbinvesting.com/tofu/ri9gg-TOFU | 6143 | 0 | 0 | 0 | 0 | — |
| 409 | `56fa97776a1201b6` | tofu | 2025-02-04 | 2024Q4财报：25年特斯拉一大变化已经做实！AI故事线有何长远变化？对股价有何长期影响？ | https://www.jdbinvesting.com/tofu/xyxzx-TOFU | 8188 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 410 | `668e795a9ebe0df9` | tofu | 2025-02-09 | 关税的真正目的是什么？为何连川普都不敢说？看懂它才能把控2025美股投资！ | https://www.jdbinvesting.com/tofu/hjeZQ-TOFU | 5387 | 1 | 0 | 0 | 1 | — |
| 411 | `4f50b6b72f8d47f0` | tofu | 2025-02-11 | 2025Q1财报：1年翻5倍！被严重高估？PLTR增长源动力是他！这点不变还能高速增长！ | https://www.jdbinvesting.com/tofu/pN33L-TOFU | 7603 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 412 | `ac40e678588d9e78` | tofu | 2025-02-18 | META为何总能逆势反转？管理层才是它长期投资的关键！ | https://www.jdbinvesting.com/tofu/FwpPk-TOFU | 3204 | 0 | 0 | 0 | 0 | — |
| 413 | `947eba189f46b697` | tofu | 2025-02-19 | 美投君专访30年职业投资人：巴菲特价值投资理念如何应用在普通人的投资实战中？ | https://www.jdbinvesting.com/tofu/UmMhn-TOFU | 1149 | 0 | 0 | 0 | 0 | — |
| 414 | `df58b2bba3596265` | tofu | 2025-02-22 | 为什么说Meta是最容易赚钱的股票？ | https://www.jdbinvesting.com/tofu/Qe0tu-TOFU | 6163 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 415 | `0da41dd9d76f737e` | tofu | 2025-02-23 | 美股最容易赚钱的股票？掌握这套方法，即可安心投资！ | https://www.jdbinvesting.com/tofu/f6cz2-TOFU | 6404 | 0 | 0 | 0 | 0 | — |
| 416 | `e0fbc35de8cfada3` | tofu | 2025-02-25 | 网络安全：最被误解的行业，却有最安全的赚钱机会？ | https://www.jdbinvesting.com/tofu/JHw9d-TOFU | 7593 | 1 | 0 | 0 | 1 | — |
| 417 | `2f2a6887004f72a7` | whisper | 2025-02-25 | Deepseek是否改变了英伟达的基本面？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-Yoh8E-W | 2955 | 0 | 0 | 0 | 0 | — |
| 418 | `d6b6f15b87e6bc26` | whisper | 2025-02-25 | PLTR两天连续大跌20%，基本面变了吗？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-0RXHG-W | 1590 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 419 | `61e3d77240639465` | whisper | 2025-02-25 | PLTR2025 Q1财报分析 - 暴涨仍将继续？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-QO6fv-W | 4478 | 0 | 0 | 0 | 0 | — |
| 420 | `126c0d7ff39d0d72` | whisper | 2025-02-25 | Tesla股价异动分析 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-VuO8b-W | 729 | 0 | 0 | 0 | 0 | — |
| 421 | `c73756852f97d262` | whisper | 2025-02-25 | 特斯拉最重要的改变 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-VGuHB-W | 2946 | 0 | 0 | 0 | 0 | — |
| 422 | `fd65e89bfe2112b1` | whisper | 2025-02-25 | Snowflake 2025年Q1财报解析 | https://www.jdbinvesting.com/whisper/SNOW/SNOW-QYXob-W | 457 | 0 | 0 | 0 | 0 | — |
| 423 | `74e42b3458eee8b8` | whisper | 2025-02-25 | Snowflake 一周内下跌15%，基本面变化了吗？ | https://www.jdbinvesting.com/whisper/SNOW/SNOW-1gf8p-W | 1127 | 1 | 0 | 0 | 1 | — |
| 424 | `eb3943f284b5a3d5` | whisper | 2025-02-26 | 特斯拉最近连续大跌，一周下跌20% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-WbH9Z-W | 1582 | 0 | 0 | 0 | 0 | — |
| 425 | `9589adaa3f7115fa` | tofu | 2025-03-01 | 2025Q1财报：一数据暴露大跌真相！中国风险陡增！英伟达2025转折点竟然是它？ | https://www.jdbinvesting.com/tofu/cHJrO-TOFU | 6109 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 426 | `a8a7d8d7de4d60a2` | tofu | 2025-03-02 | 一年不涨，终于出机会？诡异财报后，一数据暴露下跌真相！ | https://www.jdbinvesting.com/tofu/lFy74-TOFU | 5974 | 1 | 0 | 0 | 1 | — |
| 427 | `d912c20f1e23c4e9` | whisper | 2025-03-02 | 英伟达2025 GTC AI Conference | https://www.jdbinvesting.com/whisper/NVDA/NVDA-u0iJY-W | 441 | 0 | 0 | 0 | 0 | — |
| 428 | `b89c2a51a861fc5c` | whisper | 2025-03-02 | Tesla 2025 Q1 交付车辆数据 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-4lBSO-W | 414 | 0 | 0 | 0 | 0 | — |
| 429 | `5c17459b393963e2` | whisper | 2025-03-03 | SNOW财报亮眼，未来增长有保障 | https://www.jdbinvesting.com/whisper/SNOW/SNOW-qaWiD-W | 2185 | 0 | 0 | 0 | 0 | — |
| 430 | `44e18388c598f911` | whisper | 2025-03-03 | 英伟达财报分析 | https://www.jdbinvesting.com/whisper/NVDA/NVDA-reWob-W | 955 | 0 | 0 | 0 | 0 | — |
| 431 | `6b6168fb8e2f0184` | whisper | 2025-03-03 | 英伟达面临更严格的中国销售禁令，股价下跌8% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-8eQgf-W | 711 | 0 | 0 | 0 | 0 | — |
| 432 | `eae1453e2eabd5f5` | tofu | 2025-03-04 | AI医疗领域的PLTR？拥有最强护城河的医疗AI股，能否变现增长？ | https://www.jdbinvesting.com/tofu/8jciO-TOFU | 7899 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 433 | `989df9d23fabf8be` | whisper | 2025-03-06 | 特斯拉股价接连下跌，YTD已下跌45% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-CbCd2-W | 717 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 434 | `3768207e26993da9` | whisper | 2025-03-06 | SNOW高点跌落20%，股价异动分析 | https://www.jdbinvesting.com/whisper/SNOW/SNOW-PXr22-W | 895 | 0 | 0 | 0 | 0 | — |
| 435 | `7452cdd9f626f0f1` | whisper | 2025-03-06 | PLTR股价异动分析，MTD下跌15% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-aH4uw-W | 282 | 0 | 0 | 0 | 0 | — |
| 436 | `40970aec90b908a4` | tofu | 2025-03-09 | 2025 最大回调来了！川普任内的美股该如何投资？（三月宏观报告） | https://www.jdbinvesting.com/tofu/VnjoM-TOFU | 6540 | 0 | 0 | 0 | 0 | — |
| 437 | `d8029b34b4e1d2de` | tofu | 2025-03-11 | 为什么多数比特币投资者都不赚钱？看懂比特币的终局，才能安心投资！ | https://www.jdbinvesting.com/tofu/eTU9A-TOFU | 5631 | 0 | 0 | 0 | 0 | — |
| 438 | `53fdf9b3e94a62bb` | whisper | 2025-03-11 | 英伟达YTD下跌10%，异动分析 | https://www.jdbinvesting.com/whisper/NVDA/NVDA-Ouo4D-W | 2692 | 0 | 0 | 0 | 0 | — |
| 439 | `b279c402c1faca47` | tofu | 2025-03-17 | 历史早已给出答案！美国历史上，“破坏性”政策都是如何收场的？ | https://www.jdbinvesting.com/tofu/p1Iv4-TOFU | 6908 | 0 | 0 | 0 | 0 | — |
| 440 | `ee6afa594acd4441` | tofu | 2025-03-17 | 美国没衰退因为政府撒钱？DOGE削减开支是否会冲击股市？ | https://www.jdbinvesting.com/tofu/NrNlo-TOFU | 472 | 0 | 0 | 0 | 0 | — |
| 441 | `755829aedf2ab210` | tofu | 2025-03-23 | 川普不惜衰退也要干大事？民主国家能否牺牲短期为长期？ | https://www.jdbinvesting.com/tofu/yehJs-TOFU | 6838 | 1 | 0 | 0 | 1 | — |
| 442 | `7c39dfdc694d2061` | whisper | 2025-03-24 | 特斯拉股价上涨12% - 完成更新 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-VQbEJ-W | 597 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 443 | `fb1af159d369764e` | tofu | 2025-03-24 | “马斯克风险”激增！如何评估马斯克对于特斯拉投资的重要性？ | https://www.jdbinvesting.com/tofu/7F83p-TOFU | 7031 | 0 | 0 | 0 | 0 | — |
| 444 | `37824bee4fe68dbd` | whisper | 2025-03-26 | 英伟达下跌5%+ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-gRMsV-W | 1744 | 0 | 0 | 0 | 0 | — |
| 445 | `84a5e038962d8d09` | whisper | 2025-03-26 | 特斯拉股价异动 下跌5%+ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-HDBT8-W | 642 | 0 | 0 | 0 | 0 | — |
| 446 | `552a888f11a624b0` | whisper | 2025-03-28 | PLTR下跌6% 股价异动分析 | https://www.jdbinvesting.com/whisper/PLTR/PLTR-U0Hxn-W | 245 | 0 | 0 | 0 | 0 | — |
| 447 | `1748be4aea6a7156` | tofu | 2025-03-30 | 动荡市场中如何安心投资？这三大顶级投资哲学，没有10年投资经验你都学不会！ | https://www.jdbinvesting.com/tofu/QFdGh-TOFU | 6963 | 4 | 0 | 1 | 3 | timeframe / entry condition / exit or stop ×1 |
| 448 | `a173fef23561df7d` | whisper | 2025-03-31 | 特斯拉盘中股价下跌7%，股价异动分析 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-FcX7G-W | 525 | 0 | 0 | 0 | 0 | — |
| 449 | `88cb7a2ddebdb2ef` | tofu | 2025-04-01 | 微软持续低迷的真相是什么？反弹节点已经找到！怎么布局？ | https://www.jdbinvesting.com/tofu/hKgVg-TOFU | 7131 | 0 | 0 | 0 | 0 | — |
| 450 | `549db57a78415e1a` | whisper | 2025-04-01 | 特斯拉股价为何在第一季度交付前上涨约4%？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-ML4DH-W | 383 | 0 | 0 | 0 | 0 | — |
| 451 | `538747c26267d1a8` | whisper | 2025-04-02 | 特斯拉股价日内为何大幅反转？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-prmgF-W | 1112 | 0 | 0 | 0 | 0 | — |
| 452 | `bccbb543d883f385` | whisper | 2025-04-03 | 英伟达跟随大盘下跌6% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-po91a-W | 1632 | 0 | 0 | 0 | 0 | — |
| 453 | `35f57cf2270bf0be` | whisper | 2025-04-03 | SNOW跟随大盘下跌7% | https://www.jdbinvesting.com/whisper/SNOW/SNOW-pjkVC-W | 1634 | 0 | 0 | 0 | 0 | — |
| 454 | `1124dc55176e67ee` | whisper | 2025-04-04 | 英伟达跟随大盘再次下跌7% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-ZImZ4-W | 440 | 0 | 0 | 0 | 0 | — |
| 455 | `3992992d6d3b3884` | whisper | 2025-04-04 | PLTR跟随大盘再次下跌11% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-LJVEC-W | 440 | 0 | 0 | 0 | 0 | — |
| 456 | `b56b8b185be81513` | whisper | 2025-04-04 | SNOW跟随大盘再次下跌6% | https://www.jdbinvesting.com/whisper/SNOW/SNOW-fDSVq-W | 440 | 0 | 0 | 0 | 0 | — |
| 457 | `185dc24fe13890a0` | whisper | 2025-04-04 | TSLA跟随大盘再次下跌10% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-ZkkUM-W | 440 | 0 | 0 | 0 | 0 | — |
| 458 | `a752ac8f11ddb08d` | tofu | 2025-04-06 | 川普关税血洗美股！中国报复火上浇油！是末日？还是机会？（四月宏观报告） | https://www.jdbinvesting.com/tofu/9Xng7-TOFU | 7147 | 0 | 0 | 0 | 0 | — |
| 459 | `f86c22b1201e8922` | tofu | 2025-04-07 | 政策风险还将延续4年？投资什么能够有效对冲政策风险？ | https://www.jdbinvesting.com/tofu/iIvIM-TOFU | 6771 | 0 | 0 | 0 | 0 | — |
| 460 | `8037e69984e662d7` | tofu | 2025-04-11 | 关税对市场最新影响！美投君个人投资模型公开！ | https://www.jdbinvesting.com/tofu/xgfr6-TOFU | 1642 | 0 | 0 | 0 | 0 | — |
| 461 | `1358d2e5e6ad0c19` | whisper | 2025-04-11 | 英伟达GTC解析 | https://www.jdbinvesting.com/whisper/NVDA/NVDA-YhTS8-W | 2958 | 0 | 0 | 0 | 0 | — |
| 462 | `a345202c1ba9724e` | whisper | 2025-04-12 | 股市在历史性上涨后，TSLA下跌7% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-sNgPK-W | 294 | 0 | 0 | 0 | 0 | — |
| 463 | `9318b1ad1735ee32` | whisper | 2025-04-12 | 股市在历史性上涨后，NVDA下跌6% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-UjUJY-W | 294 | 0 | 0 | 0 | 0 | — |
| 464 | `90e49bd110004261` | whisper | 2025-04-12 | 特朗普暂停对等关税，NVDA跟随大盘上涨20% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-ShSvn-W | 322 | 0 | 0 | 0 | 0 | — |
| 465 | `8d8aa97db6b3e883` | whisper | 2025-04-12 | 特朗普暂停对等关税，PLTR跟随大盘上涨18% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-jK07d-W | 323 | 0 | 0 | 0 | 0 | — |
| 466 | `815277bf0affe60a` | whisper | 2025-04-12 | 特朗普暂停对等关税，SNOW跟随大盘上涨13% | https://www.jdbinvesting.com/whisper/SNOW/SNOW-ggpgw-W | 323 | 0 | 0 | 0 | 0 | — |
| 467 | `28df3abaed5d5073` | whisper | 2025-04-12 | 特朗普暂停对等关税，TSLA跟随大盘上涨22% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-8W5of-W | 320 | 0 | 0 | 0 | 0 | — |
| 468 | `3746d5ec2e3c2ab0` | tofu | 2025-04-13 | 投资大师在危机中有哪些神操作？大危机中，学会这套思维能赚大钱！ | https://www.jdbinvesting.com/tofu/hg1DU-TOFU | 7017 | 6 | 0 | 1 | 5 | policy own_position ×1 |
| 469 | `c995bc0ba520f496` | whisper | 2025-04-14 | 北约购买PLTR Maven软件系统，股价上涨6% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-qblz2-W | 497 | 0 | 0 | 0 | 0 | — |
| 470 | `75291dcd27c2b1c3` | whisper | 2025-04-16 | 美国限制H20芯片出口，英伟达大跌7% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-xaKeH-W | 364 | 0 | 0 | 0 | 0 | — |
| 471 | `cff97ac0627a24f1` | tofu | 2025-04-21 | 特斯拉中国有多重要？对股价有何影响？占估值几成？有何风险或机会？ | https://www.jdbinvesting.com/tofu/PSYlP-TOFU | 9688 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 472 | `0ec9f2fdcdf93fa2` | whisper | 2025-04-22 | 特斯拉财报前下跌6% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-bDcfG-W | 577 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 473 | `db9e2c7ca189b791` | whisper | 2025-04-24 | PLTR跟随大盘大涨7% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-YqQLm-W | 566 | 0 | 0 | 0 | 0 | — |
| 474 | `36ece3232666858d` | tofu | 2025-04-27 | 川普究竟在怕什么？了解了川普的七寸，搞懂25年美股走势！ | https://www.jdbinvesting.com/tofu/uO7xe-TOFU | 5893 | 0 | 0 | 0 | 0 | — |
| 475 | `1a24fef1e28fc2f9` | whisper | 2025-04-28 | 特斯拉上涨接近10% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-PL7ta-W | 213 | 0 | 0 | 0 | 0 | — |
| 476 | `23bd5d2ea0c72a72` | tofu | 2025-04-28 | 2025Q1财报：业绩压力能否好转？自动驾驶落地有何变数？大涨大跌后，把握一点可全年安心投资！ | https://www.jdbinvesting.com/tofu/9TYwh-TOFU | 8704 | 0 | 0 | 0 | 0 | — |
| 477 | `de585db853d88d05` | tofu | 2025-05-04 | 谷歌，掉队的大科技，是机会？还是陷阱？ChatGPT如何颠覆谷歌投资逻辑？ | https://www.jdbinvesting.com/tofu/x23Wv-TOFU | 6747 | 0 | 0 | 0 | 0 | — |
| 478 | `f4d4d3992d181979` | tofu | 2025-05-06 | 2025Q1财报：Meta率先踏上AI高速通道！上涨才刚刚开始？ | https://www.jdbinvesting.com/tofu/ecW2D-TOFU | 8577 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 479 | `6764e211f83a5566` | tofu | 2025-05-11 | 美股极限反转能否持续？大涨背后暴露一大全新风险！趁市场未动，抓紧了解！（五月宏观报告） | https://www.jdbinvesting.com/tofu/31wB1-TOFU | 6438 | 2 | 0 | 0 | 2 | — |
| 480 | `d5e2376d2e672cae` | whisper | 2025-05-12 | 业绩压力能否迎来转机？技术突破有何变数？疯狂股价背后，把握一条逻辑即可安心投资！ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-u5PTw-W | 5743 | 0 | 0 | 0 | 0 | — |
| 481 | `bfa3c495aa312081` | whisper | 2025-05-12 | 中美谈判超出预期，暂停贸易战，英伟达大涨5% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-WVCvg-W | 194 | 0 | 0 | 0 | 0 | — |
| 482 | `c51fcba9f32b3f47` | whisper | 2025-05-12 | 中美谈判超出预期，暂停贸易战，特斯拉大涨5% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-ieIZI-W | 194 | 0 | 0 | 0 | 0 | — |
| 483 | `981fcc77e6ec807c` | tofu | 2025-05-12 | 2025Q2财报：PLTR的真正潜力还未释放？财报暴露真正机会！最贵股票还能再涨？ | https://www.jdbinvesting.com/tofu/blSLC-TOFU | 8037 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 484 | `7bfab9b9f3374c43` | whisper | 2025-05-14 | 沙特大量购买英伟达芯片，NVDA股价大涨5% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-mCBJs-W | 546 | 0 | 0 | 0 | 0 | — |
| 485 | `ba40affadce9c7e3` | whisper | 2025-05-14 | 美银上调目标价，PLTR大涨8% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-vPgWc-W | 281 | 0 | 0 | 0 | 0 | — |
| 486 | `092e1fb84fe456e6` | tofu | 2025-05-19 | 从政的股市操盘手！财长贝森特是个怎样的人？为何能搞定川普？逆转华尔街？ | https://www.jdbinvesting.com/tofu/PSKO7-TOFU | 8680 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 487 | `f38fbbf56263fca2` | tofu | 2025-05-20 | 特斯拉估值上限，下限，以及合理估值；从估值中看懂特斯拉股价逻辑！ | https://www.jdbinvesting.com/tofu/SAmGc-TOFU | 12635 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 488 | `3ae7b6d0d062fdec` | tofu | 2025-05-27 | PLTR 为何成为AI应用第一股？真实应用案例超乎想象！最大风险也就此暴露！ | https://www.jdbinvesting.com/tofu/X4wom-TOFU | 6734 | 0 | 0 | 0 | 0 | — |
| 489 | `26da24d9b53e3ccf` | tofu | 2025-05-29 | PLTR估值上限，下限，以及合理估值；从估值中看懂PLTR股价逻辑！ - 2025年5月 | https://www.jdbinvesting.com/tofu/Y4Nur-TOFU | 9154 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 490 | `0f02cce15337bb5a` | tofu | 2025-05-30 | 英伟达估值上限，下限，以及合理估值；从估值中看懂英伟达股价逻辑！ | https://www.jdbinvesting.com/tofu/ByvFK-TOFU | 7724 | 2 | 0 | 2 | 0 | policy trade_case_study ×1; timeframe / entry condition / exit or stop ×1 |
| 491 | `4aad95f7c8562de4` | tofu | 2025-05-30 | 英伟达5+2基本面分析，彻底看懂英伟达投资！ - 2025年5月 | https://www.jdbinvesting.com/tofu/8EQZm-TOFU | 9683 | 0 | 0 | 0 | 0 | — |
| 492 | `8204aea87cd79b2b` | tofu | 2025-05-30 | PLTR 5+2基本面分析，彻底看懂PLTR投资！ - 2025年5月 | https://www.jdbinvesting.com/tofu/AKXZk-TOFU | 11570 | 0 | 0 | 0 | 0 | — |
| 493 | `a11183b291b2f4fc` | tofu | 2025-05-30 | 特斯拉5+2基本面分析，彻底看懂特斯拉投资！- 2025年5月 | https://www.jdbinvesting.com/tofu/RTvY0-TOFU | 9447 | 0 | 0 | 0 | 0 | — |
| 494 | `2884af7c2f956e7d` | tofu | 2025-06-02 | 2025Q2财报：风险彻底释放！盘整一年多，英伟达将迎来最大突破？ | https://www.jdbinvesting.com/tofu/gsUpz-TOFU | 8019 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / entry condition ×1 |
| 495 | `8ebeeeab42309437` | tofu | 2025-06-04 | Meta 5+2基本面分析，彻底看懂META投资！ - 2025年6月 | https://www.jdbinvesting.com/tofu/7IFT8-TOFU | 10498 | 0 | 0 | 0 | 0 | — |
| 496 | `9bb1ef5b18184f7d` | tofu | 2025-06-04 | META估值上限，下限，以及合理估值；从估值中看懂META股价逻辑！ | https://www.jdbinvesting.com/tofu/15TrB-TOFU | 6185 | 2 | 0 | 2 | 0 | policy trade_case_study ×1; timeframe / entry condition / exit or stop ×1 |
| 497 | `7ab7381d6c039961` | whisper | 2025-06-05 | PLTR涉嫌协助政府数据监控引发争议 | https://www.jdbinvesting.com/whisper/PLTR/PLTR-0BeFv-W | 336 | 0 | 0 | 0 | 0 | — |
| 498 | `d81fe09c240dfe50` | whisper | 2025-06-06 | 特朗普、马斯克公开决裂 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-Q8tPl-W | 963 | 0 | 0 | 0 | 0 | — |
| 499 | `11e548fe5daeb46d` | tofu | 2025-06-08 | 曾经避之不及，如今逆势反转！这家科技股，能让你稳赚10年！ | https://www.jdbinvesting.com/tofu/ZvWvX-TOFU | 7656 | 0 | 0 | 0 | 0 | — |
| 500 | `f36d2ede57a6896f` | tofu | 2025-06-10 | PLTR“本体论”技术隐藏明显天花板？搞懂PLTR技术壁垒，你就知道该逃顶？还是追高？ | https://www.jdbinvesting.com/tofu/Wahvr-TOFU | 14140 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 501 | `467f1ac8fd6dd182` | tofu | 2025-06-15 | 美元重挫10%！贬值潮开启？美元资产怎么办？普通人如何应对？ | https://www.jdbinvesting.com/tofu/smj40-TOFU | 6533 | 0 | 0 | 0 | 0 | — |
| 502 | `e7c395a17ada79e1` | tofu | 2025-06-16 | 苹果AI落后的原因找到了！为什么苹果必是AI王者？“落寞”巨头能否复制辉煌？ | https://www.jdbinvesting.com/tofu/8Y5a6-TOFU | 8029 | 2 | 0 | 2 | 0 | policy trade_case_study ×1; timeframe / entry condition / exit or stop ×1 |
| 503 | `80430a894b1dc0f4` | tofu | 2025-06-23 | 现在投资，你必须了解的事！20分钟网罗下半年美股机会！（六月宏观报告） | https://www.jdbinvesting.com/tofu/tpUJD-TOFU | 7387 | 2 | 0 | 0 | 2 | — |
| 504 | `dbc893b7a2b035ab` | whisper | 2025-06-23 | 特斯拉Robotaxi在奥斯汀周日低调首发 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-aJNtj-W | 566 | 0 | 0 | 0 | 0 | — |
| 505 | `d40be48f40b9e868` | tofu | 2025-06-24 | AI医疗再出黑马？HIMS大跌30%！是否出机会？ | https://www.jdbinvesting.com/tofu/vrWxp-TOFU | 11340 | 1 | 0 | 0 | 1 | — |
| 506 | `bba40815e3f7be71` | whisper | 2025-06-27 | 昨日创下新高后，Palantir股价周五获利回吐 | https://www.jdbinvesting.com/whisper/PLTR/PLTR-oqsd6-W | 192 | 0 | 0 | 0 | 0 | — |
| 507 | `2ee92fe372b8e272` | whisper | 2025-07-01 | 特朗普与马斯克之争升级，特朗普威胁驱逐马斯克 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-Z8h3S-W | 246 | 0 | 0 | 0 | 0 | — |
| 508 | `675c36ec1dfeae34` | tofu | 2025-07-07 | 人形机器人行业全面解析：万亿风口将至！你该如何布局？（上集） | https://www.jdbinvesting.com/tofu/p3h4d-TOFU | 7669 | 0 | 0 | 0 | 0 | — |
| 509 | `2d9ad6c5abd648f7` | tofu | 2025-07-07 | 人形机器人投资机会全网罗：万亿风口将至！你该如何布局？（下集） | https://www.jdbinvesting.com/tofu/cFMII-TOFU | 10021 | 2 | 0 | 0 | 2 | — |
| 510 | `dded7efe2f5f11d1` | whisper | 2025-07-07 | 马斯克宣布建立第三党派引发股价暴跌 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-i0f4G-W | 724 | 0 | 0 | 0 | 0 | — |
| 511 | `cf1ed0de5178f638` | tofu | 2025-07-13 | 17年历史揭露“大美丽”真相！川普的目标竟然是它？大美丽法案埋下究极隐患！（七月宏观报告） | https://www.jdbinvesting.com/tofu/dRQeI-TOFU | 6847 | 0 | 0 | 0 | 0 | — |
| 512 | `b2cc61fc7a086e69` | tofu | 2025-07-14 | Circle暴涨7倍！能否投资？稳定币行业是短期炒作？还是致富机会？ | https://www.jdbinvesting.com/tofu/FwVSI-TOFU | 9312 | 3 | 0 | 1 | 2 | policy trade_case_study ×1 |
| 513 | `7bf168be3760e834` | whisper | 2025-07-15 | 英伟达GPU重回中国市场 | https://www.jdbinvesting.com/whisper/NVDA/NVDA-2j6Iu-W | 311 | 0 | 0 | 0 | 0 | — |
| 514 | `ef4fbe7759cc3dbe` | tofu | 2025-07-20 | 错过了比特币？不想错过稳定币？了解这3大节点，把握稳定币暴富机会！ | https://www.jdbinvesting.com/tofu/8D9Sl-TOFU | 6822 | 0 | 0 | 0 | 0 | — |
| 515 | `78b78238c3a75ab2` | whisper | 2025-07-24 | 马斯克财报会议言论导致股价暴跌 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-o3aKS-W | 986 | 0 | 0 | 0 | 0 | — |
| 516 | `e1361d9a10824854` | tofu | 2025-07-25 | 小扎一步妙棋，META AI起死回生！为何说自此之后Meta成为最好AI投资？ | https://www.jdbinvesting.com/tofu/2iZRe-TOFU | 9716 | 0 | 0 | 0 | 0 | — |
| 517 | `3dd2516221db1973` | tofu | 2025-07-27 | 财报后，TSLA股价真正规律出现！把握1条规律，下半年轻松赚钱！ | https://www.jdbinvesting.com/tofu/lEeCL-TOFU | 6845 | 0 | 0 | 0 | 0 | — |
| 518 | `1c1941d85efa0180` | tofu | 2025-07-28 | 为何没有任何技术壁垒，却注定成为行业老大？HOOD下一次10倍暴涨机会即将来临！ | https://www.jdbinvesting.com/tofu/4CVna-TOFU | 11315 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 519 | `be32b22d2b4c6aad` | whisper | 2025-07-31 | Meta财报炸裂，股价暴涨 | https://www.jdbinvesting.com/whisper/META/META-zMmSw-W | 1096 | 0 | 0 | 0 | 0 | — |
| 520 | `0016c4a5c67f847a` | tofu | 2025-07-31 | 特斯拉估值上限，下限，以及合理估值；从估值中看懂特斯拉股价逻辑！ | https://www.jdbinvesting.com/tofu/G3cp4-TOFU | 13121 | 0 | 0 | 0 | 0 | — |
| 521 | `80554e42f7e3e3b8` | tofu | 2025-07-31 | 特斯拉5+2基本面分析，彻底看懂特斯拉投资！- 2025年7月 | https://www.jdbinvesting.com/tofu/Iy9eM-TOFU | 10000 | 0 | 0 | 0 | 0 | — |
| 522 | `7507ead5bf7a4dab` | tofu | 2025-08-05 | META独孤求败？财报大涨背后，暴露一大隐忧！你能否把握良机？ | https://www.jdbinvesting.com/tofu/8wP6g-TOFU | 9664 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 523 | `0a2bb8bfda9afbbd` | whisper | 2025-08-05 | Palantir财报亮眼，股价大幅增长 | https://www.jdbinvesting.com/whisper/PLTR/PLTR-s0p2t-W | 691 | 0 | 0 | 0 | 0 | — |
| 524 | `7ddb3d0b1580dcce` | tofu | 2025-08-05 | META估值上限，下限，以及合理估值；从估值中看懂META股价逻辑！- 2025年8月 | https://www.jdbinvesting.com/tofu/38YgB-TOFU | 6407 | 0 | 0 | 0 | 0 | — |
| 525 | `feeeb4435298bf04` | tofu | 2025-08-05 | Meta 5+2基本面分析，彻底看懂META投资！ - 2025年8月 | https://www.jdbinvesting.com/tofu/p3m7d-TOFU | 10678 | 0 | 0 | 0 | 0 | — |
| 526 | `222dd55e98b99af4` | tofu | 2025-08-10 | 衰退预警！高空美股能撑住吗？了解1大风险，1大机会，下半年精准赚钱！（八月宏观报告） | https://www.jdbinvesting.com/tofu/uP43t-TOFU | 6669 | 2 | 0 | 0 | 2 | — |
| 527 | `176b9beb28aef5d0` | tofu | 2025-08-12 | 财报惊现真正股价规律！翻倍后，仍有巨大潜力？ | https://www.jdbinvesting.com/tofu/IElQQ-TOFU | 7154 | 1 | 0 | 0 | 1 | — |
| 528 | `b5ea753ea0dbea9b` | tofu | 2025-08-17 | 投资英伟达，你真的懂黄仁勋吗？黄仁勋一项个人特质，注定英伟达结局！ | https://www.jdbinvesting.com/tofu/s7V8d-TOFU | 8014 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 529 | `7c53a756a2780615` | tofu | 2025-08-18 | 特斯拉FSD没那么强！FSD的优势不在技术？了解FSD真正优势，把握特斯拉爆发黄金窗口！ | https://www.jdbinvesting.com/tofu/u1zA3-TOFU | 8099 | 0 | 0 | 0 | 0 | — |
| 530 | `c698b3732242d2a9` | whisper | 2025-08-19 | Palantir突然暴跌，标普500当日表现最差 | https://www.jdbinvesting.com/whisper/PLTR/PLTR-BYnhc-W | 106 | 0 | 0 | 0 | 0 | — |
| 531 | `0f6ac86841593a78` | tofu | 2025-08-20 | PLTR 5+2基本面分析，彻底看懂PLTR投资！ - 2025年8月 | https://www.jdbinvesting.com/tofu/BjI07-TOFU | 11956 | 0 | 0 | 0 | 0 | — |
| 532 | `3b849ef20439cf39` | tofu | 2025-08-20 | PLTR估值上限，下限，以及合理估值；从估值中看懂PLTR股价逻辑！ - 2025年8月 | https://www.jdbinvesting.com/tofu/U5Nur-TOFU | 9755 | 0 | 0 | 0 | 0 | — |
| 533 | `5f3869bb8611b35c` | whisper | 2025-08-22 | 鲍威尔放鸽，特斯拉受益大涨 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-MGsE6-W | 188 | 0 | 0 | 0 | 0 | — |
| 534 | `fa47ee0d1e8cf9e0` | tofu | 2025-08-24 | AI第一股到天花板了？预知这两点突破，把握下一波暴涨红利！ | https://www.jdbinvesting.com/tofu/nmOnG-TOFU | 555 | 1 | 0 | 0 | 1 | — |
| 535 | `23d8b4f200a7f198` | tofu | 2025-08-25 | AI全新时代来临！自研芯片将乘上行业快车？是否会威胁英伟达霸权？ | https://www.jdbinvesting.com/tofu/weead-TOFU | 7558 | 0 | 0 | 0 | 0 | — |
| 536 | `8a485f9ae139a059` | tofu | 2025-09-01 | 什么是散户最好的AI致富赛道？这些标的你必须了解！ | https://www.jdbinvesting.com/tofu/yY6uC-TOFU | 8001 | 0 | 0 | 0 | 0 | — |
| 537 | `5a9d2428e13d0d08` | tofu | 2025-09-01 | 一再错过AI爆发机会？独家揭秘一套AI选股方法，精准把握下个AI致富机会！ | https://www.jdbinvesting.com/tofu/me31H-TOFU | 7396 | 0 | 0 | 0 | 0 | — |
| 538 | `54e9ac27e9cb0a46` | tofu | 2025-09-03 | 股价涨到头了？英伟达财报惊现两大全新增长点！还有80%增长空间？该如何把握？ | https://www.jdbinvesting.com/tofu/6Fogo-TOFU | 6935 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 539 | `4ce11a77e99dd356` | tofu | 2025-09-04 | 英伟达估值上限，下限，以及合理估值；从估值中看懂英伟达股价逻辑！—— 2025年9月 | https://www.jdbinvesting.com/tofu/BncdK-TOFU | 8414 | 0 | 0 | 0 | 0 | — |
| 540 | `5acd504cbdf2f556` | tofu | 2025-09-04 | 英伟达5+2基本面分析，彻底看懂英伟达投资！ - 2025年9月 | https://www.jdbinvesting.com/tofu/8f7Zm-TOFU | 9683 | 0 | 0 | 0 | 0 | — |
| 541 | `90aeda706a941460` | tofu | 2025-09-07 | 云巨头一家崛起，一家注定被颠覆，一家等待爆发！AI时代，云计算如何重塑整个科技股格局？ | https://www.jdbinvesting.com/tofu/7UCyI-TOFU | 8457 | 0 | 0 | 0 | 0 | — |
| 542 | `2ac1e756675630ca` | tofu | 2025-09-08 | 成功逆境反转的Shopify，能否成为下一家科技巨头？ | https://www.jdbinvesting.com/tofu/tjODp-TOFU | 9743 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 543 | `725b702e7405eadd` | whisper | 2025-09-12 | 特斯拉连续两天上涨超6% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-4iCrK-W | 463 | 0 | 0 | 0 | 0 | — |
| 544 | `048e1b2a498f8880` | tofu | 2025-09-15 | 疯狂IPO市场下，高盛还能投资吗？ | https://www.jdbinvesting.com/tofu/dK7eS-TOFU | 9856 | 1 | 0 | 0 | 1 | — |
| 545 | `1027c8db3b877646` | tofu | 2025-09-23 | OpenAI是如何彻底颠覆微软投资逻辑的？老牌巨头有怎样的新风险和新机遇？ | https://www.jdbinvesting.com/tofu/nzUX4-TOFU | 8001 | 0 | 0 | 0 | 0 | — |
| 546 | `9137b30d3c19008f` | tofu | 2025-09-23 | 美股为何怎么都跌不下来？诡异循环正带动美股盲目上涨？市场还能撑多久？ | https://www.jdbinvesting.com/tofu/8UPyI-TOFU | 5538 | 0 | 0 | 0 | 0 | — |
| 547 | `fce6fc26cd5fe9a9` | tofu | 2025-09-28 | 普通人最难掌握的投资之道：查理芒格的投资哲学 | https://www.jdbinvesting.com/tofu/zg0ut-TOFU | 5923 | 2 | 0 | 0 | 2 | — |
| 548 | `56a04d40ef8665b4` | tofu | 2025-09-29 | Meta眼镜的战略真相是引领AI？;美股估值屡创新高，我们应该继续投资吗？;破电网下的AI革命和国防安全，预示了什么样的投资机会？这市场上居然有一家公司的债券收益率，要比国债还低？ | https://www.jdbinvesting.com/tofu/0Kvh5-TOFU | 6729 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 549 | `4332ee011b5a3879` | tofu | 2025-09-30 | 一份天价大单，真的能将甲骨文捧上神坛吗？是炒作？还是23年英伟达时刻？ | https://www.jdbinvesting.com/tofu/ANe0r-TOFU | 11361 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 550 | `8172be83e46d8e2c` | tofu | 2025-09-30 | 8月JOLTS职缺报告显示经济扩张？;波音新计划会翻身吗？耐克财报让市场跌宕起伏？;CoreWeave再签大单！OpenAI开发AI版TikTok？美股即将取消季报？川普辉瑞达成协议，小心思是什么？ | https://www.jdbinvesting.com/tofu/j6dOs-TOFU | 6618 | 1 | 0 | 0 | 1 | — |
| 551 | `0fe6013f93e8c622` | tofu | 2025-10-01 | Sora2效果惊艳，会对Meta造成致命打击吗？;政府又关门了，这次哪项资产最受影响呢？美股投资要避险吗？;小非农出现巨大意外！就业市场正在断崖式下滑？可股市却依然高歌猛进？降息要稳了吗？ | https://www.jdbinvesting.com/tofu/lnwiG-TOFU | 5166 | 0 | 0 | 0 | 0 | — |
| 552 | `d441750c4162668f` | whisper | 2025-10-01 | Sora2将对Meta造成致命打击？ | https://www.jdbinvesting.com/whisper/META/META-SjnJd-W | 679 | 0 | 0 | 0 | 0 | — |
| 553 | `e1caba0bb11e21ab` | tofu | 2025-10-02 | 花旗认为AI泡沫还早，之前的投资预测不准？;证监会要引爆ETF市场？对股市影响是什么？又该买哪支ETF呢？;黄金接着奏乐接着涨，现在该上车？特斯拉交付量超预期，马斯克一人5000亿？能买OpenAI吗。 | https://www.jdbinvesting.com/tofu/yHU7k-TOFU | 6039 | 7 | 0 | 7 | 0 | timeframe / entry condition / exit or stop ×6; timeframe / entry condition ×1 |
| 554 | `5d64da774a0e1b9b` | tofu | 2025-10-03 | 中国抛出橄榄枝，万亿投资与美国合作？;大摩研究发现，经济铁律已被打破，加息不再是投资的紧箍咒？;支撑美国经济的最后一根支柱也动摇了？服务业PMI显出危险信号！中东老爷忽悠英伟达？高盛所罗门认为股市要回调？ | https://www.jdbinvesting.com/tofu/6L1Xv-TOFU | 6114 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 555 | `0178d2d54b1e0b53` | whisper | 2025-10-03 | PLTR被爆通信系统存在缺陷，股价下跌6%！投资者需要担心吗？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-vjLV2-W | 605 | 0 | 0 | 0 | 0 | — |
| 556 | `7c0ba13a1ed2b1ab` | tofu | 2025-10-06 | Sora2 大火引爆引爆科技股！AI 新贵即将颠覆社媒旧主 Meta？ | https://www.jdbinvesting.com/tofu/tVJln-TOFU | 6607 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 557 | `f8e5417af976395d` | tofu | 2025-10-07 | 为何说TEM能成为下一个PLTR？他的业务逻辑是什么？哪些业绩改变将预示10倍暴涨的开启？ | https://www.jdbinvesting.com/tofu/f9ilY-TOFU | 7951 | 0 | 0 | 0 | 0 | — |
| 558 | `12049b911cc5eb68` | tofu | 2025-10-07 | OpenAI再上头版，这次受宠的居然是AMD？;三季度基金业绩出炉，基金的重仓股是什么？;安倍信徒即将走马上任！日本将迎来激进的未来？ 德勤Anthropic宣布合作！美国政府继续关门！特斯拉明天有惊喜？ | https://www.jdbinvesting.com/tofu/IJt5P-TOFU | 7509 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 559 | `740f951262cdceff` | tofu | 2025-10-08 | 马斯克刀法精湛如老黄？;黄金创历史，达里奥要超配？高盛揭秘PPI的秘密？;美国更像中国？循环信贷不及预期！美国消费已放缓？诺贝尔物理学奖获得者揭示量子计算？Anthropic再下一城！甲骨文财务信息泄露？ | https://www.jdbinvesting.com/tofu/w7tIx-TOFU | 5467 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 560 | `d8eeb397f8bf37e6` | tofu | 2025-10-08 | TEM估值上限，下限，以及合理估值；从估值中看懂TEM股价逻辑！ - 2025年10月 | https://www.jdbinvesting.com/tofu/NOhyK-TOFU | 8500 | 1 | 0 | 0 | 1 | — |
| 561 | `a68b9814698c720f` | tofu | 2025-10-08 | TEM 5+2基本面分析，彻底看懂TEM投资！ - 2025年10月 | https://www.jdbinvesting.com/tofu/xZA4t-TOFU | 8495 | 0 | 0 | 0 | 0 | — |
| 562 | `94dbf9f21f6ff751` | tofu | 2025-10-08 | “医疗 + AI”真的能实现吗？从空头报告中看懂股票真正的机会和风险！ | https://www.jdbinvesting.com/tofu/FJqc7-TOFU | 5577 | 0 | 0 | 0 | 0 | — |
| 563 | `44dcddcbfa5fdbc2` | tofu | 2025-10-08 | MSFT 5+2基本面分析，彻底看懂MSFT投资！ - 2025年10月 | https://www.jdbinvesting.com/tofu/73mQ2-TOFU | 8771 | 0 | 0 | 0 | 0 | — |
| 564 | `8fc22803ab0fd424` | tofu | 2025-10-08 | MSFT估值上限，下限，以及合理估值；从估值中看懂MSFT股价逻辑！ - 2025年10月 | https://www.jdbinvesting.com/tofu/IESsp-TOFU | 7450 | 2 | 0 | 2 | 0 | policy trade_case_study ×1; timeframe / entry condition / exit or stop ×1 |
| 565 | `9d6e57ecff42aebf` | tofu | 2025-10-08 | 财报大涨10%！微软最强财报揭示了怎样的战略变化？AI能否给老微软带来新的爆发潜力？ | https://www.jdbinvesting.com/tofu/WhnQq-TOFU | 6419 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 566 | `5bab7d735cb7c44b` | tofu | 2025-10-08 | TEM历史转折性时刻到了！绝对跟踪新股票TEM，Q2财报揭示了哪些颠覆性改变？ | https://www.jdbinvesting.com/tofu/CArl8-TOFU | 7365 | 2 | 0 | 0 | 2 | — |
| 567 | `8b6a1d06295ac2aa` | whisper | 2025-10-08 | TEM股价暴涨11%，创历史新高！ | https://www.jdbinvesting.com/whisper/TEM/TEM-JZCD9-W | 91 | 0 | 0 | 0 | 0 | — |
| 568 | `d40cc55604f844a3` | tofu | 2025-10-09 | IMF英国央行共急眼？;黄仁勋烙大饼，但这次却揭风险？;有个市场一直被冷落，大摩告诉你投资逻辑！联储纪要显示分歧严峻，数据缺失或为最大隐患？台积电涨价低于预期！诺贝尔化学奖公布！AMD戴尔接着奏乐接着涨 | https://www.jdbinvesting.com/tofu/FO7Jw-TOFU | 7119 | 3 | 0 | 3 | 0 | timeframe / entry condition ×2; timeframe / entry condition / exit or stop ×1 |
| 569 | `c870ef4daf2ca5a4` | tofu | 2025-10-10 | 鲍威尔鸽了？;高盛模型显示该买了！投行下周财报该买谁？;百事达美谁引领经济？谷歌进军企业级AI应用！中国大招硬控美国？ | https://www.jdbinvesting.com/tofu/ZZTkS-TOFU | 6389 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 570 | `f56a5eb38b83d516` | tofu | 2025-10-11 | 美国反制！中美关系风云突变！股市惨烈，风暴将至？;美国经济到底有没有韧性？在这个节骨眼下，很快就会被验证了！;Figure机器人惊艳！家中要添保姆了吗？大摩相信光？给出了什么投资建议？ | https://www.jdbinvesting.com/tofu/5ELa9-TOFU | 6916 | 2 | 0 | 0 | 2 | — |
| 571 | `d06c9ad5b5d97208` | tofu | 2025-10-12 | 关于创业，关于赚钱，关于个人成长的故事 | https://www.jdbinvesting.com/tofu/czGvU-TOFU | 7080 | 0 | 0 | 0 | 0 | — |
| 572 | `7986d22e818a3af7` | whisper | 2025-10-13 | 特斯拉被投行评为“必须持有”，特斯拉股价上涨5% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-bqZI4-W | 779 | 0 | 0 | 0 | 0 | — |
| 573 | `9260c1686c91605e` | tofu | 2025-10-14 | 为什么你的AI没法做投资分析？专业AI工程师，教你最实用AI分析技巧！ | https://www.jdbinvesting.com/tofu/KyPbu-TOFU | 13181 | 1 | 0 | 0 | 1 | — |
| 574 | `066ffe0dacc4aec8` | tofu | 2025-10-14 | 中美关系缓和！川普送上暖心问候，贝森特暗示交易顺利？;OpenAI博通宣布大规模合作，这次博通要革了英伟达的命？;金银铜齐涨，历史罕见，这背后的原因是什么？投资者该此时入局吗？ | https://www.jdbinvesting.com/tofu/L80A3-TOFU | 5794 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 575 | `27b1117aa2276972` | tofu | 2025-10-15 | 鲍威尔给出方向？鲍曼支持连降两次！;高盛财报惊喜！机构交易谨慎？;沃尔玛加强AI整合！英特尔发布四无产品？川普震怒你不买豆，我不买油！摩根大通透露重大经济风险？ | https://www.jdbinvesting.com/tofu/M316X-TOFU | 7220 | 0 | 0 | 0 | 0 | — |
| 576 | `2730d4e7a7929522` | tofu | 2025-10-16 | 贝森特点明中美方向！暗示谈判即将开始？;褐皮书暗藏经济裂痕？股市走势不靠美联储？;AMD要改朝换代？英伟达要被市场遗弃？全明星阵容收购数据中心！三无公司跟着喝汤？六大银行财报超预期！大小摩道出关键风险！ | https://www.jdbinvesting.com/tofu/XKkGe-TOFU | 7214 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 577 | `a552009d372616c1` | tofu | 2025-10-17 | 银行出现信贷危机，金融风暴再次上演？;台积电业绩惊讶！但隐藏了自己的无奈与牺牲？;高盛再度指点江山！这次你要反买吗？甲骨文解释自己也很赚钱！可细看才发现，好像不太对劲？ | https://www.jdbinvesting.com/tofu/ghNnq-TOFU | 6007 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 578 | `e96e6c99d6c91db7` | tofu | 2025-10-18 | Meta破圈一语道破租房秘密？;微软稳如泰山教你如何自律！;中美缓和反差极大竟要蜜月？币圈爆炸致命缺陷居然是它？ | https://www.jdbinvesting.com/tofu/r0CeM-TOFU | 5053 | 0 | 0 | 0 | 0 | — |
| 579 | `293cdf15ba97c1b3` | whisper | 2025-10-21 | 投行发布推荐报告，TEM股价大涨5.32% | https://www.jdbinvesting.com/whisper/TEM/TEM-YgbV1-W | 352 | 1 | 0 | 0 | 1 | — |
| 580 | `a96c9741649b30bf` | tofu | 2025-10-21 | 稳定币最强受益股？爆发行业里最具争议的龙头股？大涨10倍后的Coinbase，是否还有机会？ | https://www.jdbinvesting.com/tofu/Ozvhr-TOFU | 8455 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 581 | `aa4814e526c41eba` | tofu | 2025-10-21 | 矿企不务正业却是成功转型？;川普心生一计不过早已洞明？;模型炒币大赛结果泾渭分明！黄金储备攀升霸权瓦解在即？ | https://www.jdbinvesting.com/tofu/guQ5Z-TOFU | 6174 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×4 |
| 582 | `7229c45f1c300f92` | tofu | 2025-10-22 | 金银闪崩隐藏巨大机会？;通用重大转型机会来了？ ;奈飞业绩崩盘能抄底吗？ 谷歌遭受狙击风险将至？ | https://www.jdbinvesting.com/tofu/3MinP-TOFU | 6463 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×4 |
| 583 | `1f7d246b3da191d0` | whisper | 2025-10-22 | 木头姐减仓TEM引发市场抛售 | https://www.jdbinvesting.com/whisper/TEM/TEM-Hghac-W | 740 | 3 | 0 | 0 | 3 | — |
| 584 | `5612f6fccee39192` | tofu | 2025-10-23 | 川普使出王牌威胁中国？;特斯拉Robotaxi重大进展！;Anthropic示爱谷歌，亚马逊失宠？统计结果显示滞后的系统性风险！新一轮次贷危机？ | https://www.jdbinvesting.com/tofu/stOD8-TOFU | 6818 | 0 | 0 | 0 | 0 | — |
| 585 | `6f7bf26dfcc4c36a` | tofu | 2025-10-24 | 中美和解？股市提前大涨！;币圈大佬被赦免，是利好还是利空？;信用卡数据显示经济虚假繁荣？散户最爱的ETF居然是最烂投资？英特尔翻身，该买入了吗？ | https://www.jdbinvesting.com/tofu/bdnhj-TOFU | 7156 | 5 | 0 | 2 | 3 | policy trade_case_study ×2 |
| 586 | `abebb9db40b695ab` | tofu | 2025-10-25 | 通胀小心，油价有变！最严制裁！油价要变天了吗？;大摩数据显示AI拉动经济是假的？;量子计算突破，这是投资机会吗？ | https://www.jdbinvesting.com/tofu/AMCVC-TOFU | 6633 | 3 | 0 | 2 | 1 | timeframe / entry condition / exit or stop ×2 |
| 587 | `cde81300fe4d8f3e` | tofu | 2025-10-26 | 美股进入“无就业增长”阶段？这样的上涨能撑多久？屡创新高的美股会是最后的狂欢吗？ | https://www.jdbinvesting.com/tofu/72nK0-TOFU | 6606 | 1 | 0 | 0 | 1 | — |
| 588 | `3afda050b257aaa1` | tofu | 2025-10-28 | 2025Q3财报：特斯拉股价就此起飞？一次看似平淡无奇的财报背后，透露了什么关键信息？ | https://www.jdbinvesting.com/tofu/vV2Ue-TOFU | 7146 | 1 | 0 | 1 | 0 | timeframe / exit or stop ×1 |
| 589 | `8b06dc6ee5427e52` | tofu | 2025-10-28 | 中美奠定明年经济？;高通一度暴涨20%，机会出现？;微软暗藏交易秘密，风险将至？大摩选择逆市交易？什么理由？ | https://www.jdbinvesting.com/tofu/qThp0-TOFU | 7364 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 590 | `0627a40f3ff8a893` | whisper | 2025-10-28 | 英伟达GTC会议，股价大涨5%！未来五个季度有5000亿收入？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-IKSVZ-W | 461 | 0 | 0 | 0 | 0 | — |
| 591 | `781d88e8358fd5d0` | tofu | 2025-10-29 | 微软这回赢麻了！；就业数据出现反转？；英伟达大涨才刚刚开始？裁员潮却已开启了？ | https://www.jdbinvesting.com/tofu/7ylYt-TOFU | 8631 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 592 | `b0322c173e8ee56d` | tofu | 2025-10-30 | 美联储如期降息，鲍威尔态度转变？12月危？;微软谷歌Meta齐发财报，AI叙事拐点出现？ | https://www.jdbinvesting.com/tofu/raeQF-TOFU | 10537 | 0 | 0 | 0 | 0 | — |
| 593 | `c2546065cae490dd` | whisper | 2025-10-30 | Meta财报后一度下跌13%！抄底机会还是认错离场？ | https://www.jdbinvesting.com/whisper/META/META-F4dDS-W | 1187 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 594 | `aad13e8296df5bf3` | tofu | 2025-10-31 | 中美谈妥了，美股要起飞？;Meta暴跌的真相！;苹果财报后的三大风险！亚马逊起死回生！上车吗？ | https://www.jdbinvesting.com/tofu/jxfGc-TOFU | 6449 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 595 | `03581544c8d9a338` | tofu | 2025-11-01 | 美银大佬建议投资黄金和中国A股？;黄仁勋左拥右抱韩国行满载而归？;微软OpenAI千丝万缕，背后会有猫腻吗？数据显示你该永远全仓股票？敢吗？ | https://www.jdbinvesting.com/tofu/wlAAC-TOFU | 8789 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 596 | `f019732ea0a1be04` | tofu | 2025-11-03 | 特斯拉估值上限，下限，以及合理估值；从估值中看懂特斯拉股价逻辑！ | https://www.jdbinvesting.com/tofu/KIjwr-TOFU | 14482 | 0 | 0 | 0 | 0 | — |
| 597 | `208c29f4094ea0b5` | tofu | 2025-11-04 | 一份极具前瞻性的财报后，微软未来几年股价还要再突破？美股最稳股票的秘密是什么？为什么说微软有最负责任的管理层？ | https://www.jdbinvesting.com/tofu/5xstn-TOFU | 7619 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 598 | `2cbbcb802cae1abd` | tofu | 2025-11-04 | 美股高涨，制造业却八连缩！？;高盛掀桌！美元危机还没结束？ ;PLTR撑得起这天量估值吗? OpenAI微软数万亿的算力赌局！ | https://www.jdbinvesting.com/tofu/6hDYg-TOFU | 7125 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 599 | `f871dadab42a2b19` | whisper | 2025-11-04 | PLTR发布财报，股价大跌9%！ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-tb5E2-W | 378 | 0 | 0 | 0 | 0 | — |
| 600 | `45fdfc37d269c16a` | tofu | 2025-11-05 | 美股大跌的原因找到了！;比特币终于出抄底机会？ ;AMD财报没那么差！大佬做空英伟达Palantir ！ | https://www.jdbinvesting.com/tofu/llPo6-TOFU | 7454 | 9 | 0 | 9 | 0 | timeframe / entry condition / exit or stop ×8; timeframe / exit or stop ×1 |
| 601 | `f92182a5cb773b16` | tofu | 2025-11-06 | 川普关税要被取消了？;小非农数据意外惊喜，美国经济没问题！;关税阴云下，索尼这家公司好像被大幅低估了？麦当劳财报暗藏诡异风险？ | https://www.jdbinvesting.com/tofu/88nng-TOFU | 7010 | 2 | 0 | 0 | 2 | — |
| 602 | `c0842b4c0dd49473` | whisper | 2025-11-06 | 财报影响仍未结束？TEM股价大跌10%！ | https://www.jdbinvesting.com/whisper/TEM/TEM-vPSdI-W | 369 | 0 | 0 | 0 | 0 | — |
| 603 | `75cca07a0b6fac57` | tofu | 2025-11-07 | 就业不行，美股还要跌？;马斯克通过，特斯拉稳了？;次贷危机房市再现？华尔街警告AI泡沫就在眼前！ | https://www.jdbinvesting.com/tofu/o8zEn-TOFU | 6928 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 604 | `01d6af2bfb04ac5c` | tofu | 2025-11-08 | 政府停摆迎来转机？ ;AI电力股暴涨的真相！;一股力量强烈看多黄金！甲骨文这次悬了？ | https://www.jdbinvesting.com/tofu/g6PrX-TOFU | 7774 | 8 | 0 | 8 | 0 | timeframe / entry condition / exit or stop ×3; policy trade_case_study ×2; timeframe / exit or stop ×2; timeframe / entry condition ×1 |
| 605 | `c8d0d9ab36633d99` | tofu | 2025-11-08 | 2025Q3财报：22年元宇宙噩梦重演？今年最重要财报！大跌20%后，抄底还是跑路？ | https://www.jdbinvesting.com/tofu/nGgyn-TOFU | 8260 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×1; timeframe / exit or stop ×1 |
| 606 | `e7f4b166af85201d` | tofu | 2025-11-09 | OpenAI即将引发美股巨震？这些公司将迎来最大机会！一家面临前所未有风险？ | https://www.jdbinvesting.com/tofu/gpbkG-TOFU | 8560 | 0 | 0 | 0 | 0 | — |
| 607 | `ae1e422fe506b2dd` | tofu | 2025-11-10 | 这几类ETF，千万别碰！新手投资ETF的第一步！ | https://www.jdbinvesting.com/tofu/bGVYO-TOFU | 5640 | 1 | 0 | 0 | 1 | — |
| 608 | `b525eba42ff74f4a` | tofu | 2025-11-10 | 多久定投一次才是最好？每周定投和每月定投有什么区别？一个小改变，受益终生！ | https://www.jdbinvesting.com/tofu/oseZl-TOFU | 3310 | 0 | 0 | 0 | 0 | — |
| 609 | `d49431ae8abb4643` | tofu | 2025-11-10 | 别再乱定投了！这些ETF，越定投越穷！新手定投最常犯的错误之一 | https://www.jdbinvesting.com/tofu/CRzjb-TOFU | 4302 | 0 | 0 | 0 | 0 | — |
| 610 | `948379501d787e13` | tofu | 2025-11-10 | 钱别存银行了！一个给现金带来稳定收益的ETF！ | https://www.jdbinvesting.com/tofu/dCMlu-TOFU | 4627 | 1 | 0 | 0 | 1 | — |
| 611 | `06aa0016482d2f46` | tofu | 2025-11-10 | 散户也能参与的量化策略来了！用模型选股，就可以轻松赚钱？介绍一只最强量化ETF | https://www.jdbinvesting.com/tofu/XT4Pu-TOFU | 8332 | 3 | 0 | 0 | 3 | — |
| 612 | `688d56d954c3db9d` | tofu | 2025-11-10 | 打开通往硅谷金库的大门？介绍一只持有SpaceX和OpenAI的ETF！ | https://www.jdbinvesting.com/tofu/TJUT3-TOFU | 5534 | 3 | 0 | 1 | 2 | timeframe / entry condition / exit or stop ×1 |
| 613 | `7a0a9e0818033ad3` | tofu | 2025-11-10 | 15年，250倍收益！TQQQ是通往暴富的捷径吗？如何正确看待杠杆ETF？ | https://www.jdbinvesting.com/tofu/RMusS-TOFU | 8506 | 3 | 0 | 0 | 3 | — |
| 614 | `b20103076050eaa7` | whisper | 2025-11-10 | 情绪反弹第一受益股？PLTR大涨8%！ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-XZzBd-W | 341 | 0 | 0 | 0 | 0 | — |
| 615 | `6773188c16007021` | tofu | 2025-11-11 | 再好的财报也涨不动？PLTR上行空间还能有多少？PLTR财报后，投资模式要做出改变了！ | https://www.jdbinvesting.com/tofu/lKw06-TOFU | 7170 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 616 | `a2e1b1dd243e05a5` | tofu | 2025-11-11 | 政府开门 利多出尽？;AI泡沫恰恰相反！闪迪成为妖股的秘密？;美股以外最好的机会？ | https://www.jdbinvesting.com/tofu/vriiw-TOFU | 6620 | 2 | 0 | 0 | 2 | — |
| 617 | `87947928eb646a0c` | tofu | 2025-11-12 | 就业数据被曝造假？;英伟达又被抛售！ ;AMD暴涨时代来了？ Meta发生剧变！ | https://www.jdbinvesting.com/tofu/GhNcm-TOFU | 5413 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 618 | `2aa07fc9929e4638` | tofu | 2025-11-13 | 大科技集体财务造假？;Anthropic硬刚OpenAI？ ;老牌科技股见底反弹？一信号预示衰退将至！ | https://www.jdbinvesting.com/tofu/I3gw0-TOFU | 6213 | 5 | 0 | 1 | 4 | timeframe / entry condition / exit or stop ×1 |
| 619 | `6d6e7db2c25fa7f7` | tofu | 2025-11-13 | 下半年最佳抄底机会来了！;通胀保护债券TIPS失效了？;小摩认为一类股票将会腰斩？迪士尼还有救吗？ | https://www.jdbinvesting.com/tofu/NkXDe-TOFU | 6544 | 2 | 0 | 0 | 2 | — |
| 620 | `a8c3c6f477e1ee89` | tofu | 2025-11-13 | META估值上限，下限，以及合理估值；从估值中看懂META股价逻辑！- 2025年11月 | https://www.jdbinvesting.com/tofu/ddMbo-TOFU | 6891 | 0 | 0 | 0 | 0 | — |
| 621 | `30a0ff62d4199163` | tofu | 2025-11-13 | Meta 5+2基本面分析，彻底看懂META投资！ - 2025年11月 | https://www.jdbinvesting.com/tofu/UP8yd-TOFU | 10831 | 0 | 0 | 0 | 0 | — |
| 622 | `da2bf887f2709cc5` | whisper | 2025-11-13 | 受情绪波及，今天PLTR股价下跌6.5% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-98W6C-W | 201 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 623 | `07fbff04219d168a` | whisper | 2025-11-13 | 特斯拉召回Powerwall 2交流电池系统，股价下跌6.6% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-wV2Pw-W | 293 | 0 | 0 | 0 | 0 | — |
| 624 | `ed0a133ad043e825` | tofu | 2025-11-13 | 特斯拉5+2基本面分析，彻底看懂特斯拉投资！- 2025年11月 | https://www.jdbinvesting.com/tofu/ac5Fw-TOFU | 10086 | 0 | 0 | 0 | 0 | — |
| 625 | `942771e28cd0abbf` | tofu | 2025-11-14 | 财报后大跌20%！TEM投资逻辑变了吗？抄底机会还是止损离场？ | https://www.jdbinvesting.com/tofu/WeIDk-TOFU | 8585 | 2 | 0 | 0 | 2 | — |
| 626 | `2a23328fded45cca` | tofu | 2025-11-15 | 最懂美联储的人发话了！;沃尔玛风险激增？;一指标明示AI过热！巴菲特出手了！ | https://www.jdbinvesting.com/tofu/amLW1-TOFU | 8012 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 627 | `5b9e31112da3c74f` | tofu | 2025-11-16 | PLTR估值上限，下限，以及合理估值；从估值中看懂PLTR股价逻辑！ - 2025年11月 | https://www.jdbinvesting.com/tofu/tWKwT-TOFU | 9232 | 0 | 0 | 0 | 0 | — |
| 628 | `ba8eecb0d02db0bf` | tofu | 2025-11-16 | PLTR 5+2基本面分析，彻底看懂PLTR投资！ - 2025年11月 | https://www.jdbinvesting.com/tofu/SS0IM-TOFU | 11938 | 0 | 0 | 0 | 0 | — |
| 629 | `013010caaf299ca4` | tofu | 2025-11-18 | 消费股出机会了？历史上最能穿越牛熊的板块，该如何正确投资？一套适用于所有消费股的分析框架！ | https://www.jdbinvesting.com/tofu/iqcHJ-TOFU | 6668 | 2 | 0 | 0 | 2 | — |
| 630 | `621634c43aa8f661` | tofu | 2025-11-18 | 联储鸽派扳回一城？;标普明年怒冲7800？;比特币暴跌的真相？戴尔惨遭降级？ | https://www.jdbinvesting.com/tofu/a8boN-TOFU | 7786 | 5 | 0 | 5 | 0 | timeframe / entry condition ×3; timeframe / entry condition / exit or stop ×2 |
| 631 | `b9ae46a10eb7967d` | tofu | 2025-11-19 | 票委巴尔借机嘲讽？;市场在惩罚AI投资！;AI以外最好的机会？;今年最重要的财报前瞻！ | https://www.jdbinvesting.com/tofu/NGpAU-TOFU | 6695 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 632 | `66d358ffc4fd668f` | whisper | 2025-11-19 | 【财报初步观点】英伟达做到了！财报后盘后大涨5% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-uoYKR-W | 2231 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 633 | `276860f20682ff91` | tofu | 2025-11-20 | 经济黑洞还在持续！;贝莱德新策略另辟蹊径？;英伟达让预期变为超预期！谷歌史上最大的逆袭！ | https://www.jdbinvesting.com/tofu/zbvlj-TOFU | 7944 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 634 | `28b036a2d211cbba` | tofu | 2025-11-21 | 明年降息没了？恐惧到头了吗？;沃尔玛财报暗示衰退？;私募金领的眼泪！ | https://www.jdbinvesting.com/tofu/sPDmP-TOFU | 7000 | 4 | 0 | 2 | 2 | timeframe / entry condition / exit or stop ×2 |
| 635 | `e50ed29300070b59` | whisper | 2025-11-21 | TEM大涨7%！发生了什么？ | https://www.jdbinvesting.com/whisper/TEM/TEM-U0BTi-W | 228 | 0 | 0 | 0 | 0 | — |
| 636 | `b1b71aa91476d53b` | tofu | 2025-11-22 | 降息大反转！;发生了什么？;英伟达被爆财务造假？ | https://www.jdbinvesting.com/tofu/bzKlH-TOFU | 7302 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 637 | `bc5b012012fedada` | tofu | 2025-11-23 | 美股信心崩溃？别急，真正的恐慌还未降临！大跌何时触底？1信号判断真正熊市！ | https://www.jdbinvesting.com/tofu/39aAK-TOFU | 5784 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 638 | `9bb9805af7a7e955` | tofu | 2025-11-23 | TEM估值上限，下限，以及合理估值；从估值中看懂TEM股价逻辑！ - 2025年11月 | https://www.jdbinvesting.com/tofu/QrW1T-TOFU | 8477 | 1 | 0 | 0 | 1 | — |
| 639 | `bd5a66a2dfb462be` | tofu | 2025-11-23 | TEM 5+2基本面分析，彻底看懂TEM投资！ - 2025年11月 | https://www.jdbinvesting.com/tofu/bZuBz-TOFU | 8639 | 0 | 0 | 0 | 0 | — |
| 640 | `0909a95a52684be0` | whisper | 2025-11-24 | FSD在韩国上线，股价大涨7% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-S5M6r-W | 181 | 0 | 0 | 0 | 0 | — |
| 641 | `25070627d763fe85` | tofu | 2025-11-25 | 财报后股价惊天逆转，市场对股王丧失信心？亮眼财报背后，透露出两大隐忧！26年还能投资吗？ | https://www.jdbinvesting.com/tofu/vfWZA-TOFU | 8082 | 1 | 0 | 1 | 0 | policy trade_case_study ×1 |
| 642 | `e196265851a452f4` | tofu | 2025-11-25 | 大涨真正的原因？;日本成最大黑天鹅？;谷歌即将统治AI？CDS飙升机构恐慌？ | https://www.jdbinvesting.com/tofu/8BGGy-TOFU | 5936 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 643 | `68678797cad40d4d` | whisper | 2025-11-25 | 谷歌TPU抢客户？英伟达一度大跌7% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-HW1gs-W | 312 | 0 | 0 | 0 | 0 | — |
| 644 | `24fb6106ab447f1e` | tofu | 2025-11-26 | 衰退在所难免？;英伟达罕见救市？;戴尔暗示需求涌现！赌博成瘾毁掉信用！ | https://www.jdbinvesting.com/tofu/h8XdT-TOFU | 7101 | 0 | 0 | 0 | 0 | — |
| 645 | `5ce441e56e371084` | tofu | 2025-11-27 | 小摩乐观看涨8000？;感恩节规律暗示投机机会？;加密财库左脚踏右脚反向升天，MSTR就不信邪！麻省理工研究指出人类要完？ | https://www.jdbinvesting.com/tofu/JC19f-TOFU | 7473 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×5; timeframe / entry condition ×1 |
| 646 | `b1f6c5ade980fa57` | tofu | 2025-11-28 | 所有散户必看！从最底层原理解释，为何散户加杠杆注定失败？可行方法，仅此一条！ | https://www.jdbinvesting.com/tofu/UxFoO-TOFU | 5901 | 4 | 0 | 1 | 3 | timeframe / entry condition / exit or stop ×1 |
| 647 | `ceb77ee0f8f2cb10` | tofu | 2025-11-30 | 现在投资AI有多危险？华尔街内部6大泡沫指标，1套金融模型，给你揭晓答案！ | https://www.jdbinvesting.com/tofu/RT0vC-TOFU | 7293 | 0 | 0 | 0 | 0 | — |
| 648 | `a4a5dd85b1608253` | tofu | 2025-12-01 | MSFT 5+2基本面分析，彻底看懂MSFT投资！ - 2025年11月 | https://www.jdbinvesting.com/tofu/xBQi2-TOFU | 8823 | 0 | 0 | 0 | 0 | — |
| 649 | `b79dae2cf68f741a` | tofu | 2025-12-01 | MSFT估值上限，下限，以及合理估值；从估值中看懂MSFT股价逻辑！ - 2025年11月 | https://www.jdbinvesting.com/tofu/EPiJe-TOFU | 7947 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 650 | `57dd4a429c0cffa6` | tofu | 2025-12-02 | 财报后走出独立行情！AI时代落后的亚马逊，终于出现逆势反转的买入机会？ | https://www.jdbinvesting.com/tofu/BnVCv-TOFU | 8573 | 0 | 0 | 0 | 0 | — |
| 651 | `88f5fb215761a596` | tofu | 2025-12-03 | AI时代最完美的投资策略！;日本将造成美股暴跌？百年美债明年要崩？;商业地产的黎明or末日？ | https://www.jdbinvesting.com/tofu/aO63X-TOFU | 7373 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 652 | `86650b8c8865d18d` | tofu | 2025-12-04 | 就业这回真崩了！大反转！;AI不受追捧了？CRM/SNOW悲喜交加！;铜价飙升，供应链危机2.0？ | https://www.jdbinvesting.com/tofu/sNQ6Q-TOFU | 8354 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 653 | `5bf7f0c1e8874776` | whisper | 2025-12-04 | Meta知错了？管理层将削减支出，股价上涨4%！ | https://www.jdbinvesting.com/whisper/META/META-QXnVC-W | 266 | 0 | 0 | 0 | 0 | — |
| 654 | `c599ee7b1578f005` | tofu | 2025-12-05 | 美联储主席定了要大降息？;谷歌要一统AI帝国？;元宇宙终于砍掉了元宇宙！懒惰使人进步？ | https://www.jdbinvesting.com/tofu/Bv7wY-TOFU | 6207 | 0 | 0 | 0 | 0 | — |
| 655 | `49dc5fd7af6a439a` | tofu | 2025-12-05 | 英伟达5+2基本面分析，彻底看懂英伟达投资！ - 2025年12月 | https://www.jdbinvesting.com/tofu/Lcair-TOFU | 9969 | 0 | 0 | 0 | 0 | — |
| 656 | `5f41d22caa41c226` | tofu | 2025-12-05 | 英伟达估值上限，下限，以及合理估值；从估值中看懂英伟达股价逻辑！—— 2025年12月 | https://www.jdbinvesting.com/tofu/DulXi-TOFU | 7870 | 0 | 0 | 0 | 0 | — |
| 657 | `0de620b54932eb99` | tofu | 2025-12-05 | PLTR最新三大重磅案例深度剖析，下一个增长周期正在成形？已经极速增长的公司，还能怎么进化？投资模式要做出改变吗？ | https://www.jdbinvesting.com/tofu/kCTgu-TOFU | 6599 | 0 | 0 | 0 | 0 | — |
| 658 | `cf4f045a8f7aeda6` | tofu | 2025-12-06 | 奈飞一统江湖？;马斯克帝国之梦？ ;高盛单挑市场共识？维密浴火重生！ | https://www.jdbinvesting.com/tofu/cpFFc-TOFU | 8192 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 659 | `c0faa1d7d65eb66d` | whisper | 2025-12-08 | 特斯拉最大多头怂了？坦言特斯拉太贵，股价下跌4%！ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-8D4Ht-W | 300 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 660 | `f769e7183efb45ab` | tofu | 2025-12-08 | 英伟达财报被质疑！客户支付能力和AI变现能力都悬了？听听Jason挨个解析！全网最专业解读！ | https://www.jdbinvesting.com/tofu/trE9O-TOFU | 4668 | 0 | 0 | 0 | 0 | — |
| 661 | `1d64564bd559b964` | whisper | 2025-12-08 | H200即将放宽入华！市场为何反应冷淡？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-1T5eM-W | 82 | 0 | 0 | 0 | 0 | — |
| 662 | `2622667ce7e418e3` | tofu | 2025-12-09 | AI芯片竞争白热化，台积电成最大受益股？如何赚到美股中最具确定性的钱？又该如何看待地缘政治风险？ | https://www.jdbinvesting.com/tofu/WfeJO-TOFU | 7928 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 663 | `3176358108f8888a` | tofu | 2025-12-09 | 罕见经济信号出现！;中美芯片要合作了？;派拉蒙敌意收购！比特币机会来了！ | https://www.jdbinvesting.com/tofu/scmL5-TOFU | 8055 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; policy trade_case_study ×1 |
| 664 | `6e81c8481ad22d3d` | tofu | 2025-12-10 | 决定未来一年的联储会议！;一债务风险被完全忽视！;谷歌危险？OpenAI放大招 | https://www.jdbinvesting.com/tofu/Rvmyh-TOFU | 6067 | 0 | 0 | 0 | 0 | — |
| 665 | `db0cf4b33f86c3fb` | tofu | 2025-12-11 | 降息成26年最大风险？ ;甲骨文崩盘的真相！ ;中国AI即将起飞？ | https://www.jdbinvesting.com/tofu/0PQxh-TOFU | 6251 | 0 | 0 | 0 | 0 | — |
| 666 | `e6e911651f0491e4` | tofu | 2025-12-12 | TEM地板价找到了！这就是决定AI医疗前景的业务！投资TEM前必须要看的，全网唯一调研！ | https://www.jdbinvesting.com/tofu/RFxWr-TOFU | 9144 | 1 | 0 | 0 | 1 | — |
| 667 | `91e64860410482fd` | tofu | 2025-12-12 | GPT5.2翻盘了？;博通钻了一个巨坑！;还有谁能撬动Costco？ AI抢了我的饭碗。。。 | https://www.jdbinvesting.com/tofu/9VpaA-TOFU | 7043 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 668 | `84c3f9eb77ac90c8` | tofu | 2025-12-13 | 都降息了，怎么还崩了？;大摩复盘甲骨文;大摩复盘博通！ | https://www.jdbinvesting.com/tofu/cQGtk-TOFU | 8236 | 5 | 0 | 5 | 0 | timeframe / entry condition / exit or stop ×5 |
| 669 | `eed7a9bac4384692` | tofu | 2025-12-14 | AI巨头之争，像极了这场互联网经典战役！两大阵营谁将胜出？历史早已给出答案！ | https://www.jdbinvesting.com/tofu/MufgS-TOFU | 10201 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 670 | `32bb8e28bd1e3fb1` | tofu | 2025-12-16 | 下半场AI最强受益股？大涨200%后的美光和海力士，是否还有机会？万字长文深度分析AI存储行业！ | https://www.jdbinvesting.com/tofu/H0o4V-TOFU | 9391 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×5; policy trade_case_study ×1 |
| 671 | `d5c93c32282634fc` | tofu | 2025-12-16 | 哈赛特半场开香槟？;存储要翻天了！;明年轮到老登股了？ 散户能买私募了？ | https://www.jdbinvesting.com/tofu/sTpil-TOFU | 8641 | 5 | 0 | 0 | 5 | — |
| 672 | `f34ad16512759237` | tofu | 2025-12-17 | 非农就业出现意外！ ;CoreWeave濒临破产？ ;美光该逢低买入吗？ | https://www.jdbinvesting.com/tofu/tlG0a-TOFU | 6511 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 673 | `e2c899b3ced187fd` | whisper | 2025-12-17 | 市场对AI进展感到担忧，PLTR大跌5.57% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-4US9u-W | 192 | 0 | 0 | 0 | 0 | — |
| 674 | `b38cefc6080ea927` | tofu | 2025-12-18 | 这次甲骨文麻烦了！;伯里指出危机信号？ ;让客户失望的美光？ | https://www.jdbinvesting.com/tofu/mcP0q-TOFU | 5857 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 675 | `8413ede05d5f7783` | tofu | 2025-12-19 | 炸裂CPI大降温！;明年消费股选谁？ ;耐克Just Don’t Do It！礼来选择以口服人！ | https://www.jdbinvesting.com/tofu/xknlh-TOFU | 5126 | 3 | 0 | 0 | 3 | — |
| 676 | `72932a0e41c43308` | tofu | 2025-12-20 | 美股明年一大利好！;甲骨文绝境反转？;大资金集体抄底英伟达！圣诞节赶紧买东西！ | https://www.jdbinvesting.com/tofu/LhjQH-TOFU | 7982 | 3 | 0 | 3 | 0 | timeframe / entry condition ×2; timeframe / exit or stop ×1 |
| 677 | `e4a6b50649834d66` | tofu | 2025-12-20 | 千载难逢的抄底机会？一则收购案后，奈飞跌出黄金坑？别着急，最致命的风险还没发生！ | https://www.jdbinvesting.com/tofu/7jaep-TOFU | 8845 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 678 | `44ef013042086fb7` | tofu | 2025-12-22 | 美投内部复盘会议公开：2025年，我是如何赚钱的？（上） | https://www.jdbinvesting.com/tofu/gDwFX-TOFU | 15447 | 3 | 0 | 0 | 3 | — |
| 679 | `46f84e85c5e00cb1` | tofu | 2025-12-22 | 美投内部复盘会议公开：2025年，美投分析师们都是如何赚钱的？（下） | https://www.jdbinvesting.com/tofu/3Jcpt-TOFU | 25706 | 8 | 0 | 4 | 4 | timeframe / entry condition / exit or stop ×3; policy trade_case_study ×1 |
| 680 | `6b3f25d40e3b8d59` | tofu | 2025-12-23 | 年度要闻回顾系列（上期）;黄金大涨才刚刚开始？;机构清仓！他们看到了什么？ | https://www.jdbinvesting.com/tofu/ci5DJ-TOFU | 7169 | 5 | 0 | 5 | 0 | timeframe / entry condition ×2; timeframe / entry condition / exit or stop ×2; policy trade_case_study ×1 |
| 681 | `69652947e8b5d8a4` | whisper | 2025-12-23 | 传中国市场已经打开，英伟达连涨4天，涨幅10% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-tFbGR-W | 221 | 0 | 0 | 0 | 0 | — |
| 682 | `8fa25fc2cac249f9` | tofu | 2025-12-24 | 年度要闻回顾系列（中期） ;GDP炸裂的真实原因！;26年最容易赚钱的策略！ | https://www.jdbinvesting.com/tofu/djye1-TOFU | 6919 | 6 | 0 | 5 | 1 | timeframe / entry condition / exit or stop ×3; timeframe / entry condition ×2 |
| 683 | `27eb6f1783a59f01` | tofu | 2025-12-25 | 2025年最后一期;亚马逊怕了吗？ ;乐观态度改变国家？ | https://www.jdbinvesting.com/tofu/puRLW-TOFU | 4725 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 684 | `7edc3675a6877259` | tofu | 2025-12-25 | 2026美股前瞻：连续大涨3年，还能否继续？26年这三大投资趋势，你必须了解！ | https://www.jdbinvesting.com/tofu/zhPDU-TOFU | 6692 | 1 | 0 | 0 | 1 | — |
| 685 | `7dfb924b3c27da67` | tofu | 2025-12-25 | 26年AI投资要转向？6大AI趋势，影响整个美股！26年目标点位是多少？ | https://www.jdbinvesting.com/tofu/G6OEe-TOFU | 7960 | 2 | 0 | 0 | 2 | — |
| 686 | `ea904ef05034c27b` | tofu | 2025-12-25 | 2026年，美股6大赚钱良机，3大雷区，你必须了解！我做了哪些具体布局？ | https://www.jdbinvesting.com/tofu/DqFve-TOFU | 9399 | 2 | 0 | 0 | 2 | — |
| 687 | `133f8386f09202be` | tofu | 2026-01-06 | 一口气聊完绝对跟踪三家公司26年前瞻，一只会有惊喜，一只极具确定性，一只预期要调整了！ | https://www.jdbinvesting.com/tofu/oQE1z-TOFU | 10980 | 5 | 0 | 3 | 2 | policy trade_case_study ×2; timeframe / entry condition / exit or stop ×1 |
| 688 | `e24b605b2667700f` | tofu | 2026-01-06 | 今天全资产大涨的真相！;油价没事？实则暗流涌动！;高盛：2026必投中国！板块轮动，散户该注意什么？ | https://www.jdbinvesting.com/tofu/5Ukd8-TOFU | 6573 | 7 | 0 | 1 | 6 | policy trade_case_study ×1 |
| 689 | `a26d4341fba6acf6` | whisper | 2026-01-06 | TEM股价大涨6%，发生了什么？ | https://www.jdbinvesting.com/whisper/TEM/TEM-5QSIQ-W | 428 | 1 | 0 | 0 | 1 | — |
| 690 | `7cc7e16a7644e6ae` | whisper | 2026-01-06 | 英伟达要做自动驾驶？特斯拉一度跌到5%！ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-JjAnV-W | 1144 | 0 | 0 | 0 | 0 | — |
| 691 | `d437a7c10232dcce` | tofu | 2026-01-07 | 达里奥：大动荡要来了！;半导体要上天！;特斯拉护城河崩塌？比特币要破坏规律？ | https://www.jdbinvesting.com/tofu/HDVFQ-TOFU | 7247 | 9 | 0 | 9 | 0 | timeframe / entry condition / exit or stop ×5; entry condition / exit or stop ×3; entry condition ×1 |
| 692 | `883ac9fc410025b6` | whisper | 2026-01-07 | 英伟达CES密集发布好消息，但股价还是没反应？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-T0VOf-W | 882 | 0 | 0 | 0 | 0 | — |
| 693 | `d967d317a05bcab4` | tofu | 2026-01-08 | 美国经济太猛了！;一信号揭示芯片股命运！;英伟达助力机架改革，谁最受益？川普发飙，市场紧张了？ | https://www.jdbinvesting.com/tofu/MC82S-TOFU | 5582 | 0 | 0 | 0 | 0 | — |
| 694 | `bf788c4794a39834` | tofu | 2026-01-09 | 再一口气聊完三家公司26年前瞻，一只极度看好，一只会大幅突破，一只不确定性最高！ | https://www.jdbinvesting.com/tofu/iEe2n-TOFU | 9845 | 3 | 0 | 0 | 3 | — |
| 695 | `4b5c0a2c32f1cb45` | tofu | 2026-01-09 | 关税引爆资本市场？;阿里巴巴利润腰斩？;国防吸走流动性？消费股触底反弹？ | https://www.jdbinvesting.com/tofu/U8Lpz-TOFU | 4457 | 1 | 0 | 0 | 1 | — |
| 696 | `6535ce754716c3a8` | tofu | 2026-01-10 | 非农浇灭降息！ ;英特尔买点出现？;26年必买SpaceX！价值之王特斯拉？ | https://www.jdbinvesting.com/tofu/rIELH-TOFU | 7577 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 697 | `2defea4d6200c300` | tofu | 2026-01-11 | 暴涨150%！白银狂飙背后，你必须了解的真相！ | https://www.jdbinvesting.com/tofu/Jk4uh-TOFU | 7095 | 3 | 0 | 1 | 2 | timeframe / entry condition / exit or stop ×1 |
| 698 | `0bb45ef597251be5` | whisper | 2026-01-12 | TEM提前披露四季度业绩，股价大涨 | https://www.jdbinvesting.com/whisper/TEM/TEM-R8fT2-W | 286 | 0 | 0 | 0 | 0 | — |
| 699 | `d482ecde7c764bf0` | tofu | 2026-01-13 | 金价要上天？为何说黄金的上涨还没有结束？为何金价一大风险被全市场忽略！？ | https://www.jdbinvesting.com/tofu/EKrG1-TOFU | 7626 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×1; timeframe / exit or stop ×1 |
| 700 | `af117a9bb6edfccf` | tofu | 2026-01-13 | 美联储将失去独立性？;最准分析师极度看涨！;信用卡新规保中期选举？一指数预示重大军事行动！ | https://www.jdbinvesting.com/tofu/k1uS2-TOFU | 7095 | 11 | 0 | 4 | 7 | policy trade_case_study ×3; timeframe / entry condition / exit or stop ×1 |
| 701 | `13920e21ffe02a84` | tofu | 2026-01-14 | 通胀放缓降息稳了？; AMD英特尔暴涨的真相！;小摩带偏整个美股？谷歌苹果相亲相爱！ | https://www.jdbinvesting.com/tofu/rXCrl-TOFU | 7285 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 702 | `8c4398153ae3867e` | tofu | 2026-01-15 | 暴风雨即将来临！？;甲骨文目标价：$300！ ;存储还要涨一年？ | https://www.jdbinvesting.com/tofu/2sfCl-TOFU | 6205 | 1 | 0 | 0 | 1 | — |
| 703 | `f47a3f54c66cc095` | tofu | 2026-01-16 | 台积电终于坐不住了！;微软被严重低估了？;银行才是不能卖的资产？元宇宙概念再起？ | https://www.jdbinvesting.com/tofu/6tTib-TOFU | 7233 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 704 | `1ec4489dc5bcd2a6` | tofu | 2026-01-16 | GPU在仓库吃灰？缺电是否成为AI最大的风险？网罗AI电力受益股！VST, GEV, OKLO | https://www.jdbinvesting.com/tofu/MXHkg-TOFU | 10175 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 705 | `6cd82346da5daf9a` | whisper | 2026-01-16 | 川普一句称赞，英特尔股价大涨10% | https://www.jdbinvesting.com/whisper/INTC/INTC-CNLb3-W | 736 | 0 | 0 | 0 | 0 | — |
| 706 | `1b82a20dcfd4e607` | whisper | 2026-01-16 | AMD急跌，击穿行权价，要平仓吗？ | https://www.jdbinvesting.com/whisper/AMD/AMD-jtBlf-W | 266 | 1 | 0 | 1 | 0 | timeframe / exit or stop ×1 |
| 707 | `097496da4bfa2a80` | whisper | 2026-01-16 | Snow收购Observe，对基本面影响几何？ | https://www.jdbinvesting.com/whisper/SNOW/SNOW-ETS3b-W | 613 | 0 | 0 | 0 | 0 | — |
| 708 | `6b65cee10cec0209` | whisper | 2026-01-16 | CRM在26年能否迎来突破？ | https://www.jdbinvesting.com/whisper/CRM/CRM-WfkDC-W | 363 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 709 | `bd9bee807b6b9311` | whisper | 2026-01-16 | Palantir为何持续低迷，复苏迹象何在？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-z53mW-W | 94 | 0 | 0 | 0 | 0 | — |
| 710 | `b4c217da816c3e28` | whisper | 2026-01-16 | 委内瑞拉变局下，CVX是机会还是陷阱？ | https://www.jdbinvesting.com/whisper/CVX/CVX-aZw7G-W | 221 | 0 | 0 | 0 | 0 | — |
| 711 | `8e1b4eab6a950bf4` | whisper | 2026-01-16 | Palantir股价为何跌宕起伏？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-8SfRs-W | 232 | 0 | 0 | 0 | 0 | — |
| 712 | `f5b8b6f34f112ce7` | whisper | 2026-01-16 | ARM近期暴跌40%，到底发生了什么？ | https://www.jdbinvesting.com/whisper/ARM/ARM-NM5UY-W | 148 | 0 | 0 | 0 | 0 | — |
| 713 | `ae6eceae512562c6` | whisper | 2026-01-16 | 台积电终于要强势扩张？ | https://www.jdbinvesting.com/whisper/TSM/TSM-Y0VFf-W | 1532 | 0 | 0 | 0 | 0 | — |
| 714 | `5b32644ccc763fdb` | whisper | 2026-01-16 | 美联储危？鲍威尔被川普调查！ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-ha8N3-W | 1549 | 0 | 0 | 0 | 0 | — |
| 715 | `888c4bdce691999b` | whisper | 2026-01-16 | 12月非农浇灭降息预期 | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-eoN0P-W | 1479 | 0 | 0 | 0 | 0 | — |
| 716 | `0ed52b2971e459c2` | whisper | 2026-01-16 | ADP和服务业PMI彰显美国经济韧性 | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-P2gga-W | 1470 | 0 | 0 | 0 | 0 | — |
| 717 | `8f6084b86a4e9773` | tofu | 2026-01-17 | 川普将控制美联储？;高通被极度低估？;CoreWeave出现买入信号！英格兰将夺取世界杯？ | https://www.jdbinvesting.com/tofu/ZJLf1-TOFU | 8036 | 1 | 0 | 0 | 1 | — |
| 718 | `0a99c1f82d8c31f0` | tofu | 2026-01-18 | 黑天鹅将至？美债引发连锁危机！机构+央行已然行动，你该如何应对？ | https://www.jdbinvesting.com/tofu/gaeEo-TOFU | 7316 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 719 | `2f702e77bd4610c7` | tofu | 2026-01-21 | 为何说26年必投消费股？疫情以来最拉胯板块，将在26年浴火重生？分析四只26年最值得投资的消费股！ | https://www.jdbinvesting.com/tofu/dKMkn-TOFU | 8064 | 1 | 0 | 0 | 1 | — |
| 720 | `65199820c3bddd16` | tofu | 2026-01-21 | 全球集体抛售美国！;云计算将引爆谷歌！;高盛强推一支AI股！奈飞能抄底了吗？ | https://www.jdbinvesting.com/tofu/ToRMp-TOFU | 8101 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 721 | `d4f7c5cc02c27bf7` | whisper | 2026-01-21 | 奈飞能抄底了吗？ | https://www.jdbinvesting.com/whisper/NFLX/NFLX-Ko2iX-W | 1263 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 722 | `723b2b746c489fb5` | whisper | 2026-01-21 | 微软近期连续下跌! 问题出在哪了？ | https://www.jdbinvesting.com/whisper/MSFT/MSFT-p1oae-W | 851 | 0 | 0 | 0 | 0 | — |
| 723 | `43f150f4705de9f2` | whisper | 2026-01-21 | 受软件情绪拖累，TEM盘中一度跌逾 6% | https://www.jdbinvesting.com/whisper/TEM/TEM-NxqUH-W | 384 | 0 | 0 | 0 | 0 | — |
| 724 | `a388267d17ea470a` | tofu | 2026-01-22 | 川普真的TACO了吗？;美债危机四伏！;马年必买亚马逊！软件股最危险的时刻！ | https://www.jdbinvesting.com/tofu/T00RQ-TOFU | 6855 | 8 | 0 | 8 | 0 | timeframe / entry condition / exit or stop ×8 |
| 725 | `e1b1af3d9b55c67f` | whisper | 2026-01-22 | 川普又又又Taco了？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-yLzSb-W | 815 | 0 | 0 | 0 | 0 | — |
| 726 | `b9a4c666aca6b0aa` | whisper | 2026-01-22 | 目标价$910，Meta股价大涨5.66% | https://www.jdbinvesting.com/whisper/META/META-7XT69-W | 223 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 727 | `642f14e48e9bede2` | whisper | 2026-01-23 | 英特尔盘后财报大跌12% | https://www.jdbinvesting.com/whisper/INTC/INTC-TNvB6-W | 1152 | 0 | 0 | 0 | 0 | — |
| 728 | `c32ede4524320e3f` | tofu | 2026-01-23 | 黄金直指6000？;英特尔被浇灭了！ ;苹果要卖现实吗？ | https://www.jdbinvesting.com/tofu/eYmbL-TOFU | 5552 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 729 | `c23b09bed31ddcc3` | tofu | 2026-01-23 | AI最值得投资的还得是芯片？26年这几家芯片公司将出机会！ | https://www.jdbinvesting.com/tofu/0Ft9h-TOFU | 9326 | 3 | 0 | 1 | 2 | policy trade_case_study ×1 |
| 730 | `e7204eef8d9fcd3d` | tofu | 2026-01-25 | 6大基本面指标，1套金融模型，告诉你现在投资AI究竟有多危险？ | https://www.jdbinvesting.com/tofu/CKeOy-TOFU | 8304 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 731 | `22a0194d41d7c688` | whisper | 2026-01-26 | 继续看好！分析师重申对Tempus AI的买入评级 | https://www.jdbinvesting.com/whisper/TEM/TEM-t0Cp9-W | 259 | 1 | 0 | 0 | 1 | — |
| 732 | `3f24dace622d24dc` | tofu | 2026-01-27 | 为什么说Robotaxi即将面临一场恶战？特斯拉真的可以一统天下吗？26年投资特斯拉，你必须关注的行业分析！ | https://www.jdbinvesting.com/tofu/5j4SC-TOFU | 9329 | 0 | 0 | 0 | 0 | — |
| 733 | `97c30cbd82bc54dc` | tofu | 2026-01-27 | 日元成美股最大风险！;美国政府又停摆！ ;Meta即将暴涨40%？聊天机器人逃不出的宿命！ | https://www.jdbinvesting.com/tofu/L9IA6-TOFU | 7020 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / entry condition ×1 |
| 734 | `f38ca39dafc2bda7` | tofu | 2026-01-28 | 美国这次要来真的？;马斯克又要画饼？ ;Palantir被强烈看空！Clawdbot改变逻辑！ | https://www.jdbinvesting.com/tofu/1U9EM-TOFU | 5713 | 6 | 0 | 1 | 5 | timeframe / entry condition / exit or stop ×1 |
| 735 | `0a8145c7d12878fa` | whisper | 2026-01-28 | UNH未来前景如何？现在是布局良机吗？ | https://www.jdbinvesting.com/whisper/UNH/UNH-AkqPP-W | 120 | 0 | 0 | 0 | 0 | — |
| 736 | `e0a80e51f135e1ab` | whisper | 2026-01-28 | 财报快速解读 - 毛利率20.1%！特斯拉盘后上涨3% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-Sus7d-W | 1107 | 0 | 0 | 0 | 0 | — |
| 737 | `f399395fe934c594` | whisper | 2026-01-28 | 财报初步观点 - Capex过高？没问题！Meta盘后股价大涨7% | https://www.jdbinvesting.com/whisper/META/META-tKb6e-W | 1611 | 0 | 0 | 0 | 0 | — |
| 738 | `0b089f5c0d7bc4b9` | whisper | 2026-01-29 | 财报初步分析 - 微软又软了！财务甲骨文化？盘后股价大跌6%！ | https://www.jdbinvesting.com/whisper/MSFT/MSFT-4OZ5g-W | 1605 | 0 | 0 | 0 | 0 | — |
| 739 | `4979235f80ac159f` | tofu | 2026-01-29 | 美联储按兵不动;微软大跌的真相！;Meta叙事又变了？马斯克让人失望？ | https://www.jdbinvesting.com/tofu/RYhXx-TOFU | 9106 | 0 | 0 | 0 | 0 | — |
| 740 | `3a0b8a86af284b34` | whisper | 2026-01-29 | 美股今天怎么了？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-TYxHB-W | 275 | 0 | 0 | 0 | 0 | — |
| 741 | `84cd6c9b0469aef6` | whisper | 2026-01-29 | Palantir股价连跌，背后原因究竟是什么？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-ZAzct-W | 94 | 0 | 0 | 0 | 0 | — |
| 742 | `d21ad24f0cfecdfb` | whisper | 2026-01-29 | 特斯拉三驾马车，FSD、Robotaxi、Optimus哪个最值得期待？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-5pWxE-W | 715 | 0 | 0 | 0 | 0 | — |
| 743 | `6f46a9c2ac4c2596` | whisper | 2026-01-29 | Temu股价为何又跌跌不休？ | https://www.jdbinvesting.com/whisper/TEM/TEM-oYCKs-W | 225 | 1 | 0 | 0 | 1 | — |
| 744 | `ed2987b3248ade2b` | whisper | 2026-01-29 | ORCL为何突跌6%？是陷阱还是机遇？ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-GbMaB-W | 81 | 0 | 0 | 0 | 0 | — |
| 745 | `a6c66e2030be9291` | tofu | 2026-01-30 | 软件股暴跌的真相！;存储产业链告急！;苹果即将放缓增长？政府又要关门？ | https://www.jdbinvesting.com/tofu/2SBq7-TOFU | 5444 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 746 | `9fae2205efc0bd2c` | tofu | 2026-01-31 | 新主席落地，美股怎么走？;金银还能涨回来吗？;大摩：微软被低估了！ | https://www.jdbinvesting.com/tofu/aFIIj-TOFU | 6880 | 7 | 0 | 7 | 0 | timeframe / entry condition / exit or stop ×5; timeframe / entry condition ×2 |
| 747 | `7efa1df695f089a1` | tofu | 2026-02-01 | 最稳科技股都崩盘？科技股危已？微软6年来最大暴跌！白捡的机会？还是价值陷阱？ | https://www.jdbinvesting.com/tofu/j44jO-TOFU | 7755 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 748 | `8318c5c40f38cc9c` | whisper | 2026-02-02 | 财报初步观点 - 增长进一步加速！股价盘后上涨5% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-QbKMy-W | 1113 | 0 | 0 | 0 | 0 | — |
| 749 | `d305b11b78d0182a` | whisper | 2026-02-02 | 英伟达和OpenAI割席？对股价意味着什么？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-GIpkX-W | 463 | 0 | 0 | 0 | 0 | — |
| 750 | `5a3b3dc32432df0a` | tofu | 2026-02-03 | 2025Q4财报：Meta凭什么做到华丽转身？为什么说管理层这次憋不住了？26年该怎么投资？ | https://www.jdbinvesting.com/tofu/72q3A-TOFU | 7906 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 751 | `aa58ec939f6683e1` | tofu | 2026-02-03 | 黄仁勋要切割OpenAI？;甲骨文深V逆转？ ;PLTR估值合理了！ 白银暴跌早有预谋？ Clawdbot会成气候吗？ | https://www.jdbinvesting.com/tofu/ev3mW-TOFU | 9444 | 4 | 0 | 4 | 0 | timeframe / entry condition ×2; timeframe / entry condition / exit or stop ×2 |
| 752 | `fd9a00204dc63ca2` | whisper | 2026-02-03 | 软件股大跌，如何应对？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-phCEZ-W | 1315 | 0 | 0 | 0 | 0 | — |
| 753 | `20538426aa47630b` | tofu | 2026-02-04 | 大崩盘！软件股全完了！;AMD又又暴跌？ ;美银强烈建议持有现金？英特尔要重拾旧业？ | https://www.jdbinvesting.com/tofu/aBPpt-TOFU | 6427 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×4 |
| 754 | `61a90eabd2b64bd4` | whisper | 2026-02-04 | 大跌10%！PLTR发生了什么？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-aaerj-W | 784 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 755 | `822890e5654715f5` | whisper | 2026-02-04 | 受SaaS情绪拖累，TEM大跌9%！ | https://www.jdbinvesting.com/whisper/TEM/TEM-pK5Vl-W | 825 | 0 | 0 | 0 | 0 | — |
| 756 | `d974a713405020bd` | tofu | 2026-02-04 | MSFT估值上限，下限，以及合理估值；从估值中看懂MSFT股价逻辑！ - 2026年2月 | https://www.jdbinvesting.com/tofu/lQoy7-TOFU | 7670 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 757 | `772cf3057ba2b550` | whisper | 2026-02-04 | 市场崩了，散户该如何应对？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-k9dHF-W | 550 | 2 | 0 | 0 | 2 | — |
| 758 | `18310c70e5632c74` | tofu | 2026-02-05 | 软件股大反弹要来了？;谷歌拯救了整个AI！;一大风险被全市场忽略！SpaceX助力马斯克宇宙！ | https://www.jdbinvesting.com/tofu/GTXAP-TOFU | 8501 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 759 | `7a7120491e2f1f1b` | tofu | 2026-02-06 | 2025Q4财报：特斯拉最新的机会来了！财报中隐藏着三大结构性改变！把握这点即可安心投资？ | https://www.jdbinvesting.com/tofu/3B9rX-TOFU | 6891 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 760 | `1169bded914a1ef3` | tofu | 2026-02-06 | 裁员潮蒙上阴霾！;比特币跌破信仰！;大科技全军覆没！ | https://www.jdbinvesting.com/tofu/ZeT8c-TOFU | 5910 | 3 | 0 | 3 | 0 | policy trade_case_study ×2; timeframe / entry condition ×1 |
| 761 | `fcc1b1fbb3468d12` | whisper | 2026-02-06 | 亚马逊财报强劲，但盘后大跌11% | https://www.jdbinvesting.com/whisper/AMZN/AMZN-3cRVY-W | 1346 | 0 | 0 | 0 | 0 | — |
| 762 | `eb08136f6f032f75` | whisper | 2026-02-06 | AMZN财报后大跌，是黄金坑还是陷阱？ | https://www.jdbinvesting.com/whisper/AMZN/AMZN-Ckug6-W | 877 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 763 | `2c9b050204414494` | tofu | 2026-02-07 | 哈特奈特要抛科技？;黄金涨不动？;英伟达也涨不动？ 但斌要你别犹豫！ | https://www.jdbinvesting.com/tofu/vw3Ky-TOFU | 8744 | 7 | 0 | 7 | 0 | timeframe / entry condition / exit or stop ×6; timeframe / exit or stop ×1 |
| 764 | `32f381c9cbca9fba` | tofu | 2026-02-08 | AI即将颠覆软件业？为何大机构被踩踏也要逃离？是否有被错杀的机会？ | https://www.jdbinvesting.com/tofu/Z5r8n-TOFU | 7220 | 2 | 0 | 0 | 2 | — |
| 765 | `870024f1aa7306ea` | whisper | 2026-02-09 | HIMS是主动引火烧身，暴跌16%，是监管对赌还是短期风险？ | https://www.jdbinvesting.com/whisper/HIMS/HIMS-KymiO-W | 320 | 0 | 0 | 0 | 0 | — |
| 766 | `86bebe9a7d44d7ed` | tofu | 2026-02-10 | 为何亮眼财报后，股价仍然大跌10%？市场真的担心PLTR被AI大模型颠覆吗？高估值的真实风险终于看到了！ | https://www.jdbinvesting.com/tofu/kuWVa-TOFU | 8271 | 0 | 0 | 0 | 0 | — |
| 767 | `772a2129781fe462` | tofu | 2026-02-10 | 美联储缩表会如何？;日本短暂的欢乐？;大摩高呼周期强劲！SaaS该抄底了？ | https://www.jdbinvesting.com/tofu/0f2g0-TOFU | 7238 | 1 | 0 | 0 | 1 | — |
| 768 | `954049cae685595f` | tofu | 2026-02-11 | 达里奥指出未来路径！美国零售熄火了？普通人的出路是什么？台积电筑起硅盾！ | https://www.jdbinvesting.com/tofu/tgi0Z-TOFU | 5510 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 769 | `7a24a0285b2c03a1` | tofu | 2026-02-12 | 大非农，大惊喜！;现金流都被吃完了，高盛不太乐观！;OpenAI大忽悠？大摩上调美光！ | https://www.jdbinvesting.com/tofu/XNjh4-TOFU | 7951 | 3 | 0 | 3 | 0 | timeframe / entry condition ×3 |
| 770 | `c474bfa6d841530c` | tofu | 2026-02-13 | 谷歌百年老债引争议？;Meta财务造假鬼故事！;房市极寒天气冻信心！潘兴逆市押注元平台！ | https://www.jdbinvesting.com/tofu/oO68p-TOFU | 6225 | 5 | 0 | 5 | 0 | timeframe / entry condition / exit or stop ×4; policy trade_case_study ×1 |
| 771 | `70b82c5083f7271f` | tofu | 2026-02-13 | 特斯拉估值上限，下限，以及合理估值；从估值中看懂特斯拉股价逻辑！——26年2月 | https://www.jdbinvesting.com/tofu/D7jHA-TOFU | 14472 | 0 | 0 | 0 | 0 | — |
| 772 | `44824766a6d1a6cf` | tofu | 2026-02-13 | Meta受到审计机构罕见警示！公司债务问题被质疑？要怎么解读？（新闻频道截取） | https://www.jdbinvesting.com/tofu/Qsc4x-TOFU | 2160 | 0 | 0 | 0 | 0 | — |
| 773 | `cf9d5bf6950a9ba2` | tofu | 2026-02-14 | 通胀太反常了！;五十年一遇的大轮动！;微软又雪藏了业绩？高盛搞了个多空软件篮子？ | https://www.jdbinvesting.com/tofu/cl8wp-TOFU | 9331 | 7 | 0 | 7 | 0 | timeframe / entry condition / exit or stop ×4; policy trade_case_study ×2; timeframe / exit or stop ×1 |
| 774 | `cc29acefec1168a7` | tofu | 2026-02-15 | 为何AI这么强，却不赚钱？AI泡沫即将破裂？AI投资还有救吗？ | https://www.jdbinvesting.com/tofu/ihuST-TOFU | 7047 | 0 | 0 | 0 | 0 | — |
| 775 | `c5ed301a055d34cf` | tofu | 2026-02-15 | 财报季和软件风波后，观点发生了什么变化？26年2月绝对跟踪月度总结 | https://www.jdbinvesting.com/tofu/N0hxP-TOFU | 7514 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 776 | `35ba45fb72810b34` | tofu | 2026-02-18 | AI商业闭环已经跑通！为什么说这家AI股被市场忽视？介绍一只备受关注的AI受益股！（你绝对猜不到） | https://www.jdbinvesting.com/tofu/ULRFG-TOFU | 12086 | 0 | 0 | 0 | 0 | — |
| 777 | `358db179a99d86ac` | tofu | 2026-02-18 | 沃尔玛梦回1999！;存储危机爆发！;TOTO被逼转型存储？巴菲特收官之作！ | https://www.jdbinvesting.com/tofu/y6q3b-TOFU | 6197 | 2 | 0 | 1 | 1 | policy trade_case_study ×1 |
| 778 | `a0f5cbee21fe1d39` | whisper | 2026-02-18 | 检测工具升级！TEM股价一度大涨10% | https://www.jdbinvesting.com/whisper/TEM/TEM-N8WBg-W | 341 | 0 | 0 | 0 | 0 | — |
| 779 | `93c2844acf26c557` | tofu | 2026-02-19 | 德鲁肯米勒押注政策转向？;亚马逊成了基金的重仓股？;小摩：是时候抄底软件股了！ | https://www.jdbinvesting.com/tofu/dM42X-TOFU | 6249 | 13 | 0 | 13 | 0 | timeframe / entry condition / exit or stop ×9; policy trade_case_study ×3; timeframe / entry condition ×1 |
| 780 | `76a8c3de3f528200` | tofu | 2026-02-20 | 达里奥长文感叹大周期魔咒？;沃尔玛财报暗示经济不稳？;高盛大谈就业水分？伊朗战争箭在弦上？ | https://www.jdbinvesting.com/tofu/yFcQP-TOFU | 8870 | 1 | 0 | 0 | 1 | — |
| 781 | `9118f852133ff6af` | tofu | 2026-02-20 | PLTR估值上限，下限，以及合理估值；从估值中看懂PLTR股价逻辑！ - 2026年2月 | https://www.jdbinvesting.com/tofu/augOP-TOFU | 8475 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 782 | `799d8372adfdb740` | tofu | 2026-02-21 | 关税没了，美股该狂欢了？;长债异动定价错误？;资金外流，美股今年好难！私募信贷惊现裂痕，金融危机2.0正在上映中！ | https://www.jdbinvesting.com/tofu/TWvap-TOFU | 8855 | 3 | 0 | 0 | 3 | — |
| 783 | `631e09dc100abf45` | tofu | 2026-02-22 | 【完整版】散户实现财富质变的最佳方法！了解这一点，少走10年弯路！ | https://www.jdbinvesting.com/tofu/jE7uJ-TOFU | 30720 | 13 | 0 | 7 | 6 | policy own_position ×4; policy trade_case_study ×2; timeframe / entry condition / exit or stop ×1 |
| 784 | `e822aac93fa8f607` | whisper | 2026-02-23 | Shopify 被评级机构上调，股价上涨 | https://www.jdbinvesting.com/whisper/SHOP/SHOP-AkYJM-W | 185 | 0 | 0 | 0 | 0 | — |
| 785 | `df2bc2f0ebb45902` | whisper | 2026-02-23 | DE下一个周期已开启，你准备好了吗？ | https://www.jdbinvesting.com/whisper/DE/DE-8S3dV-W | 164 | 1 | 0 | 1 | 0 | timeframe / exit or stop ×1 |
| 786 | `bb565e21ac6a1899` | tofu | 2026-02-23 | 14. 一期视频，少走10年弯路！ | https://www.jdbinvesting.com/tofu/ptJEJ-TOFU | 1827 | 2 | 0 | 0 | 2 | — |
| 787 | `a03ac3072c9d607f` | tofu | 2026-02-23 | 13. 教你如何自己做财务规划 | https://www.jdbinvesting.com/tofu/9mpdF-TOFU | 4124 | 2 | 0 | 1 | 1 | policy trade_case_study ×1 |
| 788 | `751ebfc4e0105491` | tofu | 2026-02-23 | 12. 巴菲特的选股逻辑与思维方式 | https://www.jdbinvesting.com/tofu/aOCmZ-TOFU | 5091 | 0 | 0 | 0 | 0 | — |
| 789 | `e19e53aee09a847f` | tofu | 2026-02-23 | 11. 新手应该了解的税收优惠账户 | https://www.jdbinvesting.com/tofu/hG5yM-TOFU | 3423 | 0 | 0 | 0 | 0 | — |
| 790 | `83ea523f85875c5b` | tofu | 2026-02-23 | 10. 两种选股思路 | https://www.jdbinvesting.com/tofu/6zPhb-TOFU | 1138 | 0 | 0 | 0 | 0 | — |
| 791 | `8527a536878042d8` | tofu | 2026-02-23 | 9. 如何看懂股票指标的关键信息 | https://www.jdbinvesting.com/tofu/J87rA-TOFU | 1848 | 0 | 0 | 0 | 0 | — |
| 792 | `12859d15f60d5ebb` | tofu | 2026-02-23 | 8. 不同类型的股票解析 | https://www.jdbinvesting.com/tofu/dCSmG-TOFU | 2969 | 0 | 0 | 0 | 0 | — |
| 793 | `6363e178bd284be5` | tofu | 2026-02-23 | 7. 什么是美股三大指数？ | https://www.jdbinvesting.com/tofu/wYhck-TOFU | 1106 | 0 | 0 | 0 | 0 | — |
| 794 | `e56807a7ab05445b` | tofu | 2026-02-23 | 6. 为什么美股最适合新手投资？ | https://www.jdbinvesting.com/tofu/5iTR2-TOFU | 1113 | 0 | 0 | 0 | 0 | — |
| 795 | `7b6d2e6f19b685e9` | tofu | 2026-02-23 | 5. 当“买股票“，究竟买的是什么？ | https://www.jdbinvesting.com/tofu/F4zJT-TOFU | 1960 | 0 | 0 | 0 | 0 | — |
| 796 | `d7966d6d58ff75e6` | tofu | 2026-02-23 | 4. 如何认识并管理风险 | https://www.jdbinvesting.com/tofu/loecQ-TOFU | 2212 | 0 | 0 | 0 | 0 | — |
| 797 | `e451a10f63cf71e6` | tofu | 2026-02-23 | 3. 长期投资和短期投机 | https://www.jdbinvesting.com/tofu/5VPnu-TOFU | 1797 | 1 | 0 | 0 | 1 | — |
| 798 | `f52fbb51d7f1c4f3` | tofu | 2026-02-23 | 2. 我们为什么要开始投资? | https://www.jdbinvesting.com/tofu/qMzZD-TOFU | 2030 | 0 | 0 | 0 | 0 | — |
| 799 | `99604639a29fe167` | tofu | 2026-02-23 | 1. 投资第一步：没做好这两点，先别开始投资！ | https://www.jdbinvesting.com/tofu/LT48m-TOFU | 1650 | 0 | 0 | 0 | 0 | — |
| 800 | `2060c10900d530a0` | whisper | 2026-02-23 | 今天市场为什么跌？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-yrLRb-W | 837 | 0 | 0 | 0 | 0 | — |
| 801 | `8fecfc52853feb7b` | tofu | 2026-02-24 | 资金在怕什么黑天鹅？;AI颠覆28年经济完蛋？;英伟达没故事就没投资动力！Anthropic指责中国AI企业盗窃？ | https://www.jdbinvesting.com/tofu/HXfWW-TOFU | 8302 | 7 | 0 | 7 | 0 | timeframe / entry condition / exit or stop ×5; policy trade_case_study ×1; timeframe / entry condition ×1 |
| 802 | `12bd671d10a77c7c` | whisper | 2026-02-24 | AMD股价飙升，2030年要站上600美元？ | https://www.jdbinvesting.com/whisper/AMD/AMD-o7PtC-W | 972 | 0 | 0 | 0 | 0 | — |
| 803 | `f67c3a802c46192e` | whisper | 2026-02-25 | 财报初步观点 - 盈利扭转叙事进一步延后，TEM财报后股价下跌4% | https://www.jdbinvesting.com/whisper/TEM/TEM-tK2Yv-W | 1148 | 0 | 0 | 0 | 0 | — |
| 804 | `aad663612f7e2837` | tofu | 2026-02-25 | 又送股权？这次AMD能涨多久？;Anthropic打消了AI颠覆疑虑？;戴蒙：现在是金融危机序曲！ | https://www.jdbinvesting.com/tofu/18XQz-TOFU | 5316 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 805 | `6ffdf7f32ce6c0a3` | whisper | 2026-02-25 | 双重利好！Coinbase股价暴涨13%！ | https://www.jdbinvesting.com/whisper/COIN/COIN-sueKO-W | 430 | 0 | 0 | 0 | 0 | — |
| 806 | `55d6eb18586c6955` | tofu | 2026-02-25 | META估值上限，下限，以及合理估值；从估值中看懂META股价逻辑！- 2026年2月 | https://www.jdbinvesting.com/tofu/9xjSI-TOFU | 6862 | 0 | 0 | 0 | 0 | — |
| 807 | `3ff3a14d254c3c41` | whisper | 2026-02-25 | 财报初步观点 - 涨不动，还是涨不动！黄仁勋刻意避开增长问题 | https://www.jdbinvesting.com/whisper/NVDA/NVDA-z2Umw-W | 2229 | 0 | 0 | 0 | 0 | — |
| 808 | `0b7f91dbf24a1611` | tofu | 2026-02-26 | 英伟达还能涨起来吗？;甲骨文出现买点？;高盛喊话该抄底大科技了！大摩表示HALO交易席卷全美！ | https://www.jdbinvesting.com/tofu/oK7Gr-TOFU | 7200 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / entry condition ×1 |
| 809 | `1f6619dff3144228` | whisper | 2026-02-26 | 今天为什么再次大跌？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-ZB9CE-W | 623 | 0 | 0 | 0 | 0 | — |
| 810 | `78f127578b1f2da9` | tofu | 2026-02-27 | 英伟达还要滞涨多久？;大科技还能烧多久钱？;韩股真的好便宜！CoreWeave盘后暴跌！ | https://www.jdbinvesting.com/tofu/6qkyW-TOFU | 6282 | 4 | 0 | 4 | 0 | timeframe / entry condition ×2; timeframe / entry condition / exit or stop ×2 |
| 811 | `0f175606b84de189` | whisper | 2026-02-27 | 私募信贷愈演愈烈，银行为何今天崩盘了？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-cI8NB-W | 153 | 0 | 0 | 0 | 0 | — |
| 812 | `adb86b4fd6bb2223` | tofu | 2026-02-28 | 美伊终有一战？;私募风暴席卷银行！;OpenAI路在何方？等权指数基金真那么好？ | https://www.jdbinvesting.com/tofu/9v0yF-TOFU | 9447 | 3 | 0 | 1 | 2 | timeframe / entry condition / exit or stop ×1 |
| 813 | `13b77811d70b6d13` | tofu | 2026-03-01 | 史上最大IPO！SpaceX万亿炸场，你该了解什么？ | https://www.jdbinvesting.com/tofu/sUG35-TOFU | 8059 | 1 | 0 | 0 | 1 | — |
| 814 | `d690d81c6e0f51fb` | tofu | 2026-03-02 | 15. 哪些ETF不能定投？ | https://www.jdbinvesting.com/tofu/FisEZ-TOFU | 4258 | 0 | 0 | 0 | 0 | — |
| 815 | `3e5bcc926d659faa` | tofu | 2026-03-02 | 14. 如何判断一只ETF的好坏 | https://www.jdbinvesting.com/tofu/VhYtb-TOFU | 5607 | 0 | 0 | 0 | 0 | — |
| 816 | `4e83fa18e773ca6f` | tofu | 2026-03-02 | 13. 钱别存银行了！一个给现金带来稳定收益的ETF！ | https://www.jdbinvesting.com/tofu/68ipw-TOFU | 4626 | 0 | 0 | 0 | 0 | — |
| 817 | `b52889a8ea2a1956` | tofu | 2026-03-02 | 12. 新手如何正确运用ETF？ | https://www.jdbinvesting.com/tofu/GLl0P-TOFU | 2276 | 0 | 0 | 0 | 0 | — |
| 818 | `b1b21c56d2465090` | tofu | 2026-03-02 | 11. 散户实现财富质变的最佳方法！ | https://www.jdbinvesting.com/tofu/0AyUZ-TOFU | 21169 | 2 | 0 | 0 | 2 | — |
| 819 | `8c77258852167bf3` | tofu | 2026-03-02 | 10. 如何靠选股跑赢大盘 | https://www.jdbinvesting.com/tofu/Uy9qq-TOFU | 4848 | 0 | 0 | 0 | 0 | — |
| 820 | `868493e4aeaa5643` | tofu | 2026-03-02 | 9. 直接估值法 | https://www.jdbinvesting.com/tofu/Rv52R-TOFU | 1667 | 0 | 0 | 0 | 0 | — |
| 821 | `8389c5eae57f1465` | tofu | 2026-03-02 | 8. 相对估值方法（二）：市销率（PS）与市净率（PB） | https://www.jdbinvesting.com/tofu/9DpI7-TOFU | 3630 | 0 | 0 | 0 | 0 | — |
| 822 | `24ac89e2c79d5599` | tofu | 2026-03-02 | 7. 相对估值法（上） | https://www.jdbinvesting.com/tofu/lckAR-TOFU | 3909 | 0 | 0 | 0 | 0 | — |
| 823 | `89752a842e983462` | tofu | 2026-03-02 | 6. 如何分析公司的财务健康 | https://www.jdbinvesting.com/tofu/sgJGh-TOFU | 4816 | 0 | 0 | 0 | 0 | — |
| 824 | `22745b04f339b2d4` | tofu | 2026-03-02 | 5. 如何快速分析公司的盈利模式 | https://www.jdbinvesting.com/tofu/KpEtL-TOFU | 3507 | 1 | 0 | 0 | 1 | — |
| 825 | `828bf294dde28048` | tofu | 2026-03-02 | 4. 读财报入门 | https://www.jdbinvesting.com/tofu/H1RMg-TOFU | 3437 | 1 | 0 | 1 | 0 | policy trade_case_study ×1 |
| 826 | `6f0511288caa0a98` | tofu | 2026-03-02 | 3. 如何从零开始分析一个行业？ | https://www.jdbinvesting.com/tofu/5fIJt-TOFU | 4024 | 0 | 0 | 0 | 0 | — |
| 827 | `b1f442e1b81046d3` | tofu | 2026-03-02 | 2. 如何从零开始分析一家公司？ | https://www.jdbinvesting.com/tofu/9Iu2N-TOFU | 4909 | 0 | 0 | 0 | 0 | — |
| 828 | `aa4e9fae46cb11f8` | tofu | 2026-03-02 | 1. 新手如何选择第一支股票 | https://www.jdbinvesting.com/tofu/U7HPW-TOFU | 1311 | 1 | 0 | 0 | 1 | — |
| 829 | `061b664db91610e0` | tofu | 2026-03-02 | 为何四年来首次考虑减仓英伟达？股王背后到底隐藏着什么风险？横盘大半年的英伟达，何时才能重启增长？ | https://www.jdbinvesting.com/tofu/bZLsD-TOFU | 7837 | 2 | 0 | 2 | 0 | policy own_position ×1; timeframe / entry condition / exit or stop ×1 |
| 830 | `d777a3857f1da0bf` | whisper | 2026-03-02 | 真战争受益股！PLTR大涨6% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-Lodzv-W | 258 | 0 | 0 | 0 | 0 | — |
| 831 | `5b3630749d14ca2c` | tofu | 2026-03-03 | 大摩：别慌，根本跌不动！;哈特奈特再聊私募信贷！;英伟达新品将力挽狂澜？ | https://www.jdbinvesting.com/tofu/O3uXD-TOFU | 5852 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 832 | `46f825c7695b646f` | tofu | 2026-03-04 | 美元流动性危机？;黄金要大涨了！;黑石也遭信贷影响！美光扛不住了吗？ | https://www.jdbinvesting.com/tofu/0zbXz-TOFU | 5045 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×4; policy trade_case_study ×1; timeframe / entry condition ×1 |
| 833 | `cd72909684e45bee` | whisper | 2026-03-04 | 美伊战争后的市场情绪会否反转？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-JWWpR-W | 582 | 1 | 0 | 0 | 1 | — |
| 834 | `237aaffa6f0e8385` | whisper | 2026-03-04 | 比特币大涨8%，Coinbase大涨16%！发生了什么？ | https://www.jdbinvesting.com/whisper/BTC/BTC-NuYGK-W | 910 | 0 | 0 | 0 | 0 | — |
| 835 | `5f467134f7a6b082` | tofu | 2026-03-05 | PLTR 5+2基本面分析，彻底看懂PLTR投资！ - 2026年2月 | https://www.jdbinvesting.com/tofu/u9Xpd-TOFU | 11548 | 0 | 0 | 0 | 0 | — |
| 836 | `dc009cbc9d309444` | tofu | 2026-03-05 | 特斯拉5+2基本面分析，彻底看懂特斯拉投资！- 2026年2月 | https://www.jdbinvesting.com/tofu/4Wb3y-TOFU | 9963 | 0 | 0 | 0 | 0 | — |
| 837 | `5eebbe5b8f21496c` | tofu | 2026-03-05 | META 5+2基本面分析，彻底看懂Meta投资！ - 2026年2月 | https://www.jdbinvesting.com/tofu/9ZZXW-TOFU | 10052 | 0 | 0 | 0 | 0 | — |
| 838 | `5f8e85ad406a6134` | tofu | 2026-03-05 | MSFT 5+2基本面分析，彻底看懂MSFT投资！ - 2026年2月 | https://www.jdbinvesting.com/tofu/wAp31-TOFU | 9290 | 0 | 0 | 0 | 0 | — |
| 839 | `ea59433839507ad6` | tofu | 2026-03-05 | 小非农数据谜团？;比特币拐点到了？;博通中期无忧！英特尔需求爆表！ | https://www.jdbinvesting.com/tofu/KTfQJ-TOFU | 6540 | 0 | 0 | 0 | 0 | — |
| 840 | `70faaef881412de6` | tofu | 2026-03-06 | 台积电要重塑英伟达？;博通足够确定吗？;微软难道不该买？！Meta被高盛扔进了HALO里？ | https://www.jdbinvesting.com/tofu/zNenI-TOFU | 6132 | 2 | 0 | 2 | 0 | timeframe / entry condition ×2 |
| 841 | `69b42d6039184877` | tofu | 2026-03-07 | 大非农血崩！;油价要上天了！;Marvell原地起飞？ | https://www.jdbinvesting.com/tofu/e9Avf-TOFU | 6848 | 1 | 0 | 0 | 1 | — |
| 842 | `6a35c87cb6ba16ab` | tofu | 2026-03-08 | 1.7万亿！私募信贷危机是如何形成的？机构玩火是否会重蹈08年覆辙？ | https://www.jdbinvesting.com/tofu/GLgIZ-TOFU | 7368 | 0 | 0 | 0 | 0 | — |
| 843 | `1c8be14bb00c4fc8` | tofu | 2026-03-09 | 10. 如何让你的投资永不亏损？华尔街最神秘的投资策略——All Weather Portfolio | https://www.jdbinvesting.com/tofu/X4VNU-TOFU | 6909 | 1 | 0 | 0 | 1 | — |
| 844 | `a640bf12352e6f53` | tofu | 2026-03-09 | 9. “新手千万不要信这句话：风险越高，收益越高” | https://www.jdbinvesting.com/tofu/wA6GB-TOFU | 3863 | 0 | 0 | 0 | 0 | — |
| 845 | `b5996d13405f0045` | tofu | 2026-03-09 | 8.《战胜华尔街》— 彼得林奇 | https://www.jdbinvesting.com/tofu/05D62-TOFU | 11786 | 0 | 0 | 0 | 0 | — |
| 846 | `a2a8a2c7e8ec59a2` | tofu | 2026-03-09 | 7. 市场下跌的时候，你该怎么办？分享三位大师的投资理念 | https://www.jdbinvesting.com/tofu/yriOA-TOFU | 6734 | 0 | 0 | 0 | 0 | — |
| 847 | `bbd97548709dec3e` | tofu | 2026-03-09 | 6. 巴菲特视角下的6个致命误区！股市中最应该避开的投资陷阱都有什么？ | https://www.jdbinvesting.com/tofu/4wLtI-TOFU | 4549 | 2 | 0 | 0 | 2 | — |
| 848 | `4bd93546b734d2a3` | tofu | 2026-03-09 | 5. 新手靠选股，高手靠仓位！什么才是散户最佳的仓位管理方式? | https://www.jdbinvesting.com/tofu/wrcPJ-TOFU | 6554 | 1 | 0 | 0 | 1 | — |
| 849 | `c3dc9f8f550741f6` | tofu | 2026-03-09 | 4. 为什么新手投资就应该学巴菲特？美投君专访30年职业投资人：价值投资如何应用在投资实战中？ | https://www.jdbinvesting.com/tofu/F9GFw-TOFU | 409 | 0 | 0 | 0 | 0 | — |
| 850 | `9ca54ad3f78a8fcc` | tofu | 2026-03-09 | 3. 美投君的投资原则！ | https://www.jdbinvesting.com/tofu/r6Gum-TOFU | 379 | 0 | 0 | 0 | 0 | — |
| 851 | `4f7513d9c9f99097` | tofu | 2026-03-09 | 2. 打造属于你的投资操作系统 | https://www.jdbinvesting.com/tofu/amiry-TOFU | 5676 | 0 | 0 | 0 | 0 | — |
| 852 | `88268ffee7e273d7` | tofu | 2026-03-09 | 1. 讲在第三周课程之前 | https://www.jdbinvesting.com/tofu/ni5bx-TOFU | 636 | 0 | 0 | 0 | 0 | — |
| 853 | `3b6b4d41e5ea8523` | tofu | 2026-03-09 | TSM 5+2基本面分析，彻底看懂台积电投资！ - 2026年3月9日 | https://www.jdbinvesting.com/tofu/ks9FW-TOFU | 8212 | 0 | 0 | 0 | 0 | — |
| 854 | `20f76ab12e882019` | tofu | 2026-03-09 | TSM估值上限，下限，以及合理估值；从估值中看懂台积电股价逻辑！- 2026年3月9日 | https://www.jdbinvesting.com/tofu/m4Pna-TOFU | 6279 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 855 | `89cf7eeb6176336c` | whisper | 2026-03-09 | 伊朗局势动荡，现在是加仓的好时机吗？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-epfas-W | 923 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 856 | `462fb283b042e166` | whisper | 2026-03-09 | Marvell（MRVL）大涨，是何原因？ | https://www.jdbinvesting.com/whisper/MRVL/MRVL-4wW0y-W | 570 | 0 | 0 | 0 | 0 | — |
| 857 | `77dea7084893d60c` | tofu | 2026-03-09 | 地缘政治风险骤升，非农大爆冷，滞胀叙事甚嚣尘上？26年目标点位和布局逻辑需要改变吗？ | https://www.jdbinvesting.com/tofu/YoEDL-TOFU | 7669 | 0 | 0 | 0 | 0 | — |
| 858 | `9ee67746975eb906` | tofu | 2026-03-10 | 战争要结束了吗？70年代的大滞胀要卷土重来？谷歌搜索市场份额不降反涨？ | https://www.jdbinvesting.com/tofu/IFLxW-TOFU | 6870 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×2; policy trade_case_study ×1; timeframe / entry condition ×1 |
| 859 | `3af9d6f98c62d6ec` | tofu | 2026-03-11 | 川普交易十步法！;高盛警告风险将至！;苹果潜力十足！甲骨文困境反转？ | https://www.jdbinvesting.com/tofu/Vr9ny-TOFU | 9342 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; policy trade_case_study ×1 |
| 860 | `fb45cd2b099b9929` | tofu | 2026-03-12 | 通胀顶住压力了！;美联储要大幅降息？;软件股还没开始跌？马斯克誓要颠覆软件！ | https://www.jdbinvesting.com/tofu/0XrbB-TOFU | 6884 | 0 | 0 | 0 | 0 | — |
| 861 | `5b08f10f39e7e139` | whisper | 2026-03-12 | 甲骨文财报后困境反转？股价大涨！ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-9sVwQ-W | 1881 | 1 | 0 | 0 | 1 | — |
| 862 | `35797de870fa24ec` | tofu | 2026-03-13 | 战争还能结束吗？;债市在定价萧条！;防御板块失灵了？Adobe将迎来转机？ | https://www.jdbinvesting.com/tofu/O3sGI-TOFU | 6699 | 1 | 0 | 0 | 1 | — |
| 863 | `74d142dcbb0acd8d` | tofu | 2026-03-14 | 美股拐点可能比你想更近！为什么说中国是在帮美国AI探路？三个新启发，可能改变你对AI投资的判断！ | https://www.jdbinvesting.com/tofu/LLCeU-TOFU | 9517 | 0 | 0 | 0 | 0 | — |
| 864 | `dbe34eb528b7a830` | tofu | 2026-03-14 | GDP惨遭大修！;高盛上调衰退概率！;巴克莱：英伟达被低估太多了！SEC彻底摊牌了？ | https://www.jdbinvesting.com/tofu/j1Djg-TOFU | 10164 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 865 | `285a95ea8e420c17` | tofu | 2026-03-14 | TEM 5+2基本面分析，彻底看懂TEM投资！ - 2026年3月 | https://www.jdbinvesting.com/tofu/vxAHD-TOFU | 8017 | 0 | 0 | 0 | 0 | — |
| 866 | `48e7b12c30d6fcf6` | tofu | 2026-03-14 | TEM估值上限，下限，以及合理估值；从估值中看懂TEM股价逻辑！ - 2026年3月 | https://www.jdbinvesting.com/tofu/Ve1Ph-TOFU | 8684 | 1 | 0 | 0 | 1 | — |
| 867 | `6aecb226323c9fa7` | whisper | 2026-03-16 | 27年之前万亿收入，万众瞩目的GTC大会超预期！ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-qi73Q-W | 1072 | 0 | 0 | 0 | 0 | — |
| 868 | `e374abc4d8fc0fc1` | whisper | 2026-03-16 | 27年之前万亿收入，万众瞩目的GTC大会超预期！ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-PGSkh-W | 1072 | 0 | 0 | 0 | 0 | — |
| 869 | `a6dbc972d26c94f2` | tofu | 2026-03-17 | 一数据揭开谷歌AI的真正实力！最强上涨即将到来？ | https://www.jdbinvesting.com/tofu/4oy9p-TOFU | 9740 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 870 | `4b4afc9000b821f9` | tofu | 2026-03-18 | 市场买点到了吗？;英伟达何时上涨？;存储的顶在哪里？ | https://www.jdbinvesting.com/tofu/LBmAo-TOFU | 6726 | 5 | 0 | 5 | 0 | timeframe / entry condition / exit or stop ×5 |
| 871 | `114f9c49efff9773` | tofu | 2026-03-19 | 鲍威尔今天怎么了？;谷歌Meta要启动了！;美光的终点到了吗？高盛研判调整还没结束！ | https://www.jdbinvesting.com/tofu/P5C5P-TOFU | 8701 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 872 | `ae688ebe54ad9853` | whisper | 2026-03-19 | 阿里巴巴财报不及预期，股价大跌7%！就此见底？ | https://www.jdbinvesting.com/whisper/BABA/BABA-Rf82X-W | 677 | 0 | 0 | 0 | 0 | — |
| 873 | `06ce179c364daefe` | tofu | 2026-03-19 | 英伟达5+2基本面分析，彻底看懂英伟达投资！ - 2026年3月 | https://www.jdbinvesting.com/tofu/5Cm2V-TOFU | 11020 | 0 | 0 | 0 | 0 | — |
| 874 | `f69df33762eb80a0` | tofu | 2026-03-19 | 英伟达估值上限，下限，以及合理估值；从估值中看懂英伟达股价逻辑！—— 2026年3月 | https://www.jdbinvesting.com/tofu/PI8wJ-TOFU | 8005 | 0 | 0 | 0 | 0 | — |
| 875 | `e29880b9b74a772c` | tofu | 2026-03-20 | 战火不断美国难以抽身？;标普跌破200日均线！;黄金这次彻底失效了？大摩警告存储扩张风险！ | https://www.jdbinvesting.com/tofu/CwvB7-TOFU | 7688 | 7 | 0 | 7 | 0 | timeframe / entry condition ×3; timeframe / entry condition / exit or stop ×3; policy trade_case_study ×1 |
| 876 | `d0facd3e366676fd` | whisper | 2026-03-20 | 今天为什么大跌？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-hTxeh-W | 284 | 0 | 0 | 0 | 0 | — |
| 877 | `859d7d46b4424187` | tofu | 2026-03-20 | 一万亿也涨不动！为何对英伟达如此苛刻？市场在质疑英伟达的长期投资价值了！你该怎么办？ | https://www.jdbinvesting.com/tofu/Be0qf-TOFU | 7260 | 0 | 0 | 0 | 0 | — |
| 878 | `00b0244ddaeb85b6` | tofu | 2026-03-21 | 美债出现危机信号！;超威电脑大崩盘！;AI已成必备工具！ | https://www.jdbinvesting.com/tofu/KTyVc-TOFU | 7208 | 5 | 0 | 5 | 0 | timeframe / entry condition / exit or stop ×4; policy trade_case_study ×1 |
| 879 | `0d5f40f88c980961` | tofu | 2026-03-22 | 跌了不敢买？涨了怕追高？这 4 只 ETF，无论何时都可以安心买入！ | https://www.jdbinvesting.com/tofu/gg9ad-TOFU | 6627 | 7 | 0 | 3 | 4 | timeframe / entry condition / exit or stop ×2; asset / entry condition / exit or stop ×1 |
| 880 | `67effdf10d72cdfa` | whisper | 2026-03-23 | 这次是真TACO吗？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-c4MCf-W | 286 | 0 | 0 | 0 | 0 | — |
| 881 | `7957f2bde562eac0` | tofu | 2026-03-24 | 地缘政治风险下，观点发生了什么变化？仅PLTR走出独立行情？26年3月绝对跟踪月度总结 | https://www.jdbinvesting.com/tofu/BizVN-TOFU | 9072 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 882 | `0464d31c94679658` | tofu | 2026-03-24 | TACO？还没到时候！;六十年代大滞胀又来？;高盛最看好的大科技！贝莱德指出对冲AI失业潮的方法！ | https://www.jdbinvesting.com/tofu/pmp9J-TOFU | 9723 | 7 | 0 | 1 | 6 | timeframe / entry condition / exit or stop ×1 |
| 883 | `9064ae1f0bacae14` | tofu | 2026-03-25 | 川普假和谈救美股？;微软在疯抢AI算力？;台积电将放量增长！金价暴跌？花旗看涨！ | https://www.jdbinvesting.com/tofu/iw9aP-TOFU | 7323 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 884 | `9aaa0ddeeaac0591` | tofu | 2026-03-26 | 伊朗拿捏川普！？;加息？全仓押注降息！;谷歌砸崩存储股？Arm下场造芯！？ | https://www.jdbinvesting.com/tofu/yNL12-TOFU | 7043 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 885 | `e193c6cbb725fed3` | tofu | 2026-03-26 | 谷歌5+2基本面分析，彻底看懂谷歌投资！ - 2026年3月 | https://www.jdbinvesting.com/tofu/sak2D-TOFU | 11137 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 886 | `92bcd7aefe02a152` | whisper | 2026-03-26 | 两场官司+AppLovin拖累，Meta大跌近7%！ | https://www.jdbinvesting.com/whisper/META/META-hd302-W | 807 | 0 | 0 | 0 | 0 | — |
| 887 | `9d7718bda3dbc0a1` | tofu | 2026-03-27 | 川普死穴大曝光！;Meta信仰崩了？！;私募信贷大爆雷？！ | https://www.jdbinvesting.com/tofu/KV2Xt-TOFU | 6547 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / exit or stop ×1 |
| 888 | `513ee8758c9e30bc` | tofu | 2026-03-28 | 技术革命下，如何判断AI受益者和被颠覆者？深入分析三大AI绝对受益板块，以及两大会被AI颠覆的板块！ | https://www.jdbinvesting.com/tofu/IsXo9-TOFU | 11611 | 2 | 0 | 0 | 2 | — |
| 889 | `35f0b1613c31835e` | tofu | 2026-03-28 | 熊市要来了！;美银：别急着抄底！;AI变黑客，安全要崩了？ | https://www.jdbinvesting.com/tofu/oYFkR-TOFU | 8402 | 11 | 0 | 4 | 7 | policy trade_case_study ×2; timeframe / entry condition / exit or stop ×2 |
| 890 | `c7bd764bf7e832b9` | tofu | 2026-03-29 | 靠黑天鹅实现财富自由？风险大师塔勒布，教你如何靠风险致富！ | https://www.jdbinvesting.com/tofu/wSn0C-TOFU | 6959 | 0 | 0 | 0 | 0 | — |
| 891 | `e1c9e2ed838cf6c8` | tofu | 2026-03-30 | 专家访谈系列 - 软件板块真正的威胁到底是什么？AI颠覆论真的可信吗？听听业内一线专家的观点吧！ | https://www.jdbinvesting.com/tofu/ZnbdY-TOFU | 4020 | 0 | 0 | 0 | 0 | — |
| 892 | `4aa65c8fb435439d` | tofu | 2026-03-31 | 鲍威尔救市无果！大摩抄底高盛观望？;GEV被错差？新云贵受追捧？;比尔阿克曼手搓K线，房地美房利美起飞！ | https://www.jdbinvesting.com/tofu/L2pIU-TOFU | 9676 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 893 | `d3c15fd5898eefd5` | whisper | 2026-03-31 | 市场为什么大涨？最坏的时刻过去了？ | https://www.jdbinvesting.com/whisper/QQQ/QQQ-zraMR-W | 761 | 2 | 0 | 0 | 2 | — |
| 894 | `0115a3afb4a77af2` | tofu | 2026-04-01 | 【会员专享】战争下的美股，你该怎么办？直播回放链接请看置顶评论 | https://www.jdbinvesting.com/tofu/vdsxV-TOFU | 346 | 0 | 0 | 0 | 0 | — |
| 895 | `55e5e8f05fa0d62b` | tofu | 2026-04-01 | 美股大反弹！信号来了？;巴菲特坐等股灾？;苹果的大机会！黄金砸出了黄金坑！ | https://www.jdbinvesting.com/tofu/h8VlO-TOFU | 7233 | 8 | 0 | 8 | 0 | timeframe / entry condition / exit or stop ×5; timeframe / exit or stop ×2; timeframe / entry condition ×1 |
| 896 | `1e8a358dc7d5ddcf` | whisper | 2026-04-01 | 房地美、房利美逆势暴涨 | https://www.jdbinvesting.com/whisper/FMCC/FMCC-n9E2O-W | 1664 | 1 | 0 | 0 | 1 | — |
| 897 | `5360023aebd52b00` | tofu | 2026-04-02 | 逻辑切换了，开战就抄底！;英特尔信号强烈！;浑水押注AI失业潮？并购活跃度激增暗示着什么？ | https://www.jdbinvesting.com/tofu/P5Ptk-TOFU | 7014 | 5 | 0 | 0 | 5 | — |
| 898 | `b1bf24f6d4c9578c` | whisper | 2026-04-02 | 英特尔买回工厂，股价大涨近9% | https://www.jdbinvesting.com/whisper/INTC/INTC-5Jf8a-W | 913 | 0 | 0 | 0 | 0 | — |
| 899 | `55a1be63cbe72390` | whisper | 2026-04-02 | 交付量又拉胯！特斯拉大跌5% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-3dX61-W | 262 | 0 | 0 | 0 | 0 | — |
| 900 | `0cd3b50219d658dd` | tofu | 2026-04-03 | 美股在提前跑路？;算力荒反噬微软？;存储疯涨还能追？ | https://www.jdbinvesting.com/tofu/POQ8B-TOFU | 8729 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 901 | `00a43680fdfbb52f` | tofu | 2026-04-03 | 【完整版直播】伊朗战争威胁还在继续！美投君自己是如何应对的？又为什么说26年最大的机会在此一役？ | https://www.jdbinvesting.com/tofu/3mdhD-TOFU | 21055 | 6 | 0 | 4 | 2 | policy own_position ×2; timeframe / entry condition / exit or stop ×2 |
| 902 | `f223fd0d7a53d2b2` | tofu | 2026-04-06 | 散户应对风险的最佳方法！美投团队实战经验分享，分析师都踩过什么坑？风险应对理念大公开！ | https://www.jdbinvesting.com/tofu/FLrUk-TOFU | 22000 | 8 | 0 | 1 | 7 | policy own_position ×1 |
| 903 | `c7ca90c9251a6f30` | tofu | 2026-04-07 | 美国明天要大袭击？非农虚假下的真实！;谷歌该抄底了吗？;摩根大通CEO警告：通胀？私募信贷？私募股权！ | https://www.jdbinvesting.com/tofu/DArGQ-TOFU | 10131 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×3; policy trade_case_study ×2; timeframe / entry condition ×1 |
| 904 | `931116c9ba76ac24` | whisper | 2026-04-07 | 今天市场为何剧烈波动？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-b5euE-W | 859 | 0 | 0 | 0 | 0 | — |
| 905 | `d079ac4033cb06d5` | tofu | 2026-04-08 | 战争要结束了？！别买小票了！;瑞银：不会加息！;高盛：该抄底大科技了！ | https://www.jdbinvesting.com/tofu/xR0hX-TOFU | 9206 | 4 | 0 | 0 | 4 | — |
| 906 | `fe3fa1eac7f0e9b7` | whisper | 2026-04-08 | Meta推出新模型，但不是牛油果？反正股价大涨8%了！ | https://www.jdbinvesting.com/whisper/META/META-2YQxI-W | 894 | 0 | 0 | 0 | 0 | — |
| 907 | `389f7536362d3c61` | whisper | 2026-04-08 | 停战+大空头做空+Anthropic新模型三重打击，PLTR大跌6%！ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-X72ry-W | 451 | 0 | 0 | 0 | 0 | — |
| 908 | `27dd45b2bc5c2621` | whisper | 2026-04-08 | 特斯拉单日振幅超6%，一周下跌10%！逻辑发生了改变？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-6CIuz-W | 214 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / exit or stop ×1 |
| 909 | `c539996024621b24` | tofu | 2026-04-09 | Costco 5+2基本面分析，彻底看懂Costco投资！- 2026年4月 | https://www.jdbinvesting.com/tofu/8sTzD-TOFU | 9444 | 0 | 0 | 0 | 0 | — |
| 910 | `9fc8996aeeee44f7` | tofu | 2026-04-09 | 美股启动修复趋势？;Meta要大涨了？;Anthropic砸盘软件！但也开启了AI新篇章！ | https://www.jdbinvesting.com/tofu/xyXDr-TOFU | 8354 | 4 | 0 | 4 | 0 | timeframe / exit or stop ×2; timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 911 | `65dd52aedc2d2794` | whisper | 2026-04-09 | Anthropic引发软件股恐慌，Palantir两天大跌12%！ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-D7yRU-W | 541 | 0 | 0 | 0 | 0 | — |
| 912 | `b6f4f5bba264af9a` | whisper | 2026-04-09 | TEM异动解读 | https://www.jdbinvesting.com/whisper/TEM/TEM-cNSuH-W | 394 | 0 | 0 | 0 | 0 | — |
| 913 | `e53f8dea26ef893e` | tofu | 2026-04-10 | 存储仍一芯难求，但市场开始变谨慎了？现在还可以买入追高吗？AI是怎么彻底改变存储行业的？ | https://www.jdbinvesting.com/tofu/rj8mR-TOFU | 9420 | 1 | 0 | 0 | 1 | — |
| 914 | `83d2b37b2c226424` | tofu | 2026-04-10 | 英特尔将召唤神龙！;花旗押注存储！;软件时代结束了！办公楼暴跌94%！ | https://www.jdbinvesting.com/tofu/5tav7-TOFU | 7018 | 1 | 0 | 0 | 1 | — |
| 915 | `3b34222947caf1dd` | whisper | 2026-04-10 | CRWD大跌，是AI新突破还是市场过度反应？ | https://www.jdbinvesting.com/whisper/CRWD/CRWD-JBfbo-W | 1106 | 0 | 0 | 0 | 0 | — |
| 916 | `e641063181c3f68d` | whisper | 2026-04-10 | Snowflake大跌，市场过度反应？ | https://www.jdbinvesting.com/whisper/SNOW/SNOW-pwhHW-W | 85 | 0 | 0 | 0 | 0 | — |
| 917 | `7f2e46da8ec8ff63` | whisper | 2026-04-10 | 英特尔携手谷歌 | https://www.jdbinvesting.com/whisper/INTC/INTC-o9R45-W | 394 | 0 | 0 | 0 | 0 | — |
| 918 | `3cebc5d710f56964` | tofu | 2026-04-11 | CPI暴涨？你被骗了！;商品要取代股票？;OpenAI要输了？ | https://www.jdbinvesting.com/tofu/GeeC4-TOFU | 7690 | 4 | 0 | 2 | 2 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 919 | `504141b68b00f410` | tofu | 2026-04-11 | 大涨10%！Meta憋大招放出来了！为何说Meta的AI战略变更务实了？（新闻频道截取） | https://www.jdbinvesting.com/tofu/an8Yw-TOFU | 1758 | 0 | 0 | 0 | 0 | — |
| 920 | `55b48bac2f6cf8f8` | whisper | 2026-04-13 | 软件板块情绪大幅改善！TEM大涨7% | https://www.jdbinvesting.com/whisper/TEM/TEM-ac5YB-W | 708 | 2 | 0 | 0 | 2 | — |
| 921 | `0721815292c7d8a9` | tofu | 2026-04-13 | 高盛5+2基本面分析，彻底看懂高盛投资！- 2026年4月 | https://www.jdbinvesting.com/tofu/Oz1bG-TOFU | 9978 | 2 | 0 | 0 | 2 | — |
| 922 | `e6e919fcd78ef451` | tofu | 2026-04-14 | 市场会继续看穿战争噪音吗？;大摩认为AI被远远低估了！;高盛超预期却下跌？这是投资抄底机会吗？ | https://www.jdbinvesting.com/tofu/R7MxY-TOFU | 7750 | 1 | 0 | 0 | 1 | — |
| 923 | `f895fc215f02353b` | whisper | 2026-04-14 | TEM宣布31项研究将于AACR年会展示 | https://www.jdbinvesting.com/whisper/TEM/TEM-wQAnE-W | 342 | 0 | 0 | 0 | 0 | — |
| 924 | `91202af87be9ab05` | tofu | 2026-04-15 | 三大信号催化美股！;摩根大通消灭尾部风险！投行业务超预期活跃！;存储停不下来了？ | https://www.jdbinvesting.com/tofu/zkVUH-TOFU | 7667 | 2 | 0 | 0 | 2 | — |
| 925 | `3a1aa8b6b81fb734` | tofu | 2026-04-15 | 亚马逊5+2基本面分析，彻底看懂亚马逊投资！- 2026年4月 | https://www.jdbinvesting.com/tofu/AvqE3-TOFU | 9713 | 0 | 0 | 0 | 0 | — |
| 926 | `84455b1f804c8626` | whisper | 2026-04-15 | 又发新产品！TEM股价大涨11% | https://www.jdbinvesting.com/whisper/TEM/TEM-M7NV2-W | 562 | 0 | 0 | 0 | 0 | — |
| 927 | `6ef606fa3729440c` | whisper | 2026-04-15 | AI5芯片成功流片，特斯拉大涨7%！ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-Ps2Zg-W | 370 | 0 | 0 | 0 | 0 | — |
| 928 | `d2d5372ec3122a87` | whisper | 2026-04-15 | 战争结束预期+软件股恐慌消退，微软大涨超5%！ | https://www.jdbinvesting.com/whisper/MSFT/MSFT-LJLeD-W | 533 | 0 | 0 | 0 | 0 | — |
| 929 | `d9444f235f1b397b` | tofu | 2026-04-16 | 特斯拉取代英伟达？;真该抄底微软了！;阿斯麦超预期暴跌！给比特币创造分红？ | https://www.jdbinvesting.com/tofu/1OcsO-TOFU | 7197 | 5 | 0 | 5 | 0 | timeframe / entry condition ×3; timeframe / entry condition / exit or stop ×2 |
| 930 | `e51fd9c2a2f0e4d9` | whisper | 2026-04-16 | 财报初步观点 - 台积电指引不够强劲？为何股价还是下跌？ | https://www.jdbinvesting.com/whisper/TSM/TSM-0ze7c-W | 1118 | 0 | 0 | 0 | 0 | — |
| 931 | `23764451478e5e1c` | tofu | 2026-04-16 | 【直播回放】飙涨的光通信板块，现在追高还来得及吗？现在的上涨趋势会持续多久 | https://www.jdbinvesting.com/tofu/tVj1U-TOFU | 389 | 0 | 0 | 0 | 0 | — |
| 932 | `1957aaf7ccbcb475` | tofu | 2026-04-17 | 甲骨文能回前高吗？ ;7000点的对冲策略！;台积电释放卖出信号？Modelo要反弹了？ | https://www.jdbinvesting.com/tofu/XNQGo-TOFU | 8813 | 8 | 0 | 8 | 0 | timeframe / entry condition / exit or stop ×6; timeframe / entry condition ×1; timeframe / exit or stop ×1 |
| 933 | `409cd5335f996c14` | whisper | 2026-04-17 | 多项利好消息助推甲骨文上涨 | https://www.jdbinvesting.com/whisper/ORCL/ORCL-7qvhU-W | 1105 | 1 | 0 | 0 | 1 | — |
| 934 | `4345f9b4a219d4f0` | tofu | 2026-04-17 | AI情绪修复？标普纳指创新高！绝对跟踪哪只股票最值得追？26年4月绝对跟踪月度总结 | https://www.jdbinvesting.com/tofu/1p4Fa-TOFU | 8183 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 935 | `c42e630b92098021` | whisper | 2026-04-17 | 暴雷！Netflix财报后大跌近10%！ | https://www.jdbinvesting.com/whisper/NFLX/NFLX-99FSG-W | 162 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 936 | `ea8ed4dbde250b93` | whisper | 2026-04-17 | 伊朗宣布开放海峡，特斯拉盘中大涨超5%！ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-uJbAi-W | 205 | 0 | 0 | 0 | 0 | — |
| 937 | `983fe46396625660` | tofu | 2026-04-18 | AMD上行空间打开了？;奈飞暴跌后还有机会吗？;标普纳指创历史记录！ | https://www.jdbinvesting.com/tofu/anedD-TOFU | 8778 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; policy trade_case_study ×1 |
| 938 | `5f7189223c1be87f` | whisper | 2026-04-18 | Netflix财报后大跌近10% | https://www.jdbinvesting.com/whisper/NFLX/NFLX-epeRu-W | 1246 | 0 | 0 | 0 | 0 | — |
| 939 | `187ca554f1eb020c` | tofu | 2026-04-19 | 连涨13天！美股还有机会吗？3大利好信号交汇，美股即将迎来爆发？ | https://www.jdbinvesting.com/tofu/OYBBu-TOFU | 6935 | 1 | 0 | 0 | 1 | — |
| 940 | `9fdd0b826abcaf6c` | tofu | 2026-04-20 | 指引还是不如预期？台积电这份财报还差什么？为什么这是管理层送给投资者最后的布局机会？ | https://www.jdbinvesting.com/tofu/23FXb-TOFU | 8199 | 0 | 0 | 0 | 0 | — |
| 941 | `0a36fa222ca54fbd` | tofu | 2026-04-21 | 纳指13连涨是多头陷阱？;SaaS抄底时机到？;买CPU不如买内存！ 谷歌TPU要翻身了？ | https://www.jdbinvesting.com/tofu/Z3FxL-TOFU | 10746 | 9 | 0 | 9 | 0 | timeframe / entry condition / exit or stop ×7; timeframe / entry condition ×2 |
| 942 | `27ffec74a88b40e7` | tofu | 2026-04-22 | 美联储要大动刀了！;AI一停就全完了！;苹果真要掉队了？ | https://www.jdbinvesting.com/tofu/QRZPY-TOFU | 8110 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 943 | `b79b8fea5e3195a8` | tofu | 2026-04-22 | Netflix 5+2基本面分析，彻底看懂Netflix投资！- 2026年4月 | https://www.jdbinvesting.com/tofu/ESsqY-TOFU | 9605 | 0 | 0 | 0 | 0 | — |
| 944 | `ea7521da4e9f1aca` | whisper | 2026-04-22 | 受板块情绪利好，台积电暴涨5.26% | https://www.jdbinvesting.com/whisper/TSM/TSM-GZFXk-W | 131 | 0 | 0 | 0 | 0 | — |
| 945 | `dd134537e0ef7940` | whisper | 2026-04-22 | 财报初步观点 - 资本开支再上升！特斯拉盘后股价下跌1% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-zZwF6-W | 1080 | 0 | 0 | 0 | 0 | — |
| 946 | `df880136288f7304` | tofu | 2026-04-23 | 马斯克还藏着什么？;存储决战三个月！;电力股还能涨30%! | https://www.jdbinvesting.com/tofu/IpBQU-TOFU | 6327 | 1 | 0 | 0 | 1 | — |
| 947 | `34b493c5b446f765` | whisper | 2026-04-23 | 联合健康财报双beat上调展望，曙光真的来了？ | https://www.jdbinvesting.com/whisper/UNH/UNH-x4Shf-W | 372 | 0 | 0 | 0 | 0 | — |
| 948 | `512fb234893efc80` | whisper | 2026-04-23 | TEM股价大跌近8%！情绪又出问题了？ | https://www.jdbinvesting.com/whisper/TEM/TEM-9WonG-W | 431 | 0 | 0 | 0 | 0 | — |
| 949 | `839379b8389ed259` | tofu | 2026-04-23 | TSM 5+2基本面分析，彻底看懂台积电投资！ - 2026年4月 | https://www.jdbinvesting.com/tofu/nHMkN-TOFU | 8527 | 0 | 0 | 0 | 0 | — |
| 950 | `e37b612291040785` | tofu | 2026-04-23 | TSM估值上限，下限，以及合理估值；从估值中看懂台积电股价逻辑！- 2026年4月 | https://www.jdbinvesting.com/tofu/7xcSa-TOFU | 6471 | 0 | 0 | 0 | 0 | — |
| 951 | `fe28645e98ffb531` | whisper | 2026-04-23 | 美投团队下调特斯拉评级，从Strong Buy改到Buy | https://www.jdbinvesting.com/whisper/TSLA/TSLA-BsWIr-W | 114 | 0 | 0 | 0 | 0 | — |
| 952 | `dc6f38cae74b2a01` | whisper | 2026-04-23 | 英特尔大涨23%！困境反转逻辑被验证！？ | https://www.jdbinvesting.com/whisper/INTC/INTC-U8C7E-W | 1446 | 0 | 0 | 0 | 0 | — |
| 953 | `4f002aa7b22e90c3` | tofu | 2026-04-24 | 英特尔将召唤神龙！;微软要大反击了！;摩根大通的小猫腻？ | https://www.jdbinvesting.com/tofu/07V0T-TOFU | 7945 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 954 | `32fb48af140fa247` | whisper | 2026-04-24 | 台积电大涨超5%，台湾放宽基金持仓上限！ | https://www.jdbinvesting.com/whisper/TSM/TSM-p20yX-W | 117 | 0 | 0 | 0 | 0 | — |
| 955 | `a9aa882a90ce6639` | tofu | 2026-04-25 | 我们该进场吗？ | https://www.jdbinvesting.com/tofu/qjheW-TOFU | 6965 | 5 | 0 | 1 | 4 | timeframe / entry condition / exit or stop ×1 |
| 956 | `4b977d3ff9558f28` | tofu | 2026-04-26 | 马斯克又放大招！特斯拉发生3大变动，股价又要跌了？ | https://www.jdbinvesting.com/tofu/g4v8S-TOFU | 7486 | 0 | 0 | 0 | 0 | — |
| 957 | `f7f2bd4a9c3c598b` | whisper | 2026-04-27 | 微软和OpenAI又分手！盘前股价一度下跌4% | https://www.jdbinvesting.com/whisper/MSFT/MSFT-u2hUG-W | 1481 | 0 | 0 | 0 | 0 | — |
| 958 | `378c15d51be5c180` | tofu | 2026-04-27 | 介绍一家兼具确定性、防御性、增长潜力的冷门股！市场越波动，股价居然越受益！全网唯一分析！ | https://www.jdbinvesting.com/tofu/H0Kb2-TOFU | 9117 | 2 | 0 | 0 | 2 | — |
| 959 | `f57b4a8c47cee449` | tofu | 2026-04-28 | 滞胀风暴要来了！;微软在下一盘棋？;AI红利八成还没来！ | https://www.jdbinvesting.com/tofu/snOB8-TOFU | 7803 | 0 | 0 | 0 | 0 | — |
| 960 | `e490ea93360040bc` | tofu | 2026-04-28 | OpenAI爆雷！;四大科技财报前瞻！;市场要来跌一波？Bloom Energy还能投资吗？ | https://www.jdbinvesting.com/tofu/cnl6I-TOFU | 8479 | 8 | 0 | 1 | 7 | policy trade_case_study ×1 |
| 961 | `086af5f39e9a7633` | whisper | 2026-04-29 | Robinhood财报后股价大跌！抄底机会来了？ | https://www.jdbinvesting.com/whisper/HOOD/HOOD-kiTRh-W | 648 | 1 | 0 | 0 | 1 | — |
| 962 | `4890d455bb4251fb` | whisper | 2026-04-29 | Meta财报怎么了？四大科技里最拉的一家！盘后大跌6.5% | https://www.jdbinvesting.com/whisper/META/META-Yzhid-W | 2045 | 0 | 0 | 0 | 0 | — |
| 963 | `c898ec37f7a658bb` | whisper | 2026-04-29 | 财报初步观点 - 1900亿！微软也管不住手了！ | https://www.jdbinvesting.com/whisper/MSFT/MSFT-4jQk7-W | 1958 | 0 | 0 | 0 | 0 | — |
| 964 | `4d1e99063718e509` | whisper | 2026-04-29 | 财报初步观点 - AWS进入确定性增长阶段！为何亚马逊是美投Strong Buy? | https://www.jdbinvesting.com/whisper/AMZN/AMZN-CQVGw-W | 793 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 965 | `e1961832e601c0ce` | whisper | 2026-04-30 | 财报初步分析 - 太炸裂！谷歌云增长63%！盘后大涨7% | https://www.jdbinvesting.com/whisper/GOOG/GOOG-g9RnC-W | 1183 | 0 | 0 | 0 | 0 | — |
| 966 | `61d04f949b2e40c0` | tofu | 2026-04-30 | 特斯拉估值上限，下限，以及合理估值；从估值中看懂特斯拉股价逻辑！——26年4月 | https://www.jdbinvesting.com/tofu/5NnfA-TOFU | 14571 | 0 | 0 | 0 | 0 | — |
| 967 | `cb1276fa7d92f750` | tofu | 2026-04-30 | 美联储要变天了！;Meta还能买吗？;微软AI赚翻了！亚马逊闷声发财？谷歌全面爆发了！ | https://www.jdbinvesting.com/tofu/sh59p-TOFU | 12011 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 968 | `2f6a97c6dfb0d811` | whisper | 2026-04-30 | 市场开始期待财报反转叙事，TEM股价大涨10% | https://www.jdbinvesting.com/whisper/TEM/TEM-sMsoH-W | 146 | 0 | 0 | 0 | 0 | — |
| 969 | `2afc8864120c7b1d` | tofu | 2026-05-01 | 【专家访谈系列】深度采访微软Office团队十多年资深员工！市场对微软被AI颠覆的担忧可信吗？听听一线专家的观点吧！ | https://www.jdbinvesting.com/tofu/QL4CD-TOFU | 16152 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 970 | `b7d003c25e21bfaa` | tofu | 2026-05-01 | 经济繁荣埋了颗雷！;Meta暴跌！这个点还能买？;苹果终于要花钱了？闪迪还能继续买？ | https://www.jdbinvesting.com/tofu/mPxGr-TOFU | 8599 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 971 | `70ea93ad74c7d249` | whisper | 2026-05-01 | 防御属性进一步被验证，CBOE大涨近9%！ | https://www.jdbinvesting.com/whisper/CBOE/CBOE-S9AVG-W | 580 | 0 | 0 | 0 | 0 | — |
| 972 | `e00723f98103cb04` | tofu | 2026-05-02 | 美股又破纪录！;英伟达要让位了？;SaaS末日反转！ | https://www.jdbinvesting.com/tofu/0yDQu-TOFU | 8465 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 973 | `f9f551521e750b54` | tofu | 2026-05-03 | AI产业已秘密转向！趁市场未动，这3大机会抓紧布局！ | https://www.jdbinvesting.com/tofu/lVqCY-TOFU | 6872 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 974 | `59c62865b738d97f` | whisper | 2026-05-04 | PLTR又一份炸裂财报，但盘后又没反应！市场为何总不买账？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-rdXET-W | 732 | 0 | 0 | 0 | 0 | — |
| 975 | `95be2db4aac7c3f9` | tofu | 2026-05-04 | 亮眼财报后还是下跌！市场彻底丧失信心了吗？反弹何时会到来？ | https://www.jdbinvesting.com/tofu/HWUGm-TOFU | 7294 | 0 | 0 | 0 | 0 | — |
| 976 | `3cb46360ba26356a` | tofu | 2026-05-05 | 该买云还是半导体？;伯克希尔在等什么？;PLTR还能涨吗？比特币要正名了？ | https://www.jdbinvesting.com/tofu/Lzym1-TOFU | 7541 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 977 | `f68b216669a371d6` | whisper | 2026-05-05 | 怎么突然崩了？PLTR股价大跌7% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-byZoF-W | 261 | 0 | 0 | 0 | 0 | — |
| 978 | `11b6c2b233aa0ebf` | whisper | 2026-05-05 | 财报初步分析 - Tempus AI表现不如预期，盘后大跌8%！ | https://www.jdbinvesting.com/whisper/TEM/TEM-6g0LF-W | 1340 | 0 | 0 | 0 | 0 | — |
| 979 | `28afc8cb85ad1070` | tofu | 2026-05-05 | 央行就要犯大错了！;英特尔要起飞了！;AMD还能买吗？美光涨不动了？ | https://www.jdbinvesting.com/tofu/Se0KV-TOFU | 6873 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 980 | `4625c073b2a2d006` | whisper | 2026-05-06 | AMD盘后公布财报，涨超15% | https://www.jdbinvesting.com/whisper/AMD/AMD-IpsW4-W | 1253 | 0 | 0 | 0 | 0 | — |
| 981 | `c65791c50680edd0` | whisper | 2026-05-06 | 英特尔重获苹果青睐？ | https://www.jdbinvesting.com/whisper/INTC/INTC-zTPxo-W | 864 | 0 | 0 | 0 | 0 | — |
| 982 | `4a3dd3b25575796d` | whisper | 2026-05-06 | 市值破7000亿！美光还能涨吗？ | https://www.jdbinvesting.com/whisper/MU/MU-tp6yA-W | 1004 | 0 | 0 | 0 | 0 | — |
| 983 | `3c4f30433514ff04` | whisper | 2026-05-06 | AMD财报+康宁大单，英伟达大涨5.5%！为何仍坚定看好英伟达？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-bh2cU-W | 299 | 0 | 0 | 0 | 0 | — |
| 984 | `3d6eeaabc7654b68` | tofu | 2026-05-07 | 高盛：AI该收钱了！;大摩：AI债务危机！;美银：AI年底就熊市！ | https://www.jdbinvesting.com/tofu/tRQlA-TOFU | 8656 | 3 | 0 | 0 | 3 | — |
| 985 | `3807648dfa73308e` | tofu | 2026-05-08 | 存储之后的下一风口是CPU！现在的英特尔还能追吗？一个CEO能改变什么？ | https://www.jdbinvesting.com/tofu/mB0OE-TOFU | 9605 | 1 | 0 | 0 | 1 | — |
| 986 | `11685d661e2f9597` | tofu | 2026-05-08 | 黄金牛市才开始！;AI颠覆软件逻辑变了？;比互联网泡沫还猛！ | https://www.jdbinvesting.com/tofu/PwXj4-TOFU | 6240 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 987 | `61095ef3fca6ae4a` | tofu | 2026-05-09 | 美股就剩AI了？;英特尔要涨破了？;巨头开始备战了！ | https://www.jdbinvesting.com/tofu/PeosK-TOFU | 7791 | 0 | 0 | 0 | 0 | — |
| 988 | `2094f39394ac4535` | tofu | 2026-05-10 | 三大风险齐聚！美股狂热即将终结？ | https://www.jdbinvesting.com/tofu/kU2Y2-TOFU | 7030 | 4 | 0 | 1 | 3 | policy own_position ×1 |
| 989 | `65161da69f3fda20` | tofu | 2026-05-11 | 谷歌估值上限，下限，以及合理估值；从估值中看懂谷歌股价逻辑！——26年5月 | https://www.jdbinvesting.com/tofu/phR5E-TOFU | 6443 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 990 | `1a9eaeac9f68c4b1` | whisper | 2026-05-11 | 马斯克随川普访华，大利好将至？特斯拉4天上涨13%！ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-4oLdO-W | 164 | 0 | 0 | 0 | 0 | — |
| 991 | `7c39bbf6ecca65c3` | tofu | 2026-05-11 | 剧本重演！亮眼财报后股价仍大跌！AI大模型要抢PLTR的饭碗了？详述Palantir下半年三大风险！ | https://www.jdbinvesting.com/tofu/Leq6M-TOFU | 6394 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 992 | `d21f5454c3dd2534` | tofu | 2026-05-11 | 川普即将访华！;半导体泡沫要破！;光模块要凉？ | https://www.jdbinvesting.com/tofu/lM8aH-TOFU | 6637 | 4 | 0 | 0 | 4 | — |
| 993 | `0acefefbf37b920c` | whisper | 2026-05-12 | TEM大跌5%，发生什么了？ | https://www.jdbinvesting.com/whisper/TEM/TEM-KrFWS-W | 325 | 0 | 0 | 0 | 0 | — |
| 994 | `98c703963cc11a25` | tofu | 2026-05-12 | 通胀创两年新高！;甲骨文又跳水了！;算力期货要来了！ | https://www.jdbinvesting.com/tofu/cvxs5-TOFU | 4712 | 1 | 0 | 0 | 1 | — |
| 995 | `645868619950e0c1` | whisper | 2026-05-13 | PLTR又大跌，小甜甜变牛夫人？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-fLt2U-W | 82 | 0 | 0 | 0 | 0 | — |
| 996 | `170ae7707e0aa7b5` | tofu | 2026-05-14 | 标普还能涨到9400！;通胀根本没消停！;颠覆AI的还是AI！ | https://www.jdbinvesting.com/tofu/0Rl9A-TOFU | 6984 | 7 | 0 | 7 | 0 | timeframe / entry condition / exit or stop ×6; policy trade_case_study ×1 |
| 997 | `ae82ec49663f9448` | whisper | 2026-05-14 | 黄仁勋中国行，市场终于看到英伟达了！过去7天暴涨20%！ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-5eZMK-W | 483 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 998 | `5ffe5da7934c82c9` | tofu | 2026-05-15 | 英特尔5+2基本面分析，彻底看懂英特尔投资！ - 2026年5月 | https://www.jdbinvesting.com/tofu/fCTwR-TOFU | 10611 | 1 | 0 | 0 | 1 | — |
| 999 | `a93532df0d1e368a` | tofu | 2026-05-15 | 甲骨文5+2基本面分析，彻底看懂甲骨文投资！ - 2026年5月 | https://www.jdbinvesting.com/tofu/9Tn9y-TOFU | 14454 | 4 | 0 | 0 | 4 | — |
| 1000 | `0320bd880d38c8ae` | tofu | 2026-05-15 | 川普持仓大公开！;亚马逊冲三万亿！;半导体和软件选谁？AI芯片新王登基？ | https://www.jdbinvesting.com/tofu/VzOYT-TOFU | 8284 | 7 | 0 | 7 | 0 | timeframe / entry condition / exit or stop ×4; timeframe / entry condition ×2; timeframe ×1 |
| 1001 | `65e95015084ea631` | whisper | 2026-05-15 | 美投团队上调谷歌评级，从Buy改到Strong Buy | https://www.jdbinvesting.com/whisper/GOOG/GOOG-TzPoY-W | 312 | 0 | 0 | 0 | 0 | — |
| 1002 | `9f8e6cb6fdd4199a` | whisper | 2026-05-15 | 市场终于意识到通胀风险了，要上对冲吗？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-MJIS7-W | 212 | 0 | 0 | 0 | 0 | — |
| 1003 | `c2a1296074f7daf0` | whisper | 2026-05-15 | 市场担心半导体板块过热！英特尔大跌6.10% | https://www.jdbinvesting.com/whisper/INTC/INTC-hBs6v-W | 100 | 0 | 0 | 0 | 0 | — |
| 1004 | `e94210b1565b8d40` | tofu | 2026-05-16 | 利率风暴要来了！;存储还能再涨？;阿克曼押注微软！伯克希尔大变天！ | https://www.jdbinvesting.com/tofu/pIqdw-TOFU | 9220 | 8 | 0 | 8 | 0 | timeframe / entry condition / exit or stop ×5; timeframe / entry condition ×2; policy trade_case_study ×1 |
| 1005 | `c08af79aee4233f3` | tofu | 2026-05-18 | 00年互联网泡沫，半导体都发生了什么？悲剧重演？历史已给出答案！ | https://www.jdbinvesting.com/tofu/mNHjC-TOFU | 7689 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 1006 | `d4d51937b904fc9a` | tofu | 2026-05-19 | 债市在拨乱反正？;高盛推迟降息时间！;亚马逊被大幅低估！ | https://www.jdbinvesting.com/tofu/toSKt-TOFU | 7472 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1007 | `c341dc60f8011b1c` | tofu | 2026-05-20 | 财报季后，一些股票基本面已经悄悄发生变化！绝对跟踪里哪只股票最可能被低估？谁的短期不确定性又最高？26年5月绝对跟踪月度总结 | https://www.jdbinvesting.com/tofu/VzzUD-TOFU | 8351 | 1 | 0 | 0 | 1 | — |
| 1008 | `d729ab85aa09cd0a` | tofu | 2026-05-20 | 股市要回调了？;英伟达的第二曲线？;存储重估成共识！谷歌月活赶上来了！ | https://www.jdbinvesting.com/tofu/J5lFQ-TOFU | 10631 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / entry condition ×2; timeframe / exit or stop ×1 |
| 1009 | `6ee3bc5f2c6d2a1b` | whisper | 2026-05-20 | 高盛发生了什么? | https://www.jdbinvesting.com/whisper/GS/GS-1LNvL-W | 555 | 0 | 0 | 0 | 0 | — |
| 1010 | `2b777f4605cebc0a` | whisper | 2026-05-20 | 英特尔异动 | https://www.jdbinvesting.com/whisper/INTC/INTC-HoTzE-W | 376 | 0 | 0 | 0 | 0 | — |
| 1011 | `611229d1dc1ca596` | tofu | 2026-05-21 | 美联储要变鹰了！;芯片还能冲吗？;英伟达失速了？AI全链条都锁死！ | https://www.jdbinvesting.com/tofu/CoNzT-TOFU | 8421 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1012 | `f39c5ff45c6a5e37` | tofu | 2026-05-21 | (美投新闻截取) 谷歌AI大会释放关键信号：生态入口，才是AI战争的胜负手 | https://www.jdbinvesting.com/tofu/SGiqr-TOFU | 2760 | 0 | 0 | 0 | 0 | — |
| 1013 | `fc83f14555560fd2` | whisper | 2026-05-21 | 财报初步分析 - 英伟达没更新指引，但给了第二增长曲线！ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-eHsqD-W | 1687 | 0 | 0 | 0 | 0 | — |
| 1014 | `7bb4b85988ea49d1` | tofu | 2026-05-21 | Meta估值上限，下限，以及合理估值；从估值中看懂Meta股价逻辑！——26年5月 | https://www.jdbinvesting.com/tofu/VHNSS-TOFU | 6782 | 0 | 0 | 0 | 0 | — |
| 1015 | `05bd946a9ade2154` | tofu | 2026-05-22 | 微软芯片有客户了！;英伟达再涨30%！;沃尔玛崩了！该给AI买保险了？ | https://www.jdbinvesting.com/tofu/T8qPL-TOFU | 6559 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1016 | `fd0652a8fbf1d9a3` | whisper | 2026-05-22 | 沃尔玛财报后为何大跌？ | https://www.jdbinvesting.com/whisper/WMT/WMT-BLBBm-W | 894 | 0 | 0 | 0 | 0 | — |
| 1017 | `f267d8dcde2a4e2f` | tofu | 2026-05-23 | 特斯拉5+2基本面分析，彻底看懂特斯拉投资！ - 2026年5月 | https://www.jdbinvesting.com/tofu/HxfWN-TOFU | 10276 | 0 | 0 | 0 | 0 | — |
| 1018 | `3581f5783bc88255` | tofu | 2026-05-23 | PLTR估值上限，下限，以及合理估值；从估值中看懂PLTR股价逻辑！——26年5月 | https://www.jdbinvesting.com/tofu/H4540-TOFU | 8546 | 0 | 0 | 0 | 0 | — |
| 1019 | `0fddd8b0aab71c78` | tofu | 2026-05-23 | 加息已成最大风险！;IPO将成牛市终点？;英伟达数据又闹乌龙？ | https://www.jdbinvesting.com/tofu/Lyzjb-TOFU | 8760 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; policy own_position ×1 |
| 1020 | `b49b7a4c7fcb014e` | tofu | 2026-05-24 | SpaceX 招股说明书特别节目 上篇 「控制」 | https://www.jdbinvesting.com/tofu/8uGzO-TOFU | 7135 | 1 | 0 | 0 | 1 | — |
| 1021 | `843afeb06046088a` | tofu | 2026-05-24 | SpaceX 招股说明书特别节目 下篇 「梦想」 | https://www.jdbinvesting.com/tofu/x21nw-TOFU | 9468 | 2 | 0 | 0 | 2 | — |
| 1022 | `bb3d906d7ba0be88` | tofu | 2026-05-25 | 新手篇【课后作业】 | https://www.jdbinvesting.com/tofu/UK7SM-TOFU | 321 | 0 | 0 | 0 | 0 | — |
| 1023 | `0de39bdfdb086a08` | tofu | 2026-05-25 | 9. 为上班族量身定制的投资规划方法论 | https://www.jdbinvesting.com/tofu/qLsWD-TOFU | 4124 | 0 | 0 | 0 | 0 | — |
| 1024 | `d33194f82cd1747b` | tofu | 2026-05-25 | 8. 新手应该了解的税收优惠账户 | https://www.jdbinvesting.com/tofu/mKvty-TOFU | 3746 | 0 | 0 | 0 | 0 | — |
| 1025 | `a884fb429834b92d` | tofu | 2026-05-25 | 7. 如何认识并管理风险？ | https://www.jdbinvesting.com/tofu/Hn1Up-TOFU | 2575 | 0 | 0 | 0 | 0 | — |
| 1026 | `16a1e7f88b9e9d77` | tofu | 2026-05-25 | 6. 股票的分类 | https://www.jdbinvesting.com/tofu/GDBlf-TOFU | 2972 | 0 | 0 | 0 | 0 | — |
| 1027 | `2b3cf825d2659fd5` | tofu | 2026-05-25 | 5. 买股票到底是买什么？ | https://www.jdbinvesting.com/tofu/KT6Iq-TOFU | 1691 | 0 | 0 | 0 | 0 | — |
| 1028 | `688a040ac51af5e5` | tofu | 2026-05-25 | 4. 长期投资和短期投机 | https://www.jdbinvesting.com/tofu/DtAqE-TOFU | 1797 | 0 | 0 | 0 | 0 | — |
| 1029 | `44707aceb7c8d920` | tofu | 2026-05-25 | 3. 为什么美股最适合新手投资？ | https://www.jdbinvesting.com/tofu/Ew9NI-TOFU | 1241 | 0 | 0 | 0 | 0 | — |
| 1030 | `a5f3e3c5d706b09d` | tofu | 2026-05-25 | 2. 我们为什么要开始投资？ | https://www.jdbinvesting.com/tofu/g91Hm-TOFU | 2030 | 0 | 0 | 0 | 0 | — |
| 1031 | `28efe7e36a5da8a6` | tofu | 2026-05-25 | 1. 没做好这两点，先别开始投资！ | https://www.jdbinvesting.com/tofu/AWWFo-TOFU | 1650 | 0 | 0 | 0 | 0 | — |
| 1032 | `e4069806eb52b86e` | tofu | 2026-05-25 | 欢迎加入！这两周你会获得什么？ | https://www.jdbinvesting.com/tofu/lICYd-TOFU | 1585 | 0 | 0 | 0 | 0 | — |
| 1033 | `7d1ba2ba5a8ebdcc` | tofu | 2026-05-25 | 分析篇【课后作业】 | https://www.jdbinvesting.com/tofu/L3TO1-TOFU | 321 | 0 | 0 | 0 | 0 | — |
| 1034 | `bed22b29b94bb7fd` | tofu | 2026-05-25 | 15. 钱别存银行了！一个给现金带来稳定收益的ETF！ | https://www.jdbinvesting.com/tofu/Rn39K-TOFU | 4626 | 0 | 0 | 0 | 0 | — |
| 1035 | `a80a25e5aa7eaf38` | tofu | 2026-05-25 | 14. 定投ETF：新手必看的选择逻辑 | https://www.jdbinvesting.com/tofu/t5wEi-TOFU | 4258 | 0 | 0 | 0 | 0 | — |
| 1036 | `0ddfc8d42b76dacf` | tofu | 2026-05-25 | 13. 新手怎么判断一只ETF好不好？ | https://www.jdbinvesting.com/tofu/ae28y-TOFU | 5607 | 0 | 0 | 0 | 0 | — |
| 1037 | `5fc4a80e6324ff16` | tofu | 2026-05-25 | 12. 新手如何正确运用ETF | https://www.jdbinvesting.com/tofu/9stA5-TOFU | 2283 | 0 | 0 | 0 | 0 | — |
| 1038 | `33335c9a4f00eb19` | tofu | 2026-05-25 | 11. 如何靠选股跑赢大盘 | https://www.jdbinvesting.com/tofu/r20TR-TOFU | 4848 | 0 | 0 | 0 | 0 | — |
| 1039 | `d92f956625a24c21` | tofu | 2026-05-25 | 10. 直接估值法 | https://www.jdbinvesting.com/tofu/XvQSq-TOFU | 1667 | 0 | 0 | 0 | 0 | — |
| 1040 | `51c1cfbb443b6d45` | tofu | 2026-05-25 | 9. 相对估值方法（二）：市销率（PS）与市净率（PB） | https://www.jdbinvesting.com/tofu/I8aok-TOFU | 3630 | 0 | 0 | 0 | 0 | — |
| 1041 | `76029fbd4beeeed8` | tofu | 2026-05-25 | 8. 相对估值方法（一）：市盈率（PE） | https://www.jdbinvesting.com/tofu/6xpD7-TOFU | 4042 | 0 | 0 | 0 | 0 | — |
| 1042 | `ffd53730e0108471` | tofu | 2026-05-25 | 7. 如何快速读懂一家公司的财报 | https://www.jdbinvesting.com/tofu/iYRcJ-TOFU | 3351 | 0 | 0 | 0 | 0 | — |
| 1043 | `4a243e197e817897` | tofu | 2026-05-25 | 6. 如何分析公司的财务健康 | https://www.jdbinvesting.com/tofu/RStCE-TOFU | 4816 | 0 | 0 | 0 | 0 | — |
| 1044 | `01138cffb518ac8c` | tofu | 2026-05-25 | 5. 如何分析公司的盈利模式 | https://www.jdbinvesting.com/tofu/LZWI9-TOFU | 3106 | 0 | 0 | 0 | 0 | — |
| 1045 | `bf7c6a1a61880f33` | tofu | 2026-05-25 | 4. 如何从零开始分析一个行业？ | https://www.jdbinvesting.com/tofu/o8bx2-TOFU | 4024 | 0 | 0 | 0 | 0 | — |
| 1046 | `8d7bc7f124b1c464` | tofu | 2026-05-25 | 3. 如何从零开始分析一家公司 | https://www.jdbinvesting.com/tofu/N2Z9L-TOFU | 4560 | 0 | 0 | 0 | 0 | — |
| 1047 | `49a372cf2afae9ec` | tofu | 2026-05-25 | 2. 选股框架入门 | https://www.jdbinvesting.com/tofu/HNhF6-TOFU | 1303 | 0 | 0 | 0 | 0 | — |
| 1048 | `1c80f107e7fa06a1` | tofu | 2026-05-25 | 1. 新手如何选择第一支股票 | https://www.jdbinvesting.com/tofu/tak2k-TOFU | 1564 | 0 | 0 | 0 | 0 | — |
| 1049 | `19cbd08a5a7b0d39` | tofu | 2026-05-25 | 开始选股之前，你需要先建立一套分析框架 | https://www.jdbinvesting.com/tofu/Nbuqb-TOFU | 672 | 0 | 0 | 0 | 0 | — |
| 1050 | `bb4f8fc4b8948e09` | tofu | 2026-05-26 | 三大增长催化剂集体释放！股价增长空间即将被打开？现在还要相信英伟达吗？ | https://www.jdbinvesting.com/tofu/iiCki-TOFU | 8543 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1051 | `e948789ad1a2b692` | tofu | 2026-05-27 | 我们该离场吗？ | https://www.jdbinvesting.com/tofu/cdreF-TOFU | 6301 | 11 | 0 | 4 | 7 | timeframe / entry condition / exit or stop ×3; policy trade_case_study ×1 |
| 1052 | `b7f687cb56df8710` | tofu | 2026-05-28 | 美股要疯涨了！;美光还能涨三倍？;8000点一步之遥！Snowflake暴涨30%！ | https://www.jdbinvesting.com/tofu/BiOW6-TOFU | 7849 | 10 | 0 | 10 | 0 | timeframe / entry condition ×4; timeframe / entry condition / exit or stop ×4; policy trade_case_study ×1; timeframe / exit or stop ×1 |
| 1053 | `98a8ca2b9b3f12de` | whisper | 2026-05-28 | Snowflake财报：盘后大涨37%！ | https://www.jdbinvesting.com/whisper/SNOW/SNOW-BDibf-W | 797 | 0 | 0 | 0 | 0 | — |
| 1054 | `20adf967ac7524d6` | tofu | 2026-05-28 | 为什么说高通的上涨才刚刚开始？深度介绍这家极具争议的芯片股！ | https://www.jdbinvesting.com/tofu/fUm8q-TOFU | 8950 | 1 | 0 | 0 | 1 | — |
| 1055 | `147aa8f3e8e1c436` | whisper | 2026-05-28 | 久违了！TEM 大涨超过 8%，发生了什么？ | https://www.jdbinvesting.com/whisper/TEM/TEM-975Bv-W | 735 | 0 | 0 | 0 | 0 | — |
| 1056 | `b90140f593a93c80` | whisper | 2026-05-28 | 甲骨文大涨6.8%，股价重新站上200美元！ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-or7pv-W | 127 | 0 | 0 | 0 | 0 | — |
| 1057 | `6892552469b83570` | whisper | 2026-05-28 | PLTR大涨7%，发生了什么？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-12Y7T-W | 747 | 0 | 0 | 0 | 0 | — |
| 1058 | `1250fff3e7726db0` | tofu | 2026-05-28 | 微软估值上限，下限，以及合理估值；从估值中看懂微软股价逻辑！——26年5月 | https://www.jdbinvesting.com/tofu/DfAY2-TOFU | 8000 | 0 | 0 | 0 | 0 | — |
| 1059 | `05f21c42c7f24253` | whisper | 2026-05-28 | Costco财报，稳如老狗 | https://www.jdbinvesting.com/whisper/COST/COST-aJh1f-W | 1070 | 0 | 0 | 0 | 0 | — |
| 1060 | `bc0dc31c72848b8c` | tofu | 2026-05-28 | 通胀要降温了？;AI的未来在成本！;Costco稳如老牛！黄金牛市已结束？ | https://www.jdbinvesting.com/tofu/Ii6bT-TOFU | 8044 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1; timeframe / exit or stop ×1 |
| 1061 | `38dc001ff86c4433` | whisper | 2026-05-29 | PLTR，被川普点名之后还没涨的漏网之鱼 | https://www.jdbinvesting.com/whisper/PLTR/PLTR-vsomf-W | 690 | 0 | 0 | 0 | 0 | — |
| 1062 | `2fe71ec050908902` | whisper | 2026-05-29 | ORCL，一步步收复失地？ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-e7si2-W | 765 | 1 | 0 | 1 | 0 | timeframe / exit or stop ×1 |
| 1063 | `40ca5b157fb4b65d` | whisper | 2026-05-29 | Costco财报后股价大跌4%，消费股都完了？ | https://www.jdbinvesting.com/whisper/COST/COST-e0fkX-W | 292 | 1 | 0 | 0 | 1 | — |
| 1064 | `5c72ec1793084419` | tofu | 2026-05-29 | CPU强势翻盘！行业仍被低估？真正的机会出在哪里？\| 直播录像 | https://www.jdbinvesting.com/tofu/N2igQ-TOFU | 371 | 0 | 0 | 0 | 0 | — |
| 1065 | `548b468956c220ed` | tofu | 2026-05-30 | 软件股要爆发了！;贝莱德收紧股票！;川普交易稳赚不赔？税在吃掉大块的利润！ | https://www.jdbinvesting.com/tofu/gDgXU-TOFU | 7094 | 3 | 0 | 2 | 1 | policy own_position ×1; timeframe / entry condition / exit or stop ×1 |
| 1066 | `b16115d0152203d9` | tofu | 2026-05-30 | Palantir 5+2基本面分析，彻底看懂Palantir投资！ - 2026年5月 | https://www.jdbinvesting.com/tofu/2HdV5-TOFU | 11435 | 0 | 0 | 0 | 0 | — |
| 1067 | `ccaca1526b2266ab` | tofu | 2026-05-30 | 微软5+2基本面分析，彻底看懂微软投资！ - 2026年5月 | https://www.jdbinvesting.com/tofu/yel9O-TOFU | 9945 | 0 | 0 | 0 | 0 | — |
| 1068 | `2da851e887ce61cb` | tofu | 2026-05-31 | AI是威胁？还是机遇？软件股多点开花预示什么？哪些公司能率先迎来爆发？ | https://www.jdbinvesting.com/tofu/m9wuz-TOFU | 7852 | 0 | 0 | 0 | 0 | — |
| 1069 | `b8542c2fdd9149f4` | tofu | 2026-06-01 | 理念篇【课后作业】 | https://www.jdbinvesting.com/tofu/rqtxI-TOFU | 99 | 0 | 0 | 0 | 0 | — |
| 1070 | `6b5f2a098ea33619` | tofu | 2026-06-01 | 5. 巴菲特指出高手也会犯的错误！ | https://www.jdbinvesting.com/tofu/h5YKx-TOFU | 4590 | 0 | 0 | 0 | 0 | — |
| 1071 | `7985e93189ff9346` | tofu | 2026-06-01 | 4. 为什么新手投资就应该学巴菲特？美投君专访30年职业投资人：价值投资如何应用在投资实战中？ | https://www.jdbinvesting.com/tofu/vm621-TOFU | 403 | 0 | 0 | 0 | 0 | — |
| 1072 | `e3e71c4f51118a3a` | tofu | 2026-06-01 | 3. 彼得林奇的选股智慧 | https://www.jdbinvesting.com/tofu/nD16H-TOFU | 11482 | 0 | 0 | 0 | 0 | — |
| 1073 | `3a26346132911369` | tofu | 2026-06-01 | 2. 美投君的投资原则！ | https://www.jdbinvesting.com/tofu/XY2KP-TOFU | 333 | 0 | 0 | 0 | 0 | — |
| 1074 | `c05a888646efbe59` | tofu | 2026-06-01 | 1. 打造属于你的投资操作系统 | https://www.jdbinvesting.com/tofu/1Ye0v-TOFU | 5433 | 0 | 0 | 0 | 0 | — |
| 1075 | `3f831285c2cc835d` | tofu | 2026-06-01 | 前言：比方法更重要的，是你的投资理念！ | https://www.jdbinvesting.com/tofu/CTeTC-TOFU | 556 | 0 | 0 | 0 | 0 | — |
| 1076 | `55e9162e6e5aa435` | tofu | 2026-06-01 | 6. 如何让你的投资永不亏损？ | https://www.jdbinvesting.com/tofu/KfqLn-TOFU | 6414 | 0 | 0 | 0 | 0 | — |
| 1077 | `475a0a6d29e10394` | tofu | 2026-06-01 | 5. 学习投资大师在危机中的神操作 | https://www.jdbinvesting.com/tofu/1QstB-TOFU | 6377 | 0 | 0 | 0 | 0 | — |
| 1078 | `93173c73cbbc6bf0` | tofu | 2026-06-01 | 4. 圆桌讨论：如何管理你的投资组合风险 | https://www.jdbinvesting.com/tofu/k1Qlr-TOFU | 23023 | 0 | 0 | 0 | 0 | — |
| 1079 | `ac75e16f2a0ad2bd` | tofu | 2026-06-01 | 3. 什么才是散户最佳的仓位管理方式 | https://www.jdbinvesting.com/tofu/xg5Ye-TOFU | 6494 | 0 | 0 | 0 | 0 | — |
| 1080 | `efc0391477bfbd4e` | tofu | 2026-06-01 | 2. 新手千万不要信这句话：风险越高，收益越高 | https://www.jdbinvesting.com/tofu/O9Sqs-TOFU | 3863 | 0 | 0 | 0 | 0 | — |
| 1081 | `c420ff78100fbc02` | tofu | 2026-06-01 | 1. 圆桌讨论：为什么你必须深度分析公司？ | https://www.jdbinvesting.com/tofu/yAhjn-TOFU | 20311 | 0 | 0 | 0 | 0 | — |
| 1082 | `278b41d5840b33e9` | tofu | 2026-06-01 | 前言：长期投资必备技能——风险管理 | https://www.jdbinvesting.com/tofu/3Lc5z-TOFU | 688 | 0 | 0 | 0 | 0 | — |
| 1083 | `5e31d26fd67d6448` | whisper | 2026-06-01 | Tempus AI 大涨5.8%，继续回血 | https://www.jdbinvesting.com/whisper/TEM/TEM-CINkn-W | 683 | 0 | 0 | 0 | 0 | — |
| 1084 | `f5fac4c9fec24884` | whisper | 2026-06-01 | 英伟达高调抢占AI PC市场，Rubin投产确认，股价大涨6% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-A2rwr-W | 236 | 0 | 0 | 0 | 0 | — |
| 1085 | `6d6f0cee74b2504b` | whisper | 2026-06-01 | Oracle，云大厂里的beta宠儿 | https://www.jdbinvesting.com/whisper/ORCL/ORCL-jklLD-W | 184 | 0 | 0 | 0 | 0 | — |
| 1086 | `dc416e363ec284e8` | whisper | 2026-06-01 | 没有利好就等于利空？Meta跟随大科技回调下跌5.07%！ | https://www.jdbinvesting.com/whisper/META/META-ckkwB-W | 158 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1087 | `4b7725be324c64d2` | whisper | 2026-06-01 | 台积电股价再创历史新高，现在怎么看？ | https://www.jdbinvesting.com/whisper/TSM/TSM-Ha108-W | 425 | 0 | 0 | 0 | 0 | — |
| 1088 | `6b8783009fd9802d` | tofu | 2026-06-02 | Netflix下一个机会发生在哪？为何说Netflix还有巨大潜力仍未释放？体育直播和广告业务全剖析！ | https://www.jdbinvesting.com/tofu/F25fB-TOFU | 8615 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1089 | `23f80c039e2b4ac3` | tofu | 2026-06-02 | 苹果才是赢家？;甲骨文还要涨！;美股没人买保险？ | https://www.jdbinvesting.com/tofu/WRVk8-TOFU | 8043 | 5 | 0 | 5 | 0 | timeframe / entry condition / exit or stop ×5 |
| 1090 | `79360fdeff48b478` | whisper | 2026-06-02 | TEM 下跌5.6%，无事发生，跟随软件大涨大跌 | https://www.jdbinvesting.com/whisper/TEM/TEM-87wp0-W | 772 | 1 | 0 | 0 | 1 | — |
| 1091 | `2f7dfdc4bb758e53` | whisper | 2026-06-02 | 跟随软件板块调整，PLTR 下跌5% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-50GBx-W | 648 | 0 | 0 | 0 | 0 | — |
| 1092 | `eb576b045a4f04e0` | whisper | 2026-06-02 | 美投团队上调英伟达目标价至$300 | https://www.jdbinvesting.com/whisper/NVDA/NVDA-p8Jqr-W | 127 | 0 | 0 | 0 | 0 | — |
| 1093 | `3f1f8fbb4cdd0bf8` | tofu | 2026-06-03 | 谷歌800亿融资的阴谋！;两位大师共识的机会？;网络安全就是安全！ | https://www.jdbinvesting.com/tofu/w4hEV-TOFU | 5770 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 1094 | `847557988e85b6fe` | whisper | 2026-06-03 | 甲骨文下跌5.8%？休息，休息一下 | https://www.jdbinvesting.com/whisper/ORCL/ORCL-IJHEK-W | 787 | 1 | 0 | 1 | 0 | timeframe / exit or stop ×1 |
| 1095 | `b9b0a332e1679b6a` | whisper | 2026-06-03 | 博通财报后大跌12%！半导体板块会歇一歇？ | https://www.jdbinvesting.com/whisper/avgo/avgo-Q8bvO-W | 837 | 0 | 0 | 0 | 0 | — |
| 1096 | `05c9d958bf88653b` | tofu | 2026-06-04 | 美股要来黑色星期一？;AI的钱白花了吗？;博通暴跌12%！大摩上调美光目标价！ | https://www.jdbinvesting.com/tofu/3Vlan-TOFU | 5977 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×2; policy trade_case_study ×1; timeframe / entry condition ×1 |
| 1097 | `faf8cd9251d5b252` | whisper | 2026-06-04 | TEM上涨超过10%，数字病理学开源联盟正式成立 | https://www.jdbinvesting.com/whisper/TEM/TEM-vxoBV-W | 325 | 0 | 0 | 0 | 0 | — |
| 1098 | `d9a762f20cfe383e` | tofu | 2026-06-04 | 英伟达估值上限，下限，以及合理估值；从估值中看懂英伟达股价逻辑！——26年6月 | https://www.jdbinvesting.com/tofu/WHMzs-TOFU | 6786 | 0 | 0 | 0 | 0 | — |
| 1099 | `585b0b12d135d42a` | tofu | 2026-06-04 | 英伟达5+2基本面分析，彻底看懂英伟达投资！ - 2026年6月 | https://www.jdbinvesting.com/tofu/IioNg-TOFU | 10464 | 0 | 0 | 0 | 0 | — |
| 1100 | `7819e08d9d0cdffc` | tofu | 2026-06-05 | 半导体该买保险了？;再投微软十年！;苹果WWDC前瞻！私募的春天到了？ | https://www.jdbinvesting.com/tofu/D0JxB-TOFU | 8803 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×4 |
| 1101 | `b1976eedeb60e838` | whisper | 2026-06-05 | Meta也要股权融资了！消息后股价进一步下跌！ | https://www.jdbinvesting.com/whisper/META/META-xu7nc-W | 435 | 0 | 0 | 0 | 0 | — |
| 1102 | `90770ad992c42675` | tofu | 2026-06-06 | 美股变天了？;SpaceX IPO前夕各方看法; 为何大模型现在才看成本？ | https://www.jdbinvesting.com/tofu/TqZrm-TOFU | 7449 | 5 | 0 | 1 | 4 | policy own_position ×1 |
| 1103 | `4b335bec2adbd355` | tofu | 2026-06-06 | SNOW 5+2基本面分析，彻底看懂SNOW投资！ - 2026年6月 | https://www.jdbinvesting.com/tofu/cAQC9-TOFU | 11898 | 0 | 0 | 0 | 0 | — |
| 1104 | `6f7198528df25b60` | tofu | 2026-06-08 | 美股涨到头了？这3类股票不要碰！还有1类反而出大机会？ | https://www.jdbinvesting.com/tofu/29DN7-TOFU | 7499 | 3 | 0 | 1 | 2 | policy own_position ×1 |
| 1105 | `4c736e377776dbd1` | whisper | 2026-06-08 | 继苹果之后，又拿下谷歌！英特尔大涨13%！ | https://www.jdbinvesting.com/whisper/INTC/INTC-RVOxl-W | 179 | 0 | 0 | 0 | 0 | — |
| 1106 | `6ce6f07d6e186df2` | tofu | 2026-06-09 | 微软真正的AI布局是什么？为什么说投资微软必须要关注CoPilot？横盘了一年的微软，真的还值得投资吗？ | https://www.jdbinvesting.com/tofu/4IiN1-TOFU | 10673 | 0 | 0 | 0 | 0 | — |
| 1107 | `8076b2d06ed17506` | tofu | 2026-06-09 | 半导体回调结束了？;美股盈利要降速？;Semi-Analysis被打脸！市场错判了苹果！ | https://www.jdbinvesting.com/tofu/xWumG-TOFU | 8063 | 5 | 0 | 5 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / entry condition ×2 |
| 1108 | `62e6210759fd99d3` | whisper | 2026-06-09 | 今天为什么又大跌？市场在害怕什么？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-osCul-W | 407 | 0 | 0 | 0 | 0 | — |
| 1109 | `2f241f441b670500` | tofu | 2026-06-10 | 这波反弹能信吗？;谁在替美联储加息？;加息反而利好科技股！CoreWeave高管清仓抛售？ | https://www.jdbinvesting.com/tofu/etseD-TOFU | 6934 | 3 | 0 | 1 | 2 | timeframe / entry condition / exit or stop ×1 |
| 1110 | `6d443aba82967d26` | whisper | 2026-06-10 | 甲骨文财报盘后跌超10% | https://www.jdbinvesting.com/whisper/ORCL/ORCL-CY1AF-W | 1060 | 1 | 0 | 0 | 1 | — |
| 1111 | `8236247e5f780346` | tofu | 2026-06-11 | 通胀该松口气了？;AI质疑卷土重来！;甲骨文盘后大跌10%！五大云不太乐观？ | https://www.jdbinvesting.com/tofu/1w6mi-TOFU | 6995 | 1 | 0 | 0 | 1 | — |
| 1112 | `58d24f8544eee252` | whisper | 2026-06-11 | 美银上调英特尔评级为“买入” | https://www.jdbinvesting.com/whisper/INTC/INTC-ylBqs-W | 486 | 0 | 0 | 0 | 0 | — |
| 1113 | `8950f8498681bd6c` | tofu | 2026-06-12 | 微软、亚马逊、谷歌，三大云公司该买哪个？整个行业被大幅低估！机会将出在哪里？ | https://www.jdbinvesting.com/tofu/Bd6TX-TOFU | 8454 | 0 | 0 | 0 | 0 | — |
| 1114 | `d4ec523c162f978d` | tofu | 2026-06-12 | 川普TACO市场买账？;AI开启价格战！;最贵新股SpaceX！黄金神话破灭！ | https://www.jdbinvesting.com/tofu/FAGXG-TOFU | 7918 | 5 | 0 | 5 | 0 | timeframe / entry condition ×2; policy own_position ×1; timeframe / entry condition / exit or stop ×1; timeframe / exit or stop ×1 |
| 1115 | `717ee0f69c25c50b` | tofu | 2026-06-13 | 战争结束美股起飞？;微软掌控数据红线！;明年AI开支被低估？SpaceX大受追捧！ | https://www.jdbinvesting.com/tofu/pgTOQ-TOFU | 8338 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 1116 | `c181bb4420d6a87d` | tofu | 2026-06-14 | 高手是如何在牛市中赚钱的？1招让你告别踏空，还无惧下跌！最大化好眼光的收益！ | https://www.jdbinvesting.com/tofu/Wapyd-TOFU | 7345 | 6 | 0 | 2 | 4 | policy trade_case_study ×2 |
| 1117 | `cff1bad4414de487` | tofu | 2026-06-16 | 警报解除美股冲8000！;高盛不看好大科技？;大摩发现其他机会！沃什首秀会有惊喜！ | https://www.jdbinvesting.com/tofu/ReR15-TOFU | 6955 | 6 | 0 | 0 | 6 | — |
| 1118 | `174901f69839a989` | tofu | 2026-06-16 | 黄仁勋背书称Marvell是“下一家万亿公司“，还有4倍收益潜力！？大涨30%过后，还要追高吗？深度剖析Marvell的机会和风险！ | https://www.jdbinvesting.com/tofu/Tkafn-TOFU | 9030 | 1 | 0 | 0 | 1 | — |
| 1119 | `585594908bde0483` | whisper | 2026-06-16 | 供需平衡出现裂缝？英特尔受板块牵连大跌7% | https://www.jdbinvesting.com/whisper/INTC/INTC-bD2US-W | 112 | 0 | 0 | 0 | 0 | — |
| 1120 | `f1ad48d792a89673` | whisper | 2026-06-16 | GS：一步步兑现预期 | https://www.jdbinvesting.com/whisper/GS/GS-LQHfl-W | 176 | 0 | 0 | 0 | 0 | — |
| 1121 | `5acf8585bd2444ff` | tofu | 2026-06-17 | 苹果5+2基本面分析，彻底看懂AAPL投资！ - 2026年6月 | https://www.jdbinvesting.com/tofu/wTGja-TOFU | 10324 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1122 | `eb20c7cfbcdea675` | tofu | 2026-06-17 | SpaceX涨爆了！;美股杠杆要崩！;AMD收购引热议？AI成本将被解决！ | https://www.jdbinvesting.com/tofu/3JDD5-TOFU | 6646 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / exit or stop ×1 |
| 1123 | `7efa0d598edcddf3` | whisper | 2026-06-17 | CBOE自高点已下跌30%，会是个抄底机会吗？ | https://www.jdbinvesting.com/whisper/CBOE/CBOE-BKRkL-W | 1070 | 0 | 0 | 0 | 0 | — |
| 1124 | `8e4ef9fa382fc398` | whisper | 2026-06-17 | SpaceX上市 + 情绪修复，高盛接连5个交易日上涨 | https://www.jdbinvesting.com/whisper/GS/GS-GZpew-W | 576 | 1 | 0 | 1 | 0 | policy trade_case_study ×1 |
| 1125 | `8311670b146d5734` | whisper | 2026-06-17 | 沃什比想象中更鹰派！短期市场风险提升！ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-SsH82-W | 1735 | 0 | 0 | 0 | 0 | — |
| 1126 | `0cbd3fc9eb041831` | tofu | 2026-06-18 | 美联储超预期放鹰！;微软开始降成本！;美国楼市反弹了！ | https://www.jdbinvesting.com/tofu/bjfLL-TOFU | 6579 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1127 | `766166aee8c9e1a3` | whisper | 2026-06-18 | META最害怕的宏观风险来了？股价下跌超5%！ | https://www.jdbinvesting.com/whisper/Meta/Meta-Ky0Ld-W | 111 | 0 | 0 | 0 | 0 | — |
| 1128 | `d51b348c1f4d1819` | whisper | 2026-06-18 | 又发生了什么？英特尔早盘大涨7%！ | https://www.jdbinvesting.com/whisper/INTC/INTC-QCNr0-W | 86 | 0 | 0 | 0 | 0 | — |
| 1129 | `498dbc3f142c7bd8` | tofu | 2026-06-19 | 因AI而生的新行业！Coreweave，Nebius，IREN，谁最具投资价值？买入前，一大风险你必须要了解！ | https://www.jdbinvesting.com/tofu/b7Pgu-TOFU | 9763 | 2 | 0 | 0 | 2 | — |
| 1130 | `91b2b87b0e9cf043` | tofu | 2026-06-19 | 全球金融环境正在收紧！;AI教父不信AI？;英特尔暴涨闹乌龙？半导体要被迫减仓！ | https://www.jdbinvesting.com/tofu/nIYy2-TOFU | 4869 | 4 | 0 | 0 | 4 | — |
| 1131 | `b6429be08d3c833a` | tofu | 2026-06-20 | 我们该切换吗？（大师心灵鸡汤第三期） | https://www.jdbinvesting.com/tofu/qDyp0-TOFU | 5450 | 7 | 0 | 2 | 5 | policy own_position ×1; timeframe / entry condition / exit or stop ×1 |
| 1132 | `d1e1a9517d692c6b` | tofu | 2026-06-21 | AI商业发展，暗藏4大前瞻趋势！提前埋伏这些机会，押注下一轮AI暴涨？ | https://www.jdbinvesting.com/tofu/ETKpE-TOFU | 7311 | 0 | 0 | 0 | 0 | — |
| 1133 | `84416b41df3f7a1a` | whisper | 2026-06-22 | PLTR又大跌？到底怎么回事！ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-AIGLr-W | 325 | 0 | 0 | 0 | 0 | — |
| 1134 | `e33d9c1b8a328aa8` | whisper | 2026-06-22 | TEM大跌6%，发生了什么？ | https://www.jdbinvesting.com/whisper/TEM/TEM-ingDE-W | 166 | 0 | 0 | 0 | 0 | — |
| 1135 | `c2a7c9fd4e506a82` | whisper | 2026-06-22 | Netflix大跌6%，竞争格局继续恶化？ | https://www.jdbinvesting.com/whisper/NFLX/NFLX-9tHET-W | 608 | 0 | 0 | 0 | 0 | — |
| 1136 | `8dadb4ebc3e655ab` | tofu | 2026-06-22 | 绝对跟踪的股票持续疲软！逻辑都发生了什么变化？该抄底了吗？ | https://www.jdbinvesting.com/tofu/3iYte-TOFU | 7342 | 3 | 0 | 0 | 3 | — |
| 1137 | `12102c5ce41d126a` | tofu | 2026-06-23 | 不用怕加息！;SpaceX抄底了！;Anthropic自建数据中心？美光改变存储格局！微软谷歌围攻模型公司！黑色火柴盒新经济 | https://www.jdbinvesting.com/tofu/d7U7k-TOFU | 8185 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×4; timeframe / entry condition ×1; timeframe / exit or stop ×1 |
| 1138 | `b68c7165407da05d` | whisper | 2026-06-23 | 人才流失 + 行业牵连，谷歌罕见大跌5% | https://www.jdbinvesting.com/whisper/GOOG/GOOG-XDXg3-W | 385 | 0 | 0 | 0 | 0 | — |
| 1139 | `452779b920a55597` | whisper | 2026-06-23 | FSD又出意外？特斯拉股价大跌5% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-PgLRj-W | 218 | 0 | 0 | 0 | 0 | — |
| 1140 | `8af5227fc99285ed` | whisper | 2026-06-23 | 台积电股价大跌6%！风险正在积累？ | https://www.jdbinvesting.com/whisper/TSM/TSM-5mtvr-W | 732 | 0 | 0 | 0 | 0 | — |
| 1141 | `e978ff7eef9990c9` | whisper | 2026-06-23 | 今天为什么半导体大跌？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-5y4Lx-W | 356 | 0 | 0 | 0 | 0 | — |
| 1142 | `c034a69674d49d50` | whisper | 2026-06-23 | ORCL，债务的惩罚 | https://www.jdbinvesting.com/whisper/ORCL/ORCL-byAzv-W | 342 | 0 | 0 | 0 | 0 | — |
| 1143 | `1bb680360987496f` | tofu | 2026-06-24 | 小作文引发黑色星期二？;大科技出现预警！;房地产复苏信号持续！ | https://www.jdbinvesting.com/tofu/PrwsZ-TOFU | 4661 | 1 | 0 | 0 | 1 | — |
| 1144 | `4761bfea84771d58` | whisper | 2026-06-24 | TEM大涨超7%，无事发生 | https://www.jdbinvesting.com/whisper/TEM/TEM-k2DUU-W | 104 | 0 | 0 | 0 | 0 | — |
| 1145 | `8f36ce693f3d8c65` | whisper | 2026-06-24 | 又一份炸裂财报！美光盘后大涨14%！美投团队怎么看？ | https://www.jdbinvesting.com/whisper/MU/MU-4NeJF-W | 753 | 0 | 0 | 0 | 0 | — |
| 1146 | `68853bdc79bda1e5` | tofu | 2026-06-25 | 美光粉碎噪音！;ASIC份额超GPU！;黄金神话破灭！谷歌进入道指魔咒？ | https://www.jdbinvesting.com/tofu/9dPFh-TOFU | 5953 | 0 | 0 | 0 | 0 | — |
| 1147 | `cb7bc1f3ff4738b6` | whisper | 2026-06-25 | TempusAI再次大涨5%，发生了什么？ | https://www.jdbinvesting.com/whisper/TEM/TEM-ayGaI-W | 426 | 0 | 0 | 0 | 0 | — |
| 1148 | `6513bc95755c01ad` | whisper | 2026-06-25 | 面对存储成本上涨，苹果提高产品价格，股价大跌6.1% | https://www.jdbinvesting.com/whisper/AAPL/AAPL-f1HMY-W | 467 | 0 | 0 | 0 | 0 | — |
| 1149 | `724457dcbaa640fb` | whisper | 2026-06-25 | PLTR股价大跌5%，彻底被市场抛弃？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-3TN1Q-W | 173 | 0 | 0 | 0 | 0 | — |
| 1150 | `b711fe08802b4c84` | tofu | 2026-06-25 | 云大厂何时反弹？;苹果年度最大跌幅！ | https://www.jdbinvesting.com/tofu/OUH2L-TOFU | 2538 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1151 | `2cc8070a7d723256` | whisper | 2026-06-26 | 美投团队下调英伟达评级，从Strong Buy下调到Buy | https://www.jdbinvesting.com/whisper/NVDA/NVDA-msPBk-W | 855 | 0 | 0 | 0 | 0 | — |
| 1152 | `10ed43e7d8beb1fd` | whisper | 2026-06-26 | 美投团队集中调整云相关公司目标价 | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-C7tYd-W | 185 | 0 | 0 | 0 | 0 | — |
| 1153 | `7d2849aab8373e36` | whisper | 2026-06-26 | SaaS板块反弹，Snowflake大涨10%！ | https://www.jdbinvesting.com/whisper/SNOW/SNOW-aRARI-W | 870 | 0 | 0 | 0 | 0 | — |
| 1154 | `6997797a0491fd65` | tofu | 2026-06-27 | 5月PCE看到了机会！;OpenAI引起连锁反应？;苹果自作自受！准备退休的最优解是？ | https://www.jdbinvesting.com/tofu/MhPYj-TOFU | 7624 | 0 | 0 | 0 | 0 | — |
| 1155 | `b9cee81e9580d3ed` | tofu | 2026-06-27 | 【直播回放】关于AI的投资思考 + 回应质疑 | https://www.jdbinvesting.com/tofu/MTvkE-TOFU | 353 | 0 | 0 | 0 | 0 | — |
| 1156 | `0ecc0a7f12b33473` | whisper | 2026-06-29 | Tesla大涨超过7%，大摩上调二季度销量预期 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-QAHXs-W | 248 | 0 | 0 | 0 | 0 | — |
| 1157 | `a2feebbfbf862945` | tofu | 2026-06-29 | 是怎样一份财报，彻底扭转了市场的看法？大涨35%过后的Snowflake，还能追吗？ | https://www.jdbinvesting.com/tofu/ChYve-TOFU | 7909 | 1 | 0 | 0 | 1 | — |
| 1158 | `09b2ca725c73005f` | tofu | 2026-06-29 | AI循环投资的必经路径是？;小盘股阶段性看涨！;韩国巨额投资加速周期拐点？远程办公的最大bug是？ | https://www.jdbinvesting.com/tofu/Irb94-TOFU | 8208 | 0 | 0 | 0 | 0 | — |
| 1159 | `844e54ea52a7a652` | whisper | 2026-06-30 | 分析师轮番上调目标价，Intel 大涨超 6%！ | https://www.jdbinvesting.com/whisper/INTC/INTC-mAMr5-W | 206 | 2 | 0 | 2 | 0 | timeframe / entry condition ×2 |
| 1160 | `0780c6d7c089fdb7` | tofu | 2026-06-30 | WWDC再让市场失望！苹果AI还有救吗？其实苹果在下一盘更大的棋！ | https://www.jdbinvesting.com/tofu/xdgrA-TOFU | 6986 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1161 | `d2f67aa570ec39ea` | tofu | 2026-07-01 | 下半年美股布局！;闪迪暴涨目标3000？！;云大厂急招FDE何意味？副业改变人生！ | https://www.jdbinvesting.com/tofu/usZwy-TOFU | 8067 | 3 | 0 | 1 | 2 | timeframe / entry condition ×1 |
| 1162 | `bf025c49e433e629` | whisper | 2026-07-01 | 软件板块集体飙升！PLTR大涨9% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-2rQI8-W | 182 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1163 | `ed7a235b5ccc0c51` | whisper | 2026-07-01 | Meta大涨，半导体大跌，市场逻辑变了？ | https://www.jdbinvesting.com/whisper/META/META-lmgM4-W | 350 | 0 | 0 | 0 | 0 | — |
| 1164 | `bde5cdcaa0189b60` | tofu | 2026-07-02 | Meta要放缓资本开支？;沃什罕见释放政策信号！ | https://www.jdbinvesting.com/tofu/gVeID-TOFU | 6299 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1165 | `06f7dea36e93f270` | whisper | 2026-07-02 | 备货量上调？苹果股价过去五天上涨超10% | https://www.jdbinvesting.com/whisper/AAPL/AAPL-C3spj-W | 365 | 0 | 0 | 0 | 0 | — |
| 1166 | `6018c4b8adc50568` | whisper | 2026-07-02 | Sell the news，特斯拉股价大跌8%！ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-dzsHK-W | 160 | 0 | 0 | 0 | 0 | — |
| 1167 | `7fcb2f68da15d50a` | whisper | 2026-07-02 | Netflix涨幅超过5%，无事发生 | https://www.jdbinvesting.com/whisper/NFLX/NFLX-LHxH4-W | 791 | 1 | 0 | 1 | 0 | timeframe / exit or stop ×1 |
| 1168 | `dc68095295c45f22` | tofu | 2026-07-03 | 非农就业爆雷？Meta引发热议！苹果继续大涨！特斯拉遭抛售！ | https://www.jdbinvesting.com/tofu/SIbOK-TOFU | 6533 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1169 | `7205667a2225687e` | tofu | 2026-07-03 | SpaceX 5+2基本面分析，彻底看懂SpaceX投资！ - 2026年7月 | https://www.jdbinvesting.com/tofu/a5Toi-TOFU | 6921 | 1 | 0 | 0 | 1 | — |
| 1170 | `21c926682395a5d2` | tofu | 2026-07-05 | 涨的要跌？跌的要涨？下半年2大短期风险，1大致富机会，你必须了解！ | https://www.jdbinvesting.com/tofu/RbsSS-TOFU | 8309 | 2 | 0 | 0 | 2 | — |
| 1171 | `7a933bbbcf396908` | whisper | 2026-07-06 | 特斯拉股价大涨超过6%，新车型北美上市 & Robotaxi在迈阿密上线 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-UoNPy-W | 250 | 0 | 0 | 0 | 0 | — |
| 1172 | `7b0a48bae6cf02f9` | tofu | 2026-07-06 | HOOD 5+2基本面分析，彻底看懂HOOD投资！ - 2026年7月 | https://www.jdbinvesting.com/tofu/Mi4pV-TOFU | 6622 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1173 | `9e102bc9e72fcf4d` | tofu | 2026-07-06 | 下半年不止是AI了！这几大板块或许能给出惊喜！我做了哪些具体布局？ | https://www.jdbinvesting.com/tofu/qXrY3-TOFU | 6153 | 1 | 0 | 0 | 1 | — |
| 1174 | `588f32185fc23a11` | tofu | 2026-07-07 | 英伟达又被小作文搞？;苹果博通大合作！;买QQQ不买SpaceX！ | https://www.jdbinvesting.com/tofu/gpByk-TOFU | 4239 | 1 | 0 | 1 | 0 | timeframe / exit or stop ×1 |
| 1175 | `f981f3092db64dfd` | whisper | 2026-07-07 | 英特尔异动点评 | https://www.jdbinvesting.com/whisper/INTC/INTC-FKs2t-W | 121 | 0 | 0 | 0 | 0 | — |
| 1176 | `253740a6f09f438e` | tofu | 2026-07-08 | 该转向了！买云！;微软的小计谋？;SpaceX看到300？！ | https://www.jdbinvesting.com/tofu/D3jt0-TOFU | 7296 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1177 | `9ffdae32dbd2710b` | tofu | 2026-07-08 | (美投新闻截取) 静默期结束，投行纷纷发布SpaceX首次覆盖报告，目标价300美元？ | https://www.jdbinvesting.com/tofu/ddSio-TOFU | 2982 | 1 | 0 | 0 | 1 | — |
| 1178 | `70ce7ec72a83e09b` | whisper | 2026-07-08 | TEM跌幅超过5%，短期涨幅较大后的回调 | https://www.jdbinvesting.com/whisper/TEM/TEM-gk2tP-W | 770 | 2 | 0 | 0 | 2 | — |
| 1179 | `7d7823def4abb6b6` | tofu | 2026-07-09 | 美联储怕AI通胀？;海力士还是美光？;Anthropic有600亿ARR！比特币现买入信号！ | https://www.jdbinvesting.com/tofu/4OOfE-TOFU | 7690 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / entry condition ×1 |
| 1180 | `4d286fe888c259b5` | whisper | 2026-07-09 | 6月销售数据低于预期，Costco股价大跌超过4% | https://www.jdbinvesting.com/whisper/COST/COST-6LUEa-W | 186 | 0 | 0 | 0 | 0 | — |
| 1181 | `db583d07cfab6210` | tofu | 2026-07-09 | 第二增长曲线已经找到了！为何说Robinhood是世界杯受益股？现在正是买入的时机！ | https://www.jdbinvesting.com/tofu/R3H3b-TOFU | 6054 | 0 | 0 | 0 | 0 | — |
| 1182 | `d5c4f39ab569aeb9` | tofu | 2026-07-09 | Meta缺不缺算力？;英伟达被错杀了？;星巴克重创微软？手机能装大模型！ | https://www.jdbinvesting.com/tofu/OeUPQ-TOFU | 6476 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1183 | `9ab70d89d31959f3` | whisper | 2026-07-10 | SemiAnalysis报告力挺AI转型，Meta大涨超5%！ | https://www.jdbinvesting.com/whisper/META/META-OOkAj-W | 533 | 0 | 0 | 0 | 0 | — |
| 1184 | `10edac75d0edcceb` | tofu | 2026-07-11 | 海力士首日大涨！;Meta完全逆转！谷歌被机构看空？;Reddit成稀缺资产？年轻人就不买房？ | https://www.jdbinvesting.com/tofu/2VM5p-TOFU | 9197 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1185 | `11b4c90a1a10488f` | tofu | 2026-07-12 | AI竟与100年前电力革命如此相似？90%的人都看错方向，历史已指明最大商机！ | https://www.jdbinvesting.com/tofu/AOrbZ-TOFU | 8851 | 1 | 0 | 0 | 1 | — |
| 1186 | `3579898284a98df0` | tofu | 2026-07-13 | 逆势狂涨170%！这家迷你云凭什么跑赢全行业？一家押注AI原生公司的“共生陪伴股” | https://www.jdbinvesting.com/tofu/b76bm-TOFU | 6451 | 1 | 0 | 0 | 1 | — |
| 1187 | `10930248e0707211` | whisper | 2026-07-13 | ORCL，被加息和定向加息双重狙击 | https://www.jdbinvesting.com/whisper/ORCL/ORCL-IZtGg-W | 269 | 0 | 0 | 0 | 0 | — |
| 1188 | `aff7db56b9b95b1f` | tofu | 2026-07-13 | 明天就吃TACO！聪明钱在偷偷加仓？;设备股要翻身了？;马斯克又来拱火？ | https://www.jdbinvesting.com/tofu/XZLOJ-TOFU | 6833 | 5 | 0 | 0 | 5 | — |
| 1189 | `f70fc068512630d2` | whisper | 2026-07-14 | 高盛炸裂业绩，股价大涨9%！ | https://www.jdbinvesting.com/whisper/GS/GS-z0c2p-W | 1609 | 0 | 0 | 0 | 0 | — |
| 1190 | `00eff366f8c8aa57` | tofu | 2026-07-15 | CPI大降温！沃什不买账？;高盛财报炸裂！是时候了吗？;摩根大通数据显示，美国经济超级强劲！IBM出现危机！软件股GG！ | https://www.jdbinvesting.com/tofu/9jjyh-TOFU | 7094 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1191 | `5f27bc15ab8b18b3` | tofu | 2026-07-15 | 阿斯麦引发恐慌？;苹果创历史新高！;SpaceX破发，买入！ | https://www.jdbinvesting.com/tofu/6gETp-TOFU | 5377 | 8 | 0 | 8 | 0 | timeframe / entry condition / exit or stop ×5; timeframe / entry condition ×3 |
| 1192 | `4863dcea8abb43e0` | whisper | 2026-07-16 | 市场看错了！？Robinhood的下跌逻辑有问题！ | https://www.jdbinvesting.com/whisper/HOOD/HOOD-exyMX-W | 310 | 0 | 0 | 0 | 0 | — |
| 1193 | `d94f535148a31d07` | whisper | 2026-07-16 | 英特尔距离高点已经跌超30%！跌出机会了？ | https://www.jdbinvesting.com/whisper/INTC/INTC-OZIc5-W | 623 | 1 | 0 | 0 | 1 | — |
| 1194 | `98ec965024c89c23` | whisper | 2026-07-16 | 【财报解读】平平无奇的财报？那是因为你没看懂台积电的哲学！ | https://www.jdbinvesting.com/whisper/TSM/TSM-0HVff-W | 1768 | 0 | 0 | 0 | 0 | — |
| 1195 | `e91880d94aeede43` | whisper | 2026-07-16 | 【财报解读】Netflix财报全方位不及预期！抄底机会还是说要止损了？ | https://www.jdbinvesting.com/whisper/NFLX/NFLX-HcLN4-W | 1069 | 0 | 0 | 0 | 0 | — |
| 1196 | `7e2ca755787a9e04` | whisper | 2026-07-16 | Gemini 3.5 Pro，又又又被延迟发布了！谷歌真有掉队风险？ | https://www.jdbinvesting.com/whisper/GOOG/GOOG-PvMvM-W | 1215 | 0 | 0 | 0 | 0 | — |
| 1197 | `41cfa807aa6fa34d` | whisper | 2026-07-17 | ORCL，祸不单行 | https://www.jdbinvesting.com/whisper/ORCL/ORCL-o7Xve-W | 190 | 0 | 0 | 0 | 0 | — |
| 1198 | `950d266aa5943df6` | tofu | 2026-07-17 | 台积电释放了什么信息？;你的组合根本没有分散风险？;跌麻了跌麻了，该听巴菲特讲课了！糟糕！我的谷歌要崩！奈飞这给的什么东西？！ | https://www.jdbinvesting.com/tofu/HLbLk-TOFU | 10462 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1199 | `1bbca08e2faac66d` | whisper | 2026-07-17 | SPCX，中止，不是终止，也不是终值 | https://www.jdbinvesting.com/whisper/SPCX/SPCX-2nt1z-W | 345 | 0 | 0 | 0 | 0 | — |
| 1200 | `a67ef16f84bb5dbf` | tofu | 2026-07-17 | 美投君直播 - 下半年投资前瞻！及个人投资理念分享！ | https://www.jdbinvesting.com/tofu/4NxnB-TOFU | 367 | 0 | 0 | 0 | 0 | — |
| 1201 | `8a7694b355966621` | tofu | 2026-07-18 | 美股AI逻辑出问题！;韩国双雄要让利了？;SpaceX机会出现！川普在下一盘大棋？ | https://www.jdbinvesting.com/tofu/vgQ3S-TOFU | 7385 | 2 | 0 | 0 | 2 | — |
| 1202 | `e4792a464be3333c` | tofu | 2026-07-19 | 加息是否会引发美股大跌？AI投资会不会转向？下半年最大风险，你该如何应对？ | https://www.jdbinvesting.com/tofu/tGqAV-TOFU | 7065 | 0 | 0 | 0 | 0 | — |
| 1203 | `dd769d628ebf8b7f` | whisper | 2026-07-20 | 又一单收购？ TEM大跌逾9%！为何这笔收购如此不受待见？ | https://www.jdbinvesting.com/whisper/TEM/TEM-TjoDS-W | 1003 | 0 | 0 | 0 | 0 | — |
| 1204 | `bf801303a1111349` | tofu | 2026-07-20 | 消费板块已经利空出尽？介绍一只有潜力触底反弹的高端消费股！ | https://www.jdbinvesting.com/tofu/T7apQ-TOFU | 6353 | 1 | 0 | 0 | 1 | — |
| 1205 | `ece91c14284a93d2` | tofu | 2026-07-20 | 逃顶信号惊现！存储该大抄底？ | https://www.jdbinvesting.com/tofu/VAf0e-TOFU | 4452 | 3 | 0 | 0 | 3 | — |
| 1206 | `4c518c6f12d1de5f` | whisper | 2026-07-21 | 美投团队下调高盛评级，从Buy下调到Hold | https://www.jdbinvesting.com/whisper/GS/GS-jMtj4-W | 513 | 0 | 0 | 0 | 0 | — |
| 1207 | `8fe1f7483e019326` | whisper | 2026-07-21 | 美投团队上调甲骨文风险评级，但维持“买入”观点不变 | https://www.jdbinvesting.com/whisper/ORCL/ORCL-iMFRD-W | 119 | 0 | 0 | 0 | 0 | — |
| 1208 | `58d2740a1776504b` | whisper | 2026-07-21 | 市场预期Robinhood给出炸裂财报！股价大涨8%！ | https://www.jdbinvesting.com/whisper/HOOD/HOOD-R3dqi-W | 497 | 0 | 0 | 0 | 0 | — |
| 1209 | `7c983163c0e67429` | tofu | 2026-07-22 | AI要打国家战了！;股市全面反弹了？;AMD比英伟达还贵？SpaceX要大解禁！ | https://www.jdbinvesting.com/tofu/TRqjX-TOFU | 5655 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×4; timeframe / entry condition ×2 |
| 1210 | `1c72fc4d29e2f04e` | whisper | 2026-07-22 | NHS官宣"疗效存疑"，PLTR大跌近7% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-St1tJ-W | 452 | 0 | 0 | 0 | 0 | — |
| 1211 | `e6e292cedd79f6d5` | tofu | 2026-07-22 | 谷歌企业端AI产品变现深度研究！Gemini真有掉队风险？公司长期的投资价值是什么？ | https://www.jdbinvesting.com/tofu/VhO2v-TOFU | 5966 | 0 | 0 | 0 | 0 | — |
| 1212 | `6fb97130f7b23c77` | whisper | 2026-07-22 | 【财报初步分析】继续烧钱搞芯片！特斯拉盘后下跌4% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-eHDmB-W | 2343 | 0 | 0 | 0 | 0 | — |
| 1213 | `51bd28d832b4c102` | whisper | 2026-07-22 | 【财报初步分析】资本开支增加！现金流转负！只字不提Gemini 3.5 Pro！谷歌你怎么了？ | https://www.jdbinvesting.com/whisper/GOOG/GOOG-ujSiF-W | 1543 | 0 | 0 | 0 | 0 | — |
| 1214 | `f416e9016abbda06` | tofu | 2026-07-23 | 特斯拉利润崩了！;软件股能碰吗？;微软要大涨50%！谷歌花钱收不住了！厄尔尼诺的大交易！ | https://www.jdbinvesting.com/tofu/38Emh-TOFU | 11684 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 1215 | `865018e39b3a88f8` | tofu | 2026-07-23 | 今年最重要的财报季来了！绝对跟踪的股票，财报季应该关注什么？哪只股票最有机会？ | https://www.jdbinvesting.com/tofu/WDKyZ-TOFU | 5360 | 2 | 0 | 1 | 1 | timeframe / entry condition ×1 |
| 1216 | `ed87f5ab03191dc9` | whisper | 2026-07-24 | 【财报初步分析】INTC, 这是计划的一部分 | https://www.jdbinvesting.com/whisper/INTC/INTC-x6mur-W | 1611 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1217 | `f9be2de417705c9d` | tofu | 2026-07-24 | 川普咱该吃TACO了？;英特尔赌上一切！;美债危机谁先出局？段永平开始换仓了！ | https://www.jdbinvesting.com/tofu/hccHt-TOFU | 7604 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×4; timeframe / entry condition ×2 |
| 1218 | `62af4896e554d6c3` | whisper | 2026-07-24 | CEO账号被黑也成下跌理由？Robinhood大跌6%！ | https://www.jdbinvesting.com/whisper/HOOD/HOOD-DiJOY-W | 442 | 0 | 0 | 0 | 0 | — |
| 1219 | `0f14de4de49aefd9` | tofu | 2026-07-25 | 大科技被定向加息了！;开源AI要造反了？;谷歌3750亿能回本？美国运通喂饱AI？ | https://www.jdbinvesting.com/tofu/X0QyE-TOFU | 8421 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1220 | `72ebed1567d397cc` | tofu | 2026-07-26 | 财报深度分析：特斯拉暴跌的惊人规律？跌幅还没到头！但买点已经清晰！ | https://www.jdbinvesting.com/tofu/fhHMP-TOFU | 7605 | 1 | 0 | 1 | 0 | policy trade_case_study ×1 |
| 1221 | `563cbf00f64802f3` | whisper | 2026-07-27 | PLTR大涨7%，无事发生，市场“硬软”风格切换 | https://www.jdbinvesting.com/whisper/PLTR/PLTR-Kb24G-W | 720 | 0 | 0 | 0 | 0 | — |
| 1222 | `74ed06a227b86ee0` | whisper | 2026-07-27 | 英伟达又要左脚踩右脚上天？循环交易恐慌下，股价下跌5% | https://www.jdbinvesting.com/whisper/NVDA/NVDA-v7FIp-W | 579 | 0 | 0 | 0 | 0 | — |
| 1223 | `7a5575dc949b5b39` | tofu | 2026-07-27 | 最保守的台积电也等不住了！？收入利润率创历史新高，市场却依然不买账？别急，好戏才刚刚开始！ | https://www.jdbinvesting.com/tofu/qqWGR-TOFU | 6073 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1224 | `053bbc200d8c61d5` | tofu | 2026-07-28 | 信用恐慌逃离AI！;英伟达要玩脱了！;黄金为什么不跌？押注苹果继续涨！ | https://www.jdbinvesting.com/tofu/EhmF6-TOFU | 7767 | 9 | 0 | 9 | 0 | timeframe / entry condition / exit or stop ×8; timeframe / entry condition ×1 |
| 1225 | `41af89d3a60dc9ff` | tofu | 2026-07-29 | 大科技估值见底！;谁还不爱喝可乐？;散户割肉机构买？ | https://www.jdbinvesting.com/tofu/VXbkg-TOFU | 5189 | 10 | 0 | 2 | 8 | policy trade_case_study ×1; timeframe / entry condition / exit or stop ×1 |
| 1226 | `52f8cb49755556c4` | whisper | 2026-07-30 | 【财报初步分析】微软下调资本开支！盘后大涨近9%！还是好的买入机会吗？ | https://www.jdbinvesting.com/whisper/MSFT/MSFT-BpGoB-W | 2005 | 0 | 0 | 0 | 0 | — |
| 1227 | `3a1751eba1cfed07` | tofu | 2026-07-30 | 大厂集体挖Palantir墙角！下半年见顶风险进一步发酵！现在的Palantir还要投资吗？ | https://www.jdbinvesting.com/tofu/M8EoD-TOFU | 6448 | 0 | 0 | 0 | 0 | — |
| 1228 | `6920a80c6a7cac08` | whisper | 2026-07-30 | 【财报初步分析】Meta暗示27年还要加开支！收入却表现平平！股价盘后大跌7%。要止损离场了吗？ | https://www.jdbinvesting.com/whisper/META/META-2xX0k-W | 988 | 0 | 0 | 0 | 0 | — |
| 1229 | `a1fe9e8ce1853bfc` | tofu | 2026-07-30 | 美联储不作为引发债市抛售潮！;Meta奉上史诗级差评财报！;微软暴涨9%，暗示开支到头了？存储半导体的仓位，终于要清理干净了吗？ | https://www.jdbinvesting.com/tofu/UmgOt-TOFU | 7999 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / entry condition ×1 |
| 1230 | `0509c451d11d35b5` | whisper | 2026-07-30 | 【财报初步分析】平平无奇财报反倒带来机会？Robinhood盘后下跌1%，后市怎么看？ | https://www.jdbinvesting.com/whisper/HOOD/HOOD-PAgds-W | 1155 | 0 | 0 | 0 | 0 | — |
| 1231 | `54c05ba61230f6ed` | whisper | 2026-07-30 | SNOW 大涨5%，产品进展顺利，华尔街上调评级 | https://www.jdbinvesting.com/whisper/SNOW/SNOW-XBW1V-W | 562 | 1 | 0 | 0 | 1 | — |
| 1232 | `5e4a555ee64b6592` | whisper | 2026-07-30 | 【财报初步分析】AAPL，预期之内，情理之中 | https://www.jdbinvesting.com/whisper/AAPL/AAPL-IKBRz-W | 772 | 0 | 0 | 0 | 0 | — |
| 1233 | `3ce1269b8a3f4a7c` | whisper | 2026-07-30 | 【财报初步分析】AWS收入利润率全部爆表！亚马逊炸裂财报后，股价大涨9%！要追高吗？ | https://www.jdbinvesting.com/whisper/AMZN/AMZN-weMEb-W | 1312 | 0 | 0 | 0 | 0 | — |
| 1234 | `da7dabcf28b051d4` | tofu | 2026-07-31 | 半导体能创新高？;苹果估值崩溃！;亚马逊有五倍空间？微软创历史记录！ | https://www.jdbinvesting.com/tofu/6jBgh-TOFU | 7897 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1235 | `13a1d0c54dfedb59` | whisper | 2026-07-31 | 【财报初步分析】盈利远超预期？检测业务还要涨价？财报后为何股价没有动静？是买入的好机会吗？ | https://www.jdbinvesting.com/whisper/TEM/TEM-uFu3o-W | 1081 | 0 | 0 | 0 | 0 | — |
| 1236 | `b2a37c90ec1c1746` | whisper | 2026-07-31 | 美投团队上调亚马逊目标价，维持“Strong Buy”评级 | https://www.jdbinvesting.com/whisper/AMZN/AMZN-2E7ca-W | 903 | 2 | 0 | 2 | 0 | timeframe / entry condition ×2 |
| 1237 | `8361e75cfd656b61` | tofu | 2026-08-01 | 半导体清仓结束！;加密利空到来！;AI投资神童落幕！达利欧：如何自救？ | https://www.jdbinvesting.com/tofu/UytOs-TOFU | 10039 | 11 | 0 | 3 | 8 | policy trade_case_study ×2; timeframe / entry condition ×1 |
| 1238 | `143acd6f4504510b` | tofu | 2026-08-02 | 微软史无前例大反转！蛰伏一年，巨头终于准备好起飞了？ | https://www.jdbinvesting.com/tofu/Xyxnl-TOFU | 7380 | 0 | 0 | 0 | 0 | — |
| 1239 | `c7957370300347eb` | tofu | 2026-08-03 | 缺电逻辑下最快受益的传统公司！AI新基建龙头，大跌过后正是买入机会？ | https://www.jdbinvesting.com/tofu/0gFcr-TOFU | 9459 | 1 | 0 | 0 | 1 | — |
| 1240 | `23add90b38437378` | whisper | 2026-08-03 | 【财报初步分析】PLTR大超预期，增速放缓担忧破除了吗？ | https://www.jdbinvesting.com/whisper/PLTR/PLTR-5KCXl-W | 941 | 0 | 0 | 0 | 0 | — |
| 1241 | `7564822d6476e0a0` | tofu | 2026-08-04 | AI牛市回来了！;外汇宗师出手！;PLTR 155？二手电车升值？！ | https://www.jdbinvesting.com/tofu/JHFZ4-TOFU | 8282 | 9 | 0 | 9 | 0 | timeframe / entry condition / exit or stop ×8; timeframe / exit or stop ×1 |
| 1242 | `9bf53da9687cb9df` | tofu | 2026-08-04 | 同样砸钱，同样云收入爆表，凭什么只有谷歌被市场惩罚？一期视频，告诉你谷歌真正的投资回报率有多高！ | https://www.jdbinvesting.com/tofu/dcSIW-TOFU | 6995 | 0 | 0 | 0 | 0 | — |
| 1243 | `2dc7d5a43b62c271` | whisper | 2026-08-04 | 【财报初步分析】SPCX，路遥遥兮修远兮 | https://www.jdbinvesting.com/whisper/SPCX/SPCX-fgv9M-W | 2100 | 0 | 0 | 0 | 0 | — |
| 1244 | `312950e0c29926d0` | tofu | 2026-08-05 | 下半年投资什么？;AMD切换逻辑！;SpaceX失控了！ | https://www.jdbinvesting.com/tofu/LE9BZ-TOFU | 7137 | 0 | 0 | 0 | 0 | — |
| 1245 | `9477ee6b96a68ccc` | whisper | 2026-08-05 | 谷歌AI核心人员离职，股价大跌4% | https://www.jdbinvesting.com/whisper/GOOG/GOOG-kMY3W-W | 542 | 0 | 0 | 0 | 0 | — |
| 1246 | `1a5cf508d20f719c` | whisper | 2026-08-05 | 英特尔要融资？暂不调整目标价 | https://www.jdbinvesting.com/whisper/INTC/INTC-hh64h-W | 2125 | 0 | 0 | 0 | 0 | — |
| 1247 | `c5469e7cdbab5de1` | tofu | 2026-08-06 | 半导体跌出黄金坑！;苹果被长鑫忽悠了？;闪迪创造买入契机？黄金正式突破束缚！ | https://www.jdbinvesting.com/tofu/Qz4Wb-TOFU | 7130 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×6 |
| 1248 | `1421287147712f13` | whisper | 2026-08-06 | 利好正快速兑现， 美投团队下调PLTR投资评级 | https://www.jdbinvesting.com/whisper/PLTR/PLTR-l4Cno-W | 560 | 1 | 0 | 1 | 0 | timeframe ×1 |
| 1249 | `27014a6b67e28011` | tofu | 2026-08-06 | 微软估值上限，下限，以及合理估值；从估值中看懂微软股价逻辑！——26年8月 | https://www.jdbinvesting.com/tofu/2ajtc-TOFU | 7862 | 0 | 0 | 0 | 0 | — |
| 1250 | `9c2dcca374171c2f` | tofu | 2026-08-06 | 沃什准备加息！;半导体生死线？;谷歌双重警报！投资REITs的秘密？ | https://www.jdbinvesting.com/tofu/284eL-TOFU | 7568 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1251 | `0d1cda10347c15b3` | tofu | 2026-08-08 | 非农数据要变天！;每周资金流动报告！;软件终于要逆袭？华尔街被电诈了！ | https://www.jdbinvesting.com/tofu/0054G-TOFU | 10377 | 5 | 0 | 0 | 5 | — |
| 1252 | `34c17a39e67ce4d5` | tofu | 2026-08-09 | PLTR财报大涨30%！唯一AI应用股为何逆境反转？下一轮爆发来了？ | https://www.jdbinvesting.com/tofu/KXT3e-TOFU | 7974 | 0 | 0 | 0 | 0 | — |
| 1253 | `9292999ce5185413` | whisper | 2026-08-09 | 创下25年5月以来最好单周表现！英伟达又行了？应该追高吗？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-UzlDK-W | 458 | 0 | 0 | 0 | 0 | — |
| 1254 | `10896e10d225fa5e` | whisper | 2026-08-10 | Intel开启股权融资计划，早盘股价下跌4%。但美投团队决定上调Intel投资评级！机会来了？ | https://www.jdbinvesting.com/whisper/INTC/INTC-yI1jE-W | 97 | 0 | 0 | 0 | 0 | — |
| 1255 | `4ba38acc7db5c8f9` | whisper | 2026-08-10 | 英伟达再搞5000亿融资！股价下跌3%。循环融资没完没了，该担心吗？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-gAlpb-W | 729 | 0 | 0 | 0 | 0 | — |
| 1256 | `b7989d35b75e3b94` | tofu | 2026-08-10 | “非英伟达“阵营的第一选择！？为什么说这家不为人知的公司，已经占到AI基建的核心位置上了？ | https://www.jdbinvesting.com/tofu/rBtOQ-TOFU | 7335 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1257 | `14144351a1523014` | tofu | 2026-08-11 | 现金何时入场？;英伟达又搞事！;微软证明软件！马斯克阴谋论？ | https://www.jdbinvesting.com/tofu/SJl31-TOFU | 7097 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1258 | `ddbc73a4f6107e90` | whisper | 2026-08-11 | 美投团队上调台积电（TSM）目标价到$500 | https://www.jdbinvesting.com/whisper/TSM/TSM-55lDt-W | 739 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 1259 | `91a0dcce06a04f58` | tofu | 2026-08-12 | 每周市场预热报告！;CoreWeave财报大涨！;英特尔发股引危机？ | https://www.jdbinvesting.com/tofu/CPBU8-TOFU | 5937 | 1 | 0 | 0 | 1 | — |
| 1260 | `63a4d4f66e5869b5` | tofu | 2026-08-13 | 通胀警报解除！;SpaceX还能追！;财富管理第二期！ | https://www.jdbinvesting.com/tofu/YfBeA-TOFU | 4335 | 4 | 0 | 0 | 4 | — |
| 1261 | `d0a3ca499a15016d` | tofu | 2026-08-13 | CAT 5+2基本面分析，彻底看懂CAT投资！ - 2026年8月 | https://www.jdbinvesting.com/tofu/emjqC-TOFU | 9914 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1262 | `320757bc2cf43763` | whisper | 2026-08-13 | 闪迪炸裂财报后暴涨13%！80%的毛利率能持续到2030年？未来还有多大的上涨空间？ | https://www.jdbinvesting.com/whisper/SNDK/SNDK-M1sNM-W | 843 | 0 | 0 | 0 | 0 | — |
| 1263 | `4bbddaf484ae098a` | whisper | 2026-08-13 | Bill Ackman重新买入Netflix，股价难得大涨5%！Netflix最糟糕的时刻要过去了！？ | https://www.jdbinvesting.com/whisper/NFLX/NFLX-RSNSp-W | 392 | 0 | 0 | 0 | 0 | — |
| 1264 | `9ef73f3a35041bae` | tofu | 2026-08-13 | ANET 5+2基本面分析，彻底看懂ANET投资！ - 2026年8月 | https://www.jdbinvesting.com/tofu/PBmJ5-TOFU | 9221 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1265 | `4dca5efbf8dd7319` | tofu | 2026-08-14 | 闪迪提振信心！;英伟达成AIG？;美银强推AMD！ | https://www.jdbinvesting.com/tofu/tZDH6-TOFU | 6084 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1266 | `6e9716e739e5f68d` | tofu | 2026-08-15 | 德州将决定美股！（每周资金流动报告）;SpaceX的机器人奥秘！;伯克希尔最新持仓！德鲁肯米勒赚疯了！ | https://www.jdbinvesting.com/tofu/Mnax0-TOFU | 9239 | 7 | 0 | 3 | 4 | timeframe / entry condition / exit or stop ×3 |
| 1267 | `9a7997e33e6e2dd8` | whisper | 2026-08-17 | 逻辑改变了吗？SpaceX天天大涨！现在到了布局的好时候了吗？ | https://www.jdbinvesting.com/whisper/SPCX/SPCX-fcPdZ-W | 249 | 0 | 0 | 0 | 0 | — |
| 1268 | `e6c1e9d951fcee3a` | tofu | 2026-08-18 | Tesla估值上限，下限，以及合理估值；从估值中看懂特斯拉股价逻辑！——26年8月 | https://www.jdbinvesting.com/tofu/kV3fi-TOFU | 14419 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1269 | `48b9aec851108888` | tofu | 2026-08-18 | 27年资本开支2500亿！？连续三次财报下跌，Meta还能回血吗？不割肉来不及了？ | https://www.jdbinvesting.com/tofu/XUPxA-TOFU | 9515 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1270 | `a8fb2022258feced` | tofu | 2026-08-18 | 全球债券抛售潮！;三大云重获青睐？;英伟达估值起不来了？ | https://www.jdbinvesting.com/tofu/hV6Zf-TOFU | 7313 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×4 |
| 1271 | `db3adfebc84c16a5` | tofu | 2026-08-18 | 债市义警又杀估值！;Anthropic增长放缓？;Home Depot暗示房地产触底？ | https://www.jdbinvesting.com/tofu/VhT4l-TOFU | 5950 | 4 | 0 | 2 | 2 | timeframe / entry condition / exit or stop ×2 |
| 1272 | `05477edc14a74c3a` | tofu | 2026-08-19 | 台积电估值上限，下限，以及合理估值；从估值中看懂TSM股价逻辑！——26年8月 | https://www.jdbinvesting.com/tofu/tLEYI-TOFU | 6476 | 0 | 0 | 0 | 0 | — |
| 1273 | `2088b79d382bb8bc` | tofu | 2026-08-19 | 谷歌估值上限，下限，以及合理估值；从估值中看懂谷歌股价逻辑！——26年8月 | https://www.jdbinvesting.com/tofu/Ytb7g-TOFU | 6352 | 0 | 0 | 0 | 0 | — |
| 1274 | `f4ebec0a8e43b3ec` | whisper | 2026-08-19 | Moderna癌症疫苗三期成功，Tempus CEO明确公司深度参与其中！AI医疗终于看到曙光了？美投团队上调TEM目标价。 | https://www.jdbinvesting.com/whisper/TEM/TEM-w3sJE-W | 725 | 0 | 0 | 0 | 0 | — |
| 1275 | `c3d511b665da7593` | whisper | 2026-08-19 | 受比特币大涨影响，HOOD盘中涨幅超过8% | https://www.jdbinvesting.com/whisper/HOOD/HOOD-58nZa-W | 166 | 0 | 0 | 0 | 0 | — |
| 1276 | `8fd3419b60e07f27` | whisper | 2026-08-19 | Marvell和谷歌合作做自研芯片！对谷歌、博通、英伟达都有什么影响？ | https://www.jdbinvesting.com/whisper/MRVL/MRVL-OER4y-W | 1061 | 0 | 0 | 0 | 0 | — |
| 1277 | `1bd304a098525675` | tofu | 2026-08-20 | 微软PLTR暴涨！特斯拉Meta大跌！最分裂的财报季后，绝对跟踪几只股票该怎么处理？ | https://www.jdbinvesting.com/tofu/dXlj0-TOFU | 6661 | 3 | 0 | 3 | 0 | timeframe / entry condition ×2; timeframe / entry condition / exit or stop ×1 |
| 1278 | `d26be1e7576ee828` | tofu | 2026-08-20 | 贝森特下场救市！;人类之光Moderna！;Marvell成总调度员？ | https://www.jdbinvesting.com/tofu/TnWFa-TOFU | 5477 | 2 | 0 | 0 | 2 | — |
| 1279 | `3c905659f8862597` | tofu | 2026-08-20 | PLTR估值上限，下限，以及合理估值；从估值中看懂PLTR股价逻辑！——26年8月 | https://www.jdbinvesting.com/tofu/w6SEa-TOFU | 8682 | 0 | 0 | 0 | 0 | — |
| 1280 | `0739863cce82855c` | tofu | 2026-08-20 | Meta估值上限，下限，以及合理估值；从估值中看懂Meta股价逻辑！——26年8月 | https://www.jdbinvesting.com/tofu/wf1tu-TOFU | 7098 | 0 | 0 | 0 | 0 | — |
| 1281 | `62e233746103fdc9` | tofu | 2026-08-21 | 贝森特下场救市？;沃尔玛又又崩了！;比特币重回清晰！选民开始抵制AI！ | https://www.jdbinvesting.com/tofu/59t6x-TOFU | 6736 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 1282 | `e29835eac445b47f` | whisper | 2026-08-21 | 期权大举买入推高股价，TEM连续两天大涨！炒作真的要来？ | https://www.jdbinvesting.com/whisper/TEM/TEM-8EK3r-W | 408 | 1 | 0 | 0 | 1 | — |
| 1283 | `8210162479407de8` | tofu | 2026-08-21 | 英伟达最害怕存储涨价？企业预算都从英伟达转移走了？存储挤压英伟达风险的专题研究！ | https://www.jdbinvesting.com/tofu/772hL-TOFU | 4620 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1284 | `482ea33d46e31510` | whisper | 2026-08-21 | Robotaxi大进展！特斯拉要涨起来了？你抄底了吗？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-PKSHE-W | 402 | 0 | 0 | 0 | 0 | — |
| 1285 | `c63ed250184b87af` | whisper | 2026-08-21 | 监管利好释放，Robinhood 大涨13.7%！ | https://www.jdbinvesting.com/whisper/HOOD/HOOD-wqEf1-W | 128 | 0 | 0 | 0 | 0 | — |
| 1286 | `22477eb1720723d7` | tofu | 2026-08-22 | 达利欧：美债要爆！;贬值交易黄金起飞！;每周资金流动报告！湖人比美股还贵？ | https://www.jdbinvesting.com/tofu/xCRZn-TOFU | 11632 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1287 | `7a59db2b6128a6f6` | tofu | 2026-08-23 | 美债遭史诗级抛售！危机将至？对后市有何影响？ | https://www.jdbinvesting.com/tofu/0XwRu-TOFU | 5646 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1288 | `7f251ede751bcd9d` | tofu | 2026-08-24 | 【文字分析】建得快等于赚得多！为何说建设速度是甲骨文核心投资逻辑？短期有机会超预期交付！？ | https://www.jdbinvesting.com/tofu/t9EjJ-TOFU | 3937 | 0 | 0 | 0 | 0 | — |
| 1289 | `033a0f9048745b91` | tofu | 2026-08-24 | 为什么说Shopify在AI上做得最激进、最全面？为何说在AI时代，Shopify有最顶级的管理层？现在的位置还能买吗？ | https://www.jdbinvesting.com/tofu/RfFwv-TOFU | 8864 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1290 | `dc8c824122ddeb9e` | tofu | 2026-08-24 | 美债比特币机会！;加息谁表现最强？;华尔街失去大脑！ | https://www.jdbinvesting.com/tofu/MtSGB-TOFU | 5783 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1291 | `386fcdeecb4d485d` | whisper | 2026-08-25 | TEM大跌9%！发生了什么坏消息？ | https://www.jdbinvesting.com/whisper/TEM/TEM-h2sQM-W | 432 | 0 | 0 | 0 | 0 | — |
| 1292 | `70743493e4f7b974` | tofu | 2026-08-26 | 德鲁肯米勒炮轰贝森特！;AI风格变了？（每周市场预热报告）;英伟达财报前瞻！ | https://www.jdbinvesting.com/tofu/OJKEb-TOFU | 7883 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / entry condition ×1 |
| 1293 | `239947ce5e2fcfec` | whisper | 2026-08-26 | 风险出清！Meta和29个州和解，最高赔167亿美元！之前说赔1.4万亿就这么过去了？ | https://www.jdbinvesting.com/whisper/META/META-CUmtw-W | 306 | 0 | 0 | 0 | 0 | — |
| 1294 | `52d2f579c2e74b13` | whisper | 2026-08-26 | 重大进展！SpaceX在路易斯安那州建新发射基地！这对投资者来说意味着什么？ | https://www.jdbinvesting.com/whisper/SPCX/SPCX-870Vt-W | 385 | 0 | 0 | 0 | 0 | — |
| 1295 | `fbb2f331e0533621` | whisper | 2026-08-26 | 行业持续走强，Arista 大涨5.90%！ | https://www.jdbinvesting.com/whisper/ANET/ANET-8XkXM-W | 84 | 0 | 0 | 0 | 0 | — |
| 1296 | `3835fd91531fbda4` | whisper | 2026-08-26 | 【财报初步观点】炸裂！27年收入指引增长70%，英伟达终于要起飞了？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-asrpv-W | 1614 | 0 | 0 | 0 | 0 | — |
| 1297 | `8821f0df24b319bf` | tofu | 2026-08-27 | 英伟达封神！;Meta拖谷歌下水！;星舰大爆发？比尔盖茨预言成真？ | https://www.jdbinvesting.com/tofu/vCyL4-TOFU | 6387 | 1 | 0 | 1 | 0 | timeframe / exit or stop ×1 |
| 1298 | `3fba3783558b1f6d` | tofu | 2026-08-27 | SHOP 5+2基本面分析，彻底看懂Shopify投资！ - 2026年8月 | https://www.jdbinvesting.com/tofu/63FiB-TOFU | 8774 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1299 | `6ac92c24d456ea67` | tofu | 2026-08-28 | 芯片关税又来了？;存储七雄占七成？;谷歌跌出黄金坑？软件真要翻身了！黄金要被挤爆了！ | https://www.jdbinvesting.com/tofu/4GClq-TOFU | 9027 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1300 | `0b87e7cacee1a20f` | tofu | 2026-08-28 | 消费体验行业里的奢侈品！深度分析一家兼具确定性、成长性、防御性的好公司！你绝对没听过！ | https://www.jdbinvesting.com/tofu/urhHa-TOFU | 7418 | 1 | 0 | 0 | 1 | — |
| 1301 | `cab3a46ea37876f7` | tofu | 2026-08-28 | 沃什的答案 | https://www.jdbinvesting.com/tofu/2yIsN-TOFU | 10161 | 3 | 0 | 1 | 2 | timeframe / entry condition / exit or stop ×1 |
| 1302 | `4d9788015c6f2f24` | whisper | 2026-08-29 | TEM大跌9%是因为CEO卖股票？行情结束了吗？ | https://www.jdbinvesting.com/whisper/TEM/TEM-VAcxX-W | 362 | 0 | 0 | 0 | 0 | — |
| 1303 | `c753389b26788322` | tofu | 2026-08-30 | AI产业巨变！英伟达将迎来二次爆发？ | https://www.jdbinvesting.com/tofu/bjHjy-TOFU | 7695 | 0 | 0 | 0 | 0 | — |
| 1304 | `bb091f7cce94aa93` | tofu | 2026-08-31 | Palantir 5+2基本面分析，彻底看懂PLTR投资！ - 2026年8月 | https://www.jdbinvesting.com/tofu/x4sKe-TOFU | 11337 | 0 | 0 | 0 | 0 | — |
| 1305 | `bf87d5704d60eab8` | tofu | 2026-08-31 | 微软5+2基本面分析，彻底看懂MSFT投资！ - 2026年8月 | https://www.jdbinvesting.com/tofu/p5ic4-TOFU | 9573 | 0 | 0 | 0 | 0 | — |
| 1306 | `d553364ed406429b` | whisper | 2026-08-31 | 特斯拉大涨5.5%！市场非常期待9月3日发布会。要提前布局吗？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-0xgWn-W | 575 | 0 | 0 | 0 | 0 | — |
| 1307 | `a5799ff87308f19d` | tofu | 2026-09-01 | 为什么说烟草是最好的行业？又为什么说它是行业的首选？深度分析这家成瘾消费第一股！ | https://www.jdbinvesting.com/tofu/BTivi-TOFU | 8345 | 0 | 0 | 0 | 0 | — |
| 1308 | `19a60fbb25c4eca2` | tofu | 2026-09-01 | 美股九月不宜动！;战争结束反做空？;魔王上市成剧终？ | https://www.jdbinvesting.com/tofu/8V5vQ-TOFU | 6665 | 4 | 0 | 1 | 3 | timeframe / entry condition ×1 |
| 1309 | `efe27adb194ec9ff` | whisper | 2026-09-01 | 甲骨文又跌5.22%，又发生了什么？这股票还要等到什么时候？ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-7jjmw-W | 113 | 1 | 0 | 0 | 1 | — |
| 1310 | `43d492c4371efc84` | whisper | 2026-09-01 | 木头姐减持叠加美债收益率高升，Shopify 下跌5.2%！ | https://www.jdbinvesting.com/whisper/SHOP/SHOP-E1WzR-W | 109 | 0 | 0 | 0 | 0 | — |
| 1311 | `7a1c7afdeffc8edd` | whisper | 2026-09-01 | 美投团队上调英伟达评级和目标价 | https://www.jdbinvesting.com/whisper/NVDA/NVDA-6xrQT-W | 431 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1312 | `7dd8c6a7f7744723` | tofu | 2026-09-02 | 美债5%才开始？;最优选择：七巨头！;苹果重回创新！ | https://www.jdbinvesting.com/tofu/kiAO9-TOFU | 6990 | 9 | 0 | 9 | 0 | timeframe / entry condition / exit or stop ×9 |
| 1313 | `25d4e8cbf0fa1f17` | tofu | 2026-09-02 | 英伟达估值上限，下限，以及合理估值；从估值中看懂NVDA股价逻辑！——26年9月 | https://www.jdbinvesting.com/tofu/ngfmL-TOFU | 7163 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1314 | `cbb794536720aa7a` | whisper | 2026-09-02 | 软件股价回调，政治风险上升，PLTR大跌超过8% | https://www.jdbinvesting.com/whisper/PLTR/PLTR-44JgK-W | 143 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1315 | `3881672b2663b25b` | whisper | 2026-09-02 | 【财报快速分析】连续两次炸裂财报！Snowflake的AI受益逻辑进一步被验证！现在还要追高吗？ | https://www.jdbinvesting.com/whisper/SNOW/SNOW-kfwht-W | 1164 | 0 | 0 | 0 | 0 | — |
| 1316 | `89e8ee5c5029811b` | tofu | 2026-09-03 | 今年最佳抄底机会！;博通能救半导体？;Snowflake暴涨20%！Uber开启裁员潮？ | https://www.jdbinvesting.com/tofu/qCiZR-TOFU | 7692 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1317 | `9740f9d8b9352319` | tofu | 2026-09-03 | 【业务调研】SpaceX下一次爆发会在什么时候？星舰对于SpaceX有多重要？为什么说成败就在此一举？ | https://www.jdbinvesting.com/tofu/9K1eh-TOFU | 5314 | 1 | 0 | 0 | 1 | — |
| 1318 | `5ba03ad857362e38` | whisper | 2026-09-03 | Cybercab今晚发布！特斯拉盘中大涨近7%，这次和10.10不一样吗？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-ewgVK-W | 289 | 0 | 0 | 0 | 0 | — |
| 1319 | `21a49e16dc1a0600` | whisper | 2026-09-03 | 三重催化一天来，股价大涨7%！终于轮到甲骨文了？ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-rl8T7-W | 81 | 0 | 0 | 0 | 0 | — |
| 1320 | `a01d5265cec4d26f` | whisper | 2026-09-03 | SpaceX，双重催化一天来，股价涨超7%！ | https://www.jdbinvesting.com/whisper/SPCX/SPCX-XDLzZ-W | 89 | 1 | 0 | 0 | 1 | — |
| 1321 | `d7b723cd1c72282d` | whisper | 2026-09-03 | 预期监管政策进度加速，叠加比特币大涨 ，Hood 飙升 16.55% | https://www.jdbinvesting.com/whisper/HOOD/HOOD-KaOEq-W | 167 | 0 | 0 | 0 | 0 | — |
| 1322 | `40e2883fdcd679fa` | tofu | 2026-09-04 | 美联储理事大转鸽！;英伟达收购的动机？;OpenAI发布GPT6！川普或来最后一搏？ | https://www.jdbinvesting.com/tofu/aLsUK-TOFU | 7301 | 0 | 0 | 0 | 0 | — |
| 1323 | `46b02add00ed8a91` | tofu | 2026-09-04 | 美光不确定性过高？但又不想错过这班车？介绍一个能从HBM爆发中确定性受益的行业！ | https://www.jdbinvesting.com/tofu/fKpoq-TOFU | 8194 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1324 | `075157ed5b2706d2` | whisper | 2026-09-04 | 市场软硬风格转向，Snowflake 获利回吐明显，股价大跌超过5% | https://www.jdbinvesting.com/whisper/SNOW/SNOW-sZLv2-W | 87 | 1 | 0 | 0 | 1 | — |
| 1325 | `7b517ad1c0dd6ba3` | whisper | 2026-09-04 | TSLA，失望的饼 | https://www.jdbinvesting.com/whisper/TSLA/TSLA-ZuqSp-W | 740 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1326 | `f6f1a2b135ca923d` | whisper | 2026-09-04 | 欧洲涨价当天，NFLX大跌5.35%！利好怎么砸成了利空？ | https://www.jdbinvesting.com/whisper/NFLX/NFLX-NQ8xM-W | 449 | 0 | 0 | 0 | 0 | — |
| 1327 | `aa5f5991cc9f4361` | tofu | 2026-09-05 | 大非农送上大惊吓！;半导体迎来大变数！;特斯拉展示大翻车！ | https://www.jdbinvesting.com/tofu/GrD8v-TOFU | 7268 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1328 | `4e2e95593002a717` | tofu | 2026-09-06 | 为何软件股集体大涨？AI新风口浮出水面！哪些公司能做实反转？ | https://www.jdbinvesting.com/tofu/sNKnl-TOFU | 7285 | 0 | 0 | 0 | 0 | — |
| 1329 | `44d89e19978b90a7` | whisper | 2026-09-08 | CPU涨价！Intel盘中股价大涨约9%！属于intel的春天来了？ | https://www.jdbinvesting.com/whisper/INTC/INTC-yKEQT-W | 264 | 0 | 0 | 0 | 0 | — |
| 1330 | `c736ad59e8cad80a` | whisper | 2026-09-08 | 油价挤压消费，叠加软件板块整体下跌，Shopify 大跌7.57%！ | https://www.jdbinvesting.com/whisper/SHOP/SHOP-yNASc-W | 168 | 0 | 0 | 0 | 0 | — |
| 1331 | `7fc2cb328aaa9226` | tofu | 2026-09-09 | 半导体秋季见底？日元是最大风险？;亚马逊高通牵手！;苹果这次能破圈？ | https://www.jdbinvesting.com/tofu/CEQem-TOFU | 7820 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; policy trade_case_study ×1 |
| 1332 | `4f0c15fb38cf672f` | tofu | 2026-09-09 | 谷歌做出了一个AMD？为什么TPU是谷歌AI战略最大的杀器！？ | https://www.jdbinvesting.com/tofu/QfGl6-TOFU | 6729 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1333 | `0222f7f6aab2e987` | whisper | 2026-09-09 | 个人AI agent Muse上线，Meta大涨近6%！这次要跟吗？ | https://www.jdbinvesting.com/whisper/META/META-fZ7MA-W | 333 | 0 | 0 | 0 | 0 | — |
| 1334 | `a8b57fd7063afac8` | tofu | 2026-09-10 | 【美投新闻截取】苹果近年来最多亮点的产品发布会！新CEO特纳斯第一次发布会就上大招？美投团队怎么看苹果新折叠屏手机？ | https://www.jdbinvesting.com/tofu/t9McK-TOFU | 2407 | 0 | 0 | 0 | 0 | — |
| 1335 | `5efadd6bed6effe4` | tofu | 2026-09-10 | 11月战争结束？贝森特搞砸了！;苹果大超预期！;Meta后知后觉？机构超配黄金？ | https://www.jdbinvesting.com/tofu/iQcRD-TOFU | 7613 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1336 | `923c1f6895170a13` | whisper | 2026-09-10 | ORCL，一语成谶 | https://www.jdbinvesting.com/whisper/ORCL/ORCL-O3htp-W | 1737 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1337 | `1a5dca3f24e6636a` | tofu | 2026-09-11 | ANET确定性比英伟达更高？但你不能忽视这两大风险！没看懂这点，先别投资这家公司！ | https://www.jdbinvesting.com/tofu/rN3y8-TOFU | 9034 | 0 | 0 | 0 | 0 | — |
| 1338 | `b4bb91936eaf1883` | tofu | 2026-09-11 | 美债真要失控了？;甲骨文大超预期！;选举最可怕的结果！传奇大师清仓AI股！ | https://www.jdbinvesting.com/tofu/1APYp-TOFU | 7716 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 1339 | `67c9d7bbcdfd5466` | whisper | 2026-09-11 | AI 需求维持强劲，机构上调评级，Arista 大涨5.61%！ | https://www.jdbinvesting.com/whisper/ANET/ANET-b08sc-W | 132 | 1 | 0 | 0 | 1 | — |
| 1340 | `0fad38bd3a655314` | tofu | 2026-09-12 | 加息已成定局！;微软加倍数据中心！;SpaceX的催化剂？美股缓冲垫告急！甲骨文开盘大跳水！ | https://www.jdbinvesting.com/tofu/RCpOe-TOFU | 9417 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×4 |
| 1341 | `1f92667f6604a421` | whisper | 2026-09-12 | 美投团队首次完成亚马逊DCF估值，并在未来增加跟踪力度！亚马逊地板价找到了！ | https://www.jdbinvesting.com/whisper/AMZN/AMZN-OIZGl-W | 146 | 0 | 0 | 0 | 0 | — |
| 1342 | `d7cfd439875834c0` | tofu | 2026-09-13 | 5大风险集中爆发！大跌将至？但1大机会你必须把握住！ | https://www.jdbinvesting.com/tofu/hOzy2-TOFU | 6244 | 1 | 0 | 0 | 1 | — |
| 1343 | `94b613d930d47baf` | whisper | 2026-09-14 | CEO喊话AI最大受益者是医疗，TEM大涨5.5%！可以追吗？ | https://www.jdbinvesting.com/whisper/TEM/TEM-UT8pM-W | 219 | 0 | 0 | 0 | 0 | — |
| 1344 | `212f3d145a57a811` | whisper | 2026-09-14 | 受AI 开发减速担忧拖累 ，Arista 大跌5.90%！ | https://www.jdbinvesting.com/whisper/ANET/ANET-49ZvC-W | 124 | 0 | 0 | 0 | 0 | — |
| 1345 | `6b26bbb603f06e0f` | tofu | 2026-09-14 | 连续两个财报暴涨！SNOW的天花板真被AI打开了？别着急，没看懂这点千万别下手！ | https://www.jdbinvesting.com/tofu/ioCal-TOFU | 6105 | 1 | 0 | 0 | 1 | — |
| 1346 | `029c1d85361aa661` | tofu | 2026-09-14 | AI鬼故事来袭！;云大厂不败之地？;三次加息成定局？比特币还能涨吗！ | https://www.jdbinvesting.com/tofu/pHGI2-TOFU | 5531 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1347 | `f6d3f43001b38c27` | whisper | 2026-09-15 | CEO上调27年新产品收入预期！TEM股价大涨8%，情绪还是要来了！？ | https://www.jdbinvesting.com/whisper/TEM/TEM-M4l3h-W | 511 | 0 | 0 | 0 | 0 | — |
| 1348 | `7bcb1e7b2d67d968` | whisper | 2026-09-15 | 清晰法案受阻，比特币大跌，拖累Hood 下跌 3.39%；后续我们怎么看？ | https://www.jdbinvesting.com/whisper/BTC/BTC-EpINt-W | 201 | 0 | 0 | 0 | 0 | — |
| 1349 | `c0589b997d820260` | tofu | 2026-09-16 | 美联储会议前瞻！;比特币今年没戏？;中东AI梦碎！ | https://www.jdbinvesting.com/tofu/Foxb1-TOFU | 4628 | 0 | 0 | 0 | 0 | — |
| 1350 | `241efe440830afc1` | tofu | 2026-09-17 | 沃什超预期放鹰！;苹果进军服务器？;英特尔海力士闹乌龙？七巨头要承压了！ | https://www.jdbinvesting.com/tofu/9VRYq-TOFU | 7321 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1351 | `28baa33e66be9c70` | tofu | 2026-09-17 | 沉寂五年的消费巨头正在逆势上涨！王者归来还是反弹陷阱？深度拆解全球最大咖啡公司，星巴克的投资机会 | https://www.jdbinvesting.com/tofu/pEfIy-TOFU | 7594 | 1 | 0 | 0 | 1 | — |
| 1352 | `85bf57f93afcaea5` | whisper | 2026-09-17 | 英特尔业务扩张要来了！？股价大涨9%，继续看好！？ | https://www.jdbinvesting.com/whisper/INTC/INTC-d4BQg-W | 198 | 0 | 0 | 0 | 0 | — |
| 1353 | `3a88d1569341306f` | whisper | 2026-09-17 | Novo牵手Anthropic做AI制药，TEM大涨15%！这波情绪能持续多久？ | https://www.jdbinvesting.com/whisper/TEM/TEM-k5TQK-W | 437 | 0 | 0 | 0 | 0 | — |
| 1354 | `716f06189ad96770` | tofu | 2026-09-18 | 十月行情空间打开！;云大厂信用危机？;比特币被开绿灯！ | https://www.jdbinvesting.com/tofu/BZVj8-TOFU | 4037 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1355 | `9d3a3140f7157959` | tofu | 2026-09-18 | 亚马逊估值上限，下限，以及合理估值；从估值中看懂AMZN股价逻辑！——26年9月 | https://www.jdbinvesting.com/tofu/WxANU-TOFU | 6727 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1356 | `ebffc73086b5b74b` | tofu | 2026-09-18 | 美投君直播 - 如何正确用期权赚钱？美投个人期权投资理念分享！ | https://www.jdbinvesting.com/tofu/2haLT-TOFU | 406 | 0 | 0 | 0 | 0 | — |
| 1357 | `2090537314dd1607` | whisper | 2026-09-18 | 美投团队上调Meta目标价 | https://www.jdbinvesting.com/whisper/META/META-5t6n5-W | 462 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1358 | `7e8a67497dab8dee` | whisper | 2026-09-18 | Netflix内容荒？投行警告Netflix业绩风险，股价下跌5%！我们怎么看？ | https://www.jdbinvesting.com/whisper/NFLX/NFLX-SoEao-W | 412 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1359 | `edf9edc78e430be5` | whisper | 2026-09-18 | 股票代币化临时豁免通过！Hood 大涨10%！ | https://www.jdbinvesting.com/whisper/HOOD/HOOD-kwOLU-W | 187 | 0 | 0 | 0 | 0 | — |
| 1360 | `d3ca00bb731a9090` | tofu | 2026-09-18 | 科技发债压力大？;药厂AI军备赛！;VC黄金时代落幕！ | https://www.jdbinvesting.com/tofu/mnXxm-TOFU | 6107 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1361 | `3f798c49d2569894` | tofu | 2026-09-19 | Netflix迎来最大对手！？流媒体大战重演，这次的结果会怎么样？ | https://www.jdbinvesting.com/tofu/vnIdq-TOFU | 6579 | 0 | 0 | 0 | 0 | — |
| 1362 | `28e9e9faf13241a7` | whisper | 2026-09-21 | Muse连续三天霸榜，还带飞了芯片股！Meta大涨9%，短期该怎么看？ | https://www.jdbinvesting.com/whisper/META/META-EaqGK-W | 322 | 0 | 0 | 0 | 0 | — |
| 1363 | `326d10c0371b73c4` | whisper | 2026-09-22 | Muse炸场后带动合作方Shopify大涨 7.83%！继续追吗？ | https://www.jdbinvesting.com/whisper/SHOP/SHOP-tT2T0-W | 132 | 0 | 0 | 0 | 0 | — |
| 1364 | `33d5c9ea7724b0d7` | whisper | 2026-09-22 | CPU全线暴涨，英特尔暴涨12%！Meta的威力这么大？ | https://www.jdbinvesting.com/whisper/INTC/INTC-vxQgC-W | 276 | 0 | 0 | 0 | 0 | — |
| 1365 | `bb1dfaf1eea0c9c0` | tofu | 2026-09-22 | 【直播回放】半导体大涨过后，仍有巨大潜力尚未释放？哪一个细分板块最值得关注？ | https://www.jdbinvesting.com/tofu/Pm0Fd-TOFU | 16332 | 2 | 0 | 1 | 1 | policy own_position ×1 |
| 1366 | `26a56c587e8b838b` | tofu | 2026-09-23 | Meta引爆新一轮AI行情？;大摩警告：回调10%！;AI个人杀手级应用来了！ | https://www.jdbinvesting.com/tofu/WGMoa-TOFU | 5112 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1367 | `0765011bea650570` | whisper | 2026-09-23 | 新鬼故事来了，Muse要颠覆谷歌搜索？谷歌短期风险正在攀升，要怎么处理？ | https://www.jdbinvesting.com/whisper/GOOG/GOOG-R3dSW-W | 92 | 0 | 0 | 0 | 0 | — |
| 1368 | `c0d356df0118175f` | tofu | 2026-09-24 | Meta血洗三大行业！;数据中心卖不动？;下个月继续加息？麦当劳六年来最大机会！ | https://www.jdbinvesting.com/tofu/42jV7-TOFU | 6352 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1369 | `fdb6d4ffbb9c9fd2` | whisper | 2026-09-24 | 甲骨文又出状况！星际之门遇到不可抗力？这股票还能持有吗？ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-4kUTj-W | 876 | 0 | 0 | 0 | 0 | — |
| 1370 | `fff8555302a1e1b8` | tofu | 2026-09-25 | 美投深度跟踪股票全面上涨！Meta单月暴涨30%！下一个会轮到谁？ | https://www.jdbinvesting.com/tofu/qNh24-TOFU | 9210 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1371 | `de284dd167fe82f5` | tofu | 2026-09-25 | 甲骨文喊不可抗力！;美债最大的风险！;Meta上涨才刚刚开始？AI三巨头报团！ | https://www.jdbinvesting.com/tofu/6Vhpx-TOFU | 6813 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1372 | `cb9757912cfbf782` | whisper | 2026-09-25 | Costco发布26财年四季度财报，略超市场预期 | https://www.jdbinvesting.com/whisper/COST/COST-g3eKv-W | 402 | 0 | 0 | 0 | 0 | — |
| 1373 | `d0fe8e448619c706` | whisper | 2026-09-25 | TEM莫名其妙大涨7%？现在的位置会太高吗？ | https://www.jdbinvesting.com/whisper/TEM/TEM-6sB4A-W | 319 | 0 | 0 | 0 | 0 | — |
| 1374 | `0025964540755eea` | tofu | 2026-09-26 | 【美投新闻截取】Copilot大升级！微软进一步抢占企业入口！ | https://www.jdbinvesting.com/tofu/wMaIM-TOFU | 1425 | 0 | 0 | 0 | 0 | — |
| 1375 | `289cff76dd0389b7` | tofu | 2026-09-26 | 中美贸易休战！;微软开始起飞？;医院被AI攻陷！谷歌危险了！ | https://www.jdbinvesting.com/tofu/hwtQb-TOFU | 8210 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1376 | `aabb14f6d7417b31` | tofu | 2026-09-27 | 存储还能涨吗？会不会崩？历史上三轮暴涨，竟与今天如此相似？ | https://www.jdbinvesting.com/tofu/JLyC2-TOFU | 7727 | 1 | 0 | 0 | 1 | — |
| 1377 | `041d4713f0a6c2b3` | tofu | 2026-09-28 | Meta估值上限，下限，以及合理估值；从估值中看懂Meta股价逻辑！——26年9月 | https://www.jdbinvesting.com/tofu/mPlPy-TOFU | 10703 | 0 | 0 | 0 | 0 | — |
| 1378 | `15ee84114f963ca3` | tofu | 2026-09-28 | 谷歌估值上限，下限，以及合理估值；从估值中看懂谷歌股价逻辑！——26年9月 | https://www.jdbinvesting.com/tofu/1QEyA-TOFU | 9621 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1379 | `60f6b1bbfe6e28cd` | tofu | 2026-09-28 | 特斯拉估值上限，下限，以及合理估值；从估值中看懂TSLA股价逻辑！——26年9月 | https://www.jdbinvesting.com/tofu/3GT9M-TOFU | 10362 | 0 | 0 | 0 | 0 | — |
| 1380 | `6fe3c01dd70c3651` | tofu | 2026-09-29 | 美股争议最大的股票！股价一年涨了十多倍还能追吗？现在买美光只有一个理由！ | https://www.jdbinvesting.com/tofu/GcKwb-TOFU | 10757 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / exit or stop ×1 |
| 1381 | `babe69bca8b56676` | tofu | 2026-09-29 | 美债拉响警报！;Meta最大的问题！;AMD重金抢人！ | https://www.jdbinvesting.com/tofu/iqF4o-TOFU | 6030 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1382 | `8f9028e20d797250` | tofu | 2026-09-30 | 大摩警告两大风险！;Anthropic五万亿？;OpenAI杀手级新应用！GPT骗人被叫停！ | https://www.jdbinvesting.com/tofu/l9SJ6-TOFU | 6711 | 1 | 0 | 0 | 1 | — |
| 1383 | `4286b8411614b9c3` | whisper | 2026-09-30 | SNOW World Tour 大会成功举办，市场继续看好其发展势头 | https://www.jdbinvesting.com/whisper/SNOW/SNOW-6hyWW-W | 167 | 0 | 0 | 0 | 0 | — |
| 1384 | `e8f9e69d7f3d9cc7` | tofu | 2026-09-30 | 台积电估值上限，下限，以及合理估值；从估值中看懂TSM股价逻辑！——26年9月 | https://www.jdbinvesting.com/tofu/umFLv-TOFU | 8527 | 0 | 0 | 0 | 0 | — |
| 1385 | `762feca6541d33bf` | tofu | 2026-10-01 | 美光财报，就这？;AI行情2.0来了！;通胀出现转机？ | https://www.jdbinvesting.com/tofu/FymJI-TOFU | 6029 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1386 | `eb888c049e1e228d` | whisper | 2026-10-01 | 为何财报后市场没有反应？美光这次财报后，存储周期还在上行吗？你该怎么办？ | https://www.jdbinvesting.com/whisper/MU/MU-5ibB6-W | 1042 | 0 | 0 | 0 | 0 | — |
| 1387 | `27692f798f712661` | tofu | 2026-10-01 | CRWD正在重演PLTR的剧本！CRWD的高估值还能撑多久？没看懂这点，先别急着上车！ | https://www.jdbinvesting.com/tofu/fj9gD-TOFU | 9015 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1388 | `fd3c679d912acf53` | whisper | 2026-10-01 | 谷歌发布Gemini 4，为什么股价还是不涨？会是Meta的Muse时刻吗？ | https://www.jdbinvesting.com/whisper/GOOG/GOOG-gFInD-W | 280 | 0 | 0 | 0 | 0 | — |
| 1389 | `d88dc6ddf4770aff` | whisper | 2026-10-01 | 没有任何消息，TEM大跌6.6%！发生了什么？买入的好机会？ | https://www.jdbinvesting.com/whisper/TEM/TEM-PN2s4-W | 860 | 1 | 0 | 0 | 1 | — |
| 1390 | `1c4492321b8540ec` | tofu | 2026-10-02 | 美债暴风雨前的平静！;Anthropic受益股！;谷歌放大招了！埃森哲输家变赢家！ | https://www.jdbinvesting.com/tofu/AnS9X-TOFU | 5792 | 0 | 0 | 0 | 0 | — |
| 1391 | `db4a5063882189a3` | tofu | 2026-10-02 | 沉寂一年，这家公司终于迎来大涨机会？为什么说它是半导体最好的投资之一？ | https://www.jdbinvesting.com/tofu/031XF-TOFU | 11062 | 0 | 0 | 0 | 0 | — |
| 1392 | `9749e64b470cf35e` | whisper | 2026-10-02 | 特斯拉超预期交付！下一波上涨要来了？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-Ka4ky-W | 813 | 0 | 0 | 0 | 0 | — |
| 1393 | `0dc5eec18e2bef48` | tofu | 2026-10-03 | 美股丧事喜办！;特斯拉要反攻了？;各国急放救命油！Nike还有救吗？ | https://www.jdbinvesting.com/tofu/acWfD-TOFU | 8233 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1394 | `28a3fef3a67610c0` | tofu | 2026-10-04 | 债市比股市聪明？美债vs美股史诗级背离！市场正酝酿大跌？ | https://www.jdbinvesting.com/tofu/wOP4O-TOFU | 5799 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / exit or stop ×1 |
| 1395 | `5591460d4f777c84` | whisper | 2026-10-05 | SPCX，别人送来的礼物 | https://www.jdbinvesting.com/whisper/SPCX/SPCX-r4ae5-W | 457 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1396 | `5c3014688ef9457b` | whisper | 2026-10-05 | 癌症疫苗的炒作又来了？TEM大涨8%！美投团队要改变观点了吗？ | https://www.jdbinvesting.com/whisper/TEM/TEM-W0SXk-W | 388 | 0 | 0 | 0 | 0 | — |
| 1397 | `89d6712bd308ce84` | whisper | 2026-10-05 | 机构再次上调评级，Shopify 大涨5.76%！ | https://www.jdbinvesting.com/whisper/SHOP/SHOP-4PCPZ-W | 273 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1398 | `733bb2deef47e4bb` | tofu | 2026-10-06 | 微软的稀缺属性？;法国巴西巨变！;银行板块报警！SpaceX反转了？ | https://www.jdbinvesting.com/tofu/pZc8X-TOFU | 8042 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×3; policy trade_case_study ×1 |
| 1399 | `9d36a26947507dcf` | tofu | 2026-10-06 | 一口气了解CrowdStrike（CRWD）—— 26年10月 | https://www.jdbinvesting.com/tofu/1qpos-TOFU | 11119 | 0 | 0 | 0 | 0 | — |
| 1400 | `225731813c6aea77` | tofu | 2026-10-06 | 一口气了解博通（AVGO）—— 26年10月 | https://www.jdbinvesting.com/tofu/0s4MS-TOFU | 9541 | 0 | 0 | 0 | 0 | — |
| 1401 | `4b5c1252dc4d0fe8` | whisper | 2026-10-06 | 大跌14%，TEM这是崩盘了？天天异动，拿着提心吊胆？投资者该怎么办？ | https://www.jdbinvesting.com/whisper/TEM/TEM-AY1Lt-W | 253 | 0 | 0 | 0 | 0 | — |
| 1402 | `6e10ed91db1866cf` | tofu | 2026-10-07 | 台积电疯狂扩产！;补涨行情要来了？;啥能浇灭网安股的火？“三高”核电谁敢买？ | https://www.jdbinvesting.com/tofu/hgNh4-TOFU | 6671 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 1403 | `fa80d2b166798430` | tofu | 2026-10-07 | 该美债抄底了？;加息纪要大解密！;SpaceX逼近垃圾债！ | https://www.jdbinvesting.com/tofu/psS9K-TOFU | 4671 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1404 | `40d864667f780c51` | tofu | 2026-10-08 | 一口气了解美光（MU）—— 26年10月 | https://www.jdbinvesting.com/tofu/qesU5-TOFU | 11840 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1405 | `dbbec0970be692ed` | tofu | 2026-10-08 | 甲骨文业绩还有救吗？我们通过跟踪工地建设，提前知道了答案！ | https://www.jdbinvesting.com/tofu/xwAPG-TOFU | 4761 | 0 | 0 | 0 | 0 | — |
| 1406 | `e5b9e165510d7f55` | tofu | 2026-10-08 | 中期选举后，还有进一步增长机会？它凭什么让一款产品撑起万亿市值？介绍一家值得长期跟踪的医药股！ | https://www.jdbinvesting.com/tofu/QRr1D-TOFU | 9615 | 1 | 0 | 0 | 1 | — |
| 1407 | `e0fe61c7906d764e` | tofu | 2026-10-09 | 聪明钱抄底美债！;OpenAI大失速？;谁抢了百事的钱？白宫股神的新方向！ | https://www.jdbinvesting.com/tofu/kAYpV-TOFU | 6131 | 8 | 0 | 8 | 0 | timeframe / entry condition / exit or stop ×6; timeframe / entry condition ×1; timeframe / exit or stop ×1 |
| 1408 | `134804581b76fda3` | whisper | 2026-10-09 | 软件股集体反弹，SNOW大涨7.26%再创新高！会继续创新高下去吗？ | https://www.jdbinvesting.com/whisper/SNOW/SNOW-LnJ8E-W | 188 | 0 | 0 | 0 | 0 | — |
| 1409 | `b72895fb272a3955` | tofu | 2026-10-10 | 中期选举要变天！;SpaceX手机套餐多少钱？苹果供应链崩坏？达美涨价照样卖！;美国向癌症宣战！微软的秘密武器？ | https://www.jdbinvesting.com/tofu/CFW5t-TOFU | 10187 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1410 | `67ad027fb3f30430` | tofu | 2026-10-11 | 网络安全凭什么成为AI新王？历史规律预示，大牛股将从这两大趋势中诞生！ | https://www.jdbinvesting.com/tofu/6HgaA-TOFU | 8638 | 1 | 0 | 0 | 1 | — |
| 1411 | `03452c1345be9a6e` | whisper | 2026-10-12 | Muse发布最新AI模型Muse Wonder，强调C端订阅费变现？美投怎么看？ | https://www.jdbinvesting.com/whisper/META/META-CtDdG-W | 965 | 0 | 0 | 0 | 0 | — |
| 1412 | `3166da856c3fedc4` | whisper | 2026-10-12 | 微软宣布新一代自研AI芯片！公司终于步入正轨了？ | https://www.jdbinvesting.com/whisper/MSFT/MSFT-Zg2fw-W | 955 | 0 | 0 | 0 | 0 | — |
| 1413 | `fdc23729395be35f` | tofu | 2026-10-12 | 一家不为人知的网络安全股！AI时代的隐藏赢家？ | https://www.jdbinvesting.com/tofu/WTxFy-TOFU | 10005 | 1 | 0 | 0 | 1 | — |
| 1414 | `a8f001fb3952e33b` | tofu | 2026-10-12 | 高盛转向看多！;微软芯片提速？;Meta新财路？麦当劳推新菜单！ | https://www.jdbinvesting.com/tofu/VCct7-TOFU | 7156 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 1415 | `8e29138fc6a06207` | whisper | 2026-10-13 | 【财报分析】史上第二好财报，为何股价还是反应平平？美投团队更新高盛的投资观点！ | https://www.jdbinvesting.com/whisper/GS/GS-RymIQ-W | 1411 | 0 | 0 | 0 | 0 | — |
| 1416 | `dcc42d3a868e75e9` | tofu | 2026-10-14 | 高盛到头了？;小摩开始收缩！;存储鬼故事？美股见底信号？ | https://www.jdbinvesting.com/tofu/iF839-TOFU | 7747 | 4 | 0 | 0 | 4 | — |
| 1417 | `50c02e86c857ba2e` | tofu | 2026-10-14 | 比台积电的确定性更高？深度分析一家没人听过的半导体巨头！现在是上车的好时候？ | https://www.jdbinvesting.com/tofu/kx36y-TOFU | 9609 | 0 | 0 | 0 | 0 | — |
| 1418 | `8f9b2b51668bb99e` | tofu | 2026-10-15 | 10月加息恐慌！;阿斯麦利好无效？;CoreWeave出大事了！ | https://www.jdbinvesting.com/tofu/vYGGk-TOFU | 5269 | 0 | 0 | 0 | 0 | — |
| 1419 | `86b46aad4bbe584f` | whisper | 2026-10-15 | ANET两天跌超9%！是基本面出问题了吗？ | https://www.jdbinvesting.com/whisper/ANET/ANET-cqw3D-W | 188 | 0 | 0 | 0 | 0 | — |
| 1420 | `e76ea4300501165f` | tofu | 2026-10-15 | 最稳的消费股跌了30%？一生一次的买入机会？没看懂这点，先别急着抄底！ | https://www.jdbinvesting.com/tofu/ptpfH-TOFU | 6809 | 2 | 0 | 0 | 2 | — |
| 1421 | `29c20f13917ed60e` | tofu | 2026-10-16 | 通胀越热美债越涨？;AI增速踩煞车？;台积电稳军心！苹果Meta居然联手？ | https://www.jdbinvesting.com/tofu/fIPBP-TOFU | 6832 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1422 | `45c64c83d48f5d51` | whisper | 2026-10-16 | 【财报分析】毛利率下降？没问题！管理层释放AI需求定心丸，稳定军心！ | https://www.jdbinvesting.com/whisper/TSM/TSM-HTO8v-W | 1657 | 0 | 0 | 0 | 0 | — |
| 1423 | `fb9ae5bde82a5e95` | whisper | 2026-10-16 | 特斯拉Roadster发布吸足了眼球！预示和SpaceX合并？接下来应该关注什么？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-PHKca-W | 686 | 0 | 0 | 0 | 0 | — |
| 1424 | `a879e726980ac4dd` | tofu | 2026-10-16 | （Excel估值模型可下载）Meta真实的价值到底是多少？美投模型算出Meta估值上限与下限！ —— 26年10月 | https://www.jdbinvesting.com/tofu/mum6m-TOFU | 5791 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1425 | `9cb55bf6e2a43af9` | tofu | 2026-10-17 | 美股出现恐慌！;特斯拉起飞！苹果还能涨？;谁担债务风险？沃仕鸽了？ | https://www.jdbinvesting.com/tofu/ayE8O-TOFU | 8669 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×4 |
| 1426 | `5ef5de7268acff45` | whisper | 2026-10-17 | 裁员加换帅，Netflix收入预期遭下调！爆款荒什么时候能解？ | https://www.jdbinvesting.com/whisper/NFLX/NFLX-bgUaY-W | 747 | 0 | 0 | 0 | 0 | — |
| 1427 | `069e984dc3952a62` | tofu | 2026-10-18 | 通胀失控，加息飙升，AI融资泡沫…危机集体爆发！美股扛不住了？ | https://www.jdbinvesting.com/tofu/OI4ms-TOFU | 7499 | 0 | 0 | 0 | 0 | — |
| 1428 | `b9097dbc753d8874` | tofu | 2026-10-19 | 一口气了解亚马逊（AMZN）—— 26年10月 | https://www.jdbinvesting.com/tofu/t7s5a-TOFU | 10658 | 0 | 0 | 0 | 0 | — |
| 1429 | `4353cb96469ac185` | tofu | 2026-10-19 | 一口气了解英伟达（NVDA）—— 26年10月 | https://www.jdbinvesting.com/tofu/awKc2-TOFU | 9778 | 0 | 0 | 0 | 0 | — |
| 1430 | `d3cc25c981a88901` | whisper | 2026-10-19 | 大摩称AWS被低估，亚马逊大涨5%！接下来的财报有好戏上演？ | https://www.jdbinvesting.com/whisper/AMZN/AMZN-D3zZ8-W | 401 | 0 | 0 | 0 | 0 | — |
| 1431 | `403a26cbdb3a64fd` | tofu | 2026-10-19 | 为何光通信板块总出大牛股？又为何说这两家公司最为受益？ | https://www.jdbinvesting.com/tofu/qEmrD-TOFU | 6986 | 0 | 0 | 0 | 0 | — |
| 1432 | `b7f1d7552c4de960` | tofu | 2026-10-19 | 马克思说没泡沫！;高盛押注CoreWeave？;亚马逊大涨！马斯克送礼物？ | https://www.jdbinvesting.com/tofu/c1YFh-TOFU | 7589 | 3 | 0 | 3 | 0 | timeframe / entry condition ×2; timeframe / entry condition / exit or stop ×1 |
| 1433 | `e223e0aa8583dd33` | whisper | 2026-10-20 | 【财报分析】Netflix下调指引！最苦的日子还没过去！？现在买Netflix是买什么逻辑？ | https://www.jdbinvesting.com/whisper/NFLX/NFLX-GCvyw-W | 1139 | 0 | 0 | 0 | 0 | — |
| 1434 | `b95e4afb351d8a3f` | whisper | 2026-10-20 | 【财报分析】SPCX，半年回本？ | https://www.jdbinvesting.com/whisper/SPCX/SPCX-b7tqI-W | 2106 | 0 | 0 | 0 | 0 | — |
| 1435 | `d48dd3cbeb6362fc` | tofu | 2026-10-21 | Anthropic越值钱越亏？;SpaceX半年回本？;奈飞盘后翻车！美股年底发力？ | https://www.jdbinvesting.com/tofu/gblFu-TOFU | 8457 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 1436 | `3758b5e76fe5aa05` | whisper | 2026-10-21 | 【财报分析】META，“Aggressively” | https://www.jdbinvesting.com/whisper/META/META-LVWdb-W | 1270 | 0 | 0 | 0 | 0 | — |
| 1437 | `04df2b7c66ac30ed` | whisper | 2026-10-21 | 【财报分析】特斯拉大砍开支！？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-PabgF-W | 994 | 0 | 0 | 0 | 0 | — |
| 1438 | `b06f832c1b0020ed` | tofu | 2026-10-22 | 算力供给过剩? Muse大成功！;特斯拉下调资本开支！;黄仁勋欧洲遭冷！ | https://www.jdbinvesting.com/tofu/0MDnY-TOFU | 7767 | 0 | 0 | 0 | 0 | — |
| 1439 | `3c505001594b24f4` | tofu | 2026-10-22 | Lumentum VS Coherent，光通信两强谁更值得买？一只像英伟达，另一只像AMD！ | https://www.jdbinvesting.com/tofu/8EiDt-TOFU | 8659 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1440 | `981e9bc36832c199` | whisper | 2026-10-22 | 今天为什么大跌？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-03iJb-W | 701 | 0 | 0 | 0 | 0 | — |
| 1441 | `bf7ba1f8a5cc10a7` | tofu | 2026-10-23 | 真凶不是油价？;明年翻身年？;黑客在抄答案！西部数据涨不动！ | https://www.jdbinvesting.com/tofu/uFZ41-TOFU | 6419 | 1 | 0 | 0 | 1 | — |
| 1442 | `0bead72d80f0ff22` | tofu | 2026-10-23 | 美投首个“Top 5”提前剧透！八只美股里谁能入选？没看完这期，先别急着调仓！ | https://www.jdbinvesting.com/tofu/UayRd-TOFU | 10746 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 1443 | `241f77ffb8f51813` | whisper | 2026-10-23 | PHP漏洞继续引爆网络安全板块，CRWD大涨8.6%！ | https://www.jdbinvesting.com/whisper/CRWD/CRWD-dw0D8-W | 358 | 0 | 0 | 0 | 0 | — |
| 1444 | `8546d97daff1eb46` | tofu | 2026-10-24 | 高盛算错了？;金融业裁员潮？;莫德纳叫好不叫座！ | https://www.jdbinvesting.com/tofu/7YdB5-TOFU | 7274 | 1 | 0 | 0 | 1 | — |
| 1445 | `6836d25b9acdf312` | tofu | 2026-10-24 | （Excel估值模型可下载）TSM真实的价值到底是多少？美投模型算出台积电估值上限与下限！ —— 26年10月 | https://www.jdbinvesting.com/tofu/uAXmG-TOFU | 5828 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1446 | `f2f17218dac39aa2` | tofu | 2026-10-25 | 11. Q&A精选回顾：林奇的方法今天还能用吗？自上而下法太难了怎么办？不在美国怎么选股？ | https://www.jdbinvesting.com/tofu/6bP7J-TOFU | 4226 | 1 | 0 | 0 | 1 | — |
| 1447 | `8d44bf9b0aaf6c45` | tofu | 2026-10-26 | 10. 什么是最适合你的选股法？三种选股方法比较 | https://www.jdbinvesting.com/tofu/fMjO8-TOFU | 2608 | 1 | 0 | 0 | 1 | — |
| 1448 | `6343bc7105833acf` | tofu | 2026-10-26 | 9. 量化选股法（下）：实战演示，量化基金经理教你如何找出好股票清单；附清单列表 | https://www.jdbinvesting.com/tofu/eEHAh-TOFU | 2047 | 1 | 0 | 0 | 1 | — |
| 1449 | `7492fffbca3256c5` | tofu | 2026-10-26 | 8. 量化选股法（上）：如何从几百只股票里挑出好公司 | https://www.jdbinvesting.com/tofu/VOGl4-TOFU | 5066 | 2 | 0 | 0 | 2 | — |
| 1450 | `91a10d3b1aa9595c` | tofu | 2026-10-26 | 7. 自上而下法（下）：实战演示，从一个趋势到一只好股票 | https://www.jdbinvesting.com/tofu/d6l6S-TOFU | 3003 | 1 | 0 | 0 | 1 | — |
| 1451 | `f2ebeeab347195ad` | tofu | 2026-10-26 | 6. 自上而下法（上）：如何通过大趋势找到最受益的公司？ | https://www.jdbinvesting.com/tofu/U3AzB-TOFU | 4215 | 2 | 0 | 1 | 1 | policy trade_case_study ×1 |
| 1452 | `718975bfb5175df5` | tofu | 2026-10-26 | 5. 简化选股法（下）：实战演示，彼得林奇的十倍股是怎么找到的？ | https://www.jdbinvesting.com/tofu/6Ozmr-TOFU | 2905 | 2 | 0 | 1 | 1 | policy trade_case_study ×1 |
| 1453 | `c0607a5004deb344` | tofu | 2026-10-26 | 4. 简化选股法（上）：如何快速找到自己能掌控的投资机会？ | https://www.jdbinvesting.com/tofu/Vy4zf-TOFU | 2541 | 1 | 0 | 0 | 1 | — |
| 1454 | `b6a34928f9b278d7` | tofu | 2026-10-26 | 3. 为什么散户可以靠正确的选股长期赚钱？ | https://www.jdbinvesting.com/tofu/NOKch-TOFU | 4848 | 0 | 0 | 0 | 0 | — |
| 1455 | `e4dda1b54fdf9514` | tofu | 2026-10-26 | 2. 为什么要想做好投资，必须要学会选股？ | https://www.jdbinvesting.com/tofu/YZWdZ-TOFU | 2089 | 1 | 0 | 0 | 1 | — |
| 1456 | `69929919e260fdd1` | tofu | 2026-10-26 | 1. 如何学好这门课？15天带你选中牛股、拿住牛股 | https://www.jdbinvesting.com/tofu/M0GWS-TOFU | 2136 | 1 | 0 | 0 | 1 | — |
| 1457 | `2502b453238f524f` | tofu | 2026-10-26 | 6. 成长股之父费雪的选股法则！ | https://www.jdbinvesting.com/tofu/FCKBO-TOFU | 5333 | 1 | 0 | 0 | 1 | — |
| 1458 | `3d18006b7bc1fcb5` | tofu | 2026-10-26 | 5. 为何说高风险不等于高回报？ | https://www.jdbinvesting.com/tofu/Cw5jD-TOFU | 3863 | 0 | 0 | 0 | 0 | — |
| 1459 | `d4c4bcdec01f3143` | tofu | 2026-10-26 | 4. 芒格最核心选股逻辑 - 能力圈法则！ | https://www.jdbinvesting.com/tofu/dEhqE-TOFU | 5602 | 1 | 0 | 0 | 1 | — |
| 1460 | `e3f62caeb680cb81` | tofu | 2026-10-26 | 3. 彼得林奇给普通散户的选股忠告！ | https://www.jdbinvesting.com/tofu/2joc5-TOFU | 3933 | 2 | 0 | 0 | 2 | — |
| 1461 | `8fac5b2a1861f216` | tofu | 2026-10-26 | 2. 直接抄作业！巴菲特的选股原则！ | https://www.jdbinvesting.com/tofu/jO5vN-TOFU | 4963 | 0 | 0 | 0 | 0 | — |
| 1462 | `62753dc27d7920b5` | tofu | 2026-10-26 | 1. 为什么我们要了解大师的选股智慧？ | https://www.jdbinvesting.com/tofu/Gbd8P-TOFU | 1056 | 0 | 0 | 0 | 0 | — |
| 1463 | `535581c0fea5a71b` | whisper | 2026-10-26 | 巴克莱上调评级，合并在12月前宣布？特斯拉大涨6% | https://www.jdbinvesting.com/whisper/TSLA/TSLA-8TLA4-W | 179 | 0 | 0 | 0 | 0 | — |
| 1464 | `dc75973ed1777864` | tofu | 2026-10-27 | 财报没惊喜，特斯拉却彻底变了？真正的大事在SpaceX！持有特斯拉的你，是走是留？时间：3个月 | https://www.jdbinvesting.com/tofu/oigov-TOFU | 5735 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1465 | `9f18692796d0c8c0` | tofu | 2026-10-27 | 扎马开始融资抢钱！;小云恐怕熬不过去？;推理降价谁来买单？ | https://www.jdbinvesting.com/tofu/Lkm35-TOFU | 6212 | 1 | 0 | 0 | 1 | — |
| 1466 | `6e43b8b48273d2a9` | whisper | 2026-10-27 | 受益于同行财报大超预期，Arista收涨5.5%！ | https://www.jdbinvesting.com/whisper/ANET/ANET-O4Xxz-W | 238 | 0 | 0 | 0 | 0 | — |
| 1467 | `c10861ab813b73e5` | whisper | 2026-10-27 | TEM大涨7%！AI制药这条线又热起来了？ | https://www.jdbinvesting.com/whisper/TEM/TEM-KqtHf-W | 91 | 0 | 0 | 0 | 0 | — |
| 1468 | `2e48deff816da0e6` | whisper | 2026-10-27 | 甲骨文连宣多项AI合作，股价涨超3%！终于有机会了？ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-hZrFw-W | 701 | 0 | 0 | 0 | 0 | — |
| 1469 | `3ad9b4a20199a3eb` | whisper | 2026-10-27 | 币圈拖累 Hood 财报，盘后大跌近 7%！ | https://www.jdbinvesting.com/whisper/HOOD/HOOD-qRfwb-W | 910 | 0 | 0 | 0 | 0 | — |
| 1470 | `cf3a5c54255088e4` | tofu | 2026-10-28 | 明天鸽声能响吗？甲骨文的逆袭？待嫁的特斯拉！谁还不爱喝可乐？ | https://www.jdbinvesting.com/tofu/wLd13-TOFU | 5701 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×2; timeframe / entry condition ×1 |
| 1471 | `3395651ccb375dee` | whisper | 2026-10-28 | 更新 HOOD财报解读 | https://www.jdbinvesting.com/whisper/HOOD/HOOD-E0pmZ-W | 619 | 0 | 0 | 0 | 0 | — |
| 1472 | `76c5c9fc435adf58` | whisper | 2026-10-28 | TEM连涨两天！Anthropic下场做药，AI制药这条线越来越热？ | https://www.jdbinvesting.com/whisper/TEM/TEM-n57DK-W | 234 | 0 | 0 | 0 | 0 | — |
| 1473 | `429f822c751230aa` | tofu | 2026-10-28 | CoreWeave违约风险正在上升！AI产业链会被波及吗？你的AI股需要担心吗？ | https://www.jdbinvesting.com/tofu/IkJci-TOFU | 10947 | 0 | 0 | 0 | 0 | — |
| 1474 | `b83a8fe3fa75d740` | whisper | 2026-10-28 | 甲骨文决定放缓资本开支！股价一度暴涨14%！到了可买入的时候了吗？ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-cZ0HY-W | 460 | 1 | 0 | 0 | 1 | — |
| 1475 | `b2261ffeb72e8316` | whisper | 2026-10-29 | 【财报快速分析】谷歌盘后大跌10%！搜索失速、AI回报看不清，还值得拿吗？ | https://www.jdbinvesting.com/whisper/GOOG/GOOG-Ukjhm-W | 2244 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1476 | `39a60801f8bef46d` | whisper | 2026-10-29 | 【财报快速分析】微软盘后涨近3%！Azure增速48%再加速！还能追高吗？ | https://www.jdbinvesting.com/whisper/MSFT/MSFT-KWznA-W | 2137 | 0 | 0 | 0 | 0 | — |
| 1477 | `66294d04b2b3675f` | tofu | 2026-10-29 | AI改变美联储？;甲骨文引领格局？;谷歌暴跌10%！微软稳如泰山！海力士提振信心！ | https://www.jdbinvesting.com/tofu/xEm5V-TOFU | 12709 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1478 | `68b885df8237144a` | whisper | 2026-10-30 | 【财报快速分析】AMZN，一生一次的机会？ | https://www.jdbinvesting.com/whisper/AMZN/AMZN-trTDj-W | 1355 | 0 | 0 | 0 | 0 | — |
| 1479 | `8f5ec6e0215aa414` | whisper | 2026-10-30 | 【财报快速分析】INTC，被炸了！ | https://www.jdbinvesting.com/whisper/INTC/INTC-pN3j0-W | 1552 | 0 | 0 | 0 | 0 | — |
| 1480 | `1255a916dbc23720` | tofu | 2026-10-30 | 美联储的两难！;亚马逊的机会？;英特尔被炸了！微软重演2017？ | https://www.jdbinvesting.com/tofu/ZjCij-TOFU | 7853 | 0 | 0 | 0 | 0 | — |
| 1481 | `e3c7c41199c496a4` | whisper | 2026-10-30 | 今天为什么大跌？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-AQIJ7-W | 673 | 0 | 0 | 0 | 0 | — |
| 1482 | `b8d00bfb210939ce` | tofu | 2026-10-30 | 美投首个“Top 5”提前剧透！八只美股里谁能入选？没看完这期，先别急着调仓！ | https://www.jdbinvesting.com/tofu/FvgTi-TOFU | 10746 | 0 | 0 | 0 | 0 | — |
| 1483 | `a893335028b75461` | tofu | 2026-10-30 | 美投首期Top 5来了！现在最值得买的5只美股是谁？排第一的你买了吗？ | https://www.jdbinvesting.com/tofu/nj1Q7-TOFU | 7979 | 3 | 0 | 1 | 2 | timeframe / entry condition ×1 |
| 1484 | `416f4cf62145e0db` | tofu | 2026-10-31 | AI股何时解压？;亚马逊借钱新招！;币安被偷63亿！AI巨星是垃圾级？黄金还能拿吗？ | https://www.jdbinvesting.com/tofu/0RYbL-TOFU | 6987 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1485 | `378267b9ebb4fc6d` | tofu | 2026-11-01 | 谷歌暴跌！市场到底在担心什么？短期压力结束了吗？持有谷歌的你，现在该怎么做？ | https://www.jdbinvesting.com/tofu/L4Nmn-TOFU | 9747 | 0 | 0 | 0 | 0 | — |
| 1486 | `7956b4f27596b729` | tofu | 2026-11-01 | 个人Agent横空出世！新一轮军备竞赛即将展开！AI又要变天了？ | https://www.jdbinvesting.com/tofu/3ZzIG-TOFU | 9082 | 0 | 0 | 0 | 0 | — |
| 1487 | `1a3869aae0c3cacb` | tofu | 2026-11-01 | Anthropic招股说明书特别节目之「为人类而生的蚂蚁」 | https://www.jdbinvesting.com/tofu/d7sNS-TOFU | 14563 | 1 | 0 | 0 | 1 | — |
| 1488 | `9333519016846c00` | tofu | 2026-11-02 | 8. 估值在实战中怎么用？ | https://www.jdbinvesting.com/tofu/5KuKO-TOFU | 7094 | 3 | 0 | 1 | 2 | policy trade_case_study ×1 |
| 1489 | `e460914c44938c2f` | tofu | 2026-11-02 | 7. 如何看懂估值 - 看懂好公司不够，还要看出好价格！ | https://www.jdbinvesting.com/tofu/jILW3-TOFU | 5238 | 0 | 0 | 0 | 0 | — |
| 1490 | `c32d69266fcf7ff5` | tofu | 2026-11-02 | 6. 选股中的一票否决权 - 管理层判断！ | https://www.jdbinvesting.com/tofu/5hAQC-TOFU | 6199 | 0 | 0 | 0 | 0 | — |
| 1491 | `330439951ebe8dc0` | tofu | 2026-11-02 | 5. 如何分析公司的财务健康 | https://www.jdbinvesting.com/tofu/KlGjc-TOFU | 4816 | 0 | 0 | 0 | 0 | — |
| 1492 | `226c3f46ca52acf1` | tofu | 2026-11-02 | 4. 如何快速分析公司的盈利模式 | https://www.jdbinvesting.com/tofu/toS24-TOFU | 3106 | 0 | 0 | 0 | 0 | — |
| 1493 | `ded8dafc083cc701` | tofu | 2026-11-02 | 3. 如何从零开始分析一个行业？ | https://www.jdbinvesting.com/tofu/wh6Zh-TOFU | 4024 | 0 | 0 | 0 | 0 | — |
| 1494 | `4b45cfa85a5d77ea` | tofu | 2026-11-02 | 2. 如何从零开始分析一家公司 | https://www.jdbinvesting.com/tofu/OAtFX-TOFU | 4559 | 0 | 0 | 0 | 0 | — |
| 1495 | `efca97142f30fec7` | tofu | 2026-11-02 | 1. 前言：发现好股票不等于能做决策！你必须要再做验证！ | https://www.jdbinvesting.com/tofu/qM8lh-TOFU | 1432 | 1 | 0 | 0 | 1 | — |
| 1496 | `c948a5602dedde2b` | tofu | 2026-11-02 | 7. 结语 | https://www.jdbinvesting.com/tofu/EOdz7-TOFU | 835 | 0 | 0 | 0 | 0 | — |
| 1497 | `341f64fff73e39be` | tofu | 2026-11-02 | 6. 如何正确地复盘投资？霍华德·马克斯最有价值的实战心法！ | https://www.jdbinvesting.com/tofu/NqM9E-TOFU | 6337 | 3 | 0 | 0 | 3 | — |
| 1498 | `6c36379a8551b16e` | tofu | 2026-11-02 | 5. 股灾来了怎么办？看投资大师当年的真实操作！ | https://www.jdbinvesting.com/tofu/imveQ-TOFU | 6377 | 0 | 0 | 0 | 0 | — |
| 1499 | `943f58c2e9062828` | tofu | 2026-11-02 | 4. 道理都懂，为什么还会亏钱？巴菲特点名的高手错误！ | https://www.jdbinvesting.com/tofu/JK5JT-TOFU | 4408 | 1 | 0 | 0 | 1 | — |
| 1500 | `f06519e1ad48d60f` | tofu | 2026-11-02 | 3. 为什么说选股高手的最终归宿是仓位管理？ | https://www.jdbinvesting.com/tofu/n8ufE-TOFU | 6494 | 0 | 0 | 0 | 0 | — |
| 1501 | `b044e8d99e4cd34b` | tofu | 2026-11-02 | 2. 实战中我都踩过哪些坑？一线投资者的风险应对经验 | https://www.jdbinvesting.com/tofu/0R2CP-TOFU | 23382 | 1 | 0 | 0 | 1 | — |
| 1502 | `cb560abcc6920393` | tofu | 2026-11-02 | 1. 前言：为什么选中牛股也不一定能赚到钱？ | https://www.jdbinvesting.com/tofu/fYLMF-TOFU | 1358 | 0 | 0 | 0 | 0 | — |
| 1503 | `016e6e7478bb6a6c` | whisper | 2026-11-02 | 【财报快速分析】EBITDA在27年稳了！TEM盘中一度涨超15%！现在还要追高吗？ | https://www.jdbinvesting.com/whisper/TEM/TEM-bZQD8-W | 1070 | 0 | 0 | 0 | 0 | — |
| 1504 | `ef61f5057ea2464e` | tofu | 2026-11-02 | 英伟达是老大，但这家芯片巨头凭什么更贵？下跌过后，它是抄底机会了吗？ | https://www.jdbinvesting.com/tofu/FY4M3-TOFU | 9417 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1505 | `0364995bda8b5f78` | whisper | 2026-11-02 | 英特尔又大跌9%！什么时候才能止跌？ | https://www.jdbinvesting.com/whisper/INTC/INTC-ajCjT-W | 104 | 0 | 0 | 0 | 0 | — |
| 1506 | `6e15f5f45072bca5` | whisper | 2026-11-02 | 【财报快速分析】AAPL，Only Apple Can Do | https://www.jdbinvesting.com/whisper/AAPL/AAPL-5MQDS-W | 1967 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1507 | `72241ef85c7fa464` | whisper | 2026-11-03 | ORCL，急不可耐？ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-F7sxI-W | 431 | 0 | 0 | 0 | 0 | — |
| 1508 | `df9046728ce729e2` | whisper | 2026-11-03 | 【财报快速分析】PLTR，通往老登之路 | https://www.jdbinvesting.com/whisper/PLTR/PLTR-Q3aEn-W | 1403 | 0 | 0 | 0 | 0 | — |
| 1509 | `9f480218b368e48e` | tofu | 2026-11-03 | 油价崩了！;Anthropic放缓？光与光的合作！;苹果供应链危机？PLTR通往老登之路！ | https://www.jdbinvesting.com/tofu/j5d4c-TOFU | 11148 | 0 | 0 | 0 | 0 | — |
| 1510 | `0a0d17ba49cf4a22` | whisper | 2026-11-03 | 【财报快速分析】SHOP，好学生没考出惊喜 | https://www.jdbinvesting.com/whisper/SHOP/SHOP-iz3MF-W | 464 | 0 | 0 | 0 | 0 | — |
| 1511 | `c3c8110a8ffbf888` | whisper | 2026-11-03 | ORCL，100亿增发获踊跃认购，股价反弹！ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-vU3up-W | 259 | 0 | 0 | 0 | 0 | — |
| 1512 | `1ef437d4577f258e` | whisper | 2026-11-03 | ANET，用业绩终止“AI 恐慌” | https://www.jdbinvesting.com/whisper/ANET/ANET-aH2TS-W | 573 | 0 | 0 | 0 | 0 | — |
| 1513 | `a8d3801341e5536e` | whisper | 2026-11-04 | 【财报快速分析】AMD，兑现的奖励 | https://www.jdbinvesting.com/whisper/AMD/AMD-JJplS-W | 1912 | 0 | 0 | 0 | 0 | — |
| 1514 | `efb8bcd4f3b2ae48` | tofu | 2026-11-04 | 年底冲8000？;坏消息出尽了？;AMD准备起飞！选举夜见真章！ | https://www.jdbinvesting.com/tofu/igQFs-TOFU | 7852 | 5 | 0 | 5 | 0 | timeframe / entry condition / exit or stop ×3; timeframe / entry condition ×1; timeframe / exit or stop ×1 |
| 1515 | `934f1e57d4d33502` | whisper | 2026-11-04 | 油价大跌带动电商股反弹，SHOP大涨7.3%！昨天跌过头了？ | https://www.jdbinvesting.com/whisper/SHOP/SHOP-1mUPm-W | 314 | 0 | 0 | 0 | 0 | — |
| 1516 | `65ae9d5fbf3c0b5c` | whisper | 2026-11-04 | 民主党横扫国会，美光大跌7%！AI基建要被卡住了？ | https://www.jdbinvesting.com/whisper/MU/MU-iz51u-W | 210 | 0 | 0 | 0 | 0 | — |
| 1517 | `50fe966628535d02` | tofu | 2026-11-05 | 财报全面超预期，微软却暗藏风险？为何说克制本身也是个雷？ | https://www.jdbinvesting.com/tofu/MEpLH-TOFU | 6905 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1518 | `bbe23be2e2fd06bc` | tofu | 2026-11-05 | 英特尔一天暴跌30%！市场到底在恐慌什么？现在是抄底的机会吗？ | https://www.jdbinvesting.com/tofu/OeD9e-TOFU | 7111 | 1 | 0 | 0 | 1 | — |
| 1519 | `5f0ab0b0f041946a` | tofu | 2026-11-05 | 川普的时代结束了！;蓝色浪潮席卷全美！;变天后的新机会！ | https://www.jdbinvesting.com/tofu/9R42x-TOFU | 5924 | 1 | 0 | 0 | 1 | — |
| 1520 | `28ca83346a718349` | whisper | 2026-11-05 | 民主党大胜，卡特彼勒大跌5%！AI基建要放缓了？ | https://www.jdbinvesting.com/whisper/CAT/CAT-SajyJ-W | 213 | 0 | 0 | 0 | 0 | — |
| 1521 | `defb33e77c1a4304` | whisper | 2026-11-05 | 今天为什么崩了？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-ElfG6-W | 272 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 1522 | `07f81fb79e259c5e` | tofu | 2026-11-05 | 民主党拿下两院，PLTR的政治红利要终结了？业绩再好也没用！持有PLTR的你，是走是留？ | https://www.jdbinvesting.com/tofu/2Fzve-TOFU | 6545 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1523 | `7320235638a3fccc` | tofu | 2026-11-05 | Meta为何突然被市场抛弃？一场豪赌背后，是机会还是陷阱？ | https://www.jdbinvesting.com/tofu/HzWi9-TOFU | 7796 | 0 | 0 | 0 | 0 | — |
| 1524 | `33976afadfe7938e` | tofu | 2026-11-06 | 美股为什么崩了？;美股的AI逻辑要崩了？;OpenAI开始自救！微软再次放弃Nscale合作！ | https://www.jdbinvesting.com/tofu/xVOTT-TOFU | 7071 | 5 | 0 | 5 | 0 | timeframe / entry condition / exit or stop ×5 |
| 1525 | `1ec02ff0e471c82f` | whisper | 2026-11-06 | 美投团队下调PLTR评级，从“积极”下调为“观察” | https://www.jdbinvesting.com/whisper/PLTR/PLTR-enkA8-W | 725 | 0 | 0 | 0 | 0 | — |
| 1526 | `f55e4c090e7d9f3e` | tofu | 2026-11-07 | （Excel估值模型可下载）TSLA真实的价值到底是多少？美投模型算出特斯拉估值上限与下限！ —— 26年11月 | https://www.jdbinvesting.com/tofu/srzDK-TOFU | 6260 | 2 | 0 | 2 | 0 | policy trade_case_study ×1; timeframe / entry condition ×1 |
| 1527 | `5c2df85bfca41f7f` | tofu | 2026-11-07 | （Excel估值模型可下载）GOOG真实的价值到底是多少？美投模型算出谷歌估值上限与下限！ —— 26年11月 | https://www.jdbinvesting.com/tofu/ZOSkP-TOFU | 5919 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1528 | `b22c224608ec75f0` | tofu | 2026-11-07 | 美国经济爆表？;Anthropic估值保卫战！;微软：下一个是谁！白宫喊话别慌！ | https://www.jdbinvesting.com/tofu/Kx6C4-TOFU | 5936 | 0 | 0 | 0 | 0 | — |
| 1529 | `dd72f042ced93019` | tofu | 2026-11-08 | 投资能赚钱，还做什么博主？业内人告诉你，如何筛选好博主！ | https://www.jdbinvesting.com/tofu/QEy28-TOFU | 5702 | 2 | 0 | 1 | 1 | policy trade_case_study ×1 |
| 1530 | `b1ff90f23770ac7c` | whisper | 2026-11-09 | 【财报分析】订单排到2030年，卡特彼勒财报后却大跌9%！现在该怎么看？ | https://www.jdbinvesting.com/whisper/CAT/CAT-RA6jn-W | 1318 | 0 | 0 | 0 | 0 | — |
| 1531 | `4ba6126e59c42cfc` | whisper | 2026-11-09 | 黄仁勋承认出轨，英伟达大跌5%！老黄会因此离开英伟达吗？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-qJH43-W | 395 | 0 | 0 | 0 | 0 | — |
| 1532 | `2ce540efddc255d6` | tofu | 2026-11-09 | 一口气了解礼来（LLY）—— 26年11月 | https://www.jdbinvesting.com/tofu/1e4bC-TOFU | 12404 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1533 | `b9fedbcce1438a37` | tofu | 2026-11-09 | 大盘下跌，亚马逊却大涨10%？中期选举最大赢家诞生！横盘一年，下一轮爆发来了？ | https://www.jdbinvesting.com/tofu/8jH8U-TOFU | 7787 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1534 | `e22465d097646900` | tofu | 2026-11-10 | 老黄的桃花劫！;美银高盛齐喊顶！;马总画大饼？和谈利好透支？ | https://www.jdbinvesting.com/tofu/lZT0Q-TOFU | 8740 | 3 | 0 | 3 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1; timeframe / exit or stop ×1 |
| 1535 | `0a0c14f789b264a4` | whisper | 2026-11-10 | 间谍门持续发酵，英伟达两天跌超10%！现在可以抄底了吗？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-PEIwh-W | 316 | 0 | 0 | 0 | 0 | — |
| 1536 | `2d40e9a74945c7ef` | whisper | 2026-11-10 | CPI超预期拖累高波动股，TEM盘中跌超5% | https://www.jdbinvesting.com/whisper/TEM/TEM-RzqfP-W | 135 | 0 | 0 | 0 | 0 | — |
| 1537 | `953edddf11145f38` | tofu | 2026-11-11 | 12月加息跑不掉？;史上最大IPO来了！;大摩警告存储周期！小云一哥还能买？ | https://www.jdbinvesting.com/tofu/5cHlz-TOFU | 8093 | 2 | 0 | 0 | 2 | — |
| 1538 | `a84b003de7b16a58` | whisper | 2026-11-11 | 发30美元特别分红，Costco涨1%！ | https://www.jdbinvesting.com/whisper/COST/COST-ioFJL-W | 306 | 0 | 0 | 0 | 0 | — |
| 1539 | `bee8c4fcb90ddee4` | whisper | 2026-11-11 | 黄仁勋CEO位置不保，美投团队紧急下调英伟达评级和目标价！ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-y0nzN-W | 604 | 0 | 0 | 0 | 0 | — |
| 1540 | `92eb098a7650bdc0` | tofu | 2026-11-11 | （Excel估值模型可下载）MSFT真实的价值到底是多少？美投模型算出微软估值上限与下限！ —— 26年11月 | https://www.jdbinvesting.com/tofu/PDiL3-TOFU | 5923 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1541 | `fb871202543a7fad` | tofu | 2026-11-11 | （Excel估值模型可下载）AMZN真实的价值到底是多少？美投模型算出亚马逊估值上限与下限！ —— 26年11月 | https://www.jdbinvesting.com/tofu/doZGc-TOFU | 6246 | 2 | 0 | 2 | 0 | timeframe / entry condition ×2 |
| 1542 | `3b901d5ee5b5fca2` | tofu | 2026-11-12 | 一口气了解麦当劳（MCD）—— 26年11月 | https://www.jdbinvesting.com/tofu/9VoSA-TOFU | 11397 | 0 | 0 | 0 | 0 | — |
| 1543 | `24be63a6cb92c659` | tofu | 2026-11-12 | 老黄黄了！;软银押错宝？;AI订票被禁了！ | https://www.jdbinvesting.com/tofu/50D0e-TOFU | 5914 | 2 | 0 | 1 | 1 | timeframe / entry condition / exit or stop ×1 |
| 1544 | `3c8f56b40b2896b9` | whisper | 2026-11-12 | 黄仁勋正式辞职！英伟达盘前大跌10%，没有黄仁勋的英伟达还值得投资吗？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-kIktV-W | 279 | 0 | 0 | 0 | 0 | — |
| 1545 | `8bcae3b4db909abb` | tofu | 2026-11-12 | （Excel估值模型可下载）PLTR真实的价值到底是多少？美投模型算出Palantir估值上限与下限！ —— 26年11月 | https://www.jdbinvesting.com/tofu/D2kng-TOFU | 5598 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1546 | `1ace5e7343d9af0d` | tofu | 2026-11-12 | 招股书更新篇：Anthropic估值比预期更低？谷歌英伟达却抢着当股东！散户还有机会吗？ | https://www.jdbinvesting.com/tofu/DN6nU-TOFU | 7809 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 1547 | `6694bcef0a1a0f1b` | tofu | 2026-11-13 | 老黄谢幕谁接棒？;Nebius错在哪？;数据中心画大饼！川普又变卦了？传奇大师看AI泡沫！ | https://www.jdbinvesting.com/tofu/MWeEU-TOFU | 6627 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1548 | `76fd0f17ac3be984` | whisper | 2026-11-13 | 黄仁勋回归呼声+获利了结，AMD大跌近10%！ | https://www.jdbinvesting.com/whisper/AMD/AMD-zFrUu-W | 412 | 0 | 0 | 0 | 0 | — |
| 1549 | `3e1a2906564d86ca` | tofu | 2026-11-14 | 上市以来最强一季！黄仁勋辞职，ANET的机会更大了？现在还值得投资吗？ | https://www.jdbinvesting.com/tofu/qKC3a-TOFU | 5329 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1550 | `993dcea4a06914bf` | tofu | 2026-11-14 | 老黄被人搞了？;贝森特甩锅！;亚马逊强封OpenAI！微软宕机引不安？ | https://www.jdbinvesting.com/tofu/rHinH-TOFU | 8462 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1551 | `6ab149377627aaf6` | tofu | 2026-11-15 | 没有黄仁勋的英伟达，还值得投资吗？ | https://www.jdbinvesting.com/tofu/mFIs6-TOFU | 7141 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 1552 | `d429a0e857b5ef40` | whisper | 2026-11-16 | 今天为什么大跌？ | https://www.jdbinvesting.com/whisper/QQQ/QQQ-IgQ3J-W | 455 | 0 | 0 | 0 | 0 | — |
| 1553 | `fc07d18a8ed2cd38` | tofu | 2026-11-16 | 暴跌40%后，这家芯片巨头最差的时候要过去了？现在是不是布局的好时机？ | https://www.jdbinvesting.com/tofu/OXDTQ-TOFU | 6321 | 1 | 0 | 0 | 1 | — |
| 1554 | `29a19888c126798d` | tofu | 2026-11-17 | 算力热潮转向了？;航天史第一次！;高盛：盈利增速腰斩！伯克希尔买了啥？ | https://www.jdbinvesting.com/tofu/3Gpwr-TOFU | 8464 | 3 | 0 | 1 | 2 | timeframe / entry condition ×1 |
| 1555 | `4cbca255b597cd81` | whisper | 2026-11-17 | 黄仁勋发帖表示愿意回归，英伟达股价反弹3%！老黄真要回来啦？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-nyLNO-W | 468 | 0 | 0 | 0 | 0 | — |
| 1556 | `8b5f0befa4c27ede` | whisper | 2026-11-18 | 【财报初步分析】英伟达盘后涨近4%！董事会明确不让黄仁勋回归！之后怎么办？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-nBmeR-W | 1548 | 0 | 0 | 0 | 0 | — |
| 1557 | `b40fe49f89690a25` | tofu | 2026-11-18 | 首个无黄仁勋的财报！;消费还能撑多久？;大摩看8700点！GPT6.2来了！ | https://www.jdbinvesting.com/tofu/9TeWp-TOFU | 7213 | 2 | 0 | 1 | 1 | timeframe / entry condition ×1 |
| 1558 | `45da24d490590977` | tofu | 2026-11-18 | 一口气了解特斯拉（TSLA）—— 26年11月 | https://www.jdbinvesting.com/tofu/thtou-TOFU | 12511 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1559 | `149b6d5ae4b511b3` | whisper | 2026-11-18 | 网络安全股集体大涨，CRWD涨近8%！发生了什么？ | https://www.jdbinvesting.com/whisper/CRWD/CRWD-bLAGj-W | 288 | 0 | 0 | 0 | 0 | — |
| 1560 | `6d3edce442df8772` | whisper | 2026-11-18 | Anthropic IPO定在$83美元，1.5万亿市值！后续怎么看？ | https://www.jdbinvesting.com/whisper/ANT/ANT-BHudk-W | 698 | 1 | 0 | 0 | 1 | — |
| 1561 | `60e791696a326aaf` | tofu | 2026-11-19 | 12月加息50基点？;ANT明天追不追？;抄底信号还差什么？租金断了谁还贷？ | https://www.jdbinvesting.com/tofu/w6259-TOFU | 5784 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×5; timeframe / entry condition ×1 |
| 1562 | `295900196cfce369` | whisper | 2026-11-19 | Intel 股价大涨8%，发生了什么？ | https://www.jdbinvesting.com/whisper/INTC/INTC-ylOlQ-W | 189 | 0 | 0 | 0 | 0 | — |
| 1563 | `4e2d0d93366d24ac` | whisper | 2026-11-19 | 昨天刚涨今天遭做空，AMD盘中一度大跌超10%！ | https://www.jdbinvesting.com/whisper/AMD/AMD-2SX2I-W | 432 | 0 | 0 | 0 | 0 | — |
| 1564 | `0c54208d00b1aaee` | whisper | 2026-11-19 | 今天大跌，是市场恐慌还是另有隐情？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-VBhUH-W | 519 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1565 | `f954fe0b0dd0af33` | whisper | 2026-11-19 | 刚拿下阿斯利康2亿美元，TEM今天却跌近6%！这公司还要投资吗？ | https://www.jdbinvesting.com/whisper/TEM/TEM-7GBfv-W | 462 | 0 | 0 | 0 | 0 | — |
| 1566 | `7dce13f70e0a3fcd` | tofu | 2026-11-19 | AI第一股，护城河却岌岌可危？ANT到底能领先多久？想长期投资ANT，它的护城河你必须了解。 | https://www.jdbinvesting.com/tofu/oirk1-TOFU | 11562 | 0 | 0 | 0 | 0 | — |
| 1567 | `5b19b1a970d49003` | tofu | 2026-11-20 | ANT涨吐了一半！;科技股要回血？;AMD被做空了！沃尔玛的新财路？谷歌模型翻身了？ | https://www.jdbinvesting.com/tofu/2s47h-TOFU | 7523 | 6 | 0 | 6 | 0 | timeframe / entry condition / exit or stop ×5; timeframe / exit or stop ×1 |
| 1568 | `144407c0583b5f77` | whisper | 2026-11-20 | 别慌！别慌！别慌！ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-BxG3P-W | 197 | 0 | 0 | 0 | 0 | — |
| 1569 | `9953d6a7442e6f2a` | tofu | 2026-11-21 | AI锁国时代来了？;英伟达被SEC盯上！;反弹只是死猫跳？大空头要收手了？ | https://www.jdbinvesting.com/tofu/h6Nfr-TOFU | 6478 | 8 | 0 | 8 | 0 | timeframe / entry condition / exit or stop ×6; policy trade_case_study ×1; timeframe / entry condition ×1 |
| 1570 | `047f11f2896901bc` | tofu | 2026-11-22 | 最担心的来了！AI泡沫破裂？美股还有救吗？ | https://www.jdbinvesting.com/tofu/UGcG2-TOFU | 7170 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1571 | `381eeb8345016120` | whisper | 2026-11-23 | 天大利好！黄仁勋正式回归！英伟达暴涨超30%，投资性价比骤升 | https://www.jdbinvesting.com/whisper/NVDA/NVDA-zBqhh-W | 578 | 0 | 0 | 0 | 0 | — |
| 1572 | `94bc867fe619c87f` | whisper | 2026-11-23 | 老黄回归，市场暴涨！我对后续市场及重要个股 | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-SvSjP-W | 651 | 0 | 0 | 0 | 0 | — |
| 1573 | `76acad6a86c9e7e4` | whisper | 2026-11-23 | CRWD 财报炸裂，股价跳水！ | https://www.jdbinvesting.com/whisper/CRWD/CRWD-UHK8X-W | 854 | 0 | 0 | 0 | 0 | — |
| 1574 | `e2789f26829a71dc` | tofu | 2026-11-24 | AI电力龙头出现了难得的抄底机会？这会是接飞刀吗？历史早已给出答案！ | https://www.jdbinvesting.com/tofu/rqSLy-TOFU | 8976 | 0 | 0 | 0 | 0 | — |
| 1575 | `6cceb1489e52b2a9` | tofu | 2026-11-24 | 黄仁勋回归，英伟达还能涨50%？美投模型算出黄仁勋归来后英伟达的合理价格！ | https://www.jdbinvesting.com/tofu/NPF4j-TOFU | 6839 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1576 | `e8f01c45c70f9f69` | tofu | 2026-11-24 | 老黄救活AI行情！;最大卖压消失了？;大摩喊进场了?网安史上最大收购！ | https://www.jdbinvesting.com/tofu/OM5Vs-TOFU | 8609 | 5 | 0 | 1 | 4 | policy trade_case_study ×1 |
| 1577 | `faeeb905c26fdef3` | whisper | 2026-11-24 | 投行下调美光目标价，从1700砍到775！美光今天盘中跌超10%！现在够便宜了吗？ | https://www.jdbinvesting.com/whisper/MU/MU-OLFXT-W | 620 | 0 | 0 | 0 | 0 | — |
| 1578 | `a6bbab140663ad05` | whisper | 2026-11-24 | 黄仁勋称不需要接班计划、国会继续追查，股价回吐近6%！现在还能抄底吗？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-TZ4aN-W | 288 | 0 | 0 | 0 | 0 | — |
| 1579 | `eaf8bd1a2aa72b24` | whisper | 2026-11-24 | Anthropic跌6.5%跌破83美元发行价！史上最大IPO为何这么快失宠？ | https://www.jdbinvesting.com/whisper/ANT/ANT-FFKXh-W | 714 | 2 | 0 | 0 | 2 | — |
| 1580 | `c3a9309a29d9798d` | tofu | 2026-11-25 | 大摩喊冲美银喊等！;美债现在能买吗？;卖在老黄回归前！最大IPO破发了！ | https://www.jdbinvesting.com/tofu/VbD4W-TOFU | 6528 | 8 | 0 | 8 | 0 | timeframe / entry condition / exit or stop ×7; timeframe ×1 |
| 1581 | `1413392f1ea161bd` | whisper | 2026-11-25 | 三大风险集中出现！美股到底在害怕什么？我们的观点来了！ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-Hyr3t-W | 1147 | 0 | 0 | 0 | 0 | — |
| 1582 | `81d8944b167bce63` | tofu | 2026-11-25 | 三重因素导致市场大跌！本次大跌是机会还是陷阱？ | https://www.jdbinvesting.com/tofu/eKnDQ-TOFU | 3323 | 0 | 0 | 0 | 0 | — |
| 1583 | `98a7f61f34f37ca5` | tofu | 2026-11-25 | 【周二直播回放】黄仁勋回归后，美股何时见底？我现在看好什么股票？ | https://www.jdbinvesting.com/tofu/gWBr1-TOFU | 409 | 0 | 0 | 0 | 0 | — |
| 1584 | `92f4925fb6deec98` | tofu | 2026-11-26 | 英伟达芯片没人要？;通胀又失控了？;关税卷土重来！怀旧也能赚钱？ | https://www.jdbinvesting.com/tofu/ODoGL-TOFU | 7412 | 0 | 0 | 0 | 0 | — |
| 1585 | `495294d283ad0d3b` | tofu | 2026-11-27 | 每周买张Call，20年后能赚多少钱？ | https://www.jdbinvesting.com/tofu/TF25J-TOFU | 4086 | 4 | 0 | 1 | 3 | timeframe / entry condition / exit or stop ×1 |
| 1586 | `1cab1fe3e1a71268` | tofu | 2026-11-27 | 一口气了解AMD —— 26年11月 | https://www.jdbinvesting.com/tofu/8YLLX-TOFU | 7935 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 1587 | `eac4f04167ee7d24` | tofu | 2026-11-28 | 台积电的轮回 | https://www.jdbinvesting.com/tofu/CKdaI-TOFU | 3391 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1588 | `20aec4c5392eca8d` | tofu | 2026-11-29 | 现在竟和18年一模一样？当年美股一路跌到平安夜！最糟的还没来？ | https://www.jdbinvesting.com/tofu/rMzfX-TOFU | 7883 | 0 | 0 | 0 | 0 | — |
| 1589 | `e9cfdabdda43da13` | tofu | 2026-11-30 | 一口气了解谷歌（GOOGL） —— 26年11月 | https://www.jdbinvesting.com/tofu/Bnuij-TOFU | 10420 | 0 | 0 | 0 | 0 | — |
| 1590 | `18d4fdfa45dd3028` | tofu | 2026-11-30 | 一口气了解亚马逊（AMZN） —— 26年11月 | https://www.jdbinvesting.com/tofu/bnUTC-TOFU | 10901 | 0 | 0 | 0 | 0 | — |
| 1591 | `1fa7548ca15796ac` | tofu | 2026-11-30 | 一口气了解Meta（META） —— 26年11月 | https://www.jdbinvesting.com/tofu/ymeuM-TOFU | 11369 | 0 | 0 | 0 | 0 | — |
| 1592 | `4fdf6c2bcfa3eb00` | tofu | 2026-11-30 | 市场大乱！谁逆势上涨，谁遭下调？特斯拉、英伟达、PLTR迎来大分化！ | https://www.jdbinvesting.com/tofu/0GVfI-TOFU | 13339 | 4 | 0 | 4 | 0 | timeframe / entry condition ×2; timeframe / entry condition / exit or stop ×2 |
| 1593 | `0ddcf80dd8909f27` | whisper | 2026-11-30 | RSA加密被AI破解的传闻发酵，网络安全股集体大涨，CRWD涨8%！加密真被破了吗？ | https://www.jdbinvesting.com/whisper/CRWD/CRWD-QCPeN-W | 559 | 0 | 0 | 0 | 0 | — |
| 1594 | `b8de9aa3c2447f5c` | whisper | 2026-11-30 | 谷歌真做出了RSI？股价大涨超7%！模型能力的担忧开始缓解了？ | https://www.jdbinvesting.com/whisper/GOOG/GOOG-jrlZh-W | 562 | 0 | 0 | 0 | 0 | — |
| 1595 | `413bc1885c351bfb` | tofu | 2026-12-01 | 年底牛市要来了？;AI天才的万亿预言！;ANT以退为进？谷歌的逆袭！ | https://www.jdbinvesting.com/tofu/53Y6V-TOFU | 8366 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1596 | `428f7d05712210d7` | tofu | 2026-12-01 | 网络安全史上最大收购！Crowdstrike在下一盘大棋？ | https://www.jdbinvesting.com/tofu/hiulr-TOFU | 7486 | 1 | 0 | 0 | 1 | — |
| 1597 | `61fc8988c4498054` | whisper | 2026-12-01 | 黄仁勋首轮国会质询没出大事，英伟达涨2.7%！接下来要关注什么？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-kpMq5-W | 704 | 0 | 0 | 0 | 0 | — |
| 1598 | `7418776e2371c29c` | whisper | 2026-12-02 | 英伟达CFO称云厂商订单超2.5万亿美元！先别太兴奋，这个数字有猫腻！ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-F2yLa-W | 736 | 0 | 0 | 0 | 0 | — |
| 1599 | `fd4ab57160fa5f43` | whisper | 2026-12-02 | SpaceX要装4.3吉瓦燃料电池！BE两天大涨近四成，产能跟得上吗？ | https://www.jdbinvesting.com/whisper/BE/BE-NP6xX-W | 723 | 0 | 0 | 0 | 0 | — |
| 1600 | `33dc7f1293053517` | tofu | 2026-12-02 | 一个时代落幕了！;英伟达要变国企？;年末轧空要来了？BE两天暴涨近四成！衰退担忧解除了？ | https://www.jdbinvesting.com/tofu/I95rl-TOFU | 9235 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×1; timeframe / exit or stop ×1 |
| 1601 | `eb70a382b80c50e0` | tofu | 2026-12-02 | 最被低估的半导体龙头？介绍一家不为人知的好公司！ | https://www.jdbinvesting.com/tofu/s5IBH-TOFU | 8885 | 1 | 0 | 0 | 1 | — |
| 1602 | `e3fa84b57ea548e0` | whisper | 2026-12-02 | ANT，开始积累 | https://www.jdbinvesting.com/whisper/ANT/ANT-rezXm-W | 588 | 0 | 0 | 0 | 0 | — |
| 1603 | `283250b22897ca8d` | tofu | 2026-12-03 | AI时代投资3大配置！;马斯克盯上存储？;蚂蚁护城河更深？老客戶为AI买单！ | https://www.jdbinvesting.com/tofu/IzpZE-TOFU | 6112 | 0 | 0 | 0 | 0 | — |
| 1604 | `f64c793f5b33c103` | whisper | 2026-12-03 | 【财报初步分析】产品收入连续四季加速，Snowflake盘后大涨8%！现在还能追吗？ | https://www.jdbinvesting.com/whisper/SNOW/SNOW-J3WoL-W | 686 | 0 | 0 | 0 | 0 | — |
| 1605 | `36d7b48f48d620d4` | whisper | 2026-12-03 | CRWD大涨13.5%！AI密码学新发现，网安板块迎来红利？ | https://www.jdbinvesting.com/whisper/CRWD/CRWD-LPYpU-W | 460 | 0 | 0 | 0 | 0 | — |
| 1606 | `6310b5d15ca17641` | tofu | 2026-12-03 | 医疗股王ISRG暴跌30%！基本面发生变化了吗？看懂这点再出手！ | https://www.jdbinvesting.com/tofu/IcNQo-TOFU | 9997 | 3 | 0 | 3 | 0 | timeframe / entry condition / exit or stop ×3 |
| 1607 | `fb7332ffa1c4a4f9` | whisper | 2026-12-03 | 资金躲避英伟达风险，AMD大涨7%！ | https://www.jdbinvesting.com/whisper/AMD/AMD-7dWBE-W | 380 | 0 | 0 | 0 | 0 | — |
| 1608 | `da44efa96a4653ad` | whisper | 2026-12-04 | 老黄两天被追问15个小时，英伟达只跌0.8%！最坏的时候过去了吗？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-XY0Cl-W | 802 | 0 | 0 | 0 | 0 | — |
| 1609 | `6943013b16d4ee10` | tofu | 2026-12-04 | 比特币还安全吗？;老黄硬扛国会！;高盛提醒要谨慎！存储涨价到头？ | https://www.jdbinvesting.com/tofu/kXv5u-TOFU | 5270 | 0 | 0 | 0 | 0 | — |
| 1610 | `445722b8758a1431` | whisper | 2026-12-04 | OpenAI不增长了！AI交易面临重大挑战！AI股还能投吗？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-DVVEY-W | 941 | 0 | 0 | 0 | 0 | — |
| 1611 | `f4053e95ec247849` | whisper | 2026-12-04 | 英伟达推迟提交10Q，股价跌超8%！英伟达真有见不得人的事？这股票还能持有吗？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-c6hag-W | 243 | 0 | 0 | 0 | 0 | — |
| 1612 | `c1bf2b9aab82f220` | tofu | 2026-12-04 | 【紧急加更】OpenAI不增长了！AI交易面临重大挑战？你的投资该怎么办？ | https://www.jdbinvesting.com/tofu/uyumJ-TOFU | 3867 | 0 | 0 | 0 | 0 | — |
| 1613 | `39b30c41c9791681` | tofu | 2026-12-04 | 一口气了解Bloom Energy（BE） —— 26年12月 | https://www.jdbinvesting.com/tofu/HP2aU-TOFU | 9444 | 0 | 0 | 0 | 0 | — |
| 1614 | `983f93f01853f36f` | tofu | 2026-12-05 | 非农爆雷了！;OpenAI也爆雷了？;AI编程最赚钱？海力士不玩了！ | https://www.jdbinvesting.com/tofu/h68VR-TOFU | 7606 | 0 | 0 | 0 | 0 | — |
| 1615 | `cd4d14b2d72edd12` | tofu | 2026-12-06 | 5笔投资，看懂巴菲特的一生！ | https://www.jdbinvesting.com/tofu/6Mwb3-TOFU | 8612 | 2 | 0 | 0 | 2 | — |
| 1616 | `7f95ece3dfd88bc5` | whisper | 2026-12-07 | 特斯拉与SpaceX终止合并谈判，股价大跌近12%！特斯拉还能投资吗？ | https://www.jdbinvesting.com/whisper/TSLA/TSLA-4UuVL-W | 183 | 0 | 0 | 0 | 0 | — |
| 1617 | `f5a0beae9893b693` | whisper | 2026-12-07 | 调查还在深入，英伟达今天再跌5%！股东还要等多久？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-XCOGO-W | 588 | 0 | 0 | 0 | 0 | — |
| 1618 | `a0065cdff090dca1` | whisper | 2026-12-07 | 密码学利好退潮，CRWD大跌8%！跌多了还是跌对了？ | https://www.jdbinvesting.com/whisper/CRWD/CRWD-uLObN-W | 469 | 0 | 0 | 0 | 0 | — |
| 1619 | `9732384298a22229` | whisper | 2026-12-07 | SHOP大涨7%！AI购物能撑起多大想象空间？ | https://www.jdbinvesting.com/whisper/SHOP/SHOP-vUkLi-W | 540 | 0 | 0 | 0 | 0 | — |
| 1620 | `fb7057f08870629f` | whisper | 2026-12-07 | Muse三个月铺到欧盟，Meta逆势上涨近5%！现在还能追吗？ | https://www.jdbinvesting.com/whisper/META/META-ezPoW-W | 360 | 0 | 0 | 0 | 0 | — |
| 1621 | `e276bcb05d47fd12` | tofu | 2026-12-08 | 大摩美银唱反调！;自己人谈不拢？;微软换到防守位！谁来给小云兜底？ | https://www.jdbinvesting.com/tofu/rAqMo-TOFU | 7390 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×1; timeframe / exit or stop ×1 |
| 1622 | `8dfa0d74121f26da` | tofu | 2026-12-08 | 一口气了解直觉外科（ISRG） —— 26年12月 | https://www.jdbinvesting.com/tofu/cEFjg-TOFU | 8970 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1623 | `f31972311b706e89` | tofu | 2026-12-08 | （Excel估值模型可下载）Anthropic真实的价值到底是多少？美投模型算出Anthropic估值上限与下限！ —— 26年12月 | https://www.jdbinvesting.com/tofu/cmThT-TOFU | 8824 | 1 | 0 | 0 | 1 | — |
| 1624 | `60f01f2c36b5a876` | tofu | 2026-12-09 | AI能撑住美股吗？;OpenAI回血了？;年度最强板块！微软不当第一了！ | https://www.jdbinvesting.com/tofu/NIZGC-TOFU | 5828 | 0 | 0 | 0 | 0 | — |
| 1625 | `e9d777591deecfee` | whisper | 2026-12-09 | CHIPS法案回购限制到期！美光盘中大涨超10%！股价会见底吗？ | https://www.jdbinvesting.com/whisper/MU/MU-5Kper-W | 360 | 0 | 0 | 0 | 0 | — |
| 1626 | `979ee27cc11423a9` | whisper | 2026-12-09 | 美联储加息25个基点，点阵图释放27年鹰派信号！圣诞行情还能期待吗？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-66zSb-W | 1050 | 0 | 0 | 0 | 0 | — |
| 1627 | `45038e8ee539d081` | whisper | 2026-12-09 | HOOD大涨7%！密码学恐慌过去了吗？ | https://www.jdbinvesting.com/whisper/HOOD/HOOD-5b2ub-W | 340 | 0 | 0 | 0 | 0 | — |
| 1628 | `b2266329ebff4646` | tofu | 2026-12-09 | 【紧急加更】美联储比预期更鹰！明年还要大幅加息？圣诞行情还可以期待吗？ | https://www.jdbinvesting.com/tofu/fHwD2-TOFU | 3323 | 0 | 0 | 0 | 0 | — |
| 1629 | `580c61cdfeb63522` | whisper | 2026-12-10 | 英伟达终于交了10Q！老黄现在稳了吗？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-C9YQy-W | 2069 | 0 | 0 | 0 | 0 | — |
| 1630 | `b31971a196cff6a3` | whisper | 2026-12-10 | 【财报快速分析】AI目标再上调，博通盘后涨4%！抄底机会终于来了？ | https://www.jdbinvesting.com/whisper/AVGO/AVGO-LPlmA-W | 1124 | 0 | 0 | 0 | 0 | — |
| 1631 | `cd58d34437d4da02` | tofu | 2026-12-10 | 比特币遭遇史上最大危机？AI真能破解它的密码吗？ | https://www.jdbinvesting.com/tofu/RQVVE-TOFU | 9315 | 1 | 0 | 1 | 0 | timeframe ×1 |
| 1632 | `3a77e7a2db5a77ab` | tofu | 2026-12-10 | 美联储放大招！;英伟达稳了！;博通又上调AI指引！大模型大洗牌？ | https://www.jdbinvesting.com/tofu/eqW8Z-TOFU | 8774 | 0 | 0 | 0 | 0 | — |
| 1633 | `8685e35656bfca7e` | tofu | 2026-12-10 | 一口气了解Anthropic（ANT） —— 26年12月 | https://www.jdbinvesting.com/tofu/kIzlr-TOFU | 12587 | 0 | 0 | 0 | 0 | — |
| 1634 | `7c3bd5daec52909f` | whisper | 2026-12-10 | BE大跌7%，实际上是被错杀了？所以这是买入机会了吗？ | https://www.jdbinvesting.com/whisper/BE/BE-d4Rje-W | 276 | 0 | 0 | 0 | 0 | — |
| 1635 | `692da805205adfc1` | whisper | 2026-12-10 | 投行给出最低目标价，TEM大跌12%！ | https://www.jdbinvesting.com/whisper/TEM/TEM-gYuV0-W | 300 | 1 | 0 | 0 | 1 | — |
| 1636 | `030d4c0000da6456` | tofu | 2026-12-11 | 美联储内讧了？;小云要卖家产？;高盛喊AI通缩！美债6%反是好事？ | https://www.jdbinvesting.com/tofu/X4gRY-TOFU | 5932 | 0 | 0 | 0 | 0 | — |
| 1637 | `138e2a58f9bf0dbb` | whisper | 2026-12-11 | MU上涨6.6%！市场情绪明显在改善，回购这么有效吗？ | https://www.jdbinvesting.com/whisper/MU/MU-eADU9-W | 162 | 0 | 0 | 0 | 0 | — |
| 1638 | `e7947389d2019e7f` | whisper | 2026-12-11 | 广告主全跑Meta里去了！股价大涨5%！Meta下一波上涨要来了？ | https://www.jdbinvesting.com/whisper/META/META-wYI2J-W | 201 | 0 | 0 | 0 | 0 | — |
| 1639 | `21a24d697d7a60ae` | tofu | 2026-12-11 | 一口气了解英伟达（NVDA） —— 26年12月 | https://www.jdbinvesting.com/tofu/zlSIz-TOFU | 10575 | 0 | 0 | 0 | 0 | — |
| 1640 | `53e35689fb9957e2` | tofu | 2026-12-12 | 油价迎来转机？;卖铲人出大事？;最理想剧本来了！美股没人接盘？ | https://www.jdbinvesting.com/tofu/YRrvv-TOFU | 7943 | 2 | 0 | 0 | 2 | — |
| 1641 | `12e23509e1a9caf1` | whisper | 2026-12-12 | 软件股再遭抛售，SNOW跌5%！AI替代担忧又来了？ | https://www.jdbinvesting.com/whisper/SNOW/SNOW-F69LL-W | 249 | 0 | 0 | 0 | 0 | — |
| 1642 | `ecb77e3d9653d996` | whisper | 2026-12-12 | SHOP大涨10%！Meta带火AI购物，又赶上指数调仓。Shopify真要起飞？ | https://www.jdbinvesting.com/whisper/SHOP/SHOP-LZCny-W | 239 | 0 | 0 | 0 | 0 | — |
| 1643 | `99f8fdfd1b073b81` | tofu | 2026-12-13 | 美联储在憋什么大招？美股迎来关键转折！你该如何应对？ | https://www.jdbinvesting.com/tofu/50odd-TOFU | 6976 | 0 | 0 | 0 | 0 | — |
| 1644 | `f26cb55f3061381a` | tofu | 2026-12-14 | AI正在摧毁现代密码学！但网络安全股确定性受益？哪家公司最有机会？ | https://www.jdbinvesting.com/tofu/nWp5d-TOFU | 5901 | 0 | 0 | 0 | 0 | — |
| 1645 | `cc45798fe7190df6` | whisper | 2026-12-15 | 【财报快速分析】甲骨文烧钱破纪录！最糟糕的时候过去了吗？ | https://www.jdbinvesting.com/whisper/ORCL/ORCL-XrU1X-W | 942 | 1 | 0 | 0 | 1 | — |
| 1646 | `22aee9ea70346bb3` | tofu | 2026-12-15 | 再跌就是买点？;奥特曼急了！;甲骨文烧钱破纪录！ANT还能涨多少？ | https://www.jdbinvesting.com/tofu/iKa8V-TOFU | 7496 | 4 | 0 | 4 | 0 | timeframe / entry condition ×2; timeframe / entry condition / exit or stop ×2 |
| 1647 | `beb1e70b1be3bfc1` | whisper | 2026-12-15 | ANT无视解禁风险继续大涨！解禁到底重要吗？后续怎么看？ | https://www.jdbinvesting.com/whisper/ANT/ANT-eDNET-W | 364 | 2 | 0 | 2 | 0 | timeframe / entry condition ×2 |
| 1648 | `dfd8c776a1cfc7b2` | tofu | 2026-12-15 | 决定SpaceX成败的时刻即将到来！还想投资SpaceX？看懂这点再出手！ | https://www.jdbinvesting.com/tofu/NHEMP-TOFU | 2579 | 0 | 0 | 0 | 0 | — |
| 1649 | `69f2ed73d960016e` | whisper | 2026-12-15 | 微软较高点下跌24%！M365真要被AI替代了吗？ | https://www.jdbinvesting.com/whisper/MSFT/MSFT-SOgmW-W | 296 | 0 | 0 | 0 | 0 | — |
| 1650 | `0b87142553998afa` | whisper | 2026-12-15 | 英伟达股价下跌超3%，今天又发生了什么？英伟达真凉了？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-GGWj8-W | 709 | 0 | 0 | 0 | 0 | — |
| 1651 | `4876bc8b867efd38` | tofu | 2026-12-16 | 汽油救了通胀？;老黄回来没用？;动嘴就能用电脑！GTA6被看扁？ | https://www.jdbinvesting.com/tofu/CmGrz-TOFU | 6682 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1652 | `348ef1181d56cce0` | whisper | 2026-12-16 | 苹果财报前给了一个大礼，美光股价上涨超6%！这轮反弹有望持续了？ | https://www.jdbinvesting.com/whisper/MU/MU-eljty-W | 415 | 0 | 0 | 0 | 0 | — |
| 1653 | `36ca2d92d2da1e29` | whisper | 2026-12-16 | AMD大涨9%！情绪修复之外，基本面有什么变化？ | https://www.jdbinvesting.com/whisper/AMD/AMD-mPfcR-W | 571 | 0 | 0 | 0 | 0 | — |
| 1654 | `c9d2bae58899df84` | tofu | 2026-12-16 | 半导体全线承压，为什么偏偏博通最稳？一份财报，彻底看懂博通的底气！ | https://www.jdbinvesting.com/tofu/N9h3K-TOFU | 7114 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1655 | `935e67401bf60602` | whisper | 2026-12-16 | 芯片股集体反弹，ANET大涨7%！AI基建的怀疑过去了吗？ | https://www.jdbinvesting.com/whisper/ANET/ANET-hBGpD-W | 225 | 0 | 0 | 0 | 0 | — |
| 1656 | `9cb1c205e7b668c2` | tofu | 2026-12-17 | 美投模型精准预测两次财报结果！下次财报还能有惊喜吗？ | https://www.jdbinvesting.com/tofu/aVIXm-TOFU | 5270 | 1 | 0 | 0 | 1 | — |
| 1657 | `b90f104eaa542a2a` | tofu | 2026-12-17 | 美银抄底信号近了？;苹果求和送大单？;谷歌不敢公开的AI！AI偷偷抢饭碗！ | https://www.jdbinvesting.com/tofu/JuVbA-TOFU | 5200 | 4 | 0 | 4 | 0 | timeframe / entry condition / exit or stop ×4 |
| 1658 | `c090a3b9b110c705` | whisper | 2026-12-17 | 商务部长出面辩护，英伟达大涨近9%！这次是真的见底了吗？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-uOyvy-W | 516 | 1 | 0 | 1 | 0 | timeframe / entry condition / exit or stop ×1 |
| 1659 | `fabf7f0f6919c0fc` | tofu | 2026-12-17 | 一家兼具AI基础层和软件层优势的好公司！ | https://www.jdbinvesting.com/tofu/A8Uby-TOFU | 8326 | 1 | 0 | 0 | 1 | — |
| 1660 | `b955ace6813592de` | whisper | 2026-12-17 | 全线暴涨！好日子来了？美股见底了吗？ | https://www.jdbinvesting.com/whisper/ALL_NO_T/NOTICKER-GfsjH-W | 1694 | 1 | 0 | 0 | 1 | — |
| 1661 | `2b08d7dfd2554b35` | whisper | 2026-12-18 | 【财报最新观点】美光：明后两年比今年更紧张！财报炸裂但股价反而下跌？后续怎么看？ | https://www.jdbinvesting.com/whisper/MU/MU-kbtzF-W | 1617 | 0 | 0 | 0 | 0 | — |
| 1662 | `5fde50d2fc75f8e1` | tofu | 2026-12-18 | 老黄洗清嫌疑！;AI融资新套路？;美光缺货到2028！微软AI卖不动？癌症疫苗又成了！ | https://www.jdbinvesting.com/tofu/YJFvm-TOFU | 7649 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1663 | `3aae66bd88f0e4c7` | tofu | 2026-12-18 | 和SpaceX彻底谈崩了！持有特斯拉的你，现在该怎么办？ | https://www.jdbinvesting.com/tofu/G0eEm-TOFU | 6130 | 0 | 0 | 0 | 0 | — |
| 1664 | `f63a7834b41b1523` | tofu | 2026-12-19 | 市场不为盈利买单！;英伟达不卖了？;算力烧钱无底洞！黄金留着传家？ | https://www.jdbinvesting.com/tofu/b6seJ-TOFU | 7641 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1665 | `5c5510d9149ff881` | tofu | 2026-12-20 | AI变现幻想破灭？每年亏空1万亿！靠什么填这么大的窟窿？ | https://www.jdbinvesting.com/tofu/DfO7F-TOFU | 7887 | 0 | 0 | 0 | 0 | — |
| 1666 | `95d7db69ea981412` | tofu | 2026-12-20 | 27年，3大AI投资方向，都有哪些具体的机会？需要注意什么？ | https://www.jdbinvesting.com/tofu/QSFIK-TOFU | 9579 | 0 | 0 | 0 | 0 | — |
| 1667 | `1a07880684df296e` | whisper | 2026-12-21 | ANT，纳指首日大跌10%！现在是入场的时机吗？ | https://www.jdbinvesting.com/whisper/ANT/ANT-ifUVT-W | 298 | 0 | 0 | 0 | 0 | — |
| 1668 | `a49676f0e253e8d2` | tofu | 2026-12-21 | 美股涨跌它的业绩都在增长？这家券商凭什么穿越牛熊？ | https://www.jdbinvesting.com/tofu/N0mkN-TOFU | 7176 | 3 | 0 | 1 | 2 | timeframe / entry condition / exit or stop ×1 |
| 1669 | `e786d29e416d8764` | tofu | 2026-12-22 | 牛市重新开跑？;阿莫迪惹众怒！;奥特曼出新招？对冲基金被AI坑！ | https://www.jdbinvesting.com/tofu/MExHJ-TOFU | 6187 | 8 | 0 | 2 | 6 | timeframe ×1; timeframe / entry condition / exit or stop ×1 |
| 1670 | `b4f512ee23a279cf` | whisper | 2026-12-22 | 英伟达遭下调信用评级！具体影响有多大？ | https://www.jdbinvesting.com/whisper/NVDA/NVDA-xEqa6-W | 700 | 0 | 0 | 0 | 0 | — |
| 1671 | `2390014820aef82b` | whisper | 2026-12-22 | ANT连跌两天，今天跌超7%！现在是入场的时机吗？ | https://www.jdbinvesting.com/whisper/ANT/ANT-b9NE7-W | 196 | 0 | 0 | 0 | 0 | — |
| 1672 | `ceaafde9fa1a8059` | tofu | 2026-12-23 | 芯片战全面升级！;CUDA不再无敌？;太空数据中心近了？ANT救了币圈？KD被耐克开除！ | https://www.jdbinvesting.com/tofu/UhOX5-TOFU | 7239 | 2 | 0 | 2 | 0 | timeframe / entry condition / exit or stop ×2 |
| 1673 | `c7698d7b25b1bdd7` | whisper | 2026-12-23 | ANT，回调结束了？ | https://www.jdbinvesting.com/whisper/ANT/ANT-de0z5-W | 641 | 0 | 0 | 0 | 0 | — |
| 1674 | `f0e6e5643bc19937` | whisper | 2026-12-23 | 拟砸2500亿美元买英伟达芯片，SPCX大涨5%！现在该追高吗？ | https://www.jdbinvesting.com/whisper/SPCX/SPCX-L8jJV-W | 478 | 1 | 0 | 1 | 0 | timeframe / entry condition ×1 |
| 1675 | `273dc664f6c8d06f` | tofu | 2026-12-24 | 中美休战再续半年！;通胀何时见顶？;马黄联手扩算力！AI股谁能笑到最后？AI炒股大翻车？ | https://www.jdbinvesting.com/tofu/FyQ7I-TOFU | 6070 | 1 | 0 | 0 | 1 | — |
| 1676 | `8225b64a1f829482` | tofu | 2026-12-24 | 华尔街白忙一年！AI集体瞒着人类？ | https://www.jdbinvesting.com/tofu/1TEJx-TOFU | 3868 | 3 | 0 | 0 | 3 | — |
| 1677 | `ac033c6b19fa7189` | tofu | 2026-12-25 | Anthropic创历史新高，英伟达却是五年来最便宜？9大巨头彻底分化！现在谁的机会最大？ | https://www.jdbinvesting.com/tofu/w1pOZ-TOFU | 12595 | 2 | 0 | 2 | 0 | timeframe / entry condition ×1; timeframe / entry condition / exit or stop ×1 |
| 1678 | `26752f23e071feb2` | tofu | 2026-12-27 | 2026投资复盘：趋势看对了，为什么赚不到钱？26年赚得最少，但收获最大！（上） | https://www.jdbinvesting.com/tofu/KPnpt-TOFU | 10732 | 2 | 0 | 0 | 2 | — |
| 1679 | `3553837303902990` | tofu | 2026-12-27 | 2026投资复盘：9位美投分析师内部投资复盘讨论会，吐血公开！（下） | https://www.jdbinvesting.com/tofu/vtBqN-TOFU | 19997 | 19 | 0 | 8 | 11 | policy trade_case_study ×3; timeframe / entry condition / exit or stop ×3; policy own_position ×1; timeframe / entry condition ×1 |
