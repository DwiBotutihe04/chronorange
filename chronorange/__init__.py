"""ChronoRange: a date-range parser that refuses to guess."""

from .core import ChronoError, RangeResult, parse_range

__all__ = ["ChronoError", "RangeResult", "parse_range"]
__version__ = "1.0.0"
