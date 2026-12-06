#!/usr/bin/env python3
"""Draw assets/activity.svg: three rings and a 30-day bar chart from GitHub contributions.

Usage: GITHUB_TOKEN=... python3 scripts/rings.py [login]
Standard library only, so the workflow needs no install step.
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request

LOGIN = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GH_LOGIN", "SubhamSubhasisPatra")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "activity.svg")

# Goals for a full ring.
GOAL_CONTRIB = 50   # contributions in the last 7 days
GOAL_DAYS = 5       # active days in the last 7
GOAL_STREAK = 7     # current streak, days

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
  contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""


def fetch_days():
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        sys.exit("set GITHUB_TOKEN")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": "profile-rings"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        sys.exit(json.dumps(data["errors"]))
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    return days, cal["totalContributions"]


def streak(days):
    counts = [c for _, c in days]
    # Today with nothing yet doesn't break a streak that ran through yesterday.
    if counts and counts[-1] == 0:
        counts = counts[:-1]
    n = 0
    for c in reversed(counts):
        if c == 0:
            break
        n += 1
    return n


def ring(cx, cy, r, w, frac, c1, c2, gid, delay):
    circ = 2 * math.pi * r
    frac = max(0.0, min(frac, 1.0))
    off = circ * (1 - frac)
    # A zero ring still shows a dot, the way a fresh ring does.
    dash = f"{circ:.2f}" if frac > 0 else f"0.01 {circ:.2f}"
    return f"""
  <linearGradient id="{gid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{c2}" stroke-opacity="0.22" stroke-width="{w}"/>
  <circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#{gid})" stroke-width="{w}" stroke-linecap="round"
          stroke-dasharray="{dash}" stroke-dashoffset="{off:.2f}" transform="rotate(-90 {cx} {cy})">
    <animate attributeName="stroke-dashoffset" values="{circ:.2f};{circ:.2f};{off:.2f}" keyTimes="0;{delay};1" dur="1.6s" calcMode="spline" keySplines="0 0 1 1;0.2 0.8 0.2 1" fill="freeze"/>
  </circle>"""


def main():
    days, year_total = fetch_days()
    today = dt.date.today().isoformat()
    days = [d for d in days if d[0] <= today]
    week = days[-7:]
    month = days[-30:]
    contrib7 = sum(c for _, c in week)
    active7 = sum(1 for _, c in week if c)
    cur = streak(days)
    month_total = sum(c for _, c in month)

    F = "-apple-system, BlinkMacSystemFont, 'SF Pro Display', system-ui, 'Helvetica Neue', Helvetica, Arial, sans-serif"
    cx, cy = 190, 228
    parts = [
        ring(cx, cy, 118, 26, contrib7 / GOAL_CONTRIB, "#ff2d55", "#fa114f", "rm", 0.0),
        ring(cx, cy, 88, 26, active7 / GOAL_DAYS, "#b6ff00", "#64e000", "re", 0.12),
        ring(cx, cy, 58, 26, cur / GOAL_STREAK, "#5ef2ff", "#00c7fa", "rs", 0.24),
    ]

    # 30-day bars
    bx, by, bw, bh = 400, 352, 400, 58
    peak = max([c for _, c in month] + [1])
    step = bw / len(month)
    bars = []
    for i, (date, c) in enumerate(month):
        h = max(3, bh * c / peak)
        x = bx + i * step
        op = "1" if c else "0.25"
        bars.append(
            f'<rect x="{x + 1.5:.1f}" y="{by - h:.1f}" width="{step - 3:.1f}" height="{h:.1f}" rx="2" fill="#fa114f" fill-opacity="{op}"><title>{date}: {c}</title></rect>'
        )

    def stat(y, label, value, goal, unit, color):
        return f"""
  <text x="400" y="{y}" font-family="{F}" font-size="15" font-weight="600" fill="#f5f5f7">{label}</text>
  <text x="400" y="{y + 30}" font-family="{F}" font-size="27" font-weight="700" fill="{color}" letter-spacing="-0.5">{value}<tspan fill-opacity="0.75">/{goal}</tspan><tspan font-size="16" dx="4">{unit}</tspan></text>"""

    updated = dt.datetime.now(dt.timezone.utc).strftime("%b %-d, %Y")
    svg = f"""<svg viewBox="0 0 840 400" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="GitHub activity: {contrib7} contributions, {active7} active days and a {cur}-day streak over the last 7 days; {year_total} contributions in the last year.">
  <rect width="840" height="400" rx="24" fill="#000"/>
  <text x="40" y="64" font-family="{F}" font-size="40" font-weight="700" fill="#f5f5f7" letter-spacing="-1">Activity.</text>
  <text x="800" y="64" font-family="{F}" font-size="15" fill="#86868b" text-anchor="end">{year_total} contributions this year</text>
  {''.join(parts)}
  {stat(112, "Contributions", contrib7, GOAL_CONTRIB, "THIS WEEK", "#fa114f")}
  {stat(170, "Active days", active7, GOAL_DAYS, "DAYS", "#92e82a")}
  {stat(228, "Streak", cur, GOAL_STREAK, "DAYS", "#1eeaef")}
  {''.join(bars)}
  <text x="400" y="376" font-family="{F}" font-size="11" fill="#6e6e73">Last 30 days · {month_total} contributions</text>
  <text x="800" y="376" font-family="{F}" font-size="11" fill="#6e6e73" text-anchor="end">Updated {updated}</text>
</svg>
"""
    with open(OUT, "w") as f:
        f.write(svg)
    print(f"wrote {os.path.normpath(OUT)}: 7d={contrib7} active={active7} streak={cur} year={year_total}")


if __name__ == "__main__":
    main()
