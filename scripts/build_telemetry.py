#!/usr/bin/env python3
"""Build the contribution telemetry panels from live GitHub data.

  telemetry-reactor.svg   a year of weekly activity as a radial spectrum,
                          with streaks, active days and the peak day
  telemetry-skyline.svg   the same year as an isometric city: one tower per day

Run by .github/workflows/telemetry.yml every six hours, which publishes the
files to the `output` branch. Locally:

  GITHUB_TOKEN=$(gh auth token) python3 scripts/build_telemetry.py --out /tmp/t
  python3 scripts/build_telemetry.py --data calendar.json --out /tmp/t
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import urllib.request

from hud import *  # noqa: F401,F403  palette, fonts and drawing helpers

QUERY = """query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
  totalContributions weeks { contributionDays { date contributionCount weekday } } } } } }"""


def fetch(login: str, token: str) -> dict:
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-telemetry",
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if "errors" in body:
        raise SystemExit(f"GraphQL error: {body['errors']}")
    return body


# ── numbers ──────────────────────────────────────────────────────────────
class Stats:
    def __init__(self, body: dict):
        cal = body["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        self.total = cal["totalContributions"]
        self.weeks = [[(d["date"], d["contributionCount"], d["weekday"]) for d in w["contributionDays"]]
                      for w in cal["weeks"]]
        self.days = [d for w in self.weeks for d in w]
        counts = [c for _, c, _ in self.days]
        self.max_day = max(counts) or 1
        self.week_totals = [sum(c for _, c, _ in w) for w in self.weeks]
        self.max_week = max(self.week_totals) or 1
        self.active = sum(1 for c in counts if c)
        peak = max(self.days, key=lambda d: d[1])
        self.peak_date, self.peak_count = peak[0], peak[1]
        self.last_date = self.days[-1][0]
        # streaks; today may still be empty without breaking the current one
        best = run = 0
        for c in counts:
            run = run + 1 if c else 0
            best = max(best, run)
        self.longest = best
        cur, seq = 0, counts[:-1] if counts and counts[-1] == 0 else counts
        for c in reversed(seq):
            if not c:
                break
            cur += 1
        self.current = cur
        by_wd = [0] * 7
        for _, c, wd in self.days:
            by_wd[wd] += c
        self.best_weekday = ["SUNDAY", "MONDAY", "TUESDAY", "WEDNESDAY", "THURSDAY", "FRIDAY",
                             "SATURDAY"][by_wd.index(max(by_wd))]
        self.last30 = counts[-30:]


def heat(f: float) -> str:
    """0..1 → ash, ember, amber, flare."""
    stops = [(0, (0x5A, 0x3A, 0x1A)), (.35, (0xD9, 0x77, 0x06)), (.75, (0xFB, 0xBF, 0x24)), (1, (0xFF, 0xF3, 0xD6))]
    f = max(0.0, min(1.0, f))
    for (f0, c0), (f1, c1) in zip(stops, stops[1:]):
        if f <= f1:
            t = (f - f0) / (f1 - f0)
            return "#" + "".join(f"{round(a + (b - a) * t):02X}" for a, b in zip(c0, c1))
    return FLARE


def shade(hexcol: str, k: float) -> str:
    r, g, b = (int(hexcol[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(v * k):02X}" for v in (r, g, b))


def counter(n: int, size: float, x: float, y: float, anchor: str, start: float, cls: str = "") -> str:
    """A number that counts up through a few frames, then holds."""
    steps = [0, .18, .42, .66, .84, .95, 1]
    frames = []
    for i, f in enumerate(steps):
        last = i == len(steps) - 1
        anim = (f"keep .1s linear {start + i * .12:.2f}s both" if last
                else f"frame .12s linear {start + i * .12:.2f}s forwards")
        frames.append(f'<path style="opacity:0;animation:{anim}" d="{DISPLAY.path(f"{round(n * f):,}", size, x, y, anchor, -1)}"/>')
    return f'<g class="{cls}" fill="{CREAM}">{"".join(frames)}</g>'


COUNTER_CSS = """
@keyframes frame{0%,99%{opacity:1}100%{opacity:0}}
@keyframes keep{0%,100%{opacity:1}}
"""


def nice_date(iso: str) -> str:
    return dt.date.fromisoformat(iso).strftime("%d %b %Y").upper()


# ── reactor ──────────────────────────────────────────────────────────────
def build_reactor(s: Stats) -> str:
    H = 620
    cx, cy = 330, 344
    r0, span = 98, 118
    n = len(s.weeks)
    step = 360 / n
    bars, months, seen = [], [], set()
    for i, (wk, tot) in enumerate(zip(s.weeks, s.week_totals)):
        a = -90 + (i + .5) * step
        f = math.sqrt(tot / s.max_week) if tot else 0
        ln = 4 + f * span
        ar = math.radians(a)
        x1, y1 = cx + r0 * math.cos(ar), cy + r0 * math.sin(ar)
        x2, y2 = cx + (r0 + ln) * math.cos(ar), cy + (r0 + ln) * math.sin(ar)
        col = heat(f) if tot else SAND
        op = 1 if tot else .16
        bars.append(f'<path class="draw" pathLength="1" style="--t:{.4 + i * .025:.3f}s;--d:.6s" '
                    f'd="M{x1:.1f},{y1:.1f}L{x2:.1f},{y2:.1f}" stroke="{col}" stroke-opacity="{op}" '
                    f'stroke-width="6" stroke-linecap="round"/>')
        m = wk[0][0][:7]
        if m not in seen and i > 0:
            seen.add(m)
            lab = dt.date.fromisoformat(wk[0][0]).strftime("%b").upper()
            rr = r0 + span + 26
            lx, ly = cx + rr * math.cos(ar), cy + rr * math.sin(ar)
            months.append(f'<path fill="{SAND}" d="{MONO.path(lab, 12.5, lx, ly + 4.5, "middle", 1)}"/>')
        elif i == 0:
            seen.add(m)
    # current week marker
    a_now = math.radians(-90 + (n - .5) * step)
    now_x, now_y = cx + (r0 - 14) * math.cos(a_now), cy + (r0 - 14) * math.sin(a_now)

    def pt(r, a):
        return f"{cx + r * math.cos(math.radians(a)):.1f},{cy + r * math.sin(math.radians(a)):.1f}"
    sweep = spinner(cx, cy, 9, f'<path d="M{pt(r0, 0)}L{pt(r0 + span + 10, 0)}A{r0 + span + 10},{r0 + span + 10} 0 0 0 '
                               f'{pt(r0 + span + 10, -28)}L{pt(r0, -28)}A{r0},{r0} 0 0 1 {pt(r0, 0)}Z" fill="url(#sw)"/>')

    # readouts on the right
    x0 = 680
    cells = [
        (s.current, "DAYS", "CURRENT STREAK"),
        (s.longest, "DAYS", "LONGEST STREAK"),
        (s.active, f"/ {len(s.days)}", "ACTIVE DAYS"),
        (s.peak_count, "IN A DAY", f"PEAK  {nice_date(s.peak_date)}"),
    ]
    ro = []
    for i, (val, unit, name) in enumerate(cells):
        x = x0 + (i % 2) * 240
        y = 168 + (i // 2) * 116
        vw = DISPLAY.width(f"{val:,}", 44, -1)
        ro.append(f'<g class="rise" style="--t:{1.2 + i * .1:.1f}s">{label(name, x, y, 11, ASH)}'
                  f'{counter(val, 44, x, y + 52, "start", 1.3 + i * .1)}'
                  f'{label(unit, x + vw + 10, y + 52, 11, SAND)}</g>')
    # last 30 days oscilloscope
    gx, gy, gw, gh = x0, 470, 460, 80
    vmax = max(s.last30) or 1
    pts = [(gx + i * gw / (len(s.last30) - 1), gy + gh - math.sqrt(v / vmax) * gh) for i, v in enumerate(s.last30)]
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = line + f" L{gx + gw},{gy + gh} L{gx},{gy + gh} Z"
    grid = "".join(f'<path d="M{gx},{gy + k * gh / 4:.0f}H{gx + gw}"/>' for k in range(5))
    scope = (f'<g class="fade" style="--t:1.6s">{label("LAST 30 DAYS", gx, gy - 18, 11, ASH)}'
             f'{label(f"BEST WEEKDAY  {s.best_weekday}", gx + gw, gy - 18, 11, ASH, "end")}'
             f'<g stroke="{SAND}" stroke-opacity=".07">{grid}</g>'
             f'<path d="{area}" fill="url(#area)"/></g>'
             f'<path class="draw" pathLength="1" style="--t:1.7s;--d:1.6s" d="{line}" fill="none" stroke="{ARC}" '
             f'stroke-width="1.8" stroke-linejoin="round"/>'
             f'<g class="fade" style="--t:3.2s"><circle r="9" fill="{ARC}" opacity=".25"/><circle r="3.5" fill="#E0F2FE"/>'
             f'<animateMotion path="{line}" dur="6s" begin="3.2s" repeatCount="indefinite"/></g>')

    css = COUNTER_CSS
    return (svg_open(W, H, "Contribution telemetry",
                     f"{s.total:,} contributions in the last year. Current streak {s.current} days, longest "
                     f"{s.longest} days, {s.active} active days, peak {s.peak_count} on {s.peak_date}.", css)
            + space(H, 31, (cx, cy, 420), 80)
            + f"""<defs><linearGradient id="sw" x1="1" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{ARC}" stop-opacity=".26"/>
