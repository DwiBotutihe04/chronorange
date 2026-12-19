"""ChronoRange test suite — one command from the repo root:

    python3 -m unittest discover -s tests -v

Tests are written from the specification in README.md, not from whatever
the code happens to print. Every README claim names the test class that
proves it.
"""

import itertools
import random
import string
import subprocess
import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from chronorange import ChronoError, parse_range  # noqa: E402


def code_of(text, **kwargs):
    try:
        parse_range(text, **kwargs)
    except ChronoError as err:
        return err.code
    return None


class HappyPaths(unittest.TestCase):
    def test_iso_date_range_inclusive(self):
        r = parse_range("2026-12-19..2026-12-21")
        self.assertEqual(r.inclusive_days, 3)
        self.assertEqual(r.dates, ["2026-12-19", "2026-12-20", "2026-12-21"])
        self.assertEqual(r.start_utc.isoformat(), "2026-12-19T00:00:00+00:00")
        self.assertEqual(r.end_utc.isoformat(), "2026-12-21T23:59:59.999999+00:00")

    def test_single_day(self):
        r = parse_range("2026-12-19")
        self.assertEqual(r.inclusive_days, 1)
        self.assertEqual(r.dates, ["2026-12-19"])

    def test_same_day_range(self):
        self.assertEqual(parse_range("2026-12-19..2026-12-19").inclusive_days, 1)

    def test_named_months_both_orders(self):
        a = parse_range("19 Dec 2026 to 21 December 2026")
        b = parse_range("Dec 19, 2026 to December 21, 2026")
        self.assertEqual(a.start_utc, b.start_utc)
        self.assertEqual(a.inclusive_days, 3)

    def test_separators(self):
        for sep in ["..", " to ", " – ", " — ", " - "]:
            with self.subTest(sep=sep):
                r = parse_range(f"2026-12-19{sep}2026-12-21")
                self.assertEqual(r.inclusive_days, 3)

    def test_iso_datetime_offset_normalizes_to_utc(self):
        r = parse_range("2026-12-19T02:00+08:00..2026-12-19T10:00+08:00")
        self.assertEqual(r.start_utc.hour, 18)          # previous UTC day
        self.assertEqual(r.start_utc.day, 18)
        self.assertEqual(r.duration, timedelta(hours=8))

    def test_z_suffix_and_fractional_seconds(self):
        r = parse_range("2026-12-19T00:00:00.500Z..2026-12-19T00:00:01Z")
        self.assertEqual(r.duration, timedelta(milliseconds=500))

    def test_compact_offset(self):
        r = parse_range("2026-12-19T08:00+0800..2026-12-19T09:00+0800")
        self.assertEqual(r.duration, timedelta(hours=1))

    def test_named_zone(self):
        r = parse_range("2026-12-19T08:00[Asia/Makassar]..2026-12-19T09:00[Asia/Makassar]")
        self.assertEqual(r.start_utc.hour, 0)
        self.assertEqual(r.duration, timedelta(hours=1))

    def test_date_only_in_named_zone(self):
        r = parse_range("2026-12-19[Asia/Makassar]..2026-12-19[Asia/Makassar]")
        self.assertEqual(r.start_utc.isoformat(), "2026-12-18T16:00:00+00:00")
        self.assertEqual(r.inclusive_days, 1)

    def test_relative_ends(self):
        base = "2026-12-19T00:00Z"
        self.assertEqual(parse_range(base + "..+3d").duration, timedelta(days=3))
        self.assertEqual(parse_range(base + "..+2w").duration, timedelta(weeks=2))
        self.assertEqual(parse_range(base + "..+36h").duration, timedelta(hours=36))
        self.assertEqual(parse_range(base + "..+0d").duration, timedelta(0))

    def test_leap_day_valid_in_leap_year(self):
        r = parse_range("2028-02-28..2028-03-01")
        self.assertEqual(r.dates, ["2028-02-28", "2028-02-29", "2028-03-01"])

    def test_century_leap_rules(self):
        self.assertIsNone(code_of("2000-02-29"))        # divisible by 400
        self.assertEqual(code_of("1900-02-29"), "E_IMPOSSIBLE_DATE")
        self.assertEqual(code_of("2100-02-29"), "E_IMPOSSIBLE_DATE")

    def test_year_bounds(self):
        self.assertIsNone(code_of("0001-01-01"))
        self.assertIsNone(code_of("9999-12-31"))

    def test_offset_extremes(self):
        self.assertIsNone(code_of("2026-01-01T00:00+14:00"))
        self.assertIsNone(code_of("2026-01-01T00:00-12:00"))

    def test_correct_weekday_and_ordinal(self):
        # 19 December 2026 is a Saturday.
        self.assertIsNone(code_of("Saturday, 19th Dec 2026"))
        self.assertIsNone(code_of("Sat Dec 19th, 2026"))

    def test_slash_with_locale(self):
        r = parse_range("03/04/2026", locale="DMY")
        self.assertEqual(r.dates, ["2026-04-03"])
        r = parse_range("03/04/2026", locale="MDY")
        self.assertEqual(r.dates, ["2026-03-04"])

    def test_slash_ymd_unambiguous(self):
        self.assertEqual(parse_range("2026/12/19").dates, ["2026-12-19"])

    def test_trace_explains_decisions(self):
        r = parse_range("03/04/2026..05/04/2026", locale="DMY")
        self.assertTrue(any("DMY" in step for step in r.trace))

    def test_long_range_dates_capped(self):
        r = parse_range("2026-01-01..2030-01-01")
        self.assertTrue(r.dates_truncated)
        self.assertEqual(len(r.dates), 366)
        self.assertGreater(r.inclusive_days, 366)


