# X profiles to fetch in the owner's browser

GitHub Actions and the cloud runner cannot read X. Fetch the posts in the owner's browser without login. Do not scrape X from the runner. Save public posts by hand before any paid access.

## Paid or login-only target channels (priority)

| Channel | Handle | Exact X profile URL | Source in repo |
| --- | --- | --- | --- |
| XTrader猫姐美股 | `@maojietrading` | https://x.com/maojietrading | `data/youtube/x_accounts.yaml:7`; also `data/youtube/discovery.json:5572` and `data/youtube/apify_cache.jsonl:7` |
| Money or Life 美股频道 | `@Money_or_Life_X` | https://x.com/Money_or_Life_X | `data/youtube/x_accounts.yaml:47`; also `data/youtube/apify_cache.jsonl:419` |
| StockTalkwithJay美股 | `@stocktalkjay` | https://x.com/stocktalkjay | `data/youtube/x_accounts.yaml:22`; also `data/youtube/discovery.json:10658` and `data/youtube/apify_cache.jsonl:186` |
| 牛顿师兄 | `@fredzhang23` | https://x.com/fredzhang23 | `data/youtube/sources.yaml:200` note only; not in `x_accounts.yaml` or stored descriptions. Verify in the browser. |
| 美投讲美股 | not in repo | — | No X handle in `x_accounts.yaml`, `channels.yaml` or stored descriptions. Do not guess. |

## scan:false channels with free stored text (check only)

| Channel | Handle | Exact X profile URL | Source in repo |
| --- | --- | --- | --- |
| ARK Invest | `@ARKInvest` | https://x.com/ARKInvest | `data/youtube/x_accounts.yaml:12` |
| Brooks Trading Course | `@AlBrooksTrader` | https://x.com/AlBrooksTrader | `data/youtube/x_accounts.yaml:17` |
| 美股投资网 | `@StockWe_Com` | https://x.com/StockWe_Com | `data/youtube/x_accounts.yaml:32` |
| 美股投资网 | `@TradesMax` | https://x.com/TradesMax | `data/youtube/x_accounts.yaml:37` |

Machine-readable rows: `data/youtube/free_source_index.jsonl`, `item_kind = "x_post_to_fetch_in_browser"`.
