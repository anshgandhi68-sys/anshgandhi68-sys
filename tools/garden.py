#!/usr/bin/env python3
"""Generates the animated 'Sunset Garden' SVG assets for the GitHub profile.

Every asset is pure SVG + CSS keyframes / SMIL, so it animates inside a
GitHub README <img> (no JS, no external fonts or images).
"""
import math
import re
import random
import sys
from pathlib import Path

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "assets")
OUT.mkdir(parents=True, exist_ok=True)

SERIF = "'Playfair Display','Didot','Bodoni 72','Iowan Old Style',Georgia,'Times New Roman',serif"
SANS = "'Avenir Next','Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"

# Palette lifted from the reference photo
LAV = ["#7d5cb5", "#8e6bbf", "#9f7fd0", "#b39ae0", "#6c4fa3"]
YAR = ["#f2d34a", "#e9c53c", "#f7e27a", "#dcb52e"]
GRASS_GOLD = ["#e9cf94", "#dcc07c", "#cfb46c", "#f1dcaa", "#c4a75e"]
GRASS_GREEN = ["#86a650", "#6f9442", "#9bb85e", "#5e8638", "#7a9c48"]


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


SWAY_CSS = """
.s1{animation:sw1 3.6s ease-in-out infinite alternate}
.s2{animation:sw2 4.4s ease-in-out infinite alternate}
.s3{animation:sw3 5.2s ease-in-out infinite alternate}
@keyframes sw1{0%{transform:rotate(-2deg)}100%{transform:rotate(3deg)}}
@keyframes sw2{0%{transform:rotate(-3.5deg)}100%{transform:rotate(5deg)}}
@keyframes sw3{0%{transform:rotate(-5deg)}100%{transform:rotate(7.5deg)}}
"""


def sway_group(inner, x, y, cls, delay):
    return (f'<g class="{cls}" style="transform-origin:{f(x)}px {f(y)}px;'
            f'animation-delay:{delay:.2f}s">{inner}</g>')


def wind_delay(x, width, rnd, period=4.4):
    # phase grows with x so a gust visibly rolls across the meadow left->right
    return -((1 - x / width) * period * 1.6) - rnd.uniform(0, 0.6)


# ---------------------------------------------------------------- plants
def blade(rnd, x, y, h, color, w=None):
    w = w or rnd.uniform(0.9, 2.2)
    dx = rnd.uniform(-0.35, 0.35) * h
    return (f'<path d="M{f(x-w)} {f(y)}Q{f(x+dx*.35)} {f(y-h*.55)} {f(x+dx)} {f(y-h)}'
            f'Q{f(x+dx*.35+w*.6)} {f(y-h*.55)} {f(x+w)} {f(y)}Z" fill="{color}"/>')


def clump(rnd, x, y, scale, palette, n=None):
    n = n or rnd.randint(3, 6)
    parts = []
    for _ in range(n):
        h = rnd.uniform(28, 70) * scale
        parts.append(blade(rnd, x + rnd.uniform(-6, 6) * scale, y, h, rnd.choice(palette),
                           rnd.uniform(0.8, 1.9) * scale))
    return "".join(parts)


def stem(x, y, tx, ty, color="#6b8a3c", sw=1.4):
    cx = (x + tx) / 2 + (tx - x) * 0.2
    return (f'<path d="M{f(x)} {f(y)}Q{f(cx)} {f((y+ty)/2)} {f(tx)} {f(ty)}" '
            f'stroke="{color}" stroke-width="{f(sw)}" fill="none" stroke-linecap="round"/>')


def lavender(rnd, x, y, scale):
    h = rnd.uniform(70, 130) * scale
    tx = x + rnd.uniform(-8, 8) * scale
    ty = y - h
    parts = [stem(x, y, tx, ty, "#5f7d3a", 1.3 * scale)]
    spike = h * rnd.uniform(0.3, 0.42)
    n = int(9 + 6 * scale)
    for i in range(n):
        t = i / (n - 1)
        px = tx + (x - tx) * (spike / h) * t * 0.5 + (1 if i % 2 else -1) * 1.6 * scale * (1 - t * .5)
        py = ty + spike * t
        r = (1.6 + 1.6 * t) * scale
        parts.append(f'<ellipse cx="{f(px)}" cy="{f(py)}" rx="{f(r)}" ry="{f(r*1.35)}" '
                     f'fill="{rnd.choice(LAV)}"/>')
    return "".join(parts), h


def yarrow(rnd, x, y, scale):
    h = rnd.uniform(60, 110) * scale
    tx = x + rnd.uniform(-10, 10) * scale
    ty = y - h
    parts = [stem(x, y, tx, ty, "#6b8a3c", 1.4 * scale)]
    rad = rnd.uniform(9, 14) * scale
    for _ in range(int(14 + 6 * scale)):
        a = rnd.uniform(0, math.tau)
        d = math.sqrt(rnd.random()) * rad
        px, py = tx + math.cos(a) * d, ty + math.sin(a) * d * 0.45
        parts.append(f'<circle cx="{f(px)}" cy="{f(py)}" r="{f(rnd.uniform(1.3, 2.4)*scale)}" '
                     f'fill="{rnd.choice(YAR)}"/>')
    return "".join(parts), h


