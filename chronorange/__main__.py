"""CLI: python3 -m chronorange "2026-12-19..2026-12-21" [--json]

Exit code 0 on success, 2 on a structured parse error (message on stderr,
or JSON with --json). `--attack` runs the built-in hostile corpus so a
judge can watch every bad input fail loudly in one command.
"""

from __future__ import annotations

import argparse
import json
import sys

from .core import ChronoError, parse_range

HOSTILE_CORPUS = [
    "", "   ", "not a date", "2026-02-29", "2026-13-01", "0000-01-01",
    "03/04/2026", "2026-12-21..2026-12-19", "2026-12-19T25:00Z",
    "2026-12-19T23:59:60Z", "2026-12-19T02:00+15:00",
    "2026-12-19T02:00", "19 Dec 2026 [Mars/Olympus]",
    "Fri, 19 Dec 2026", "2026-12-19\x00..2026-12-21",
    "٢٠٢٦-12-19", "999999999-01-01", "2026-12-19..+999999999d",
    "2026-03-29T01:30[Europe/London]..2026-03-30",
    "2026-10-25T01:30[Europe/London]..2026-10-26",
]


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="chronorange",
        description="Parse a date/time range. Ambiguity is an error, never a guess.")
    parser.add_argument("range", nargs="?", help="e.g. 2026-12-19..2026-12-21")
    parser.add_argument("--locale", choices=["DMY", "MDY"],
                        help="required before slash dates like 03/04/2026 are read")
    parser.add_argument("--fold", type=int, choices=[0, 1],
                        help="which occurrence of a fall-back local time to use")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--attack", action="store_true",
                        help="run the built-in hostile-input corpus and exit")
    args = parser.parse_args(argv)

    if args.attack:
        for sample in HOSTILE_CORPUS:
            try:
                result = parse_range(sample)
                print(f"ACCEPTED?! {sample!r} -> {result.to_dict()['start_utc']}")
            except ChronoError as err:
                print(f"rejected  {sample!r:55} {err.code}: {err.message}")
        return 0

    if not args.range:
        parser.error("give a range, or use --attack")
    try:
        result = parse_range(args.range, locale=args.locale, fold=args.fold)
    except ChronoError as err:
        if args.json:
            print(json.dumps(err.to_dict(), indent=2), file=sys.stderr)
        else:
            print(f"error {err.code}: {err.message}", file=sys.stderr)
            if err.hint:
                print(f"hint: {err.hint}", file=sys.stderr)
        return 2

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        data = result.to_dict()
        print(f"start (UTC)     {data['start_utc']}")
        print(f"end   (UTC)     {data['end_utc']}")
        print(f"duration        {result.duration}")
        print(f"inclusive days  {result.inclusive_days}")
        shown = ", ".join(result.dates[:7])
        suffix = " ..." if result.dates_truncated or len(result.dates) > 7 else ""
        print(f"dates           {shown}{suffix}")
        for step in result.trace:
            print(f"trace           {step}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
