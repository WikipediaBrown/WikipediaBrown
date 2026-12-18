#!/usr/bin/env python3
"""Build the profile README artwork.

The README is set like an engineering document: type and hairlines drawn
straight onto GitHub's page, no cards or backgrounds. Every image is built
here in a light and a dark version (picked with <picture>), with IBM Plex
subset and embedded so nothing loads from a third-party service.

    python3 scripts/readme/build.py

Edit the copy below, rerun, commit assets/readme/. Output is deterministic.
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
W = 1200

FONT_FILES = {
    "sans": "IBMPlexSans-Regular.ttf",
    "bold": "IBMPlexSans-SemiBold.ttf",
    "mono": "IBMPlexMono-Regular.ttf",
}

# Ink, muted and rule are GitHub's own text and border colours, so the
# artwork reads as part of the page in every theme. Amber is the one accent.
THEMES = {
    "light": dict(fg="#1F2328", muted="#59636E", rule="#D1D9E0", accent="#9A6700"),
    "dark": dict(fg="#F0F6FC", muted="#9198A1", rule="#3D444D", accent="#E3B341"),
}

HERO = dict(
    name="Wikipedia Brown",
    lede=("Software engineer, objectively funny. I build the systems that run "
          "fleets of Macs on Apple Silicon: CI/CD, device management, machine "
          "learning, virtual desktops and computer-using agents."),
    shipped="Shipped at Capital One, Uber, Robinhood, Apple and AWS.",
    caption="Apple Silicon hosts, two macOS VMs each",
)

# (slug, name, kind, description, domain)
VENTURES = [
    ("spookylabs", "Spooky Labs", "AI agents",
     "A team of AI agents that interviews you, writes the PRD and, once you sign "
     "it off, delivers reviewed and tested pull requests in your GitHub repositories.",
     "spookylabs.ai"),
    ("qyntlabs", "Qynt Labs", "Trading infrastructure",
     "Operating infrastructure for AI trading agents: independent models, "
     "independently verified, run through regulated brokerage infrastructure.",
     "qyntlabs.ai"),
    ("deepnavy", "deep.navy", "Financial research",
     "A financial research terminal for AI agents. Screen insider purchases, news "
     "exposure and futures positioning from the agent you already use.",
     "deep.navy"),
    ("spooktacular", "Spooktacular", "Virtualization, open source",
     "Create, run and manage macOS virtual machines on Apple Silicon from the "
     "command line. MIT-licensed.",
     "spooktacular.io"),
    ("orbitkit", "OrbitKit", "App publishing",
     "Hosted privacy policy, support and deletion pages, AASA and assetlinks.json "
     "for iOS and Android apps.",
     "orbitkit.io"),
]

OPEN_SOURCE = [
    ("napkin", "napkin", "Swift framework",
     "Apps as a tree of isolated, composable units. Uber's RIBs pattern, rebuilt "
     "for Swift Concurrency.",
     "getnapkin.to"),
    ("sfsymbolskit", "SFSymbolsKit", "Swift package",
     "SF Symbols from String, UIImage and NSImage, with the full symbol catalog "
     "generated.",
     "sfsymbolskit.com"),
]

HEADINGS = [("ventures", "Ventures"), ("opensource", "Open source"), ("writing", "Writing")]

_fonts = {k: TTFont(FONTS / v) for k, v in FONT_FILES.items()}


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
        self.css = ""

    def text(self, x, y, s, font, size, fill, spacing=0.0, anchor="start"):
        self.used.setdefault(font, set()).update(s)
        ls = f' letter-spacing="{spacing}"' if spacing else ""
        self.body.append(
            f'<text x="{x:.1f}" y="{y:.1f}" class="f-{font}" font-size="{size}" '
            f'fill="{fill}" text-anchor="{anchor}"{ls}>{escape(s)}</text>')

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
            opts.hinting = False          # browsers ignore hints at these sizes
            opts.drop_tables += ["meta"]
            ft = TTFont(FONTS / FONT_FILES[font], recalcTimestamp=False)  # stable output
            sub = subset.Subsetter(opts)
            sub.populate(text="".join(sorted(chars)) + " ")
            sub.subset(ft)
            buf = io.BytesIO()
            ft.flavor = "woff2"
            ft.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode()
            fallback = "ui-monospace,monospace" if font == "mono" else "system-ui,sans-serif"
            css.append(f"@font-face{{font-family:wb-{font};"
                       f"src:url(data:font/woff2;base64,{b64}) format('woff2')}}"
                       f".f-{font}{{font-family:wb-{font},{fallback}}}")
        return "".join(css)

    def svg(self) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" '
                f'viewBox="0 0 {self.w} {self.h}" role="img" aria-label="{escape(self.label)}">'
                f'<title>{escape(self.label)}</title>'
                f'<style>{self._font_css()}{self.css}'
                '@media (prefers-reduced-motion:reduce){*{animation:none!important}}'
                f'</style>{"".join(self.body)}</svg>\n')


def save(doc: Doc, name: str, theme: str):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}-{theme}.svg").write_text(doc.svg())


def fleet(d: Doc, t: dict, x0: float, y0: float):
    """A fleet of hosts, two VMs each. Some VMs cycle: boot, run, tear down."""
    cols, rows, hw, hh, gap = 6, 4, 72, 60, 12
    rng = random.Random(11)
    d.css += ("@keyframes vm{0%,8%{opacity:0}16%,62%{opacity:1}72%,100%{opacity:0}}")
    for r in range(rows):
        for c in range(cols):
            x, y = x0 + c * (hw + gap), y0 + r * (hh + gap)
            d.raw(f'<rect x="{x}" y="{y}" width="{hw}" height="{hh}" rx="5" fill="none" '
                  f'stroke="{t["rule"]}" stroke-width="1.5"/>')
            # host status lamp
            d.raw(f'<circle cx="{x + 10}" cy="{y + 10}" r="2" fill="{t["muted"]}"/>')
            for i in range(2):
                vx, vy, vw, vh = x + 10 + i * 28, y + 20, 24, 30
                d.raw(f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="2.5" fill="none" '
                      f'stroke="{t["muted"]}" stroke-width="1.2"/>')
                roll = rng.random()
                if roll < 0.2:      # steady
                    d.raw(f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="2.5" '
                          f'fill="{t["accent"]}"/>')
                elif roll < 0.62:   # ephemeral
                    dur, delay = rng.uniform(7, 13), rng.uniform(0, 12)
                    static = 1 if rng.random() < 0.5 else 0   # shown when motion is off
                    d.raw(f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="2.5" '
                          f'fill="{t["accent"]}" opacity="{static}" style="animation:vm '
                          f'{dur:.1f}s linear {-delay:.1f}s infinite"/>')
    return cols * hw + (cols - 1) * gap, rows * hh + (rows - 1) * gap


def hero(theme: str):
    t = THEMES[theme]
    H = 356
    d = Doc(W, H, f'{HERO["name"]}. {HERO["lede"]} {HERO["shipped"]}')
    d.text(0, 92, HERO["name"], "bold", 76, t["fg"], spacing=-1.6)
    y = 156
    for line in wrap(HERO["lede"], "sans", 25, 600):
        d.text(2, y, line, "sans", 25, t["fg"])
        y += 37
    d.text(2, y + 22, HERO["shipped"], "sans", 21, t["muted"])
    gw = 6 * 72 + 5 * 12
    gx, gy = W - gw - 1, 34
    _, gh = fleet(d, t, gx, gy)
    d.text(W - 1, gy + gh + 36, HERO["caption"], "mono", 17, t["muted"], anchor="end")
    save(d, "hero", theme)


def heading(slug: str, title: str, theme: str):
    t = THEMES[theme]
    d = Doc(W, 84, title)
    d.text(1, 56, title, "bold", 34, t["fg"], spacing=-0.4)
    save(d, f"heading-{slug}", theme)


def row(item, theme: str, last: bool):
    slug, name, kind, desc, domain = item
    t = THEMES[theme]
    lines = wrap(desc, "sans", 22, 540)
    H = max(124, 52 + (len(lines) - 1) * 32 + 44)
    d = Doc(W, H, f"{name}. {kind}. {desc} {domain}")
    d.raw(f'<line x1="0" y1=".75" x2="{W}" y2=".75" stroke="{t["rule"]}" stroke-width="1.5"/>')
    if last:
        d.raw(f'<line x1="0" y1="{H - .75}" x2="{W}" y2="{H - .75}" stroke="{t["rule"]}" '
              f'stroke-width="1.5"/>')
    d.text(1, 52, name, "bold", 30, t["fg"], spacing=-0.3)
    d.text(2, 84, kind, "sans", 19, t["muted"])
    for i, line in enumerate(lines):
        d.text(340, 50 + i * 32, line, "sans", 22, t["fg"])
    d.text(W - 1, 50, domain, "mono", 20, t["accent"], anchor="end")
    save(d, f"row-{slug}", theme)


def main():
    for old in OUT.glob("*.svg"):
        old.unlink()
    for theme in THEMES:
        hero(theme)
        for slug, title in HEADINGS:
            heading(slug, title, theme)
        for group in (VENTURES, OPEN_SOURCE):
            for i, item in enumerate(group):
                row(item, theme, last=i == len(group) - 1)
    files = list(OUT.glob("*.svg"))
    print(f"wrote {len(files)} files, {sum(p.stat().st_size for p in files) / 1024:.0f} KB total")


if __name__ == "__main__":
    main()
