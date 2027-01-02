"""Rebuild src/sfca_bible/fonts: small subsets of the fonts the page and prints use.

Run it when tests/test_fonts.py says that a character is missing.
"""

from io import BytesIO
from urllib.request import urlopen

from fontTools import subset
from fontTools.ttLib import TTFont

from sfca_bible.fonts import FONTS, characters

GARAMOND = (
    "https://raw.githubusercontent.com/octaviopardo/EBGaramond12/"
    "106a4a6d377987459ae5e68673a4570f13b957fb/fonts/ttf/EBGaramond-{}.ttf"
)
NOTO = (
    "https://raw.githubusercontent.com/notofonts/noto-cjk/"
    "9b0f1436e455d902de067a2501422e5dc71ad16b/Serif/SubsetOTF/{0}/NotoSerif{0}-{1}.otf"
)
SOURCES = {
    "EBGaramond-Regular.ttf": GARAMOND.format("Regular"),
    "EBGaramond-Italic.ttf": GARAMOND.format("Italic"),
    "EBGaramond-SemiBold.ttf": GARAMOND.format("SemiBold"),
    "NotoSerifTC-Regular.otf": NOTO.format("TC", "Regular"),
    "NotoSerifTC-SemiBold.otf": NOTO.format("TC", "SemiBold"),
    "NotoSerifSC-Regular.otf": NOTO.format("SC", "Regular"),
    "NotoSerifSC-SemiBold.otf": NOTO.format("SC", "SemiBold"),
}

#: kerning, ligatures, kinds of figures, and small capitals
FEATURES = ["kern", "liga", "lnum", "onum", "pnum", "tnum", "smcp", "c2sc"]


def main() -> None:
    FONTS.mkdir(exist_ok=True)
    latin, chinese = characters()
    options = subset.Options(
        layout_features=FEATURES, name_IDs=["*"], notdef_outline=True
    )
    for name, url in SOURCES.items():
        with urlopen(url, timeout=120) as response:
            font = TTFont(BytesIO(response.read()), recalcTimestamp=False)
        subsetter = subset.Subsetter(options)
        subsetter.populate(text=latin if name.startswith("EB") else chinese)
        subsetter.subset(font)
        path = FONTS / name
        font.save(path)
        font.flavor = "woff2"
        font.save(path.with_suffix(".woff2"))
        print(f"{name}: {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
