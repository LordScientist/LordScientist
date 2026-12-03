#!/usr/bin/env python3
"""Build the animated SVGs used by the profile README.

All text is converted to vector paths, because GitHub serves README images
through a proxy that blocks web fonts. Every animation is plain CSS/SMIL inside
the SVG, so nothing external is loaded.

Usage:  python3 scripts/build_assets.py
Needs:  fontTools  (pip install fonttools)
        TeX Gyre Pagella and Fira Code installed (paths below).
"""

from __future__ import annotations

import math
import random
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"

GYRE = Path("/usr/share/texmf/fonts/opentype/public/tex-gyre")
FIRA = Path("/usr/share/fonts/truetype/firacode")

# ── palette ──────────────────────────────────────────────────────────────
NIGHT = "#0C1230"   # base indigo night
DUSK = "#1A2358"    # lifted indigo
DEEP = "#070A1C"    # kente "black"
GOLD = "#F4B92E"    # kente gold
GREEN = "#1FA36B"   # Ghana green, lifted for dark ground
RED = "#D8283A"     # Ghana red
BLUE = "#3A57C4"    # kente blue
PAPER = "#F3EEDF"   # text
MUTED = "#8F96C2"   # secondary text

W = 1200


# ── text → path ──────────────────────────────────────────────────────────
class Face:
    def __init__(self, path: Path):
        self.font = TTFont(str(path))
        self.glyphs = self.font.getGlyphSet()
        self.cmap = self.font.getBestCmap()
        self.upm = self.font["head"].unitsPerEm
        self.hmtx = self.font["hmtx"]
        self.kern = self._load_pair_kerning()

    def _load_pair_kerning(self) -> dict[tuple[str, str], int]:
        """Read simple (format 1) pair kerning from GPOS, good enough for display text."""
        pairs: dict[tuple[str, str], int] = {}
        if "GPOS" not in self.font:
            return pairs
        gpos = self.font["GPOS"].table
        for lookup in gpos.LookupList.Lookup:
            for st in lookup.SubTable:
                if lookup.LookupType == 9:
                    st = st.ExtSubTable
                if getattr(st, "LookupType", lookup.LookupType) != 2 or st.Format != 1:
                    continue
                firsts = st.Coverage.glyphs
                for i, ps in enumerate(st.PairSet):
                    for rec in ps.PairValueRecord:
                        v = getattr(rec.Value1, "XAdvance", 0) if rec.Value1 else 0
                        if v:
                            pairs.setdefault((firsts[i], rec.SecondGlyph), v)
        return pairs

    def gname(self, ch: str) -> str:
        return self.cmap.get(ord(ch)) or self.cmap[ord("?")]

    def width(self, text: str, size: float, tracking: float = 0) -> float:
        s = size / self.upm
        w, prev = 0.0, None
        for ch in text:
            g = self.gname(ch)
            if prev:
                w += self.kern.get((prev, g), 0) * s
            w += self.hmtx[g][0] * s + tracking
            prev = g
        return w - tracking if text else 0

    def glyph_paths(self, text: str, size: float, x: float, y: float,
                    anchor: str = "start", tracking: float = 0):
        """Return [(char, d, x_left, advance)] for each visible glyph."""
        s = size / self.upm
        total = self.width(text, size, tracking)
        if anchor == "middle":
            x -= total / 2
        elif anchor == "end":
            x -= total
        out, prev = [], None
        for ch in text:
            g = self.gname(ch)
            if prev:
                x += self.kern.get((prev, g), 0) * s
            adv = self.hmtx[g][0] * s
            if not ch.isspace():
                pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
                self.glyphs[g].draw(TransformPen(pen, (s, 0, 0, -s, x, y)))
                d = pen.getCommands()
                if d:
                    out.append((ch, d, x, adv))
            x += adv + tracking
            prev = g
        return out

    def path(self, text: str, size: float, x: float, y: float,
             anchor: str = "start", tracking: float = 0) -> str:
        return "".join(d for _, d, _, _ in self.glyph_paths(text, size, x, y, anchor, tracking))

    def wrap(self, text: str, size: float, max_w: float) -> list[str]:
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if self.width(trial, size) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
        return lines


