#!/usr/bin/env python3
"""Build the animated panels used by the profile README.

Writes content-hashed SVGs to assets/ (a new name whenever a panel changes, so
GitHub's image cache never serves a stale copy) and points README.md at them.
The contribution telemetry panels are built separately, every few hours, by
scripts/build_telemetry.py in .github/workflows/telemetry.yml.

Usage:  python3 scripts/build_assets.py
Needs:  fontTools  (pip install fonttools)
"""

from __future__ import annotations

import sys

from hud import *  # noqa: F401,F403  palette, fonts and drawing helpers

# ── 1. hero: the central core ────────────────────────────────────────────
def build_hero() -> str:
    """Desktop: portrait core on the left, headline on the right. Phone: the core on top, text stacked below."""
    ph = phone()
    cx, cy = 330, 300                       # the portrait assembly is drawn in desktop units
    s_ = .7 if ph else 1                    # and scaled down on phones
    ax, ay = (W / 2, 44 + 262 * s_) if ph else (cx, cy)
    portrait = base64.b64encode((HERE / "media" / "portrait.jpg").read_bytes()).decode()

    if ph:
        x0, cw = pad(), W - 2 * pad()
        tag_y = ay + 250 * s_ + 52
        hsize = min(56, cw / max(DISPLAY.width(t, 1, -2.2 / 64) for t in ["I ENGINEER", "RESILIENT", "SOFTWARE."]))
        lh = hsize * 1.06
        head_y0 = tag_y + 30 + hsize * .9
        bio_size, bio_w = 21, cw
        bio_y0 = head_y0 + 2 * lh + 46
    else:
        x0, cw = 660, 480
        tag_y = 140
        hsize, lh, head_y0 = 64, 66, 222
        bio_size, bio_w, bio_y0 = 22, 480, 398
    bio = SANS.wrap("Roland Quarshie. Computer science at KNUST, building across software, AI and "
                    "security, one core at a time.", bio_size, bio_w)
    bio_lh = bio_size * 1.42
    rule_y = bio_y0 + (len(bio) - 1) * bio_lh + 16 + (8 if ph else 0)
    ro_y0 = rule_y + 24
    ro_dx = (cw / 2) if ph else 240
    sys_y = ro_y0 + 74
    H = int(sys_y + 44) if ph else 600
    boot_y = H / 2 + 18

    frames = ["000", "014", "037", "058", "071", "089", "100"]
    boot = []
    for i, f in enumerate(frames):
        last = i == len(frames) - 1
        anim = (f"keep .1s linear {i * .14:.2f}s both" if last
                else f"frame .14s linear {i * .14:.2f}s forwards")
        boot.append(f'<path style="opacity:0;animation:{anim}" fill="{CREAM}" '
                    f'd="{DISPLAY.path(f, 64, W / 2 - 4, boot_y, "end", -1)}"/>')
    css = f"""
.boot{{animation:bootout .5s ease 1.55s both}}
@keyframes bootout{{to{{opacity:0;visibility:hidden}}}}
@keyframes frame{{0%,99%{{opacity:1}}100%{{opacity:0}}}}
@keyframes keep{{0%,100%{{opacity:1}}}}
.loadbar{{transform-box:fill-box;transform-origin:left;animation:load 1s cubic-bezier(.6,0,.3,1) both}}
@keyframes load{{from{{transform:scaleX(0)}}}}
.scan{{animation:scan 1.4s cubic-bezier(.6,0,.4,1) 1.5s both}}
@keyframes scan{{from{{transform:translateY(0);opacity:1}}90%{{opacity:1}}to{{transform:translateY({H + 60}px);opacity:0}}}}
.iris{{animation:iris 1.1s cubic-bezier(.7,0,.2,1) 1.9s both}}
@keyframes iris{{from{{r:0}}}}
.pulse{{transform-box:fill-box;transform-origin:center;animation:pulse 3.2s ease-out 2.6s infinite both}}
@keyframes pulse{{from{{transform:scale(1);opacity:.7}}to{{transform:scale(1.55);opacity:0}}}}
.mask-up{{animation:mup 1s cubic-bezier(.2,.7,.2,1) var(--t) both}}
@keyframes mup{{from{{transform:translateY(80px)}}}}
"""
    rings = [
        f'<circle cx="{cx}" cy="{cy}" r="128" fill="none" stroke="{EMBER}" stroke-width="2" '
        f'pathLength="1" class="draw" style="--t:1.7s;--d:1.2s"/>',
        f'<g class="fade" style="--t:2s">{spinner(cx, cy, 60, ticks(cx, cy, 150, 120, 10, 4, 10, SAND, .45))}</g>',
    ]
    segs = "".join(f'<path d="{arc_path(cx, cy, 168, a, a + s)}"/>'
                   for a, s in [(-80, 52), (-12, 18), (20, 70), (118, 34), (170, 96), (282, 24)])
    rings.append(f'<g class="fade" style="--t:2.1s">{spinner(cx, cy, 26, f"""<g fill="none" stroke="{AMBER}" stroke-width="3" stroke-linecap="round">{segs}</g>""", rev=True)}</g>')
    rings.append(f'<circle cx="{cx}" cy="{cy}" r="184" fill="none" stroke="{SAND}" stroke-opacity=".25" '
                 f'stroke-dasharray="1 6" class="fade" style="--t:2.2s"/>')
    words = "ROLAND QUARSHIE  ·  LORDSCIENTIST  ·  KUMASI, GHANA  ·  SOFTWARE  ·  AI  ·  SECURITY  ·  "
    rings.append(f'<g class="fade" style="--t:2.4s">{spinner(cx, cy, 90, f"""<g fill="{SAND}">{ring_text(MONO_L, words, 14.5 / s_ ** .5, cx, cy, 204, .9)}</g>""")}</g>')
    rings.append(f'<g class="fade" style="--t:2.5s">' + spinner(
        cx, cy, 32, f'<path d="{arc_path(cx, cy, 228, -30, 30)}" fill="none" stroke="{EMBER}" stroke-opacity=".6" '
                    f'stroke-width="1.2"/><circle cx="{cx + 228}" cy="{cy}" r="3.5" fill="{AMBER}"/>') + "</g>")

    def pt(r, a):
        return f"{cx + r * math.cos(math.radians(a)):.1f},{cy + r * math.sin(math.radians(a)):.1f}"
    sweep = spinner(cx, cy, 6, f'<path d="M{pt(130, 0)}L{pt(158, 0)}A158,158 0 0 0 {pt(158, -50)}'
                               f'L{pt(130, -50)}A130,130 0 0 1 {pt(130, 0)}Z" fill="url(#sweepg)"/>')

    sats = []
    for i, (name, col, r, dur, rot) in enumerate([("01", AMBER, 252, 14, -18), ("02", ARC, 270, 19, 10),
                                                  ("03", ALERT, 288, 25, -4)]):
        orbit = orbit_path(cx, cy, r, r * .34, rot)
        sats.append(f'<path d="{orbit}" fill="none" stroke="{SAND}" stroke-opacity=".10" class="fade" style="--t:2.6s"/>'
                    f'<g class="fade" style="--t:2.8s"><g><animateMotion dur="{dur}s" begin="-{i * 4}s" '
                    f'repeatCount="indefinite" path="{orbit}"/><circle r="9" fill="{col}" opacity=".18"/>'
                    f'<circle r="4" fill="{col}"/>{label(name, 9, -7, 9 / s_, col, track=1)}</g></g>')
    assembly = f"""{''.join(sats)}
<g clip-path="url(#face)"><image href="data:image/jpeg;base64,{portrait}" x="{cx - 120}" y="{cy - 120}" width="240" height="240"/>
<rect x="{cx - 120}" y="{cy - 120}" width="240" height="240" fill="url(#facefade)"/></g>
<circle class="pulse" cx="{cx}" cy="{cy}" r="128" fill="none" stroke="{AMBER}" stroke-width="1.5"/>
<g class="fade" style="--t:2.3s">{sweep}</g>
{''.join(rings)}
{brackets(cx - 250, cy - 250, 500, 500, 18, SAND, .25)}
<g class="fade" style="--t:2s">{label("CORE // ONLINE", cx - 250, cy - 262, 11 / s_, EMBER)}{label("SYS.LORDSCIENTIST", cx + 250, cy - 262, 11 / s_, ASH, "end")}</g>"""
    if ph:
        assembly = f'<g transform="translate({ax - cx * s_:.1f} {ay - cy * s_:.1f}) scale({s_})">{assembly}</g>'

    head, clips = [], []
    for i, ln in enumerate(["I ENGINEER", "RESILIENT", "SOFTWARE."]):
        y = head_y0 + i * lh
        clips.append(f'<clipPath id="hl{i}"><rect x="{x0 - 10}" y="{y - hsize * .9:.1f}" width="{cw + 20}" height="{hsize * 1.12:.1f}"/></clipPath>')
        head.append(f'<g clip-path="url(#hl{i})"><path class="mask-up" style="--t:{2.2 + i * .12:.2f}s" fill="{CREAM}" '
                    f'd="{DISPLAY.path(ln, hsize, x0, y, track=-2.2 * hsize / 64)}"/></g>')
    bio_svg = "".join(f'<path class="rise" style="--t:{2.7 + i * .08:.2f}s" fill="{ASH}" '
                      f'd="{SANS.path(ln, bio_size, x0, bio_y0 + i * bio_lh)}"/>' for i, ln in enumerate(bio))
    ro = []
    for i, (k, v) in enumerate([("LAT", "06.6885° N"), ("LON", "01.6244° W"), ("NODE", "KNUST / CS"),
                                ("CORES", "03 ONLINE")]):
        x, y = x0 + (i % 2) * ro_dx, ro_y0 + (i // 2) * 34
        ro.append(f'<g class="fade" style="--t:{3.0 + i * .1:.1f}s">{label(k, x, y, 11, ASH)}{label(v, x + 70, y, 11, ARC)}</g>')

    return (svg_open(W, H, "LordScientist: I engineer resilient software.",
                     "Roland Quarshie at the centre of a rotating HUD core, with three satellites for software, AI and "
                     "security. Computer science at KNUST in Kumasi, Ghana.", css)
            + space(H, 1, (ax, ay, 420), 110)
            + f"""<defs>{''.join(clips)}
<clipPath id="face"><circle class="iris" cx="{cx}" cy="{cy}" r="120"/></clipPath>
<radialGradient id="facefade" cx="50%" cy="45%" r="55%"><stop offset=".7" stop-color="{OBSIDIAN}" stop-opacity="0"/>
<stop offset="1" stop-color="{OBSIDIAN}" stop-opacity=".75"/></radialGradient>
<linearGradient id="sweepg" x1="1" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{ARC}" stop-opacity=".5"/>
<stop offset="1" stop-color="{ARC}" stop-opacity="0"/></linearGradient>
<linearGradient id="scang" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ARC}" stop-opacity="0"/>
<stop offset="1" stop-color="{ARC}" stop-opacity=".5"/></linearGradient></defs>
{assembly}
<g class="fade" style="--t:2.1s">{label("LORDSCIENTIST  ·  SOFTWARE ENGINEER", x0, tag_y, 12, EMBER)}</g>
<rect class="fade" style="--t:2.1s" x="{x0}" y="{tag_y + 12}" width="34" height="2" fill="{EMBER}"/>
{''.join(head)}
{bio_svg}
<path class="fade" style="--t:2.95s" d="M{x0},{rule_y:.1f}H{x0 + cw}" stroke="{SAND}" stroke-opacity=".12"/>
{''.join(ro)}
<g class="fade" style="--t:3.4s"><circle class="blink" cx="{x0 + 5}" cy="{sys_y - 5:.1f}" r="4.5" fill="{ARC}"/>
{label("ALL SYSTEMS READY", x0 + 20, sys_y, 11, ARC)}</g>
<rect class="scan" x="0" y="-60" width="{W}" height="60" fill="url(#scang)"/>
<g class="boot"><rect width="{W}" height="{H}" fill="{BLACK}"/>
{''.join(boot)}
<path fill="{EMBER}" d="{DISPLAY.path('%', 30, W / 2 + 2, boot_y)}"/>
<rect x="{W / 2 - 150}" y="{boot_y + 28}" width="300" height="1.5" fill="{SAND}" opacity=".15"/>
<rect class="loadbar" x="{W / 2 - 150}" y="{boot_y + 28}" width="300" height="1.5" fill="{EMBER}"/>
{label("INITIALISING CORE", W / 2, boot_y + 68, 11, ASH, "middle", 3)}</g>
""" + space_close(H, 1) + "</svg>")


# ── 2. the three orbital cores ───────────────────────────────────────────
# The motion follows the skills stage on portfolio.lordscientist.work: bare icons on flat
# concentric shells, depth told by each shell's size and brightness, and one tool at a time
# drawn into the centre along its own orbit, held there, then let back out.
@dataclass
class Ring:
    title: str
    tools: list[Tool]
    cw: bool = True


@dataclass
class Core:
    key: str
    index: str
    title: str
    blurb: str
    rings: list[Ring]
    accent: str = AMBER
    extra_art: object = None


FOCUS_SLOT = 2.0                              # seconds between arrivals
FOCUS_START = 1.4                             # first arrival, after the panel fades in
FOCUS_IN, FOCUS_HOLD, FOCUS_OUT = .45, 1.15, .55
FOCUS_LEN = FOCUS_IN + FOCUS_HOLD + FOCUS_OUT
FOCUS_SCALE = 2.1
SHELL_PERIODS = [24, 35, 48, 62]              # seconds per revolution, innermost first
E = ".65 0 .35 1"                             # ease in-out for the pull


def focus_order(core: Core) -> list[tuple[int, int]]:
    """Round-robin across shells, so consecutive arrivals come from different rings."""
    N = sum(len(r.tools) for r in core.rings)
    order, depth = [], 0
    while len(order) < N:
        for ri, ring in enumerate(core.rings):
            if depth < len(ring.tools):
                order.append((ri, depth))
        depth += 1
    return order


def shell_layout(core: Core, R: float) -> list[dict]:
    """Radius, size and brightness per shell: the inner shell is nearest, the outer farthest."""
    m = len(core.rings)
    out = []
    for i, ring in enumerate(core.rings):
        f = i / (m - 1) if m > 1 else 0
        out.append({"r": R * (.4 + .6 * f), "scale": 1 - .3 * f, "op": .95 - .37 * f,
                    "dur": SHELL_PERIODS[i % len(SHELL_PERIODS)], "sign": 1 if ring.cw else -1})
    return out


def orbit_icon(tool: Tool, sid: str, size: float) -> str:
    """A bare icon centred on the origin. Text marks get a hairline ring so they read as icons."""
    fill = "" if tool.slug == "nmap" else f'fill="{tool.color}"'
    ring = ("" if tool.slug else
            f'<circle r="{size * .64:.1f}" fill="{BLACK}" fill-opacity=".85" stroke="{tool.color}" stroke-opacity=".75" stroke-width="1.4"/>')
    return (ring + f'<use href="#{sid}" x="{-size / 2:.1f}" y="{-size / 2:.1f}" width="{size:.1f}" '
            f'height="{size:.1f}" {fill}/>')


def focus_timing(ws: float, T: float, extra: str = "") -> str:
    a, b = FOCUS_IN / T, (FOCUS_IN + FOCUS_HOLD) / T
    return (f'dur="{T:.3f}s" begin="{ws:.3f}s" repeatCount="indefinite" calcMode="spline" '
            f'keyTimes="0;{a:.5f};{b:.5f};{FOCUS_LEN / T:.5f};1" keySplines="{E};0 0 1 1;{E};0 0 1 1"{extra}')


def core_system(core: Core, R: float, icon: float = 34, focus_scale: float = FOCUS_SCALE,
                numbers: bool = True) -> dict:
    """The shells around the origin. Four animations per tool, none of them per frame in JS:
    the shell turns, the icon counter-turns to stay upright, and during its window the icon's
    radius collapses to zero while it scales up and brightens, exactly like the portfolio's pull.

    Returns the icon symbols, the system markup, one (opacity animation, ring, k) per tool for the
    caller's readouts, and the tool count."""
    order = focus_order(core)
    N = len(order)
    T = N * FOCUS_SLOT
    start = {key: FOCUS_START + j * FOCUS_SLOT for j, key in enumerate(order)}
    sh = shell_layout(core, R)

    symbols, rails, shells = [], [], []
    for ri, (ring, s) in enumerate(zip(core.rings, sh)):
        rails.append(f'<circle r="{s["r"]:.1f}" fill="none" stroke="{SAND}" stroke-opacity=".07"/>')
        if numbers:
            rails.append(f'<g transform="translate({s["r"]:.1f} 0)"><circle r="11" fill="{BLACK}" stroke="{ARC}" stroke-opacity=".7"/>'
                         f'<path fill="{ARC}" d="{MONO_B.path(f"{ri + 1:02d}", 9.5, 0, 3.4, "middle")}"/></g>')
    for ri in reversed(range(len(core.rings))):          # outer shells first, so inner ones sit on top
        ring, s = core.rings[ri], sh[ri]
        n, P, sign = len(ring.tools), s["dur"], s["sign"]
        icons = []
        for k, tool in enumerate(ring.tools):
            sid = f"i{ri}_{k}"
            symbols.append(icon_symbol(tool, sid))
            phi = 360 * k / n - 90
            t = focus_timing(start[(ri, k)], T)
            sc, op = s["scale"], s["op"]
            icons.append(
                f'<g transform="rotate({phi:.2f})">'
                f'<g transform="translate({s["r"]:.1f} 0)"><animateTransform attributeName="transform" type="translate" '
                f'values="{s["r"]:.1f} 0;0 0;0 0;{s["r"]:.1f} 0;{s["r"]:.1f} 0" {t}/>'
                f'<g><animateTransform attributeName="transform" type="rotate" from="{-phi:.2f}" to="{-phi - sign * 360:.2f}" '
                f'dur="{P}s" repeatCount="indefinite"/>'
                f'<g transform="scale({sc:.2f})" opacity="{op:.2f}">'
                f'<animateTransform attributeName="transform" type="scale" values="{sc:.2f};{focus_scale};{focus_scale};{sc:.2f};{sc:.2f}" {t}/>'
                f'<animate attributeName="opacity" values="{op:.2f};1;1;{op:.2f};{op:.2f}" {t}/>'
                f'{orbit_icon(tool, sid, icon)}</g></g></g></g>')
        shells.append(f'<g class="fade" style="--t:{.5 + .15 * ri:.2f}s;--d:1.2s"><g>'
                      f'<animateTransform attributeName="transform" type="rotate" from="0" to="{sign * 360}" '
                      f'dur="{P}s" repeatCount="indefinite"/>{"".join(icons)}</g></g>')

    # the focus spot: a faint glow and a hairline ring where each tool comes to rest
    fr = icon * focus_scale * .78
    centre = (f'<circle r="{fr * 2.6:.1f}" fill="url(#fglow)"/>'
              f'<circle r="{fr:.1f}" fill="none" stroke="{AMBER}" stroke-opacity=".22"/>'
              f'<g class="spin" style="--d:40s"><circle r="{fr + 8:.1f}" fill="none" stroke="{SAND}" stroke-opacity=".25" '
              f'stroke-width="2" stroke-dasharray="1 7"/></g>')
    defs = (f'<radialGradient id="fglow"><stop offset="0" stop-color="{EMBER}" stop-opacity=".22"/>'
            f'<stop offset=".5" stop-color="{EMBER}" stop-opacity=".06"/><stop offset="1" stop-color="{EMBER}" stop-opacity="0"/></radialGradient>')
    readouts = []
    for j, (ri, k) in enumerate(order):
        ws = start[(ri, k)]
        kt = f"0;{.3 / T:.5f};{.5 / T:.5f};{(FOCUS_LEN - .55) / T:.5f};{(FOCUS_LEN - .4) / T:.5f};1"
        readouts.append((f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="{kt}" dur="{T:.3f}s" '
                         f'begin="{ws:.3f}s" repeatCount="indefinite"/>', ri, k))
    layers = (f'<defs>{defs}</defs><g class="fade" style="--t:.2s;--d:1.4s">{"".join(rails)}{centre}</g>'
              + "".join(shells))
    return {"symbols": symbols, "layers": layers, "readouts": readouts, "N": N, "order": order,
            "R": R, "focus_r": icon * focus_scale / 2}


def focus_pill(tool: Tool, y: float, size: float = 16) -> str:
    """The name pill under the centre, as on the portfolio stage (origin at the centre)."""
    w = MONO_L.width(tool.name, size, .2) + 30
    h = size * 2
    return (f'<rect x="{-w / 2:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{h / 2:.1f}" fill="{BLACK}" '
            f'fill-opacity=".9" stroke="#fff" stroke-opacity=".16"/>'
            f'<path fill="{CREAM}" d="{MONO_L.path(tool.name, size, 0, y + h / 2 + size * .36, "middle", .2)}"/>')


def probe_ring(R: float) -> str:
    """The security core's perimeter, with two probes sweeping it (one rotation for both)."""
    r = R + 30
    return (f'<circle r="{r:.1f}" fill="none" stroke="{ALERT}" stroke-opacity=".28" stroke-dasharray="2 9" class="fade" style="--t:1s"/>'
            f'<g class="fade" style="--t:1.3s"><g class="spin" style="--d:22s">'
            + "".join(f'<g transform="rotate({a})"><circle cx="{r:.1f}" r="10" fill="{ALERT}" opacity=".18"/>'
                      f'<circle cx="{r:.1f}" r="3.5" fill="{ALERT}"/></g>' for a in (0, 180))
            + "</g></g>")


def build_core(core: Core) -> str:
    H = 820
    R = 300
    cx, cy = 852, 428
    seed = 10 + int(core.index)
    sysm = core_system(core, R)
    N = sysm["N"]
    x0, cw = 60, 450

    # left column: title, blurb, the shell legend and the focus readout
    out = [f'<g class="rise" style="--t:.2s">{label(f"CORE {core.index} / 03", x0, 70, 12, EMBER)}'
           f'<rect x="{x0}" y="82" width="34" height="2" fill="{EMBER}"/></g>']
    y = 140
    for ln in DISPLAY.wrap(core.title, 50, cw, -1.6):
        out.append(f'<path class="rise" style="--t:.3s" fill="{CREAM}" d="{DISPLAY.path(ln, 50, x0, y, track=-1.6)}"/>')
        y += 54
    y += 2
    for ln in SANS.wrap(core.blurb, 22, cw - 10):
        out.append(f'<path class="rise" style="--t:.45s" fill="{ASH}" d="{SANS.path(ln, 22, x0, y)}"/>')
        y += 31
    y += 24
    legend = [label(f"{N} SYSTEMS IN ORBIT", x0, y, 12, ASH),
              f'<circle class="blink" cx="{x0 + label_width(f"{N} SYSTEMS IN ORBIT", 12) + 14:.1f}" cy="{y - 5}" r="4" fill="{core.accent}"/>',
              f'<path d="M{x0},{y + 14}H{x0 + cw - 40}" stroke="{SAND}" stroke-opacity=".14"/>']
    for ri, ring in enumerate(core.rings):
        ly = y + 46 + ri * 30
        legend.append(label(f"{ri + 1:02d}", x0, ly, 11, ARC) + label(ring.title, x0 + 40, ly, 11, SAND)
                      + label(f"{len(ring.tools):02d}", x0 + cw - 40, ly, 11, ASH, "end"))
    out.append(f'<g class="fade" style="--t:1s">{"".join(legend)}</g>')

    card_y, card_h = H - 196, 128
    out.append(f'<g class="fade" style="--t:1.2s"><rect x="{x0}" y="{card_y}" width="{cw - 40}" height="{card_h}" rx="18" '
               f'fill="{BLACK}" fill-opacity=".6"/>{glass_card(x0, card_y, cw - 40, card_h, 18)}'
               f'{label("IN FOCUS", x0 + 24, card_y + 34, 11, EMBER)}</g>')
    pos = {key: i + 1 for i, key in enumerate(sysm["order"])}
    pill_y = sysm["focus_r"] + 14
    focus = []
    for anim, ri, k in sysm["readouts"]:
        tool, ring = core.rings[ri].tools[k], core.rings[ri]
        name = tool.name.upper()
        size = 34 if DISPLAY.width(name, 34, -1) <= cw - 90 else 26
        focus.append(f'<g opacity="0">{anim}'
                     f'<path fill="{CREAM}" d="{DISPLAY.path(name, size, x0 + 24, card_y + 78, track=-1)}"/>'
                     f'{label(ring.title, x0 + 24, card_y + 108, 11, SAND)}'
                     f'{label(f"{pos[(ri, k)]:02d}/{N:02d}", x0 + cw - 64, card_y + 108, 11, ARC, "end")}'
                     f'<g transform="translate({cx} {cy})">{focus_pill(tool, pill_y)}</g></g>')

    names = "; ".join(f"{r.title.lower()}: " + ", ".join(t.name for t in r.tools) for r in core.rings)
    extras = core.extra_art(R) if core.extra_art else ""
    return (svg_open(W, H, f"Core {core.index}: {core.title.rstrip('.').capitalize()}",
                     f"{core.blurb} In orbit, {names}. Each tool in turn comes into focus at the centre.", "")
            + space(H, seed, (cx, cy, 460), 70)
            + f"<defs>{''.join(sysm['symbols'])}</defs>"
            + f'<g transform="translate({cx} {cy})">{sysm["layers"]}{extras}</g>'
            + "".join(out) + "".join(focus)
            + brackets(28, 28, W - 56, H - 56, 20, SAND, .18)
            + space_close(H, seed) + "</svg>")


def T(name, slug=None, color=CREAM, mono=None) -> Tool:
    return Tool(name, slug, color, mono)


SOFTWARE = Core("software", "01", "SOFTWARE.",
                "Typed front ends, real-time dashboards and the pipelines that ship them, "
                "from the first commit to the last deploy.", [
    Ring("LANGUAGES", [T("TypeScript", "typescript", "#3178C6"), T("JavaScript", "javascript", "#F7DF1E"),
                       T("Python", "python", "#4B8BBE"), T("Java", "openjdk", "#ED8B00"), T("C", "c", "#A8B9CC"),
                       T("C++", "cplusplus", "#3C8CD6"), T("HTML5", "html5", "#E34F26"), T("CSS3", "css", "#2E8AE6"),
                       T("SQL", None, AMBER, "SQL"), T("PowerShell", "powershell", "#5391FE")]),
    Ring("FRONTEND", [T("React", "react", "#61DAFB"), T("Next.js", "nextdotjs"), T("Vite", "vite", "#8C92FF"),
                      T("Tailwind CSS", "tailwindcss", "#06B6D4"), T("Redux", "redux", "#9B6FE0"),
                      T("Three.js", "threedotjs"), T("Bootstrap", "bootstrap", "#9E7BD9"),
                      T("Webpack", "webpack", "#8DD6F9")], cw=False),
    Ring("DATA AND CLOUD", [T("MySQL", "mysql", "#5E9AD0"), T("Firebase", "firebase", "#FFCA28"),
                            T("Supabase", "supabase", "#3ECF8E"), T("Docker", "docker", "#2496ED"),
                            T("Kubernetes", "kubernetes", "#4F86F0"), T("GitHub Actions", "githubactions", "#2088FF"),
                            T("Netlify", "netlify", "#00C7B7"), T("Vercel", "vercel")]),
    Ring("WORKSHOP", [T("Git", "git", "#F05032"), T("GitHub", "github"), T("GitLab", "gitlab", "#FC6D26"),
                      T("VS Code", "visualstudiocode", "#22A0F0"), T("Vim", "vim", "#2BB24C"),
                      T("IntelliJ IDEA", "intellijidea"), T("PyCharm", "pycharm", "#21D789"), T("npm", "npm", "#E04A4A"),
                      T("pnpm", "pnpm", "#F69220"), T("Jest", "jest", "#E0473E"), T("Vitest", "vitest", "#8DC63F"),
                      T("Notion", "notion"), T("Figma", "figma", "#F24E1E"), T("Canva", "canva", "#00C4CC"),
                      T("CapCut", None, CREAM, "CC")], cw=False),
])

AI = Core("ai", "02", "ARTIFICIAL INTELLIGENCE.",
          "Speech, language models and the plumbing between them, from a voice assistant on Kali "
          "to tools that think out loud.", [
    Ring("MACHINE LEARNING", [T("PyTorch", "pytorch", "#EE4C2C"), T("TensorFlow", "tensorflow", "#FF6F00"),
                              T("scikit-learn", "scikitlearn", "#F7931E"), T("NumPy", "numpy", "#4DABCF"),
                              T("Pandas", "pandas", "#E70488"), T("Jupyter", "jupyter", "#F37626"),
                              T("Google Colab", "googlecolab", "#F9AB00")], cw=False),
    Ring("LANGUAGE AND SPEECH", [T("Hugging Face", "huggingface", "#FFD21E"), T("LangChain", "langchain"),
                                 T("OpenAI API", "openai"), T("Anthropic API", "anthropic", "#D97757"),
                                 T("Ollama", "ollama"), T("Whisper", None, CREAM, "WSP"),
                                 T("Speech STT / TTS", None, AMBER, "STT"), T("LLM APIs", None, AMBER, "LLM"),
                                 T("Prompt Engineering", None, AMBER, "PE")]),
    Ring("AI TOOLS", [T("Claude", "claude", "#D97757"), T("Cursor", "cursor"), T("ChatGPT", "openai", "#74AA9C"),
                      T("Gemini", "googlegemini", "#8E75B2"), T("GitHub Copilot", "githubcopilot"),
                      T("Perplexity", "perplexity", "#22B8CD"), T("DeepSeek", "deepseek", "#4D6BFE"),
                      T("v0", "v0"), T("Lovable", None, "#FF6B8A", "LV"), T("ElevenLabs", "elevenlabs"),
                      T("NotebookLM", None, CREAM, "NLM"), T("Leonardo AI", None, "#B794F4", "LEO"),
                      T("DALL·E", None, CREAM, "DE"), T("OpenCode", None, CREAM, "OC")]),
])

SECURITY = Core("security", "03", "CYBERSECURITY.",
                "Recon, traffic analysis and web exploitation, practised in the open on TryHackMe and "
                "Hack The Box.", [
    Ring("OFFENSIVE TOOLS", [T("Bash", "gnubash", "#4EAA25"), T("Nmap", "nmap"),
                             T("Wireshark", "wireshark", "#3DA0D8"), T("Metasploit", "metasploit", "#2596CD"),
                             T("Burp Suite", "burpsuite", "#FF6633")]),
    Ring("RANGES AND SYSTEMS", [T("TryHackMe", "tryhackme", "#E03A3A"), T("Hack The Box", "hackthebox", "#9FEF00"),
                                T("Kali Linux", "kalilinux", "#268BEE"), T("Debian", "debian", "#D7385A"),
                                T("Linux", "linux", "#FCC624"), T("Windows", "windows", "#2B9AF3")], cw=False),
], accent=ALERT, extra_art=probe_ring)


# ── 3. transmission log (quotes) ─────────────────────────────────────────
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
    H = 320
    n, per = len(QUOTES), 7.0
    total = n * per
    size = 30
    groups, counters = [], []
    for i, q in enumerate(QUOTES):
        lines = SANS_MED.wrap(q, size, 880)
        y0 = 172 - (len(lines) - 1) * 42 / 2
        d = "".join(SANS_MED.path(ln, size, 116, y0 + k * 42, track=-.4) for k, ln in enumerate(lines))
        first = " first" if i == 0 else ""
        groups.append(f'<path class="q{first}" style="animation-delay:{i * per:.1f}s" d="{d}"/>')
        counters.append(f'<path class="q c{first}" style="animation-delay:{i * per:.1f}s" '
                        f'd="{MONO_L.path(f"{i + 1:02d} / {n:02d}", 17, W - 60, 66, "end", .8)}"/>')
    a, b, c = .9 / total * 100, (per - .9) / total * 100, per / total * 100
    rnd = random.Random(5)
    bars = "".join(f'<rect class="wv" x="{60 + i * 7}" y="250" width="3" height="30" rx="1.5" '
                   f'style="animation-duration:{rnd.uniform(.6, 1.4):.2f}s;animation-delay:-{rnd.uniform(0, 1):.2f}s"/>'
                   for i in range(26))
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
                     "Seven short aphorisms that arrive one at a time. First: " + QUOTES[0], css)
            + space(H, 3, (W / 2, H / 2, 600), 50, grid=False)
            + label("TRANSMISSION LOG", 74, 66, 12, EMBER)
            + f'<circle class="blink" cx="62" cy="62" r="3.5" fill="{ALERT}"/>'
            + "".join(counters)
            + f'<path d="M60,86H{W - 60}" stroke="{SAND}" stroke-opacity=".1"/>'
            + f'<rect x="86" y="118" width="2" height="108" fill="{EMBER}" opacity=".8"/>'
            + "".join(groups) + bars
            + label("SIGNAL  LORDSCIENTIST / KUMASI", W - 60, 268, 11, ASH, "end")
            + f'<rect x="{W - 360}" y="280" width="300" height="1.5" fill="{SAND}" opacity=".15"/>'
            + f'<rect class="prog" x="{W - 360}" y="280" width="300" height="1.5" fill="{ARC}"/>'
            + brackets(28, 28, W - 56, H - 56, 20, SAND, .18)
            + space_close(H, 3) + "</svg>")


