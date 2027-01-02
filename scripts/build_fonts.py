"""Rebuild the font subsets: src/sfca_bible/fonts for the page and the prints, and those
in src/sfca_bible/app, for devices without a Chinese or Korean serif of their own.

Run it when tests/test_fonts.py says that a character is missing.
"""

from io import BytesIO
from urllib.request import urlopen

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

from sfca_bible import app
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

#: one file for every weight; the app uses 400 and 600
VARIABLE = (
    "https://raw.githubusercontent.com/google/fonts/"
    "8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5/ofl/notoserif{}/NotoSerif{}%5Bwght%5D.ttf"
)

#: kerning, ligatures, kinds of figures, and small capitals
FEATURES = ["kern", "liga", "lnum", "onum", "pnum", "tnum", "smcp", "c2sc"]


def app_fonts() -> None:
    for lang, script in app.FONTS.items():
        with urlopen(VARIABLE.format(script, script.upper()), timeout=120) as response:
            font = TTFont(BytesIO(response.read()), recalcTimestamp=False)
        # subset before limiting the weights, which is slow for a whole font
        subsetter = subset.Subsetter(subset.Options(notdef_outline=True))
        subsetter.populate(text=app.characters(lang))
        subsetter.subset(font)
        instancer.instantiateVariableFont(font, {"wght": (400, 600)}, inplace=True)
        font.flavor = "woff2"
        path = app.SOURCE / f"serif-{script}.woff2"
        font.save(path)
        print(f"{path.name}: {path.stat().st_size // 1024} KB")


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
    app_fonts()


if __name__ == "__main__":
    main()