SERIF_B = Face(GYRE / "texgyrepagella-bold.otf")
SERIF_I = Face(GYRE / "texgyrepagella-italic.otf")
SERIF_BI = Face(GYRE / "texgyrepagella-bolditalic.otf")
SERIF = Face(GYRE / "texgyrepagella-regular.otf")
MONO = Face(FIRA / "FiraCode-Regular.ttf")


# ── shared pieces ────────────────────────────────────────────────────────
def svg_open(h: int, title: str, desc: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{h}" '
            f'viewBox="0 0 {W} {h}" role="img" aria-labelledby="t d">'
            f'<title id="t">{title}</title><desc id="d">{desc}</desc>')


REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"


def backdrop(h: int, seed: int, stars: int = 80,
             keep_out: tuple[float, float, float, float] | None = None) -> str:
    """Night-sky panel: gradient, twinkling stars, film grain and a vignette."""
    rnd = random.Random(seed)
    dots = []
    for _ in range(stars):
        x, y = rnd.uniform(8, W - 8), rnd.uniform(8, h - 8)
        if keep_out and keep_out[0] < x < keep_out[2] and keep_out[1] < y < keep_out[3]:
            continue
        r = rnd.choice([0.6, 0.7, 0.8, 1.0, 1.2, 1.6])
        cls = rnd.choice(["s1", "s2", "s3", "s4"])
        delay = rnd.uniform(0, 6)
        dots.append(f'<circle class="{cls}" cx="{x:.0f}" cy="{y:.0f}" r="{r}" '
                    f'style="animation-delay:{delay:.2f}s"/>')
    return f"""
<defs>
  <radialGradient id="sky{seed}" cx="50%" cy="38%" r="75%">
    <stop offset="0" stop-color="{DUSK}"/><stop offset="1" stop-color="{NIGHT}"/>
  </radialGradient>
  <radialGradient id="vig{seed}" cx="50%" cy="50%" r="72%">
    <stop offset=".6" stop-color="#000" stop-opacity="0"/>
    <stop offset="1" stop-color="#000" stop-opacity=".55"/>
  </radialGradient>
  <filter id="grain{seed}" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency=".85" numOctaves="2" stitchTiles="stitch"/>
    <feColorMatrix type="saturate" values="0"/>
  </filter>
  <clipPath id="frame{seed}"><rect width="{W}" height="{h}" rx="20"/></clipPath>
</defs>
<g clip-path="url(#frame{seed})">
<rect width="{W}" height="{h}" fill="url(#sky{seed})"/>
<g fill="{PAPER}">{''.join(dots)}</g>
"""


def backdrop_close(h: int, seed: int) -> str:
    return (f'<rect width="{W}" height="{h}" filter="url(#grain{seed})" opacity=".06"/>'
            f'<rect width="{W}" height="{h}" fill="url(#vig{seed})"/></g>')


STAR_CSS = """
.s1{animation:tw 3.2s ease-in-out infinite}
.s2{animation:tw 4.6s ease-in-out infinite;opacity:.5}
.s3{animation:tw 6.1s ease-in-out infinite;opacity:.35}
.s4{opacity:.2}
@keyframes tw{0%,100%{opacity:.15}50%{opacity:.9}}
"""


def star_points(cx: float, cy: float, R: float, r: float) -> str:
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = R if i % 2 == 0 else r
        pts.append(f"{cx + rad * math.cos(ang):.1f},{cy + rad * math.sin(ang):.1f}")
    return " ".join(pts)


