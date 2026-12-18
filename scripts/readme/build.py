#!/usr/bin/env python3
"""Build the profile README artwork.

Every image in README.md is generated here, in a light and a dark version,
so GitHub can pick the right one with <picture>. Fonts are subset to the
glyphs each image uses and embedded, so the type matches wikipediabrown.dev
and nothing loads from a third-party service.

    python3 scripts/readme/build.py

Edit the copy in CARDS / HERO below, rerun, commit assets/readme/.
Needs fonttools and brotli (pip install fonttools brotli).
"""
from __future__ import annotations

import base64
import io
import random
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
FONTS = Path(__file__).resolve().parent / "fonts"
OUT = ROOT / "assets" / "readme"

FONT_FILES = {
    "display": "BricolageGrotesque-ExtraBold.ttf",
    "title": "BricolageGrotesque-Bold.ttf",
    "body": "HankenGrotesk-Regular.ttf",
    "strong": "HankenGrotesk-SemiBold.ttf",
    "mono": "JetBrainsMono-Medium.ttf",
}

# Same tokens as docs/css/main.css. The light theme darkens the mint so it
# passes contrast on white; the site's #00F2B0 is unreadable there.
THEMES = {
    "dark": dict(bg="#0B0C0E", card="#16181D", line="#25282E", fg="#ECEDEA",
                 fg2="#A4A6A1", fg3="#6F7268", accent="#00F2B0", star="#FFFFFF"),
    "light": dict(bg="#F6F6F2", card="#FFFFFF", line="#E2E2DC", fg="#111214",
                  fg2="#4A4D47", fg3="#7A7D74", accent="#00875F", star="#111214"),
}

HERO = dict(
    first="Wikipedia",
    last="Brown",
    lede=["Software engineer and objectively funny. I build Mac fleets",
          "on Apple Silicon at scale, and a few ventures on the side."],
    tags="AI · AWS · macOS · Swift",
    shipped="Shipped at Capital One · Uber · Robinhood · Apple · AWS",
)

# (slug, index, meta, name, pitch, domain)
VENTURES = [
    ("spookylabs", "01", "AI · Software delivery", "Spooky Labs",
     "A team of AI agents that interviews you, writes the PRD and, once you sign it off, "
     "delivers reviewed and tested pull requests in your GitHub repositories.",
     "spookylabs.ai"),
    ("qyntlabs", "02", "AI · Trading infrastructure", "Qynt Labs",
     "Operating infrastructure for AI trading agents: independent models, independently "
     "verified, run through regulated brokerage infrastructure.",
     "qyntlabs.ai"),
    ("deepnavy", "03", "AI · Financial research", "deep.navy",
     "A financial research terminal for AI agents. Screen insider purchases, news exposure "
     "and futures positioning from the agent you already use.",
     "deep.navy"),
    ("spooktacular", "04", "macOS · Open source · MIT", "Spooktacular",
     "Create, run and manage macOS virtual machines on Apple Silicon from the command line.",
     "spooktacular.io"),
    ("orbitkit", "05", "iOS & Android · Publishing", "OrbitKit",
     "Hosted privacy policy, support and deletion pages, AASA and assetlinks.json for your "
     "apps. From $5/mo.",
     "orbitkit.io"),
]

OPEN_SOURCE = [
    ("napkin", "06", "Swift framework · Open source", "napkin",
     "Apps as a tree of isolated, composable units. Uber's RIBs, rebuilt for Swift Concurrency.",
     "getnapkin.to"),
    ("sfsymbolskit", "07", "Swift package · Open source", "SFSymbolsKit",
     "SF Symbols from String, UIImage and NSImage, with the full catalog generated.",
     "sfsymbolskit.com"),
]

# Every image carries the same transparent margin, so a half-width card
# lines up with a full-width one and rows get a gutter without markup.
M = 10

SECTIONS = [("ventures", "01", "Ventures"), ("opensource", "02", "Open source"),
            ("writing", "03", "Writing")]


# --------------------------------------------------------------------------
# Fonts: measurement and embedding
# --------------------------------------------------------------------------
_fonts: dict[str, TTFont] = {k: TTFont(FONTS / v) for k, v in FONT_FILES.items()}


def width(text: str, font: str, size: float, spacing: float = 0.0) -> float:
    f = _fonts[font]
    cmap, hmtx, upm = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    total = 0
    for ch in text:
        g = cmap.get(ord(ch))
        if g is None:
            raise ValueError(f"{FONT_FILES[font]} has no glyph for {ch!r}")
        total += hmtx[g][0]
    return total * size / upm + spacing * len(text)


