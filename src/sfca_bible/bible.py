"""Books and passages of the Bible."""

import csv
import re
from dataclasses import dataclass
from functools import cache

from . import DATA, LANGS

BIBLIA = "https://biblia.com/bible"
#: Bibles that calendar events link to, as (label, biblia.com name). The page links
#: to the first, and offers every one in `versions`. One Bible needs no label.
BIBLES = {
    "en": [("NKJV", "nkjv"), ("ESV", "esv")],
    "zh-Hant": [("", "hlybbltrdshndtn")],
    "zh-Hans": [("", "hlybblsmpshndtn")],
}
#: English Bibles to offer first, in this order. The others are alphabetical.
FIRST = ["NKJV", "ESV", "NASB95", "LSB"]
REVIEW = {"en": "Review", "zh-Hant": "溫習", "zh-Hans": "温习"}

#: 1 | 1-4 | 1:1-56 | 1:57-2:20
REF = re.compile(r"(\d+)(?::(\d+))?(?:-(?:(\d+):)?(\d+))?")


@dataclass(frozen=True)
class Book:
    name: dict[str, str]
    abbrev: dict[str, str]
    biblia: str
    verses: tuple[int, ...]  # number of verses in each chapter


@cache
def books() -> dict[str, Book]:
    """Books by English name, in canonical order."""
    with open(DATA / "books.csv", encoding="utf-8", newline="") as f:
        return {
            row["en"]: Book(
                name={lang: row[lang] for lang in LANGS},
                abbrev={lang: row[f"{lang}_abbrev"] for lang in LANGS},
                biblia=row["biblia"],
                verses=tuple(map(int, row["verses"].split())),
            )
            for row in csv.DictReader(f)
        }


def versions(lang: str) -> list[dict[str, str]]:
    """Bibles on biblia.com, with `label`, `title` and `stem`, its name in links."""
    with open(DATA / "bibles.csv", encoding="utf-8", newline="") as f:
        rows = [row for row in csv.DictReader(f) if row["lang"] == lang]

    def key(row: dict[str, str]) -> tuple[int, str]:
        label = row["label"]
        first = FIRST.index(label) if label in FIRST else len(FIRST)
        return first, label.casefold()

    return sorted(rows, key=key)


@dataclass(frozen=True)
class Passage:
    """A passage within one book, such as ``Luke 1:57-2:20``.

    `ref` is empty for a whole book of a single chapter, such as ``Jude``.
    """

    book: str
    ref: str

    @classmethod
    def parse(cls, text: str) -> "Passage":
        text = text.strip()
        if text in books():
            passage = cls(text, "")
        else:
            book, _, ref = text.rpartition(" ")
            passage = cls(book, ref)
        passage.verses()  # raises if there is no such passage
        return passage

    def __str__(self) -> str:
        return f"{self.book} {self.ref}".strip()

    def verses(self) -> list[tuple[int, int]]:
        """Every (chapter, verse) of the passage."""
        if self.book not in books():
            raise ValueError(f"{self}: unknown book {self.book!r}")
        counts = books()[self.book].verses
        if not self.ref:
            if len(counts) > 1:
                raise ValueError(f"{self}: needs a chapter")
            first, last = (1, 1), (1, counts[0])
        elif match := REF.fullmatch(self.ref):
            chapter, verse, end_chapter, end = (g and int(g) for g in match.groups())
            first = (chapter, verse or 1)
            if end_chapter:  # 1:57-2:20
                last = (end_chapter, end)
            elif verse:  # 1:57 or 1:1-56
                last = (chapter, end or verse)
            else:  # 1 or 1-4
                last_chapter = end or chapter
                if not 1 <= last_chapter <= len(counts):
                    raise ValueError(f"{self}: no chapter {last_chapter}")
                last = (last_chapter, counts[last_chapter - 1])
        else:
            raise ValueError(f"{self}: cannot read {self.ref!r}")

        for chapter, verse in (first, last):
            if not 1 <= chapter <= len(counts):
                raise ValueError(f"{self}: no chapter {chapter}")
            if not 1 <= verse <= counts[chapter - 1]:
                raise ValueError(f"{self}: no verse {chapter}:{verse}")
        if first > last:
            raise ValueError(f"{self}: ends before it starts")
        return [
            (chapter, verse)
            for chapter in range(first[0], last[0] + 1)
            for verse in range(1, counts[chapter - 1] + 1)
            if first <= (chapter, verse) <= last
        ]

    def label(self, lang: str) -> str:
        """Short form, such as ``Luk 1:57–2:20``."""
        return self._with_ref(books()[self.book].abbrev[lang])

    def title(self, lang: str) -> str:
        """Full form, such as ``Luke 1:57–2:20``."""
        name = books()[self.book].name[lang]
        if name == "Psalms" and ("-" not in self.ref or ":" in self.ref):
            name = "Psalm"  # one psalm, or part of one
        return self._with_ref(name)

    def _with_ref(self, name: str) -> str:
        return f"{name} {self.ref.replace('-', '–')}".strip()

    def links(self, lang: str) -> list[tuple[str, str]]:
        """(Bible, URL) for each Bible linked to in this language."""
        name, ref = books()[self.book].biblia, self.ref.replace(":", ".")
        return [
            (label, f"{BIBLIA}/{bible}/{name}.{ref}") for label, bible in BIBLES[lang]
        ]


@dataclass(frozen=True)
class Review:
    """A week to review a passage, or to review in general."""

    passage: Passage | None

    @classmethod
    def parse(cls, text: str) -> "Review":
        return cls(Passage.parse(text) if text.strip() else None)

    def label(self, lang: str) -> str:
        rest = f" {self.passage.label(lang)}" if self.passage else ""
        return REVIEW[lang] + rest

    def title(self, lang: str) -> str:
        rest = f" {self.passage.title(lang)}" if self.passage else ""
        return REVIEW[lang] + rest

    def links(self, lang: str) -> list[tuple[str, str]]:
        return self.passage.links(lang) if self.passage else []


def parse(text: str) -> Passage | Review:
    """Read a line of a plan: ``Luke 1-4``, ``Review Luke 1-4`` or ``Review``."""
    first, _, rest = text.strip().partition(" ")
    return Review.parse(rest) if first == "Review" else Passage.parse(text)
