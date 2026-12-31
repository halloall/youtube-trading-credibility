# Claims batch runner

The claims batch runner tests every claim that has a written rule card and no result yet, in one batch, and stores the results in one index. It reuses the existing engine, rule blocks, defaults, costs and bands without changes. No paid spend, no publishing.

- Code: `src/incremental/` (`cards.py` reads rule cards and builds specs, `runner.py` runs the batch, `state.py` stores per-claim status)
- CLI: `scripts/incremental/run_batch.py`
- Workflow: `.github/workflows/claims-batch.yml` (weekly, Sunday 09:00 UTC, plus manual dispatch)
- State: `data/backtest/claims_batch_state.json` (`schema: claims-batch-state-v1`)

## One local command

```bash
uv sync --frozen && uv run python scripts/incremental/run_batch.py
```

Options: `--max-wall-minutes` (default 25; 0 = no cap), `--random-runs` (default 200), `--seed` (default 20261229), `--cards-only`. The CLI prints one JSON report. Exit code 0 means the batch ran or was a no-op; 2 is a fatal error.

`--cards-only` builds and writes specs from pending cards without running any backtest. Ready specs are recorded in state as `spec_ready` (non-terminal) and appear in the report as `ready_spec_claim_ids`; blocked cards are recorded as `blocked` as usual. The next normal run treats `spec_ready` cards as pending and tests them. A second `--cards-only` run with no new cards is a no-op (`already_ready_spec`).

## What it finds

1. Written rule cards: `docs/strategies/<claim_id>.md` with a `## Rule detail` section (Asset, Timeframe, Side, Entry timing, Rule source, Entry, Stop, Target, Exit). The runner reads cards only and never writes `docs/strategies/`.
2. Testable claims in `data/claims/index.jsonl` (`testability: testable`) with no card.

A card is pending when its claim has no result, no blocked or no-signal spec, and no terminal record in the state file. Pending cards are handled in claim-id order.

## What it skips

| Reason | Meaning |
| --- | --- |
| `missing_rule_card` | Testable claim has no `docs/strategies/<claim_id>.md`; the report gives the expected path. No file is written. |
| `claim_not_found` | Card exists but the claim is not in `data/claims/index.jsonl` (cards with an existing result skip as `already_has_result` first). |
| `already_has_result` | `data/backtest/<claim_id>.json` exists, or the summary / index marks the claim `done`. |
| `already_no_signal` | The spec or the summary / index marks the claim `no_signal`. |
| `already_blocked` | `specs/<claim_id>.yaml` has `status: blocked` (the detail gives the reason). |
| `already_ready_spec` | `--cards-only` mode only: the state file records `spec_ready` for the claim, so its ready spec is not written again. |
| `already_done`, `already_no_signal`, `already_blocked`, `already_error` | The state file records a terminal status for the claim. |

Terminal claims are never retried in a loop. A testable claim without a card stays skipped on every run until someone writes the card.

## What it does with a pending card

1. Parses the `## Rule detail` bullets into the existing spec blocks. Market resolution and the YAML writer come from `scripts/backtest/make_specs.py`; `backtest.spec.validate_spec` checks the result. Costs stay 5 bp per side headline (`fee_rate` 0.0005, 1 tick slippage, tick size 0.01), sizing stays `fixed_risk` 1.0% equity risk with the existing leverage mode. No threshold, cap, cost or band is defined or changed here.
2. Writes `specs/<claim_id>.yaml`. A card with `- **Blocked:** <reason>` in `## Rule detail` becomes a blocked spec with that exact reason. If the card is incomplete (missing field, `none` stop, unknown block or parameter, unknown asset or data, or an invalid spec), the spec is written with `status: blocked`, `blocker` and `blocked_reason`; the claim is recorded as `blocked` and is not retried.
3. In normal mode, runs the existing engine (`backtest.runner.build_result`) and writes `data/backtest/<claim_id>.json` only. Unlike `write_result`, the runner does not rewrite the card. In `--cards-only` mode, a ready spec is recorded as `spec_ready` (no backtest, no result JSON); the next normal run tests it.
4. If the result has zero trades, the spec gets `status: no_signal` and `signal_count`, and the claim is recorded as `no_signal`; it is not retried.
5. Saves the per-claim record in `data/backtest/claims_batch_state.json` after each claim with `index_dirty: true`, then rebuilds `data/backtest/summary.json`, `data/backtest/summary.md` and `data/backtest/results_index.parquet` (zstd 17) and clears the flag. If a run stops mid-batch, the next run skips handled claims, finishes the rest and refreshes the index.
6. Stops starting new claims at `--max-wall-minutes` and lists the rest in `deferred_claim_ids` for the next run.

