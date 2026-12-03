"""Phone layouts for the profile README panels.

GitHub shows README images at the width of its content column, so a 1200px panel lands at
roughly 30% of its size on a phone. These panels are drawn 480px wide instead and swapped in
with <picture><source media="(max-width: 600px)">: text keeps about 75% of its size.

build_assets.main() calls build_all() with its own module, so both share one namespace.
"""

from __future__ import annotations

import random
import sys

import hud
from hud import *  # noqa: F401,F403  palette, fonts and drawing helpers

B = None  # the build_assets module, set by build_all()


def _x0() -> float:
    return pad()


def _cw() -> float:
    return W - 2 * pad()


# ── profile ──────────────────────────────────────────────────────────────
def build_profile() -> str:
    x0, cw = _x0(), _cw()
    out, y = [], 140
    for i, ln in enumerate(B.PROFILE_HEAD):
        out.append(f'<path class="rise" style="--t:{.25 + i * .1:.2f}s" fill="{CREAM}" '
                   f'd="{DISPLAY.path(ln, 34, x0, y, track=-1)}"/>')
        y += 40
    y += 22
    paras = [B.PROFILE_PARAS[0].split(". ", 1)[1], B.PROFILE_PARAS[1]]
    k = 0
    for para in paras:
        for ln in SANS.wrap(para, 20, cw):
            out.append(f'<path class="rise" style="--t:{.5 + k * .04:.2f}s" fill="{ASH}" d="{SANS.path(ln, 20, x0, y)}"/>')
            y += 30
            k += 1
        y += 14
    y += 6
    out.append(f'<path class="fade" style="--t:.9s" d="M{x0},{y - 14}H{x0 + cw}" stroke="{SAND}" stroke-opacity=".12"/>')
    for i, (k_, v) in enumerate([("BASE", "KUMASI, GHANA"), ("STUDY", "COMPUTER SCIENCE, KNUST"),
                                 ("MODE", "BUILDER / THINKER / FUTURE ENGINEER")]):
        out.append(f'<g class="fade" style="--t:{1 + i * .1:.1f}s">{label(k_, x0, y + 14, 10, ASH)}'
                   f'{label(v, x0, y + 38, 11, ARC)}</g>')
        y += 58
    y += 26
    out.append(f'<g class="fade" style="--t:.3s">{label("CURIOSITY MATRIX", x0, y, 11, EMBER, track=3)}'
               f'{label(f"{len(B.INTERESTS):02d} SIGNALS", x0 + cw, y, 11, ASH, "end")}</g>')
    y += 22
    n = len(B.INTERESTS)
    period = 2.2 * n
    for i, (key, title, desc) in enumerate(B.INTERESTS):
        lines = SANS.wrap(desc, 17, cw - 86)
        h = 58 + 24 * len(lines)
        body = (glass_card(x0, y, cw, h, 16)
                + f'<rect class="scan" style="animation-delay:{i * 2.2 + 1.5:.1f}s" x="{x0}" y="{y}" width="{cw}" '
                  f'height="{h}" rx="16" fill="none" stroke="{ARC}" stroke-width="1.6"/>'
                + line_icon(key, x0 + 20, y + 22, 28)
                + f'<path fill="{CREAM}" d="{BOLD.path(title, 20, x0 + 66, y + 42)}"/>'
                + "".join(f'<path fill="{ASH}" d="{SANS.path(ln, 17, x0 + 66, y + 70 + j * 24)}"/>'
                          for j, ln in enumerate(lines)))
        out.append(f'<g class="rise" style="--t:{.4 + i * .08:.2f}s">{body}</g>')
        y += h + 12
    H = int(y + 34)
    css = f"""
.scan{{opacity:0;animation:scanmod {period:.1f}s ease-in-out infinite both}}
@keyframes scanmod{{0%{{opacity:0}}5%{{opacity:.9}}14%{{opacity:.9}}20%,100%{{opacity:0}}}}
"""
    return (svg_open(W, H, "Profile: a little bit science, a little bit art",
                     " ".join(B.PROFILE_PARAS) + " Curiosities: "
                     + "; ".join(f"{t}, {d}" for _, t, d in B.INTERESTS) + ".", css)
            + space(H, 21, (W * .7, H * .6, 420), 90)
            + chrome(H, "PROFILE", "ROLAND QUARSHIE")
            + "".join(out)
            + space_close(H, 21) + "</svg>")