def kente_band(y: float, h: float, seed: int, cls: str, t0: float, span: float,
               star_at: float | None = None) -> str:
    """A strip of kente-style blocks; each block is 'woven in' left to right."""
    rnd = random.Random(seed)
    blocks, x, i = [], 0.0, 0
    n_est = int(W / 56) + 1
    while x < W:
        bw = rnd.choice([44, 52, 60, 68])
        if x + bw > W:
            bw = W - x
        delay = t0 + span * (x / W)
        cx = x + bw / 2
        parts = []
        if star_at is not None and abs(cx - star_at) < bw / 2 + 0.1:
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{bw:.1f}" height="{h}" fill="{DEEP}"/>')
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{bw:.1f}" height="3" fill="{GOLD}"/>')
            parts.append(f'<rect x="{x:.1f}" y="{y + h - 3}" width="{bw:.1f}" height="3" fill="{GOLD}"/>')
        elif i % 2 == 0:
            # horizontal stripes
            seq = rnd.choice([
                [(GOLD, 7), (GREEN, 4), (GOLD, 7), (RED, 4)],
                [(GOLD, 5), (DEEP, 3), (GREEN, 6), (DEEP, 3)],
                [(RED, 6), (GOLD, 4), (GREEN, 6), (GOLD, 4)],
            ])
            yy, k = y, 0
            while yy < y + h:
                c, sh = seq[k % len(seq)]
                sh = min(sh, y + h - yy)
                parts.append(f'<rect x="{x:.1f}" y="{yy:.1f}" width="{bw:.1f}" height="{sh:.1f}" fill="{c}"/>')
                yy += sh
                k += 1
        else:
            # vertical pinstripes on a coloured ground with a central bar
            ground = rnd.choice([GREEN, BLUE, RED, DEEP])
            parts.append(f'<rect x="{x:.1f}" y="{y}" width="{bw:.1f}" height="{h}" fill="{ground}"/>')
            xx = x + 3
            while xx < x + bw - 2:
                parts.append(f'<rect x="{xx:.1f}" y="{y}" width="2" height="{h}" fill="{GOLD}" opacity=".85"/>')
                xx += 7
            parts.append(f'<rect x="{x:.1f}" y="{y + h / 2 - 5:.1f}" width="{bw:.1f}" height="10" fill="{DEEP}"/>')
            parts.append(f'<rect x="{x:.1f}" y="{y + h / 2 - 2:.1f}" width="{bw:.1f}" height="4" fill="{GOLD}"/>')
        blocks.append(f'<g class="{cls}" style="animation-delay:{delay:.2f}s">{"".join(parts)}</g>')
        x += bw
        i += 1
    star = ""
    if star_at is not None:
        star = (f'<polygon class="{cls}-star" points="{star_points(star_at, y + h / 2, h * 0.36, h * 0.15)}" '
                f'fill="{DEEP}" stroke="{GOLD}" stroke-width="2" stroke-linejoin="round"/>')
    # thread texture over the whole band
    texture = (f'<pattern id="thr{seed}" width="4" height="4" patternUnits="userSpaceOnUse">'
               f'<rect width="4" height="1" fill="#000" opacity=".18"/>'
               f'<rect width="1" height="4" fill="#fff" opacity=".05"/></pattern>')
    return (f"<defs>{texture}</defs><g>{''.join(blocks)}"
            f'<rect class="{cls}-tex" x="0" y="{y}" width="{W}" height="{h}" fill="url(#thr{seed})"/>'
            f"{star}</g>")


