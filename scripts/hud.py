"""Shared HUD toolkit for the profile README panels.

Fonts are turned into vector paths (GitHub's image proxy blocks web fonts),
and every helper returns SVG markup as a string.

Fonts:  scripts/fonts/  Plus Jakarta Sans and JetBrains Mono (SIL OFL 1.1)
Icons:  scripts/icons/  Simple Icons (CC0), plus nmap.svg from the portfolio
"""

from __future__ import annotations

import base64
import hashlib
import html
import math
import random
import re
import struct
import zlib
from dataclasses import dataclass
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "assets"

# ── palette (from portfolio.lordscientist.work) ──────────────────────────
OBSIDIAN = "#0B0A09"
PANEL = "#15110E"
EMBER = "#D97706"     # brand accent
AMBER = "#FBBF24"     # bright accent
FLARE = "#FFF3D6"     # hottest highlight
CREAM = "#F5F4F0"
SAND = "#E6DDD4"
ASH = "#CFC7BE"     # lifted twice for contrast: GitHub shows panels at ~70% size
ALERT = "#EF5A3C"
BLACK = "#000000"     # deep space under the glass
ARC = "#38BDF8"       # arc-reactor blue: system status, readouts, scanners, data lines
ARC_DEEP = "#2563EB"
NAVY = "#0A1A3A"

W = 1200          # current panel width; set_width() switches it for the phone layouts
PHONE_W = 480     # phone panels: GitHub shows them ~340-400px wide, so text keeps ~75% of its size


def set_width(w: int, *modules) -> None:
    """Switch the panel width for hud and for any builder modules that imported W."""
    global W
    W = w
    for m in modules:
        m.W = w


def phone() -> bool:
    return W < 800


def pad() -> float:
    """Content margin from the panel edge."""
    return 34 if phone() else 60


def inset() -> float:
    """Where the corner brackets sit."""
    return 22 if phone() else 28


# ── fonts: text → vector paths ───────────────────────────────────────────
def fmt(v: float) -> str:
    s = f"{v:.1f}"
    return s[:-2] if s.endswith(".0") else s


class Face:
    def __init__(self, path: Path, wght: int):
        font = TTFont(str(path))
        if "fvar" in font:
            font = instantiateVariableFont(font, {"wght": wght})
        self.font = font
        self.glyphs = font.getGlyphSet()
        self.cmap = font.getBestCmap()
        self.upm = font["head"].unitsPerEm
        self.hmtx = font["hmtx"]
        self.kern = self._kerning()

    def _kerning(self):
        pair: dict[tuple[str, str], int] = {}
        cls: list = []
        if "GPOS" not in self.font:
            return pair, cls
        for lookup in self.font["GPOS"].table.LookupList.Lookup:
            for st in lookup.SubTable:
                t = lookup.LookupType
                if t == 9:
                    t, st = st.ExtensionLookupType, st.ExtSubTable
                if t != 2:
                    continue
                if st.Format == 1:
                    firsts = st.Coverage.glyphs
                    for i, ps in enumerate(st.PairSet):
                        for rec in ps.PairValueRecord:
                            v = getattr(rec.Value1, "XAdvance", 0) if rec.Value1 else 0
                            if v:
                                pair.setdefault((firsts[i], rec.SecondGlyph), v)
                elif st.Format == 2:
                    cls.append((set(st.Coverage.glyphs), st.ClassDef1.classDefs,
                                st.ClassDef2.classDefs, st.Class1Record))
        return pair, cls

    def kern_value(self, a: str, b: str) -> int:
        pair, cls = self.kern
        if (a, b) in pair:
            return pair[(a, b)]
        for cov, c1, c2, recs in cls:
            if a in cov:
                r = recs[c1.get(a, 0)].Class2Record[c2.get(b, 0)]
                v = getattr(r.Value1, "XAdvance", 0) if r.Value1 else 0
                if v:
                    return v
        return 0

    def gname(self, ch: str) -> str:
        return self.cmap.get(ord(ch)) or self.cmap[ord("?")]

    def width(self, text: str, size: float, track: float = 0) -> float:
        s, w, prev = size / self.upm, 0.0, None
        for ch in text:
            g = self.gname(ch)
            if prev:
                w += self.kern_value(prev, g) * s
            w += self.hmtx[g][0] * s + track
            prev = g
        return w - track if text else 0.0

    def glyphs_at(self, text: str, size: float, x: float, y: float,
                  anchor: str = "start", track: float = 0):
        s = size / self.upm
        total = self.width(text, size, track)
        x -= {"start": 0, "middle": total / 2, "end": total}[anchor]
        out, prev = [], None
        for ch in text:
            g = self.gname(ch)
            if prev:
                x += self.kern_value(prev, g) * s
            adv = self.hmtx[g][0] * s
            if not ch.isspace():
                pen = SVGPathPen(self.glyphs, ntos=fmt)
                self.glyphs[g].draw(TransformPen(pen, (s, 0, 0, -s, x, y)))
                d = pen.getCommands()
                if d:
                    out.append((ch, d, x, adv))
            x += adv + track
            prev = g
        return out

    def path(self, text, size, x, y, anchor="start", track=0) -> str:
        return "".join(d for _, d, _, _ in self.glyphs_at(text, size, x, y, anchor, track))

    def wrap(self, text: str, size: float, max_w: float, track: float = 0) -> list[str]:
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if self.width(trial, size, track) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        return lines + ([cur] if cur else [])