# ── open queries ─────────────────────────────────────────────────────────
def build_queries() -> str:
    x0, cw = _x0(), _cw()
    size, lh = 21, 31
    rows, clips, y, t = [], [], 140, .5
    cursor_at = (0.0, 0.0, 0.0)
    for i, q in enumerate(B.QUESTIONS):
        rows.append(f'<g class="fade" style="--t:{t - .2:.2f}s">{label(f"Q.{i + 1:02d}", x0, y, 11, EMBER)}</g>')
        y += 40
        for j, ln in enumerate(SANS_MED.wrap(q, size, cw)):
            wln = SANS_MED.width(ln, size, -.2)
            dur = max(.4, len(ln) * .018)
            cid = f"ty{i}{j}"
            clips.append(f'<clipPath id="{cid}"><rect x="{x0}" y="{y - 25}" width="0" height="36">'
                         f'<animate attributeName="width" from="0" to="{wln + 6:.0f}" dur="{dur:.2f}s" '
                         f'begin="{t:.2f}s" fill="freeze"/></rect></clipPath>')
            rows.append(f'<path clip-path="url(#{cid})" fill="{CREAM}" d="{SANS_MED.path(ln, size, x0, y, track=-.2)}"/>')
            cursor_at = (x0 + wln + 8, y, t + dur)
            t += dur
            y += lh
        y += 30
        if i < len(B.QUESTIONS) - 1:
            rows.append(f'<path class="fade" style="--t:.4s" d="M{x0},{y - 28}H{x0 + cw}" stroke="{SAND}" '
                        f'stroke-opacity=".1" stroke-dasharray="3 6"/>')
        t += .35
    H = int(y + 10)
    cx_, cy_, ct = cursor_at
    cursor = (f'<rect class="blink" x="{cx_:.0f}" y="{cy_ - 20:.0f}" width="11" height="24" fill="{AMBER}" '
              f'opacity="0"><set attributeName="opacity" to="1" begin="{ct:.2f}s"/></rect>')
    return (svg_open(W, H, "Open queries: questions I'm sitting with", " ".join(B.QUESTIONS), "")
            + space(H, 22, (W / 2, H / 2, 400), 50, grid=False)
            + f"<defs>{''.join(clips)}</defs>"
            + chrome(H, "OPEN QUERIES", "UNRESOLVED", ALERT)
            + "".join(rows) + cursor
            + space_close(H, 22) + "</svg>")


# ── transmission log ─────────────────────────────────────────────────────
def build_quotes() -> str:
    x0, cw = _x0(), _cw()
    n, per = len(B.QUOTES), 7.0
    total = n * per
    size, lh = 23, 32
    wrapped = [SANS_MED.wrap(q, size, cw - 26) for q in B.QUOTES]
    most = max(len(w) for w in wrapped)
    top = 132
    H = int(top + most * lh + 120)
    mid = top + (most * lh) / 2
    groups, counters = [], []
    for i, lines in enumerate(wrapped):
        y0 = mid - (len(lines) - 1) * lh / 2 + 8
        d = "".join(SANS_MED.path(ln, size, x0 + 26, y0 + k * lh, track=-.3) for k, ln in enumerate(lines))
        first = " first" if i == 0 else ""
        groups.append(f'<path class="q{first}" style="animation-delay:{i * per:.1f}s" d="{d}"/>')
        counters.append(f'<path class="q c{first}" style="animation-delay:{i * per:.1f}s" '
                        f'd="{MONO.path(f"{i + 1:02d} / {n:02d}", 15, W - x0, 66, "end", 1.4)}"/>')
    a, b, c = .9 / total * 100, (per - .9) / total * 100, per / total * 100
    rnd = random.Random(5)
    by = H - 62
    bars = "".join(f'<rect class="wv" x="{x0 + i * 7}" y="{by}" width="3" height="26" rx="1.5" '
                   f'style="animation-duration:{rnd.uniform(.6, 1.4):.2f}s;animation-delay:-{rnd.uniform(0, 1):.2f}s"/>'
                   for i in range(18))
    css = f"""
.q{{fill:{CREAM};opacity:0;animation:reel {total}s linear infinite both}}
.q.c{{fill:{ARC}}}
.q.first{{opacity:1}}
@keyframes reel{{0%{{opacity:0;filter:blur(8px);transform:translateX(-12px)}}
{a:.2f}%,{b:.2f}%{{opacity:1;filter:blur(0);transform:translateX(0)}}
{c:.2f}%{{opacity:0;filter:blur(6px);transform:translateX(10px)}}100%{{opacity:0}}}}
.prog{{transform-box:fill-box;transform-origin:left;animation:prog {per}s linear infinite}}
@keyframes prog{{from{{transform:scaleX(0)}}}}
.wv{{fill:{EMBER};opacity:.75;transform-box:fill-box;transform-origin:center bottom;animation:wv 1s ease-in-out infinite alternate}}
@keyframes wv{{from{{transform:scaleY(.12)}}to{{transform:scaleY(1)}}}}
"""
    return (svg_open(W, H, "Transmission log: thoughts from the edge of what I know",
                     "Seven short aphorisms that arrive one at a time. First: " + B.QUOTES[0], css)
            + space(H, 3, (W / 2, H / 2, 400), 40, grid=False)
            + label("TRANSMISSION LOG", x0 + 14, 66, 12, EMBER)
            + f'<circle class="blink" cx="{x0 + 3}" cy="61" r="4" fill="{ALERT}"/>'
            + "".join(counters)
            + f'<path d="M{x0},86H{W - x0}" stroke="{SAND}" stroke-opacity=".1"/>'
            + f'<rect x="{x0}" y="{top - 6}" width="2" height="{most * lh + 4}" fill="{EMBER}" opacity=".8"/>'
            + "".join(groups) + bars
            + f'<rect x="{W - x0 - 200}" y="{by + 24}" width="200" height="1.5" fill="{SAND}" opacity=".15"/>'
            + f'<rect class="prog" x="{W - x0 - 200}" y="{by + 24}" width="200" height="1.5" fill="{ARC}"/>'
            + label("SIGNAL  KUMASI", W - x0, by + 8, 10, ASH, "end")
            + brackets(inset(), inset(), W - 2 * inset(), H - 2 * inset(), 20, SAND, .18)
            + space_close(H, 3) + "</svg>")