# ── 1. hero ──────────────────────────────────────────────────────────────
def build_hero() -> str:
    H = 470
    name = "LordScientist"
    name_glyphs = SERIF_B.glyph_paths(name, 112, W / 2, 222, "middle", tracking=1)
    hello = SERIF_I.path("Hi, I’m Roland", 26, W / 2, 104, "middle")
    tagline = ("Computer science at KNUST in Kumasi. I build software, "
               "train models and break things to learn how they hold.")
    tag_lines = SERIF_I.wrap(tagline, 25, 860)

    letters = []
    for i, (_, d, _, _) in enumerate(name_glyphs):
        delay = 1.25 + i * 0.075
        letters.append(f'<path class="ltr" pathLength="1" d="{d}" '
                       f'style="animation-delay:{delay:.3f}s,{delay + 0.9:.3f}s"/>')
    name_d = "".join(d for _, d, _, _ in name_glyphs)

    words = []
    wi = 0
    for li, line in enumerate(tag_lines):
        y = 286 + li * 34
        lw = SERIF_I.width(line, 25)
        x = W / 2 - lw / 2
        for word in line.split(" "):
            d = SERIF_I.path(word, 25, x, y)
            words.append(f'<path class="wd" d="{d}" style="animation-delay:{3.6 + wi * 0.06:.2f}s"/>')
            x += SERIF_I.width(word + " ", 25)
            wi += 1

    warp = []
    for k, x in enumerate(range(12, W, 24)):
        warp.append(f'<line class="warp" pathLength="1" x1="{x}" y1="0" x2="{x}" y2="372" '
                    f'style="animation-delay:{0.5 + (k % 7) * 0.08 + abs(x - W / 2) / W:.2f}s"/>')

    band_y, band_h = 372, 56

    css = f"""<style>
{STAR_CSS}
.bar{{animation:lid 1.4s cubic-bezier(.7,0,.2,1) .2s both}}
.bar.b{{animation-name:lidb}}
@keyframes lid{{from{{transform:translateY(0)}}to{{transform:translateY(-70px)}}}}
@keyframes lidb{{from{{transform:translateY(0)}}to{{transform:translateY(70px)}}}}
.warp{{stroke:url(#warpg);stroke-width:1;stroke-dasharray:1;animation:draw 1.8s cubic-bezier(.3,0,.2,1) both}}
@keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
.hello{{fill:{MUTED};animation:rise 1.2s ease-out .9s both}}
.ltr{{fill:{PAPER};fill-opacity:1;stroke:{GOLD};stroke-width:1.4;stroke-dasharray:1;stroke-dashoffset:0;stroke-opacity:0;
      animation:ink 1.1s cubic-bezier(.5,0,.2,1) both,fillin .9s ease-out both}}
@keyframes ink{{0%{{stroke-dashoffset:1;stroke-opacity:1}}70%{{stroke-opacity:1}}100%{{stroke-dashoffset:0;stroke-opacity:0}}}}
@keyframes fillin{{from{{fill-opacity:0}}to{{fill-opacity:1}}}}
.sheen{{animation:sweep 9s ease-in-out 3.4s infinite both}}
@keyframes sweep{{0%{{transform:translateX(-520px)}}22%,100%{{transform:translateX(1500px)}}}}
.wd{{fill:{PAPER};opacity:.82;animation:rise .9s ease-out both}}
@keyframes rise{{from{{opacity:0;transform:translateY(8px)}}}}
.kb{{transform-box:fill-box;transform-origin:left center;animation:weave .5s cubic-bezier(.2,.7,.2,1) both}}
@keyframes weave{{from{{transform:scaleX(0);opacity:0}}to{{transform:scaleX(1);opacity:1}}}}
.kb-tex{{animation:fade 1s ease 4.2s both}}
@keyframes fade{{from{{opacity:0}}}}
.kb-star{{transform-box:fill-box;transform-origin:center;animation:pop 1s cubic-bezier(.3,1.6,.5,1) 3.6s both}}
@keyframes pop{{from{{transform:scale(0) rotate(-72deg);opacity:0}}}}
.glint{{transform-box:fill-box;transform-origin:center;animation:glint 7s ease-in-out 4.3s infinite both}}
@keyframes glint{{0%{{transform:scale(0);opacity:0}}4%{{transform:scale(1);opacity:1}}12%,100%{{transform:scale(0);opacity:0}}}}
.shuttle{{animation:shuttle 2.1s linear 2.45s both}}
@keyframes shuttle{{from{{transform:translateX(-80px);opacity:1}}90%{{opacity:1}}to{{transform:translateX({W + 80}px);opacity:0}}}}
.rule{{transform-box:fill-box;transform-origin:center;animation:grow 1.4s cubic-bezier(.3,0,.2,1) 3.2s both}}
@keyframes grow{{from{{transform:scaleX(0)}}}}
{REDUCED}
</style>"""

    return (svg_open(H, "LordScientist", "Roland, computer science student at KNUST in Kumasi, Ghana. "
                     "Animated banner: the name is inked in gold while a kente band is woven beneath it.")
            + css + backdrop(H, 1, 110, keep_out=(170, 70, 1030, 330))
            + f"""<defs>
  <linearGradient id="warpg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="372">
    <stop offset="0" stop-color="{PAPER}" stop-opacity="0"/>
    <stop offset=".7" stop-color="{GOLD}" stop-opacity=".10"/>
    <stop offset="1" stop-color="{GOLD}" stop-opacity=".35"/>
  </linearGradient>
  <linearGradient id="sheeng" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="{GOLD}" stop-opacity="0"/>
    <stop offset=".5" stop-color="#FFF4D0" stop-opacity=".95"/>
    <stop offset="1" stop-color="{GOLD}" stop-opacity="0"/>
  </linearGradient>
  <radialGradient id="glow"><stop offset="0" stop-color="#FFF4D0"/><stop offset=".35" stop-color="{GOLD}" stop-opacity=".8"/>
    <stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient>
  <clipPath id="nameclip"><path d="{name_d}"/></clipPath>
</defs>
<g>{''.join(warp)}</g>
<path class="hello" d="{hello}"/>
<g>{''.join(letters)}</g>
<g clip-path="url(#nameclip)"><g transform="skewX(-20)"><rect class="sheen" x="0" y="100" width="260" height="150" fill="url(#sheeng)"/></g></g>
<rect class="rule" x="{W / 2 - 90}" y="250" width="180" height="1.5" fill="{GOLD}" opacity=".7"/>
{''.join(words)}
{kente_band(band_y, band_h, 7, "kb", 2.5, 1.7, star_at=W / 2)}
<ellipse class="shuttle" cx="0" cy="{band_y + band_h / 2}" rx="70" ry="34" fill="url(#glow)"/>
<g transform="translate({W / 2 + 13} {band_y + 14})"><polygon class="glint" points="0,-9 2,-2 9,0 2,2 0,9 -2,2 -9,0 -2,-2" fill="#FFF4D0"/></g>
<rect class="bar" x="0" y="0" width="{W}" height="70" fill="#000"/>
<rect class="bar b" x="0" y="{H - 70}" width="{W}" height="70" fill="#000"/>
""" + backdrop_close(H, 1) + "</svg>")


