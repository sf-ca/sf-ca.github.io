import re

from sfca_bible import LANGS, site


def test_site(tmp_path):
    root = tmp_path / "site"
    site.build(root, 2026, "https://example.org")
    for lang in LANGS:
        page = (root / "bible" / lang / "index.html").read_text(encoding="utf-8")
        days = re.findall(r'<li id="d([\d-]+)"', page)
        assert len(days) == len(set(days)) == 365 + 365 + 366
        assert days == sorted(days)
        assert page.count("<section id=") == 36
        assert page.count('<p class="study">') == (53 if lang == "en" else 52)
        assert page.count('has-study"><time') == page.count('<p class="study">')
        assert page.count('data-short="') == 36
        # the verses of 2027, without the marks used in the data
        verses = page[page.index("<aside") : page.index("</aside>")]
        assert (page.count("<aside"), verses.count("<blockquote>")) == (1, 2)
        assert verses.count("<strong>") >= 2 and "*" not in verses
        # a year ahead of its study plan still has the reading, and no print
        assert '<p class="soon">' not in page
        # `open/` accepts every passage
        links = re.findall(r'href="https://biblia\.com/bible/([^"]+)"', page)
        assert links and all(re.fullmatch(r"[\w-]+/[\w.-]+", link) for link in links)
        assert f"cid=webcal%3A%2F%2Fexample.org%2Fbible%2F{lang}.ics" in page
        # every file the page refers to exists; only 2027 has a study plan
        files = re.findall(r'(?:href="|url\()(\.\./[^")]+)', page)
        assert f"../2027-{lang}.pdf" in files
        assert files.count(f"../2027-bible-study-{lang}.pdf") == 2
        assert not any("2026" in name for name in files)
        assert f"../app/#{lang}" in files
        # the app is built on its own
        files = [name for name in files if not name.startswith("../app/")]
        assert all((root / "bible" / lang / name).exists() for name in files)


def test_year_without_a_study_plan(tmp_path):
    """The schedule can be late: the reading goes on, and the study view says so."""
    root = tmp_path / "site"
    site.build(root, 2100, "https://example.org")
    for lang in LANGS:
        page = (root / "bible" / lang / "index.html").read_text(encoding="utf-8")
        assert page.count('<p class="soon">') == 1
        assert page.count("<li id=") == 365 * 3
        assert "<aside" not in page and ".pdf" not in page.split("<script>")[0]