# ── footer ───────────────────────────────────────────────────────────────
def build_footer() -> str:
    H = 280
    cx, cy = W / 2, 130
    rnd = random.Random(77)
    streaks = []
    for _ in range(90):
        a = rnd.uniform(0, 2 * math.pi)
        r0 = rnd.uniform(20, 60)
        r1 = r0 + rnd.uniform(160, 360)
        x0_, y0_ = cx + r0 * math.cos(a), cy + r0 * math.sin(a) * .6
        x1_, y1_ = cx + r1 * math.cos(a), cy + r1 * math.sin(a) * .6
        dur = rnd.uniform(1.4, 3.2)
        col = rnd.choice([SAND, SAND, ARC, AMBER, FLARE])
        streaks.append(f'<path d="M{x0_:.0f},{y0_:.0f}L{x1_:.0f},{y1_:.0f}" pathLength="1" stroke="{col}" '
                       f'stroke-width="{rnd.choice([.8, 1, 1.4])}" stroke-dasharray=".14 1" stroke-linecap="round" '
                       f'style="animation-duration:{dur:.2f}s;animation-delay:-{rnd.uniform(0, dur):.2f}s"/>')
    head = (DISPLAY.path("TO INFINITY", 40, cx, cy - 6, "middle", -1.2)
            + DISPLAY.path("AND BEYOND.", 40, cx, cy + 40, "middle", -1.2))
    css = """
.warp path{animation:warp linear infinite;stroke-dashoffset:.14}
@keyframes warp{0%{stroke-dashoffset:.14;opacity:0}15%{opacity:1}100%{stroke-dashoffset:-1;opacity:.2}}
"""
    return (svg_open(W, H, "To infinity and beyond.", "Stars streak outward as if jumping to hyperspace.", css)
            + space(H, 4, (cx, cy, 300), 30, grid=False)
            + f'<g class="warp">{"".join(streaks)}</g>'
            + f'<defs><radialGradient id="hole"><stop offset="0" stop-color="{BLACK}"/>'
              f'<stop offset=".6" stop-color="{BLACK}" stop-opacity=".85"/>'
              f'<stop offset="1" stop-color="{BLACK}" stop-opacity="0"/></radialGradient></defs>'
            + f'<ellipse cx="{cx}" cy="{cy + 16}" rx="230" ry="88" fill="url(#hole)"/>'
            + f'<path class="rise" style="--t:.3s" fill="{CREAM}" d="{head}"/>'
            + f'<g class="fade" style="--t:.8s">{label("END OF TRANSMISSION", cx, cy + 92, 11, ASH, "middle", 3)}</g>'
            + brackets(inset(), inset(), W - 2 * inset(), H - 2 * inset(), 20, SAND, .18)
            + space_close(H, 4) + "</svg>")