# ── 2. trajectory: software → AI → security ─────────────────────────────
def build_path() -> str:
    H = 330
    stations = [
        (200, "Software", ["TypeScript, React, Next.js", "dashboards and web apps"]),
        (600, "AI", ["PyTorch, LLM APIs, Whisper", "a voice assistant on Kali"]),
        (1000, "Cybersecurity", ["Kali, Nmap, Burp Suite", "TryHackMe and Hack The Box"]),
    ]
    cy = 150
    # two strands that braid between stations
    def strand(phase: float) -> str:
        pts = []
        for x in range(60, 1141, 6):
            amp = 22 * math.sin(math.pi * (x - 60) / 400) ** 2
            y = cy + amp * math.sin((x - 60) / 400 * math.pi * 2 + phase)
            pts.append(f"{x},{y:.1f}")
        return "M" + " L".join(pts)

    route = f"M60,{cy} L1140,{cy}"
    dur = 7.5
    nodes = []
    for i, (x, title, lines) in enumerate(stations):
        # pulse reaches station at fraction (x-60)/1080 of dur
        frac = (x - 60) / 1080
        delay = frac * dur
        t = SERIF_B.path(title, 34, x, cy + 74, "middle")
        sub = "".join(MONO.path(ln, 15, x, cy + 106 + j * 24, "middle") for j, ln in enumerate(lines))
        nodes.append(f"""
<circle class="halo" cx="{x}" cy="{cy}" r="34" style="animation-delay:{delay:.2f}s"/>
<circle cx="{x}" cy="{cy}" r="16" fill="{NIGHT}" stroke="{GOLD}" stroke-width="2"/>
<circle class="core" cx="{x}" cy="{cy}" r="7" style="animation-delay:{delay:.2f}s"/>
<path d="{t}" fill="{PAPER}"/>
<path d="{sub}" fill="{MUTED}"/>""")
    caption = SERIF_I.path("where I started, where I’m heading", 19, W / 2, 52, "middle")
    css = f"""<style>
{STAR_CSS}
.st{{fill:none;stroke-width:2.2;stroke-linecap:round;stroke-dasharray:1;animation:draw 2.6s cubic-bezier(.4,0,.2,1) both}}
@keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
.halo{{fill:none;stroke:{GOLD};stroke-width:2;opacity:0;transform-box:fill-box;transform-origin:center;
       animation:halo {dur}s ease-out infinite}}
@keyframes halo{{0%{{opacity:.9;transform:scale(.5)}}14%{{opacity:0;transform:scale(1.5)}}100%{{opacity:0}}}}
.core{{fill:{GOLD};animation:core {dur}s ease-out infinite}}
@keyframes core{{0%{{fill:#FFF4D0}}10%,100%{{fill:{GOLD}}}}}
{REDUCED}
</style>"""
    return (svg_open(H, "Software, then AI, then cybersecurity",
                     "A braided thread links three stations: software, AI and cybersecurity, "
                     "with a pulse of light travelling between them.")
            + css + backdrop(H, 2, 60, keep_out=(40, 30, 1160, 300))
            + f"""<defs><radialGradient id="pulse"><stop offset="0" stop-color="#FFF4D0"/>
<stop offset=".4" stop-color="{GOLD}" stop-opacity=".7"/><stop offset="1" stop-color="{GOLD}" stop-opacity="0"/></radialGradient></defs>
<path d="{caption}" fill="{MUTED}"/>
<path class="st" pathLength="1" d="{strand(0)}" stroke="{GREEN}"/>
<path class="st" pathLength="1" d="{strand(math.pi)}" stroke="{RED}" style="animation-delay:.3s"/>
<path class="st" pathLength="1" d="{route}" stroke="{GOLD}" stroke-opacity=".55" style="animation-delay:.15s"/>
{''.join(nodes)}
<circle r="22" fill="url(#pulse)">
  <animateMotion dur="{dur}s" repeatCount="indefinite" path="{route}" keyPoints="0;1" keyTimes="0;1" calcMode="linear"/>
</circle>
""" + backdrop_close(H, 2) + "</svg>")


