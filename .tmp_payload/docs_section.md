### 100-row speed run and worker tuning (2026-12-30)

Run **52709061771** (data commit `3d3d2a75`): inputs `limit=100`, `workers=6`,
`first_wave=3`, `refresh_pool=true`, `probe_limit=0`, `probe_workers=100`,
`max_proxies_per_video=8`, `timeout=8`.

| Step | Result |
| --- | --- |
| Queue before / after | **536 -> 467** (69 rows cleared) |
| Rows tried | **100** |
| Captions found (`route: proxy_captions`) | **7** (7% of rows tried) |
| `NoTranscriptFound` / `TranscriptsDisabled` (terminal) | **62** (62%) |
| Blocked / all proxies failed (still pending for audio) | **31** (31%) |
| Proxy attempts | **487** (253 first-wave + 234 wider) |
| Proxies alive-tested on refresh | **7822 tested, 1238 alive** (15.8%); pool usable **1246 -> 828** after batch |
| Wall time / average | pool **395.61 s**; row loop **677.75 s**; total **1073.4 s**; **6.78 s/row** |
| Projected 536 rows | `536 x 6.78 = 3634 s` = **60.6 min** row loop (~1 h at 6 workers) |

Rows cleared = 7 + 62 = **69 of 100** (69%). The 31 blocked rows stay in the
whisper queue for the audio route.

**Worker tuning.** Log analysis of the 31 blocked rows shows 22 ended on
`proxy_error`, 7 on `blocked`, 1 on `request_failed` and 1 on `timeout`.
Across all 487 attempts, proxy transport errors were 341/487 (70.0%) and
YouTube `RequestBlocked` was 77/487 (15.8%). A retry of those 31 blocked rows
with **3 workers** and the cached pool (`refresh_pool=false`, run
**52713254356**, no full refresh): the dead-only re-test checked 427 dead-marked
proxies (828 live skipped), revived 128, pool usable **956**; 31 rows tried,
**7 captions**, **22 `no_transcript`**, **2 blocked**, **29 cleared**; queue
467 -> 438; 98 attempts (66 first-wave + 32 wider); pool **33.73 s**, row loop
**295.89 s**, total **329.68 s**, **9.54 s/row**. YouTube `RequestBlocked` rate
was flat (14.3% at 3 workers vs 15.8% at 6 workers); the failure reduction came
from reusing the cleaned pool. The default worker count is therefore **3**
(CLI and workflow default changed from 6 to 3, max 16). With the reused pool,
a 536-row drain is projected at roughly **1.5-2 h** at 3 workers (85 min if the
3-worker retry rate holds; 121 min if the 6-worker row work scales linearly),
versus **~3.16 h** at the old 21.24 s/row single-worker rate. Pool reuse cuts
the pool step from 395.6 s (fresh refresh) to 33.7 s.
