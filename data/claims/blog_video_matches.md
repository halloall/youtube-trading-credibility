# Blog-to-video matches

Generated: 2026-12-29T17:20:48+00:00

Confidence rule: same creator (channel id or normalised channel name) AND score >= 0.45 (0.35*text_sim + 0.40*title_sim + 0.15*asset_sim + 0.10*date_sim), with title_sim >= 0.50 and text_sim >= 0.15.

| count | value |
| --- | ---: |
| Posts checked | 825 |
| Posts whose creator has stored videos with text | 42 |
| Videos with transcript text | 766 |
| Matched pairs | 7 |
| Pairs with a testable claim on both sides | 0 |

## By channel

| channel | slug | posts checked | matched pairs | post preferred | video preferred | equal |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Algomatic Trading Database | algomatic-trading-database | 64 | 0 | 0 | 0 | 0 |
| The Algorithmic Advantage | algorithmic-advantage | 80 | 0 | 0 | 0 | 0 |
| Brooks Trading Course | brooks-trading-course | 10 | 2 | 1 | 1 | 0 |
| HangukQuant Research | hangukquant-research | 153 | 0 | 0 | 0 | 0 |
| 罗尼交易指南 | luoni-trading-guide | 5 | 0 | 0 | 0 | 0 |
| PyQuant News | pyquant-news | 408 | 0 | 0 | 0 | 0 |
| Quantified Strategies | quantified-strategies | 78 | 0 | 0 | 0 | 0 |
| 美股投资网 | tradesmax | 27 | 5 | 5 | 0 | 0 |

## Matched pairs

| channel | post_id | video_id | score | title | text | shared assets | date gap | preferred | reason |
| --- | --- | --- | ---: | ---: | ---: | --- | ---: | --- | --- |
| Brooks Trading Course | 93060f7e7de5e50e | Xb5vsAS2qXo | 0.711 | 1.0 | 0.3887 | BTC | 0 | post | post 7557 chars vs video 7038 chars (post 1.07x); rule parts post 7/7 vs video 6/7; video transcript partial=false |
| Brooks Trading Course | 08f6b89818ba6f4d | 92eb5353mSQ | 0.6713 | 1.0 | 0.4588 | ES | 2 | video | post 146 chars vs video 139604 chars (post 0.00x); rule parts post 1/7 vs video 7/7; video transcript partial=false |
| 美股投资网 | c6c3c819c2e8fc6a | qmbb7SptNSg | 0.5914 | 1.0 | 0.2611 | AVGO, MU, QQQ, SPY | - | post | post 7486 chars vs video 6845 chars (post 1.09x); rule parts post 5/7 vs video 4/7; video transcript partial=false |
| 美股投资网 | ff5ce7ef3de1101a | LmrSAqUhhQw | 0.5857 | 0.9677 | 0.2708 | ACN, AMD, COIN, CRWD, GOOGL, HOOD, IBM, MSTR, PANW | - | post | post 7443 chars vs video 7168 chars (post 1.04x); rule parts post 6/7 vs video 3/7; video transcript partial=false |
| 美股投资网 | 73d877436621f8f4 | vH0L7Csz5yQ | 0.5626 | 1.0 | 0.2504 | NVDA | - | post | post 5771 chars vs video 5484 chars (post 1.05x); rule parts post 4/7 vs video 0/7; video transcript partial=false |
| 美股投资网 | dec3342339574ff5 | 4v8Ghg8jdT0 | 0.5417 | 0.96 | 0.279 | GOOGL, SPY | - | post | post 6738 chars vs video 6218 chars (post 1.08x); rule parts post 5/7 vs video 3/7; video transcript partial=false |
| 美股投资网 | cfb3c296fe31ebfa | Ssm32OI0Ic8 | 0.4889 | 0.8824 | 0.2661 | AMD, META | - | post | post 8800 chars vs video 8575 chars (post 1.03x); rule parts post 4/7 vs video 3/7; video transcript partial=false |
