"""Font registry for the dataset templates: family -> files and class.

Only local open-licence files under ~/statement-trial/fonts (plus the system DejaVu /
Ubuntu families) are used; the template gets generated @font-face rules.
"""
from __future__ import annotations

from render import FONT_DIR

# family: (regular, bold, class)
FONTS = {
    "T Open": ("OpenSans-Regular.ttf", "OpenSans-Bold.ttf", "sans"),
    "T Noto": ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf", "sans"),
    "T Helv": ("NimbusSans-Regular.otf", "NimbusSans-Bold.otf", "sans"),
    "T Lib": ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "sans"),
    "T Heros": ("texgyreheros-regular.otf", "texgyreheros-bold.otf", "sans"),
    "T Roboto": ("Roboto-Regular.ttf", "Roboto-Bold.ttf", "sans"),
    "T RobotoC": ("RobotoCondensed-Regular.ttf", "RobotoCondensed-Bold.ttf", "condensed"),
    "T Plex": ("IBMPlexSans-Regular.ttf", "IBMPlexSans-Bold.ttf", "sans"),
    "T PlexC": ("IBMPlexSansCondensed-Regular.ttf", "IBMPlexSansCondensed-Bold.ttf", "condensed"),
    "T Carlito": ("Carlito-Regular.ttf", "Carlito-Bold.ttf", "sans"),
    "T FreeSans": ("FreeSans.ttf", "FreeSansBold.ttf", "sans"),
    "T Lato": ("Lato-Regular.ttf", "Lato-Bold.ttf", "sans"),
    "T Cantarell": ("Cantarell-Regular.otf", "Cantarell-Bold.otf", "sans"),
    "T Serif": ("NotoSerif-Regular.ttf", "NotoSerif-Bold.ttf", "serif"),
    "T Pal": ("P052-Roman.otf", "P052-Bold.otf", "serif"),
    "T PlexSerif": ("IBMPlexSerif-Regular.ttf", "IBMPlexSerif-Bold.ttf", "serif"),
    "T LibSerif": ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf", "serif"),
    "T FreeSerif": ("FreeSerif.ttf", "FreeSerifBold.ttf", "serif"),
    "T Libertine": ("LinLibertine_R.otf", "LinLibertine_RB.otf", "serif"),
    "T Caladea": ("Caladea-Regular.ttf", "Caladea-Bold.ttf", "serif"),
    "T PlexMono": ("IBMPlexMono-Regular.ttf", "IBMPlexMono-Bold.ttf", "mono"),
    "T LibMono": ("LiberationMono-Regular.ttf", "LiberationMono-Bold.ttf", "mono"),
    "T FreeMono": ("FreeMono.ttf", "FreeMonoBold.ttf", "mono"),
}
SYSTEM = {"DejaVu Sans": "sans", "Ubuntu": "sans", "DejaVu Sans Mono": "mono", "DejaVu Serif": "serif"}

# Held out of train/val/test entirely; only the out-of-distribution test split uses them.
OOD_FONTS = {"T Lato", "T Caladea", "T Cantarell", "T FreeMono"}


def families(cls: str | None = None, *, ood: bool = False) -> list[str]:
    allf = {**{k: v[2] for k, v in FONTS.items()}, **SYSTEM}
    out = [k for k, c in allf.items() if (cls is None or c == cls or (cls == "sans" and c == "condensed"))]
    return [f for f in out if (f in OOD_FONTS) == ood] if ood else [f for f in out if f not in OOD_FONTS]


def font_css(used: set[str]) -> str:
    rules = []
    for fam in sorted(used):
        if fam in FONTS:
            reg, bold, _ = FONTS[fam]
            rules.append(f'@font-face {{ font-family: "{fam}"; src: url("{(FONT_DIR / reg).as_uri()}"); }}')
            rules.append(f'@font-face {{ font-family: "{fam}"; font-weight: bold; src: url("{(FONT_DIR / bold).as_uri()}"); }}')
    return "\n".join(rules)
