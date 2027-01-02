import pytest
from fontTools.ttLib import TTFont

from sfca_bible import ics, plan
from sfca_bible.bible import REVIEW, books
from sfca_bible.fonts import FONTS, characters
from sfca_bible.text import MONTHS, NAMES, TEXT, WEEKDAYS


def chinese(lang: str) -> set[str]:
    words = [REVIEW[lang], NAMES[lang], *TEXT[lang].values()]
    words += [*MONTHS[lang], *WEEKDAYS[lang]]
    words += [titles[lang] for titles in ics.TITLES.values()]
    words += [book.name[lang] for book in books().values()]
    sheet = plan.sheet(2027, lang)
    words += [sheet["meeting"], *(text for _, text in sheet["verses"])]
    return {c for c in "".join(words) if ord(c) >= 0x3000}


NEEDED = {
    "EBGaramond": set(characters()[0]),
    "NotoSerifTC": chinese("zh-Hant"),
    "NotoSerifSC": chinese("zh-Hans"),
}


@pytest.mark.parametrize("path", sorted(FONTS.glob("*.[ot]tf")), ids=lambda p: p.stem)
def test_font_has_every_character(path):
    """If this fails, run `pixi run fonts`."""
    needed = NEEDED[path.stem.split("-")[0]]
    assert needed
    assert not needed - {chr(code) for code in TTFont(path).getBestCmap()}
