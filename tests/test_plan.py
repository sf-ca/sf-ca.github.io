import json
from datetime import date
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

import pytest
from icalendar import Calendar

from sfca_bible import DATA, LANGS, ics, plan
from sfca_bible.bible import books

NAMES = list(books())
SECTIONS = {
    "ot": [name for name in NAMES[:39] if name != "Psalms"],
    "nt": NAMES[39:],
    "psalms": ["Psalms"],
}
#: Digests of the events made by the generator this package replaced.
LEGACY = json.loads((Path(__file__).parent / "legacy.json").read_text())


@pytest.mark.parametrize(
    ("section", "days"),
    [("ot", 365), ("ot", 366), ("nt", 260), ("nt", 261), ("nt", 262)]
    + [("psalms", 104), ("psalms", 105), ("psalms", 106)],
)
def test_section_covers_every_verse_once_in_order(section, days):
    read = [(p.book, *v) for p in plan.section(section, days) for v in p.verses()]
    assert read == [
        (book, chapter, verse)
        for book in SECTIONS[section]
        for chapter, count in enumerate(books()[book].verses, 1)
        for verse in range(1, count + 1)
    ]


@pytest.mark.parametrize("year", range(2020, 2101))
def test_reading_fills_every_day(year):
    days = [day for day, _ in plan.reading(year)]
    assert (days[0], days[-1]) == (date(year, 1, 1), date(year, 12, 31))
    assert all((b - a).days == 1 for a, b in pairwise(days))


def test_no_plan_for_an_impossible_length():
    with pytest.raises(ValueError, match="366 readings for 367 days"):
        plan.section("ot", 367)


@pytest.mark.parametrize("path", sorted((DATA / "study").glob("*.txt")), ids=str)
def test_study_plans_parse(path):
    assert plan.load(path)


def test_study_days():
    assert plan.study(2024, "en")[0][0] == date(2024, 1, 5)  # Friday
    assert plan.study(2024, "zh-Hant")[0][0] == date(2024, 1, 6)  # Saturday
    assert plan.study(1999, "en") == []


def events(content: bytes) -> list[tuple[str, str, str]]:
    return sorted(
        (str(e["DTSTART"].dt), str(e["SUMMARY"]), str(e["DESCRIPTION"]))
        for e in Calendar.from_ical(content).walk("VEVENT")
    )


@pytest.mark.parametrize("key", LEGACY)
def test_same_events_as_the_old_generator(key):
    year, kind, lang = key.split()
    days = plan.reading(int(year)) if kind == "reading" else plan.study(int(year), lang)
    rows = events(ics.calendar("", {kind: days}, lang))
    text = "\n".join("\t".join(row) for row in rows)
    assert sha256(text.encode()).hexdigest()[:16] == LEGACY[key]


@pytest.mark.parametrize("lang", LANGS)
def test_calendar_is_reproducible_with_unique_uids(lang):
    plans = {"reading": plan.reading(2024), "study": plan.study(2024, lang)}
    content = ics.calendar("", plans, lang)
    assert content == ics.calendar("", plans, lang)
    uids = [e["UID"] for e in Calendar.from_ical(content).walk("VEVENT")]
    assert len(uids) == len(set(uids)) == 366 + 39
