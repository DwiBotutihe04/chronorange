# ChronoRange — a date-range parser that refuses to guess

![ChronoRange hero](assets/hero.png)

![ChronoRange animated demo](assets/demo.gif)

**Discipline: Precision** · Code Olympics Winter Championship 2026

Most date parsers are helpful in the worst way: feed them `03/04/2026` and
they silently pick a meaning; feed them a local time that never happened
(DST spring-forward) and they silently shift it; feed them a weekday that
contradicts the date and they ignore one of the two. ChronoRange does the
opposite. Every ambiguity is a structured error with a stable code and a
fix hint, and every successful parse returns a **trace** explaining each
interpretation decision, so the result can be audited instead of trusted.

## Run it

Requires Python 3.9+ (standard library only — nothing to install).

```bash
python3 -m chronorange "2026-12-19..2026-12-21"
python3 -m chronorange --json "19 Dec 2026 to 21 Dec 2026"
python3 -m chronorange --locale DMY "03/04/2026..05/04/2026"
python3 -m chronorange --attack     # watch 20 hostile inputs fail loudly
python3 demo.py                     # guided tour of valid + invalid input
```

## Test it (one command)

```bash
python3 -m unittest discover -s tests -v
```

49 tests, standard library `unittest`, no network, under a second.

## Quality gates and benchmark

```bash
make quality   # compileall + AST lint + secret scan + core coverage
make bench     # 7 runs x 2,000 iterations, correctness asserted in-loop
make assets    # re-render hero.png, demo.gif and demo.mp4 locally
```

Latest local gate: **49 tests OK**, core line coverage **86.8%**
(standard-library `trace`). Benchmark medians on the build VM:
ISO range **19.0 µs/op**, named range **21.7 µs/op**, relative end
**25.4 µs/op**, ambiguous-input rejection **6.8 µs/op**
(7 runs × 2,000 iterations; ranges in `tools/benchmark.py` output).
A GitHub Actions matrix for Python 3.9–3.13 is prepared in `.github/workflows/ci.yml`.

## Grammar

| Shape | Example | Meaning |
|---|---|---|
| ISO dates | `2026-12-19..2026-12-21` | both days inclusive (start-of-day → end-of-day, UTC) |
| Single date | `2026-12-19` | that one day |
| Named months | `19 Dec 2026 to 21 December 2026` | either order; weekday/ordinal checked if present |
| ISO datetimes | `2026-12-19T02:00+08:00..2026-12-19T10:00+08:00` | exact instants, normalized to UTC |
| Named zone | `2026-12-19T08:00[Asia/Makassar]` | IANA zone; DST gap/fold policed |
| Relative end | `2026-12-19T00:00Z..+3d` | `+Nd`, `+Nw`, `+Nh` from the start instant |
| Slash dates | `03/04/2026` | **refused** unless `--locale DMY` or `--locale MDY` |

Separators: `..`, `to`, `–`, `—`, ` - `.

Library use:

```python
from chronorange import parse_range, ChronoError

result = parse_range("2026-12-19..2026-12-21")
result.inclusive_days        # 3
result.to_dict()["trace"]    # why each endpoint was read the way it was
```

## Claims, and the tests that prove them

| Claim | Proven by |
|---|---|
| Inclusive date ranges, single day, all separators | `HappyPaths` |
| Leap years incl. century rules (1900 ✗, 2000 ✓, 2100 ✗) | `test_century_leap_rules`, `test_leap_day_valid_in_leap_year` |
| Slash dates refused without an explicit locale — even when only one reading is possible | `AmbiguityRefusal.test_slash_without_locale_refused` |
| Naive datetimes refused (no zone = unknowable instant) | `test_naive_datetime_refused` |
| Weekday and ordinal contradictions refused | `test_weekday_mismatch_refused`, `test_wrong_ordinal_refused` |
| DST spring-forward gap rejected; fall-back fold needs explicit `fold=0/1` | `DstHandling` |
| Impossible dates/times, leap second, out-of-range offsets, reversed ranges (incl. reversed only after UTC conversion), unknown zones, overflow | `ImpossibleInput` |
| Empty, huge (100 KB), null bytes, control chars, non-ASCII digits, non-string types | `HostileInput` |
| 45-cell pairwise matrix (format × validity × zone × direction): parse sanely or raise `ChronoError`, never crash | `PairwiseMatrix` |
| 300 seeded random dates round-trip; 2,000 seeded fuzz strings never raise anything but `ChronoError` | `Properties` |
| CLI exit codes (0 ok / 2 structured error), `--json`, `--attack` corpus all rejected | `Cli` |

## Error codes

`E_EMPTY` `E_TOO_LONG` `E_TYPE` `E_FORMAT` `E_AMBIGUOUS` `E_TZ_MISSING`
`E_TZ_UNKNOWN` `E_IMPOSSIBLE_DATE` `E_IMPOSSIBLE_TIME` `E_LEAP_SECOND`
`E_OFFSET_RANGE` `E_DST_GAP` `E_DST_FOLD` `E_WEEKDAY_MISMATCH`
`E_RANGE_REVERSED` `E_OVERFLOW` — each with a message naming the offending
input and a hint for fixing it.

## Design decisions

- **Refuse, don't repair.** A wrong-but-confident date is worse than an
  error. The caller states locale/fold explicitly; the trace records that
  they did.
- **Date-only means the whole day**, start-of-day to end-of-day, so
  `19..21 Dec` is 3 inclusive days — the meaning humans intend.
- **Standard library only** (`datetime`, `zoneinfo`, `re`). Every behavior
  is explainable line by line; there is no dependency whose lenient parsing
  could smuggle a guess back in.
- **Bounded everything**: 4,096-char input cap, listed dates capped at 366
  with a `dates_truncated` flag, offsets limited to the real-world
  −12:00..+14:00.

## Not handled (stated plainly)

- Natural language beyond the grammar above (`next Friday`, `tomorrow`) —
  rejected as `E_FORMAT`, by design.
- Non-Gregorian calendars, BC years, and leap seconds — rejected, not
  approximated.
- Times without seconds are fine; sub-microsecond fractions are rejected
  rather than rounded.

## AI tools disclosure (R7)

Built with an AI coding assistant (Muse) during the 72-hour window: the
assistant wrote the parser, tests, and this README from a pre-kickoff
concept and test matrix; the human entrant directed the design rules
(refuse ambiguity, structured errors, trace), reviewed the code, and can
explain every part of it.