<stop offset="1" stop-color="{ARC}" stop-opacity="0"/></linearGradient>
<linearGradient id="area" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{ARC}" stop-opacity=".26"/>
<stop offset="1" stop-color="{ARC}" stop-opacity="0"/></linearGradient></defs>"""
            + chrome(H, "TELEMETRY", "SYNCED  " + dt.datetime.now(dt.timezone.utc).strftime("%d %b %H:%M UTC").upper())
            + f'<g class="fade" style="--t:.3s">{spinner(cx, cy, 80, ticks(cx, cy, r0 - 8, 106, 8, 3, 7, SAND, .35))}</g>'
            + f'<g class="fade" style="--t:2s">{sweep}</g>'
            + f'<circle class="fade" style="--t:1.2s" cx="{cx}" cy="{cy}" r="{r0 + span + 12}" fill="none" stroke="{SAND}" '
              f'stroke-opacity=".14" stroke-dasharray="1 5"/>'
            + "".join(bars) + f'<g class="fade" style="--t:1.4s">{"".join(months)}</g>'
            + f'<circle cx="{cx}" cy="{cy}" r="82" fill="{PANEL}" stroke="{EMBER}" stroke-opacity=".7" stroke-width="1.5"/>'
            + counter(s.total, 40, cx, cy + 12, "middle", .5)
            + label("CONTRIBUTIONS", cx, cy + 38, 9, SAND, "middle", 2)
            + label("LAST 12 MONTHS", cx, cy - 30, 9, ARC, "middle", 2)
            + f'<circle class="blink" cx="{now_x:.1f}" cy="{now_y:.1f}" r="3.5" fill="{FLARE}"/>'
            + f'<path class="rise" style="--t:.9s" fill="{CREAM}" d="{DISPLAY.path("SIGNAL STRENGTH.", 34, x0, 128, track=-1)}"/>'
            + "".join(ro) + scope
            + space_close(H, 31) + "</svg>")


# ── skyline ──────────────────────────────────────────────────────────────
def build_skyline(s: Stats) -> str:
    H = 600
    u = (12.2, 3.9)     # one week: right and a little down
    v = (-10.0, 6.0)    # one weekday: left and down, into the foreground
    tower_max = 170
    n = len(s.weeks)
    foot_w = n * u[0] - 7 * v[0]
    ox = (W - foot_w) / 2 + 7 * -v[0] + 20
    oy = 236

    def P(w, d, h=0.0):
        return (ox + w * u[0] + d * v[0], oy + w * u[1] + d * v[1] - h)

    def poly(pts):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)

    cells = []
    for w, week in enumerate(s.weeks):
        for date, c, wd in week:
            cells.append((w, wd, date, c))
    cells.sort(key=lambda t: (t[0] * u[1] + t[1] * v[1], t[0]))
    tiles, towers = [], []
    peak_top = None
    for w, d, date, c in cells:
        A, B, C, D = P(w, d), P(w + 1, d), P(w + 1, d + 1), P(w, d + 1)
        if not c:
            tiles.append(f'<polygon points="{poly([A, B, C, D])}"/>')
            continue
        f = math.sqrt(c / s.max_day)
        h = 6 + f * tower_max
        top = heat(f)
        At, Bt, Ct, Dt = (P(*q, h) for q in [(w, d), (w + 1, d), (w + 1, d + 1), (w, d + 1)])
        faces = [([A, B, C, D], [At, Bt, Ct, Dt], top),
                 ([D, C, C, D], [D, C, Ct, Dt], shade(top, .62)),
                 ([B, C, C, B], [B, C, Ct, Bt], shade(top, .42))]
        begin = .6 + w * .035
        g = []
        for flat, tall, col in faces:
            g.append(f'<polygon points="{poly(tall)}" fill="{col}"><animate attributeName="points" '
                     f'from="{poly(flat)}" to="{poly(tall)}" dur=".9s" begin="{begin:.2f}s" fill="freeze" '
                     f'calcMode="spline" keyTimes="0;1" keySplines=".2 .7 .2 1"/></polygon>')
        towers.append("".join(g))
        if date == s.peak_date:
            peak_top = ((At[0] + Ct[0]) / 2, (At[1] + Ct[1]) / 2)

    # front-edge month labels and a scanning plane along the weeks
    months, seen = [], set()
    for w, week in enumerate(s.weeks):
        m = week[0][0][:7]
        if m in seen:
            continue
        seen.add(m)
        if w == 0:
            continue
        x, y = P(w, 7.6)
        months.append(f'<path fill="{ASH}" d="{MONO.path(dt.date.fromisoformat(week[0][0]).strftime("%b").upper(), 12.5, x, y + 15, "middle", 1)}"/>')
    s0, s1 = P(0, 0), P(0, 7)
    e0 = P(n, 0)
    scan = (f'<g class="fade" style="--t:3s"><g><animateTransform attributeName="transform" type="translate" '
            f'values="0 0;{e0[0] - s0[0]:.1f} {e0[1] - s0[1]:.1f}" dur="7s" begin="3s" repeatCount="indefinite"/>'
            f'<path d="M{s0[0]:.1f},{s0[1]:.1f}L{s1[0]:.1f},{s1[1]:.1f}" stroke="{ARC}" stroke-width="2" stroke-linecap="round"/>'
            f'<path d="M{s0[0]:.1f},{s0[1]:.1f}L{s1[0]:.1f},{s1[1]:.1f}L{s1[0]:.1f},{s1[1] - 60:.1f}L{s0[0]:.1f},{s0[1] - 60:.1f}Z" fill="url(#plane)"/>'
            f'</g></g>')
    beacon = ""
    if peak_top:
        bx, by = peak_top
        beacon = (f'<g class="fade" style="--t:2.6s"><path d="M{bx:.1f},{by:.1f}V{by - 90:.1f}" stroke="url(#beam)" stroke-width="2"/>'
                  f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="5" fill="{FLARE}"><animate attributeName="r" values="4;8;4" dur="2s" repeatCount="indefinite"/></circle>'
                  f'{label(f"PEAK  {s.peak_count}", bx + 10, by - 78, 11, AMBER)}{label(nice_date(s.peak_date), bx + 10, by - 62, 10, ASH)}</g>')
    first, last = nice_date(s.days[0][0]), nice_date(s.last_date)
    lx = W - 60 - 44 - 5 * 18
    legend = "".join(f'<rect x="{lx + k * 18}" y="{H - 74}" width="12" height="12" rx="2" fill="{heat(f) if f else SAND}" '
                     f'fill-opacity="{1 if f else .2}"/>' for k, f in enumerate([0, .25, .5, .75, 1]))
    return (svg_open(W, H, "Commit skyline",
                     f"The last year of GitHub contributions as an isometric city, {s.total:,} in total, "
                     f"from {first} to {last}. Each tower is one day.", "")
            + space(H, 32, (W / 2, 380, 560), 70)
            + f"""<defs><linearGradient id="plane" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{ARC}" stop-opacity=".24"/>
