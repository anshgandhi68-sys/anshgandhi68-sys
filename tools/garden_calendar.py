#!/usr/bin/env python3
"""Renders the GitHub contribution calendar as an animated wildflower garden.

Each day is a plant: empty soil -> sprout -> bud -> flower -> full bloom,
following GitHub's own contribution levels. Plants pop up week by week and
sway in a wind that rolls across the bed.

Usage:
  GITHUB_TOKEN=... python3 garden_calendar.py <login> <out.svg>
  python3 garden_calendar.py <login> <out.svg> --data calendar.json
"""
import datetime as dt
import json
import os
import sys
import urllib.request

SERIF = "'Playfair Display','Didot','Bodoni 72','Iowan Old Style',Georgia,'Times New Roman',serif"
SANS = "'Avenir Next','Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"
QUERY = """query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount contributionLevel weekday}}}}}}"""
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}

PETALS = ["#b39ae0", "#e8879a", "#f2a65a", "#7fb2e5", "#c9a7ec", "#f7c98a"]


def fetch(login):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"u": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "garden-calendar"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def bloom(cx, cy, r, petal, core, n=6, rot=0):
    out = []
    for k in range(n):
        a = rot + k * 360 / n
        out.append(f'<ellipse cx="{f(cx)}" cy="{f(cy-r*.58)}" rx="{f(r*.36)}" ry="{f(r*.62)}" fill="{petal}" '
                   f'transform="rotate({f(a)} {f(cx)} {f(cy)})"/>')
    out.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="{f(r*.38)}" fill="{core}"/>')
    return "".join(out)


def plant(level, x, y, seed):
    """A plant rooted at (x, y): the bottom centre of its cell."""
    petal = PETALS[seed % len(PETALS)]
    if level == 0:
        return (f'<ellipse cx="{f(x)}" cy="{f(y-1.5)}" rx="4" ry="2.2" fill="#dccba3" opacity=".8"/>'
                f'<circle cx="{f(x-.8)}" cy="{f(y-2.2)}" r=".9" fill="#c4ad7c" opacity=".7"/>')
    stem_h = {1: 5, 2: 9, 3: 11, 4: 12}[level]
    top = y - stem_h
    s = (f'<path d="M{f(x)} {f(y)}Q{f(x-1.5)} {f(y-stem_h*.5)} {f(x)} {f(top)}" stroke="#6f9442" '
         f'stroke-width="1.4" fill="none" stroke-linecap="round"/>')
    if level == 1:  # sprout
        return (s + f'<path d="M{f(x)} {f(top+1)}c-4 -1 -5 -4 -5 -5c3 0 5 2 5 5z" fill="#86a650"/>'
                f'<path d="M{f(x)} {f(top+1)}c4 -1 5 -4 5 -5c-3 0 -5 2 -5 5z" fill="#9bb85e"/>')
    leaf = (f'<path d="M{f(x)} {f(y-3)}c-4 -1 -5 -4 -5 -5c3 0 5 2 5 5z" fill="#7a9c48"/>')
    if level == 2:  # bud
        return (s + leaf + f'<ellipse cx="{f(x)}" cy="{f(top-1.5)}" rx="2.4" ry="3.6" fill="{petal}"/>'
                f'<path d="M{f(x-2.4)} {f(top)}q2.4 2.5 4.8 0" fill="#6f9442"/>')
    if level == 3:  # flower
        return s + leaf + bloom(x, top - 2, 6.5, petal, "#f7d24a", 5, seed * 7)
    return s + leaf + bloom(x, top - 3, 9, petal, "#f2c23a", 8, seed * 5) + \
        f'<circle cx="{f(x)}" cy="{f(top-3)}" r="1.4" fill="#c4621f"/>'