def daisy(rnd, x, y, scale, petal="#fbf7ef", core="#f2c23a"):
    h = rnd.uniform(40, 85) * scale
    tx = x + rnd.uniform(-8, 8) * scale
    ty = y - h
    parts = [stem(x, y, tx, ty, "#6b8a3c", 1.2 * scale)]
    r = rnd.uniform(4, 6.5) * scale
    rot = rnd.uniform(0, 40)
    for k in range(8):
        a = rot + k * 45
        parts.append(f'<ellipse cx="{f(tx)}" cy="{f(ty-r*.55)}" rx="{f(r*.28)}" ry="{f(r*.62)}" '
                     f'fill="{petal}" transform="rotate({f(a)} {f(tx)} {f(ty)})"/>')
    parts.append(f'<circle cx="{f(tx)}" cy="{f(ty)}" r="{f(r*.32)}" fill="{core}"/>')
    return "".join(parts), h


def seedhead(rnd, x, y, scale):
    h = rnd.uniform(110, 175) * scale
    tx = x + rnd.uniform(-22, 22) * scale
    ty = y - h
    parts = [stem(x, y, tx, ty, "#cdb27a", 1.1 * scale)]
    for i in range(7):
        t = i / 6
        px = tx + (1 if i % 2 else -1) * 2.5 * scale
        py = ty + 22 * scale * t
        parts.append(f'<ellipse cx="{f(px)}" cy="{f(py)}" rx="{f(1.3*scale)}" ry="{f(4*scale)}" '
                     f'fill="#ead6a2" transform="rotate({f((1 if i % 2 else -1)*25)} {f(px)} {f(py)})"/>')
    return "".join(parts), h


def meadow(rnd, x0, x1, y0, y1, width, density=1.0, flowers=True, palette_mix=0.55,
           max_scale=1.6, min_scale=0.45):
    """Return SVG for a depth-sorted, wind-swept meadow band."""
    items = []
    count = int((x1 - x0) * (y1 - y0) / 260 * density)
    for _ in range(count):
        y = rnd.uniform(y0, y1)
        depth = (y - y0) / max(1, (y1 - y0))
        scale = min_scale + (max_scale - min_scale) * depth ** 1.3
        x = rnd.uniform(x0, x1)
        roll = rnd.random()
        if flowers and roll < 0.16:
            # lavender drifts are denser on the left, yarrow on the right (like the photo)
            if rnd.random() < 0.75 - 0.5 * (x / width):
                svg, _ = lavender(rnd, x, y, scale)
            else:
                svg, _ = yarrow(rnd, x, y, scale)
            cls = "s2"
        elif flowers and roll < 0.23:
            svg, _ = daisy(rnd, x, y, scale)
            cls = "s2"
        elif flowers and roll < 0.29:
            svg, _ = seedhead(rnd, x, y, scale)
            cls = "s3"
        else:
            pal = GRASS_GOLD if rnd.random() < palette_mix else GRASS_GREEN
            svg = clump(rnd, x, y, scale, pal)
            cls = rnd.choice(["s1", "s2", "s3"])
        items.append((y, sway_group(svg, x, y, cls, wind_delay(x, width, rnd))))
    items.sort(key=lambda t: t[0])
    return "".join(s for _, s in items)


def butterfly(bid, path, dur, colors, size=1.0, begin="0s"):
    c1, c2 = colors
    s = size
    return f'''<g><g class="bf">
<g class="wing"><path d="M0 0C-{f(9*s)} -{f(12*s)} -{f(16*s)} -{f(4*s)} -{f(6*s)} {f(2*s)}Z" fill="{c1}"/>
<path d="M0 0C-{f(8*s)} {f(4*s)} -{f(9*s)} {f(11*s)} -{f(2*s)} {f(6*s)}Z" fill="{c2}"/></g>
<g class="wing r"><path d="M0 0C{f(9*s)} -{f(12*s)} {f(16*s)} -{f(4*s)} {f(6*s)} {f(2*s)}Z" fill="{c1}"/>
<path d="M0 0C{f(8*s)} {f(4*s)} {f(9*s)} {f(11*s)} {f(2*s)} {f(6*s)}Z" fill="{c2}"/></g>
<ellipse rx="{f(1*s)}" ry="{f(5*s)}" fill="#3a2a2a"/></g>
<animateMotion dur="{dur}" begin="{begin}" repeatCount="indefinite" rotate="0" path="{path}"/></g>'''


BUTTERFLY_CSS = """
.wing{animation:flap .32s ease-in-out infinite alternate;transform-origin:0 0}
.wing.r{animation-delay:0s}
@keyframes flap{0%{transform:scaleX(1)}100%{transform:scaleX(.18)}}
"""


def pollen(rnd, n, x0, x1, y0, y1, color="#fff3c4"):
    out = []
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        d = rnd.uniform(7, 14)
        out.append(f'<circle class="pl" cx="{f(x)}" cy="{f(y)}" r="{f(rnd.uniform(.8, 2.2))}" '
                   f'fill="{color}" style="animation-duration:{d:.1f}s;'
                   f'animation-delay:-{rnd.uniform(0, d):.1f}s"/>')
    return "".join(out)


POLLEN_CSS = """
.pl{opacity:0;animation:drift linear infinite}
@keyframes drift{0%{transform:translate(0,0);opacity:0}15%{opacity:.9}
85%{opacity:.7}100%{transform:translate(140px,-70px);opacity:0}}
"""


