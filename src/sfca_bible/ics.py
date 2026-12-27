"""iCalendar files."""

from datetime import UTC, date, datetime
from html import escape

from icalendar import Calendar, Event

from .plan import Day, Item

TITLES = {
    "reading": {
        "en": "SFCA Bible Reading Plan",
        "zh-Hant": "三藩市基督教會讀經進度",
        "zh-Hans": "三藩市基督教会读经进度",
    },
    "study": {
        "en": "SFCA Bible Study Plan",
        "zh-Hant": "三藩市基督教會查經進度",
        "zh-Hans": "三藩市基督教会查经进度",
    },
    "all": {
        "en": "SFCA Bible Plan",
        "zh-Hant": "三藩市基督教會聖經進度",
        "zh-Hans": "三藩市基督教会圣经进度",
    },
}


def describe(passage: Item, lang: str) -> str:
    """HTML links to the passage, one for each Bible."""
    label, links = passage.label(lang), passage.links(lang)
    return (
        label
        if not links
        else " / ".join(
            f'<a href="{escape(url)}">{label}{f" ({bible})" if bible else ""}</a>'
            for bible, url in links
        )
    )


def event(kind: str, day: date, passages: list[Item], lang: str) -> Event:
    result = Event()
    # the same on every run, so that importing again updates instead of duplicating
    result.add("uid", f"{kind}-{day}-{lang}@sf-ca.org")
    result.add("dtstamp", datetime(day.year, 1, 1, tzinfo=UTC))
    result.add("dtstart", day)
    result.add("summary", "; ".join(p.label(lang) for p in passages))
    result.add("description", "\n".join(describe(p, lang) for p in passages))
    result.add("transp", "TRANSPARENT")  # do not mark people as busy all day
    return result


def calendar(title: str, plans: dict[str, list[Day]], lang: str) -> bytes:
    """A calendar file from {"reading": days, "study": days}."""
    result = Calendar()
    result.add("prodid", "-//sf-ca.org//Bible plan//EN")
    result.add("version", "2.0")
    result.add("x-wr-calname", title)
    for kind, days in plans.items():
        for day, passages in days:
            result.add_component(event(kind, day, passages, lang))
    return result.to_ical()
