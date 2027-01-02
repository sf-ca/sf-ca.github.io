"""Subsets of EB Garamond and Noto Serif TC and SC, under the SIL Open Font License.

`scripts/build_fonts.py` makes them, as OpenType for Typst and WOFF2 for the web.
"""

import string
from pathlib import Path

from .. import DATA

FONTS = Path(__file__).parent


def characters() -> tuple[str, str]:
    """The Latin and the Chinese characters that any output can contain."""
    package = FONTS.parent
    sources = [DATA / "books.csv", *(DATA / "study").glob("*.toml")]
    sources += [*package.glob("*.py"), package / "page.html"]
    used = set("".join(path.read_text(encoding="utf-8") for path in sources))
    chinese = {c for c in used if ord(c) >= 0x3000}
    latin = {c for c in used - chinese if c.isprintable()} | set(string.printable[:95])
    return "".join(sorted(latin)), "".join(sorted(chinese))