<stop offset="1" stop-color="{ARC}" stop-opacity="0"/></linearGradient>
<linearGradient id="beam" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="{FLARE}"/><stop offset="1" stop-color="{AMBER}" stop-opacity="0"/></linearGradient></defs>"""
            + chrome(H, "TELEMETRY", f"{s.total:,} CONTRIBUTIONS  /  12 MONTHS")
            + f'<path class="rise" style="--t:.2s" fill="{CREAM}" d="{DISPLAY.path("COMMIT SKYLINE.", 34, 60, 132, track=-1)}"/>'
            + f'<path class="rise" style="--t:.3s" fill="{ASH}" d="{SANS.path("One tower per day. The taller it stands, the more I shipped.", 18, 60, 164)}"/>'
            + f'<g class="fade" style="--t:.3s" fill="{SAND}" fill-opacity=".07" stroke="{SAND}" stroke-opacity=".10" stroke-width=".6">{"".join(tiles)}</g>'
            + scan
            + "".join(towers)
            + beacon
            + f'<g class="fade" style="--t:1.5s">{"".join(months)}</g>'
            + f'<g class="fade" style="--t:1.8s">{label(f"{first}  →  {last}", 60, H - 64, 11, ASH)}'
              f'{label("LESS", lx - 10, H - 64, 10, ASH, "end")}{legend}'
              f'{label("MORE", W - 60, H - 64, 10, ASH, "end")}</g>'
            + space_close(H, 32) + "</svg>")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist")
    ap.add_argument("--data", help="read the GraphQL response from a file instead of the API")
    ap.add_argument("--login", default=os.environ.get("GH_LOGIN", "LordScientist"))
    args = ap.parse_args()
    if args.data:
        body = json.loads(Path(args.data).read_text())
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("Set GITHUB_TOKEN, or pass --data")
        body = fetch(args.login, token)
    s = Stats(body)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, svg in {"telemetry-reactor.svg": build_reactor(s), "telemetry-skyline.svg": build_skyline(s)}.items():
        (out / name).write_text(svg, encoding="utf-8")
        print(f"{name:24} {len(svg) / 1024:7.1f} KB")


if __name__ == "__main__":
    main()
