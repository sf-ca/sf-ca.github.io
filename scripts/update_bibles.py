"""Refresh data/bibles.csv from the list of versions on biblia.com.

Prints a notice for each Chinese script that has more than one version: the page
offers no choice of Chinese Bible, because there was only one of each in 2026.
"""

import csv
import re
import sys
from html import unescape
from urllib.request import Request, urlopen

from sfca_bible import DATA
from sfca_bible.bible import BIBLES, BIBLIA

LANGUAGES = {
    "English": "en",
    "Traditional Chinese": "zh-Hant",
    "Simplified Chinese": "zh-Hans",
}


#: Douay-Rheims counts most psalms one lower, so a link would open the wrong psalm.
LEFT_OUT = {"douayrheims"}


def text(html: str, kind: str) -> str:
    found = re.search(rf'<span class="version-{kind}">(.*?)</span>', html, re.DOTALL)
    return unescape(found[1]).strip() if found else ""


def parse(page: str) -> list[dict[str, str]]:
    """The versions in our languages. The address can differ from the short name."""
    rows = []
    for group in page.split('<section class="version-group">')[1:]:
        heading = re.search(r'<h2 class="version-language">(.*?)</h2>', group)
        lang = LANGUAGES.get(heading[1].strip()) if heading else None
        if not lang:
            continue
        for stem, body in re.findall(
            r'href="/bible/([\w-]+)">(.*?)</a>', group, re.DOTALL
        ):
            label, title = text(body, "label"), text(body, "title")
            row = {"lang": lang, "label": label, "title": title or label, "stem": stem}
            # these hold none of the books in our plans
            if "Apocrypha" not in row["title"] and stem not in LEFT_OUT:
                rows.append(row)
    return rows


def check(rows: list[dict[str, str]]) -> None:
    """Stop, and so keep the last good list, if biblia.com changed its page."""
    found = {(row["lang"], row["stem"]) for row in rows}
    needed = {(lang, stem) for lang in BIBLES for _, stem in BIBLES[lang]}
    if missing := needed - found:
        raise SystemExit(f"biblia.com no longer lists {sorted(missing)}")
    if not all(row["label"] for row in rows) or len(rows) < 15:
        raise SystemExit("cannot read the list on biblia.com: has the page changed?")


def main() -> None:
    request = Request(f"{BIBLIA}/", headers={"User-Agent": "Mozilla/5.0"})
    with urlopen(request, timeout=60) as response:
        rows = parse(response.read().decode())
    check(rows)
    rows.sort(key=lambda row: (row["lang"], row["label"].casefold()))
    with open(DATA / "bibles.csv", "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} versions", file=sys.stderr)
    for lang in ("zh-Hant", "zh-Hans"):
        labels = [row["label"] for row in rows if row["lang"] == lang]
        if len(labels) > 1:
            print(f"- {lang}: {', '.join(labels)}")


if __name__ == "__main__":
    main()