A second run with no new card finds nothing pending, returns `no_op: true` and writes no file.

## How to read the index

`data/backtest/results_index.parquet` has one row per spec, including blocked and not-run specs (366 rows at 2026-12-31 after the cards-only pass: 147 `done`, 2 `no_signal`, 217 `blocked`, 0 `not_run`). Columns:

- Identity: `claim_id`, `cluster_id`, `channel`, `spec_path`, `run_status` (`done`, `no_signal`, `blocked`, `not_run`)
- Headline cost (5 bp per side): `trades`, `win_rate_5bp`, `profit_factor_5bp`, `total_return_5bp`, `max_drawdown_5bp`, `random_control_percentile_5bp`, `in_sample_return_5bp`, `out_of_sample_return_5bp`
- Optimistic cost (2 bp per side): `trades_2bp`, `profit_factor_2bp`, `total_return_2bp`, `max_drawdown_2bp`, `random_control_percentile_2bp`, `in_sample_return_2bp`, `out_of_sample_return_2bp`
- `generated_at`

```python
import pyarrow.parquet as pq

rows = pq.read_table(
    "data/backtest/results_index.parquet",
    columns=["claim_id", "channel", "run_status", "trades", "profit_factor_5bp", "profit_factor_2bp"],
).to_pylist()
print([row for row in rows if row["run_status"] == "done"][:3])
print({status: sum(row["run_status"] == status for row in rows) for status in ("done", "no_signal", "blocked", "not_run")})
```

Use `run_status` to filter; blocked rows have no metrics. `data/backtest/summary.json` and `summary.md` give the per-channel tables, and `data/backtest/claims_batch_state.json` gives the reason for each blocked, no-signal or error record the runner wrote.

## Current coverage (2026-12-31)

- Numeric-rule default pass (2026-12-31): reviewed the 30 numeric-rule blocked specs; **8 moved to ready and ran** (`scripts/backtest/apply_stated_defaults.py` writes the defaults and the 22 blocked reasons; list in `docs/backtest-status.md`). The 7 claims with a claim record were tested by the normal claims batch runner (7 done, 0 error, 0 no signal, 0 deferred, 19.6 s). `9d27f260b2d41899` has no claim record in `data/claims/index.jsonl`, so the batch runner skips it as `claim_not_found`; it ran through `scripts/backtest/run.py` on the same engine. No threshold, cap, cost, engine or data change.
- Specs: **366** = 155 `done`, 2 `no_signal`, 209 `blocked`, 0 `not_run` (before: 147 / 2 / 217 / 0).
- Rule cards: **266** = 155 done, 109 blocked, 2 no signal, 0 ready or pending backtest (257 cards are on testable claims; 9 are on other or retired claims).
- Testable claims: **821**. **257** have a rule card and **564** have no rule card. In the runner report **465** testable claims skip as `missing_rule_card` (`投机实验室` 434, Algomatic Trading Database 20, 罗尼交易指南 11); the other 99 without cards already have blocked specs or results.
- The next normal run is a no-op: `pending_before` is 0; it skips 41 `already_done`, 114 `already_has_result`, 208 `already_blocked`, 2 `already_no_signal` and 465 `missing_rule_card`.
- Scorecards (12 channels): N = 155, 99 counted claims, 79,302 counted trades; median counted-claim profit factor / total return 0.854 / -13.57% at 5 bp and 0.968 / -2.14% at 2 bp; bands **6 black / 6 gray / 0 red** at both cost levels.

## Workflow

`.github/workflows/claims-batch.yml` runs `uv sync --frozen`, the offline tests (`tests/test_incremental_runner.py`) and one batch in a single job (35-minute timeout). It shares the `backtest-pipeline` concurrency group with the other backtest workflows, so only one heavy job runs at a time, and the repo stays within 8 parallel jobs.

Read-only steps never commit. The commit step runs only when the batch exits 0, stages only `specs` and `data/backtest` (state, result JSON, summary, index), and skips the commit when nothing changed (a no-op run or a run that only deferred cards). Pushes retry with fetch and rebase because other chats push to `main`.
