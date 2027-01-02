"""The web page to embed on the church's website, with calendar feeds and prints."""

import re
import shutil
from html import escape
from importlib.resources import files
from itertools import groupby
from pathlib import Path
from string import Template
from urllib.parse import quote

from . import LANGS, ics, pdf, plan
from .bible import FIRST, Review, versions
from .fonts import FONTS
from .plan import Item
from .text import MONTHS, NAMES, TEXT, WEEKDAYS

#: Years to show after the current one. The study plan of a year can come late, but
#: its reading is known, so there is always at least a year of it ahead.
AHEAD = 2
#: Passages open through this page, which goes on to biblia.com by itself. An iPhone
#: with the Logos app would open a direct link in the app, which wants to sell the Bible.
OPEN = """<!doctype html>
<meta charset="utf-8">
<meta name="robots" content="noindex">
<title>biblia.com</title>
<script>
  const passage = location.hash.slice(1);
  if (/^[\\w-]+\\/[\\w.-]+$/.test(passage)) location.replace("https://biblia.com/bible/" + passage);
</script>
"""
#: Read by Cloudflare. The first page is in the language that the church's website embeds.
#: `/bible/` is where everything was until January 2027.
REDIRECTS = """/ /zh-Hant/ 302
/bible/* /:splat 302
"""


def item_html(item: Item, lang: str) -> str:
    """A passage, linked to the first Bible. The page can switch to the others."""
    # word joiners keep a range such as 22–26 on one line
    title = item.title(lang).replace("–", "\u2060–\u2060")
    links = item.links(lang)
    title = f'<a href="{escape(links[0][1])}">{title}</a>' if links else title
    kind = ' class="review"' if isinstance(item, Review) else ""
    return f"<span{kind}>{title}</span>"


def verses_html(year: int, lang: str) -> str:
    """The key verses of the year's study, as on the printed schedule."""
    out = []
    for passage, text in plan.sheet(year, lang)["verses"]:
        # the divine name in small capitals, and words between asterisks stressed
        text = escape(text, quote=False).replace(
            "LORD", '<span class="lord">Lord</span>'
        )
        text = re.sub(r"\*(.+?)\*", r"<strong>\1</strong>", text)
        out.append(
            f"<blockquote><p>{text}</p>"
            f"<footer>{item_html(passage, lang)} {TEXT[lang]['bible']}</footer></blockquote>"
        )
    return f'<aside id="v{year}">{"".join(out)}</aside>' if out else ""


def months_html(plans: dict[str, list[plan.Day]], lang: str) -> str:
    """A section for each month of a year. The style sheet makes a grid or a list."""
    rows = sorted(
        ((day, kind, items) for kind in plans for day, items in plans[kind]),
        key=lambda row: row[:2],
    )
    weekdays = "".join(
        f"<span>{name}</span>" for name in WEEKDAYS[lang][-1:] + WEEKDAYS[lang][:-1]
    )
    out = []
    for (year, month), in_month in groupby(rows, lambda r: (r[0].year, r[0].month)):
        name = MONTHS[lang][month - 1]
        out.append(f'<section id="m{year}-{month:02}">')
        out.append(f'<h2 data-short="{name[:3]}"><span>{name} {year}</span></h2>')
        out.append(f'<div class="week" aria-hidden="true">{weekdays}</div><ol>')
        for day, entries in groupby(in_month, lambda r: r[0]):
            entries = list(entries)
            kinds = [f"w{day.isoweekday() % 7}"]
            if any(kind == "study" for _, kind, _ in entries):
                kinds.append("has-study")
            out.append(
                f'<li id="d{day}" class="{" ".join(kinds)}"><time datetime="{day}">'
                f"<b>{day.day}</b> <span>{WEEKDAYS[lang][day.weekday()]}</span></time>"
                "<div>"
            )
            for _, kind, items in entries:
                heading = f"<i>{TEXT[lang]['study']}</i>" if kind == "study" else ""
                passages = "".join(item_html(i, lang) for i in items)
                out.append(f'<p class="{kind}">{heading}{passages}</p>')
            out.append("</div></li>")
        out.append("</ol></section>")
    return "\n".join(out)


