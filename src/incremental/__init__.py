"""Claims batch runner: written rule card -> spec -> backtest -> results index.

The runner reads written rule cards in ``docs/strategies/<claim_id>.md`` and
stores per-claim status in ``data/backtest/claims_batch_state.json`` so a
claim is tested once and a blocked or no-signal claim is not retried.
"""

from __future__ import annotations

from .runner import (
    RESULTS_INDEX_REL,
    STATE_REL,
    run_claims_batch,
)

__all__ = ["RESULTS_INDEX_REL", "STATE_REL", "run_claims_batch"]