JAKARTA = HERE / "fonts" / "PlusJakartaSans-VF.ttf"
JETBRAINS = HERE / "fonts" / "JetBrainsMono-VF.ttf"
DISPLAY = Face(JAKARTA, 800)
SANS_MED = Face(JAKARTA, 600)
BOLD = Face(JAKARTA, 700)
SANS = Face(JAKARTA, 500)      # body copy: 500 holds up when scaled down
MONO = Face(JETBRAINS, 500)
MONO_B = Face(JETBRAINS, 800)
MONO_L = Face(JETBRAINS, 650)  # HUD labels


def ring_text(face: Face, text: str, size: float, cx: float, cy: float, r: float,
              track: float = 0) -> str:
    """Set text around a circle, clockwise from 12 o'clock."""
    parts, arc = [], 0.0
    circ = 2 * math.pi * r
    for ch in text:
        adv = face.width(ch, size) + track
        ang = (arc + adv / 2) / circ * 360
        if not ch.isspace():
            d = face.path(ch, size, -face.width(ch, size) / 2, 0)
            parts.append(f'<path transform="rotate({ang:.2f} {cx} {cy}) translate({cx} {cy - r})" d="{d}"/>')
        arc += adv
    return "".join(parts)


# ── icons ────────────────────────────────────────────────────────────────
@dataclass
class Tool:
    name: str
    slug: str | None = None     # file in scripts/icons
    color: str = CREAM
    mono: str | None = None     # monogram when there is no mark


def icon_symbol(tool: Tool, sid: str) -> str:
    if tool.slug:
        raw = (HERE / "icons" / f"{tool.slug}.svg").read_text()
        raw = re.sub(r"<title>.*?</title>", "", raw)
        inner = raw[raw.index(">") + 1: raw.rindex("</svg>")]
        return f'<symbol id="{sid}" viewBox="0 0 24 24">{inner}</symbol>'
    text = tool.mono or tool.name[:2].upper()
    size = {1: 17, 2: 15, 3: 12}.get(len(text), 9.5)
    d = MONO_B.path(text, size, 12, 12 + size * 0.36, "middle")
    return f'<symbol id="{sid}" viewBox="0 0 24 24"><path d="{d}"/></symbol>'


# ── shared scenery ───────────────────────────────────────────────────────
REDUCED = "@media (prefers-reduced-motion: reduce){*{animation:none!important}}"