def petals(rnd, n, x0, x1, y0, y1, colors):
    out = []
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        d = rnd.uniform(9, 16)
        out.append(f'<ellipse class="pt" cx="{f(x)}" cy="{f(y)}" rx="2.6" ry="1.3" '
                   f'fill="{rnd.choice(colors)}" style="transform-origin:{f(x)}px {f(y)}px;'
                   f'animation-duration:{d:.1f}s;animation-delay:-{rnd.uniform(0, d):.1f}s"/>')
    return "".join(out)


PETAL_CSS = """
.pt{opacity:0;animation:blow linear infinite}
@keyframes blow{0%{transform:translate(-80px,10px) rotate(0);opacity:0}
10%{opacity:.95}50%{transform:translate(260px,-40px) rotate(260deg)}
90%{opacity:.8}100%{transform:translate(620px,-10px) rotate(540deg);opacity:0}}
"""


# ------------------------------------------------------------------ hero
def hero():
    W, H = 1200, 600
    rnd = random.Random(7)
    sun_x, sun_y = 250, 318

    # Mackerel sky: rippled rows of soft, overlapping puffs in a sweeping band
    clouds_back, clouds_front = [], []
    y = -6.0
    row = 0
    while y < 300:
        x = rnd.uniform(-80, -20)
        while x < W + 80:
            band_c = 245 - (x / W) * 175
            keep = math.exp(-((y - band_c) / 105) ** 2)
            if x > 740 and y > 140:
                keep *= 0.06 + 0.25 * max(0, (900 - x) / 160)
            persp = 0.55 + y / 300 * 0.8
            rx = rnd.uniform(7, 16) * persp
            ry = rx * rnd.uniform(0.34, 0.5)
            if rnd.random() < keep:
                warm = max(0.0, 1 - math.hypot(x - sun_x, (y - sun_y) * 1.5) / 560)
                if warm > 0.5:
                    col, shade = rnd.choice(["#ffcfa6", "#ffc196", "#ffd8b3"]), "#d27f86"
                elif warm > 0.22:
                    col, shade = rnd.choice(["#f9c6c3", "#f5bccb", "#f3cbd9"]), "#a87aa6"
                else:
                    col, shade = rnd.choice(["#f1eaf8", "#e6dcf4", "#f7f3fc", "#dcd1f0"]), "#8f80bb"
                cy = y + 3 * math.sin(x / 37 + row)
                puff = (f'<ellipse cx="{f(x+1)}" cy="{f(cy+ry*.5)}" rx="{f(rx)}" ry="{f(ry)}" fill="{shade}" opacity=".5"/>'
                        f'<ellipse cx="{f(x)}" cy="{f(cy)}" rx="{f(rx)}" ry="{f(ry)}" fill="{col}" opacity=".9"/>')
                (clouds_back if row % 2 else clouds_front).append(puff)
            x += rx * rnd.uniform(1.35, 1.9)
        y += 6 + y / 300 * 8
        row += 1

    # Distant tree lines along the ridges
    def treeline(y_of, x0, x1, step, rmin, rmax, cols, jitter=3):
        out = []
        x = x0
        while x < x1:
            r = rnd.uniform(rmin, rmax)
            out.append(f'<circle cx="{f(x)}" cy="{f(y_of(x)+rnd.uniform(-jitter, jitter))}" r="{f(r)}" '
                       f'fill="{rnd.choice(cols)}"/>')
            x += step * rnd.uniform(0.5, 1.3)
        return "".join(out)

    far_y = lambda x: 318 + 6 * math.sin(x / 90)
    mid_y = lambda x: 345 - 25 * math.sin((x - 300) / 260)
    right_y = lambda x: 300 + (x - 1200) ** 2 / 9000 * -0.2 + 20 * math.sin(x / 140)

    trees_far = treeline(far_y, 0, W, 5, 2.5, 5, ["#6f7d86", "#76838a", "#68767e"], 2)
    trees_mid = (treeline(lambda x: 352 - 18 * math.sin((x - 100) / 200), 120, 520, 6, 5, 9,
                          ["#3f5a35", "#4a6a3a", "#365131"])
                 + treeline(lambda x: 296 + 0.02 * (x - 700), 640, 1200, 6, 6, 11,
                            ["#3a5530", "#456437", "#2f4a2b"], 4))
    woods = []
    for cx, cy, n, spread in [(780, 350, 110, (120, 22)), (900, 380, 60, (100, 26)),
                              (1080, 345, 50, (90, 18)), (470, 390, 40, (90, 14)),
                              (300, 360, 25, (60, 10))]:
        for _ in range(n):
            woods.append(f'<circle cx="{f(cx+rnd.gauss(0, spread[0]/2))}" cy="{f(cy+rnd.gauss(0, spread[1]/2))}" '
                         f'r="{f(rnd.uniform(4.5, 9))}" fill="{rnd.choice(["#34502d", "#3f5f35", "#2b4426", "#4b6d3c"])}"/>')

    birds = []
    for i, (bx, by, d) in enumerate([(-40, 120, 38), (-90, 150, 44), (-60, 90, 52)]):
        birds.append(
            f'<g style="animation:fly {d}s linear infinite;animation-delay:-{i*9}s">'
            f'<path class="bd" d="M{bx} {by}q5 -5 10 0q5 -5 10 0" stroke="#3b2e45" stroke-width="1.6" fill="none" '
            f'stroke-linecap="round" style="transform-origin:{bx+10}px {by}px"/></g>')

    grass = (meadow(rnd, -30, W + 30, 410, 500, W, density=0.75, palette_mix=0.6, max_scale=0.8, min_scale=0.4)
             + meadow(rnd, -30, W + 30, 500, 650, W, density=0.42, palette_mix=0.55, max_scale=1.9, min_scale=0.9))

    bflies = (butterfly("b1", "M80 470C260 420 360 520 520 460S760 380 900 450S1100 520 1260 430",
                        "26s", ("#f2a65a", "#f7c98a"), 1.15)
              + butterfly("b2", "M1180 520C1000 470 880 540 700 490S480 420 300 500S80 470 -60 440",
                          "31s", ("#c9a7ec", "#efe3fb"), 1.0, "-8s"))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Ansh Gandhi - an animated sunset wildflower meadow">
