"""Named default-interpretation constants for vague backtest rules.

Every constant here is a documented default used only when a claim leaves a
rule detail open. A spec that uses any of them must say ``interpretation:
default`` and list the values it used in its ``defaults:`` map. The reasons are
also listed in ``docs/backtest-methods.md``.
"""

from __future__ import annotations

# Cost assumptions: commission/fee in basis points per side. Slippage stays
# at 1 tick per fill in both views (see src/backtest/costs.py).
CURRENT_COST_BPS_SIDE = 5.0
LOW_COST_BPS_SIDE = 2.0

# Swing/pivot and line defaults.
SWING_PIVOT_LENGTH = 3
"""3 bars on each side is the shortest stable swing on stored daily and intraday bars."""

TRENDLINE_MIN_TOUCHES = 2
"""Two swing touches define a line; one touch is a point, not a line."""

TRENDLINE_SLOPE_TOLERANCE_PCT = 2.0
"""A touch within 2% of the drawn line still counts as a touch on that line."""

ORDER_BLOCK_LOOKBACK = 20
"""20 bars is the default window for the last opposing candle and break of structure."""

RANGE_MIDPOINT_LOOKBACK = 20
"""20 bars is the default range window for the range midpoint and lower/upper half."""

PULLBACK_DEPTH_PCT = 3.0
"""A 3% pullback from the prior lookback high/low is the fixed default retrace depth."""

PULLBACK_BOX_LOOKBACK = 288
"""288 bars is one 24-hour box on 5-minute bars for a breakout-then-pullback top."""

BREAKOUT_RETEST_WINDOW = 48
"""48 bars is a 4-hour window on 5-minute bars for a breakout retest to happen."""

STABILIZATION_MA_PERIOD = 50
"""A 50-bar SMA is the default support where a pullback must close above to be stable."""

# Volume and large-move defaults.
VOLUME_LOOKBACK = 20
"""20 bars is the default percentile window for large down days and huge volume."""

LARGE_DOWN_DAY_PCTL = 0.10
"""A large down day is in the bottom 10% of returns over the last 20 bars."""

HUGE_VOLUME_PCTL = 0.90
"""Huge volume is in the top 10% of volume over the last 20 bars."""

# Exit and asset defaults.
DEFAULT_HOLD_BARS = 5
"""When a claim gives no target or exit time, close the trade after 5 bars."""

DEFAULT_TARGET_R = 2.0
"""When a claim gives no executable target, use a plain 2R target."""

DEFAULT_ASSET = "SPY"
"""SPY daily is the default market when the claim names no asset or timeframe."""

DEFAULT_TIMEFRAME = "1d"
"""Daily bars are the default timeframe when the claim names none."""

# Daily close-only rule (owner decision 2026-12-30). Yahoo daily rows before 2000
# are mostly close-only (open == high == low == close). OHLC backtest blocks skip
# those rows, and when a data file has close-only rows before this date the OHLC
# backtest window starts here by default. Close-only and adj_close rules keep the
# full stored history.
DEFAULT_OHLC_START = "2000-01-01"
"""Default OHLC backtest start: 2000-01-01, where pre-2000 close-only rows are excluded."""

# Event-rule defaults.
MULTI_DAY_LOW_LOOKBACK = 5
"""Five trading days is the default multi-day low window when a claim says multi-day without a number."""

FOMC_EXIT_TIME_ET = "13:00"
"""13:00 New York time is the default early-afternoon pre-announcement exit when the claim gives no clock time."""

# Specialist block mechanics (2026-12-29). These are structural bounds/choices,
# not claim thresholds: claim values (month offset, HMA period, MACD settings,
# divergence lookback, leg schedules) must be stated in the spec.
MONTH_TRADING_DAY_MAX = 23
"""A calendar month has at most 23 trading days; validates Nth trading-day rules."""

HMA_MIN_PERIOD = 2
"""A Hull moving average needs at least two bars; the period itself comes from the claim."""

HMA_HALF_DIVISOR = 2
"""Hull MA uses WMA(period / 2) inside the formula."""

HMA_SQRT_ROUNDING = "nearest"
"""Hull MA uses round(sqrt(period)); nearest is the standard Hull formula."""

MACD_HOOK_MIN_PULLBACK_BARS = 1
"""The histogram hook needs at least one declining (or rising) bar before the turn."""

RSI_DIVERGENCE_MIN_LOOKBACK = 2
"""Pivot confirmation needs at least two bars on each side; the lookback comes from the claim."""

SEQUENTIAL_LEG_COUNT = 2
"""The sequential position block models exactly two legs (leg one then leg two)."""

SEQUENTIAL_TIME_EXIT_MAX_BARS = 250
"""Upper bound for a sequential leg's stated next-day/bar-count exit."""

KELTNER_ATR_METHOD = "sma"
"""Keltner bands use ATR over the same stated period; simple average true range matches the repo convention when the post does not name the ATR method."""

PREV_CLOSE_LOOKBACK = 1
"""A stated preceding-close exit compares today's close with the close one bar earlier."""

# Scheduled open/close exit mechanics (2026-12-30). These are timing offsets,
# not claim thresholds: the claim supplies the entry and exit schedule.
NEXT_OPEN_EXIT_DELAY_BARS = 1
"""A stated 'sell at the next open' exit fills at the open of the bar after entry."""

SAME_BAR_EXIT_OFFSET_BARS = 0
"""A stated 'sell at the close' exit fills at the close of the entry bar (offset 0)."""

CALENDAR_SIGNAL_ONE_BAR_BEFORE = 1
"""A stated 'at the third-Friday open' entry signals on the prior trading bar so the next open is that day."""

PLAIN_MOVING_AVERAGE_TYPE = "sma"
"""A plain 'moving average' without a named type uses SMA; the period comes from the claim."""

# Standard Parabolic SAR indicator settings (TradingView defaults). These are
# indicator defaults, not claim thresholds: the claim supplies the indicator
# name and the rules that use its value.
PARABOLIC_SAR_STEP = 0.02
"""Standard Parabolic SAR acceleration factor step (0.02)."""

PARABOLIC_SAR_MAX_STEP = 0.2
"""Standard Parabolic SAR acceleration factor maximum (0.2)."""