def year_html(year: int, lang: str) -> str:
    plans = {"reading": plan.reading(year), "study": plan.study(year, lang)}
    kind = "year has-study" if plans["study"] else "year"
    meeting = plan.sheet(year, lang).get("meeting", "")
    return (
        f'<div class="{kind}"><p class="meeting"><b>{year}</b> {meeting}</p>'
        f"{months_html(plans, lang)}</div>"
    )


def bibles_html(lang: str) -> str:
    """A menu of the Bibles that passages can link to, for English.

    Chinese has one Bible in each script; `scripts/update_bibles.py` tells of more.
    """
    if lang != "en":
        return ""
    options = [
        f'<option value="{row["stem"]}" data-label="{escape(row["label"])}">'
        f"{escape(row['label'])} – {escape(row['title'])}</option>"
        for row in versions(lang)
    ]
    options.insert(len(FIRST), "<hr>")
    return (
        '<label class="pick"><span id="bible-label"></span>'
        f'<select id="bible" aria-label="{TEXT[lang]["version"]}">'
        f"{''.join(options)}</select></label>"
    )


def build(out: Path, year: int, url: str) -> None:
    """Write the whole site, covering `year` and the years after it.

    A year can be printed once it has a study plan. The app that the page links to, in
    `app/`, is built on its own afterwards: see the tasks in pyproject.toml.
    """
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (out / "_redirects").write_text(REDIRECTS, encoding="utf-8")
    shutil.copytree(
        FONTS,
        out / "fonts",
        ignore=lambda _, names: [
            name for name in names if not name.endswith((".woff2", ".txt"))
        ],
    )
    page = files("sfca_bible").joinpath("page.html").read_text(encoding="utf-8")
    (out / "open").mkdir()
    (out / "open" / "index.html").write_text(OPEN, encoding="utf-8")
    years = range(year, year + AHEAD + 1)
    for lang in LANGS:
        plans = {
            "reading": [day for y in years for day in plan.reading(y)],
            "study": [day for y in years for day in plan.study(y, lang)],
        }
        title = ics.TITLES["all"][lang]
        (out / f"{lang}.ics").write_bytes(ics.calendar(title, plans, lang))
        prints, sheets = [], []
        for y in years:
            if plan.study(y, lang):
                study, months = f"{y}-bible-study-{lang}.pdf", f"{y}-{lang}.pdf"
                pdf.write_study(out / study, y, lang)
                pdf.write_calendar(out / months, y, lang)
                words = TEXT[lang]
                for name, what, size in (
                    (study, words["study"], words["page"]),
                    (months, words["calendar"], words["pages"]),
                ):
                    label = f"{words['print']} {y} {what} <small>{size}</small>"
                    prints.append(f'<a href="../{name}">{label}</a>')
                sheets.append(f'<a href="../{study}">{words["print"]} {y}</a>')
        webcal = f"webcal://{url.split('://', 1)[-1]}/{lang}.ics"
        google = "https://calendar.google.com/calendar/render?cid="
        text = Template(page).substitute(
            {f"t_{key}": value for key, value in TEXT[lang].items()},
            lang=lang,
            title=title,
            webcal=webcal,
            google=google + quote(webcal, safe=""),
            prints="".join(prints),
            sheets="".join(sheets),
            languages="".join(
                f'<a class="menu" href="../{other}/" lang="{other}"'
                f"{' aria-current="page"' if other == lang else ''}>{NAMES[other]}</a>"
                for other in LANGS
            ),
            bibles=bibles_html(lang),
            years="".join(year_html(y, lang) for y in years),
            soon="" if plans["study"] else f'<p class="soon">{TEXT[lang]["soon"]}</p>',
            verses="".join(verses_html(y, lang) for y in years),
        )
        (out / lang).mkdir()
        (out / lang / "index.html").write_text(text, encoding="utf-8")