# ── 3. quote reel ────────────────────────────────────────────────────────
QUOTES = [
    "Every program is a small argument about how the world works, and every bug is the world disagreeing.",
    "Knowledge is a lantern, not a map. It lights only the next few steps, and the dark behind you isn’t gone, just unexplored.",
    "We teach machines to think, and in the attempt discover how little we understood our own thinking.",
    "A well-asked question is already half a bridge. Stand at the edge of what you know, and build outward.",
    "Every language is a map someone drew of what mattered to them. Teach a machine one, and you hand it a worldview.",
    "Memory is the first code ever written: a story we compile and run again each time we remember.",
    "A character is a question that learned to walk.",
]


def build_quotes() -> str:
    H = 300
    n = len(QUOTES)
    per = 7.0
    total = n * per
    size = 31
    groups = []
    for i, q in enumerate(QUOTES):
        lines = SERIF_I.wrap(q, size, 900)
        block_h = (len(lines) - 1) * 46
        y0 = 150 - block_h / 2 + 10
        d = "".join(SERIF_I.path(ln, size, W / 2, y0 + k * 46, "middle") for k, ln in enumerate(lines))
        first = " first" if i == 0 else ""
        groups.append(f'<path class="q{first}" d="{d}" style="animation-delay:{i * per:.1f}s"/>')
    in_pct = 0.9 / total * 100
    hold = (per - 0.9) / total * 100
    out_pct = per / total * 100
    dots = []
    for i in range(n):
        x = W / 2 + (i - (n - 1) / 2) * 22
        dots.append(f'<circle class="dot" cx="{x:.0f}" cy="262" r="3.5" style="animation-delay:{i * per:.1f}s"/>')
    mark = SERIF_I.path("“", 230, 70, 215)
    css = f"""<style>
{STAR_CSS}
.q{{fill:{PAPER};opacity:0;animation:reel {total}s linear infinite both}}
.q.first{{opacity:1}}
@keyframes reel{{
  0%{{opacity:0;filter:blur(8px);transform:translateY(10px)}}
  {in_pct:.2f}%{{opacity:1;filter:blur(0);transform:translateY(0)}}
  {hold:.2f}%{{opacity:1;filter:blur(0);transform:translateY(0)}}
  {out_pct:.2f}%{{opacity:0;filter:blur(6px);transform:translateY(-8px)}}
  100%{{opacity:0}}}}
.dot{{fill:{MUTED};opacity:.35;animation:dot {total}s linear infinite}}
@keyframes dot{{0%,{out_pct:.2f}%{{fill:{GOLD};opacity:1}}{out_pct + 0.01:.2f}%,100%{{fill:{MUTED};opacity:.35}}}}
.bar{{transform-box:fill-box;transform-origin:left;animation:bar {per}s linear infinite}}
@keyframes bar{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
{REDUCED}
</style>"""
    return (svg_open(H, "Thoughts from the edge of what I know",
                     "A slow reel of seven short aphorisms that fade in and out in turn. First: " + QUOTES[0])
            + css + backdrop(H, 3, 60, keep_out=(130, 80, 1070, 230))
            + f"""<path d="{mark}" fill="{GOLD}" opacity=".16"/>
{''.join(groups)}
<rect x="{W / 2 - 120}" y="240" width="240" height="1.5" fill="{MUTED}" opacity=".25"/>
<rect class="bar" x="{W / 2 - 120}" y="240" width="240" height="1.5" fill="{GOLD}"/>
{''.join(dots)}
""" + backdrop_close(H, 3) + "</svg>")