BASE_CSS = """
.tw1{animation:tw 3.4s ease-in-out infinite}
.tw2{animation:tw 5.2s ease-in-out infinite;opacity:.5}
.tw3{opacity:.25}
@keyframes tw{0%,100%{opacity:.15}50%{opacity:.85}}
.spin{animation:spin var(--d,40s) linear infinite}
.spin.rev{animation-direction:reverse}
@keyframes spin{to{transform:rotate(360deg)}}
.draw{stroke-dasharray:1;animation:draw var(--d,1.6s) cubic-bezier(.6,0,.2,1) var(--t,0s) both}
@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
.fade{animation:fade var(--d,1s) ease var(--t,0s) both}
@keyframes fade{from{opacity:0}}
.rise{animation:rise var(--d,.9s) cubic-bezier(.2,.7,.2,1) var(--t,0s) both}
@keyframes rise{from{opacity:0;transform:translateY(14px)}}
.blink{animation:blink 1.6s steps(1) infinite}
@keyframes blink{50%{opacity:.15}}
"""


def svg_open(w: int, h: int, title: str, desc: str, css: str) -> str:
    title, desc = html.escape(title, quote=False), html.escape(desc, quote=False)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-labelledby="t d"><title id="t">{title}</title><desc id="d">{desc}</desc>'
            f"<style>{BASE_CSS}{css}{REDUCED}</style>")


GLASS_M, GLASS_RX = 12, 24   # glass card inset and corner radius

# Planet layouts behind the glass: (x, y, r) as fractions of width/height and px radius.
PLANET_LAYOUTS = [
    [(.985, .02, 96), (.32, .78, 70)],
    [(.015, .04, 82), (.74, .68, 78)],
    [(.985, .98, 100), (.22, .3, 64)],
    [(.015, .97, 90), (.8, .26, 70)],
]


def glass_defs(prefix: str = "") -> str:
    """Gradients shared by every glass surface in one SVG."""
    return (f'<linearGradient id="{prefix}gf" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="#fff" stop-opacity=".085"/>'
            f'<stop offset=".45" stop-color="#fff" stop-opacity=".02"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity=".045"/></linearGradient>'
            f'<linearGradient id="{prefix}ge" x1="0" y1="0" x2="1" y2="1">'
            f'<stop offset="0" stop-color="#fff" stop-opacity=".34"/>'
            f'<stop offset=".35" stop-color="#fff" stop-opacity=".06"/>'
            f'<stop offset=".7" stop-color="{AMBER}" stop-opacity=".08"/>'
            f'<stop offset="1" stop-color="{ARC}" stop-opacity=".34"/></linearGradient>'
            f'<linearGradient id="{prefix}gh" x1="0" x2="1">'
            f'<stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".3" stop-color="#fff" stop-opacity=".45"/>'
            f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>')


def glass_card(x: float, y: float, w: float, h: float, rx: float = 14, prefix: str = "") -> str:
    """A frosted pane: milky fill, a lit top-left edge and a specular line."""
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="url(#{prefix}gf)"/>'
            f'<rect x="{x + .5}" y="{y + .5}" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="none" '
            f'stroke="url(#{prefix}ge)"/>'
            f'<path d="M{x + rx},{y + .8}H{x + w - rx}" stroke="url(#{prefix}gh)" stroke-width="1.2"/>')


def _grain_tile(size: int = 64, seed: int = 7) -> str:
    """A grey noise tile as a PNG data URI. Baked once: an feTurbulence filter is recomputed on
    every animation frame, which was the largest single cost in the animated panels."""
    rnd = random.Random(seed)
    rows = b"".join(b"\x00" + bytes(rnd.randrange(256) for _ in range(size)) for _ in range(size))
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 0, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(png).decode()


GRAIN_TILE = _grain_tile()


