"""The web page to embed on the church's website, with calendar feeds and prints."""

import shutil
from html import escape
from importlib.resources import files
from itertools import groupby
from pathlib import Path
from string import Template
from urllib.parse import quote

from . import LANGS, ics, pdf, plan
from .fonts import FONTS
from .plan import Item
from .text import MONTHS, NAMES, TEXT, WEEKDAYS

HOME = '<!doctype html><meta http-equiv="refresh" content="0; url=https://sf-ca.org/">'


def item_html(item: Item, lang: str) -> str:
    """A passage. With several Bibles, the first is behind the passage itself."""
    title, links = item.title(lang), item.links(lang)
    if not links:
        return f"<span>{title}</span>"
    if len(links) == 1:
        return f'<span><a href="{escape(links[0][1])}">{title}</a></span>'
    bibles = " ".join(f'<a href="{escape(url)}">{bible}</a>' for bible, url in links)
    return f"<span>{title} <small>{bibles}</small></span>"


def days_html(plans: dict[str, list[plan.Day]], lang: str) -> str:
    rows = sorted(
        ((day, kind, items) for kind in plans for day, items in plans[kind]),
        key=lambda row: row[:2],
    )
    out = []
    for (year, month), in_month in groupby(rows, lambda r: (r[0].year, r[0].month)):
        name = MONTHS[lang][month - 1]
        out.append(f"<section><h2>{name} <span>{year}</span></h2><ol>")
        for day, entries in groupby(in_month, lambda r: r[0]):
            weekday = WEEKDAYS[lang][day.weekday()]
            sunday = ' class="sunday"' if day.weekday() == 6 else ""
            out.append(
                f'<li id="d{day}"{sunday}><time datetime="{day}">'
                f"<b>{day.day}</b> {weekday}</time><div>"
            )
            for _, kind, items in entries:
                heading = f"<i>{TEXT[lang]['study']}</i>" if kind == "study" else ""
                passages = "".join(item_html(item, lang) for item in items)
                out.append(f'<p class="{kind}">{heading}{passages}</p>')
            out.append("</div></li>")
        out.append("</ol></section>")
    return "\n".join(out)


def build(root: Path, year: int, url: str) -> None:
    """Write the whole site, covering `year` and the year after.

    A year can be printed once it has a study plan.
    """
    if root.exists():
        shutil.rmtree(root)
    out = root / "bible"
    out.mkdir(parents=True)
    (root / "index.html").write_text(HOME, encoding="utf-8")
    shutil.copytree(
        FONTS,
        out / "fonts",
        ignore=lambda _, names: [
            name for name in names if not name.endswith((".woff2", ".txt"))
        ],
    )
    page = files("sfca_bible").joinpath("page.html").read_text(encoding="utf-8")
    years = (year, year + 1)
    for lang in LANGS:
        plans = {
            "reading": [day for y in years for day in plan.reading(y)],
            "study": [day for y in years for day in plan.study(y, lang)],
        }
        title = ics.TITLES["all"][lang]
        (out / f"{lang}.ics").write_bytes(ics.calendar(title, plans, lang))
        prints = []
        for y in years:
            if plan.study(y, lang):
                pdf.write(out / f"{y}-{lang}.pdf", y, lang)
                prints.append(
                    f'<a href="../{y}-{lang}.pdf">{TEXT[lang]["print"]} {y}</a>'
                )
        webcal = f"webcal://{url.split('://', 1)[-1]}/bible/{lang}.ics"
        google = "https://calendar.google.com/calendar/render?cid="
        text = Template(page).substitute(
            {f"t_{key}": value for key, value in TEXT[lang].items()},
            lang=lang,
            title=title,
            webcal=webcal,
            google=google + quote(webcal, safe=""),
            prints="".join(prints),
            languages="".join(
                f'<a href="../{other}/" lang="{other}"'
                f"{' aria-current="page"' if other == lang else ''}>{NAMES[other]}</a>"
                for other in LANGS
            ),
            days=days_html(plans, lang),
        )
        (out / lang).mkdir()
        (out / lang / "index.html").write_text(text, encoding="utf-8")