def render(cal, login):
    weeks = cal["weeks"]
    total = cal["totalContributions"]
    W = 1200
    pitch = 21
    x0 = (W - len(weeks) * pitch) / 2 + pitch / 2
    y0 = 126
    H = y0 + 7 * pitch + 96

    cells, months = [], []
    last_month = None
    for wi, week in enumerate(weeks):
        x = x0 + wi * pitch
        first = dt.date.fromisoformat(week["contributionDays"][0]["date"])
        if first.month != last_month and first.day <= 7 and wi < len(weeks) - 2:
            months.append(f'<text x="{f(x-6)}" y="{y0-16}" font-family="{SANS}" font-size="12" '
                          f'letter-spacing="1" fill="#a38a6a">{first.strftime("%b").upper()}</text>')
            last_month = first.month
        for day in week["contributionDays"]:
            lvl = LEVEL.get(day["contributionLevel"], 0)
            y = y0 + day["weekday"] * pitch + pitch - 4
            seed = wi * 7 + day["weekday"]
            n = day["contributionCount"]
            title = f'<title>{day["date"]}: {n} contribution{"" if n == 1 else "s"}</title>'
            body = plant(lvl, x, y, seed)
            if lvl:
                body = f'<g transform="translate({f(x)} {f(y)}) scale(1.45) translate({f(-x)} {f(-y)})">{body}</g>'
            if lvl == 0:
                cells.append(f'<g>{title}{body}</g>')
                continue
            delay_in = 0.4 + wi * 0.035
            sway = -((1 - wi / len(weeks)) * 6) - (seed % 5) * 0.2
            cls = "s1" if lvl < 3 else "s2"
            cells.append(
                f'<g class="pop" style="transform-origin:{f(x)}px {f(y)}px;animation-delay:{delay_in:.2f}s">'
                f'<g class="{cls}" style="transform-origin:{f(x)}px {f(y)}px;animation-delay:{sway:.2f}s">'
                f'{title}{body}</g></g>')

    fringe = []
    rnd = 7
    gx = x0 - pitch / 2
    gy = y0 + 7 * pitch + 2
    while gx < x0 + len(weeks) * pitch - pitch / 2:
        rnd = (rnd * 1103515245 + 12345) % 2**31
        h = 5 + rnd % 9
        lean = (rnd >> 4) % 7 - 3
        col = ["#9bb85e", "#86a650", "#c9b46a", "#7a9c48"][(rnd >> 8) % 4]
        fringe.append(f'<path d="M{f(gx-1)} {f(gy)}Q{f(gx+lean*.4)} {f(gy-h*.6)} {f(gx+lean)} {f(gy-h)}'
                      f'Q{f(gx+lean*.4+.6)} {f(gy-h*.6)} {f(gx+1)} {f(gy)}Z" fill="{col}"/>')
        gx += 3 + (rnd >> 12) % 4

    days = "".join(
        f'<text x="{f(x0-22)}" y="{y0 + wd*pitch + pitch - 6}" text-anchor="end" font-family="{SANS}" '
        f'font-size="11" fill="#a38a6a">{name}</text>' for wd, name in [(1, "Mon"), (3, "Wed"), (5, "Fri")])

    lx = W - 470
    ly = H - 34
    legend = [f'<text x="{lx}" y="{ly+4}" font-family="{SANS}" font-size="12" letter-spacing="1" fill="#a38a6a">SEED</text>']
    for i in range(5):
        px = lx + 66 + i * 34
        lp = plant(i, px, ly + 8, 3 if i < 4 else 0)
        if i:
            lp = f'<g transform="translate({px} {ly+8}) scale(1.3) translate({-px} {-(ly+8)})">{lp}</g>'
        legend.append(lp)
    legend.append(f'<text x="{lx+66+5*34}" y="{ly+4}" font-family="{SANS}" font-size="12" '
                  f'letter-spacing="1" fill="#a38a6a">FULL BLOOM</text>')

    updated = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y")
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{total} contributions in the last year, drawn as a flower garden">
<style>
.s1{{animation:sw1 3.8s ease-in-out infinite alternate}}
.s2{{animation:sw2 4.6s ease-in-out infinite alternate}}
@keyframes sw1{{0%{{transform:rotate(-5deg)}}100%{{transform:rotate(6deg)}}}}
@keyframes sw2{{0%{{transform:rotate(-7deg)}}100%{{transform:rotate(9deg)}}}}
.pop{{transform:scale(0);animation:pop .7s cubic-bezier(.3,1.6,.5,1) forwards}}
@keyframes pop{{0%{{transform:scale(0)}}100%{{transform:scale(1)}}}}
.in{{opacity:0;animation:fi 1.2s ease-out .2s forwards}}
@keyframes fi{{100%{{opacity:1}}}}
</style>
<defs>
<linearGradient id="card" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#fff8ec"/><stop offset=".55" stop-color="#fdeee0"/><stop offset="1" stop-color="#efe4f6"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f2c27a"/>
<stop offset=".5" stop-color="#e7b7c4"/><stop offset="1" stop-color="#b39ae0"/></linearGradient>
<linearGradient id="bed" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9dcc0" stop-opacity=".0"/>
<stop offset="1" stop-color="#e9dcc0" stop-opacity=".55"/></linearGradient>
</defs>
<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="24" fill="url(#edge)"/>
<rect x="4" y="4" width="{W-8}" height="{H-8}" rx="22" fill="url(#card)"/>
<clipPath id="cc"><rect x="4" y="4" width="{W-8}" height="{H-8}" rx="22"/></clipPath>
<circle cx="1110" cy="40" r="150" fill="#ffd9a0" opacity=".3" clip-path="url(#cc)"/>
<g class="in">
<text x="{f(x0-10)}" y="58" font-family="{SERIF}" font-size="30" font-style="italic" fill="#3b3346">{total} flowers grown in the last year</text>
<text x="{f(x0-8)}" y="82" font-family="{SANS}" font-size="12" letter-spacing="4" fill="#a38a6a">THE CONTRIBUTION GARDEN · ONE PLANT PER DAY · @{login.upper()}</text>
{"".join(months)}{days}
</g>
<rect x="{f(x0-pitch/2)}" y="{y0}" width="{len(weeks)*pitch}" height="{7*pitch}" rx="12" fill="url(#bed)"/>
{"".join(cells)}
<g opacity=".9">{"".join(fringe)}</g>
<g class="in">{"".join(legend)}
<text x="{f(x0-10)}" y="{ly+4}" font-family="{SANS}" font-size="11" letter-spacing="1" fill="#b9a88a">REPLANTED DAILY · {updated.upper()}</text></g>
</svg>'''


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    login, out = sys.argv[1], sys.argv[2]
    if "--data" in sys.argv:
        raw = json.load(open(sys.argv[sys.argv.index("--data") + 1]))
    else:
        raw = fetch(login)
    if "errors" in raw:
        sys.exit(f"GraphQL error: {raw['errors']}")
    cal = raw["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as fh:
        fh.write(render(cal, login))
    print(f"wrote {out}: {cal['totalContributions']} contributions")


if __name__ == "__main__":
    main()
