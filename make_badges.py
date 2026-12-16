"""Writes Kestrel's badges and its Retrigger button into badges/, their text drawn as paths from Space Mono (SIL OFL
1.1), so every reader sees the same letters and no font has to load.

Needs fontTools, and Space Mono's Regular and Bold TTFs from
https://github.com/google/fonts/tree/8b0a1d0f5983c89bc2b93f1b5fb55f9e252744b5/ofl/spacemono:

    python make_badges.py SpaceMono-Regular.ttf SpaceMono-Bold.ttf
"""

import math
import pathlib
import sys

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

# Each badge's file name, then its words, fill and text color.
BADGES = {
    "P0": ("P0", "#E5534B", "#1F2328"),
    "P1": ("P1", "#FBA6A6", "#1F2328"),
    "P2": ("P2", "#F0DE7A", "#1F2328"),
    "P3": ("P3", "#D0D7DE", "#1F2328"),
    "correctness": ("correctness", "#7FB2F5", "#FFFFFF"),
    "database": ("database", "#4DBFB0", "#FFFFFF"),
    "design": ("design", "#F2A1C7", "#FFFFFF"),
    "docs": ("docs", "#D0D7DE", "#1F2328"),
    "high-risk": ("High risk", "#FBA6A6", "#1F2328"),
    "low-risk": ("Low risk", "#9DC88E", "#1F2328"),
    "medium-risk": ("Medium risk", "#F0DE7A", "#1F2328"),
    "other": ("other", "#D0D7DE", "#1F2328"),
    "performance": ("performance", "#F2A65A", "#FFFFFF"),
    "rollout": ("rollout", "#A98467", "#FFFFFF"),
    "security": ("security", "#C297FF", "#FFFFFF"),
    "tests": ("tests", "#D0D7DE", "#1F2328"),
}
# Risk and priority stand out in bold; the type badges stay regular.
BOLD = {"P0", "P1", "P2", "P3", "high-risk", "low-risk", "medium-risk"}
# The Retrigger button's fill and text color in each GitHub theme.
BUTTONS = {"light": ("#25292E", "#FFFFFF"), "dark": ("#F0F6FC", "#25292E")}
# Paths miss the smoothing macOS gives live text, so letters get a hairline in their own color, this many px wide
# for each weight, matching live text's ink.
HAIRLINE = {
    ("Regular", "#1F2328"): 0.15,
    ("Regular", "#FFFFFF"): 0.33,
    ("Bold", "#1F2328"): 0.14,
    ("Bold", "#FFFFFF"): 0.3,
}
# GitHub's Octicons `sync` icon on its 16 px grid; its MIT License asks that every copy carry the license itself.
SYNC = (
    "M1.705 8.005a.75.75 0 0 1 .834.656 5.5 5.5 0 0 0 9.592 2.97l-1.204-1.204a.25.25 0 0 1 .177-.427h3.646a.25.25 0 0 1"
    " .25.25v3.646a.25.25 0 0 1-.427.177l-1.38-1.38A7.002 7.002 0 0 1 1.05 8.84a.75.75 0 0 1 .656-.834ZM8 2.5a5.487"
    " 5.487 0 0 0-4.131 1.869l1.204 1.204A.25.25 0 0 1 4.896 6H1.25A.25.25 0 0 1 1 5.75V2.104a.25.25 0 0 1"
    " .427-.177l1.38 1.38A7.002 7.002 0 0 1 14.95 7.16a.75.75 0 0 1-1.49.178A5.5 5.5 0 0 0 8 2.5Z"
)
NOTICE = (pathlib.Path(__file__).parent / "licenses/octicons.txt").read_text().strip()


def measure(font: TTFont, label: str, size: float) -> tuple[float, float]:
    """The width `label` takes up at `size` px, and how far its tallest letter rises above the baseline."""
    glyphs, scale = font.getGlyphSet(), size / font["head"].unitsPerEm
    names = [font.getBestCmap()[ord(c)] for c in label]
    pen = BoundsPen(glyphs)
    for name in names:
        glyphs[name].draw(pen)
    return sum(glyphs[name].width for name in names) * scale, pen.bounds[3] * scale


def outline(font: TTFont, label: str, size: float, x: float, baseline: float) -> str:
    """`label` at `size` px as path data, starting at `x` on `baseline`."""
    glyphs, scale = font.getGlyphSet(), size / font["head"].unitsPerEm
    pen = SVGPathPen(glyphs, ntos=lambda n: f"{round(n, 2):g}")
    for c in label:
        glyph = glyphs[font.getBestCmap()[ord(c)]]
        glyph.draw(TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        x += glyph.width * scale
    return pen.getCommands()


def hairline(font: TTFont, color: str) -> str:
    width = HAIRLINE[font["name"].getDebugName(2), color]
    return f' stroke="{color}" stroke-width="{width:g}" stroke-linejoin="round"'


def svg(width: int, height: int, label: str, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"'
        f' role="img" aria-label="{label}"><title>{label}</title>{body}</svg>\n'
    )


def badge(font: TTFont, label: str, fill: str, color: str) -> str:
    """`label` in 12 px `color` text on a `fill` badge 20 px tall, with 4 px corners and at least 8 px each side."""
    advance, ascent = measure(font, label, 12)
    width = math.ceil(16 + advance)
    # Centered on the letters' ink above the baseline, not the font's line box; descenders hang below.
    text = outline(font, label, 12, (width - advance) / 2, (20 + ascent) / 2)
    shapes = (
        f'<rect width="{width}" height="20" rx="4" fill="{fill}"/>'
        f'<path d="{text}" fill="{color}"{hairline(font, color)}/>'
    )
    return svg(width, 20, label, shapes)


def button(font: TTFont, fill: str, color: str, outlined: bool) -> str:
    """The Retrigger button in `fill`, its arrows and letters in `color`; `outlined` gives both a 0.45 px outline,
    else its letters take their color's hairline."""
    label, height, pad, icon, gap = "Retrigger", 24, 9, 14, 6
    advance, ascent = measure(font, label, 12)
    width = math.ceil(pad * 2 + icon + gap + advance)

    def line(px: float) -> str:
        # White on black looks heavier than black on white, so the dark image's letters and arrows get an outline.
        return f' stroke="{color}" stroke-width="{px:g}"' if outlined else ""

    text = outline(font, label, 12, pad + icon + gap, (height + ascent) / 2)
    return svg(
        width,
        height,
        label,
        f"<!-- Octicons sync icon\n\n{NOTICE}\n-->"
        f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="6" fill="{fill}" stroke="{fill}"/>'
        f'<path d="{SYNC}" fill="{color}"{line(0.45 * 16 / icon)}'
        f' transform="translate({pad} {(height - icon) / 2:g}) scale({icon / 16:g})"/>'
        f'<path d="{text}" fill="{color}"{line(0.45) or hairline(font, color)}/>',
    )


if __name__ == "__main__":
    # Picked by style name, so the fonts can come in any order, as a shell glob gives them (Bold first).
    fonts = {font["name"].getDebugName(2): font for font in map(TTFont, sys.argv[1:])}
    regular, bold = fonts["Regular"], fonts["Bold"]
    out = pathlib.Path(__file__).parent / "badges"
    for name, (label, fill, color) in BADGES.items():
        font = bold if name in BOLD else regular
        (out / f"{name}.svg").write_text(badge(font, label, fill, color))
    for theme, (fill, color) in BUTTONS.items():
        drawn = button(bold, fill, color, outlined=theme == "dark")
        (out / f"retrigger-{theme}.svg").write_text(drawn)