# ── 4. footer: hyperspace ────────────────────────────────────────────────
def build_footer() -> str:
    H = 300
    cx, cy = W / 2, 145
    rnd = random.Random(77)
    streaks = []
    for _ in range(150):
        a = rnd.uniform(0, 2 * math.pi)
        r0 = rnd.uniform(30, 90)
        r1 = r0 + rnd.uniform(300, 760)
        x0, y0 = cx + r0 * math.cos(a), cy + r0 * math.sin(a) * .5
        x1, y1 = cx + r1 * math.cos(a), cy + r1 * math.sin(a) * .5
        dur = rnd.uniform(1.4, 3.2)
        col = rnd.choice([SAND, SAND, SAND, AMBER, FLARE])
        streaks.append(f'<path d="M{x0:.0f},{y0:.0f}L{x1:.0f},{y1:.0f}" pathLength="1" stroke="{col}" '
                       f'stroke-width="{rnd.choice([.8, 1, 1.4])}" stroke-dasharray=".14 1" stroke-linecap="round" '
                       f'style="animation-duration:{dur:.2f}s;animation-delay:-{rnd.uniform(0, dur):.2f}s"/>')
    head = DISPLAY.path("TO INFINITY AND BEYOND.", 46, cx, 162, "middle", -1.4)
    css = """
.warp path{animation:warp linear infinite;stroke-dashoffset:.14}
@keyframes warp{0%{stroke-dashoffset:.14;opacity:0}15%{opacity:1}100%{stroke-dashoffset:-1;opacity:.2}}
"""
    return (svg_open(W, H, "To infinity and beyond.", "Stars streak outward as if jumping to hyperspace.", css)
            + space(H, 4, (cx, cy, 380), 40, grid=False)
            + f'<g class="warp">{"".join(streaks)}</g>'
            + f'<defs><radialGradient id="hole"><stop offset="0" stop-color="{OBSIDIAN}"/>'
              f'<stop offset=".6" stop-color="{OBSIDIAN}" stop-opacity=".85"/>'
              f'<stop offset="1" stop-color="{OBSIDIAN}" stop-opacity="0"/></radialGradient></defs>'
            + f'<ellipse cx="{cx}" cy="{cy + 22}" rx="460" ry="96" fill="url(#hole)"/>'
            + f'<path class="rise" style="--t:.3s" fill="{CREAM}" d="{head}"/>'
            + f'<g class="fade" style="--t:.8s">{label("END OF TRANSMISSION  //  LORDSCIENTIST", cx, 204, 11, ASH, "middle", 3)}</g>'
            + brackets(28, 28, W - 56, H - 56, 20, SAND, .18)
            + space_close(H, 4) + "</svg>")


