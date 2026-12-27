import re

from sfca_bible import LANGS, site


def test_site(tmp_path):
    root = tmp_path / "site"
    site.build(root, 2026, "https://example.org")
    for lang in LANGS:
        page = (root / "bible" / lang / "index.html").read_text(encoding="utf-8")
        days = re.findall(r'<li id="d([\d-]+)"', page)
        assert len(days) == len(set(days)) == 365 * 2
        assert days == sorted(days)
        assert page.count("<section id=") == 24
        assert page.count('<p class="study">') == (53 if lang == "en" else 52)
        assert page.count('has-study"><time') == page.count('<p class="study">')
        assert f"cid=webcal%3A%2F%2Fexample.org%2Fbible%2F{lang}.ics" in page
        # every file the page refers to exists; only 2027 has a study plan
        files = re.findall(r'(?:href="|url\()(\.\./[^")]+)', page)
        assert f"../2027-{lang}.pdf" in files
        assert files.count(f"../2027-bible-study-{lang}.pdf") == 2
        assert not any("2026" in name for name in files)
        assert all((root / "bible" / lang / name).exists() for name in files)