def space(h: int, seed: int, glow: tuple[float, float, float] | None = None, stars: int = 90,
          grid: bool = True) -> str:
    """Open a panel: planets behind a frosted glass card, starfield and grid on the glass."""
    rnd = random.Random(seed)
    m, rx = GLASS_M, GLASS_RX
    dots = []
    for _ in range(stars):
        x, y = rnd.uniform(m + 6, W - m - 6), rnd.uniform(m + 6, h - m - 6)
        r = rnd.choice([.5, .6, .7, .8, 1.0, 1.3])
        c = rnd.choice(["tw1", "tw2", "tw3", "tw3"])
        dots.append(f'<circle class="{c}" cx="{x:.0f}" cy="{y:.0f}" r="{r}" '
                    f'style="animation-delay:-{rnd.uniform(0, 5):.1f}s"/>')
    planets = "".join(
        f'<circle cx="{fx * W:.0f}" cy="{fy * h:.0f}" r="{r}" fill="url(#{"plb" if (i + seed) % 2 else "pl"}{seed})"/>'
        f'<circle cx="{fx * W:.0f}" cy="{fy * h:.0f}" r="{r - .75}" fill="none" '
        f'stroke="{"#E0F2FE" if (i + seed) % 2 else FLARE}" stroke-opacity=".35" '
        f'stroke-width="1.5" stroke-dasharray="{r * 1.2:.0f} {r * 9:.0f}" transform="rotate(200 {fx * W:.0f} {fy * h:.0f})"/>'
        for i, (fx, fy, r) in enumerate((fx, fy, r * (.6 if phone() else 1))
                                        for fx, fy, r in PLANET_LAYOUTS[seed % len(PLANET_LAYOUTS)]))
    g = ""
    if glow:
        gx, gy, gr = glow
        g = (f'<radialGradient id="glow{seed}" cx="{gx}" cy="{gy}" r="{gr}" gradientUnits="userSpaceOnUse">'
             f'<stop offset="0" stop-color="{EMBER}" stop-opacity=".2"/>'
             f'<stop offset=".45" stop-color="{EMBER}" stop-opacity=".05"/>'
             f'<stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>')
    grid_defs = grid_rect = ""
    if grid:
        grid_defs = (f'<pattern id="grid{seed}" width="40" height="40" patternUnits="userSpaceOnUse">'
                     f'<path d="M40 0H0V40" fill="none" stroke="{SAND}" stroke-opacity=".05"/></pattern>'
                     f'<radialGradient id="gm{seed}"><stop offset=".2" stop-color="#fff"/>'
                     f'<stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
                     f'<mask id="gmask{seed}"><rect width="{W}" height="{h}" fill="url(#gm{seed})"/></mask>')
        grid_rect = f'<rect width="{W}" height="{h}" fill="url(#grid{seed})" mask="url(#gmask{seed})"/>'
    glow_rect = f'<rect width="{W}" height="{h}" fill="url(#glow{seed})"/>' if glow else ""
    return f"""<defs>{g}{grid_defs}{glass_defs()}
<clipPath id="frame{seed}"><rect width="{W}" height="{h}" rx="18"/></clipPath>
<clipPath id="card{seed}"><rect x="{m}" y="{m}" width="{W - 2 * m}" height="{h - 2 * m}" rx="{rx}"/></clipPath>
<radialGradient id="pl{seed}" cx=".34" cy=".3" r=".75"><stop offset="0" stop-color="{FLARE}"/>
<stop offset=".12" stop-color="{AMBER}"/><stop offset=".4" stop-color="{EMBER}"/>
<stop offset=".75" stop-color="#4A2108"/><stop offset="1" stop-color="#1C0E05"/></radialGradient>
<radialGradient id="plb{seed}" cx=".34" cy=".3" r=".75"><stop offset="0" stop-color="#E0F2FE"/>
<stop offset=".14" stop-color="{ARC}"/><stop offset=".45" stop-color="{ARC_DEEP}"/>
<stop offset=".78" stop-color="#0B1E4A"/><stop offset="1" stop-color="#020617"/></radialGradient>
<radialGradient id="neb{seed}" cx="{W - (glow[0] if glow else W / 2):.0f}" cy="{h * .25:.0f}" r="{max(520, h * .9):.0f}" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="{ARC_DEEP}" stop-opacity=".16"/><stop offset=".5" stop-color="{NAVY}" stop-opacity=".22"/>
<stop offset="1" stop-color="{NAVY}" stop-opacity="0"/></radialGradient>
<filter id="frost{seed}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="34"/></filter>
<radialGradient id="vig{seed}" cx="50%" cy="50%" r="75%"><stop offset=".6" stop-color="#000" stop-opacity="0"/>
<stop offset="1" stop-color="#000" stop-opacity=".45"/></radialGradient>
<pattern id="grain{seed}" width="64" height="64" patternUnits="userSpaceOnUse"><image href="{GRAIN_TILE}" width="64" height="64"/></pattern></defs>
<g clip-path="url(#frame{seed})"><rect width="{W}" height="{h}" fill="{BLACK}"/><g id="planets{seed}" opacity=".8">{planets}</g>
<g clip-path="url(#card{seed})"><rect width="{W}" height="{h}" fill="{BLACK}" fill-opacity=".9"/>
<rect width="{W}" height="{h}" fill="url(#neb{seed})"/>
<use href="#planets{seed}" filter="url(#frost{seed})" opacity=".5"/>
<rect width="{W}" height="{h}" fill="url(#gf)"/>{grid_rect}{glow_rect}
<g fill="{SAND}">{''.join(dots)}</g>"""


