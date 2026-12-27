import pytest

from sfca_bible.bible import Passage, books, parse


@pytest.mark.parametrize(
    ("text", "count", "en", "zh", "ref"),
    [
        ("Luke 1:57-2:20", 24 + 20, "Luk 1:57–2:20", "路 1:57–2:20", "Lk.1.57-2.20"),
        ("Luke 1:1-56", 56, "Luk 1:1–56", "路 1:1–56", "Lk.1.1-56"),
        ("Genesis 1-2", 31 + 25, "Gen 1–2", "創 1–2", "Ge.1-2"),
        ("1 John 5", 21, "1Jn 5", "約一 5", "1Jn.5"),
        ("Jude", 25, "Jud", "猶", "Jud."),
        ("Jude 1:3-4", 2, "Jud 1:3–4", "猶 1:3–4", "Jud.1.3-4"),
    ],
)
def test_passage(text, count, en, zh, ref):
    passage = Passage.parse(text)
    assert str(passage) == text
    assert len(passage.verses()) == count
    assert passage.label("en") == en
    assert passage.label("zh-Hant") == zh
    assert passage.links("en")[1] == ("ESV", f"https://biblia.com/bible/esv/{ref}")


@pytest.mark.parametrize(
    "text",
    [
        "Luk 1",  # abbreviated
        "Luke",  # no chapter
        "Luke 25",
        "Luke 1:81",
        "Luke 1:1-81",
        "Luke 2:20-1:57",
        "Luke 3-2",
        "Luke 0",
        "Luke 1–2",  # en dash
        "Luke 1:1a",
    ],
)
def test_rejects_passages_that_do_not_exist(text):
    with pytest.raises(ValueError, match="Luk"):
        Passage.parse(text)


def test_verse_table_has_the_standard_totals():
    counts = [book.verses for book in books().values()]
    assert sum(map(len, counts)) == 1189
    assert sum(map(sum, counts[:39])) == 23_145
    # 3 John has 15 verses in the ESV and the Chinese Union Version, 14 in the KJV
    assert sum(map(sum, counts[39:])) == 7_957 + 1


def test_titles():
    assert Passage.parse("Psalms 1").title("en") == "Psalm 1"
    assert Passage.parse("Psalms 119:1-48").title("en") == "Psalm 119:1–48"
    assert Passage.parse("Psalms 97-98").title("en") == "Psalms 97–98"
    assert Passage.parse("Jude").title("zh-Hans") == "犹大书"


def test_review():
    review = parse("Review Deuteronomy 1-4")
    assert review.title("en") == "Review Deuteronomy 1–4"
    assert review.label("zh-Hant") == "溫習 申 1–4"
    assert review.links("en") == Passage.parse("Deuteronomy 1-4").links("en")
    assert (parse("Review").title("en"), parse("Review").links("en")) == ("Review", [])
    with pytest.raises(ValueError, match="no chapter 5"):
        parse("Review 2 Peter 1-5")