# ── 5. divider ───────────────────────────────────────────────────────────
def build_divider() -> str:
    H = 28
    t = "".join(f"M{x},{14 - (5 if x % 100 == 0 else 2)}V{14 + (5 if x % 100 == 0 else 2)}"
                for x in range(0, W + 1, 20))
    css = f"""
.blip{{animation:blip 5s cubic-bezier(.6,0,.4,1) infinite}}
@keyframes blip{{from{{transform:translateX(-10px)}}to{{transform:translateX({W + 90}px)}}}}
"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" '
            f'aria-label="Divider"><style>{css}{REDUCED}</style>'
            f'<defs><linearGradient id="bl" x1="0" x2="1"><stop offset="0" stop-color="{AMBER}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{AMBER}"/></linearGradient></defs>'
            f'<path d="M0,14H{W}" stroke="{SAND}" stroke-opacity=".18"/>'
            f'<path d="{t}" stroke="{SAND}" stroke-opacity=".3"/>'
            f'<g class="blip"><rect x="-90" y="13" width="80" height="2" fill="url(#bl)"/>'
            f'<circle cx="-10" cy="14" r="3" fill="{AMBER}"/></g></svg>')


# ── 6. profile: the vibe and the curiosity matrix ───────────────────────
PROFILE_HEAD = ["A LITTLE BIT SCIENCE,", "A LITTLE BIT ART."]
PROFILE_PARAS = [
    "I like things that are a little bit science, a little bit art. Some days that’s a dashboard, some days "
    "it’s a voice assistant on Kali Linux, some days it’s a sketch, a history rabbit hole, or a novel I "
    "can’t put down.",
    "I read history to see how people were wrong at scale, philosophy to learn how to doubt well, and "
    "novels to practise being someone else for a while. Code is where all three get to argue.",
]
INTERESTS = [
    ("drawing", "Drawing", "where imagination meets machines"),
    ("writing", "Novel writing", "where philosophy gets a face, a voice and something to lose"),
    ("novel", "Novels, read and written", "because a story is an argument that learned to feel"),
    ("philosophy", "History & philosophy", "for the questions that outlive every framework"),
    ("ghana", "Tech for Ghana", "building tools that solve real problems at home"),
    ("community", "Community", "from Kumasi tech meetups to hackathons and late-night debugging"),
]


def build_profile() -> str:
    H = 744
    x0, colw = 60, 520
    # The headline already says the first sentence, so the panel starts after it.
    paras = [PROFILE_PARAS[0].split(". ", 1)[1], PROFILE_PARAS[1]]
    out, y = [], 150
    for i, ln in enumerate(PROFILE_HEAD):
        out.append(f'<path class="rise" style="--t:{.25 + i * .1:.2f}s" fill="{CREAM}" '
                   f'd="{DISPLAY.path(ln, 40, x0, y, track=-1.2)}"/>')
        y += 46
    y += 26
    k = 0
    for para in paras:
        for ln in SANS.wrap(para, 21, colw):
            out.append(f'<path class="rise" style="--t:{.5 + k * .04:.2f}s" fill="{ASH}" d="{SANS.path(ln, 21, x0, y)}"/>')
            y += 31
            k += 1
        y += 16
    readouts = [("BASE", "KUMASI, GHANA"), ("STUDY", "COMPUTER SCIENCE, KNUST"),
                ("MODE", "BUILDER / THINKER / FUTURE ENGINEER")]
    for i, (k_, v) in enumerate(readouts):
        yy = H - 140 + i * 34
        out.append(f'<g class="fade" style="--t:{1 + i * .1:.1f}s">{label(k_, x0, yy, 11, ASH)}{label(v, x0 + 84, yy, 11, ARC)}</g>')
    out.append(f'<path class="fade" style="--t:.9s" d="M{x0},{H - 172}H{x0 + colw}" stroke="{SAND}" stroke-opacity=".12"/>')
    # curiosity matrix
    mx, my, mw, mh, gap = 640, 146, 242, 178, 16
    out.append(f'<g class="fade" style="--t:.3s">{label("CURIOSITY MATRIX", mx, 128, 11, EMBER, track=3)}'
               f'{label(f"{len(INTERESTS):02d} SIGNALS", mx + 2 * mw + gap, 128, 11, ASH, "end")}</g>')
    period = 2.2 * len(INTERESTS)
    for i, (key, title, desc) in enumerate(INTERESTS):
        cx_, cy_ = mx + (i % 2) * (mw + gap), my + (i // 2) * (mh + gap)
        desc_lines = SANS.wrap(desc, 17, mw - 36)
        tsize = 20
        while BOLD.width(title, tsize) > mw - 36:   # long titles shrink to stay inside the card
            tsize -= .5
        body = (glass_card(cx_, cy_, mw, mh, 14)
                + f'<rect class="scan" style="animation-delay:{i * 2.2 + 1.5:.1f}s" x="{cx_}" y="{cy_}" width="{mw}" '
                f'height="{mh}" rx="14" fill="none" stroke="{ARC}" stroke-width="1.6"/>'
                + line_icon(key, cx_ + 20, cy_ + 20, 24)
                + f'<path fill="{CREAM}" d="{BOLD.path(title, tsize, cx_ + 20, cy_ + 76)}"/>'
                + "".join(f'<path fill="{ASH}" d="{SANS.path(ln, 17, cx_ + 20, cy_ + 102 + j * 22)}"/>'
                          for j, ln in enumerate(desc_lines)))
        out.append(f'<g class="rise" style="--t:{.4 + i * .08:.2f}s">{body}</g>')
    css = f"""