def space_close(h: int, seed: int) -> str:
    m, rx = GLASS_M, GLASS_RX
    return (f'<rect width="{W}" height="{h}" fill="url(#grain{seed})" opacity=".05"/>'
            f'<rect width="{W}" height="{h}" fill="url(#vig{seed})"/></g>'
            f'<rect x="{m + .5}" y="{m + .5}" width="{W - 2 * m - 1}" height="{h - 2 * m - 1}" rx="{rx}" '
            f'fill="none" stroke="url(#ge)" stroke-width="1.2"/>'
            f'<path d="M{m + rx},{m + 1}H{W - m - rx}" stroke="url(#gh)" stroke-width="1.4"/></g>')


def brackets(x: float, y: float, w: float, h: float, s: float = 16, color: str = SAND,
             op: float = .35) -> str:
    p = (f"M{x},{y + s}V{y}H{x + s} M{x + w - s},{y}H{x + w}V{y + s} "
         f"M{x + w},{y + h - s}V{y + h}H{x + w - s} M{x + s},{y + h}H{x}V{y + h - s}")
    return f'<path d="{p}" fill="none" stroke="{color}" stroke-opacity="{op}" stroke-width="1.2"/>'


def label(text: str, x: float, y: float, size: float = 12, color: str = ASH, anchor="start",
          track: float = 2.2) -> str:
    """Mono HUD text. GitHub shows a 1200px panel at about 70%, so sizes are lifted ~45% with a
    16px floor (about 11px on screen), set semi-bold, with tight tracking so letters stay together."""
    size, track = label_size(size), track * .45
    return f'<path fill="{color}" d="{MONO_L.path(text, size, x, y, anchor, track)}"/>'


def label_size(size: float) -> float:
    return max(16, size * 1.45)


def label_width(text: str, size: float = 12, track: float = 2.2) -> float:
    return MONO_L.width(text, label_size(size), track * .45)


def ticks(cx, cy, r, n, long_every=5, l1=5, l2=11, color=SAND, op=.4) -> str:
    d = []
    for i in range(n):
        a = 2 * math.pi * i / n
        ln = l2 if i % long_every == 0 else l1
        d.append(f"M{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}"
                 f"L{cx + (r - ln) * math.cos(a):.1f},{cy + (r - ln) * math.sin(a):.1f}")
    return f'<path d="{"".join(d)}" stroke="{color}" stroke-opacity="{op}"/>'


