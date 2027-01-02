"""The app to follow the Bible reading, from the files in `app/`.

It needs no rebuild in a new year: it is given the plans for every length of year, and
works out the days by itself, as `plan.reading` does.
"""

import csv
import hashlib
import json
import shutil
from pathlib import Path

from . import DATA, LANGS, plan

SOURCE = Path(__file__).parent / "app"
#: Languages with a font to fetch, for devices that have none: its name in `serif-*.woff2`
FONTS = {"zh-Hant": "tc", "zh-Hans": "sc", "ko": "kr"}
#: How many days each part of the plan can have to cover, depending on the year
DAYS = {"ot": (365, 366), "nt": (260, 261, 262), "psalms": (104, 105, 106)}
#: The Old Testament ends here. Logos counts the Apocrypha next, from 40 to 60.
LAST_OT = 39


def rows(name: str) -> list[dict[str, str]]:
    with open(DATA / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def books() -> dict[str, dict]:
    """What the app needs of each book. Every Bible offered has its language here."""
    out = {}
    langs = {*LANGS, *(row["lang"] for row in rows("app-bibles.csv"))}
    for number, row in enumerate(rows("books.csv"), 1):
        chapters = row["verses"].split()
        out[row["en"]] = {
            "names": {lang: row[lang] for lang in sorted(langs)},
            "abbrev": row["biblia"],
            "number": number if number <= LAST_OT else number + 21,
        }
        if len(chapters) == 1:
            out[row["en"]]["whole"] = f"1:1-{chapters[0]}"
    return out


def characters(lang: str) -> str:
    """The characters that the app shows in Chinese or Korean."""
    words = [row[lang] for row in rows("books.csv")]
    if lang in LANGS:
        text = (SOURCE / "text.js").read_text(encoding="utf-8")
        words.append(text.split(f'"{lang}": {{\n')[1].split("\n  },\n")[0])
        words.append("年月日星期上午下午")  # in dates, from the browser
    for row in rows("app-bibles.csv"):
        if row["lang"] == lang:
            words += [row["label"], row["title"]]
    return "".join(sorted({c for c in "".join(words) if ord(c) >= 0x1100}))


def data() -> str:
    """The plans, the books and the Bibles, as a JavaScript module."""
    plans = {
        name: {days: [str(p) for p in plan.section(name, days)] for days in lengths}
        for name, lengths in DAYS.items()
    }
    parts = {"PLAN": plans, "BOOKS": books(), "BIBLES": rows("app-bibles.csv")}
    return "".join(
        f"export const {name} = {json.dumps(value, ensure_ascii=False)};\n"
        for name, value in parts.items()
    )


def build(out: Path) -> None:
    """Write the app to `out`, a folder that does not exist yet."""
    shutil.copytree(SOURCE, out)
    (out / "data.js").write_text(data(), encoding="utf-8")
    # The service worker keeps these files for use offline, and fetches them again when
    # one changes. Fonts are left for it to keep when a device turns out to need them.
    worker = out / "sw.js"
    names = sorted(path.name for path in out.iterdir() if path != worker)
    digest = hashlib.sha256()
    for name in names:
        digest.update(name.encode() + (out / name).read_bytes())
    kept = ["./", *(name for name in names if not name.endswith(".woff2"))]
    text = worker.read_text(encoding="utf-8")
    for mark, value in (
        ('"__VERSION__"', digest.hexdigest()[:12]),
        ('["__FILES__"]', kept),
    ):
        text = text.replace(mark, json.dumps(value))
    worker.write_text(text, encoding="utf-8")