class AmbiguityRefusal(unittest.TestCase):
    def test_slash_without_locale_refused(self):
        self.assertEqual(code_of("03/04/2026"), "E_AMBIGUOUS")
        self.assertEqual(code_of("12/31/2026"), "E_AMBIGUOUS")  # even if one reading works

    def test_naive_datetime_refused(self):
        self.assertEqual(code_of("2026-12-19T02:00"), "E_TZ_MISSING")

    def test_bad_locale_refused(self):
        self.assertEqual(code_of("03/04/2026", locale="YMD"), "E_FORMAT")

    def test_weekday_mismatch_refused(self):
        self.assertEqual(code_of("Fri, 19 Dec 2026"), "E_WEEKDAY_MISMATCH")

    def test_wrong_ordinal_refused(self):
        self.assertEqual(code_of("19st Dec 2026"), "E_FORMAT")
        self.assertEqual(code_of("11st Dec 2026"), "E_FORMAT")


class ImpossibleInput(unittest.TestCase):
    CASES = {
        "2026-02-29": "E_IMPOSSIBLE_DATE",   # 2026 is not a leap year
        "2026-04-31": "E_IMPOSSIBLE_DATE",
        "2026-13-01": "E_IMPOSSIBLE_DATE",
        "2026-00-10": "E_IMPOSSIBLE_DATE",
        "2026-01-00": "E_IMPOSSIBLE_DATE",
        "0000-01-01": "E_IMPOSSIBLE_DATE",
        "31 Feb 2026": "E_IMPOSSIBLE_DATE",
        "2026-12-19T24:00Z": "E_IMPOSSIBLE_TIME",
        "2026-12-19T12:60Z": "E_IMPOSSIBLE_TIME",
        "2026-12-19T12:00:61Z": "E_IMPOSSIBLE_TIME",
        "2026-12-19T23:59:60Z": "E_LEAP_SECOND",
        "2026-12-19T02:00+15:00": "E_OFFSET_RANGE",
        "2026-12-19T02:00-13:00": "E_OFFSET_RANGE",
        "2026-12-19T02:00+08:60": "E_OFFSET_RANGE",
        "2026-12-21..2026-12-19": "E_RANGE_REVERSED",
        "19 Dec 2026 [Mars/Olympus]": "E_TZ_UNKNOWN",
        "2026-12-19..+999999999d": "E_OVERFLOW",
        "9999-12-31..+1d": "E_OVERFLOW",
    }

    def test_each_case(self):
        for text, expected in self.CASES.items():
            with self.subTest(text=text):
                self.assertEqual(code_of(text), expected)

    def test_zone_reversal_in_utc(self):
        # Locally ordered, but UTC order is reversed: must fail, not swap.
        text = "2026-12-19T00:30-12:00..2026-12-19T01:00+14:00"
        self.assertEqual(code_of(text), "E_RANGE_REVERSED")


class DstHandling(unittest.TestCase):
    def test_spring_forward_gap_rejected(self):
        # Europe/London 2026: clocks jump 01:00 -> 02:00 on 29 March.
        text = "2026-03-29T01:30[Europe/London]..2026-03-30"
        self.assertEqual(code_of(text), "E_DST_GAP")

    def test_fall_back_fold_needs_explicit_choice(self):
        # Europe/London 2026: 01:30 happens twice on 25 October.
        text = "2026-10-25T01:30[Europe/London]..2026-10-26"
        self.assertEqual(code_of(text), "E_DST_FOLD")
        first = parse_range(text, fold=0)
        second = parse_range(text, fold=1)
        self.assertEqual(second.start_utc - first.start_utc, timedelta(hours=1))

    def test_normal_local_time_unaffected(self):
        r = parse_range("2026-06-01T12:00[Europe/London]..2026-06-01T13:00[Europe/London]")
        self.assertEqual(r.start_utc.hour, 11)  # BST is UTC+1

    def test_bad_fold_value(self):
        self.assertEqual(code_of("2026-01-01", fold=2), "E_FORMAT")