<style>{SWAY_CSS}{BUTTERFLY_CSS}{POLLEN_CSS}{PETAL_CSS}
.cb{{animation:cl 70s ease-in-out infinite alternate}}
.cf{{animation:cl 48s ease-in-out infinite alternate-reverse}}
@keyframes cl{{0%{{transform:translateX(-25px)}}100%{{transform:translateX(35px)}}}}
.glow{{animation:pulse 6s ease-in-out infinite alternate}}
@keyframes pulse{{0%{{opacity:.75}}100%{{opacity:1}}}}
@keyframes fly{{0%{{transform:translateX(0)}}100%{{transform:translateX(1400px)}}}}
.bd{{animation:wb .5s ease-in-out infinite alternate}}
@keyframes wb{{0%{{transform:scaleY(1)}}100%{{transform:scaleY(-.4)}}}}
.t1{{opacity:0;animation:rise 1.6s ease-out .2s forwards}}
.t2{{opacity:0;animation:rise 1.6s ease-out .9s forwards}}
.t3{{opacity:0;animation:rise 1.6s ease-out 1.5s forwards}}
@keyframes rise{{0%{{opacity:0;transform:translateY(14px)}}100%{{opacity:1;transform:translateY(0)}}}}
.haze{{animation:hz 9s ease-in-out infinite alternate}}
@keyframes hz{{0%{{opacity:.10}}100%{{opacity:.22}}}}
</style>
<defs>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#3f5b97"/><stop offset=".28" stop-color="#6f78b6"/>
<stop offset=".44" stop-color="#c58fae"/><stop offset=".5" stop-color="#f0a487"/>
<stop offset=".54" stop-color="#ffc98a"/><stop offset=".6" stop-color="#ffe0a6"/></linearGradient>
<linearGradient id="blue" x1="0" y1="0" x2="1" y2="0">
<stop offset=".35" stop-color="#4f93d6" stop-opacity="0"/><stop offset=".8" stop-color="#4f93d6" stop-opacity=".85"/>
<stop offset="1" stop-color="#3f86cc" stop-opacity=".95"/></linearGradient>
<radialGradient id="sun" cx="{sun_x}" cy="{sun_y}" r="360" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#fff6d6"/><stop offset=".12" stop-color="#ffd98f" stop-opacity=".95"/>
<stop offset=".45" stop-color="#ffb37a" stop-opacity=".35"/><stop offset="1" stop-color="#ff9a6a" stop-opacity="0"/></radialGradient>
<linearGradient id="far" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8d96a8"/><stop offset="1" stop-color="#a8a48f"/></linearGradient>
<linearGradient id="mid" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7f9a52"/><stop offset="1" stop-color="#5f7f3c"/></linearGradient>
<linearGradient id="near" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#b7a868"/><stop offset="1" stop-color="#7f8a44"/></linearGradient>
<linearGradient id="field" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#d9c48c"/><stop offset=".35" stop-color="#b9b071"/>
<stop offset=".7" stop-color="#7f9446"/><stop offset="1" stop-color="#55733a"/></linearGradient>
<radialGradient id="light" cx="200" cy="420" r="700" gradientUnits="userSpaceOnUse">
<stop offset="0" stop-color="#ffd59a" stop-opacity=".55"/><stop offset=".6" stop-color="#ffc48a" stop-opacity=".12"/>
<stop offset="1" stop-color="#ffc48a" stop-opacity="0"/></radialGradient>
<linearGradient id="vig" x1="0" y1="0" x2="0" y2="1">
<stop offset=".72" stop-color="#1d2a1c" stop-opacity="0"/><stop offset="1" stop-color="#1d2a1c" stop-opacity=".45"/></linearGradient>
<filter id="ts" x="-10%" y="-40%" width="120%" height="180%"><feDropShadow dx="0" dy="2" stdDeviation="4" flood-color="#2a1d3d" flood-opacity=".75"/></filter>
<filter id="cblur" x="-5%" y="-10%" width="110%" height="120%"><feGaussianBlur stdDeviation="1.9"/></filter>
<filter id="soft"><feGaussianBlur stdDeviation="1.4"/></filter>
<clipPath id="frame"><rect width="{W}" height="{H}" rx="22"/></clipPath>
</defs>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="url(#sky)"/>
<rect y="120" width="{W}" height="210" fill="url(#blue)"/>
<rect class="glow" width="{W}" height="{H}" fill="url(#sun)"/>
<g class="cb" filter="url(#cblur)">{"".join(clouds_back)}</g>
<g class="cf" filter="url(#cblur)">{"".join(clouds_front)}</g>
{"".join(birds)}
<circle class="glow" cx="{sun_x}" cy="{sun_y}" r="16" fill="#fff6d8"/>
<path d="M0 {f(far_y(0))}{"".join(f"L{x} {f(far_y(x))}" for x in range(0, W + 1, 20))}V{H}H0Z" fill="url(#far)"/>
<g opacity=".8">{trees_far}</g>
<path d="M0 360C160 330 300 335 470 352S720 318 900 300 1120 286 1200 290V{H}H0Z" fill="url(#mid)"/>
<path d="M120 372C240 352 380 356 520 372L560 392C420 384 260 384 140 392Z" fill="#cdbb83" opacity=".85"/>
<path d="M560 340C680 326 760 318 880 322L900 336C780 336 680 342 580 352Z" fill="#c4b27a" opacity=".8"/>
<path d="M0 392C80 380 140 378 230 384L240 398C150 396 70 400 0 406Z" fill="#a8b56c" opacity=".8"/>
{trees_mid}
<path d="M560 420C700 360 860 330 1000 338S1160 352 1200 348V{H}H560Z" fill="url(#near)"/>
<path d="M640 404C760 372 880 356 990 360L1010 380C900 380 790 396 680 420Z" fill="#d2c08a" opacity=".6"/>
{"".join(woods)}
<rect class="haze" y="296" width="{W}" height="60" fill="#ffe2bd" filter="url(#soft)"/>
<path d="M-20 430C200 404 420 410 640 418S1000 400 1220 412V{H}H-20Z" fill="url(#field)"/>
{grass}
{petals(rnd, 16, 0, 700, 420, 560, ["#b39ae0", "#fbf7ef", "#f7e27a", "#9f7fd0"])}
{pollen(rnd, 60, 0, W, 330, 580)}
{bflies}
<rect width="{W}" height="{H}" fill="url(#light)"/>
<rect width="{W}" height="{H}" fill="url(#vig)"/>
<g text-anchor="middle" filter="url(#ts)">
<text class="t1" x="600" y="118" font-family="{SERIF}" font-size="80" font-style="italic" font-weight="600" fill="#fffaf0" letter-spacing="1">Ansh Gandhi</text>
<text class="t2" x="600" y="162" font-family="{SANS}" font-size="17" font-weight="600" fill="#fff4e0" letter-spacing="6">FOUNDER @ WORKIVO.IN  ·  INDEPENDENT AI RESEARCHER</text>
<text class="t3" x="600" y="198" font-family="{SERIF}" font-size="21" font-style="italic" fill="#fff0dc">“ I don’t just write code — I grow it. ”</text>
</g>
</g>
</svg>'''


# ---------------------------------------------------------------- divider
def divider():
    W, H = 1200, 70
    rnd = random.Random(3)
    plants = meadow(rnd, 0, W, 58, 70, W, density=1.3, palette_mix=0.35, max_scale=0.55,
                    min_scale=0.4)
    bfly = butterfly("d", "M-30 22C200 8 380 40 600 18S1000 30 1240 14", "22s",
                     ("#f2a65a", "#f7c98a"), 0.8)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="wildflower divider">
<style>{SWAY_CSS}{BUTTERFLY_CSS}</style>
<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#9f7fd0" stop-opacity="0"/>
<stop offset=".5" stop-color="#c9b46a"/><stop offset="1" stop-color="#9f7fd0" stop-opacity="0"/></linearGradient></defs>
<rect y="66" width="{W}" height="2" rx="1" fill="url(#g)"/>
{plants}{bfly}
</svg>'''