def arc_path(cx, cy, r, a0, a1) -> str:
    a0r, a1r = math.radians(a0), math.radians(a1)
    large = 1 if (a1 - a0) % 360 > 180 else 0
    return (f"M{cx + r * math.cos(a0r):.1f},{cy + r * math.sin(a0r):.1f}"
            f"A{r},{r} 0 {large} 1 {cx + r * math.cos(a1r):.1f},{cy + r * math.sin(a1r):.1f}")


def orbit_path(cx, cy, rx, ry, tilt, cw=True) -> str:
    a = math.radians(tilt)
    p0 = (cx + rx * math.cos(a), cy + rx * math.sin(a))
    p1 = (cx - rx * math.cos(a), cy - rx * math.sin(a))
    sw = 1 if cw else 0
    return (f"M{p0[0]:.1f},{p0[1]:.1f}A{rx},{ry:.1f} {tilt} 1 {sw} {p1[0]:.1f},{p1[1]:.1f}"
            f"A{rx},{ry:.1f} {tilt} 1 {sw} {p0[0]:.1f},{p0[1]:.1f}")


def spinner(cx, cy, dur, body, rev=False, extra_cls="") -> str:
    return (f'<g class="spin{" rev" if rev else ""} {extra_cls}" '
            f'style="--d:{dur}s;transform-origin:{cx}px {cy}px">{body}</g>')




def chrome(h: int, name: str, status: str, status_color: str = ARC, seed: int = 0) -> str:
    """The shared panel frame: corner brackets, section name, live status."""
    sw = label_width(status, 11)
    p, b = pad(), inset()
    return (brackets(b, b, W - 2 * b, h - 2 * b, 20, SAND, .18)
            + f'<g class="fade" style="--t:.1s">{label(name, p, 66, 12, EMBER, track=3)}'
            f'{label(status, W - p, 66, 11, SAND, "end")}'
            f'<circle class="blink" cx="{W - p - sw - 15:.1f}" cy="61" r="4" fill="{status_color}"/></g>'
            f'<path class="draw" pathLength="1" style="--t:.15s;--d:1.2s" d="M{p},84H{W - p}" '
            f'stroke="{SAND}" stroke-opacity=".12"/>')


# Line icons in the portfolio's style (Lucide geometry, 24×24, stroked).
LINE_ICONS = {
    "drawing": '<path d="M14 2 18 6 7 17H3v-4Z"/><path d="M3 22h18"/>',
    "writing": '<path d="m12 19 7-7 3 3-7 7-3-3z"/><path d="m18 13-1.5-7.5L2 2l3.5 14.5L13 18l5-5z"/>'
               '<circle cx="11" cy="11" r="2"/>',
    "novel": '<path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20"/><path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z"/>',
    "philosophy": '<path d="M3 21h18M4 18h16M6 18V7M12 18V7M18 18V7"/><path d="M4 7c0-2 3-3 8-3s8 1 8 3"/>',
    "ghana": '<path d="m12 3 2.5 5.5 6 .5-4.5 4 1.5 6-5.5-3.5L6.5 19 8 13 3.5 9l6-.5z"/>',
    "community": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/>'
                 '<path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
}


def line_icon(key: str, x: float, y: float, size: float = 26, color: str = AMBER, cls: str = "") -> str:
    s = size / 24
    return (f'<g class="{cls}" transform="translate({x} {y}) scale({s:.3f})" fill="none" stroke="{color}" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{LINE_ICONS[key]}</g>')


def write_hashed(out_dir: Path, name: str, svg: str) -> str:
    """Write name.<hash>.svg, delete older versions, return the new file name."""
    digest = hashlib.sha1(svg.encode()).hexdigest()[:8]
    fname = f"{name}.{digest}.svg"
    for old in out_dir.glob(f"{name}.*.svg"):
        if old.name != fname and re.fullmatch(rf"{re.escape(name)}\.[0-9a-f]{{8}}\.svg", old.name):
            old.unlink()
    (out_dir / fname).write_text(svg, encoding="utf-8")
    return fname