class HostileInput(unittest.TestCase):
    def test_empty_and_whitespace(self):
        for text in ["", "   ", "\t\n"]:
            self.assertEqual(code_of(text), "E_EMPTY")

    def test_non_string_types(self):
        for value in [None, 42, 3.14, b"2026-12-19", ["2026-12-19"], {"x": 1}]:
            with self.subTest(value=repr(value)):
                self.assertEqual(code_of(value), "E_TYPE")

    def test_too_long(self):
        self.assertEqual(code_of("2" * 100_000), "E_TOO_LONG")

    def test_control_and_null_bytes(self):
        self.assertEqual(code_of("2026-12-19\x00"), "E_FORMAT")
        self.assertEqual(code_of("2026-12-19\n..2026-12-21"), "E_FORMAT")

    def test_non_ascii_digits(self):
        self.assertEqual(code_of("٢٠٢٦-12-19"), "E_FORMAT")   # Arabic-Indic
        self.assertEqual(code_of("２０２６-12-19"), "E_FORMAT")  # fullwidth

    def test_garbage_shapes(self):
        for text in ["hello", "2026/13/40", "19-12-2026", "Dec 2026",
                     "2026-12-19..", "..2026-12-19", "2026-12-19....2026-12-21",
                     "2026-12-19..2026-12-20..2026-12-21", "+3d",
                     "2026-12-19..-3d", "next Friday", "🎉", "2026-12-19T02:00+08:00[UTC]"]:
            with self.subTest(text=text):
                self.assertIsNotNone(code_of(text))

    def test_huge_year(self):
        self.assertIsNotNone(code_of("999999999-01-01"))

    def test_error_carries_hint(self):
        try:
            parse_range("03/04/2026")
            self.fail("should have raised")
        except ChronoError as err:
            self.assertTrue(err.hint)
            self.assertEqual(err.to_dict()["error"], "E_AMBIGUOUS")


class PairwiseMatrix(unittest.TestCase):
    """Pairwise-style sweep: format x validity x zone x range direction.

    Every combination must either parse to a sane result or raise
    ChronoError — never any other exception, never a silent guess.
    """

    STARTS = ["2026-12-19", "2026-02-29", "19 Dec 2026", "03/04/2026",
              "2026-12-19T08:00+08:00", "2026-12-19T08:00",
              "2026-12-19[Asia/Makassar]", "garbage", ""]
    ENDS = ["2026-12-21", "2026-12-18", "+3d", "21 Dec 2026", "garbage"]

    def test_matrix_never_crashes(self):
        for start, end in itertools.product(self.STARTS, self.ENDS):
            text = f"{start}..{end}"
            with self.subTest(text=text):
                try:
                    r = parse_range(text)
                except ChronoError:
                    continue
                self.assertGreaterEqual(r.end_utc, r.start_utc)
                self.assertGreaterEqual(r.inclusive_days, 1)


class Properties(unittest.TestCase):
    def test_roundtrip_random_dates(self):
        rng = random.Random(20261219)
        for _ in range(300):
            d = date(1, 1, 1) + timedelta(days=rng.randrange(0, 3_652_058))
            r = parse_range(d.isoformat())
            self.assertEqual(r.dates, [d.isoformat()])

    def test_duration_antisymmetry(self):
        a = parse_range("2026-01-01T00:00Z..2026-01-11T00:00Z")
        self.assertEqual(a.duration, timedelta(days=10))
        self.assertEqual(code_of("2026-01-11T00:00Z..2026-01-01T00:00Z"),
                         "E_RANGE_REVERSED")

    def test_fuzz_never_uncaught(self):
        rng = random.Random(42)
        alphabet = string.printable + "🎉٢٠"
        for _ in range(2000):
            text = "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 40)))
            try:
                parse_range(text)
            except ChronoError:
                pass
            # Any other exception type fails this test by escaping.


class Cli(unittest.TestCase):
    ROOT = Path(__file__).resolve().parent.parent

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, "-m", "chronorange", *args],
            cwd=self.ROOT, capture_output=True, text=True, timeout=30)

    def test_cli_success(self):
        proc = self.run_cli("2026-12-19..2026-12-21")
        self.assertEqual(proc.returncode, 0)
        self.assertIn("inclusive days  3", proc.stdout)

    def test_cli_json(self):
        proc = self.run_cli("--json", "2026-12-19..2026-12-21")
        self.assertEqual(proc.returncode, 0)
        self.assertIn('"inclusive_days": 3', proc.stdout)

    def test_cli_error_exit_code_and_message(self):
        proc = self.run_cli("03/04/2026")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("E_AMBIGUOUS", proc.stderr)
        self.assertIn("hint:", proc.stderr)

    def test_cli_attack_corpus_all_rejected(self):
        proc = self.run_cli("--attack")
        self.assertEqual(proc.returncode, 0)
        self.assertNotIn("ACCEPTED", proc.stdout)
        self.assertGreaterEqual(proc.stdout.count("rejected"), 20)


class CoverageEdges(unittest.TestCase):
    def test_unknown_weekday_name_refused(self):
        with self.assertRaises(ChronoError) as ctx:
            parse_range("Funday, 19 Dec 2026")
        self.assertEqual(ctx.exception.code, "E_FORMAT")

    def test_utc_zone_suffix(self):
        result = parse_range("2026-12-19T08:00[UTC]..2026-12-19T09:00[GMT]")
        self.assertEqual(result.duration.total_seconds(), 3600)


if __name__ == "__main__":
    unittest.main()