# ------------------------------------------------------------ flower glyph
def bloom(cx, cy, r, petal, core, n=6, rot=0):
    out = []
    for k in range(n):
        a = rot + k * 360 / n
        out.append(f'<ellipse cx="{f(cx)}" cy="{f(cy-r*.58)}" rx="{f(r*.34)}" ry="{f(r*.62)}" fill="{petal}" '
                   f'transform="rotate({f(a)} {f(cx)} {f(cy)})"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r*.36)}" fill="{core}"/>')
    return "".join(out)


CARD_BG = '''<linearGradient id="card" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#fff8ec"/><stop offset=".55" stop-color="#fdeee0"/><stop offset="1" stop-color="#efe4f6"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f2c27a"/>
<stop offset=".5" stop-color="#e7b7c4"/><stop offset="1" stop-color="#b39ae0"/></linearGradient>'''


# ---------------------------------------------------------------- journal
def journal():
    W, H = 1200, 430
    rnd = random.Random(11)
    rows = [
        ("GARDENER", "Ansh Gandhi", ("#b39ae0", "#f2d34a")),
        ("GREENHOUSE", "Founder @ workivo.in · building products people actually use", ("#f2a65a", "#fff3c4")),
        ("CRAFT", "Independent AI researcher · full-stack &amp; systems engineer", ("#e8879a", "#f7e27a")),
        ("SEEDS", "TypeScript · Python · C++ · AI agents · WebGL &amp; 3D", ("#7fb2e5", "#fff3c4")),
        ("IN BLOOM", "ANSH-UPI · WORKIVO-2.0 · Strata · Goated", ("#9f7fd0", "#f2c23a")),
        ("SEASON", "Growing local LLMs, agent tooling and zero-fee payments", ("#f2d34a", "#c06a2c")),
    ]
    lines = []
    for i, (k, v, (pc, cc)) in enumerate(rows):
        y = 128 + i * 46
        d = 0.5 + i * 0.25
        lines.append(
            f'<g class="row" style="animation-delay:{d:.2f}s">'
            f'<g class="spin" style="transform-origin:80px {y-6}px">{bloom(80, y-6, 11, pc, cc, 6, i*12)}</g>'
            f'<text x="104" y="{y}" font-family="{SANS}" font-size="13" font-weight="700" letter-spacing="3" fill="#8a6bbf">{k}</text>'
            f'<text x="268" y="{y}" font-family="{SERIF}" font-size="20" fill="#3b3346">{v}</text></g>')
    # flower bed in the right corner
    bed = []
    for _ in range(70):
        x = rnd.uniform(930, 1180)
        y = rnd.uniform(395, 425)
        sc = rnd.uniform(0.75, 1.15)
        r = rnd.random()
        if r < 0.35:
            svg, _ = lavender(rnd, x, y, sc)
        elif r < 0.55:
            svg, _ = yarrow(rnd, x, y, sc)
        elif r < 0.7:
            svg, _ = daisy(rnd, x, y, sc)
        else:
            svg = clump(rnd, x, y, sc, GRASS_GREEN + GRASS_GOLD)
        bed.append((y, sway_group(svg, x, y, rnd.choice(["s1", "s2", "s3"]), wind_delay(x, W, rnd))))
    bed.sort(key=lambda t: t[0])
    bfly = butterfly("j", "M1000 120C1060 80 1140 150 1080 200S960 160 1000 120Z", "14s",
                     ("#c9a7ec", "#efe3fb"), 1.1)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="The Gardener's Journal - about Ansh Gandhi">
