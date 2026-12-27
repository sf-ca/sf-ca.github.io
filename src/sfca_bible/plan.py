"""Which passages fall on which day.

Bible reading repeats every year: the Old Testament every day, with the New
Testament from Monday to Friday and Psalms at the weekend. The number of
weekdays varies from year to year, so each plan is stored at its shortest and
`splits.csv` says which reading to split in two for a longer year.

Bible study is weekly and has its own plan for each year.
"""

import csv
import tomllib
from datetime import date, timedelta
from pathlib import Path

from . import DATA
from .bible import Passage, Review, parse

FRIDAY, SATURDAY = 4, 5
STUDY_WEEKDAY = {"en": FRIDAY, "zh-Hant": SATURDAY, "zh-Hans": SATURDAY}

type Item = Passage | Review
type Day = tuple[date, list[Item]]


def load(path: Path) -> list[Item]:
    """Read a file with one passage or review per line."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [parse(line) for line in lines if line.strip()]


def section(name: str, days: int) -> list[Item]:
    """The plan for `ot`, `nt` or `psalms`, stretched to a number of days."""
    plan = load(DATA / "reading" / f"{name}.txt")
    with open(DATA / "reading" / "splits.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["section"] == name and int(row["days"]) <= days:
                at = plan.index(Passage.parse(row["joined"]))
                plan[at : at + 1] = map(Passage.parse, (row["first"], row["second"]))
    if len(plan) != days:
        raise ValueError(f"{name}: plan has {len(plan)} readings for {days} days")
    return plan


def reading(year: int) -> list[Day]:
    start = date(year, 1, 1)
    days = [start + timedelta(i) for i in range((date(year + 1, 1, 1) - start).days)]
    weekend = [day.weekday() >= SATURDAY for day in days]
    ot = iter(section("ot", len(days)))
    nt = iter(section("nt", weekend.count(False)))
    psalms = iter(section("psalms", weekend.count(True)))
    return [
        (day, [next(psalms if off else nt), next(ot)])
        for day, off in zip(days, weekend, strict=True)
    ]


def study(year: int, lang: str) -> list[Day]:
    """Weekly from the first study day of the year; empty if there is no plan.

    `<year>-zh.txt` is used for Chinese when it exists, else `<year>.txt`.
    """
    path = DATA / "study" / f"{year}.txt"
    if lang.startswith("zh"):
        chinese = path.with_stem(f"{year}-zh")
        path = chinese if chinese.exists() else path
    if not path.exists():
        return []
    start = date(year, 1, 1)
    first = start + timedelta((STUDY_WEEKDAY[lang] - start.weekday()) % 7)
    return [(first + timedelta(weeks=i), [p]) for i, p in enumerate(load(path))]


def sheet(year: int, lang: str) -> dict:
    """What `<year>.toml` adds to the printed study plan: `meeting` and `verses`."""
    path = DATA / "study" / f"{year}.toml"
    if not path.exists():
        return {"verses": []}
    extra = tomllib.loads(path.read_text(encoding="utf-8")).get(lang, {})
    verses = [(Passage.parse(ref), text) for ref, text in extra["verses"].items()]
    return {**extra, "verses": verses}
