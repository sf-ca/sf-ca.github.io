import re

import pytest

from sfca_bible import DATA, LANGS, pdf, plan


def test_content():
    data = pdf.calendar_content(2027, "en")
    january = data["months"][0]["weeks"]
    assert january[0][:5] == [None] * 5  # Sunday to Thursday
    assert january[0][5] == {
        "day": 1,
        "reading": ["Matthew 1", "Genesis 1–2"],
        "review": False,
        "study": ["1 Peter 1"],
    }
    december = [day for week in data["months"][11]["weeks"] for day in week if day]
    assert (december[23]["review"], december[23]["study"]) == (
        True,
        ["Deuteronomy 31–34"],
    )
    assert (december[30]["review"], december[30]["study"]) == (True, [])


def test_study_content():
    data = pdf.study_content(2027, "en")
    assert [len(month["days"]) for month in data["months"]] == [
        *(5, 4, 4, 5, 4, 4),
        *(5, 4, 4, 5, 4, 5),
    ]
    assert data["months"][1]["days"][0] == {
        "day": 5,
        "title": "Review 1 Peter 1–5",
        "review": True,
    }
    assert [verse["title"] for verse in data["verses"]] == [
        "Deuteronomy 7:7–8",
        "Deuteronomy 10:12–13",
    ]


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("year", [2021, 2022, 2023, 2024, 2027])
def test_study_fits_on_one_page(tmp_path, year, lang):
    """`study.typ` stops with an error if it does not fit, or has no verses."""
    pdf.write_study(tmp_path / "study.pdf", year, lang)


def test_sheets_hold_no_meeting_details():
    """The repository is public: no meeting ID, passcode or link."""
    for path in (DATA / "study").glob("*.toml"):
        for lang in LANGS:
            meeting = plan.sheet(int(path.stem), lang).get("meeting", "")
            assert not re.search(r"\d{3}|://|\.us|code|碼|码", meeting, re.IGNORECASE)


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("write", [pdf.write_calendar, pdf.write_study])
def test_same_file_on_every_run(tmp_path, write, lang):
    first, second = tmp_path / "1.pdf", tmp_path / "2.pdf"
    write(first, 2027, lang)
    write(second, 2027, lang)
    assert first.read_bytes().startswith(b"%PDF")
    assert first.read_bytes() == second.read_bytes()