# ── the three cores ──────────────────────────────────────────────────────
def build_core(core) -> str:
    """The orbit system shrunk to the panel width with larger chips, the focus readout under it,
    and a full roster of the tools as labelled pills, so every skill is readable on a phone."""
    x0, cw = _x0(), _cw()
    seed = 10 + int(core.index)
    cx, cy = 600, 470
    sysm = B.core_system(core, cx, cy, chip_r=40, focus_scale=1.55, tags=False, ro_name=28, ro_sub=13)
    N = sysm["N"]

    # header
    out = [f'<g class="rise" style="--t:.2s">{label(f"CORE {core.index} / 03", x0, 62, 12, EMBER)}'
           f'<rect x="{x0}" y="74" width="34" height="2" fill="{EMBER}"/></g>']
    count = f"{N} IN ORBIT"
    out.append(f'<g class="fade" style="--t:1s">{label(count, W - x0, 62, 12, ASH, "end")}'
               f'<circle class="blink" cx="{W - x0 - label_width(count, 12) - 14:.1f}" cy="57" r="4" fill="{core.accent}"/></g>')
    y = 124
    for ln in DISPLAY.wrap(core.title, 40, cw, -1.2):
        out.append(f'<path class="rise" style="--t:.3s" fill="{CREAM}" d="{DISPLAY.path(ln, 40, x0, y, track=-1.2)}"/>')
        y += 44
    y += 4
    for ln in SANS.wrap(core.blurb, 19, cw):
        out.append(f'<path class="rise" style="--t:.45s" fill="{ASH}" d="{SANS.path(ln, 19, x0, y)}"/>')
        y += 28

    # the orbit system, scaled to fit
    rx_max = max(r.rx for r in core.rings) + (60 if core.extra_art else 46)
    ry_max = max((r.ry or r.rx * .44) for r in core.rings) + (40 if core.extra_art else 46)
    s = (W - 20) / (2 * rx_max)
    sys_top = y + 6
    tx, ty = W / 2 - cx * s, sys_top + ry_max * s - cy * s
    extras = core.extra_art(cx, cy) if core.extra_art else ""
    out.append(f'<g transform="translate({tx:.1f} {ty:.1f}) scale({s:.4f})">{sysm["layers"]}{extras}</g>')
    y = sys_top + 2 * ry_max * s + 14
    out.append(B.place_readouts(sysm["readouts"], W / 2, y))
    y += sysm["rh"] + 44

    # the roster: every tool by shell, as readable pills
    for ri, ring in enumerate(core.rings):
        out.append(f'<g class="fade" style="--t:{.8 + ri * .1:.1f}s">{label(f"{ri + 1:02d}", x0, y, 11, ARC)}'
                   f'{label(ring.title, x0 + 40, y, 11, SAND)}'
                   f'{label(f"{len(ring.tools):02d}", x0 + cw, y, 11, ASH, "end")}</g>')
        y += 16
        px, row = x0, []
        pills = []
        for k, tool in enumerate(ring.tools):
            tw = SANS_MED.width(tool.name, 16)
            w = 12 + 22 + 9 + tw + 16
            if px + w > x0 + cw and px > x0:
                px, y = x0, y + 44
            fill = "" if tool.slug == "nmap" else f'fill="{tool.color}"'
            pills.append(f'<rect x="{px:.1f}" y="{y}" width="{w:.1f}" height="36" rx="18" fill="{BLACK}" fill-opacity=".55"/>'
                         + glass_card(px, y, w, 36, 18)
                         + f'<use href="#i{ri}_{k}" x="{px + 12:.1f}" y="{y + 7}" width="22" height="22" {fill}/>'
                         + f'<path fill="{CREAM}" d="{SANS_MED.path(tool.name, 16, px + 43, y + 24)}"/>')
            px += w + 8
        out.append(f'<g class="fade" style="--t:{1 + ri * .12:.2f}s">{"".join(pills)}</g>')
        y += 36 + 40
    H = int(y)
    names = "; ".join(f"{r.title.lower()}: " + ", ".join(t.name for t in r.tools) for r in core.rings)
    return (svg_open(W, H, f"Core {core.index}: {core.title.rstrip('.').capitalize()}",
                     f"{core.blurb} In orbit, {names}. Each tool in turn comes into focus at the centre.", "")
            + space(H, seed, (W / 2, sys_top + ry_max * s, 300), 70)
            + f"<defs>{''.join(sysm['symbols'])}{''.join(sysm['readout_defs'].values())}</defs>"
            + "".join(out)
            + brackets(inset(), inset(), W - 2 * inset(), H - 2 * inset(), 20, SAND, .18)
            + space_close(H, seed) + "</svg>")


def build_all(builder) -> dict[str, str]:
    """Build every phone panel. `builder` is the build_assets module that is running."""
    global B
    B = builder
    me = sys.modules[__name__]
    try:
        set_width(PHONE_W, builder, me)
        return {
            "hero-phone": builder.build_hero(),
            "profile-phone": build_profile(),
            "core-software-phone": build_core(builder.SOFTWARE),
            "core-ai-phone": build_core(builder.AI),
            "core-security-phone": build_core(builder.SECURITY),
            "queries-phone": build_queries(),
            "quotes-phone": build_quotes(),
            "footer-phone": build_footer(),
        }
    finally:
        set_width(1200, builder, me)