def wrap(text: str, font: str, size: float, max_w: float) -> list[str]:
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if width(trial, font, size) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    lines.append(cur)
    return lines


class Doc:
    """Collects the text each font draws, then embeds just those glyphs."""

    def __init__(self, w: int, h: int, label: str):
        self.w, self.h, self.label = w, h, label
        self.used: dict[str, set[str]] = {}
        self.body: list[str] = []

    def text(self, x, y, s, font, size, fill, spacing=0.0, anchor="start", upper=False):
        s = s.upper() if upper else s
        self.used.setdefault(font, set()).update(s)
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        self.body.append(
            f'<text x="{x:.1f}" y="{y:.1f}" class="f-{font}" font-size="{size}" '
            f'fill="{fill}" text-anchor="{anchor}"{ls}>{escape(s)}</text>')
        return width(s, font, size, spacing)

    def raw(self, s: str):
        self.body.append(s)

    def _font_css(self) -> str:
        css = []
        for font, chars in sorted(self.used.items()):
            opts = subset.Options()
            opts.flavor = "woff2"
            opts.layout_features = ["kern", "liga"]
            opts.name_IDs = []
            opts.notdef_outline = True
            ft = TTFont(FONTS / FONT_FILES[font], recalcTimestamp=False)  # stable output
            sub = subset.Subsetter(opts)
            sub.populate(text="".join(sorted(chars)) + " ")
            sub.subset(ft)
            buf = io.BytesIO()
            ft.flavor = "woff2"
            ft.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            css.append(f"@font-face{{font-family:wb-{font};"
                       f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
                       f".f-{font}{{font-family:wb-{font},system-ui,sans-serif}}")
        return "".join(css)

    def svg(self) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.label)}">'
                f'<title>{escape(self.label)}</title>'
                f'<style>{self._font_css()}'
                '@media (prefers-reduced-motion:reduce){*{animation:none!important}}'
                f'</style>{"".join(self.body)}</svg>\n')


def save(doc: Doc, name: str, theme: str):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}-{theme}.svg").write_text(doc.svg())


def arrow_link(d: Doc, x, y, label, t, size=20):
    """A mono domain pill with an arrow, matching the site's .work__link."""
    s = f"{label} ↗"
    w = width(s, "mono", size) + 36
    h = size + 22
    d.raw(f'<rect x="{x}" y="{y - h + 8}" width="{w:.1f}" height="{h}" rx="10" '
          f'fill="none" stroke="{t["accent"]}" stroke-opacity=".55" stroke-width="1.5"/>')
    d.text(x + 18, y - 6, s, "mono", size, t["accent"])


# --------------------------------------------------------------------------
# Hero
# --------------------------------------------------------------------------
def hero(theme: str):
    t = THEMES[theme]
    W, H = 1200, 530
    label = (f"{HERO['first']} {HERO['last']}. {' '.join(HERO['lede'])} "
             f"{HERO['tags']}. {HERO['shipped']}.")
    d = Doc(W, H, label)
    d.raw(f'<defs><radialGradient id="glow" cx="82%" cy="18%" r="60%">'
          f'<stop offset="0" stop-color="{t["accent"]}" stop-opacity="{.16 if theme == "dark" else .10}"/>'
          f'<stop offset="1" stop-color="{t["accent"]}" stop-opacity="0"/></radialGradient>'
          f'<clipPath id="r"><rect x="{M}" y="{M}" width="{W - 2 * M}" height="{H - 2 * M}" rx="24"/></clipPath></defs>')
    d.raw(f'<g clip-path="url(#r)"><rect width="{W}" height="{H}" fill="{t["bg"]}"/>'
          f'<rect width="{W}" height="{H}" fill="url(#glow)"/>')

    # Starfield: a nod to the site's canvas. Seeded so rebuilds are stable.
    rng = random.Random(7)
    stars = []
    for i in range(90):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.choice([0.7, 0.9, 1.1, 1.4, 1.8])
        o = rng.uniform(.18, .7) * (1 if theme == "dark" else .45)
        if i % 3 == 0:  # a third of them twinkle, out of phase
            dur, delay = rng.uniform(3, 7), rng.uniform(0, 6)
            stars.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{t["star"]}" '
                         f'opacity="{o:.2f}" style="animation:tw {dur:.1f}s ease-in-out '
                         f'{-delay:.1f}s infinite"/>')
        else:
            stars.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="{t["star"]}" '
                         f'opacity="{o:.2f}"/>')
    d.raw("<style>@keyframes tw{0%,100%{opacity:.08}50%{opacity:.9}}</style>")
    d.raw("".join(stars))
    d.raw(f'<rect x="{M + .75}" y="{M + .75}" width="{W - 2 * M - 1.5}" height="{H - 2 * M - 1.5}" rx="24" fill="none" '
          f'stroke="{t["line"]}" stroke-width="1.5"/></g>')

    x = 72
    w1 = d.text(x, 82, "[ wb ]", "mono", 20, t["fg3"])
    d.text(x + w1 + 14, 82, "wikipediabrown.dev", "strong", 21, t["fg"])
    d.text(W - 72, 82, HERO["tags"], "mono", 20, t["accent"], anchor="end")

    d.text(x - 4, 228, HERO["first"], "display", 128, t["fg"], spacing=-3)
    d.text(x - 4, 340, HERO["last"], "display", 128, t["accent"], spacing=-3)

    for i, line in enumerate(HERO["lede"]):
        d.text(x, 396 + i * 34, line, "body", 25, t["fg2"])
    d.raw(f'<line x1="{x}" y1="466" x2="{W - 72}" y2="466" stroke="{t["line"]}"/>')
    d.text(x, 494, HERO["shipped"], "mono", 15, t["fg3"], spacing=1.2, upper=True)
    save(d, "hero", theme)