<style>{SWAY_CSS}{BUTTERFLY_CSS}
.row{{opacity:0;animation:in .9s ease-out forwards}}
@keyframes in{{0%{{opacity:0;transform:translateX(-12px)}}100%{{opacity:1;transform:none}}}}
.spin{{animation:sp 14s linear infinite}}
@keyframes sp{{100%{{transform:rotate(360deg)}}}}
</style>
<defs>{CARD_BG}<clipPath id="c"><rect x="4" y="4" width="{W-8}" height="{H-8}" rx="22"/></clipPath></defs>
<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="24" fill="url(#edge)"/>
<rect x="4" y="4" width="{W-8}" height="{H-8}" rx="22" fill="url(#card)"/>
<g clip-path="url(#c)">
<circle cx="1080" cy="60" r="170" fill="#ffd9a0" opacity=".35"/>
<text x="64" y="70" font-family="{SERIF}" font-size="34" font-style="italic" fill="#3b3346">The Gardener’s Journal</text>
<text x="66" y="94" font-family="{SANS}" font-size="12" letter-spacing="4" fill="#a38a6a">NOTES FROM A SUNSET MEADOW</text>
{"".join(lines)}
{"".join(s for _, s in bed)}
{bfly}
</g>
</svg>'''


# ---------------------------------------------------------------- seasons
def seasons():
    W, H = 1200, 400
    rnd = random.Random(21)
    langs = [
        ("TypeScript", 45.7, "cornflower", "#5b8fd6"),
        ("Python", 20.0, "sunflower", "#f2c23a"),
        ("JavaScript", 14.3, "marigold", "#f29a3a"),
        ("HTML · WebGL", 14.3, "cosmos", "#e8879a"),
        ("C++ · Shell", 5.7, "lavender", "#8e6bbf"),
    ]
    ground = 320
    maxh = 210
    flowers = []
    for i, (name, pct, kind, col) in enumerate(langs):
        x = 170 + i * 215
        h = 85 + (maxh - 85) * (pct / 45.7)
        top = ground - h
        grow = f'style="animation-delay:{0.3 + i*0.25:.2f}s"'
        head = ""
        if kind == "cornflower":
            for k in range(12):
                a = k * 30
                head += (f'<path d="M{x} {f(top)}l-4 -22l4 -5l4 5z" fill="{col}" '
                         f'transform="rotate({a} {x} {f(top)})"/>')
            head += f'<circle cx="{x}" cy="{f(top)}" r="7" fill="#2f4f9a"/>'
        elif kind == "sunflower":
            head = bloom(x, top, 34, col, "#6b3f1f", 16)
            head += f'<circle cx="{x}" cy="{f(top)}" r="13" fill="#5a331a"/>'
        elif kind == "marigold":
            head = bloom(x, top, 28, col, "#c4621f", 10) + bloom(x, top, 18, "#f7b65a", "#c4621f", 8, 18)
        elif kind == "cosmos":
            head = bloom(x, top, 30, col, "#f7d24a", 8)
        else:
            for k in range(14):
                t = k / 13
                head += (f'<ellipse cx="{f(x + (3 if k % 2 else -3)*(1-t*.4))}" cy="{f(top + 40*t)}" '
                         f'rx="{f(3+3*t)}" ry="{f(4+4*t)}" fill="{LAV[k % len(LAV)]}"/>')
        leaf_y = ground - h * 0.45
        plant = (f'<path d="M{x} {ground}C{x-6} {f(ground-h*.4)} {x+6} {f(ground-h*.7)} {x} {f(top)}" '
                 f'stroke="#5e8638" stroke-width="4" fill="none" stroke-linecap="round"/>'
                 f'<path d="M{x} {f(leaf_y)}c-26 -6 -38 -22 -40 -34c18 2 34 14 40 34z" fill="#7a9c48"/>'
                 f'<path d="M{x} {f(leaf_y+24)}c26 -6 38 -22 40 -34c-18 2 -34 14 -40 34z" fill="#6f9442"/>'
                 f'{head}')
        flowers.append(
            f'<g class="grow" style="transform-origin:{x}px {ground}px;animation-delay:{0.3+i*0.25:.2f}s">'
            + sway_group(plant, x, ground, "s1", -i * 0.7) + '</g>'
            f'<text x="{x}" y="{ground+40}" text-anchor="middle" font-family="{SERIF}" font-size="19" fill="#3b3346">{name}</text>'
            f'<text x="{x}" y="{ground+62}" text-anchor="middle" font-family="{SANS}" font-size="13" font-weight="700" '
            f'letter-spacing="2" fill="{col}">{pct:.1f}%</text>')
    grass = meadow(rnd, 20, W - 20, ground - 2, ground + 6, W, density=3.2, flowers=False,
                   palette_mix=0.4, max_scale=0.5, min_scale=0.35)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Seasons of Code - language garden">
<style>{SWAY_CSS}{POLLEN_CSS}
.grow{{transform:scaleY(0);animation:gr 1.6s cubic-bezier(.2,.8,.2,1) forwards}}
@keyframes gr{{0%{{transform:scaleY(0)}}100%{{transform:scaleY(1)}}}}
</style>
<defs>{CARD_BG}<clipPath id="c"><rect x="4" y="4" width="{W-8}" height="{H-8}" rx="22"/></clipPath>
<linearGradient id="soil" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#cdb98a" stop-opacity=".55"/>
<stop offset="1" stop-color="#cdb98a" stop-opacity="0"/></linearGradient></defs>
<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="24" fill="url(#edge)"/>
<rect x="4" y="4" width="{W-8}" height="{H-8}" rx="22" fill="url(#card)"/>
<g clip-path="url(#c)">
<circle cx="140" cy="40" r="180" fill="#ffd9a0" opacity=".3"/>
<text x="600" y="58" text-anchor="middle" font-family="{SERIF}" font-size="32" font-style="italic" fill="#3b3346">Seasons of Code</text>
<text x="600" y="82" text-anchor="middle" font-family="{SANS}" font-size="12" letter-spacing="4" fill="#a38a6a">WHAT GROWS IN MY GARDEN · BY REPO WEIGHT</text>
<rect x="4" y="{ground}" width="{W-8}" height="80" fill="url(#soil)"/>
{"".join(flowers)}
{grass}
{pollen(rnd, 26, 60, W-60, 120, 320, "#f7c98a")}
</g>
</svg>'''


