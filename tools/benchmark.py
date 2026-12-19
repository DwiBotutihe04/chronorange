"""Reproducible micro-benchmark with correctness checks inside the timed loop."""
import argparse
import statistics
import pathlib
import sys
import timeit

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from chronorange import ChronoError, parse_range

CASES = {
    "iso_range": "2026-12-19..2026-12-21",
    "named_range": "19 Dec 2026 to 21 Dec 2026",
    "relative_end": "2026-12-19T02:00+08:00..+3d",
}


def measure(fn, runs, iterations):
    samples = []
    for _ in range(runs):
        samples.append(timeit.timeit(fn, number=iterations) / iterations * 1_000_000)
    return statistics.median(samples), min(samples), max(samples)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=7)
    parser.add_argument("--iterations", type=int, default=2000)
    args = parser.parse_args()
    print(f"runs={args.runs} iterations/run={args.iterations} unit=microseconds/op")
    for name, text in CASES.items():
        expected = parse_range(text).inclusive_days

        def work(text=text, expected=expected):
            result = parse_range(text)
            assert result.inclusive_days == expected

        median, low, high = measure(work, args.runs, args.iterations)
        print(f"{name:14} median={median:7.2f} range={low:7.2f}..{high:7.2f}")

    def reject():
        try:
            parse_range("03/04/2026")
        except ChronoError as err:
            assert err.code == "E_AMBIGUOUS"
        else:  # pragma: no cover - correctness guard
            raise AssertionError("ambiguous slash date was guessed")

    median, low, high = measure(reject, args.runs, args.iterations)
    print(f"{'reject_ambig':14} median={median:7.2f} range={low:7.2f}..{high:7.2f}")


if __name__ == "__main__":
    main()
