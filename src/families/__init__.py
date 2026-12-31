"""Strategy family grouping for backtest specs."""

from .build import build_families, dump_config, load_cards, load_specs, render_markdown, spec_shape, spec_variables

__all__ = [
    "build_families",
    "dump_config",
    "load_cards",
    "load_specs",
    "render_markdown",
    "spec_shape",
    "spec_variables",
]
