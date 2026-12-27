import importlib.util
from pathlib import Path

import pytest

from sfca_bible.bible import BIBLES, versions

PATH = Path(__file__).parents[1] / "scripts" / "update_bibles.py"
spec = importlib.util.spec_from_file_location("update_bibles", PATH)
update_bibles = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update_bibles)

PAGE = """
<section class="version-group"><h2 class="version-language">English</h2><ul>
<li><a class="version-link " href="/bible/gs-netbible">
  <span class="version-label">NET</span><span class="version-title">The NET Bible</span>
</a></li>
<li><a class="version-link " href="/bible/kjvapoc">
  <span class="version-label">KJV Apoc</span>
  <span class="version-title">The King James Version Apocrypha</span>
</a></li>
<li><a class="version-link " href="/bible/douayrheims">
  <span class="version-label">D-R</span>
  <span class="version-title">Douay-Rheims Bible</span>
</a></li></ul></section>
<section class="version-group"><h2 class="version-language">French</h2><ul>
<li><a class="version-link " href="/bible/lsg">
  <span class="version-label">LSG</span></a></li></ul></section>
"""


def test_order():
    labels = [row["label"] for row in versions("en")]
    assert labels[:4] == ["NKJV", "ESV", "NASB95", "LSB"]
    assert labels[4:] == sorted(labels[4:], key=str.casefold)
    assert len(labels) == len(set(labels)) > 10


@pytest.mark.parametrize("lang", BIBLES)
def test_calendar_bibles_are_listed(lang):
    stems = {row["stem"] for row in versions(lang)}
    assert {stem for _, stem in BIBLES[lang]} <= stems


def test_parse():
    net = {
        "lang": "en",
        "label": "NET",
        "title": "The NET Bible",
        "stem": "gs-netbible",
    }
    assert update_bibles.parse(PAGE) == [net]


def test_keeps_the_last_list_if_the_page_changes():
    with pytest.raises(SystemExit):
        update_bibles.check(update_bibles.parse(PAGE))