# ----------------------------------------------------------------- footer
def footer():
    W, H = 1200, 320
    rnd = random.Random(5)
    stars = "".join(
        f'<circle class="tw" cx="{f(rnd.uniform(0, W))}" cy="{f(rnd.uniform(0, 150))}" r="{f(rnd.uniform(.6, 1.6))}" '
        f'fill="#fff8e1" style="animation-delay:-{rnd.uniform(0, 4):.1f}s;animation-duration:{rnd.uniform(2.5, 5):.1f}s"/>'
        for _ in range(70))
    flies = []
    for _ in range(36):
        x, y = rnd.uniform(20, W - 20), rnd.uniform(170, 300)
        d = rnd.uniform(5, 10)
        flies.append(f'<g class="ff" style="animation-duration:{d:.1f}s;animation-delay:-{rnd.uniform(0, d):.1f}s">'
                     f'<circle cx="{f(x)}" cy="{f(y)}" r="5" fill="#ffe680" opacity=".35" filter="url(#b)"/>'
                     f'<circle cx="{f(x)}" cy="{f(y)}" r="1.6" fill="#fff6b8"/></g>')
    # silhouette meadow
    sil = []
    for _ in range(330):
        x = rnd.uniform(-10, W + 10)
        y = rnd.uniform(296, 330)
        sc = rnd.uniform(0.6, 1.35)
        r = rnd.random()
        if r < 0.12:
            svg, _ = lavender(rnd, x, y, sc)
        elif r < 0.2:
            svg, _ = seedhead(rnd, x, y, sc * 0.8)
        else:
            svg = clump(rnd, x, y, sc, ["#1f2b22"])
        sil.append(sway_group(svg, x, y, rnd.choice(["s1", "s2", "s3"]), wind_delay(x, W, rnd)))
    sil_svg = "".join(sil)
    sil_svg = re.sub(r'(fill|stroke)="#[0-9a-fA-F]{6}"', r'\1="#1c2620"', sil_svg)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Thanks for wandering through my garden - tended by Ansh Gandhi">
