import pytest

from sfca_bible import LANGS, pdf


def test_content():
    data = pdf.content(2027, "en")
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


@pytest.mark.parametrize("lang", LANGS)
def test_same_file_on_every_run(tmp_path, lang):
    first, second = tmp_path / "1.pdf", tmp_path / "2.pdf"
    pdf.write(first, 2027, lang)
    pdf.write(second, 2027, lang)
    assert first.read_bytes().startswith(b"%PDF")
    assert first.read_bytes() == second.read_bytes()
