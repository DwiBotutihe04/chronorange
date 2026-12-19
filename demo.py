"""Guided demo: valid ranges, then hostile input failing loudly.

Run: python3 demo.py
"""

from chronorange import ChronoError, parse_range

VALID = [
    "2026-12-19..2026-12-21",
    "Saturday, 19th Dec 2026 to 21 Dec 2026",
    "2026-12-19T02:00+08:00..+3d",
    "2028-02-28..2028-03-01",
]
INVALID = [
    "03/04/2026",                                  # ambiguous: refused
    "2026-02-29",                                  # not a leap year
    "Fri, 19 Dec 2026",                            # weekday contradicts date
    "2026-03-29T01:30[Europe/London]..2026-03-30",  # DST gap
    "2026-12-19T02:00",                            # no time zone
]


def show(text, **kwargs):
    print(f"\n>>> {text!r}" + (f"  {kwargs}" if kwargs else ""))
    try:
        r = parse_range(text, **kwargs)
    except ChronoError as err:
        print(f"    REJECTED {err.code}: {err.message}")
        if err.hint:
            print(f"    hint: {err.hint}")
        return
    data = r.to_dict()
    print(f"    {data['start_utc']}  ->  {data['end_utc']}")
    print(f"    {r.inclusive_days} inclusive day(s), duration {r.duration}")
    for step in r.trace:
        print(f"    trace: {step}")


if __name__ == "__main__":
    print("== valid input ==")
    for sample in VALID:
        show(sample)
    show("03/04/2026..05/04/2026", locale="DMY")
    print("\n== hostile input: every one fails loudly, none is guessed ==")
    for sample in INVALID:
        show(sample)