.scan{{opacity:0;animation:scanmod {period:.1f}s ease-in-out infinite both}}
@keyframes scanmod{{0%{{opacity:0}}5%{{opacity:.9}}14%{{opacity:.9}}20%,100%{{opacity:0}}}}
"""
    return (svg_open(W, H, "Profile: a little bit science, a little bit art",
                     " ".join(PROFILE_PARAS) + " Curiosities: " + "; ".join(f"{t}, {d}" for _, t, d in INTERESTS) + ".",
                     css)
            + space(H, 21, (900, 380, 520), 70)
            + chrome(H, "PROFILE", "SUBJECT  ROLAND QUARSHIE")
            + "".join(out)
            + space_close(H, 21) + "</svg>")


# ── 7. open queries ─────────────────────────────────────────────────────
QUESTIONS = [
    "When a machine learns to lie convincingly, did we teach it deception, or did it simply find it?",
    "If a language is how people think, what changes when software finally speaks it back to them?",
    "What do we owe the minds we build, and what do they owe the ones who built them?",
]


def build_queries() -> str:
    H = 460
    size, lh = 24, 34
    rows, clips, y, t = [], [], 150, .5
    cursor_at = (0.0, 0.0, 0.0)
    for i, q in enumerate(QUESTIONS):
        lines = SANS_MED.wrap(q, size, 900)
        rows.append(f'<g class="fade" style="--t:{t - .2:.2f}s">{label(f"Q.{i + 1:02d}", 60, y, 12, EMBER)}</g>')
        for j, ln in enumerate(lines):
            yy = y + j * lh
            wln = SANS_MED.width(ln, size, -.2)
            dur = max(.4, len(ln) * .018)
            cid = f"ty{i}{j}"
            clips.append(f'<clipPath id="{cid}"><rect x="150" y="{yy - 28}" width="0" height="40">'
                         f'<animate attributeName="width" from="0" to="{wln + 6:.0f}" dur="{dur:.2f}s" '
                         f'begin="{t:.2f}s" fill="freeze"/></rect></clipPath>')
            rows.append(f'<path clip-path="url(#{cid})" fill="{CREAM}" d="{SANS_MED.path(ln, size, 150, yy, track=-.2)}"/>')
            cursor_at = (150 + wln + 8, yy, t + dur)
            t += dur
        y += lh * len(lines) + 46
        if i < len(QUESTIONS) - 1:
            rows.append(f'<path class="fade" style="--t:.4s" d="M60,{y - 40}H{W - 60}" stroke="{SAND}" '
                        f'stroke-opacity=".1" stroke-dasharray="3 6"/>')
        t += .35
    cx_, cy_, ct = cursor_at
    cursor = (f'<rect class="blink" x="{cx_:.0f}" y="{cy_ - 22:.0f}" width="12" height="26" fill="{AMBER}" '
              f'opacity="0"><set attributeName="opacity" to="1" begin="{ct:.2f}s"/></rect>')
    return (svg_open(W, H, "Open queries: questions I'm sitting with", " ".join(QUESTIONS), "")
            + space(H, 22, (W / 2, H / 2, 600), 50, grid=False)
            + f"<defs>{''.join(clips)}</defs>"
            + chrome(H, "OPEN QUERIES", "STATUS  UNRESOLVED", ALERT)
            + "".join(rows) + cursor
            + space_close(H, 22) + "</svg>")


# ── 8. link buttons ─────────────────────────────────────────────────────
def build_button(text: str, glow: str = EMBER) -> str:
    """A glass pill: frosted ember light behind a milky pane, with a sheen that sweeps across."""
    bw, bh = 340, 64
    r = bh / 2 - 1
    tw = MONO_L.width(text, 17, 1.4)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{bw}" height="{bh}" viewBox="0 0 {bw} {bh}" role="img" '
            f'aria-label="{html.escape(text)}"><style>.sh{{animation:sh 4.5s ease-in-out 1s infinite both}}'
            f'@keyframes sh{{0%{{transform:translateX(-140px)}}40%,100%{{transform:translateX({bw + 140}px)}}}}{REDUCED}</style>'
            f'<defs>{glass_defs()}<clipPath id="pill"><rect x="1" y="1" width="{bw - 2}" height="{bh - 2}" rx="{r}"/></clipPath>'
            f'<radialGradient id="ember" cx=".5" cy="1.1" r=".75"><stop offset="0" stop-color="{glow}" stop-opacity=".5"/>'
            f'<stop offset=".55" stop-color="{glow}" stop-opacity=".12"/><stop offset="1" stop-color="{glow}" stop-opacity="0"/></radialGradient>'
            f'<linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
            f'<stop offset=".5" stop-color="#fff" stop-opacity=".16"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>'
            f'</linearGradient></defs>'
            f'<g clip-path="url(#pill)"><rect width="{bw}" height="{bh}" fill="{BLACK}" fill-opacity=".9"/>'
            f'<rect width="{bw}" height="{bh}" fill="url(#ember)"/><rect width="{bw}" height="{bh}" fill="url(#gf)"/>'
            f'<g class="sh"><rect x="-110" y="0" width="90" height="{bh}" fill="url(#g)" transform="skewX(-20)"/></g></g>'
            f'<rect x="1" y="1" width="{bw - 2}" height="{bh - 2}" rx="{r}" fill="none" stroke="url(#ge)" stroke-width="1.2"/>'
            f'<path d="M{r},{1.8}H{bw - r}" stroke="url(#gh)" stroke-width="1.2"/>'
            f'<path fill="{CREAM}" d="{MONO_L.path(text, 17, (bw - tw) / 2, bh / 2 + 6, track=1.4)}"/></svg>')


# ── README ───────────────────────────────────────────────────────────────
REPO_RAW = "https://raw.githubusercontent.com/LordScientist/LordScientist/output"
MAIN_RAW = "https://raw.githubusercontent.com/LordScientist/LordScientist/main"
PHONE_MEDIA = "(max-width: 600px)"


def picture(desktop: str, phone_src: str | None, alt: str, width: str = "100%") -> str:
    """An image that swaps to its phone layout on narrow screens."""
    img = f'<img src="{desktop}" width="{width}" alt="{alt}">'
    if not phone_src:
        return img
    return f'<picture><source media="{PHONE_MEDIA}" srcset="{phone_src}">{img}</picture>'


def build_readme(a: dict[str, str]) -> str:
    def img(key, alt):
        ph = a.get(f"{key}-phone")
        return picture(f"assets/{a[key]}", f"{MAIN_RAW}/assets/{ph}" if ph else None, alt)

    def tools(core):
        return "\n".join(f"- **{r.title.capitalize()}**: " + ", ".join(t.name for t in r.tools) for r in core.rings)

    plain = "\n\n".join([
        "**Profile**\n\n" + "\n\n".join(PROFILE_PARAS).replace("’", "'"),
        "**Curiosities**\n\n" + "\n".join(f"- **{t}**, {d}" for _, t, d in INTERESTS),
        "**Core 01, Software**\n\n" + tools(SOFTWARE)
        + "\n- **Practices**: data structures & algorithms, OOP, unit testing, technical writing, research",
        "**Core 02, Artificial intelligence**\n\n" + tools(AI),
        "**Core 03, Cybersecurity**\n\n" + tools(SECURITY),
        "**Open queries**\n\n" + "\n".join(f"- {q}" for q in QUESTIONS),
        "**Transmission log**\n\n" + "\n\n".join(f"> *{q}*" for q in QUOTES).replace("’", "'"),
    ])
    return f"""<div align="center">