# --------------------------------------------------------------------------
# Section markers: "№ 01  Ventures ──────"
# --------------------------------------------------------------------------
def section(slug: str, num: str, title: str, theme: str):
    t = THEMES[theme]
    d = Doc(1200, 110, f"{title}")
    w = d.text(M, 74, f"№ {num}", "mono", 22, t["accent"])
    tw = d.text(M + w + 22, 78, title, "title", 54, t["fg"], spacing=-1)
    x = M + w + 22 + tw + 30
    d.raw(f'<line x1="{x:.0f}" y1="62" x2="{1200 - M}" y2="62" stroke="{t["line"]}" stroke-width="1.5"/>')
    save(d, f"section-{slug}", theme)


# --------------------------------------------------------------------------
# Cards
# --------------------------------------------------------------------------
def card(item, theme: str, W: int, H: int, title_size: int, body_size: int, max_lines: int):
    slug, idx, meta, name, pitch, domain = item
    t = THEMES[theme]
    d = Doc(W, H, f"{name}. {meta}. {pitch} {domain}")
    d.raw(f'<rect x="{M + .75}" y="{M + .75}" width="{W - 2 * M - 1.5}" height="{H - 2 * M - 1.5}" '
          f'rx="22" fill="{t["card"]}" stroke="{t["line"]}" stroke-width="1.5"/>')
    pad = 44 + M
    d.text(pad, 64 + M, meta, "mono", 17, t["fg3"], spacing=1.6, upper=True)
    d.text(W - pad, 64 + M, idx, "mono", 17, t["accent"], anchor="end")
    d.text(pad - 2, 64 + M + 26 + title_size, name, "title", title_size, t["fg"], spacing=-1)
    lines = wrap(pitch, "body", body_size, W - pad * 2)
    if len(lines) > max_lines:
        raise ValueError(f"{name}: pitch needs {len(lines)} lines, card fits {max_lines}")
    y0 = 64 + M + 26 + title_size + 22 + body_size
    for i, line in enumerate(lines):
        d.text(pad, y0 + i * body_size * 1.45, line, "body", body_size, t["fg2"])
    arrow_link(d, pad, H - M - 38, domain, t, size=19)
    save(d, f"card-{slug}", theme)


def main():
    for theme in THEMES:
        hero(theme)
        for s in SECTIONS:
            section(*s, theme)
        # Flagship: full width.
        card(VENTURES[0], theme, 1200, 380, 64, 27, 2)
        # The rest: half width, shown at ~49% so type is set larger.
        for v in VENTURES[1:] + OPEN_SOURCE:
            card(v, theme, 600, 420, 50, 25, 4)
    total = sum(p.stat().st_size for p in OUT.glob("*.svg"))
    print(f"wrote {len(list(OUT.glob('*.svg')))} files, {total / 1024:.0f} KB total")


if __name__ == "__main__":
    main()
