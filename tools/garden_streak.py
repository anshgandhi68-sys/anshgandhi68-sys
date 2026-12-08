#!/usr/bin/env python3
"""Renders an animated, garden-themed contribution streak card.

Reads every contribution day since the account was created (one GraphQL
call per year), then works out the all-time total, the current streak and
the longest streak.

Usage:
  GITHUB_TOKEN=... python3 garden_streak.py <login> <out.svg>
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request

SERIF = "'Playfair Display','Didot','Bodoni 72','Iowan Old Style',Georgia,'Times New Roman',serif"
SANS = "'Avenir Next','Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"
PETALS = ["#b39ae0", "#e8879a", "#f2a65a", "#7fb2e5", "#c9a7ec", "#f7c98a"]


def gql(query, variables):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "garden-streak"})
    with urllib.request.urlopen(req, timeout=30) as r:
        out = json.load(r)
    if "errors" in out:
        sys.exit(f"GraphQL error: {out['errors']}")
    return out["data"]


def contribution_days(login):
    created = gql("query($u:String!){user(login:$u){createdAt}}", {"u": login})["user"]["createdAt"]
    start = dt.datetime.fromisoformat(created.replace("Z", "+00:00"))
    now = dt.datetime.now(dt.timezone.utc)
    days = {}
    q = """query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t){
    contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""
    cur = start
    while cur < now:
        end = min(cur + dt.timedelta(days=365), now)
        data = gql(q, {"u": login, "f": cur.isoformat(), "t": end.isoformat()})
        for w in data["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]:
                days[d["date"]] = d["contributionCount"]
        cur = end
    first = start.date().isoformat()
    return {k: v for k, v in sorted(days.items()) if k >= first}, start.date()


def streaks(days):
    dates = sorted(days)
    today = dates[-1]
    # longest
    best, best_rng, run, run_start = 0, None, 0, None
    for d in dates:
        if days[d] > 0:
            if run == 0:
                run_start = d
            run += 1
            if run >= best:
                best, best_rng = run, (run_start, d)
        else:
            run = 0
    # current: a streak isn't broken until today ends, so start from yesterday if today is empty
    i = len(dates) - 1
    if days[today] == 0:
        i -= 1
    cur, cur_end = 0, dates[i] if i >= 0 else None
    while i >= 0 and days[dates[i]] > 0:
        cur += 1
        i -= 1
    cur_rng = (dates[i + 1], cur_end) if cur else None
    return cur, cur_rng, best, best_rng


def fmt(d, with_year=False):
    d = dt.date.fromisoformat(d) if isinstance(d, str) else d
    return d.strftime("%b %-d, %Y" if with_year else "%b %-d")


def rng(r):
    if not r:
        return "plant a seed today"
    a, b = r
    return fmt(a) if a == b else f"{fmt(a)} – {fmt(b)}"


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


def vine(x, y0, y1):
    out = [f'<path d="M{x} {y0}C{x-8} {y0+(y1-y0)*.3} {x+8} {y0+(y1-y0)*.6} {x} {y1}" '
           f'stroke="#c5dba0" stroke-width="2" fill="none" stroke-linecap="round"/>']
    for i, t in enumerate([0.2, 0.42, 0.64, 0.84]):
        y = y0 + (y1 - y0) * t
        s = 1 if i % 2 else -1
        out.append(f'<path d="M{x} {f(y)}c{s*9} -3 {s*13} -9 {s*13} -13c{-s*6} 1 {-s*11} 6 {-s*13} 13z" fill="#a7c66a"/>')
    out.append(f'<g class="sp" style="transform-origin:{x}px {y0}px">{bloom(x, y0, 9, "#f0b8d4", "#f7d24a", 6)}</g>')
    return "".join(out)


def render(login, days, since):
    total = sum(days.values())
    cur, cur_rng, best, best_rng = streaks(days)
    W, H = 1200, 340
    cx, cy, R = 600, 150, 74

    # wreath: one bloom per streak day around the ring (capped so it stays readable)
    n = min(cur, 16)
    wreath = []
    for k in range(n):
        a = -90 + 360 * k / max(n, 1)
        px = cx + R * math.cos(math.radians(a))
        py = cy + R * math.sin(math.radians(a))
        wreath.append(f'<g class="pop" style="transform-origin:{f(px)}px {f(py)}px;animation-delay:{1.2 + k*0.12:.2f}s">'
                      f'<g class="sp" style="transform-origin:{f(px)}px {f(py)}px;animation-delay:-{k*0.8:.1f}s">'
                      f'{bloom(px, py, 13, PETALS[k % len(PETALS)], "#f7d24a", 6, k*17)}</g></g>')
    circ = 2 * 3.14159 * R
    updated = dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y · %H:%M UTC").upper()
    cur_label = "Current Bloom Streak" if cur else "Ready to Bloom"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="{total} contributions since {fmt(since, True)}. Current streak {cur} days. Longest streak {best} days.">
<style>
.ring{{stroke-dasharray:{f(circ)};stroke-dashoffset:{f(circ)};animation:draw 1.6s ease-out .3s forwards}}
@keyframes draw{{100%{{stroke-dashoffset:0}}}}
.pop{{transform:scale(0);animation:pop .6s cubic-bezier(.3,1.6,.5,1) forwards}}
@keyframes pop{{100%{{transform:scale(1)}}}}
.sp{{animation:sp 7s ease-in-out infinite alternate}}
@keyframes sp{{0%{{transform:rotate(-14deg)}}100%{{transform:rotate(14deg)}}}}
.in{{opacity:0;animation:fi 1s ease-out forwards}}
@keyframes fi{{0%{{opacity:0;transform:translateY(8px)}}100%{{opacity:1;transform:none}}}}
.bee{{animation:bz 9s ease-in-out infinite}}
@keyframes bz{{0%,100%{{transform:translate(0,0)}}25%{{transform:translate(26px,-14px)}}50%{{transform:translate(8px,-30px)}}75%{{transform:translate(-20px,-12px)}}}}
.wg{{animation:wg .12s linear infinite alternate;transform-origin:0 0}}
@keyframes wg{{100%{{transform:scaleY(.4)}}}}
</style>
<defs>
<linearGradient id="card" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#fff8ec"/><stop offset=".55" stop-color="#fdeee0"/><stop offset="1" stop-color="#efe4f6"/></linearGradient>
<linearGradient id="edge" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f2c27a"/>
<stop offset=".5" stop-color="#e7b7c4"/><stop offset="1" stop-color="#b39ae0"/></linearGradient>
<linearGradient id="ringg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#8e6bbf"/><stop offset="1" stop-color="#c27ba0"/></linearGradient>
<clipPath id="cc"><rect x="4" y="4" width="{W-8}" height="{H-8}" rx="22"/></clipPath>
</defs>
<rect x="2" y="2" width="{W-4}" height="{H-4}" rx="24" fill="url(#edge)"/>
<rect x="4" y="4" width="{W-8}" height="{H-8}" rx="22" fill="url(#card)"/>
<g clip-path="url(#cc)"><circle cx="600" cy="150" r="200" fill="#ffd9a0" opacity=".28"/></g>
{vine(400, 70, 270)}{vine(800, 70, 270)}

<g class="in" style="animation-delay:.2s" text-anchor="middle">
<text x="200" y="146" font-family="{SERIF}" font-size="64" font-weight="600" fill="#3b3346">{total}</text>
<text x="200" y="192" font-family="{SERIF}" font-size="22" font-style="italic" fill="#3b3346">Flowers Planted</text>
<text x="200" y="226" font-family="{SANS}" font-size="15" fill="#a38a6a">{fmt(since)} – Present</text>
<text x="200" y="250" font-family="{SANS}" font-size="11" letter-spacing="3" fill="#b9a88a">ALL-TIME CONTRIBUTIONS</text>
</g>

<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="#efe2cc" stroke-width="7"/>
<circle class="ring" cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="url(#ringg)" stroke-width="7" stroke-linecap="round" transform="rotate(-90 {cx} {cy})"/>
{"".join(wreath)}
<g class="in" style="animation-delay:.6s" text-anchor="middle">
<text x="{cx}" y="{cy+22}" font-family="{SERIF}" font-size="62" font-weight="600" fill="#3b3346">{cur}</text>
<text x="{cx}" y="{cy+R+44}" font-family="{SERIF}" font-size="22" font-style="italic" font-weight="600" fill="#6f9442">{cur_label}</text>
<text x="{cx}" y="{cy+R+72}" font-family="{SANS}" font-size="15" fill="#a38a6a">{rng(cur_rng)}</text>
</g>

<g class="in" style="animation-delay:1s" text-anchor="middle">
<text x="1000" y="146" font-family="{SERIF}" font-size="64" font-weight="600" fill="#3b3346">{best}</text>
<text x="1000" y="192" font-family="{SERIF}" font-size="22" font-style="italic" fill="#3b3346">Longest Bloom</text>
<text x="1000" y="226" font-family="{SANS}" font-size="15" fill="#a38a6a">{rng(best_rng)}</text>
<text x="1000" y="250" font-family="{SANS}" font-size="11" letter-spacing="3" fill="#b9a88a">DAYS IN A ROW</text>
</g>

<g transform="translate(1090 70)"><g class="bee">
<ellipse cx="0" cy="0" rx="9" ry="6.5" fill="#f2c23a"/>
<path d="M-3 -6v12M2 -6.3v12.6" stroke="#3b2e2e" stroke-width="2.4"/>
<g class="wg"><ellipse cx="-1" cy="-9" rx="5" ry="7" fill="#fff" opacity=".75"/></g>
<circle cx="8" cy="-1" r="1.3" fill="#3b2e2e"/></g></g>

<text x="{W-30}" y="{H-20}" text-anchor="end" font-family="{SANS}" font-size="10" letter-spacing="2" fill="#c4b393">UPDATED {updated}</text>
</svg>'''


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    login, out = sys.argv[1], sys.argv[2]
    days, since = contribution_days(login)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w") as fh:
        fh.write(render(login, days, since))
    cur, _, best, _ = streaks(days)
    print(f"wrote {out}: total={sum(days.values())} current={cur} longest={best}")


if __name__ == "__main__":
    main()