{img("hero", "LordScientist. I engineer resilient software. Roland Quarshie, computer science at KNUST in Kumasi, Ghana, building across software, AI and security.")}
{img("divider", "")}
{img("profile", "Profile: a little bit science, a little bit art. Curiosity matrix: drawing, novel writing, novels, history and philosophy, tech for Ghana, community.")}
{img("core-software", "Core 01, Software: TypeScript, Python, React, Next.js, Docker, Git and 35 more tools in orbit; each one in turn comes into focus at the centre.")}
{img("core-ai", "Core 02, Artificial intelligence: PyTorch, Hugging Face, LangChain, Claude and 26 more tools in orbit; each one in turn comes into focus at the centre.")}
{img("core-security", "Core 03, Cybersecurity: Nmap, Wireshark, Metasploit, Burp Suite, Kali and 6 more tools in orbit; each one in turn comes into focus at the centre.")}
{img("queries", "Open queries: three questions I am sitting with.")}
{img("quotes", "Transmission log: seven aphorisms that arrive one at a time.")}
{picture(f"{REPO_RAW}/telemetry-reactor.svg", f"{REPO_RAW}/telemetry-reactor-phone.svg", "Contribution telemetry: a year of weekly activity as a radial spectrum, with streaks and peak day.")}
{picture(f"{REPO_RAW}/telemetry-skyline.svg", f"{REPO_RAW}/telemetry-skyline-phone.svg", "Commit skyline: the last year of contributions as an isometric city.")}
{img("footer", "To infinity and beyond. End of transmission.")}

