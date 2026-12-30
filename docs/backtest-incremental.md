# Incremental backtest batch runner

The nightly workflow `.github/workflows/backtest-incremental.yml` runs at 11:30 UTC,
after the 10:00 UTC claims update, so new testable claims are picked up the same day.
It uses one job (35-minute timeout), no secrets and no paid spend. Its concurrency
group `backtest-pipeline` is shared with the manual `.github/workflows/backtest.yml`
workflow, so only one heavy backtest job runs at a time. The runner's default wall
cap is 25 minutes (`--max-wall-minutes`, also a `workflow_dispatch` input); specs
not reached inside the cap stay ready and are finished at the start of the next
batch before any new clusters are selected.

## Blocked-spec second review refresh (2026-12-30)

Five previously blocked specs became ready and ran (`da08cc56fd3b8ff1`, `87b1d8fd9b58ec79`, `58ab545adf0dfe81`, `b6303b2784f99fa5`, `22b65b03c9dadd2f`) without a new batch selection. Summary: **245 specs = 113 done, 2 no signal, 130 blocked, 0 not run**. State records all five claims and their clusters as done/tested; results index has **245 rows / 25,060 bytes** (zstd 17). The 40/8 caps, credible-creator policy, 167 waiting clusters (all `投机实验室`) and first-batch state metadata are unchanged. Details: `docs/backtest-status.md`.

## Blocked-pile cut refresh (2026-12-30)

Existing blocked specs were reviewed and three became ready and ran (`5cf193d69d7f4b2e`, `5b8a2bbde9a8f985`, `2b23a9779cc6bb15`) without a new batch selection. Summary: **245 specs = 108 done, 2 no signal, 135 blocked, 0 not run**. State records all three claims and their clusters as done/tested; results index has **245 rows / 24,944 bytes** (zstd 17). The 40/8 caps, credible-creator policy, 167 waiting clusters (all `投机实验室`) and first-batch state metadata are unchanged. Details: `docs/backtest-status.md`.

## Selection and limits

`scripts/backtest/incremental.py` calls `src/backtest/incremental.py`. Existing
limits from `src/backtest/priority.py` are reused without change:

- `BATCH_CAP = 40` new specs per run.
- `NON_CREDIBLE_PER_CHANNEL_CAP = 8` new specs per non-credible creator per run.
- Credible creators (forward red or backtest gray/red band, per
  `docs/test-priority.md`) have no per-channel cap.
- Priority order, black-band repeat holdback and coverage checks come from the
  existing `build_queue` and `select_top_clusters` policy.

The runner bootstraps state from every existing spec and result first. It skips
any cluster covered by an existing spec, a state cluster id, or any state member
claim id. Specs are built with `scripts/backtest/make_specs.py`; blocked specs
are recorded, ready specs are run with the existing engine, then
`data/backtest/summary.json`, the results index and scorecards (only when at
least one spec ran) are refreshed. If nothing is new and no ready spec is
pending, the run is a no-op and writes nothing.

## State and results index

- `data/backtest/incremental_state.json` (schema `backtest-incremental-state-v1`)
  records per-claim and per-cluster records: cluster id, spec path, status
  (`done`, `no_signal`, `blocked`, `not_run`, `error`), `tested` flag and run
  timestamps. A tested claim is never tested twice, even if its cluster id changes.
- `data/backtest/results_index.parquet` has one row per spec (including blocked
  and not-run specs, with nullable metrics), compressed with zstd level 17.
  Columns: `claim_id`, `cluster_id`, `channel`, `spec_path`, `run_status`,
  `trades`, `trades_2bp`, `win_rate_5bp`, `profit_factor_5bp`,
  `total_return_5bp`, `max_drawdown_5bp`, `random_control_percentile_5bp`,
  `in_sample_return_5bp`, `out_of_sample_return_5bp`, `profit_factor_2bp`,
  `total_return_2bp`, `max_drawdown_2bp`, `random_control_percentile_2bp`,
  `in_sample_return_2bp`, `out_of_sample_return_2bp`, `generated_at`.

After the first run the index has **245 rows** in **24,745 bytes**.

## First batch (2026-12-30)

Actions run `52790279791` succeeded; data commit `08ca2aae`.

- Waiting before: **175 clusters**, all non-credible `投机实验室`.
- Picked: **8 clusters / 24 claims** (`03f9535c9f3f7d33` and 7 others).
- Created: **8 specs** = **7 blocked** (rule) + **1 ready**.
- Ran: **1 spec**, `03f9535c9f3f7d33` (QQQ 1d long): 776 trades, PF 0.945 at
  5 bp / 1.028 at 2 bp, return -19.98% / +11.33%, max drawdown 53.14% / 49.39%,
  random-control percentile 29.0%, in-sample -27.05% / -8.60%, out-of-sample
  +9.36% / +21.43%.
- Summary: **245 specs = 105 done, 2 no signal, 138 blocked, 0 not run**.
- State: 245 claims / 232 clusters. Waiting after: **167 clusters**.

### Scorecards at 5 bp and 2 bp

Band totals are unchanged at both cost levels: 6 black, 6 gray, 0 red before and
after. Changed rows:

| Channel | Tested claims | Trades | Score 5 bp | Band 5 bp | Score 2 bp | Band 2 bp |
| --- | ---: | ---: | --- | --- | --- | --- |
| 投机实验室 | 22 -> 23 | 26,513 -> 27,289 | 0.00 -> 0.00 | black -> black | 0.00 -> 0.00 | black -> black |
| PyQuant News | 8 -> 8 | 3,510 -> 3,510 | 21.65 -> 21.62 | black -> black | 26.11 -> 26.08 | black -> black |

PyQuant News moved slightly only because multiple-testing attempts N went from
104 to 105. The other 10 channels are unchanged at both cost levels.

## Tests

`tests/test_backtest_incremental.py` covers the 40/8 caps and credible-creator
policy, state skipping a tested claim after a cluster id change, spec creation
and ready execution, no-op re-run with unchanged file hashes, wall-cap deferral
and pending resume, and index schema/values/zstd compression.