<style>{SWAY_CSS}
.tw{{animation:tw ease-in-out infinite alternate}}
@keyframes tw{{0%{{opacity:.2}}100%{{opacity:1}}}}
.ff{{animation:ff ease-in-out infinite alternate}}
@keyframes ff{{0%{{opacity:.1;transform:translate(0,0)}}50%{{opacity:1}}100%{{opacity:.2;transform:translate(18px,-22px)}}}}
.fade{{opacity:0;animation:fd 2s ease-out .4s forwards}}
@keyframes fd{{100%{{opacity:1}}}}
</style>
<defs>
<linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1">
<stop offset="0" stop-color="#1e2547"/><stop offset=".45" stop-color="#4a3e72"/>
<stop offset=".75" stop-color="#b9708a"/><stop offset="1" stop-color="#f0a07a"/></linearGradient>
<filter id="b"><feGaussianBlur stdDeviation="2.5"/></filter>
<filter id="ts"><feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#120c24" flood-opacity=".8"/></filter>
<clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath>
</defs>
<g clip-path="url(#c)">
<rect width="{W}" height="{H}" fill="url(#dusk)"/>
{stars}
<path d="M968 62a26 26 0 1 0 22 40a22 22 0 1 1 -22 -40z" fill="#fff3c9"/>
<path d="M0 250C160 220 300 236 460 246S760 214 940 224 1140 240 1200 232V{H}H0Z" fill="#3a3352"/>
<path d="M0 282C200 262 380 276 600 280S980 262 1200 272V{H}H0Z" fill="#262a34"/>
<g class="sil">{sil_svg}</g>
{"".join(flies)}
<g text-anchor="middle" filter="url(#ts)" class="fade">
<text x="600" y="128" font-family="{SERIF}" font-size="38" font-style="italic" fill="#fff6e6">Thanks for wandering through my garden</text>
<text x="600" y="166" font-family="{SANS}" font-size="13" letter-spacing="5" fill="#f6d9c4">— TENDED BY ANSH GANDHI  ·  WORKIVO.IN —</text>
</g>
</g>
</svg>'''


for name, fn in [("hero", hero), ("divider", divider), ("journal", journal),
                 ("seasons", seasons), ("footer", footer)]:
    svg = fn()
    (OUT / f"{name}.svg").write_text(svg)
    print(f"{name}.svg  {len(svg)/1024:.0f} KB")


# ----------------------------------------------------------------- badges
def badge(label, col, petal, w=None, h=40, size=13):
    w = w or int(len(label) * size * 0.78 + 64)
    sw = f"{0.3 + (len(label) % 5) * 0.37:.2f}"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">
<style>.fl{{animation:sp 9s linear infinite;transform-origin:{h/2}px {h/2}px}}@keyframes sp{{100%{{transform:rotate(360deg)}}}}
.sh{{animation:sh 3.2s ease-in-out infinite;animation-delay:-{sw}s}}@keyframes sh{{0%,100%{{transform:translateX(-{w}px)}}60%{{transform:translateX({w}px)}}}}</style>
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#2b3a2e"/><stop offset="1" stop-color="#3d4f3a"/></linearGradient>
<linearGradient id="s" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".5" stop-color="#fff" stop-opacity=".18"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<clipPath id="c"><rect width="{w}" height="{h}" rx="{h/2}"/></clipPath></defs>
<g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="url(#g)"/>
<rect x="{h-6}" width="{w}" height="{h}" fill="{col}" opacity=".22"/>
<rect class="sh" width="{w*0.5}" height="{h}" fill="url(#s)"/></g>
<rect x=".75" y=".75" width="{w-1.5}" height="{h-1.5}" rx="{h/2-.75}" fill="none" stroke="{col}" stroke-width="1.5"/>
<g class="fl">{bloom(h/2, h/2, 13, petal, "#f7e27a", 6)}</g>
<text x="{(w + h - 8)/2}" y="{h/2 + size*0.36}" text-anchor="middle" font-family="{SANS}" font-size="{size}" font-weight="700" letter-spacing="1.6" fill="#fff8ec">{label}</text>
</svg>'''


BADGES = {
    "portfolio": ("PORTFOLIO · WALK THE GARDEN", "#f2a65a", "#f7c98a"),
    "workivo": ("WORKIVO.IN · THE GREENHOUSE", "#7a9c48", "#c5dba0"),
    "linkedin": ("LINKEDIN · SAY HELLO", "#5b8fd6", "#a9c8f0"),
    "instagram": ("INSTAGRAM · SNAPSHOTS", "#c27ba0", "#f0b8d4"),
}
CHIPS = {
    "ai": ("AI AGENTS &amp; LLMS", "#8e6bbf", "#c9a7ec"),
    "inference": ("LOCAL INFERENCE (C++)", "#f2a65a", "#f7c98a"),
    "saas": ("FULL-STACK SAAS", "#7a9c48", "#c5dba0"),
    "webgl": ("WEBGL &amp; 3D", "#5b8fd6", "#a9c8f0"),
    "fintech": ("SELF-HOSTED FINTECH", "#c27ba0", "#f0b8d4"),
    "re": ("REVERSE ENGINEERING", "#c4a75e", "#ead6a2"),
}
(OUT / "badges").mkdir(exist_ok=True)
for key, (label, col, petal) in BADGES.items():
    (OUT / "badges" / f"{key}.svg").write_text(badge(label, col, petal))
for key, (label, col, petal) in CHIPS.items():
    plain = label.replace("&amp;", "&")
    (OUT / "badges" / f"chip-{key}.svg").write_text(
        badge(label, col, petal, w=int(len(plain) * 11 * 0.8 + 52), h=32, size=11))
print("badges done")
