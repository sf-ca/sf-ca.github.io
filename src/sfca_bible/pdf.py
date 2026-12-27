"""Prints on A5 paper, set with Typst: a calendar, and the study plan on one page."""

import calendar
import json
import subprocess
from datetime import UTC, datetime
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

from . import ics, plan
from .bible import REVIEW, Passage, Review
from .fonts import FONTS
from .text import MONTHS, TEXT, WEEKDAYS

TYPESETTING = {
    "en": {"lang": "en", "region": "US", "size": 8.5, "fonts": ["EB Garamond"]},
    "zh-Hant": {
        "lang": "zh",
        "region": "TW",
        "size": 8,
        "fonts": ["EB Garamond", "Noto Serif TC"],
    },
    "zh-Hans": {
        "lang": "zh",
        "region": "CN",
        "size": 8,
        "fonts": ["EB Garamond", "Noto Serif SC"],
    },
}


def passages(items: list[plan.Item]) -> list[Passage]:
    """The passages themselves, without the word for review."""
    found = [item.passage if isinstance(item, Review) else item for item in items]
    return [passage for passage in found if passage]


def calendar_content(year: int, lang: str) -> dict:
    """Everything `calendar.typ` shows. Weeks start on Sunday."""
    reading, study = dict(plan.reading(year)), dict(plan.study(year, lang))
    months = []
    for month, name in enumerate(MONTHS[lang], 1):
        weeks = calendar.Calendar(calendar.SUNDAY).monthdatescalendar(year, month)
        months.append(
            {
                "name": name,
                "study": any(day.month == month for day in study),
                "weeks": [
                    [
                        {
                            "day": day.day,
                            "reading": [p.title(lang) for p in reading[day]],
                            "review": any(
                                isinstance(p, Review) for p in study.get(day, [])
                            ),
                            "study": [
                                p.title(lang) for p in passages(study.get(day, []))
                            ],
                        }
                        if day.month == month
                        else None
                        for day in week
                    ]
                    for week in weeks
                ],
            }
        )
    return {
        "year": year,
        "title": ics.TITLES["all"][lang],
        "church": TEXT[lang]["church"],
        "reading": TEXT[lang]["reading"],
        "study": TEXT[lang]["study"],
        "review": REVIEW[lang],
        "weekdays": WEEKDAYS[lang][-1:] + WEEKDAYS[lang][:-1],
        "months": months,
        **TYPESETTING[lang],
    }


def study_content(year: int, lang: str) -> dict:
    """Everything `study.typ` shows."""
    days = [(day, item) for day, items in plan.study(year, lang) for item in items]
    extra = plan.sheet(year, lang)
    return {
        "year": year,
        "title": TEXT[lang]["schedule"],
        "church": TEXT[lang]["church"],
        "bible": TEXT[lang]["bible"],
        "months": [
            {
                "name": name[:3],  # Jan, or up to 十二月
                "days": [
                    {
                        "day": day.day,
                        "title": item.title(lang),
                        "review": isinstance(item, Review),
                    }
                    for day, item in days
                    if day.month == month
                ],
            }
            for month, name in enumerate(MONTHS[lang], 1)
        ],
        **TYPESETTING[lang],
        **extra,
        "verses": [
            {"title": passage.title(lang), "text": text}
            for passage, text in extra["verses"]
        ],
    }


def write_calendar(path: Path, year: int, lang: str) -> None:
    typeset(path, "calendar.typ", calendar_content(year, lang))


def write_study(path: Path, year: int, lang: str) -> None:
    typeset(path, "study.typ", study_content(year, lang))


def typeset(path: Path, name: str, content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / name
        template = files("sfca_bible").joinpath(name)
        source.write_text(template.read_text(encoding="utf-8"), encoding="utf-8")
        data = json.dumps(content, ensure_ascii=False)
        (root / "data.json").write_text(data, encoding="utf-8")
        # the same file on every run and every computer
        created = int(datetime(content["year"], 1, 1, tzinfo=UTC).timestamp())
        subprocess.run(
            ["typst", "compile", "--input=data=data.json", "--ignore-system-fonts"]
            + [f"--font-path={FONTS}", f"--creation-timestamp={created}"]
            + [source, path],
            check=True,
        )