# ── 4. footer ────────────────────────────────────────────────────────────
def build_footer() -> str:
    H = 240
    line = SERIF_I.path("To infinity and beyond", 40, W / 2, 128, "middle")
    sign = SERIF_I.path("Roland, Kumasi", 18, W / 2, 162, "middle")
    arc = "M40,178 C250,40 760,8 1170,60"
    css = f"""<style>
{STAR_CSS}
.kf{{transform-box:fill-box;transform-origin:left center;animation:weave .6s cubic-bezier(.2,.7,.2,1) both}}
@keyframes weave{{from{{transform:scaleX(0);opacity:0}}}}
.kf-tex,.kf-star{{animation:fade 1s ease 1.6s both}}
@keyframes fade{{from{{opacity:0}}}}
.line{{fill:{PAPER};animation:rise 1.4s ease-out .6s both}}
.sign{{fill:{MUTED};animation:rise 1.4s ease-out 1s both}}
@keyframes rise{{from{{opacity:0;transform:translateY(10px)}}}}
.trail{{fill:none;stroke:url(#trailg);stroke-width:2;stroke-linecap:round;stroke-dasharray:.25 1}}
{REDUCED}
</style>"""
    return (svg_open(H, "To infinity and beyond", "A gold star streaks across a night sky above a kente strip.")
            + css + backdrop(H, 4, 70, keep_out=(380, 90, 820, 175))
            + f"""<defs><linearGradient id="trailg" x1="0" y1="1" x2="1" y2="0">
<stop offset="0" stop-color="{GOLD}" stop-opacity=".1"/><stop offset="1" stop-color="#FFF4D0"/></linearGradient></defs>
<path class="trail" pathLength="1" d="{arc}" stroke-dashoffset=".25">
  <animate attributeName="stroke-dashoffset" dur="6s" repeatCount="indefinite" values=".25;-.75;-.75"
     keyTimes="0;.62;1" calcMode="spline" keySplines=".5 0 .3 1;0 0 1 1"/>
  <animate attributeName="opacity" dur="6s" repeatCount="indefinite" values="0;1;1;0;0" keyTimes="0;.08;.55;.64;1"/>
</path>
<g><polygon points="{star_points(0, 0, 9, 3.8)}" fill="#FFF4D0">
  <animateMotion dur="6s" repeatCount="indefinite" path="{arc}" rotate="auto"
     keyPoints="0;1;1" keyTimes="0;.62;1" calcMode="spline" keySplines=".5 0 .3 1;0 0 1 1"/>
  <animate attributeName="opacity" dur="6s" repeatCount="indefinite" values="0;1;1;0;0" keyTimes="0;.08;.55;.64;1"/>
</polygon></g>
<path class="line" d="{line}"/>
<path class="sign" d="{sign}"/>
{kente_band(H - 18, 18, 11, "kf", 0.1, 1.4)}
""" + backdrop_close(H, 4) + "</svg>")


# ── 5. thin kente divider ────────────────────────────────────────────────
def build_divider() -> str:
    H = 14
    css = f"""<style>
.kd{{transform-box:fill-box;transform-origin:left center;animation:weave .5s cubic-bezier(.2,.7,.2,1) both}}
@keyframes weave{{from{{transform:scaleX(0);opacity:0}}}}
.kd-tex{{opacity:1}}
.sh{{animation:sh 6s ease-in-out 2s infinite both}}
@keyframes sh{{0%{{transform:translateX(-200px)}}30%,100%{{transform:translateX({W + 200}px)}}}}
{REDUCED}
</style>"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="Kente divider">' + css
            + f'<defs><clipPath id="r"><rect width="{W}" height="{H}" rx="7"/></clipPath>'
            f'<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
            f'</linearGradient></defs><g clip-path="url(#r)">'
            + kente_band(0, H, 21, "kd", 0, 1.2)
            + f'<rect class="sh" x="0" y="0" width="160" height="{H}" fill="url(#g)"/></g></svg>')


def main() -> None:
    OUT.mkdir(exist_ok=True)
    files = {
        "hero.svg": build_hero(),
        "trajectory.svg": build_path(),
        "quotes.svg": build_quotes(),
        "footer.svg": build_footer(),
        "divider.svg": build_divider(),
    }
    for name, svg in files.items():
        (OUT / name).write_text(svg, encoding="utf-8")
        print(f"{name:16} {len(svg) / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
