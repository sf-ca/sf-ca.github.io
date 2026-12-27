"""A calendar to print, one month to an A5 page, set with Typst."""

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


def content(year: int, lang: str) -> dict:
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


def write(path: Path, year: int, lang: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as directory:
        root = Path(directory)
        source = root / "calendar.typ"
        template = files("sfca_bible").joinpath("calendar.typ")
        source.write_text(template.read_text(encoding="utf-8"), encoding="utf-8")
        data = json.dumps(content(year, lang), ensure_ascii=False)
        (root / "data.json").write_text(data, encoding="utf-8")
        # the same file on every run and every computer
        created = int(datetime(year, 1, 1, tzinfo=UTC).timestamp())
        subprocess.run(
            ["typst", "compile", "--input=data=data.json", "--ignore-system-fonts"]
            + [f"--font-path={FONTS}", f"--creation-timestamp={created}"]
            + [source, path],
            check=True,
        )