<a href="https://portfolio.lordscientist.work"><img src="assets/{a['button-portfolio']}" width="240" alt="View portfolio"></a>&nbsp;&nbsp;<a href="https://www.linkedin.com/in/roland-quarshie"><img src="assets/{a['button-linkedin']}" width="240" alt="LinkedIn"></a>

</div>

<details>
<summary><sub>Plain-text version</sub></summary>
<br>

{plain}

</details>

<!--
  Generated by scripts/build_assets.py: edit that file, then run  python3 scripts/build_assets.py
  Panels marked -phone are 480px layouts swapped in on narrow screens (scripts/build_phone.py).
  The telemetry panels are rebuilt hourly by .github/workflows/telemetry.yml.
-->
"""


def main() -> None:
    OUT.mkdir(exist_ok=True)
    panels = {
        "hero": build_hero(),
        "divider": build_divider(),
        "profile": build_profile(),
        "core-software": build_core(SOFTWARE),
        "core-ai": build_core(AI),
        "core-security": build_core(SECURITY),
        "queries": build_queries(),
        "quotes": build_quotes(),
        "footer": build_footer(),
        "button-portfolio": build_button("VIEW PORTFOLIO ↗"),
        "button-linkedin": build_button("LINKEDIN ↗", ARC_DEEP),
    }
    import build_phone
    panels.update(build_phone.build_all(sys.modules[__name__]))
    names = {}
    for key, svg in panels.items():
        names[key] = write_hashed(OUT, key, svg)
        print(f"{names[key]:32} {len(svg) / 1024:7.1f} KB")
    for legacy in ("hero", "divider", "core-software", "core-ai", "core-security", "quotes", "footer"):
        (OUT / f"{legacy}.svg").unlink(missing_ok=True)
    (ROOT / "README.md").write_text(build_readme(names), encoding="utf-8")
    print("README.md updated")


if __name__ == "__main__":
    main()
